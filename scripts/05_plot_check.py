# Copyright (c) 2026 Hendro Kuswantoro
"""Load loss polygons and demo plots into PostGIS, then run sql/plot_check.sql.

The plots are hypothetical 4 ha squares on a 1 km grid. Replace them with real plot boundaries.
Needs DATABASE_URL, for example postgresql://user:password@localhost/eudr.
"""
import csv
import os
import pathlib

import numpy as np
import psycopg
from rasterio.features import shapes
from shapely.geometry import box, shape

from forestscreen import config as c
from forestscreen import screening as s

PLOT_M, SPACING_M = 200, 1000
CLASSES = {1: "candidate", 2: "oil_palm", 3: "other"}
SRID = int(c.CRS.split(":")[1])


def loss_classes():
    z = np.load("data/layers.npz")
    loss_year, palm = z["loss_year"], z["palm"] > 0
    loss = s.loss_after(loss_year, c.CUTOFF_YEAR)
    standing = s.standing_tree_cover(z["canopy_2000"], loss_year, z["worldcover_2020"] == c.WORLDCOVER_TREE,
                                     c.MIN_CANOPY, c.CUTOFF_YEAR)
    labels, _ = s.patches_at_least(standing & loss & ~palm, c.MIN_PATCH_HA, c.PIXEL_HA)
    return np.select([labels > 0, loss & palm, loss], [1, 2, 3], 0).astype("uint8")


def demo_plots():
    east = range(c.GRID_WEST + 400, c.GRID_WEST + c.WIDTH * c.PIXEL_M - PLOT_M, SPACING_M)
    north = range(c.GRID_NORTH - 600, c.GRID_NORTH - c.HEIGHT * c.PIXEL_M, -SPACING_M)
    return [box(x, y, x + PLOT_M, y + PLOT_M) for y in north for x in east]


def main():
    classes = loss_classes()
    polygons = [(CLASSES[int(v)], shape(g).wkb) for g, v in
                shapes(classes, mask=classes > 0, transform=c.TRANSFORM, connectivity=4)]
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        db.execute("CREATE EXTENSION IF NOT EXISTS postgis")
        db.execute("DROP TABLE IF EXISTS plots, post2020_loss")
        db.execute(f"CREATE TABLE plots (plot_id int PRIMARY KEY, geom geometry(Polygon, {SRID}))")
        db.execute(f"CREATE TABLE post2020_loss (loss_class text, geom geometry(Polygon, {SRID}))")
        with db.cursor() as cur:
            cur.executemany("INSERT INTO plots VALUES (%s, ST_GeomFromWKB(%s, %s))",
                            [(i, p.wkb, SRID) for i, p in enumerate(demo_plots(), 1)])
            cur.executemany("INSERT INTO post2020_loss VALUES (%s, ST_GeomFromWKB(%s, %s))",
                            [(k, g, SRID) for k, g in polygons])
        db.execute(pathlib.Path("sql/plot_check.sql").read_text())
        rows = db.execute("""SELECT status, count(*), round(sum(plot_ha)), round(sum(candidate_ha), 1),
                                    round(sum(oil_palm_loss_ha), 1), round(sum(other_loss_ha), 1)
                             FROM plot_check GROUP BY status ORDER BY 2 DESC""").fetchall()
    header = ("status", "plots", "plot_ha", "candidate_ha", "oil_palm_loss_ha", "other_loss_ha")
    with open("outputs/plot_check_summary.csv", "w", newline="") as f:
        csv.writer(f).writerows([header, *rows])
    print(len(polygons), "loss polygons")
    for r in (header, *rows):
        print(*r, sep="\t")


if __name__ == "__main__":
    main()
