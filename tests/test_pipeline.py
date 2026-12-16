from pathlib import Path
import numpy as np
from wsp_analyzer.config import Config
from wsp_analyzer.calibration import diameters,bins
from wsp_analyzer.image_processing import run_images,rejection
from wsp_analyzer.statistics import run_characterization,summarize
from wsp_analyzer.distributions import run_distributions

def test_math():
    c=Config.legacy(); s,d=diameters(1,c.pixel_area); assert np.isclose(d,1.364e-5*s*s+.4443*s-1.4758)
    assert np.isclose(summarize([1000])['total_volume_mL'],np.pi/6000)
    assert bins()[-1]>=15000
    assert rejection(dict(area_px=3000,min_side_px=6,ar_rot=20,circularity=.01,max_side_px=500),c)==''

def test_pipeline(tmp_path):
    root=Path(__file__).resolve().parents[1]; c=Config(expected_strips=2)
    a=run_images(root/'example_data',tmp_path/'a',c); assert list(a.status)==['success','success']; assert list(a.accepted_count)==[3,0]
    b=run_characterization(tmp_path/'a',tmp_path/'b'); assert list(b.droplet_count)==[3,0]
    for mode in ('pooled','mean','median','individual','area_normalized','fractional'):
        d=run_distributions(tmp_path/'b',tmp_path/mode,root/'config/metadata_example.csv',mode); assert len(d)>0
    f=run_images(root/'example_data',tmp_path/'failed',Config(expected_strips=3)); assert f.status.iloc[0]=='strip_count_failure'
