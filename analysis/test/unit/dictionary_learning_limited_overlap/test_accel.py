"""Acceleration helpers: C gap filter and multi-GPU explain smoke."""

from __future__ import annotations

import numpy as np

from analysis.dictionary_learning_limited_overlap import accel


def test_gap_prefilter_masks_close_runner_up():
    stacked = np.array(
        [
            [0.90, 0.50, 0.20],
            [0.85, 0.10, 0.05],
        ],
        dtype=np.float64,
    )
    accel.gap_prefilter_inplace(stacked, gap=0.1, runner_shift=0)
    # At t=0: 0.90 - 0.85 = 0.05 < 0.1 → motif0 masked; motif1: 0.85-0.90 < 0 → masked
    assert not np.isfinite(stacked[0, 0])
    assert not np.isfinite(stacked[1, 0])
    # At t=1: 0.50 - 0.10 = 0.40 >= 0.1 → keep motif0; motif1 margin negative → mask
    assert np.isfinite(stacked[0, 1])
    assert not np.isfinite(stacked[1, 1])


def test_greedy_place_window_non_overlap():
    fraction = np.full((2, 20), -np.inf, dtype=np.float64)
    explained = np.zeros((2, 20), dtype=np.float64)
    fraction[0, 2] = 0.9
    explained[0, 2] = 0.9
    fraction[1, 10] = 0.8
    explained[1, 10] = 0.8
    widths = np.array([5, 5], dtype=np.int32)
    placed = accel.greedy_place_window(fraction, explained, widths, k_cover=1, eps=0.0)
    assert len(placed) == 2
    assert placed[0][:2] == (0, 2)
    assert placed[1][:2] == (1, 10)


def test_gpu_count_nonnegative():
    assert accel.gpu_count() >= 0
