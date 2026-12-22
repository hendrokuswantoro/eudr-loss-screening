# Copyright (c) 2026 Hendro Kuswantoro
"""Figures: screening map, loss funnel, yearly chart and before/after image chips."""
import json
import pathlib
from concurrent.futures import ThreadPoolExecutor

import geopandas as gpd
import matplotlib
import numpy as np
import rasterio
from matplotlib import pyplot as plt
from matplotlib.patches import Patch
from rasterio.windows import from_bounds

from forestscreen import config as c

matplotlib.use("Agg")
plt.rcParams.update({"font.family": "Carlito", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
PALM, OTHER, CANDIDATE, INK = "#E3A857", "#A9B4BF", "#B3261E", "#1F2933"
EXTENT = (c.GRID_WEST / 1000, (c.GRID_WEST + c.WIDTH * c.PIXEL_M) / 1000,
          (c.GRID_NORTH - c.HEIGHT * c.PIXEL_M) / 1000, c.GRID_NORTH / 1000)
BEFORE, AFTER = c.SCENES_2020[2], c.SCENES_2025[0]
CHIP_M = 1500


def screening_map(gdf):
    z = np.load("data/layers.npz")
    palm, loss = z["palm"] > 0, z["loss_year"] > c.CUTOFF_YEAR - 2000
    tree = z["worldcover_2020"] == c.WORLDCOVER_TREE
    rgb = np.full(loss.shape + (3,), 1.0)
    for mask, colour in ((tree, "#E4EDE2"), (palm, "#F7E9CF"), (loss & ~palm, OTHER), (loss & palm, PALM)):
        rgb[mask] = matplotlib.colors.to_rgb(colour)
    fig, ax = plt.subplots(figsize=(7.6, 7.3))
    ax.imshow(rgb, extent=EXTENT, interpolation="none")
    km = gdf.copy()
    km.geometry = km.scale(0.001, 0.001, origin=(0, 0))
    km.plot(ax=ax, color=CANDIDATE, edgecolor=CANDIDATE, linewidth=0.5)
    ax.set(xlabel="Easting (km)", ylabel="Northing (km)", aspect="equal")
    ax.ticklabel_format(useOffset=False, style="plain")
    x0, y0 = EXTENT[0] + 2, EXTENT[2] + 2
    ax.plot([x0, x0 + 10], [y0, y0], color=INK, lw=3)
    ax.text(x0 + 5, y0 + .7, "10 km", ha="center")
    ax.annotate("N", (EXTENT[1] - 2, EXTENT[3] - 1.5), (EXTENT[1] - 2, EXTENT[3] - 6), ha="center", weight="bold",
                arrowprops={"arrowstyle": "-|>", "color": INK})
    ax.legend(handles=[Patch(color=CANDIDATE, label="Candidate for verification"),
                       Patch(color=PALM, label="Loss inside mapped oil palm"), Patch(color=OTHER, label="Other loss"),
                       Patch(color="#F7E9CF", label="Oil palm 2021, no loss"),
                       Patch(color="#E4EDE2", label="Other tree cover 2020")],
              loc="upper center", bbox_to_anchor=(.5, -.09), ncol=3, frameon=False, fontsize=10)
    fig.savefig("docs/fig_map.png", dpi=200, bbox_inches="tight")


def funnel(s):
    labels = ["All tree cover loss, 2021–2025", "In tree cover standing since 2000", "Outside mapped oil palm",
              "In patches of at least 0.5 ha"]
    values = [s[k] for k in ("step1_all_loss_ha", "step2_loss_in_standing_tree_cover_ha",
                             "step3_outside_oil_palm_ha", "step4_patches_ge_min_ha")]
    fig, ax = plt.subplots(figsize=(7.2, 2.3))
    ax.barh(labels, values, color=[OTHER, OTHER, OTHER, CANDIDATE], height=.62)
    for i, v in enumerate(values):
        ax.text(v + 350, i, f"{v:,.0f} ha", va="center", weight="bold", color=INK)
    ax.invert_yaxis(); ax.set_xlim(0, 37000); ax.xaxis.set_visible(False)
    ax.spines[["bottom", "left"]].set_visible(False); ax.tick_params(length=0)
    fig.savefig("docs/fig_funnel.png", dpi=200, bbox_inches="tight")


def yearly(s):
    d = s["loss_by_year_ha"]
    fig, ax = plt.subplots(figsize=(7.2, 2.7))
    base = np.zeros(len(d))
    for key, colour, label in (("oil_palm", PALM, "Inside mapped oil palm"), ("other", OTHER, "Other loss"),
                               ("candidate", CANDIDATE, "Candidate")):
        v = np.array([y[key] for y in d.values()])
        ax.bar(list(d), v, bottom=base, color=colour, label=label, width=.62, edgecolor="white")
        base += v
    ax.set_ylabel("Loss (ha)"); ax.yaxis.set_major_formatter("{x:,.0f}")
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(.5, 1.2))
    fig.savefig("docs/fig_yearly.png", dpi=200, bbox_inches="tight")


def chip(job):
    scene, x, y = job
    year, month = scene.split("_")[2][:4], int(scene.split("_")[2][4:6])
    out = []
    for band, top in (("B12", 3500), ("B08", 4800), ("B04", 1600)):
        with rasterio.open(c.SENTINEL.format(year=year, month=month, scene=scene, band=band)) as src:
            a = src.read(1, window=from_bounds(x - CHIP_M, y - CHIP_M, x + CHIP_M, y + CHIP_M, src.transform),
                         out_shape=(300, 300), boundless=True)
        out.append(np.clip(a / top, 0, 1))
    return np.dstack(out)


def chips(gdf, sites, path, columns=1):
    """sites: list of (title, x, y); each site shows 2020 and 2025 side by side."""
    with ThreadPoolExecutor(8) as pool:
        images = list(pool.map(chip, [(sc, x, y) for _, x, y in sites for sc in (BEFORE, AFTER)]))
    rows = -(-len(sites) // columns)
    fig, axes = plt.subplots(rows, columns * 2, figsize=(columns * 5, rows * 2.7), squeeze=False)
    for i, (title, x, y) in enumerate(sites):
        for k, label in enumerate(("Jul 2020", "Jul 2025")):
            ax = axes[i // columns][(i % columns) * 2 + k]
            ax.imshow(images[i * 2 + k], extent=(x - CHIP_M, x + CHIP_M, y - CHIP_M, y + CHIP_M))
            gdf.cx[x - CHIP_M:x + CHIP_M, y - CHIP_M:y + CHIP_M].boundary.plot(ax=ax, color="white", lw=.9)
            ax.set(xlim=(x - CHIP_M, x + CHIP_M), ylim=(y - CHIP_M, y + CHIP_M), xticks=[], yticks=[],
                   xlabel="", ylabel="")
            ax.set_title(f"{title} · {label}", fontsize=10, loc="left")
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")


def main():
    s = json.loads(pathlib.Path("outputs/summary.json").read_text())
    gdf = gpd.read_file("outputs/candidate_patches.gpkg")
    screening_map(gdf); funnel(s); yearly(s)
    centre = gdf.representative_point()
    top = [(f"#{r.rank} {r.area_ha} ha", p.x, p.y) for r, p in zip(gdf.head(12).itertuples(), centre)]
    chips(gdf, [("Estate replanting", 499980, 9576420), ("Candidate #8", top[7][1], top[7][2])],
          "docs/fig_examples.png", columns=2)


if __name__ == "__main__":
    main()
