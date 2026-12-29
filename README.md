# WSP-Analyzer

**An automated Python toolkit for droplet detection, quantification, and size distribution analysis using scanned water-sensitive papers (WSPs).**

**Version:** 0.1.0 · Initial development version  
**Developer:** Vikas Goel, Department of Civil and Environmental Engineering, Virginia Tech  
**Repository:** [WSP-Analyzer on GitHub](https://github.com/vikasgoel1002-lgtm/WSP-Analyzer)

WSP-Analyzer provides a reproducible, configurable workflow for processing scanned water-sensitive papers and characterizing deposited droplets. Originally developed for respiratory droplet deposition experiments, the toolkit can be adapted to other spray and deposition studies, subject to appropriate experimental calibration and validation.

## Use WSP Analyzer Online

Analyze scanned water-sensitive papers in a web browser without installing Python or writing code. The web application supports adjustable spatial calibration, stain detection and artifact rejection, interactive QA/QC, size distributions, and Excel/CSV export.

- **[Launch WSP Analyzer Online](https://wsp-analyzer.streamlit.app/)**
- [Software information and usage guide](https://vikasgoel.net/wsp-analyzer/)
- [Web application source code](https://github.com/vikasgoel1002-lgtm/WSP-Analyzer-Web)
- [Zenodo DOI: 10.5281/zenodo.25299084](https://doi.org/10.5281/zenodo.25299084)

Use the local Python toolkit for reproducible batch workflows and very large scans that exceed cloud resource limits.

## Disclaimer

WSP Analyzer is independently developed research software provided without warranty. Users are responsible for validating image-processing settings, spatial resolution, and droplet calibration for their specific applications. The software is not affiliated with or endorsed by any water-sensitive paper manufacturer.

Stain diameters are derived from image measurements; droplet diameters are estimates based on empirical calibration, which may require validation for each paper product and experimental condition.

## Features

- Automated yellow WSP strip detection, geometric alignment, and configurable edge cropping.
- Manual grayscale thresholding and optional Otsu thresholding.
- Shape-based artifact rejection using aspect ratio, circularity, and long-and-thin object criteria, with a configurable large-stain retention override.
- Contour-based stain area measurement and optional foreground pixel-count sizing.
- Shared spatial calibration and empirical stain-to-droplet diameter conversion.
- Droplet counts, diameter percentiles, geometric statistics, estimated deposited volume, and surface coverage.
- Flexible logarithmic diameter bins and group-based size distribution analysis.
- Quality-control images, rejection records, processing summaries, and configuration files.
- Jupyter notebooks, a synthetic example, automated tests, and legacy Sea-MIST processing settings.

## Repository structure

```text
WSP-Analyzer/
├── notebooks/
│   ├── 01_WSP_Image_Processing.ipynb
│   ├── 02_Droplet_Characterization.ipynb
│   └── 03_Droplet_Size_Distribution.ipynb
├── wsp_analyzer/          # Shared Python processing functions
├── config/                # Default and legacy settings; example metadata
├── example_data/          # Synthetic WSP scan
├── example_results/       # Generated example outputs
├── docs/                  # Methodology and validation guidance
├── tests/                 # Automated tests
├── README.md
├── requirements.txt
├── CITATION.cff
├── CHANGELOG.md
└── LICENSE.md     
```

## Installation

Python 3.10 or later is required by the current source code. Install the dependencies in an appropriate Python environment. Compatibility across all Python versions and operating systems has not been independently tested.

Download and extract the repository using GitHub's **Code → Download ZIP** option, or clone it:

```bash
git clone https://github.com/vikasgoel1002-lgtm/WSP-Analyzer.git
cd WSP-Analyzer
python -m pip install -r requirements.txt
jupyter notebook
```

If using Jupyter Notebook already, install dependencies from a notebook cell:

```python
%pip install numpy pandas opencv-python matplotlib pytest
```

Keep the repository structure intact. Open the notebooks from the repository or its `notebooks/` directory so that they can locate the shared `wsp_analyzer` package.

## Quick start

Run the three notebooks in numerical order. The default settings process the included synthetic image without requiring experimental data.

| Step | Notebook | Default input | Default output |
| --- | --- | --- | --- |
| 01 | `01_WSP_Image_Processing.ipynb` | `example_data/` | `runs/01_images/` |
| 02 | `02_Droplet_Characterization.ipynb` | `runs/01_images/` | `runs/02_characterization/` |
| 03 | `03_Droplet_Size_Distribution.ipynb` | `runs/02_characterization/` | `runs/03_distributions/` |

Use a **new, empty output directory** for each run to avoid mixing previously generated results with new observations. Each notebook's input directory must point to the preceding module's output directory (except notebook 01, which reads scanned images).

### 01 — WSP image processing

The first notebook identifies yellow WSP regions, aligns the strips, removes edge margins, segments the droplet stains, and applies configurable shape-based artifact rejection. The retention override allows sufficiently large and non-thin stains to bypass the shape filters.

The notebook exports cropped images, binary candidate masks, accepted-object masks, annotated images, rejected-object measurements, droplet-level CSV files, a processing summary, a log, and a JSON configuration file. Masks use black foreground objects on a white background.

To process your own images, adjust the settings cell:

```python
from pathlib import Path
from wsp_analyzer.config import Config

INPUT_DIR = Path("/absolute/path/to/scanned_images")
OUTPUT_DIR = Path("/absolute/path/to/new/image_results")

LEGACY = False
cfg = Config.legacy() if LEGACY else Config()

# Examples of adjustable settings
cfg.expected_strips = 6       # Use None for automatic strip count
cfg.dpi = 1600                # Nominal scanner resolution
cfg.margin_mm = 2.5
cfg.threshold = 190
cfg.area_method = "contour"
```

For a directory outside the repository, use an absolute `Path(...)` rather than appending a relative path to `ROOT`. When using a custom measured pixel area, set `cfg.pixel_area_override` accordingly; this takes precedence over nominal DPI.

### 02 — Droplet characterization

The second notebook reads the successful strip records generated in step 01 and inherits the spatial calibration and diameter correction from the saved configuration.

It calculates droplet counts, number-based D10/D50/D90, geometric mean diameter, geometric standard deviation, volume-based Dv10/Dv50/Dv90, Sauter mean diameter (D32), estimated total volume, number and volume per unit paper area, surface coverage, and histogram counts.

A valid strip with no detected droplets is retained as a zero-count observation. Failed or unreadable strips are recorded separately and are not treated as zero-emission observations.

If using custom directories:

```python
INPUT_DIR = Path("/absolute/path/to/new/image_results")
OUTPUT_DIR = Path("/absolute/path/to/new/characterization_results")
UPPER_DIAMETER = None
```

The input directory must contain `processing_config.json` and `processing_summary.csv`, together with the individual strip CSV files.

### 03 — Droplet size distributions

The third notebook groups successful strips and generates distributions normalized by the logarithmic diameter-bin width:

```text
dN/dlog10(Dp) = N_i / [log10(D_upper) - log10(D_lower)]
```

Available aggregation modes are:

| Mode | Interpretation |
| --- | --- |
| `pooled` | Sum of droplet counts across included strip records at each group and position |
| `mean` | Mean distribution per strip record at each group and position |
| `median` | Median distribution per strip record at each group and position |
| `individual` | Separate distribution for each included strip record |
| `area_normalized` | Pooled counts divided by total analyzed WSP area (cm²) |
| `fractional` | In-range count fractions per group and strip position, excluding out-of-range counts from the denominator |

Mean and median are computed across strip records, not automatically across participants. These quantities describe deposited droplets or deposition densities; they do not measure airborne particle concentrations.

Example settings:

```python
INPUT_DIR = Path("/absolute/path/to/new/characterization_results")
OUTPUT_DIR = Path("/absolute/path/to/new/distribution_results")
METADATA = None
MODE = "pooled"
EXCLUDE_STRIPS = ()
UPPER_DIAMETER = None
LEGACY_GROUPS = False
```

The input directory must contain `processing_config.json`, `all_files_summary_stats.csv`, and the processed droplet CSV files.

To define custom experimental groups, provide a CSV with columns `stem,group,include`. The stem must match the corresponding strip record in the processing outputs (without the file extension or `_processed` suffix). See `config/metadata_example.csv` for an example.

## Legacy Sea-MIST configuration

The legacy option retains the principal image-processing settings used in the original Sea-MIST workflow, including the exact pixel area of 2.52 × 10⁻¹⁰ m², 2.5 mm margin, threshold of 190, contour area sizing, six-strip selection, original geometric alignment, and shape-based exclusion criteria.

For the original analysis settings:

- Notebook 01: set `LEGACY = True`.
- Notebook 02: set `UPPER_DIAMETER = 15000`.
- Notebook 03: set `UPPER_DIAMETER = 1000`, `EXCLUDE_STRIPS = (1,)`, `LEGACY_GROUPS = True`, and `MODE = "pooled"`.

The legacy grouping option recognizes coughing and speaking from file names. These settings are intended to support reproducibility; exact numerical agreement with the original notebooks on experimental scans has not been formally established. The original notebooks are not distributed here because they contain experiment-specific paths and outputs.

## Scientific methodology and limitations

The equivalent circular stain diameter is calculated from stain area. The workflow then applies an empirical stain-to-droplet diameter correction:

```text
Ds = sqrt(4 * As / pi)
Dp = 1.364e-5 * Ds^2 + 0.4443 * Ds - 1.4758
```

where `Ds` is equivalent stain diameter, `Dp` is estimated droplet diameter (both in µm), and `As` is stain area in µm². Estimated volume assumes spherical droplets and is calculated from the sum of πDp³/6, with conversion from µm³ to mL.

The empirical correction is retained from the original research workflow. Its source, validated diameter range, WSP product applicability, and calibration conditions have not yet been established in this documentation. Do not assume universal applicability. Verify or replace the calibration for the paper, liquid properties, impact conditions, and scanner used in your application.

Important limitations:

- Nominal DPI assumes square pixels; verify spatial calibration, especially after image resampling or geometric alignment.
- Detection depends on scanner resolution, color, lighting, thresholding, edge cropping, and artifact-rejection settings.
- Contour area and foreground pixel count can differ substantially for very small objects. Alternative sizing and thresholding modes may change the results.
- Overlapping stains are not separated; a connected region may be detected as one object.
- Fiber rejection and the large-stain retention override are heuristics, not independently validated classifications.
- Stain spreading, impact angle, and smearing may bias estimated droplet diameters. Volume estimates are especially sensitive because volume scales with the cube of diameter.

See [docs/methodology.md](docs/methodology.md) for additional details.

## Software testing and example outputs

The repository includes a synthetic scan with two strips: one containing three circular stains and a fiber-like artifact, and one containing no stains. The expected accepted counts are 3 and 0, respectively.

To run automated tests from the repository root:

```bash
python -m pytest -q
```

Alternatively, after running the notebook's setup cell that defines `ROOT`, execute:

```python
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-m", "pytest", "-q"],
    cwd=ROOT,
    capture_output=True,
    text=True
)
print(result.stdout)
print(result.stderr)
```

The initial automated tests passed during development, and all three notebooks have been successfully run locally by the developer. These checks establish basic software functionality; they are not independent validation of droplet detection accuracy or the empirical diameter calibration. The included example data are synthetic and do not contain human participant records.

## Citation

If you use WSP-Analyzer in your research, please cite the software and the specific version used. The repository includes a machine-readable [CITATION.cff](CITATION.cff) file.

Suggested citation for version 0.1.0 (GitHub source):

> Goel, V. (2026). WSP-Analyzer: Water-Sensitive Paper Analysis Toolkit (Version 0.1.0) [Computer software]. GitHub. https://github.com/vikasgoel1002-lgtm/WSP-Analyzer

Archival record: [https://doi.org/10.5281/zenodo.25299084](https://doi.org/10.5281/zenodo.25299084). When citing manuscript results, identify the actual code version and settings used to generate those results.

## License

WSP-Analyzer is distributed under the MIT License.
See the [LICENSE](LICENSE) file for details.

## Feedback

Questions, bug reports, and suggestions can be submitted through the repository's [GitHub Issues](https://github.com/vikasgoel1002-lgtm/WSP-Analyzer/issues). Please include the software version, Python version, relevant configuration parameters, and a reproducible non-sensitive example when possible.
