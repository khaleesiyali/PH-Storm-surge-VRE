# One Map Is Not Enough

Empirical validation of Philippine typhoon hazard maps against observed Typhoon
Odette (Rai, December 2021) building damage in Cebu City, plus a 1D
shallow-water storm-surge model as the computational contribution.

The project has two parts:

- **Part 1 (GIS, RQ1–RQ2)** — validates the NOAH flood and storm-surge hazard
  maps against Copernicus EMS building-damage grades. Produces Figures 1–3.
- **Part 2 (physics, RQ3–RQ4)** — a 1D nonlinear shallow-water solver for
  wind-driven storm surge, validated against an analytic solution and the
  theoretical `W²` scaling. Produces Figures 4–9, plus two animations.

Part 2 runs on its own with **no external data** (the transect is synthetic).
Part 1 requires the shapefiles described below.

## Repository layout

```
config.py                         shared paths, CRS, colour palette, save()
swe.py                            1D shallow-water solver + idealized transect
part1_hazard_map_validation.py    Part 1 — Figures 1–3 (needs shapefiles)
part2_surge_model.py              Part 2 — Figures 4–9
animate.py                        surge + validation animations (GIF/MP4)
run_all.py                        runs everything in order
requirements.txt
```

## Installation

Python 3.10+ is recommended. GeoPandas pulls in GDAL/GEOS/PROJ; installing it
via `pip` works on most systems, but if it fails, `conda` is the reliable route.

**Option A — pip + virtualenv**

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**Option B — conda (recommended if the GeoPandas pip install fails)**

```bash
conda create -n onemap python=3.11
conda activate onemap
conda install -c conda-forge geopandas scikit-learn scipy matplotlib pandas numpy pillow pyarrow
```

Animations export MP4 only if **FFmpeg** is installed and on your `PATH`
(`conda install -c conda-forge ffmpeg`, or your OS package manager). Without it,
the GIF is still written and the MP4 step is skipped with a message.

## Data (Part 1 only)

Part 1 reads shapefiles that are **not** included in this repository. Download
them from their original sources and place them under a `data/` folder in this
layout:

```
data/
├── cebu-odette-vector/
│   ├── EMSR556_AOI02_GRA_PRODUCT_builtUpP_r1_v1.shp        (+ .dbf/.shx/.prj/…)
│   └── EMSR556_AOI02_GRA_PRODUCT_hydrographyL_r1_v1.shp    (+ sidecars)
├── 100yrsCebu/
│   └── PH072200000_FH_100yr.shp                            (+ sidecars)
├── CebuSSA1/  Cebu_StormSurge_SSA1.shp                     (+ sidecars)
├── CebuSSA2/  Cebu_StormSurge_SSA2.shp
├── CebuSSA3/  Cebu_StormSurge_SSA3.shp
└── CebuSSA4/  Cebu_StormSurge_SSA4.shp
```

Each `.shp` needs its companion files (`.dbf`, `.shx`, `.prj`, etc.) in the same
folder.

**Sources**

- Building damage & hydrography — Copernicus EMS activation **EMSR556**
  (Rapid Mapping, AOI02): https://emergency.copernicus.eu/
- Flood and storm-surge hazard maps — **Project NOAH** / UP NOAH Center:
  https://noah.up.edu.ph/

If your files live elsewhere or are named differently, either match the layout
above or edit the paths at the top of `config.py`.

## Running

By default, inputs are read from `data/` and figures are written to `outputs/`.
Override either with an environment variable:

```bash
# Linux / macOS
export DATA_DIR=/path/to/data
export OUT_DIR=/path/to/outputs
```

```powershell
# Windows PowerShell
$env:DATA_DIR="C:\path\to\data"
$env:OUT_DIR="C:\path\to\outputs"
```

**Everything at once:**

```bash
python run_all.py
```

**Individually:**

```bash
python part2_surge_model.py          # Figures 4–9  (no data needed)
python part1_hazard_map_validation.py # Figures 1–3  (needs shapefiles)
python animate.py                     # anim_surge_odette.*, anim_validation_basin.*
```

**Skip the slow / data-dependent steps:**

```bash
python run_all.py --skip-part1        # physics + animations only
python run_all.py --skip-animations   # figures only, faster
```

## Outputs

Written to `OUT_DIR` (default `outputs/`):

| File | From | Figure |
|---|---|---|
| `fig1_severity_gradient.png` | Part 1 | 1 — damage severity vs flood-zone membership |
| `fig2_destroyed_clusters.png` | Part 1 | 2 — destroyed-building clusters vs coastline |
| `fig3_surge_hazard_map.png` | Part 1 | 3 — SSA4 surge hazard vs destroyed buildings |
| `fig4_transect.png` | Part 2 | 4 — idealized Cebu east-coast transect |
| `fig5_validation.png` | Part 2 | 5 — analytic wind-setup validation (~0.5% error) |
| `fig6_odette_slr.png` | Part 2 | 6 — surge under present vs +0.5 m / +1.0 m SLR |
| `fig7_timeseries.png` | Part 2 | 7 — surge build-up at the coast |
| `fig8_sensitivity.png` | Part 2 | 8 — sensitivity to wind speed and drag |
| `fig9_surge_budget.png` | Part 2 | 9 — wind setup vs total surge implied by damage |
| `anim_surge_odette.gif` / `.mp4` | animate | surge + velocity field under Odette wind |
| `anim_validation_basin.gif` / `.mp4` | animate | flat-basin convergence to analytic setup |

## Notes

- All spatial layers are reprojected to **EPSG:32651 (UTM zone 51N)** so every
  distance and area operation is in metres.
- The physical model is intentionally minimal (1D wind setup only). It is
  validated two independent ways and is meant to quantify the wind-setup share
  of the surge, not to hindcast the event.
