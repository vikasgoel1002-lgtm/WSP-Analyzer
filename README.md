# WSP-Analyzer
An automated Python toolkit for droplet detection, quantification and size distribution analysis using scanned water-sensitive papers.

**Development candidate 0.1.0 — not yet approved for public release.** Original workflow developed by Vikas Goel (Virginia Tech). Authorship and licensing require confirmation prior to release.

## Quick start
Install Python 3.10+ and run `pip install -r requirements.txt` in your environment. Open the repository in Jupyter Notebook or JupyterLab. Execute the notebooks in numerical order; default settings analyze the synthetic example. Edit the input/output directories in each notebook for real data. Use a new empty output directory for each run. Keep the repository structure intact so the notebooks can import the package.

1. **01** detects yellow strips, deskews, crops, thresholds, rejects fiber-like objects and records accepted stains. Outputs include annotated images, accepted and candidate masks (black objects on white), rejection CSVs, processing summary, configuration and log.
2. **02** reads only successful strips from the manifest; calculates number/volume statistics and histograms, and preserves successful empty strips. Failed images/strips remain missing, not zero. Calibration is inherited from step 1.
3. **03** groups by strip and optional metadata (`stem,group,include`), with pooled, mean, median, individual, area-normalized or fractional distributions. Mean/median refer to individual strip records, not participant-level estimates. Fractional mode normalizes in-range counts per group/position; area-normalized mode divides pooled counts by total sampled area. Each distribution is divided by log10 bin width. These are deposition counts/densities, not airborne concentration.

## Reproducing the original workflow
Set `LEGACY=True` in notebook 01; notebook 02 upper target 15000 µm; notebook 03 upper target 1000 µm, excluded strips `(1,)`, legacy groups True and pooled mode. This retains legacy geometry, first-six strip truncation, exact pixel area, contour sizing and original filters. The new output schema, failure checks, and plotting differ; compare against original results before claiming equivalence. Original uploaded notebooks are not included because they contain private paths and outputs; retain them privately.

## Scientific cautions
The empirical diameter correction is `1.364e-5*Ds**2 + 0.4443*Ds - 1.4758` (µm). Its source, WSP product applicability, liquid conditions and validated range must be documented by the developer; this package does not establish them. Nominal DPI assumes square pixels; verify scanner calibration and image resampling. Geometry correction may change effective sampling. Overlapping stains are not separated, and large-stain retention is heuristic. Contour area and pixel counts differ, especially for small objects. Pixel-count and Otsu options are experimental and may alter results. See docs/methodology.md.

## Testing
Run `python -m pytest -q` from repository root. Synthetic examples test mechanics only, not scientific detection accuracy. Example data are generated, not participant scans.

## Citation and license
Use CITATION.cff; create a versioned release and Zenodo DOI only after approval and validation. MIT is proposed but not granted in this draft. See LICENSE_PENDING.md.
