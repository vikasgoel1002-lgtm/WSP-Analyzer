from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from .config import Config
from .calibration import bins

def run_distributions(input_dir,output_dir,metadata=None,mode='pooled',exclude_strips=(),upper=None,legacy_groups=False):
    inp,out=Path(input_dir),Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()): raise ValueError('Use a new empty output directory')
    if mode not in ('pooled','mean','median','individual','area_normalized','fractional'): raise ValueError('Unknown mode')
    c=Config.load(inp/'processing_config.json'); e=bins(c.bin_lower,c.bin_second,c.bin_growth,c.bin_upper if upper is None else upper); delta=np.diff(np.log10(e))
    m=pd.read_csv(inp/'all_files_summary_stats.csv'); m=m[m.status=='success'].copy(); m=m[~m.strip.isin(exclude_strips)]
    if metadata is not None:
        meta=pd.read_csv(metadata); required={'stem','group','include'}
        if not required<=set(meta): raise ValueError('Metadata requires stem, group, include')
        if meta.stem.duplicated().any(): raise ValueError('Duplicate metadata stem')
        m=m.merge(meta[['stem','group','include']],on='stem',how='left',validate='one_to_one');
        if m.group.isna().any() or m['include'].isna().any(): raise ValueError('Missing metadata for successful strips')
        include=m['include'].astype(str).str.lower().str.strip();
        if not include.isin(['yes','no','true','false','1','0']).all(): raise ValueError('Invalid include flag')
        m=m[include.isin(['yes','true','1'])]
    elif legacy_groups:
        m['group']=m.stem.map(lambda x:'COUGH' if 'cough' in x.lower() else ('SPEAK' if 'speak' in x.lower() else '')) ; m=m[m.group!='']
    else: m['group']='All samples'
    if m.empty: raise ValueError('No included successful strips')
    individual=[]; aggregate=[]
    for (group,strip),g in m.groupby(['group','strip']):
        counts=[]; areas=[]
        for r in g.itertuples():
            d=pd.read_csv(inp/f'{r.stem}_processed.csv').Droplet_diam_um.to_numpy(dtype=float); d=d[np.isfinite(d)&(d>0)]; h,_=np.histogram(d,e); counts.append(h); areas.append(r.analyzed_area_cm2)
            for i,v in enumerate(h): individual.append(dict(group=group,strip=strip,stem=r.stem,bin_min_um=e[i],bin_max_um=e[i+1],count=v,dNdlogDp=v/delta[i],below_range=int((d<e[0]).sum()),above_range=int((d>e[-1]).sum())))
        a=np.array(counts); total=a.sum(axis=0)
        if mode=='mean': v=a.mean(axis=0)
        elif mode=='median': v=np.median(a,axis=0)
        elif mode=='fractional': v=total/total.sum() if total.sum() else np.full_like(total,np.nan,dtype=float)
        elif mode=='area_normalized':
            if not np.all(np.isfinite(areas)) or min(areas)<=0: raise ValueError('Invalid analyzed area')
            v=total/sum(areas)
        else: v=total
        for i,y in enumerate(v): aggregate.append(dict(group=group,strip=strip,bin_min_um=e[i],bin_max_um=e[i+1],n_strips=len(a),mode=mode,value=y/delta[i]))
    ind=pd.DataFrame(individual); agg=pd.DataFrame(aggregate); ind.to_csv(out/'individual_distributions.csv',index=False)
    if mode!='individual': agg.to_csv(out/'aggregated_distributions.csv',index=False)
    label={'pooled':'dN/dlog10(Dp)','mean':'Mean dN/dlog10(Dp) per strip','median':'Median dN/dlog10(Dp) per strip','fractional':'Fraction per log10 diameter','area_normalized':'dN/dlog10(Dp) per cm²','individual':'dN/dlog10(Dp)'}[mode]
    for k,(group,g) in enumerate((ind if mode=='individual' else agg).groupby('group'),1):
        fig,ax=plt.subplots(figsize=(7,5)); bottom=np.zeros(len(delta))
        for key,s in g.groupby('stem' if mode=='individual' else 'strip'):
            y=s['dNdlogDp' if mode=='individual' else 'value'].to_numpy()
            if mode=='pooled': ax.bar(e[:-1],y,width=np.diff(e),align='edge',bottom=bottom,label=f'Strip {key}'); bottom+=y
            else: ax.stairs(y,e,label=str(key))
        ax.set(xscale='log',xlabel='Droplet diameter (µm)',ylabel=label,title=str(group)); ax.legend(fontsize=7); fig.tight_layout(); fig.savefig(out/f'group_{k:03d}.png',dpi=150); plt.close(fig)
    return ind if mode=='individual' else agg
