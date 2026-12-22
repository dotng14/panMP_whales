"""Novelty vs background + diversity vs learned placement gates."""

from __future__ import annotations

import numpy as np

from analysis.dictionary_learning_limited_overlap.learn import (
    Motif,
    Placement,
    _apply_tau,
    _drop_small,
    _filter_rank_seeds_by_birth,
    _max_learned_affinity,
    _pursuit,
    _rebuild,
    _seed_novelty_delta,
    build_length_stats_motifs,
    gap_violation_stats_from_maps,
)


def _unit(patch: np.ndarray) -> np.ndarray:
    flat = np.asarray(patch, dtype=np.float64)
    n = float(np.linalg.norm(flat))
    return flat / n if n > 0 else flat


def test_pursuit_rejects_when_gap_too_small():
    rng = np.random.default_rng(0)
    f, t = 8, 40
    base = rng.normal(size=(f, 12))
    # Nearly identical motifs → small runner-up gap.
    a = _unit(base)
    b = _unit(base + 0.01 * rng.normal(size=base.shape))
    spec = np.zeros((f, t), dtype=np.float64)
    spec[:, 5 : 5 + 12] = a * 3.0
    windows = {"w0": spec}
    counts = {"w0": np.zeros(t, dtype=np.int32)}
    motifs = [
        Motif(motif_id=100, data=a, window_id="seed", t_start=0),
        Motif(motif_id=101, data=b, window_id="seed", t_start=0),
    ]
    # Only motif 100 may win; motif 101 remains as a near-equal runner-up.
    kept = _pursuit(
        motifs,
        windows,
        counts,
        k=1,
        eps=0.01,
        gap=0.1,
        runner_shift=3,
        accept_ids={100},
        tau_bg=0.0,
    )
    assert kept == []


def test_pursuit_accepts_when_gap_large():
    rng = np.random.default_rng(1)
    f, t = 8, 40
    signal = _unit(rng.normal(size=(f, 12)))
    noise = _unit(rng.normal(size=(f, 12)))
    spec = np.zeros((f, t), dtype=np.float64)
    spec[:, 5 : 5 + 12] = signal * 4.0
    windows = {"w0": spec}
    counts = {"w0": np.zeros(t, dtype=np.int32)}
    motifs = [
        Motif(motif_id=100, data=signal, window_id="seed", t_start=0),
        Motif(motif_id=101, data=noise, window_id="seed", t_start=0),
    ]
    kept = _pursuit(
        motifs, windows, counts, k=1, eps=0.01, gap=0.1, runner_shift=3, tau_bg=0.0
    )
    assert len(kept) >= 1
    assert kept[0].motif_id == 100
    assert all(p.unexplained < 1.0 for p in kept)


def test_build_length_stats_and_frozen_across_refine():
    rng = np.random.default_rng(2)
    f, w_min, w_max = 6, 8, 12
    spec = rng.normal(size=(f, 200))
    # Legacy truncate mode: shorter widths are leading truncations of W_max.
    stats = build_length_stats_motifs(
        {"w0": spec},
        w_min=w_min,
        w_max=w_max,
        n_components=2,
        n_min=5,
        normalize_patches=True,
        stride=1,
        max_patches=None,
        rng=0,
        per_width=False,
    )
    assert len(stats) == w_max - w_min + 1
    by_id = {m.motif_id: m for m in stats}
    assert set(by_id) == set(range(w_min, w_max + 1))
    atom = by_id[w_max]
    assert atom.is_length_stats
    assert atom.frozen
    assert atom.width == w_max
    short = by_id[w_min]
    assert short.width == w_min
    trunc = np.asarray(atom.data[..., :w_min], dtype=np.float64)
    for i in range(trunc.shape[0]):
        n = float(np.linalg.norm(trunc[i]))
        if n > 0:
            trunc[i] = trunc[i] / n
    assert np.allclose(short.data, trunc)
    mean0 = np.array(atom.mean, copy=True)
    data0 = np.array(atom.data, copy=True)

    per_w = build_length_stats_motifs(
        {"w0": spec},
        w_min=w_min,
        w_max=w_max,
        n_components=2,
        n_min=5,
        normalize_patches=True,
        stride=1,
        max_patches=None,
        rng=0,
        per_width=True,
    )
    assert len(per_w) == w_max - w_min + 1
    assert all(m.frozen and m.width == m.motif_id for m in per_w)

    learned = Motif(
        motif_id=100,
        data=_unit(rng.normal(size=(f, w_max))),
        window_id="seed",
        t_start=0,
    )
    windows = {"w0": rng.normal(size=(f, 60))}
    placements = [
        Placement(motif_id=w_max, window_id="w0", t_start=2, amplitude=1.0, unexplained=0.1),
        Placement(motif_id=100, window_id="w0", t_start=20, amplitude=1.0, unexplained=0.1),
        Placement(motif_id=100, window_id="w0", t_start=35, amplitude=1.0, unexplained=0.1),
    ]
    motifs = [atom, learned]
    _rebuild(motifs, placements, windows, n_components=2, normalize_patches=True)
    assert np.allclose(atom.mean, mean0)
    assert np.allclose(atom.data, data0)

    dropped, kept_pl = _drop_small([atom], [], n_min=10)
    assert len(dropped) == 1
    assert dropped[0].motif_id == w_max

    survivors, kept2 = _apply_tau([atom, learned], placements, tau=0.05, n_min=10)
    assert any(m.motif_id == w_max for m in survivors)


def test_novelty_rejects_when_worse_than_same_width_background():
    from analysis.dictionary_learning_limited_overlap.learn import (
        _apply_novelty_and_diversity_masks,
    )

    w = 12
    bg = Motif(
        motif_id=w,
        data=np.ones((4, w), dtype=np.float64),
        window_id="length_stats",
        t_start=0,
        frozen=True,
    )
    learned = Motif(
        motif_id=100,
        data=np.ones((4, w), dtype=np.float64),
        window_id="seed",
        t_start=0,
    )
    bg_frac = np.array([0.80, 0.80, 0.80], dtype=np.float64)
    learned_frac = np.array([0.70, 0.74, 0.79], dtype=np.float64)
    _apply_novelty_and_diversity_masks(
        [(bg, bg_frac), (learned, learned_frac)],
        gap=0.0,
        runner_shift=0,
        tau_bg=0.05,
    )
    assert np.all(~np.isfinite(learned_frac))
    assert np.all(~np.isfinite(bg_frac))  # background blanked


def test_novelty_allows_when_better_than_background_even_if_bg_score_high():
    rng = np.random.default_rng(4)
    f, t, w = 8, 50, 12
    signal = _unit(rng.normal(size=(f, w)))
    bg = _unit(rng.normal(size=(f, w)))
    spec = np.zeros((f, t), dtype=np.float64)
    spec[:, 5 : 5 + w] = signal * 5.0
    motifs = [
        Motif(motif_id=w, data=bg, window_id="length_stats", t_start=0, frozen=True),
        Motif(motif_id=100, data=signal, window_id="seed", t_start=0),
    ]
    kept = _pursuit(
        motifs,
        {"w0": spec},
        {"w0": np.zeros(t, dtype=np.int32)},
        k=1,
        eps=0.01,
        gap=0.0,
        runner_shift=0,
        accept_ids={100},
        tau_bg=0.0,
    )
    assert any(p.motif_id == 100 for p in kept)


def test_background_never_accepted_even_with_accept_all():
    rng = np.random.default_rng(5)
    f, t, w = 8, 50, 12
    bg = _unit(rng.normal(size=(f, w)))
    learned = _unit(rng.normal(size=(f, w)))
    spec = np.zeros((f, t), dtype=np.float64)
    spec[:, 5 : 5 + w] = bg * 5.0
    motifs = [
        Motif(motif_id=w, data=bg, window_id="length_stats", t_start=0, frozen=True),
        Motif(motif_id=100, data=learned, window_id="seed", t_start=0),
    ]
    kept = _pursuit(
        motifs,
        {"w0": spec},
        {"w0": np.zeros(t, dtype=np.int32)},
        k=1,
        eps=0.01,
        gap=0.0,
        runner_shift=0,
        accept_ids={100},
        tau_bg=-1.0,  # novelty always passes
    )
    assert all(p.motif_id == 100 for p in kept)


def test_gap_violation_stats_split_novelty_and_diversity():
    frac = np.full((3, 30), -np.inf, dtype=np.float64)
    # rows: bg W=10, learned A, learned B
    frac[0, 5] = 0.80
    frac[1, 5] = 0.79  # novelty fail vs bg if tau_bg=0
    frac[2, 20] = 0.70
    frac[1, 20] = 0.705  # diversity fail vs learned if gap=0.01
    stats = gap_violation_stats_from_maps(
        {"w0": frac},
        motif_ids=[10, 100, 101],
        is_background=[True, False, False],
        widths=[10, 10, 10],
        gap=0.01,
        runner_shift=0,
        tau_bg=0.0,
    )
    assert stats["n_novelty_failures"] >= 1
    assert stats["n_diversity_failures"] >= 1


def test_birth_rejects_high_affinity_to_learned():
    rng = np.random.default_rng(11)
    f, w = 6, 10
    base = _unit(rng.normal(size=(f, w)))
    existing = Motif(motif_id=100, data=base, window_id="seed", t_start=0)
    near_dup = Motif(
        motif_id=200,
        data=_unit(base + 0.001 * rng.normal(size=(f, w))),
        window_id="seed",
        t_start=0,
    )
    assert _max_learned_affinity(near_dup, [existing]) > 0.85
    bg = Motif(
        motif_id=w,
        data=_unit(rng.normal(size=(f, w))),
        window_id="length_stats",
        t_start=0,
        frozen=True,
    )
    # Soft novelty so affinity is the rejecting gate.
    kept, stats = _filter_rank_seeds_by_birth(
        [(near_dup, near_dup.data * 2.0)],
        bg_by_width={w: bg},
        learned=[existing],
        tau_bg=-1.0,
        affinity_rho=0.85,
    )
    assert kept == []
    assert stats["n_reject_affinity"] == 1


def test_birth_rejects_low_novelty_delta():
    rng = np.random.default_rng(12)
    f, w = 6, 10
    signal = _unit(rng.normal(size=(f, w)))
    # Background equals the crop → e_bg ≈ 1; seed is orthogonal → e_seed ≈ 0.
    bg = Motif(
        motif_id=w,
        data=signal,
        window_id="length_stats",
        t_start=0,
        frozen=True,
        mean=None,
    )
    ortho = _unit(rng.normal(size=(f, w)))
    # Orthogonalize roughly against signal
    ortho = _unit(ortho - signal * float(np.sum(ortho * signal)))
    seed = Motif(motif_id=200, data=ortho, window_id="seed", t_start=0)
    patch = signal * 3.0
    delta = _seed_novelty_delta(patch, seed, {w: bg})
    assert delta < -0.05
    kept, stats = _filter_rank_seeds_by_birth(
        [(seed, patch)],
        bg_by_width={w: bg},
        learned=[],
        tau_bg=-0.05,
        affinity_rho=0.85,
    )
    assert kept == []
    assert stats["n_reject_novelty"] == 1


def test_local_uncovered_diversity_ignores_distant_committed():
    """On fully uncovered support, a distant committed atom must not veto a seed."""
    from analysis.dictionary_learning_limited_overlap.learn import (
        _apply_novelty_and_diversity_masks,
    )

    w = 10
    t = 40
    bg = Motif(
        motif_id=w,
        data=np.ones((4, w), dtype=np.float64),
        window_id="length_stats",
        t_start=0,
        frozen=True,
    )
    # Committed short atom scores high everywhere (would veto globally).
    committed = Motif(motif_id=81, data=np.ones((4, w), dtype=np.float64), window_id="old", t_start=0)
    seed = Motif(motif_id=200, data=np.ones((4, w), dtype=np.float64), window_id="seed", t_start=0)
    bg_frac = np.full(t - w + 1, 0.50, dtype=np.float64)
    committed_frac = np.full(t - w + 1, 0.90, dtype=np.float64)
    seed_frac = np.full(t - w + 1, 0.80, dtype=np.float64)  # loses global gap vs 0.90
    counts = np.zeros(t, dtype=np.int32)
    # Only the far-left is already covered by the committed atom.
    counts[0:w] = 1
    items = [(bg, bg_frac), (committed, committed_frac), (seed, seed_frac)]
    _apply_novelty_and_diversity_masks(
        items,
        gap=0.05,
        runner_shift=3,
        tau_bg=-0.12,
        counts=counts,
        accept_ids={200},
        local_uncovered_diversity=True,
    )
    # Uncovered region (t0=20): seed survives despite committed 0.90 elsewhere.
    assert np.isfinite(seed_frac[20]), float(seed_frac[20])
    # Overlapping support (t0=1 overlaps counts[0:w]): committed vetoes.
    assert not np.isfinite(seed_frac[1]), float(seed_frac[1])


def test_pursuit_requires_both_gates_covsep_defaults():
    """Placement needs novelty (tau_bg=-0.05) and diversity (gap=0.05)."""
    rng = np.random.default_rng(13)
    f, t, w = 8, 50, 12
    signal = _unit(rng.normal(size=(f, w)))
    twin = _unit(signal + 0.02 * rng.normal(size=(f, w)))
    noise = _unit(rng.normal(size=(f, w)))
    spec = np.zeros((f, t), dtype=np.float64)
    spec[:, 5 : 5 + w] = signal * 5.0
    # Near-duplicate learned twin → diversity fail at gap=0.05.
    motifs_div = [
        Motif(motif_id=w, data=noise, window_id="length_stats", t_start=0, frozen=True),
        Motif(motif_id=100, data=signal, window_id="seed", t_start=0),
        Motif(motif_id=101, data=twin, window_id="seed", t_start=0),
    ]
    kept_div = _pursuit(
        motifs_div,
        {"w0": spec},
        {"w0": np.zeros(t, dtype=np.int32)},
        k=1,
        eps=0.01,
        gap=0.05,
        runner_shift=3,
        accept_ids={100},
        tau_bg=-0.05,
    )
    assert kept_div == []

    # Distinct signal vs weak bg → novelty + diversity both pass.
    motifs_ok = [
        Motif(motif_id=w, data=noise, window_id="length_stats", t_start=0, frozen=True),
        Motif(motif_id=100, data=signal, window_id="seed", t_start=0),
        Motif(motif_id=101, data=_unit(rng.normal(size=(f, w))), window_id="seed", t_start=0),
    ]
    kept_ok = _pursuit(
        motifs_ok,
        {"w0": spec},
        {"w0": np.zeros(t, dtype=np.int32)},
        k=1,
        eps=0.01,
        gap=0.05,
        runner_shift=3,
        accept_ids={100},
        tau_bg=-0.05,
    )
    assert any(p.motif_id == 100 for p in kept_ok)
