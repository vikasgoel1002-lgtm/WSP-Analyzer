from dataclasses import dataclass, asdict
from .calibration import pixel_area
import json
from pathlib import Path
@dataclass
class Config:
    dpi: float = 1600
    pixel_area_override: float | None = None
    margin_mm: float = 2.5
    threshold: int = 190
    threshold_method: str = 'manual'
    min_area: float = 1
    max_area: float = 200000
    morph_kernel: int = 1
    close_iterations: int = 1
    yellow_lower: tuple = (15,50,80)
    yellow_upper: tuple = (45,255,255)
    strip_kernel: int = 7
    strip_close_iterations: int = 2
    strip_min_area: float = 5000
    strip_min_aspect: float = 2
    expected_strips: int | None = None
    strict_count: bool = True
    legacy_truncate: bool = False
    strip_order: str = 'top_to_bottom'
    filter_fibers: bool = True
    max_ar: float = 4
    min_circularity: float = .25
    long_thin: bool = True
    thin_width: float = 3
    long_length: float = 10
    smear_override: bool = True
    smear_area: float = 2500
    smear_width: float = 5
    area_method: str = 'contour'
    legacy_geometry: bool = False
    coefficients: tuple = (1.364e-5,.4443,-1.4758)
    calibration_range_um: tuple | None = None
    bin_lower: float = 5
    bin_second: float = 10
    bin_growth: float = 1.5
    bin_upper: float = 15000
    @property
    def pixel_area(self): return pixel_area(self.dpi,self.pixel_area_override)
    def save(self, path): Path(path).write_text(json.dumps(asdict(self),indent=2))
    @classmethod
    def load(cls,path): return cls(**json.loads(Path(path).read_text()))
    @classmethod
    def legacy(cls): return cls(pixel_area_override=2.52e-10,expected_strips=6,legacy_truncate=True,legacy_geometry=True)
