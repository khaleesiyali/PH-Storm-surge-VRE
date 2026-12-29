# One Map Is Not Enough

Testing Philippine hazard maps against the damage Typhoon Odette (Rai) caused in Metro Cebu in December 2021.

By Eleale Nusi Tee, Waseda University.

**Question:** do official flood and storm-surge maps match where buildings were actually destroyed?

![Flood zones and damaged buildings](figures/fig1_overlay_map.png)

## Main findings

- **The flood map worked on one side of the strait and missed the other.** 68.8% of destroyed buildings on the Cebu City side were inside a mapped flood zone (44 of 64), against 2.8% on Mactan Island (16 of 563).
- **Destruction was concentrated at the shoreline.** 84.5% of destroyed buildings were within 150 m of the coast, against 35.0% of buildings graded "Damaged".
- **The lowest surge advisory separated destruction best.** SSA1 (surge up to 2 m) held 40.0% of destroyed buildings but 7.8% of damaged ones. SSA4 (above 4 m) held 74.2% and 55.6%.
- **Wind alone does not explain the surge.** A one-dimensional model gives about 1.1 m of wind setup, roughly 45% of the 2.54 m maximum surveyed elsewhere on Cebu Island (Esteban et al., 2023).

Share of buildings inside each hazard layer:

| Layer | No visible damage | Possibly damaged | Damaged | Destroyed |
|---|---|---|---|---|
| Flood, 100-year | 30.9% | 42.3% | 35.4% | 9.6% |
| SSA1 (up to 2 m) | 0.8% | 4.6% | 7.8% | 40.0% |
| SSA2 (up to 3 m) | 1.8% | 12.0% | 21.2% | 54.9% |
| SSA3 (up to 4 m) | 7.8% | 40.6% | 39.1% | 66.7% |
| SSA4 (above 4 m) | 26.7% | 69.4% | 55.6% | 74.2% |

![Storm-surge advisories and destroyed buildings](figures/fig3_surge_haz_destroyed.png)

## Limits

- One storm and one metropolitan area.
- All 1,481 undamaged buildings come from OpenStreetMap, while 88% of damaged ones were drawn from satellite images. Comparisons between damage grades are safer than comparisons with undamaged buildings.
- The surge model is idealised. It is not a simulation of Odette.
- The results show where damage and hazard zones coincide, not what caused each building to fail.

## Files

| File | What it does |
|---|---|
| `part1_hazard_map_validation.py` | Compares the maps with the damage data. Prints every Part 1 number and draws the three maps |
| `part2_surge_model.py` | Runs and checks the surge model, and draws the model figures |
| `swe.py` | The one-dimensional shallow-water solver |
| `animate.py` | Makes the surge animations |
| `config.py` | File paths and shared settings |
| `results_by_grade.csv` | Share of buildings inside each layer, by damage grade and side of the strait |
| `figures/` | The figures used in the paper |

## Run it

Python 3.10 or later:

```bash
pip install -r requirements.txt
python part2_surge_model.py            # needs no data
python part1_hazard_map_validation.py  # needs the data below
python run_all.py                      # everything, including animations
```

Results are written to `outputs/`. If GeoPandas fails to install with pip, use `conda install -c conda-forge geopandas`. MP4 animations need FFmpeg; GIFs do not.

## Data

The map data is not included. Download it from the sources and arrange it like this, keeping each `.shp` with its companion files:

```
data/
├── cebu-odette-vector/   EMSR556_AOI02_GRA_PRODUCT_builtUpP_r1_v1.shp
│                         EMSR556_AOI02_GRA_PRODUCT_hydrographyL_r1_v1.shp
├── 100yrsCebu/           PH072200000_FH_100yr.shp
├── CebuSSA1/             Cebu_StormSurge_SSA1.shp
├── CebuSSA2/             Cebu_StormSurge_SSA2.shp
├── CebuSSA3/             Cebu_StormSurge_SSA3.shp
└── CebuSSA4/             Cebu_StormSurge_SSA4.shp
```

- Building damage: Copernicus Emergency Management Service, activation [EMSR556](https://mapping.emergency.copernicus.eu/activations/EMSR556/), area 02
- Flood and storm-surge maps: [Project NOAH](https://noah.up.edu.ph/), University of the Philippines

## Reference

Esteban, M., et al. (2023). Field Survey of 2021 Typhoon Rai (Odette) in the Philippines. *Journal of Coastal and Riverine Flood Risk*, 1. https://doi.org/10.48438/jcrfr.2023.0001
