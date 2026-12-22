# Copyright (c) 2026 Hendro Kuswantoro
"""Download the source layers and align them to one 30 m grid (EPSG:32748)."""
import hashlib
import pathlib
import urllib.request

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT

from forestscreen import config as c

DATA = pathlib.Path("data")


def read_aligned(path, resampling):
    with rasterio.open(path) as src, WarpedVRT(
        src, crs=c.CRS, transform=c.TRANSFORM, width=c.WIDTH, height=c.HEIGHT, resampling=resampling
    ) as vrt:
        return vrt.read(1)


def fetch_palm(layer):
    target = DATA / f"palm_{layer}.zip"
    if not target.exists():
        urllib.request.urlretrieve(c.PALM_URL.format(layer=layer), target)
    if hashlib.md5(target.read_bytes()).hexdigest() != c.PALM_MD5[layer]:
        raise ValueError(f"Checksum mismatch for {target}; delete it and retry")
    return f"/vsizip/{target}/GlobalOilPalm_OP-{layer}_{c.PALM_CELL}.tif"


def main():
    DATA.mkdir(exist_ok=True)
    # Categorical 10 m layers take the majority class; 30 m layers take the nearest pixel.
    worldcover = np.maximum.reduce(
        [read_aligned(c.WORLDCOVER.format(tile=t), Resampling.mode) for t in c.WORLDCOVER_TILES])
    layers = {
        "loss_year": read_aligned(c.HANSEN.format(layer="lossyear"), Resampling.nearest),
        "canopy_2000": read_aligned(c.HANSEN.format(layer="treecover2000"), Resampling.nearest),
        "worldcover_2020": worldcover,
        "palm": read_aligned(fetch_palm("extent"), Resampling.mode),
        "palm_planting_year": read_aligned(fetch_palm("YoP"), Resampling.nearest),
    }
    np.savez_compressed(DATA / "layers.npz", **layers)
    print({k: v.shape for k, v in layers.items()})


if __name__ == "__main__":
    main()
