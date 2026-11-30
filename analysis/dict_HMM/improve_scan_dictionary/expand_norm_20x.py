#!/usr/bin/env python3
"""Expand the 9-motif normalized iter-10 dictionary by adding up to 20 new motifs
from currently uncovered segments of the 10 2023 spans.

Each outer loop (1..20):
  1. Identify uncovered contiguous segments (length >= 10) under current placements.
  2. Sample 20 random trial crops (width 10..25) from uncovered segments.
  3. Score all 20 trial seeds on GPU on the uncovered columns; pick the trial that
     covers the most uncovered columns (unexplained <= 0.4).
  4. Rebuild the winning seed (unit-norm patches -> mean + 5 PCs), append to the
     dictionary, and run 1 GPU placement + rebuild pass on the full dictionary.

Outputs under results/unnorm_vs_norm_10x/norm_expanded_20/:
  - atoms_final/
  - metrics.json
  - placements_final.json
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import cupy as cp
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
FIND_SONGS = REPO / "analysis" / "dict_HMM" / "find_songs"
for p in (REPO, HERE, FIND_SONGS):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import place  # noqa: E402
import refine_2023 as r23  # noqa: E402
import refine_unnorm_vs_norm_10x as run10  # noqa: E402
import spectro  # noqa: E402

RES = HERE / "results" / "unnorm_vs_norm_10x"
OUT = RES / "norm_expanded_20"

N_OUTER = 20
N_TRIALS = 20
W_MIN = 10
W_MAX = 25
N_MIN_NEW = 10
TAU = place.TAU  # 0.4
N_COMPONENTS = 5


def fast_rebuild_norm(patches: np.ndarray, n_components: int) -> tuple[np.ndarray, np.ndarray]:
    """Unit-normalize patches (N, F, W) and compute mean + top n_components PCs.
    Uses covariance/SVD on whichever dimension is smaller for speed."""
    n_p, n_freq, width = patches.shape
    flat = patches.reshape(n_p, -1).astype(np.float64)
    norms = np.linalg.norm(flat, axis=1, keepdims=True)
    flat = flat / np.maximum(norms, 1e-12)
    mean_flat = flat.mean(axis=0)
    centered = flat - mean_flat[None, :]

    # Always fast: if n_p > 1500, subsample 1500 for PCs (mean uses all patches)
    sub = centered if n_p <= 1500 else centered[np.linspace(0, n_p - 1, 1500, dtype=int)]
    gram = sub @ sub.T
    evals, evecs = np.linalg.eigh(gram)
    order = np.argsort(evals)[::-1]
    k = min(n_components, len(sub))
    comps = []
    for idx in order[:k]:
        if evals[idx] <= 1e-12:
            break
        v = sub.T @ evecs[:, idx]
        norm = np.linalg.norm(v)
        if norm <= 1e-12:
            continue
        v /= norm
        if np.dot(v, mean_flat) < 0:
            v = -v
        comps.append(v)
    if not comps:
        m_norm = np.linalg.norm(mean_flat)
        comps.append(mean_flat / m_norm if m_norm > 0 else np.zeros_like(mean_flat))
    while len(comps) < n_components:
        comps.append(np.zeros_like(mean_flat))
    comp_arr = np.stack(comps, axis=0)
    nz = np.linalg.norm(comp_arr, axis=1) > 1e-12
    if np.any(nz):
        q, _ = np.linalg.qr(comp_arr[nz].T, mode="reduced")
        comp_arr[nz] = q.T
    return mean_flat.reshape(n_freq, width), comp_arr.reshape(n_components, n_freq, width)


def find_uncovered_segments(
    placements: list[tuple[int, int, int, int, float]],
    widths: list[int],
    n_spans: int,
    n_wins: int,
    n_cols: int,
) -> tuple[dict[tuple[int, int], np.ndarray], list[tuple[int, int, int, int]]]:
    """Return (cov_masks, uncovered_segments) where each segment is (span_id, w_idx, start, end)."""
    masks = {(s, w): np.zeros(n_cols, dtype=bool) for s in range(n_spans) for w in range(n_wins)}
    for s, wi, mi, col, _ in placements:
        masks[(s, wi)][col : col + widths[mi]] = True
    segs = []
    for (s, wi), m in masks.items():
        # contiguous False runs of length >= W_MIN
        padded = np.concatenate([[True], m, [True]])
        diff = np.diff(padded.astype(np.int8))
        starts = np.where(diff == -1)[0]
        ends = np.where(diff == 1)[0]
        for a, b in zip(starts, ends):
            if b - a >= W_MIN:
                segs.append((s, wi, int(a), int(b)))
    return masks, segs


def score_trial_seeds_gpu(
    seeds: list[np.ndarray],
    all_windows: list[list[np.ndarray]],
    cov_masks: dict[tuple[int, int], np.ndarray],
) -> tuple[int, list[tuple[int, int, int]], list[int]]:
    """Score all N_TRIALS unit-norm 1-component seeds on uncovered columns via GPU FFT.
    Returns (best_trial_idx, best_placements[(s, wi, col)], covered_cols_per_trial)."""
    n_t = len(seeds)
    t_widths = np.array([s.shape[1] for s in seeds], dtype=np.int32)
    rev = np.stack([np.pad(s[:, ::-1], ((0, 0), (0, place.NFFT - s.shape[1]))) for s in seeds])
    spectra = cp.asarray(np.conj(np.fft.rfft(rev, axis=2)).transpose(2, 0, 1).astype(np.complex64))

    trial_pls: list[list[tuple[int, int, int]]] = [[] for _ in range(n_t)]
    trial_cov = [0] * n_t

    for s, wins in enumerate(all_windows):
        for wi, w in enumerate(wins):
            cov = cov_masks[(s, wi)]
            if np.all(cov):
                continue
            spec = cp.asarray(w)
            n_time = spec.shape[1]
            tr = cp.fft.rfft(spec, n=place.NFFT, axis=1)
            prod = cp.matmul(spectra, tr.T[:, :, None])[:, :, 0]
            dots = cp.asnumpy(cp.fft.irfft(prod.T, n=place.NFFT, axis=1)[:, :n_time])
            col_e = np.concatenate([[0.0], np.cumsum(np.sum(w.astype(np.float64) ** 2, axis=0))])

            for ti in range(n_t):
                tw = int(t_widths[ti])
                nv = n_time - tw + 1
                if nv <= 0:
                    continue
                # Valid starts must be completely uncovered
                cov_win = np.lib.stride_tricks.sliding_window_view(cov, tw).any(axis=1)
                energy = col_e[tw : tw + nv] - col_e[:nv]
                frac = np.where((~cov_win) & (energy > 0.0), (dots[ti, :nv] ** 2) / np.maximum(energy, 1e-300), -np.inf)
                # Greedy non-overlapping for this 1-component trial seed (looser pre-PCA gate;
                # full dictionary still enforces strict TAU = 0.4 after 5-PC rebuild)
                thresh = 0.35
                if np.max(frac) < thresh:
                    continue
                sc = frac.copy()
                while True:
                    idx = int(np.argmax(sc))
                    if sc[idx] < thresh:
                        break
                    trial_pls[ti].append((s, wi, idx))
                    trial_cov[ti] += tw
                    sc[max(0, idx - tw + 1) : idx + tw] = -np.inf

    best_ti = int(np.argmax(trial_cov))
    return best_ti, trial_pls[best_ti], trial_cov


def main() -> None:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)

    # Load 9-motif normalized iter 10 dictionary
    m_meta = json.loads((RES / "metrics.json").read_text())
    ids = list(m_meta["correspondence"]["ids_norm"])
    base_dir = RES / "norm_iter10"
    means = [np.load(base_dir / f"mean_{mid:03d}.npy").astype(np.float64) for mid in ids]
    comps = [np.load(base_dir / f"template_{mid:03d}.npy").astype(np.float64) for mid in ids]

    print(f"Loaded {len(ids)} normalized iter-10 motifs: {ids}", flush=True)
    spans_df = pd.read_csv(run10.SPANS_CSV)
    all_windows: list[list[np.ndarray]] = []
    for _, row in spans_df.iterrows():
        samples = spectro.read_seconds(Path(row["wav_path"]), float(row["start_sec"]), run10.SPAN_SEC)
        wins = [
            spectro.window_spectrogram(samples[i * 75 * 10000 : (i + 1) * 75 * 10000], run10.N_ROWS)
            for i in range(run10.N_WINDOWS)
        ]
        all_windows.append(wins)
    n_spans, n_wins, n_cols = len(all_windows), len(all_windows[0]), all_windows[0][0].shape[1]
    print(f"Spectrograms ready in {time.time() - t0:.1f}s", flush=True)

    # Initial placement
    gpu_dict = r23.build_gpu_dict(ids, means, comps)
    placements, _, cov, total_cols = run10.run_placement(all_windows, gpu_dict, normalize=True)
    mean_u = float(np.mean([p[4] for p in placements]))
    print(f"Start: motifs={len(ids)}, placements={len(placements)}, cov={cov:.4f}, unexp={mean_u:.4f}", flush=True)

    rng = np.random.default_rng(0)
    history = [{
        "outer": 0,
        "added_motif_id": None,
        "n_motifs": len(ids),
        "n_placements": len(placements),
        "coverage": cov,
        "mean_unexplained": mean_u,
    }]

    next_id = 100
    for outer in range(1, N_OUTER + 1):
        t_o = time.time()
        widths = [m.shape[1] for m in means]
        cov_masks, segs = find_uncovered_segments(placements, widths, n_spans, n_wins, n_cols)
        if not segs:
            print(f"Outer {outer:2d}: no uncovered segments >= {W_MIN} cols; stopping.", flush=True)
            break

        # Sample 20 random trial seeds from uncovered segments (weighted by segment length)
        seg_lens = np.array([b - a for _, _, a, b in segs], dtype=np.float64)
        probs = seg_lens / seg_lens.sum()
        seeds = []
        seed_info = []
        for _ in range(N_TRIALS):
            si = int(rng.choice(len(segs), p=probs))
            s, wi, a, b = segs[si]
            max_w = min(W_MAX, b - a)
            tw = int(rng.integers(W_MIN, max_w + 1))
            c0 = int(rng.integers(a, b - tw + 1))
            patch = all_windows[s][wi][:, c0 : c0 + tw].astype(np.float64)
            norm = float(np.linalg.norm(patch))
            seeds.append(patch / norm if norm > 0 else patch)
            seed_info.append((s, wi, c0, tw))

        best_ti, best_pls, trial_covs = score_trial_seeds_gpu(seeds, all_windows, cov_masks)
        if len(best_pls) < N_MIN_NEW:
            print(
                f"Outer {outer:2d}: best trial had only {len(best_pls)} placements (< {N_MIN_NEW}); stopping.",
                flush=True,
            )
            break

        # Rebuild winning seed from its uncovered placements
        tw = seeds[best_ti].shape[1]
        new_patches = np.stack([all_windows[s][wi][:, col : col + tw] for s, wi, col in best_pls], axis=0)
        m_new, c_new = fast_rebuild_norm(new_patches, N_COMPONENTS)

        ids.append(next_id)
        means.append(m_new)
        comps.append(c_new)
        added_id = next_id
        next_id += 1

        # 1 full placement + rebuild pass on the expanded dictionary
        gpu_dict = r23.build_gpu_dict(ids, means, comps)
        placements, _, cov, total_cols = run10.run_placement(all_windows, gpu_dict, normalize=True)
        by_m = {i: [] for i in range(len(ids))}
        for s, wi, mi, col, u in placements:
            by_m[mi].append((s, wi, col, u))
        for mi in range(len(ids)):
            plist = [p for p in by_m[mi] if p[3] <= TAU]
            if len(plist) >= 2:
                w = means[mi].shape[1]
                ps = np.stack([all_windows[s][wi][:, col : col + w] for s, wi, col, _ in plist], axis=0)
                means[mi], comps[mi] = fast_rebuild_norm(ps, N_COMPONENTS)

        # Re-evaluate after rebuild
        gpu_dict = r23.build_gpu_dict(ids, means, comps)
        placements, _, cov, total_cols = run10.run_placement(all_windows, gpu_dict, normalize=True)
        mean_u = float(np.mean([p[4] for p in placements]))

        history.append({
            "outer": outer,
            "added_motif_id": added_id,
            "added_width": int(tw),
            "best_trial_placements": len(best_pls),
            "best_trial_cols": int(trial_covs[best_ti]),
            "n_motifs": len(ids),
            "n_placements": len(placements),
            "coverage": cov,
            "mean_unexplained": mean_u,
        })
        print(
            f"Outer {outer:2d}: +M{added_id} (w={tw:2d}, trial_pl={len(best_pls):4d}) -> "
            f"motifs={len(ids):2d}, pl={len(placements):5d}, cov={cov:.4f}, unexp={mean_u:.4f} ({time.time() - t_o:.1f}s)",
            flush=True,
        )

    # Save final atoms, per-motif stats, and placements
    r23.save_atoms(OUT / "atoms_final", ids, means, comps)
    by_m = {i: [] for i in range(len(ids))}
    for s, wi, mi, col, u in placements:
        by_m[mi].append((s, wi, col, u))
    per_motif = []
    for mi, mid in enumerate(ids):
        plist = by_m[mi]
        w = int(means[mi].shape[1])
        per_motif.append({
            "motif_id": int(mid),
            "width": w,
            "n_placements": len(plist),
            "coverage_frac": (len(plist) * w) / total_cols,
            "mean_unexplained": float(np.mean([p[3] for p in plist])) if plist else float("nan"),
        })

    (OUT / "metrics.json").write_text(json.dumps({
        "history": history,
        "per_motif_final": per_motif,
    }, indent=2) + "\n")
    (OUT / "placements_final.json").write_text(json.dumps([
        {"span_id": int(s), "w_idx": int(wi), "motif_id": int(ids[mi]), "col": int(col),
         "width": int(means[mi].shape[1]), "unexplained": float(u)}
        for s, wi, mi, col, u in placements
    ]) + "\n")
    print(f"\nDone in {time.time() - t0:.1f}s -> {OUT}", flush=True)


if __name__ == "__main__":
    main()
