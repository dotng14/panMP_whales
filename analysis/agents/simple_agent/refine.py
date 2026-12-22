"""Load a dictionary and refine it N times on train-hour spectrograms."""

from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .sample_hours import N_WINDOWS, SPAN_SEC, WINDOW_SEC

REPO_ROOT = Path(__file__).resolve().parents[3]
IMPROVE = REPO_ROOT / "analysis" / "dict_HMM" / "improve_scan_dictionary"
FIND_SONGS = REPO_ROOT / "analysis" / "dict_HMM" / "find_songs"
DEFAULT_DICTIONARY = (
    IMPROVE / "results" / "unnorm_vs_norm_10x" / "norm_expanded_20" / "atoms_final"
)

TAU = 0.4
GAP = 0.1
N_COMPONENTS = 5
N_ROWS = 736


def is_length_stats_id(motif_id: int, width: int, frozen_ids: set[int] | None = None) -> bool:
    """Length-stats convention: ``motif_id == width``, optionally overridden by ``frozen_ids``."""
    if frozen_ids is not None:
        return int(motif_id) in frozen_ids
    return int(motif_id) == int(width)


def _ensure_imports() -> tuple[Any, Any, Any]:
    for p in (IMPROVE, FIND_SONGS):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    import place  # type: ignore
    import refine_2023 as r23  # type: ignore
    import spectro  # type: ignore

    return place, r23, spectro


def load_dictionary_atoms(
    dictionary_dir: Path,
    *,
    n_rows: int = N_ROWS,
) -> tuple[list[int], list[np.ndarray], list[np.ndarray]]:
    """Load template_/mean_ pairs from a flat atoms dir or nested atoms/."""
    root = Path(dictionary_dir)
    nested = root / "atoms"
    if nested.is_dir():
        root = nested
    ids = sorted(int(p.stem.split("_")[1]) for p in root.glob("template_*.npy"))
    if not ids:
        raise FileNotFoundError(f"No template_*.npy under {dictionary_dir}")
    means: list[np.ndarray] = []
    comps: list[np.ndarray] = []
    for mid in ids:
        tmpl = np.load(root / f"template_{mid:03d}.npy")
        mean_path = root / f"mean_{mid:03d}.npy"
        if mean_path.is_file():
            mean = np.load(mean_path)[:n_rows].astype(np.float64)
            if tmpl.ndim == 3:
                comp = tmpl[:, :n_rows].astype(np.float64)
            else:
                # Unexpected: synthesize 1-comp from mean then pad
                flat = mean.ravel()
                norm = np.linalg.norm(flat)
                c0 = (flat / norm).reshape(mean.shape) if norm > 0 else np.zeros_like(mean)
                comp = np.stack([c0] * N_COMPONENTS, axis=0)
        else:
            if tmpl.ndim == 3:
                mean = tmpl[0, :n_rows].astype(np.float64)
                comp = tmpl[:, :n_rows].astype(np.float64)
            else:
                mean = tmpl[:n_rows].astype(np.float64)
                flat = mean.ravel()
                norm = np.linalg.norm(flat)
                c0 = (flat / norm).reshape(mean.shape) if norm > 0 else np.zeros_like(mean)
                comp = np.stack([c0] * N_COMPONENTS, axis=0)
        if comp.shape[0] < N_COMPONENTS:
            pad = np.zeros((N_COMPONENTS - comp.shape[0],) + comp.shape[1:], dtype=np.float64)
            comp = np.concatenate([comp, pad], axis=0)
        elif comp.shape[0] > N_COMPONENTS:
            comp = comp[:N_COMPONENTS]
        q, _ = np.linalg.qr(comp.reshape(comp.shape[0], -1).T, mode="reduced")
        comp = q.T.reshape(comp.shape[0], mean.shape[0], mean.shape[1])
        means.append(mean)
        comps.append(comp)
    return ids, means, comps


def save_dictionary_atoms(
    out_dir: Path,
    ids: list[int],
    means: list[np.ndarray],
    comps: list[np.ndarray],
) -> None:
    place, r23, _ = _ensure_imports()
    r23.save_atoms(Path(out_dir), ids, means, comps)


def copy_dictionary(src: Path, dest: Path) -> None:
    dest = Path(dest)
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    root = Path(src)
    nested = root / "atoms"
    src_root = nested if nested.is_dir() else root
    for p in list(src_root.glob("template_*.npy")) + list(src_root.glob("mean_*.npy")):
        shutil.copy2(p, dest / p.name)


def load_span_windows(
    spans_df: pd.DataFrame,
    *,
    span_sec: float = SPAN_SEC,
    n_windows: int = N_WINDOWS,
    n_rows: int = N_ROWS,
) -> list[list[np.ndarray]]:
    """Whitened spectrogram windows for each hour span."""
    _, _, spectro = _ensure_imports()
    all_windows: list[list[np.ndarray]] = []
    rate_samples = int(span_sec)  # filled after first read
    for _, row in spans_df.iterrows():
        wav = Path(row["wav_path"])
        samples = spectro.read_seconds(wav, float(row["start_sec"]), float(span_sec))
        # 10 kHz assumed by spectro helpers; window by 75 s chunks.
        # Infer rate from sample count.
        rate = int(round(len(samples) / span_sec))
        win_samples = int(WINDOW_SEC * rate)
        wins = []
        for i in range(n_windows):
            a = i * win_samples
            b = a + win_samples
            chunk = samples[a:b]
            if len(chunk) < win_samples:
                chunk = np.pad(chunk, (0, win_samples - len(chunk)))
            wins.append(spectro.window_spectrogram(chunk, n_rows))
        all_windows.append(wins)
        rate_samples = rate
    _ = rate_samples
    return all_windows


def refine_dictionary(
    ids: list[int],
    means: list[np.ndarray],
    comps: list[np.ndarray],
    all_windows: list[list[np.ndarray]],
    *,
    n_iters: int = 10,
    normalize: bool = True,
    tau: float = TAU,
    gap: float = GAP,
    n_components: int = N_COMPONENTS,
    min_placements: int = 10,
    frozen_ids: set[int] | None = None,
) -> tuple[list[int], list[np.ndarray], list[np.ndarray], list[dict[str, Any]]]:
    """Run ``n_iters`` place→prune→rebuild rounds (normalized by default).

    After each placement pass, atoms with fewer than ``min_placements`` placements
    are eliminated (at least one atom is always kept). Set ``min_placements<=0``
    to disable pruning. Length-stats / ``frozen_ids`` atoms are never dropped or
    rebuilt. Placement acceptance uses ``gap`` via ``place.place_chunk``.

    Returns ``(ids, means, comps, history)``.
    """
    del gap  # enforced inside place.place_chunk defaults; kept for API symmetry
    place, r23, _ = _ensure_imports()
    # Import normalized placement from refine_unnorm_vs_norm_10x
    import refine_unnorm_vs_norm_10x as run10  # type: ignore

    cur_ids = [int(i) for i in ids]
    cur_means = [m.copy() for m in means]
    cur_comps = [c.copy() for c in comps]
    history: list[dict[str, Any]] = []
    all_dropped: list[int] = []

    for it in range(n_iters + 1):
        t0 = time.time()
        gpu_dict = r23.build_gpu_dict(cur_ids, cur_means, cur_comps)
        placements, per_span, cov, total_cols = run10.run_placement(
            all_windows, gpu_dict, normalize
        )
        unexps = [p[4] for p in placements]
        counts = np.zeros(len(cur_ids), dtype=np.int64)
        for _span_id, _w_idx, m_idx, _col, _unexp in placements:
            counts[int(m_idx)] += 1

        dropped_this_iter: list[int] = []
        if min_placements > 0 and len(cur_ids) > 1:
            keep_idx = []
            for i, n in enumerate(counts):
                width = int(cur_means[i].shape[1])
                if is_length_stats_id(cur_ids[i], width, frozen_ids) or int(n) >= min_placements:
                    keep_idx.append(i)
            if not keep_idx:
                # Keep the single most-used atom rather than emptying the dictionary.
                keep_idx = [int(np.argmax(counts))]
            if len(keep_idx) < len(cur_ids):
                dropped_this_iter = [
                    cur_ids[i] for i in range(len(cur_ids)) if i not in set(keep_idx)
                ]
                all_dropped.extend(dropped_this_iter)
                keep_set = set(keep_idx)
                # Remap placement motif indices onto the kept subset.
                old_to_new = {old: new for new, old in enumerate(keep_idx)}
                placements = [
                    (span_id, w_idx, old_to_new[int(m_idx)], col, unexp)
                    for span_id, w_idx, m_idx, col, unexp in placements
                    if int(m_idx) in keep_set
                ]
                counts = counts[keep_idx]
                cur_ids = [cur_ids[i] for i in keep_idx]
                cur_means = [cur_means[i] for i in keep_idx]
                cur_comps = [cur_comps[i] for i in keep_idx]
                # Recompute coverage after pruning dropped atoms' columns.
                widths = [int(m.shape[1]) for m in cur_means]
                covered = sum(widths[int(p[2])] for p in placements)
                cov = covered / total_cols if total_cols else 0.0
                unexps = [p[4] for p in placements]
        rec = {
            "iteration": it,
            "n_placements": len(placements),
            "coverage": float(cov),
            "mean_unexplained": float(np.mean(unexps)) if unexps else float("nan"),
            "median_unexplained": float(np.median(unexps)) if unexps else float("nan"),
            "per_span": per_span,
            "n_atoms": len(cur_ids),
            "dropped_ids": list(dropped_this_iter),
            "placement_counts": {
                str(int(mid)): int(counts[i]) for i, mid in enumerate(cur_ids)
            },
            "elapsed_s": round(time.time() - t0, 2),
        }
        history.append(rec)
        drop_msg = f", dropped={dropped_this_iter}" if dropped_this_iter else ""
        print(
            f"[refine] Iter {it:2d}: placements={len(placements):5d}, cov={cov:.4f}, "
            f"mean_unexp={rec['mean_unexplained']:.4f}, n_atoms={len(cur_ids)}"
            f"{drop_msg} ({rec['elapsed_s']:.1f}s)",
            flush=True,
        )
        if it == n_iters:
            break

        by_motif: dict[int, list[tuple[int, int, int, float]]] = {
            i: [] for i in range(len(cur_ids))
        }
        for span_id, w_idx, m_idx, col, unexp in placements:
            by_motif[int(m_idx)].append((span_id, w_idx, col, float(unexp)))

        new_means, new_comps = [], []
        for m_idx, mid in enumerate(cur_ids):
            w = cur_means[m_idx].shape[1]
            if is_length_stats_id(mid, w, frozen_ids):
                new_means.append(cur_means[m_idx].copy())
                new_comps.append(cur_comps[m_idx].copy())
                continue
            plist = [p for p in by_motif[m_idx] if p[3] <= tau]
            if len(plist) >= 2:
                patches = np.stack(
                    [all_windows[s][wi][:, col : col + w] for s, wi, col, _ in plist],
                    axis=0,
                ).astype(np.float64)
                if normalize:
                    norms = np.linalg.norm(patches.reshape(len(patches), -1), axis=1, keepdims=True)
                    norms = np.maximum(norms, 1e-12)
                    patches = patches / norms[:, :, None]
                m_new, c_new = r23.rebuild_motif(patches, n_components)
                new_means.append(m_new)
                new_comps.append(c_new)
            else:
                new_means.append(cur_means[m_idx].copy())
                new_comps.append(cur_comps[m_idx].copy())
        cur_means, cur_comps = new_means, new_comps
    if all_dropped:
        history.append({"iteration": "summary", "all_dropped_ids": list(all_dropped)})
    return cur_ids, cur_means, cur_comps, history


def _align_patch(patch: np.ndarray, n_freq: int, width: int) -> np.ndarray:
    """Crop/pad a spectrogram patch onto ``(n_freq, width)``."""
    out = np.zeros((n_freq, width), dtype=np.float64)
    f = min(n_freq, int(patch.shape[0]))
    w = min(width, int(patch.shape[1]))
    out[:f, :w] = np.asarray(patch[:f, :w], dtype=np.float64)
    return out


def merge_atoms_from_placements(
    ids: list[int],
    means: list[np.ndarray],
    comps: list[np.ndarray],
    motif_ids: list[int],
    all_windows: list[list[np.ndarray]] | None,
    *,
    normalize: bool = True,
    tau: float = TAU,
    n_components: int = N_COMPONENTS,
    size_hints: dict[int, int] | None = None,
) -> dict[str, Any]:
    """Merge ≥2 atoms by pooling their placements and rebuilding mean+PCA.

    The survivor is the **largest** atom by placement count (ties: ``size_hints``,
    then width, then lower id). Patches are aligned to the survivor's width.
    When ``all_windows`` is None / placement fails, falls back to treating the
    atom means as patches (``rebuild_source="means_fallback"``).

    Returns dict with ``keep_id``, ``drop_ids``, ``mean``, ``components``,
    ``n_patches``, ``placement_counts``, ``rebuild_source``.
    """
    place, r23, _ = _ensure_imports()
    import refine_unnorm_vs_norm_10x as run10  # type: ignore

    merge_ids = sorted({int(m) for m in motif_ids})
    if len(merge_ids) < 2:
        raise ValueError("merge requires at least 2 distinct motif_ids")
    id_to_idx = {int(mid): i for i, mid in enumerate(ids)}
    missing = [m for m in merge_ids if m not in id_to_idx]
    if missing:
        raise ValueError(f"unknown motif ids: {missing}")

    counts = {mid: 0 for mid in merge_ids}
    placement_rows: list[tuple[int, int, int, int, float]] = []
    rebuild_source = "means_fallback"

    if all_windows:
        gpu_dict = r23.build_gpu_dict(ids, means, comps)
        placements, _per_span, _cov, _total = run10.run_placement(
            all_windows, gpu_dict, normalize
        )
        rebuild_source = "gpu_placements"
        for span_id, w_idx, m_idx, col, unexp in placements:
            mid = int(ids[int(m_idx)])
            if mid not in counts:
                continue
            counts[mid] += 1
            if float(unexp) <= float(tau):
                placement_rows.append(
                    (int(span_id), int(w_idx), mid, int(col), float(unexp))
                )

    hints = size_hints or {}

    def _size_key(mid: int) -> tuple[int, int, int, int]:
        # Prefer live placement counts; then caller hints; then width; prefer lower id.
        return (
            int(counts.get(mid, 0)),
            int(hints.get(mid, 0)),
            int(means[id_to_idx[mid]].shape[1]),
            -int(mid),
        )

    keep_id = max(merge_ids, key=_size_key)
    keep_mean = means[id_to_idx[keep_id]]
    n_freq, width = int(keep_mean.shape[0]), int(keep_mean.shape[1])

    patches: list[np.ndarray] = []
    if rebuild_source == "gpu_placements" and placement_rows:
        for span_id, w_idx, mid, col, _unexp in placement_rows:
            src_w = int(means[id_to_idx[mid]].shape[1])
            win = all_windows[span_id][w_idx]
            patch = win[:, col : col + src_w]
            patches.append(_align_patch(patch, n_freq, width))

    if len(patches) < 2:
        # Means fallback (also used when placements are sparse).
        rebuild_source = "means_fallback" if rebuild_source != "gpu_placements" else "placements_plus_means"
        for mid in merge_ids:
            patches.append(_align_patch(means[id_to_idx[mid]], n_freq, width))

    stack = np.stack(patches, axis=0).astype(np.float64)
    if normalize:
        norms = np.linalg.norm(stack.reshape(len(stack), -1), axis=1, keepdims=True)
        norms = np.maximum(norms, 1e-12)
        stack = stack / norms[:, :, None]
    new_mean, new_comp = r23.rebuild_motif(stack, n_components)
    drop_ids = [m for m in merge_ids if m != keep_id]
    return {
        "keep_id": int(keep_id),
        "drop_ids": drop_ids,
        "mean": new_mean,
        "components": new_comp,
        "n_patches": len(stack),
        "placement_counts": {str(k): int(v) for k, v in counts.items()},
        "rebuild_source": rebuild_source,
    }
