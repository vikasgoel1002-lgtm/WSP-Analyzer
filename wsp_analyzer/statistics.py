from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from .calibration import diameters,bins
from .config import Config

def summarize(d,area=np.nan,coverage=np.nan):
    d=np.asarray(d,float); d=d[np.isfinite(d)&(d>0)]; n=len(d); v=np.pi*d**3/6; total=v.sum()/1e12
    result=dict(droplet_count=n,median_um=np.median(d) if n else np.nan,geomean_um=np.exp(np.log(d).mean()) if n else np.nan,gstd=np.exp(np.log(d).std(ddof=1)) if n>2 else np.nan,total_volume_mL=total,analyzed_area_cm2=area,coverage_pct=coverage,number_per_cm2=n/area if area>0 else np.nan,volume_uL_per_cm2=1000*total/area if area>0 else np.nan,D32_um=np.sum(d**3)/np.sum(d**2) if n else np.nan)
    result['gstd_log']=1+np.log(result['gstd']) if n>2 else 1.; result['sd_ln_d']=np.log(result['gstd'])
    for q in (10,50,90):
        result[f'D{q}_um']=np.percentile(d,q) if n else np.nan
        ds=np.sort(d); result[f'Dv{q}_um']=ds[np.searchsorted(np.cumsum(ds**3),q/100*np.sum(ds**3))] if n else np.nan
    return result

def run_characterization(input_dir,output_dir, upper=None):
    inp,out=Path(input_dir),Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()): raise ValueError('Use a new empty output directory')
    c=Config.load(inp/'processing_config.json'); edges=bins(c.bin_lower,c.bin_second,c.bin_growth,c.bin_upper if upper is None else upper); c.save(out/'processing_config.json')
    manifest=pd.read_csv(inp/'processing_summary.csv'); results=[]
    for r in manifest.to_dict('records'):
        if r['status']!='success': results.append(r); continue
        stem=r['stem']; df=pd.read_csv(inp/f'{stem}.csv'); a=df['Area'].to_numpy(float); stain,d=diameters(a,c.pixel_area,c.coefficients)
        df['Area_pixels']=a; df['Area_m2']=a*c.pixel_area; df['Area_cm2']=df.Area_m2*1e4; df['Equiv_diam_um']=stain; df['Droplet_diam_um']=d
        df.to_csv(out/f'{stem}_processed.csv',index=False); d=d[np.isfinite(d)&(d>0)]
        stats=summarize(d,r['analyzed_area_cm2'],r['coverage_pct']); h,_=np.histogram(d,edges); stats.update(below_range=int((d<edges[0]).sum()),above_range=int((d>edges[-1]).sum()),file=f'{stem}.csv')
        pd.DataFrame([stats]).to_csv(out/f'{stem}_stats.csv',index=False); pd.DataFrame(dict(bin_min_um=edges[:-1],bin_max_um=edges[1:],count=h,dNdlogDp=h/np.diff(np.log10(edges)))).to_csv(out/f'{stem}_histogram.csv',index=False)
        fig,ax=plt.subplots(); ax.bar(edges[:-1],h,width=np.diff(edges),align='edge',edgecolor='black'); ax.set(xscale='log',xlabel='Droplet diameter (µm)',ylabel='Count'); ax.set_yscale('log' if h.any() else 'linear'); fig.tight_layout(); fig.savefig(out/f'{stem}_hist.png',dpi=150); plt.close(fig)
        results.append({**r,**stats})
    result=pd.DataFrame(results); result.to_csv(out/'all_files_summary_stats.csv',index=False); return result
