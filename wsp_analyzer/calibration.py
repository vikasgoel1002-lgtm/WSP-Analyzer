import numpy as np

def pixel_area(dpi=1600, override=None):
    v = (0.0254 / float(dpi))**2 if override is None else float(override)
    if not np.isfinite(v) or v <= 0: raise ValueError('Pixel area must be positive and finite')
    return v

def diameters(area, pixel_area_m2, coefficients=(1.364e-5, .4443, -1.4758)):
    stain = np.sqrt(4*np.asarray(area, dtype=float)*pixel_area_m2/np.pi)*1e6
    return stain, np.polyval(coefficients, stain)

def bins(lower=5, second=10, growth=1.5, upper=15000):
    if not (0 < lower < second <= upper and growth > 1): raise ValueError('Invalid bin configuration')
    edges=[lower, second]
    while edges[-1] < upper:
        edges.append(edges[-1]*growth)
        if len(edges)>10000: raise ValueError('Too many bins')
    return np.asarray(edges)
