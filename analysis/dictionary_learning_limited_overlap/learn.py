"""Limited-overlap dictionary learning.

Placements never subtract from the spectrogram. A time column may be covered
by at most ``k`` kept placements.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

import numpy as np
from numpy.fft import irfft, rfft
from scipy.fft import next_fast_len

from analysis.dict_learning.code.core import Window
from analysis.dict_learning.code.io import Detection, detections_to_segments

# Defaults match the current D0 / lei23 1h-alt build settings.
DEFAULT_K = 1
DEFAULT_EPS = 0.01
DEFAULT_W_MIN = 10
DEFAULT_W_MAX = 40
DEFAULT_M = 30
DEFAULT_N_MIN = 5
DEFAULT_REFINE_ITERS = 2
DEFAULT_TAU = 0.6
DEFAULT_MAX_OUTER = 80
DEFAULT_MIN_COVERAGE = 0.95
DEFAULT_N_COMPONENTS = 5
DEFAULT_NORMALIZE_PATCHES = True
DEFAULT_GAP = 0.05  # diversity margin vs other learned
DEFAULT_TAU_BG = -0.08  # novelty: e_learned - e_bg_same_width >= tau_bg (covsep nudge)
DEFAULT_RUNNER_SHIFT = 3
DEFAULT_MAX_LEARNED = 30
DEFAULT_BG_MAX_PATCHES = 50_000
DEFAULT_MAX_EMPTY_PASSES = 5  # keep trying after empty outer passes (item 6)
DEFAULT_AFFINITY_RHO = 0.85  # birth: reject seed if max learned affinity > rho
DEFAULT_PRUNE_NOVELTY_MEDIAN = 0.0
DEFAULT_PRUNE_DIVERSITY_MEDIAN = 0.02
LENGTH_STATS_WINDOW_ID = "length_stats"


def default_bg_stride(w_max: int = DEFAULT_W_MAX) -> int:
    """Sliding-window stride for the max-width background fit."""
    return max(1, int(w_max) // 4)


@dataclass
class Motif:
    motif_id: int
    data: np.ndarray  # (F, W) or (n_components, F, W), each component unit norm
    window_id: str
    t_start: int
    mean: np.ndarray | None = None
    frozen: bool = False  # background atoms: never rebuilt after init

    @property
    def width(self) -> int:
        return int(self.data.shape[-1])

    @property
    def n_freq(self) -> int:
        return int(self.data.shape[-2])

    @property
    def n_components(self) -> int:
        return 1 if self.data.ndim == 2 else int(self.data.shape[0])

    @property
    def basis(self) -> np.ndarray:
        if self.data.ndim == 2:
            return self.data[None, ...]
        return self.data

    @property
    def is_length_stats(self) -> bool:
        return bool(self.frozen) or self.window_id == LENGTH_STATS_WINDOW_ID

@dataclass
class Placement:
    motif_id: int
    window_id: str
    t_start: int
    amplitude: float
    unexplained: float
    coeffs: np.ndarray | None = None


@dataclass
class LimitedOverlapResult:
    motifs: list[Motif]
    placements: list[Placement]
    counts: dict[str, np.ndarray]
    coverage: float
    n_bins_covered: int
    n_bins_total: int
    stop_reason: str
    passes: list[dict[str, object]] = field(default_factory=list)


def _check_knobs(
    *,
    k: int,
    eps: float,
    w_min: int,
    w_max: int,
    m: int,
    n_min: int,
    refine_iters: int,
    tau: float,
    max_outer: int,
    min_coverage: float,
    n_components: int,
    gap: float = DEFAULT_GAP,
    runner_shift: int = DEFAULT_RUNNER_SHIFT,
) -> None:
    if k < 1:
        raise ValueError(f"k must be >= 1, got {k}")
    if eps < 0.0:
        raise ValueError(f"eps must be >= 0, got {eps}")
    if w_min < 1 or w_max < w_min:
        raise ValueError(f"need 1 <= w_min <= w_max, got {w_min}, {w_max}")
    if m < 1:
        raise ValueError(f"m must be >= 1, got {m}")
    if n_min < 1:
        raise ValueError(f"n_min must be >= 1, got {n_min}")
    if refine_iters < 1:
        raise ValueError(f"refine_iters must be >= 1, got {refine_iters}")
    if max_outer < 1:
        raise ValueError(f"max_outer must be >= 1, got {max_outer}")
    if not 0.0 < float(min_coverage) <= 1.0:
        raise ValueError(f"min_coverage must be in (0, 1], got {min_coverage}")
    if n_components < 1:
        raise ValueError(f"n_components must be >= 1, got {n_components}")
    if gap < 0.0:
        raise ValueError(f"gap must be >= 0, got {gap}")
    if runner_shift < 0:
        raise ValueError(f"runner_shift must be >= 0, got {runner_shift}")

def _dot_products(spectrogram: np.ndarray, motif: np.ndarray) -> np.ndarray:
    """Dot product of a unit-norm motif with each in-range start column."""
    _frequency, n_time = spectrogram.shape
    width = int(motif.shape[1])
    n_valid = n_time - width + 1
    if n_valid <= 0:
        return np.zeros(0, dtype=np.float64)
    nfft = next_fast_len(n_time + width - 1)
    full = irfft(
        rfft(spectrogram, n=nfft, axis=1)
        * rfft(np.ascontiguousarray(motif[:, ::-1]), n=nfft, axis=1),
        n=nfft,
        axis=1,
    )
    return full[:, width - 1 : width - 1 + n_valid].sum(axis=0)


def _patch_energy(spectrogram: np.ndarray, width: int) -> np.ndarray:
    column = np.sum(spectrogram * spectrogram, axis=0)
    cumulative = np.cumsum(column)
    n_valid = column.size - width + 1
    energy = np.empty(n_valid, dtype=np.float64)
    energy[0] = cumulative[width - 1]
    if n_valid > 1:
        energy[1:] = cumulative[width:] - cumulative[: n_valid - 1]
    return energy


def _admissible(counts: np.ndarray, width: int, k: int) -> np.ndarray:
    n_valid = counts.size - width + 1
    if n_valid <= 0:
        return np.zeros(0, dtype=bool)
    if width == 1:
        return counts <= (k - 1)
    window_max = np.lib.stride_tricks.sliding_window_view(counts, width).max(axis=1)
    return window_max <= (k - 1)


def _explain(
    spectrogram: np.ndarray,
    motif: Motif,
    *,
    normalize_patches: bool = DEFAULT_NORMALIZE_PATCHES,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Explained fraction and energy at each start.

    Without a stored mean, the fraction is the squared projection onto the
    motif basis. With a mean, it is the energy kept by the principal-component
    reconstruction ``mean + sum coeff_i component_i``. When ``normalize_patches``
    is True, each candidate patch is unit-normalized before scoring.
    """
    basis = motif.basis
    energy = _patch_energy(spectrogram, motif.width)
    if normalize_patches:
        scale = 1.0 / np.sqrt(np.maximum(energy, 1e-300))
        first = _dot_products(spectrogram, basis[0]) * scale
        if motif.mean is None:
            explained = np.zeros(energy.shape, dtype=np.float64)
            for index, component in enumerate(basis):
                dots = first if index == 0 else _dot_products(spectrogram, component) * scale
                explained += dots * dots
        else:
            mean_energy = float(np.sum(motif.mean * motif.mean))
            mean_dots = _dot_products(spectrogram, motif.mean) * scale
            centered_energy = 1.0 + mean_energy - 2.0 * mean_dots
            projected = np.zeros(energy.shape, dtype=np.float64)
            for component in basis:
                dots = _dot_products(spectrogram, component) * scale
                mean_coeff = float(np.sum(motif.mean * component))
                projected += (dots - mean_coeff) ** 2
            residual = np.maximum(centered_energy - projected, 0.0)
            explained = 1.0 - residual
        fraction = np.where(energy > 0.0, explained, -np.inf)
        return fraction, explained, first

    first = _dot_products(spectrogram, basis[0])
    if motif.mean is None:
        explained = np.zeros(energy.shape, dtype=np.float64)
        for index, component in enumerate(basis):
            dots = first if index == 0 else _dot_products(spectrogram, component)
            explained += dots * dots
    else:
        mean_energy = float(np.sum(motif.mean * motif.mean))
        mean_dots = _dot_products(spectrogram, motif.mean)
        centered_energy = energy + mean_energy - 2.0 * mean_dots
        projected = np.zeros(energy.shape, dtype=np.float64)
        for component in basis:
            dots = _dot_products(spectrogram, component)
            mean_coeff = float(np.sum(motif.mean * component))
            projected += (dots - mean_coeff) ** 2
        residual = np.maximum(centered_energy - projected, 0.0)
        explained = energy - residual
    with np.errstate(divide="ignore", invalid="ignore"):
        fraction = np.divide(explained, energy, out=np.full(explained.shape, -np.inf), where=energy > 0.0)
    return fraction, explained, first


def _runner_up_score(
    prepared: Sequence[tuple[Motif, str, np.ndarray, np.ndarray, np.ndarray]],
    *,
    window_id: str,
    winner_id: int,
    start: int,
    runner_shift: int,
) -> float:
    """Best explained fraction of any other motif near ``start`` on ``window_id``."""
    lo = max(0, start - runner_shift)
    hi = start + runner_shift + 1
    best = -np.inf
    for motif, wid, fraction, _explained, _dots in prepared:
        if wid != window_id or motif.motif_id == winner_id:
            continue
        if fraction.size == 0:
            continue
        a = min(lo, fraction.size)
        b = min(hi, fraction.size)
        if b <= a:
            continue
        local = float(np.max(fraction[a:b]))
        if np.isfinite(local) and local > best:
            best = local
    return float(best)


def gap_violation_stats_from_maps(
    frac_by_win: dict[str, np.ndarray],
    *,
    motif_ids: Sequence[int],
    is_background: Sequence[bool],
    widths: Sequence[int],
    gap: float = DEFAULT_GAP,
    runner_shift: int = DEFAULT_RUNNER_SHIFT,
    tau_bg: float = DEFAULT_TAU_BG,
) -> dict[str, object]:
    """Count split novelty / diversity failures for learned candidates.

    - **Novelty** (vs same-width background): ``e - e_bg_W < tau_bg``
    - **Diversity** (vs other learned): ``e - max nearby other learned < gap``
    """
    ids = [int(m) for m in motif_ids]
    bg = np.asarray(list(is_background), dtype=bool)
    width = np.asarray(list(widths), dtype=int)
    if bg.shape != (len(ids),) or width.shape != (len(ids),):
        raise ValueError("is_background and widths must match motif_ids length")
    rs = int(runner_shift)
    if rs < 0:
        raise ValueError(f"runner_shift must be >= 0, got {runner_shift}")

    n_finite = 0
    n_novelty = 0
    n_diversity = 0
    n_either = 0
    ru_learned_by_id: dict[int, int] = {}
    per_learned_cand: dict[int, dict[str, int]] = {
        mid: {
            "n_finite": 0,
            "blocked_novelty": 0,
            "blocked_diversity": 0,
            "blocked_either": 0,
        }
        for mid, is_bg in zip(ids, bg)
        if not is_bg
    }
    # Same-width background row index for each width (last wins if duplicates).
    bg_row_for_width: dict[int, int] = {}
    for i, (is_bg, w) in enumerate(zip(bg, width)):
        if is_bg:
            bg_row_for_width[int(w)] = i

    for _wid, frac in frac_by_win.items():
        arr = np.asarray(frac, dtype=np.float64)
        if arr.ndim != 2 or arr.shape[0] != len(ids):
            raise ValueError(
                f"expected frac map shape (n_motifs={len(ids)}, n_time), got {arr.shape}"
            )
        n_motifs, n_time = arr.shape
        if n_time == 0:
            continue
        learned_rows = [i for i in range(n_motifs) if not bool(bg[i])]
        if not learned_rows:
            continue
        learned_stack = arr[learned_rows]
        if rs > 0:
            padded = np.pad(learned_stack, ((0, 0), (rs, rs)), constant_values=-np.inf)
            views = np.lib.stride_tricks.sliding_window_view(padded, 2 * rs + 1, axis=1)
            dilated = np.max(views, axis=-1)
        else:
            dilated = learned_stack
        for local_i, i in enumerate(learned_rows):
            row = arr[i]
            finite = np.isfinite(row)
            n_i = int(np.count_nonzero(finite))
            n_finite += n_i
            cand_id = ids[i]
            per_learned_cand[cand_id]["n_finite"] += n_i
            if n_i == 0:
                continue
            # Novelty vs same-width background at the same start.
            novelty_fail = np.zeros(n_time, dtype=bool)
            bg_i = bg_row_for_width.get(int(width[i]))
            if bg_i is not None:
                bg_row = arr[bg_i]
                n = min(row.size, bg_row.size)
                with np.errstate(invalid="ignore"):
                    novelty_fail[:n] = (
                        np.isfinite(row[:n])
                        & np.isfinite(bg_row[:n])
                        & ((row[:n] - bg_row[:n]) < float(tau_bg))
                    )
            # Diversity vs other learned in ±runner_shift.
            others = np.array(dilated, copy=True)
            others[local_i] = -np.inf
            runner = np.max(others, axis=0)
            ru_local = np.argmax(others, axis=0)
            with np.errstate(invalid="ignore"):
                diversity_fail = finite & np.isfinite(runner) & ((row - runner) < float(gap))
            either = novelty_fail | diversity_fail
            n_nov = int(np.count_nonzero(novelty_fail))
            n_div = int(np.count_nonzero(diversity_fail))
            n_eith = int(np.count_nonzero(either))
            n_novelty += n_nov
            n_diversity += n_div
            n_either += n_eith
            per_learned_cand[cand_id]["blocked_novelty"] += n_nov
            per_learned_cand[cand_id]["blocked_diversity"] += n_div
            per_learned_cand[cand_id]["blocked_either"] += n_eith
            if n_div:
                for j_local in ru_local[diversity_fail]:
                    mid = ids[learned_rows[int(j_local)]]
                    ru_learned_by_id[mid] = ru_learned_by_id.get(mid, 0) + 1

    return {
        "gap": float(gap),
        "tau_bg": float(tau_bg),
        "runner_shift": rs,
        "mode": "novelty_vs_bg_plus_diversity_vs_learned",
        "n_finite_learned_scores": int(n_finite),
        "n_novelty_failures": int(n_novelty),
        "n_diversity_failures": int(n_diversity),
        "n_either_failures": int(n_either),
        "novelty_share_of_either": (
            float(n_novelty) / n_either if n_either else None
        ),
        "diversity_share_of_either": (
            float(n_diversity) / n_either if n_either else None
        ),
        "counts": {
            "learned_blocked_by_background": int(n_novelty),
            "learned_blocked_by_learned": int(n_diversity),
        },
        "top_learned_runners_blocking_learned": sorted(
            ({"motif_id": k, "n": v} for k, v in ru_learned_by_id.items()),
            key=lambda r: -r["n"],
        ),
        "per_learned_candidate": [
            {"motif_id": mid, **stats} for mid, stats in sorted(per_learned_cand.items())
        ],
    }


def _apply_novelty_and_diversity_masks(
    items: list[tuple[Motif, np.ndarray]],
    *,
    gap: float,
    runner_shift: int,
    tau_bg: float,
    counts: np.ndarray | None = None,
    accept_ids: set[int] | None = None,
    local_uncovered_diversity: bool = False,
) -> None:
    """In-place mask learned score maps with split novelty + diversity tests.

    Background atoms are a same-width null model only (never diversity runners).
    Learned starts must satisfy ``e - e_bg_W >= tau_bg`` and beat nearby other
    learned scores by ``gap`` within ``±runner_shift``.

    When ``local_uncovered_diversity`` is True and ``accept_ids`` is set, new
    seeds (ids in ``accept_ids``) diversity-compete only against other accept
    ids on fully uncovered supports; committed learned atoms are diversity
    runners only where the candidate support already overlaps coverage
    (``counts > 0``). This stops short global atoms from vetoing distant
    uncovered columns.
    """
    if not items:
        return
    from analysis.dictionary_learning_limited_overlap import accel

    bg_frac_by_width: dict[int, np.ndarray] = {}
    bg_items: list[tuple[Motif, np.ndarray]] = []
    learned: list[tuple[Motif, np.ndarray]] = []
    for motif, frac in items:
        if motif.is_length_stats:
            # Copy so novelty can use pristine background scores.
            bg_frac_by_width[int(motif.width)] = np.array(frac, copy=True)
            bg_items.append((motif, frac))
        else:
            learned.append((motif, frac))

    for motif, frac in learned:
        bg = bg_frac_by_width.get(int(motif.width))
        if bg is None:
            continue
        n = min(int(frac.size), int(bg.size))
        if n <= 0:
            continue
        with np.errstate(invalid="ignore"):
            fail = (
                np.isfinite(frac[:n])
                & np.isfinite(bg[:n])
                & ((frac[:n] - bg[:n]) < float(tau_bg))
            )
        frac[:n][fail] = -np.inf

    # Background never places; blank maps so they cannot win argmax if
    # accept_ids is accidentally unset.
    for _motif, frac in bg_items:
        frac[:] = -np.inf

    if gap <= 0.0 or len(learned) <= 1:
        return

    use_local = (
        bool(local_uncovered_diversity)
        and accept_ids is not None
        and counts is not None
    )
    if not use_local:
        n_time = max(frac.size for _m, frac in learned)
        stacked = np.full((len(learned), n_time), -np.inf, dtype=np.float64)
        for i, (_m, frac) in enumerate(learned):
            stacked[i, : frac.size] = frac
        accel.gap_prefilter_inplace(stacked, gap=gap, runner_shift=runner_shift)
        for i, (_m, frac) in enumerate(learned):
            frac[:] = stacked[i, : frac.size]
        return

    seeds = [(m, f) for m, f in learned if m.motif_id in accept_ids]
    committed = [(m, f) for m, f in learned if m.motif_id not in accept_ids]
    # Diversity among current-pass seeds (and any other accept_ids).
    if len(seeds) > 1:
        n_time = max(frac.size for _m, frac in seeds)
        stacked = np.full((len(seeds), n_time), -np.inf, dtype=np.float64)
        for i, (_m, frac) in enumerate(seeds):
            stacked[i, : frac.size] = frac
        accel.gap_prefilter_inplace(stacked, gap=gap, runner_shift=runner_shift)
        for i, (_m, frac) in enumerate(seeds):
            frac[:] = stacked[i, : frac.size]
    if not committed:
        return

    rs = int(runner_shift)
    cover = np.asarray(counts, dtype=np.int32)
    for motif, frac in seeds:
        width = int(motif.width)
        n = int(frac.size)
        for t0 in range(n):
            if not np.isfinite(frac[t0]):
                continue
            if t0 + width > cover.size:
                continue
            # Fully uncovered support: committed atoms are not runners.
            if not np.any(cover[t0 : t0 + width] > 0):
                continue
            lo = max(0, t0 - rs)
            hi = t0 + rs + 1
            best = -np.inf
            for _cm, cfrac in committed:
                a = min(lo, cfrac.size)
                b = min(hi, cfrac.size)
                if b <= a:
                    continue
                local = float(np.max(cfrac[a:b]))
                if np.isfinite(local) and local > best:
                    best = local
            if np.isfinite(best) and (float(frac[t0]) - best) < float(gap):
                frac[t0] = -np.inf


def _pursuit(
    motifs: Sequence[Motif],
    windows: dict[str, np.ndarray],
    counts: dict[str, np.ndarray],
    *,
    k: int,
    eps: float,
    normalize_patches: bool = DEFAULT_NORMALIZE_PATCHES,
    gap: float = DEFAULT_GAP,
    runner_shift: int = DEFAULT_RUNNER_SHIFT,
    accept_ids: set[int] | None = None,
    tau_bg: float = DEFAULT_TAU_BG,
    local_uncovered_diversity: bool = False,
) -> list[Placement]:
    """Greedy admissible placements. Increments ``counts`` as it accepts them.

    Split gates (suggestion 1):

    - **Novelty vs background:** a learned start at width ``W`` must beat the
      same-width background null by ``tau_bg`` (``e - e_bg_W >= tau_bg``).
      Background atoms do not place and are not diversity runners.
    - **Diversity vs learned:** a learned start must beat the best nearby
      *other learned* score (``±runner_shift``) by ``gap``.
      With ``local_uncovered_diversity``, new ``accept_ids`` seeds on fully
      uncovered supports only race other accept ids; committed learned atoms
      are diversity runners only on supports that already overlap coverage.

    When ``accept_ids`` is set, only those motif ids may win placements.
    """
    for motif in motifs:
        for window_id, spectrogram in windows.items():
            if spectrogram.shape[0] != motif.n_freq:
                raise ValueError(
                    f"motif {motif.motif_id} has {motif.n_freq} frequency rows, "
                    f"window {window_id} has {spectrogram.shape[0]}"
                )

    from analysis.dictionary_learning_limited_overlap import accel

    prepared = accel.prepare_pursuit_maps(
        motifs,
        windows,
        normalize_patches=normalize_patches,
        explain_fn=_explain,
    )
    if not prepared:
        return []

    try:
        accel.set_omp_threads(int(accel._cpu_count()))
    except Exception:
        pass
    by_window: dict[str, list[tuple[Motif, np.ndarray]]] = {}
    for motif, window_id, fraction, _explained, _dots in prepared:
        by_window.setdefault(window_id, []).append((motif, fraction))
    for wid, items in by_window.items():
        _apply_novelty_and_diversity_masks(
            items,
            gap=gap,
            runner_shift=runner_shift,
            tau_bg=tau_bg,
            counts=counts.get(wid),
            accept_ids=accept_ids,
            local_uncovered_diversity=local_uncovered_diversity,
        )

    accepted: list[Placement] = []
    first_energy: float | None = None
    while True:
        best: tuple[float, Motif, str, int, float, float] | None = None
        for motif, window_id, fraction, explained, dots in prepared:
            if accept_ids is not None and motif.motif_id not in accept_ids:
                continue
            allowed = _admissible(counts[window_id], motif.width, k)
            if allowed.size == 0 or not np.any(allowed):
                continue
            masked = np.where(allowed, fraction, -np.inf)
            index = int(np.argmax(masked))
            score = float(masked[index])
            if not np.isfinite(score):
                continue
            if best is None or score > best[0]:
                best = (
                    score,
                    motif,
                    window_id,
                    index,
                    float(explained[index]),
                    float(dots[index]),
                )
        if best is None:
            return accepted
        _score, motif, window_id, start, energy, alpha = best
        if first_energy is None:
            first_energy = energy
        elif energy < eps * first_energy:
            return accepted

        counts[window_id][start : start + motif.width] += 1
        unexplained = 1.0 - _score
        accepted.append(
            Placement(
                motif_id=motif.motif_id,
                window_id=window_id,
                t_start=start,
                amplitude=alpha,
                unexplained=unexplained,
            )
        )

def _group(placements: Sequence[Placement]) -> dict[int, list[Placement]]:
    grouped: dict[int, list[Placement]] = {}
    for placement in placements:
        grouped.setdefault(placement.motif_id, []).append(placement)
    return grouped


def _drop_small(motifs: list[Motif], placements: list[Placement], n_min: int) -> tuple[list[Motif], list[Placement]]:
    counts = {motif_id: len(group) for motif_id, group in _group(placements).items()}
    kept_ids = {
        motif.motif_id
        for motif in motifs
        if motif.is_length_stats or counts.get(motif.motif_id, 0) >= n_min
    }
    return (
        [motif for motif in motifs if motif.motif_id in kept_ids],
        [placement for placement in placements if placement.motif_id in kept_ids],
    )


def _spectrogram_map(
    windows: Sequence[Window] | dict[str, np.ndarray],
) -> dict[str, np.ndarray]:
    if isinstance(windows, dict):
        return {str(k): np.asarray(v, dtype=np.float64) for k, v in windows.items()}
    return {
        window.window_id: np.asarray(window.data, dtype=np.float64) for window in windows
    }


def _collect_sliding_patches(
    spectrograms: dict[str, np.ndarray],
    *,
    width: int,
    stride: int,
    max_patches: int | None,
    normalize_patches: bool,
    rng: np.random.Generator,
) -> list[np.ndarray]:
    """Collect length-``width`` crops from every spectrogram at ``stride``."""
    patches: list[np.ndarray] = []
    for data in spectrograms.values():
        if data.ndim != 2 or data.shape[1] < width:
            continue
        n_valid = int(data.shape[1]) - int(width) + 1
        for t0 in range(0, n_valid, int(stride)):
            patch = np.asarray(data[:, t0 : t0 + width], dtype=np.float64)
            if normalize_patches:
                norm = float(np.linalg.norm(patch))
                if norm <= 0.0:
                    continue
                patch = patch / norm
            patches.append(patch)
    if max_patches is not None and len(patches) > int(max_patches):
        idx = rng.choice(len(patches), size=int(max_patches), replace=False)
        patches = [patches[int(i)] for i in idx]
    return patches


def _unit_normalize_components(data: np.ndarray) -> np.ndarray:
    """Re-unit-normalize each principal component after a time truncate."""
    if data.ndim == 2:
        norm = float(np.linalg.norm(data))
        if norm <= 0.0:
            return data
        return data / norm
    out = np.empty_like(data, dtype=np.float64)
    for i in range(data.shape[0]):
        norm = float(np.linalg.norm(data[i]))
        out[i] = data[i] / norm if norm > 0.0 else data[i]
    return out


def _truncate_background_motif(motif: Motif, width: int) -> Motif:
    """Leading-``width`` time truncate of a max-width background atom."""
    width = int(width)
    if width == motif.width:
        return Motif(
            motif_id=width,
            data=np.array(motif.data, copy=True),
            window_id=LENGTH_STATS_WINDOW_ID,
            t_start=0,
            mean=None if motif.mean is None else np.array(motif.mean, copy=True),
            frozen=True,
        )
    data = _unit_normalize_components(np.asarray(motif.data[..., :width], dtype=np.float64))
    mean = None
    if motif.mean is not None:
        mean = np.asarray(motif.mean[..., :width], dtype=np.float64)
    return Motif(
        motif_id=width,
        data=data,
        window_id=LENGTH_STATS_WINDOW_ID,
        t_start=0,
        mean=mean,
        frozen=True,
    )


def build_length_stats_motifs(
    windows: Sequence[Window] | dict[str, np.ndarray],
    *,
    w_min: int,
    w_max: int,
    n_components: int,
    n_min: int = DEFAULT_N_MIN,
    normalize_patches: bool = DEFAULT_NORMALIZE_PATCHES,
    stride: int | None = None,
    max_patches: int | None = DEFAULT_BG_MAX_PATCHES,
    rng: np.random.Generator | int | None = None,
    per_width: bool = True,
) -> list[Motif]:
    """Frozen background family for novelty tests (``motif_id == width``).

    When ``per_width`` is True (default), fit an independent mean/PCA model on
    sliding crops of each width in ``[w_min, w_max]``. When False, fit once at
    ``w_max`` and truncate to shorter widths (legacy).
    """
    if w_min < 1 or w_max < w_min:
        raise ValueError(f"need 1 <= w_min <= w_max, got {w_min}, {w_max}")
    step = int(stride) if stride is not None else default_bg_stride(w_max)
    if step < 1:
        raise ValueError(f"stride must be >= 1, got {step}")
    generator = rng if isinstance(rng, np.random.Generator) else np.random.default_rng(rng)
    spectrograms = _spectrogram_map(windows)
    need = max(int(n_min), int(n_components))

    def _fit_width(width: int) -> Motif | None:
        patches = _collect_sliding_patches(
            spectrograms,
            width=int(width),
            stride=step,
            max_patches=max_patches,
            normalize_patches=normalize_patches,
            rng=generator,
        )
        if len(patches) < need:
            return None
        basis = _principal_components(patches, n_components)
        mean = np.mean(np.stack(patches, axis=0), axis=0)
        if n_components == 1:
            data = basis[0]
            stored_mean = None
        else:
            data = basis
            stored_mean = mean
        return Motif(
            motif_id=int(width),
            data=data,
            window_id=LENGTH_STATS_WINDOW_ID,
            t_start=0,
            mean=stored_mean,
            frozen=True,
        )

    if per_width:
        out: list[Motif] = []
        for width in range(int(w_min), int(w_max) + 1):
            motif = _fit_width(width)
            if motif is not None:
                out.append(motif)
        return out

    max_motif = _fit_width(int(w_max))
    if max_motif is None:
        return []
    return [_truncate_background_motif(max_motif, width) for width in range(int(w_min), int(w_max) + 1)]

def _principal_components(patches: Sequence[np.ndarray], n_components: int) -> np.ndarray:
    """Top orthonormal principal components, shape ``(k, F, W)``.

    ``k`` is at most ``n_components`` and at most the number of patches. Each
    component is unit norm and oriented to correlate positively with the mean
    patch. One component is the normalized mean when the patches do not vary.
    """
    stacked = np.stack([np.asarray(patch, dtype=np.float64) for patch in patches], axis=0)
    mean = np.mean(stacked, axis=0)
    k = min(int(n_components), len(patches))
    basis = np.zeros((k, *mean.shape), dtype=np.float64)
    centered = stacked - mean
    if len(patches) == 1 or float(np.linalg.norm(centered)) == 0.0:
        norm = float(np.linalg.norm(mean))
        if norm == 0.0:
            raise ValueError("principal component has zero norm")
        basis[0] = mean / norm
        return basis
    flat = centered.reshape(len(patches), -1)
    eigvals, eigvecs = np.linalg.eigh(flat @ flat.T)
    order = np.argsort(eigvals)[::-1]
    filled = 0
    for idx in order:
        lam = float(eigvals[idx])
        if lam <= 0.0 or filled == k:
            break
        component = (flat.T @ eigvecs[:, idx]) / np.sqrt(lam)
        if float(np.dot(component, mean.ravel())) < 0.0:
            component = -component
        basis[filled] = component.reshape(mean.shape)
        filled += 1
    if filled == 0:
        norm = float(np.linalg.norm(mean))
        if norm == 0.0:
            raise ValueError("principal component has zero norm")
        basis[0] = mean / norm
        return basis[:1]
    return basis[:filled]


def _crop(
    spectrogram: np.ndarray,
    start: int,
    width: int,
    *,
    normalize_patches: bool = DEFAULT_NORMALIZE_PATCHES,
) -> np.ndarray:
    crop = np.array(spectrogram[:, start : start + width], dtype=np.float64, copy=True)
    if normalize_patches:
        norm = float(np.linalg.norm(crop))
        if norm > 0.0:
            crop /= norm
    return crop


def _rebuild(
    motifs: list[Motif],
    placements: list[Placement],
    windows: dict[str, np.ndarray],
    n_components: int,
    *,
    normalize_patches: bool = DEFAULT_NORMALIZE_PATCHES,
) -> None:
    grouped = _group(placements)
    for motif in motifs:
        if motif.is_length_stats:
            continue
        patches = [
            _crop(
                windows[placement.window_id],
                placement.t_start,
                motif.width,
                normalize_patches=normalize_patches,
            )
            for placement in grouped.get(motif.motif_id, [])
        ]
        if not patches:
            continue
        basis = _principal_components(patches, n_components)
        if n_components == 1:
            motif.data = basis[0]
            motif.mean = None
        else:
            motif.data = basis
            motif.mean = np.mean(np.stack(patches, axis=0), axis=0)

def _fit(patch: np.ndarray, motif: Motif) -> tuple[np.ndarray, float]:
    energy = float(np.sum(patch * patch))
    if energy <= 0.0:
        return np.zeros(motif.n_components, dtype=np.float64), 1.0
    if motif.mean is None:
        coeffs = np.array(
            [float(np.sum(patch * component)) for component in motif.basis], dtype=np.float64
        )
        unexplained = 1.0 - float(np.dot(coeffs, coeffs) / energy)
        return coeffs, unexplained
    delta = patch - motif.mean
    coeffs = np.array(
        [float(np.sum(delta * component)) for component in motif.basis], dtype=np.float64
    )
    reconstruction = motif.mean + sum(
        float(coeff) * component for coeff, component in zip(coeffs, motif.basis)
    )
    residual = float(np.sum((patch - reconstruction) ** 2))
    return coeffs, residual / energy


def _rescore(
    motifs: list[Motif],
    placements: list[Placement],
    windows: dict[str, np.ndarray],
    *,
    normalize_patches: bool = DEFAULT_NORMALIZE_PATCHES,
) -> None:
    by_id = {motif.motif_id: motif for motif in motifs}
    for placement in placements:
        motif = by_id[placement.motif_id]
        patch = _crop(
            windows[placement.window_id],
            placement.t_start,
            motif.width,
            normalize_patches=normalize_patches,
        )
        coeffs, unexplained = _fit(patch, motif)
        placement.coeffs = coeffs
        placement.amplitude = float(coeffs[0] if coeffs.size == 1 else np.linalg.norm(coeffs))
        placement.unexplained = unexplained


def _apply_tau(
    motifs: list[Motif], placements: list[Placement], tau: float, n_min: int
) -> tuple[list[Motif], list[Placement]]:
    kept = [placement for placement in placements if placement.unexplained <= tau]
    # Length-stats atoms always survive even if all their placements fail tau.
    motifs_out, placements_out = _drop_small(motifs, kept, n_min)
    frozen = [motif for motif in motifs if motif.is_length_stats]
    have = {motif.motif_id for motif in motifs_out}
    for motif in frozen:
        if motif.motif_id not in have:
            motifs_out.append(motif)
    return motifs_out, placements_out

def _recompute_counts(
    windows: dict[str, np.ndarray],
    placements: Sequence[Placement],
    widths: dict[int, int],
) -> dict[str, np.ndarray]:
    counts = {window_id: np.zeros(spectrogram.shape[1], dtype=np.int32) for window_id, spectrogram in windows.items()}
    for placement in placements:
        width = widths[placement.motif_id]
        counts[placement.window_id][placement.t_start : placement.t_start + width] += 1
    return counts


def _coverage(counts: dict[str, np.ndarray]) -> tuple[float, int, int]:
    covered = 0
    total = 0
    for column in counts.values():
        total += int(column.size)
        covered += int(np.count_nonzero(column))
    if total == 0:
        return 0.0, 0, 0
    return covered / total, covered, total


def _eligible(
    segments,
    counts: dict[str, np.ndarray],
    w_min: int,
    w_max: int,
    k: int,
    *,
    min_uncovered_frac: float = 0.5,
):
    """Segments that can still accept a placement, preferring uncovered support."""
    chosen = []
    for segment in segments:
        width = int(segment.t_end - segment.t_start)
        if width < w_min or width > w_max:
            continue
        cover = counts[segment.window_id][segment.t_start : segment.t_end]
        if cover.size != width or np.any(cover > (k - 1)):
            continue
        frac_zero = float(np.mean(cover == 0))
        if frac_zero < float(min_uncovered_frac):
            continue
        chosen.append(segment)
    return chosen


def _mask_covered_residual(
    spectrograms: dict[str, np.ndarray],
    counts: dict[str, np.ndarray],
) -> dict[str, np.ndarray]:
    """Copy of spectrograms with already-covered columns zeroed (seed residual)."""
    out: dict[str, np.ndarray] = {}
    for wid, arr in spectrograms.items():
        resid = np.array(arr, dtype=np.float64, copy=True)
        covered = counts[wid] > 0
        if np.any(covered):
            resid[:, covered] = 0.0
        out[wid] = resid
    return out


def _segment_residual_energy(segment, residual: dict[str, np.ndarray]) -> float:
    crop = residual[segment.window_id][:, segment.t_start : segment.t_end]
    return float(np.sum(crop * crop))


def _residual_energy_crops(
    residual: dict[str, np.ndarray],
    counts: dict[str, np.ndarray],
    *,
    w_min: int,
    w_max: int,
    k: int,
    m: int,
    stride: int,
    min_uncovered_frac: float,
    rng: np.random.Generator,
) -> list[tuple[float, str, int, int, np.ndarray]]:
    """Top residual-energy crops from mostly-uncovered regions."""
    scored: list[tuple[float, str, int, int, np.ndarray]] = []
    step = max(1, int(stride))
    for wid, arr in residual.items():
        cover = counts[wid]
        t_len = int(arr.shape[1])
        for width in range(int(w_min), int(w_max) + 1):
            if t_len < width:
                continue
            for t0 in range(0, t_len - width + 1, step):
                local = cover[t0 : t0 + width]
                if np.any(local > (k - 1)):
                    continue
                if float(np.mean(local == 0)) < float(min_uncovered_frac):
                    continue
                patch = np.asarray(arr[:, t0 : t0 + width], dtype=np.float64)
                energy = float(np.sum(patch * patch))
                if energy <= 0.0:
                    continue
                scored.append((energy, wid, t0, width, patch))
    if not scored:
        return []
    scored.sort(key=lambda row: -row[0])
    # Keep a diverse top set; shuffle among near-ties via rng sample of head.
    head = scored[: max(int(m) * 5, int(m))]
    if len(head) <= int(m):
        return head
    idx = rng.choice(len(head), size=int(m), replace=False)
    return [head[int(i)] for i in idx]


def _explained_fraction_patch(
    patch: np.ndarray,
    motif: Motif,
    *,
    normalize_patches: bool = DEFAULT_NORMALIZE_PATCHES,
) -> float:
    """Explained fraction of a single crop under ``motif``."""
    p = np.asarray(patch, dtype=np.float64)
    if p.shape[-2:] != (motif.n_freq, motif.width):
        return -np.inf
    if normalize_patches:
        norm = float(np.linalg.norm(p))
        if norm <= 0.0:
            return -np.inf
        p = p / norm
    _coeffs, unexplained = _fit(p, motif)
    return 1.0 - float(unexplained)


def _seed_novelty_delta(
    patch: np.ndarray,
    seed: Motif,
    bg_by_width: dict[int, Motif],
    *,
    normalize_patches: bool = DEFAULT_NORMALIZE_PATCHES,
) -> float:
    """``e_seed - e_bg_W`` on a crop (birth / placement novelty Δ)."""
    bg = bg_by_width.get(int(seed.width))
    if bg is None:
        return -np.inf
    e_seed = _explained_fraction_patch(patch, seed, normalize_patches=normalize_patches)
    e_bg = _explained_fraction_patch(patch, bg, normalize_patches=normalize_patches)
    if not (np.isfinite(e_seed) and np.isfinite(e_bg)):
        return -np.inf
    return float(e_seed - e_bg)


def _max_learned_affinity(
    seed: Motif,
    learned: Sequence[Motif],
    *,
    normalize_patches: bool = DEFAULT_NORMALIZE_PATCHES,
) -> float:
    """Max subspace affinity of ``seed`` to any existing learned atom.

    Affinity is the larger of (1) explained fraction of the seed leading component
    in the learned basis (same width) and (2) absolute cosine of leading components
    on the overlapping time support.
    """
    seed_lead = np.asarray(seed.basis[0], dtype=np.float64)
    best = 0.0
    for motif in learned:
        if motif.is_length_stats:
            continue
        if motif.width == seed.width and motif.n_freq == seed.n_freq:
            e = _explained_fraction_patch(
                seed_lead, motif, normalize_patches=normalize_patches
            )
            if np.isfinite(e):
                best = max(best, float(e))
        width = min(int(seed.width), int(motif.width))
        a = seed_lead[:, :width].ravel()
        b = np.asarray(motif.basis[0][:, :width], dtype=np.float64).ravel()
        na = float(np.linalg.norm(a))
        nb = float(np.linalg.norm(b))
        if na > 0.0 and nb > 0.0:
            best = max(best, abs(float(np.dot(a, b) / (na * nb))))
    return float(best)


def _filter_rank_seeds_by_birth(
    candidates: Sequence[tuple[Motif, np.ndarray]],
    *,
    bg_by_width: dict[int, Motif],
    learned: Sequence[Motif],
    tau_bg: float,
    affinity_rho: float,
    normalize_patches: bool = DEFAULT_NORMALIZE_PATCHES,
) -> tuple[list[Motif], dict[str, int]]:
    """Birth novelty + affinity reject; return seeds ranked by novelty Δ (desc)."""
    stats = {
        "n_candidates": int(len(candidates)),
        "n_reject_novelty": 0,
        "n_reject_affinity": 0,
        "n_kept": 0,
    }
    scored: list[tuple[float, Motif]] = []
    for seed, patch in candidates:
        delta = _seed_novelty_delta(
            patch, seed, bg_by_width, normalize_patches=normalize_patches
        )
        if not np.isfinite(delta) or float(delta) < float(tau_bg):
            stats["n_reject_novelty"] += 1
            continue
        aff = _max_learned_affinity(
            seed, learned, normalize_patches=normalize_patches
        )
        if float(aff) > float(affinity_rho):
            stats["n_reject_affinity"] += 1
            continue
        scored.append((float(delta), seed))
    scored.sort(key=lambda row: -row[0])
    kept = [seed for _delta, seed in scored]
    stats["n_kept"] = len(kept)
    return kept, stats


def _prune_weak_learned(
    motifs: list[Motif],
    placements: list[Placement],
    spectrograms: dict[str, np.ndarray],
    *,
    n_min: int,
    gap: float,
    runner_shift: int,
    normalize_patches: bool = DEFAULT_NORMALIZE_PATCHES,
    novelty_floor: float = DEFAULT_PRUNE_NOVELTY_MEDIAN,
    diversity_floor: float = DEFAULT_PRUNE_DIVERSITY_MEDIAN,
) -> tuple[list[Motif], list[Placement], list[int]]:
    """Drop learned atoms with weak median novelty Δ or diversity gap.

    Only considers atoms with ``n_placements >= n_min``. Background atoms are kept.
    """
    bg = [m for m in motifs if m.is_length_stats]
    learned = [m for m in motifs if not m.is_length_stats]
    if not learned:
        return motifs, placements, []

    bg_by_width = {int(m.width): m for m in bg}
    grouped = _group(placements)
    drop_ids: set[int] = set()

    # Precompute learned explained-fraction maps for diversity gaps.
    frac_maps: dict[int, dict[str, np.ndarray]] = {}
    for motif in learned:
        frac_maps[motif.motif_id] = {}
        for wid, spec in spectrograms.items():
            frac, _, _ = _explain(spec, motif, normalize_patches=normalize_patches)
            frac_maps[motif.motif_id][wid] = frac

    for motif in learned:
        pls = grouped.get(motif.motif_id, [])
        if len(pls) < int(n_min):
            continue
        nov_vals: list[float] = []
        div_vals: list[float] = []
        for p in pls:
            patch = spectrograms[p.window_id][
                :, p.t_start : p.t_start + motif.width
            ]
            delta = _seed_novelty_delta(
                patch, motif, bg_by_width, normalize_patches=normalize_patches
            )
            if np.isfinite(delta):
                nov_vals.append(float(delta))
            frac = frac_maps[motif.motif_id][p.window_id]
            if p.t_start >= frac.size or not np.isfinite(frac[p.t_start]):
                continue
            winner = float(frac[p.t_start])
            lo = max(0, p.t_start - runner_shift)
            hi = p.t_start + runner_shift + 1
            best_other = -np.inf
            for other_id, maps in frac_maps.items():
                if other_id == motif.motif_id:
                    continue
                other = maps[p.window_id]
                a = min(lo, other.size)
                b = min(hi, other.size)
                if b <= a:
                    continue
                local = float(np.max(other[a:b]))
                if np.isfinite(local) and local > best_other:
                    best_other = local
            if np.isfinite(best_other):
                div_vals.append(winner - best_other)
            else:
                div_vals.append(winner)  # sole learned competitor
        med_nov = float(np.median(nov_vals)) if nov_vals else -np.inf
        med_div = float(np.median(div_vals)) if div_vals else -np.inf
        if med_nov < float(novelty_floor) or med_div < float(diversity_floor):
            drop_ids.add(motif.motif_id)

    if not drop_ids:
        return motifs, placements, []
    motifs_out = [m for m in motifs if m.motif_id not in drop_ids]
    placements_out = [p for p in placements if p.motif_id not in drop_ids]
    # Restore any background that might have been filtered (should not happen).
    for m in bg:
        if all(x.motif_id != m.motif_id for x in motifs_out):
            motifs_out.insert(0, m)
    return motifs_out, placements_out, sorted(drop_ids)


def learn_limited_overlap(
    windows: Sequence[Window],
    detections: Sequence[Detection],
    *,
    k: int = DEFAULT_K,
    eps: float = DEFAULT_EPS,
    w_min: int = DEFAULT_W_MIN,
    w_max: int = DEFAULT_W_MAX,
    m: int = DEFAULT_M,
    n_min: int = DEFAULT_N_MIN,
    refine_iters: int = DEFAULT_REFINE_ITERS,
    tau: float = DEFAULT_TAU,
    max_outer: int = DEFAULT_MAX_OUTER,
    min_coverage: float = DEFAULT_MIN_COVERAGE,
    n_components: int = DEFAULT_N_COMPONENTS,
    normalize_patches: bool = DEFAULT_NORMALIZE_PATCHES,
    gap: float = DEFAULT_GAP,
    runner_shift: int = DEFAULT_RUNNER_SHIFT,
    max_learned: int | None = DEFAULT_MAX_LEARNED,
    bg_stride: int | None = None,
    bg_max_patches: int | None = DEFAULT_BG_MAX_PATCHES,
    tau_bg: float = DEFAULT_TAU_BG,
    max_empty_passes: int = DEFAULT_MAX_EMPTY_PASSES,
    bg_per_width: bool = True,
    seed_stride: int = 8,
    affinity_rho: float = DEFAULT_AFFINITY_RHO,
    prune_novelty_median: float = DEFAULT_PRUNE_NOVELTY_MEDIAN,
    prune_diversity_median: float = DEFAULT_PRUNE_DIVERSITY_MEDIAN,
    local_uncovered_diversity: bool | str = "on_empty",
    initial_learned: Sequence[Motif] | None = None,
    rng: np.random.Generator | int | None = None,
) -> LimitedOverlapResult:
    """Learn motifs by the limited-overlap create, pursuit, and refine loop.

    Background is a same-width **null** (default: independent per-width PCA) for
    novelty (``e - e_bg_W >= tau_bg``) and never places. Seeds prefer
    **uncovered** residual crops, then pass birth novelty + affinity filters and
    are ranked by novelty Δ. Empty outer passes do not stop until
    ``max_empty_passes``. Among learned atoms, placements must beat the
    ±``runner_shift`` learned runner-up by ``gap``.
    ``local_uncovered_diversity``: ``False`` / ``True`` / ``\"on_empty\"`` (default).
    When enabled, new seeds on fully uncovered supports only diversity-race other
    current seeds; ``on_empty`` turns this on only after an empty outer pass.
    After each outer refine, weak learned atoms are pruned on median novelty /
    diversity. Column budget is ``k``.
    """
    _check_knobs(
        k=k,
        eps=eps,
        w_min=w_min,
        w_max=w_max,
        m=m,
        n_min=n_min,
        refine_iters=refine_iters,
        tau=tau,
        max_outer=max_outer,
        min_coverage=min_coverage,
        n_components=n_components,
        gap=gap,
        runner_shift=runner_shift,
    )
    if max_learned is not None and max_learned < 1:
        raise ValueError(f"max_learned must be >= 1 or None, got {max_learned}")
    if max_empty_passes < 1:
        raise ValueError(f"max_empty_passes must be >= 1, got {max_empty_passes}")
    ordered = sorted(windows, key=lambda window: (window.start_sample, window.window_id))
    spectrograms = {window.window_id: np.asarray(window.data, dtype=np.float64) for window in ordered}
    counts = {window_id: np.zeros(data.shape[1], dtype=np.int32) for window_id, data in spectrograms.items()}
    segments = detections_to_segments(ordered, detections)
    generator = rng if isinstance(rng, np.random.Generator) else np.random.default_rng(rng)

    length_stats = build_length_stats_motifs(
        ordered,
        w_min=w_min,
        w_max=w_max,
        n_components=n_components,
        n_min=n_min,
        normalize_patches=normalize_patches,
        stride=bg_stride,
        max_patches=bg_max_patches,
        rng=generator,
        per_width=bg_per_width,
    )
    bg_by_width = {int(m.width): m for m in length_stats}
    dictionary: list[Motif] = list(length_stats)
    kept: list[Placement] = []
    logs: list[dict[str, object]] = []
    next_id = int(w_max) + 1
    stop_reason = "max_outer"
    empty_streak = 0

    def _widths(*groups: Sequence[Motif]) -> dict[int, int]:
        out: dict[int, int] = {}
        for group in groups:
            for motif in group:
                out[motif.motif_id] = motif.width
        return out

    if initial_learned:
        warm: list[Motif] = []
        for src in initial_learned:
            if src.is_length_stats:
                continue
            warm.append(
                Motif(
                    motif_id=next_id,
                    data=np.array(src.data, dtype=np.float64, copy=True),
                    window_id=str(src.window_id),
                    t_start=int(src.t_start),
                    mean=(
                        None
                        if src.mean is None
                        else np.array(src.mean, dtype=np.float64, copy=True)
                    ),
                    frozen=False,
                )
            )
            next_id += 1
        if warm:
            dictionary.extend(warm)
            warm_ids = {m.motif_id for m in warm}
            init_counts = {
                wid: np.zeros(arr.shape[1], dtype=np.int32)
                for wid, arr in spectrograms.items()
            }
            kept = _pursuit(
                dictionary,
                spectrograms,
                init_counts,
                k=k,
                eps=eps,
                normalize_patches=normalize_patches,
                gap=gap,
                runner_shift=runner_shift,
                accept_ids=warm_ids,
                tau_bg=tau_bg,
                local_uncovered_diversity=False,
            )
            kept = [p for p in kept if p.unexplained <= float(tau)]
            counts = _recompute_counts(spectrograms, kept, _widths(dictionary))
            coverage, _n_cov, _n_tot = _coverage(counts)
            logs.append(
                {
                    "outer": 0,
                    "n_sampled": 0,
                    "n_motifs": len(warm),
                    "n_placements": len(kept),
                    "coverage": coverage,
                    "seed_policy": "warm_start",
                }
            )

    for outer in range(1, max_outer + 1):
        # Coverage-aware residual: zero covered columns, then seed from leftover energy.
        residual = _mask_covered_residual(spectrograms, counts)
        # Tighten uncovered demand after empty passes (item 6 policy switch).
        min_uncovered = 0.85 if empty_streak > 0 else 0.5
        pool = _eligible(
            segments, counts, w_min, w_max, k, min_uncovered_frac=min_uncovered
        )
        pool_sorted = sorted(
            pool,
            key=lambda seg: _segment_residual_energy(seg, residual),
            reverse=True,
        )
        take = min(m, len(pool_sorted))
        picked_segments = pool_sorted[:take]

        raw_candidates: list[tuple[Motif, np.ndarray]] = []
        for segment in picked_segments:
            # Crop from residual so covered mass does not dominate the seed shape.
            resid_patch = np.asarray(
                residual[segment.window_id][:, segment.t_start : segment.t_end],
                dtype=np.float64,
            )
            norm = float(np.linalg.norm(resid_patch))
            if norm <= 0.0:
                continue
            seed = Motif(
                motif_id=next_id,
                data=resid_patch / norm,
                window_id=segment.window_id,
                t_start=int(segment.t_start),
            )
            next_id += 1
            # Novelty is scored on the full spectrogram crop (placement-aligned).
            full_patch = np.asarray(
                spectrograms[segment.window_id][
                    :, segment.t_start : segment.t_end
                ],
                dtype=np.float64,
            )
            raw_candidates.append((seed, full_patch))

        # Extra residual-energy crops (item 4), especially after empty passes.
        n_extra = int(m) if (empty_streak > 0 or outer > 1) else max(0, int(m) // 2)
        if n_extra > 0:
            extras = _residual_energy_crops(
                residual,
                counts,
                w_min=w_min,
                w_max=w_max,
                k=k,
                m=n_extra,
                stride=seed_stride,
                min_uncovered_frac=min_uncovered,
                rng=generator,
            )
            for _energy, wid, t0, width, resid_patch in extras:
                norm = float(np.linalg.norm(resid_patch))
                if norm <= 0.0:
                    continue
                seed = Motif(
                    motif_id=next_id,
                    data=resid_patch / norm,
                    window_id=wid,
                    t_start=int(t0),
                )
                next_id += 1
                full_patch = np.asarray(
                    spectrograms[wid][:, t0 : t0 + width],
                    dtype=np.float64,
                )
                raw_candidates.append((seed, full_patch))

        learned_so_far = [m for m in dictionary if not m.is_length_stats]
        seeds, birth_stats = _filter_rank_seeds_by_birth(
            raw_candidates,
            bg_by_width=bg_by_width,
            learned=learned_so_far,
            tau_bg=tau_bg,
            affinity_rho=affinity_rho,
            normalize_patches=normalize_patches,
        )
        n_sampled = int(birth_stats["n_candidates"])

        if not seeds:
            empty_streak += 1
            logs.append(
                {
                    "outer": outer,
                    "n_sampled": n_sampled,
                    "n_motifs": 0,
                    "n_placements": 0,
                    "empty_streak": empty_streak,
                    "seed_policy": "residual_uncovered_birth_filtered",
                    "birth": birth_stats,
                }
            )
            if empty_streak >= int(max_empty_passes):
                stop_reason = "no_seeds"
                break
            continue

        base_kept = list(kept)
        seed_ids = {motif.motif_id for motif in seeds}
        accept_ids = set(seed_ids)
        pass_seed: list[Placement] = []
        for _round in range(refine_iters):
            working_counts = _recompute_counts(
                spectrograms, [*base_kept, *pass_seed], _widths(dictionary, seeds)
            )
            working = {window_id: column.copy() for window_id, column in working_counts.items()}
            compete = [*dictionary, *seeds]
            if local_uncovered_diversity is True:
                use_local_div = True
            elif local_uncovered_diversity is False:
                use_local_div = False
            else:
                # "on_empty": only after a failed outer pass (unstick).
                use_local_div = empty_streak > 0
            fresh = _pursuit(
                compete,
                spectrograms,
                working,
                k=k,
                eps=eps,
                normalize_patches=normalize_patches,
                gap=gap,
                runner_shift=runner_shift,
                accept_ids=accept_ids,
                tau_bg=tau_bg,
                local_uncovered_diversity=use_local_div,
            )
            pass_seed.extend(p for p in fresh if p.motif_id in seed_ids)
            seeds, pass_seed = _drop_small(seeds, pass_seed, n_min)
            seed_ids = {motif.motif_id for motif in seeds}
            accept_ids = set(seed_ids)
            if seeds:
                _rebuild(
                    seeds, pass_seed, spectrograms, n_components,
                    normalize_patches=normalize_patches,
                )
                _rescore(
                    seeds, pass_seed, spectrograms,
                    normalize_patches=normalize_patches,
                )
                seeds, pass_seed = _apply_tau(seeds, pass_seed, tau, n_min)
                seed_ids = {motif.motif_id for motif in seeds}
                accept_ids = set(seed_ids)
            counts = _recompute_counts(
                spectrograms, [*base_kept, *pass_seed], _widths(dictionary, seeds)
            )

        if not seeds:
            empty_streak += 1
            logs.append(
                {
                    "outer": outer,
                    "n_sampled": n_sampled,
                    "n_motifs": 0,
                    "n_placements": 0,
                    "empty_streak": empty_streak,
                    "seed_policy": "residual_uncovered_birth_filtered",
                    "birth": birth_stats,
                }
            )
            if empty_streak >= int(max_empty_passes):
                stop_reason = "no_survivors"
                break
            continue

        empty_streak = 0
        dictionary.extend(seeds)
        kept = [*base_kept, *pass_seed]
        # Post-pass significance prune on learned atoms with enough placements.
        dictionary, kept, pruned_ids = _prune_weak_learned(
            dictionary,
            kept,
            spectrograms,
            n_min=n_min,
            gap=gap,
            runner_shift=runner_shift,
            normalize_patches=normalize_patches,
            novelty_floor=prune_novelty_median,
            diversity_floor=prune_diversity_median,
        )
        counts = _recompute_counts(spectrograms, kept, _widths(dictionary))
        coverage, n_covered, n_total = _coverage(counts)
        logs.append(
            {
                "outer": outer,
                "n_sampled": n_sampled,
                "n_motifs": len(seeds),
                "n_placements": len(pass_seed),
                "coverage": coverage,
                "seed_policy": "residual_uncovered_birth_filtered",
                "birth": birth_stats,
                "pruned_motif_ids": pruned_ids,
            }
        )
        if coverage > float(min_coverage):
            stop_reason = "coverage"
            break
        n_learned = sum(1 for motif in dictionary if not motif.is_length_stats)
        if max_learned is not None and n_learned >= int(max_learned):
            stop_reason = "max_learned"
            break

    coverage, n_covered, n_total = _coverage(counts)
    return LimitedOverlapResult(
        motifs=dictionary,
        placements=kept,
        counts=counts,
        coverage=coverage,
        n_bins_covered=n_covered,
        n_bins_total=n_total,
        stop_reason=stop_reason,
        passes=logs,
    )
