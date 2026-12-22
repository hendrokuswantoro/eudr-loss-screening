# Metadata

Common to all outputs: CRS EPSG:32748 (WGS 84 / UTM 48S), 30 m analysis grid, loss period 2021–2025, areas in hectares, produced 22 December 2026.

## outputs/candidate_patches.gpkg and .csv

Loss patches of at least 0.5 ha, outside mapped oil palm, in tree cover standing from 2000 to 2020. Suitable working scale about 1:50,000. Not for legal boundaries.

| Field | Type | Unit | Description |
|---|---|---|---|
| rank | integer | – | Order by area, 1 = largest |
| patch_id | integer | – | Label from the 8-connected component analysis |
| area_ha | decimal | ha | Polygon area in EPSG:32748 |
| first_loss, last_loss | integer | year | Earliest and latest Hansen loss year in the patch |
| lon, lat | decimal | degree, EPSG:4326 | Point inside the patch |

## outputs/plot_check_summary.csv

Result of `sql/plot_check.sql` on 2,756 **hypothetical** 4 ha plots placed every 1 km. The plots are not real farms.

| Status | Rule, in order |
|---|---|
| fix geometry | Plot polygon is invalid |
| verify | Any overlap with a candidate patch |
| likely replanting | Loss only inside mapped oil palm, or with other loss |
| loss outside baseline | Loss outside oil palm that did not meet the baseline or the minimum patch size |
| no loss detected | No Hansen loss in 2021–2025 |

## Source selection

| Need | Chosen | Reason | Known weakness |
|---|---|---|---|
| Annual loss to 2025 | Hansen GFC v1.13 | Annual, global, 30 m | Gross loss only; years not fully comparable |
| Tree cover in 2020 | ESA WorldCover 2020 | 10 m, right year | Tree class includes oil palm, rubber, and wood plantations |
| Commodity mask | Global Oil Palm v1.2 | 10 m extent with planting year | Ends in 2021 |
| Forest in 2020 | JRC GFC2020 v4 (pending) | Follows the EUDR forest definition | Download server unavailable on the run date |
