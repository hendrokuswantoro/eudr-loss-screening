# Copyright (c) 2026 Hendro Kuswantoro
import numpy as np

from forestscreen import screening as s


def test_loss_after_excludes_cutoff_year():
    assert s.loss_after(np.array([0, 19, 20, 21, 25]), 2020).tolist() == [False, False, False, True, True]


def test_standing_tree_cover_needs_all_three_conditions():
    canopy, loss = np.array([80, 80, 80, 10, 80]), np.array([0, 20, 21, 0, 0])
    tree = np.array([True, True, True, True, False])
    assert s.standing_tree_cover(canopy, loss, tree, 30, 2020).tolist() == [True, False, True, False, False]


def test_patches_join_diagonals_and_drop_small_ones():
    mask = np.zeros((6, 6), bool)
    mask[0, 0] = mask[1, 1] = mask[2, 2] = mask[5, 5] = True
    labels, area = s.patches_at_least(mask, 0.27, 0.09)
    assert labels.max() == 1 and labels[5, 5] == 0
    assert np.allclose(area, [0.27])


def test_patches_empty_mask():
    labels, area = s.patches_at_least(np.zeros((3, 3), bool), 0.5, 0.09)
    assert labels.max() == 0 and area.size == 0


def test_palm_age_ignores_replanted_and_missing_years():
    age = s.palm_age_at_loss(np.array([24, 21, 23, 0]), np.array([1997, 2022, 0, 1997]), np.ones(4, bool))
    assert age.tolist() == [27]


def test_normalized_difference_handles_zero_sum():
    out = s.normalized_difference(np.array([3, 0]), np.array([1, 0]))
    assert out[0] == 0.5 and np.isnan(out[1])
