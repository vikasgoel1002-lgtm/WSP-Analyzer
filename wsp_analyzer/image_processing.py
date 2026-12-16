import cv2
import numpy as np
import pandas as pd
from pathlib import Path
from .calibration import diameters

def order_points(pts: np.ndarray) -> np.ndarray:
    pts = np.array(pts, dtype="float32")
    s = pts.sum(axis=1)
    diff = np.diff(pts, axis=1)
    tl = pts[np.argmin(s)]
    br = pts[np.argmax(s)]
    tr = pts[np.argmin(diff)]
    bl = pts[np.argmax(diff)]
    return np.array([tl, tr, br, bl], dtype="float32")

def warp_strip(img_bgr: np.ndarray, box_pts: np.ndarray):
    rect = order_points(box_pts)

    (tl, tr, br, bl) = rect
    widthA = np.linalg.norm(br - bl)
    widthB = np.linalg.norm(tr - tl)
    maxW = int(round(max(widthA, widthB)))

    heightA = np.linalg.norm(tr - br)
    heightB = np.linalg.norm(tl - bl)
    maxH = int(round(max(heightA, heightB)))

    maxW = max(maxW, 10)
    maxH = max(maxH, 10)

    dst = np.array([
        [0, 0],
        [maxW - 1, 0],
        [maxW - 1, maxH - 1],
        [0, maxH - 1]
    ], dtype="float32")

    M = cv2.getPerspectiveTransform(rect, dst)
    warped = cv2.warpPerspective(img_bgr, M, (maxW, maxH))

    # Ensure strips are landscape
    if warped.shape[0] > warped.shape[1]:
        warped = cv2.rotate(warped, cv2.ROTATE_90_CLOCKWISE)

    return warped

def find_strip_candidates_rotated(img_bgr: np.ndarray, cfg):
    img_hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    mask_yellow = cv2.inRange(img_hsv, np.array(cfg.yellow_lower), np.array(cfg.yellow_upper))

    kernel_strip = cv2.getStructuringElement(cv2.MORPH_RECT, (cfg.strip_kernel, cfg.strip_kernel))
    mask_yellow = cv2.morphologyEx(mask_yellow, cv2.MORPH_CLOSE, kernel_strip, iterations=cfg.strip_close_iterations)

    contours, _ = cv2.findContours(mask_yellow, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    cands = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < cfg.strip_min_area:
            continue

        rect = cv2.minAreaRect(cnt)
        (cx, cy), (w, h), _ = rect
        if w <= 0 or h <= 0:
            continue

        aspect = max(w, h) / min(w, h)
        if aspect < cfg.strip_min_aspect:
            continue

        box = cv2.boxPoints(rect)
        cands.append({"cnt": cnt, "box": box, "center": (cx, cy), "area": area})

    axis, reverse = {"top_to_bottom":(1,False),"bottom_to_top":(1,True),"left_to_right":(0,False),"right_to_left":(0,True)}[cfg.strip_order]
    cands.sort(key=lambda d: d["center"][axis], reverse=reverse)
    return cands

def contour_metrics(cnt):
    """Rotation-invariant metrics for fiber rejection + rollover override."""
    area = float(cv2.contourArea(cnt))
    peri = float(cv2.arcLength(cnt, True))

    rect = cv2.minAreaRect(cnt)
    (rw, rh) = rect[1]
    if rw <= 0 or rh <= 0:
        ar_rot = np.inf
        min_side = 0.0
        max_side = 0.0
    else:
        min_side = float(min(rw, rh))
        max_side = float(max(rw, rh))
        ar_rot = max_side / min_side

    circularity = (4.0 * np.pi * area / (peri * peri)) if peri > 0 else 0.0

    return {
        "area_px": area,
        "ar_rot": float(ar_rot),
        "min_side_px": float(min_side),
        "max_side_px": float(max_side),
        "circularity": float(circularity),
    }


def rejection(m,c):
    if not c.filter_fibers: return ''
    if c.smear_override and m['area_px']>=c.smear_area and m['min_side_px']>=c.smear_width: return ''
    if m['ar_rot']>c.max_ar: return 'aspect_ratio'
    if m['circularity']<c.min_circularity: return 'circularity'
    if c.long_thin and m['min_side_px']<=c.thin_width and m['max_side_px']>=c.long_length: return 'long_thin'
    return ''

COLUMNS=['Droplet_ID','Area','bbox_x_px','bbox_y_px','bbox_w_px','bbox_h_px','ar_rot','circularity','min_side_px','max_side_px','Equiv_diam_um','Droplet_diam_um','calibration_outside_range']

def write_image(path,img):
    if not cv2.imwrite(str(path),img): raise OSError(f'Cannot write {path}')

def process_strip(strip, stem, out, c):
    gray=cv2.cvtColor(strip,cv2.COLOR_BGR2GRAY)
    if c.threshold_method not in ('manual','otsu'): raise ValueError('Unknown threshold method')
    actual, mask=cv2.threshold(gray,c.threshold,255,cv2.THRESH_BINARY_INV | (cv2.THRESH_OTSU if c.threshold_method=='otsu' else 0))
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(c.morph_kernel,c.morph_kernel)),iterations=c.close_iterations)
    contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    accepted=np.zeros_like(mask); annotated=strip.copy(); rejected=strip.copy(); rows=[]; rejects=[]
    for i,cnt in enumerate(contours,1):
        m=contour_metrics(cnt); x,y,w,h=cv2.boundingRect(cnt)
        region=np.zeros((h,w),np.uint8); cv2.drawContours(region,[cnt-np.array([[[x,y]]],dtype=cnt.dtype)],-1,255,-1)
        foreground=cv2.bitwise_and(region,mask[y:y+h,x:x+w]); count=cv2.countNonZero(foreground)
        area=m['area_px'] if c.area_method=='contour' else count
        stain,d=diameters(area,c.pixel_area,c.coefficients)
        row=dict(zip(COLUMNS,[i,area,x,y,w,h,m['ar_rot'],m['circularity'],m['min_side_px'],m['max_side_px'],float(stain),float(d), None if c.calibration_range_um is None else not(c.calibration_range_um[0]<=stain<=c.calibration_range_um[1])]))
        reason='area' if not c.min_area<=area<=c.max_area else rejection(m,c)
        if not reason and (not np.isfinite(d) or d<=0): reason='invalid_diameter'
        if reason:
            rejects.append(dict(row,reason=reason)); cv2.drawContours(rejected,[cnt],-1,(255,0,0),2)
        else:
            rows.append(row); accepted[y:y+h,x:x+w] |= foreground; cv2.drawContours(annotated,[cnt],-1,(0,0,255),2)
    for suffix,im in [('raw',strip),('binarymask',255-mask),('accepted_mask',255-accepted),('annotated',annotated),('rejected_debug',rejected)]: write_image(out/f'{stem}_{suffix}.png',im)
    pd.DataFrame(rows,columns=COLUMNS).to_csv(out/f'{stem}.csv',index=False)
    pd.DataFrame(rejects,columns=COLUMNS+['reason']).to_csv(out/f'{stem}_rejected_objects.csv',index=False)
    return dict(detected_objects=len(contours),accepted_count=len(rows),rejected_count=len(rejects),analyzed_area_cm2=mask.size*c.pixel_area*1e4,coverage_pct=100*cv2.countNonZero(accepted)/mask.size,threshold_used=actual)

def run_images(input_dir,output_dir,c):
    inp,out=Path(input_dir),Path(output_dir)
    if inp.resolve()==out.resolve(): raise ValueError('Use separate input and output directories')
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()): raise ValueError('Use a new empty output directory to avoid stale results')
    if c.area_method not in ('contour','pixel_count') or c.margin_mm<0 or not 0<=c.threshold<=255 or c.morph_kernel<1 or c.expected_strips is not None and c.expected_strips<1: raise ValueError('Invalid configuration')
    files=sorted(p for p in inp.iterdir() if p.suffix.lower() in {'.jpg','.jpeg','.png','.tif','.tiff','.bmp'})
    if not files: raise ValueError('No input images')
    if len({p.stem for p in files})!=len(files): raise ValueError('Duplicate image stems')
    c.save(out/'processing_config.json'); summary=[]
    for p in files:
        im=cv2.imread(str(p)); base={'image':p.name}
        if im is None: summary.append(dict(base,status='unreadable')); continue
        candidates=find_strip_candidates_rotated(im,c); n=len(candidates)
        overview=im.copy()
        for j,d in enumerate(candidates,1):
            cv2.drawContours(overview,[np.int32(d['box'])],0,(0,0,255),3); cv2.putText(overview,str(j),tuple(np.int32(d['center'])),cv2.FONT_HERSHEY_SIMPLEX,1,(0,0,255),2)
        write_image(out/f'{p.stem}_detected_strips_overview.png',overview)
        if not n or (c.expected_strips is not None and c.strict_count and (n<c.expected_strips or (n>c.expected_strips and not c.legacy_truncate))):
            summary.append(dict(base,status='strip_count_failure',candidates=n)); continue
        if c.legacy_truncate: candidates=candidates[:c.expected_strips]
        margin=round(c.margin_mm*1e-3/np.sqrt(c.pixel_area))
        for j,d in enumerate(candidates,1):
            stem=f'{p.stem}_{j}'; record=dict(base,strip=j,stem=stem,candidates=n)
            try:
                box=d['box']
                if not c.legacy_geometry:
                    # Cyclic ordering avoids duplicate corners on 45-degree rectangles.
                    center=box.mean(axis=0); box=box[np.argsort(np.arctan2(box[:,1]-center[1],box[:,0]-center[0]))]
                    strip=warp_cyclic(im,box)
                else: strip=warp_strip(im,box)
                h,w=strip.shape[:2]
                if 2*margin>=min(h,w): raise ValueError('Margin consumes strip')
                strip=strip[margin:h-margin,margin:w-margin].copy()
                record.update(process_strip(strip,stem,out,c)); record['status']='success'
            except Exception as exc: record.update(status='processing_failure',error=str(exc))
            summary.append(record)
    df=pd.DataFrame(summary); df.to_csv(out/'processing_summary.csv',index=False)
    (out/'processing_log.txt').write_text(df.to_string(index=False)); return df

def warp_cyclic(im,box):
    box=np.asarray(box,np.float32); w=max(2,round(np.linalg.norm(box[1]-box[0]))); h=max(2,round(np.linalg.norm(box[2]-box[1])))
    dst=np.array([[0,0],[w-1,0],[w-1,h-1],[0,h-1]],np.float32)
    result=cv2.warpPerspective(im,cv2.getPerspectiveTransform(box,dst),(w,h))
    return cv2.rotate(result,cv2.ROTATE_90_CLOCKWISE) if h>w else result
