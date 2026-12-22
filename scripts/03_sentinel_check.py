# Copyright (c) 2026 Hendro Kuswantoro
"""Independent check: Sentinel-2 NBR change (2020 to 2025) per screening class."""
import json
import pathlib
import re
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.windows import from_bounds

from forestscreen import config as c
from forestscreen import screening as s

BOUNDS = (c.GRID_WEST, c.GRID_NORTH - c.HEIGHT * c.PIXEL_M, c.GRID_WEST + c.WIDTH * c.PIXEL_M, c.GRID_NORTH)
CLEAR_SCL = (4, 5, 6, 7)


def read_band(job):
    scene, band = job
    year, month = re.search(r"_(\d{4})(\d{2})\d{2}_", scene).groups()
    path = c.SENTINEL.format(year=year, month=int(month), scene=scene, band=band)
    with rasterio.open(path) as src:
        # Same UTM zone as the grid, so a windowed read resampled to 30 m is enough.
        return src.read(1, window=from_bounds(*BOUNDS, src.transform), out_shape=(c.HEIGHT, c.WIDTH),
                        resampling=Resampling.nearest if band == "SCL" else Resampling.average)


def composite(scenes):
    bands = ("B04", "B08", "B12", "SCL")
    with ThreadPoolExecutor(8) as pool:
        data = list(pool.map(read_band, [(sc, b) for sc in scenes for b in bands]))
    stack = {b: [] for b in bands[:3]}
    for i in range(len(scenes)):
        red, nir, swir, scl = data[i * 4:i * 4 + 4]
        clear = np.isin(scl, CLEAR_SCL) & (red > 0)
        for b, a in zip(bands, (red, nir, swir)):
            stack[b].append(np.where(clear, a, np.nan).astype("float32"))
    with np.errstate(all="ignore"):
        return {b: np.nanmedian(np.stack(v), axis=0) for b, v in stack.items()}


def main():
    before, after = composite(c.SCENES_2020), composite(c.SCENES_2025)
    np.savez_compressed("data/sentinel.npz", **{f"{b}_2020": v for b, v in before.items()},
                        **{f"{b}_2025": v for b, v in after.items()})
    change = s.normalized_difference(after["B08"], after["B12"]) - s.normalized_difference(before["B08"], before["B12"])

    z = np.load("data/layers.npz")
    loss_year, palm = z["loss_year"], z["palm"] > 0
    standing = s.standing_tree_cover(z["canopy_2000"], loss_year, z["worldcover_2020"] == c.WORLDCOVER_TREE,
                                     c.MIN_CANOPY, c.CUTOFF_YEAR)
    labels, _ = s.patches_at_least(standing & s.loss_after(loss_year, c.CUTOFF_YEAR) & ~palm,
                                   c.MIN_PATCH_HA, c.PIXEL_HA)
    classes = {"stable standing tree cover": standing & (loss_year == 0) & ~palm}
    classes |= {f"candidate loss {y}": (labels > 0) & (loss_year == y - 2000) for y in range(2021, 2026)}
    result = {}
    for name, mask in classes.items():
        v = change[mask & np.isfinite(change)]
        result[name] = {"pixels": int(v.size), "clear_share": round(v.size / max(int(mask.sum()), 1), 2),
                        "median_dNBR": round(float(np.median(v)), 3),
                        "share_drop_gt_0.1": round(float((v < -0.1).mean()), 3)}
    pathlib.Path("outputs/sentinel_check.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
