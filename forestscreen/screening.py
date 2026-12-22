# Copyright (c) 2026 Hendro Kuswantoro
"""Pure array functions, independent of the study area and of file access."""
import numpy as np
from scipy import ndimage

EIGHT_CONNECTED = np.ones((3, 3), dtype=int)


def loss_after(loss_year, cutoff_year):
    """Hansen loss year is coded 1..n for 2001..2000+n, 0 = no loss."""
    return loss_year > cutoff_year - 2000


def standing_tree_cover(canopy_2000, loss_year, tree_2020, min_canopy, cutoff_year):
    """Tree cover present in 2000, not lost up to the cutoff, and still mapped as trees in 2020."""
    lost_before = (loss_year > 0) & (loss_year <= cutoff_year - 2000)
    return (canopy_2000 >= min_canopy) & ~lost_before & tree_2020


def patches_at_least(mask, min_ha, pixel_ha):
    """Label 8-connected patches and drop the ones smaller than min_ha."""
    labels, _ = ndimage.label(mask, structure=EIGHT_CONNECTED)
    area = np.bincount(labels.ravel()) * pixel_ha
    keep = area >= min_ha - 1e-9
    keep[0] = False
    renumber = np.where(keep, np.cumsum(keep), 0)
    return renumber[labels], area[keep]


def palm_age_at_loss(loss_year, planting_year, palm):
    """Age in years of oil palm when the loss was detected; planting years after the loss are ignored."""
    valid = palm & (loss_year > 0) & (planting_year > 0)
    age = 2000 + loss_year[valid].astype(int) - planting_year[valid].astype(int)
    return age[age >= 0]


def normalized_difference(a, b):
    a, b = a.astype("float32"), b.astype("float32")
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(a + b > 0, (a - b) / (a + b), np.nan)
