# EUDR Loss Screening, South Sumatra

How much of the tree cover loss recorded after 31 December 2020 in an oil palm landscape could really be deforestation, and how much is plantation replanting?

This study screens public satellite datasets for a 277,000 ha area around Ogan Komering Ilir, South Sumatra, Indonesia, and returns a ranked list of patches to verify.

![Screening funnel](docs/fig_funnel.png)

## Result

| Step | Area (ha) |
|---|---:|
| 1. All Hansen tree cover loss, 2021–2025 | 32,159 |
| of which inside mapped oil palm | 20,655 (64%) |
| 2. Loss in tree cover standing since 2000 (canopy ≥ 30%, no loss to 2020, tree cover in WorldCover 2020) | 21,472 |
| of which inside mapped oil palm | 17,423 (81%) |
| 3. Outside mapped oil palm | 4,049 |
| 4. In patches of at least 0.5 ha (1,889 patches) | **3,036** |

- **The usual baseline fails here.** "Standing since 2000, then lost" looks like deforestation, but 81% of it lies inside mapped oil palm, most of which was already planted by 2000.
- **The loss pattern fits replanting.** Median palm age at the time of loss is 27 years, and 82% of it was at least 20 years old.
- **The 3,036 ha are candidates, not confirmed deforestation.** Rubber, wood plantations, and mixed gardens can still be among them.

![Map](docs/fig_map.png)

![Examples](docs/fig_examples.png)

Sentinel-2 false colour (B12, B8, B4). Left pair: estate blocks cleared around a village. Right pair: candidate patch #8 (16 ha). White outlines are candidates.

## Plot-level check in PostGIS

`sql/plot_check.sql` takes plot polygons and returns one status per plot, using spatial indexes, a geometry validity check, and overlap areas. It was run on 2,756 hypothetical 4 ha plots placed every 1 km (not real farms):

| Status | Plots |
|---|---:|
| No loss detected | 1,720 |
| Loss outside baseline | 534 |
| Likely replanting | 301 |
| **Verify** | **201** |

Field definitions, rules, and the reasons for choosing each dataset are in [docs/METADATA.md](docs/METADATA.md).

## Data

| Dataset | Use | Native resolution |
|---|---|---|
| [Hansen Global Forest Change v1.13](https://glad.earthengine.app/view/global-forest-change) | Canopy cover 2000, loss year 2001–2025 | 30 m |
| [ESA WorldCover 2020 v100](https://esa-worldcover.org) | Tree cover in 2020 | 10 m |
| [Global Oil Palm v1.2, Descals et al. 2024](https://zenodo.org/records/13379129) | Oil palm extent to 2021 and planting year | 10 m / 30 m |
| Sentinel-2 L2A (AWS open data), tile 48MVA | Independent check, 2020 and 2025 | 10–20 m |

Everything is aligned to one 30 m grid in **EPSG:32748** (WGS 84 / UTM 48S). Study area: 104.60–105.08° E, 4.10–3.63° S. It is a bounding box, not an administrative boundary.

## Checks

- **Sentinel-2.** Median NBR change from 2020 to 2025 is 0.00 in stable tree cover and −0.25 in candidates lost in 2025. The signal weakens for older loss (−0.16 in 2024, close to zero in 2021), consistent with regrowth or replanting. See `outputs/sentinel_check.json`.
- **Sensitivity.** Changing canopy (10–50%) and patch size (0.5–5 ha) moves the final figure between 590 and 3,624 ha. See `outputs/summary.json`.
- **Tests.** Six unit tests cover the screening logic and one PostGIS test covers the plot rules. GitHub Actions runs them with linting on every push.

## Limitations

- Areas are pixel counts. The Hansen authors advise a probability sample for reportable area estimates and warn against comparing single years.
- Oil palm is mapped to 2021, so later planting is not masked. The palm map has its own errors, which can leave false candidates or hide real ones.
- Canopy ≥ 30% in 2000 is a proxy, not the EUDR forest definition. Forest that regrew after 2000 is not in the baseline.
- The JRC Global Forest Cover 2020 map is the natural next check. Its download server was unavailable when this was run (22 December 2026), so `gee/jrc_cross_check.js` is provided for Earth Engine and **has not been run yet**.
- This is a screening exercise, not a legal compliance assessment.

## Reproduce

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export PYTHONPATH=.
python scripts/01_prepare.py          # downloads about 300 MB, checks MD5, aligns the layers
python scripts/02_screen.py           # summary.json, candidate_patches.csv and .gpkg
python scripts/03_sentinel_check.py   # Sentinel-2 NBR check
python scripts/04_figures.py
export DATABASE_URL=postgresql://user:password@localhost/eudr   # PostgreSQL with PostGIS
python scripts/05_plot_check.py       # plot_check_summary.csv
python -m pytest -q
```

Figures use the Carlito font; matplotlib falls back to its default if it is missing.

## Credits

Hansen et al. (2013), *Science* 342, 850–853, CC BY 4.0, source: Hansen/UMD/Google/USGS/NASA. Descals et al. (2024), *Earth System Science Data* 16, 5111–5129. © ESA WorldCover project 2020, contains modified Copernicus Sentinel data (2020). Contains modified Copernicus Sentinel data (2020, 2025).

Built with AI-assisted coding (Claude). Copyright (c) 2026 Hendro Kuswantoro. MIT License.
