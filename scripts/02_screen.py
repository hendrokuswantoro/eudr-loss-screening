# Copyright (c) 2026 Hendro Kuswantoro
"""Screen post-2020 loss step by step and export candidate patches for verification."""
import json
import pathlib

import geopandas as gpd
import numpy as np
from rasterio.features import shapes
from shapely.geometry import shape

from forestscreen import config as c
from forestscreen import screening as s


def main():
    out = pathlib.Path("outputs")
    z = np.load("data/layers.npz")
    loss_year, canopy, palm = z["loss_year"], z["canopy_2000"], z["palm"] > 0
    tree_2020 = z["worldcover_2020"] == c.WORLDCOVER_TREE
    loss = s.loss_after(loss_year, c.CUTOFF_YEAR)
    ha = lambda m: round(float(m.sum()) * c.PIXEL_HA, 2)

    standing = s.standing_tree_cover(canopy, loss_year, tree_2020, c.MIN_CANOPY, c.CUTOFF_YEAR)
    candidate = standing & loss & ~palm
    labels, area = s.patches_at_least(candidate, c.MIN_PATCH_HA, c.PIXEL_HA)
    age = s.palm_age_at_loss(np.where(loss, loss_year, 0), z["palm_planting_year"], palm)

    summary = {
        "study_area_ha": ha(np.ones_like(loss)),
        "oil_palm_2021_ha": ha(palm),
        "step1_all_loss_ha": ha(loss),
        "step1_loss_in_oil_palm_ha": ha(loss & palm),
        "step2_loss_in_standing_tree_cover_ha": ha(loss & standing),
        "step2_of_which_oil_palm_ha": ha(loss & standing & palm),
        "step3_outside_oil_palm_ha": ha(candidate),
        "step4_patches_ge_min_ha": round(float(area.sum()), 1),
        "step4_patch_count": int(area.size),
        "palm_age_at_loss_median": float(np.median(age)),
        "palm_age_at_loss_share_ge_20": round(float((age >= 20).mean()), 3),
        "loss_by_year_ha": {2000 + y: {"oil_palm": ha((loss_year == y) & palm),
                                       "other": ha((loss_year == y) & ~palm & (labels == 0)),
                                       "candidate": ha((loss_year == y) & (labels > 0))}
                            for y in range(c.CUTOFF_YEAR - 1999, c.LAST_YEAR - 1999)},
        "sensitivity_step4_ha": {},
    }
    for canopy_min in (10, 30, 50):
        base = s.standing_tree_cover(canopy, loss_year, tree_2020, canopy_min, c.CUTOFF_YEAR)
        for patch_min in (0.5, 1.0, 5.0):
            _, a = s.patches_at_least(base & loss & ~palm, patch_min, c.PIXEL_HA)
            summary["sensitivity_step4_ha"][f"canopy>={canopy_min}%, patch>={patch_min}ha"] = round(float(a.sum()), 1)

    rows = [(int(v), shape(g)) for g, v in
            shapes(labels.astype("int32"), mask=labels > 0, transform=c.TRANSFORM, connectivity=8)]
    gdf = gpd.GeoDataFrame({"patch_id": [r[0] for r in rows]}, geometry=[r[1] for r in rows], crs=c.CRS)
    gdf["area_ha"] = gdf.area.div(10_000).round(2)
    flat, years = labels.ravel(), loss_year.ravel()
    order = np.argsort(flat, kind="stable")
    groups = np.split(years[order], np.searchsorted(flat[order], np.arange(1, area.size + 1)))[1:]
    first, last = [2000 + int(g.min()) for g in groups], [2000 + int(g.max()) for g in groups]
    gdf["first_loss"] = [first[i - 1] for i in gdf.patch_id]
    gdf["last_loss"] = [last[i - 1] for i in gdf.patch_id]
    centre = gdf.representative_point().to_crs(4326)
    gdf["lon"], gdf["lat"] = centre.x.round(5), centre.y.round(5)
    gdf = gdf.sort_values("area_ha", ascending=False).reset_index(drop=True)
    gdf.insert(0, "rank", gdf.index + 1)

    gdf.to_file(out / "candidate_patches.gpkg", driver="GPKG")
    gdf.drop(columns="geometry").to_csv(out / "candidate_patches.csv", index=False)
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
