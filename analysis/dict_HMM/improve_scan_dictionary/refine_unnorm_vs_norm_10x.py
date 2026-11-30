#!/usr/bin/env python3
"""Compare unnormalized (9-motif) vs normalized dictionaries, each trained on wav 3
with the same refine_iters=1 knobs and then refined 10 times on the 10 2023 spans
in selected_2023_spans.csv.

Outputs under results/unnorm_vs_norm_10x/:
  - unnorm_iter0/, unnorm_iter10/
  - norm_iter0/, norm_iter10/
  - metrics.json (per-iteration stats, per-span, per-motif, correspondence)
  - placements_iter10.json (final placements for both dictionaries)
"""

from __future__ import annotations

import json
import sys
import time
from collections import Counter, defaultdict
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

from analysis.dict_learning.code.cli import load_detections, load_windows  # noqa: E402
from analysis.dictionary_learning_limited_overlap import learn as L  # noqa: E402
import place  # noqa: E402
import refine_2023 as r23  # noqa: E402
import spectro  # noqa: E402
import retrain_controlled as rc  # noqa: E402

GPL_WAV3 = Path("/home/yfreund/whale_processing/result/LeiData/SOCAL_H_76_230427_014845.x.gpl/output")
SPANS_CSV = HERE / "selected_2023_spans.csv"
OUT_DIR = HERE / "results" / "unnorm_vs_norm_10x"

N_ROWS = place.N_ROWS  # 736
N_COMPONENTS = 5
TAU = place.TAU  # 0.4
EPS = place.EPS  # 0.01
N_REFINE = 10
SPAN_SEC = r23.SPAN_SEC
N_WINDOWS = r23.N_WINDOWS

TRAIN_KNOBS = dict(
    k=1,
    eps=0.01,
    w_min=10,
    w_max=40,
    m=10,
    n_min=10,
    refine_iters=1,
    tau=0.4,
    max_outer=50,
    min_coverage=0.7,
    n_components=5,
    rng=0,
)


def train_wav3(normalize: bool):
    """Train on wav 3 with TRAIN_KNOBS, optionally with per-patch unit normalization."""
    orig_explain, orig_crop, orig_rescore = L._explain, L._crop, L._rescore
    try:
        if normalize:
            L._explain = rc.norm_explain
            L._crop = rc.norm_crop
            L._rescore = rc.norm_rescore
        windows = load_windows(GPL_WAV3, None, 0)
        detections = load_detections(GPL_WAV3)
        res = L.learn_limited_overlap(windows, detections, **TRAIN_KNOBS)
    finally:
        L._explain, L._crop, L._rescore = orig_explain, orig_crop, orig_rescore

    ids, means, comps = [], [], []
    for m in res.motifs:
        ids.append(int(m.motif_id))
        mean = m.mean[:N_ROWS, :].astype(np.float64)
        comp = m.basis[:, :N_ROWS, :].astype(np.float64)
        q, _ = np.linalg.qr(comp.reshape(comp.shape[0], -1).T, mode="reduced")
        comp = q.T.reshape(comp.shape)
        means.append(mean)
        comps.append(comp)
    meta = {
        "normalize": normalize,
        "stop_reason": res.stop_reason,
        "n_motifs": len(res.motifs),
        "n_placements_train": len(res.placements),
        "coverage_train": float(res.coverage),
        "passes": res.passes,
        "seed_info": [
            {"motif_id": int(m.motif_id), "window_id": m.window_id, "t_start": int(m.t_start), "width": int(m.width)}
            for m in res.motifs
        ],
    }
    return ids, means, comps, meta


def explain_gpu(window: np.ndarray, dictionary: place.Dictionary, normalize: bool) -> tuple[np.ndarray, np.ndarray]:
    if not normalize:
        return place.explain(window, dictionary)
    spec = cp.asarray(window)
    n_time = spec.shape[1]
    transform = cp.fft.rfft(spec, n=place.NFFT, axis=1)
    product = cp.matmul(dictionary.spectra, transform.T[:, :, None])[:, :, 0]
    dots = cp.fft.irfft(product.T, n=place.NFFT, axis=1)[:, :n_time]
    per = 1 + dictionary.n_components
    dots = dots.reshape(len(dictionary.ids), per, n_time)
    column = cp.concatenate([cp.zeros(1), cp.cumsum(cp.sum(spec * spec, axis=0))])
    fraction = cp.full((len(dictionary.ids), n_time), -cp.inf)
    explained = cp.zeros((len(dictionary.ids), n_time))
    for index, width in enumerate(dictionary.widths):
        n_valid = n_time - int(width) + 1
        energy = column[int(width) : int(width) + n_valid] - column[:n_valid]
        scale = 1.0 / cp.sqrt(cp.maximum(energy, 1e-300))
        mean_dots = dots[index, 0, :n_valid] * scale
        comp_dots = dots[index, 1:, :n_valid] * scale
        centered = 1.0 + dictionary.mean_energy[index] - 2.0 * mean_dots
        projected = cp.sum((comp_dots - dictionary.mean_coeff[index][:, None]) ** 2, axis=0)
        residual = cp.maximum(centered - projected, 0.0)
        gain = 1.0 - residual
        explained[index, :n_valid] = gain
        fraction[index, :n_valid] = cp.where(energy > 0.0, gain, -cp.inf)
    return cp.asnumpy(fraction), cp.asnumpy(explained)


def place_chunk_gpu(windows: list[np.ndarray], dictionary: place.Dictionary, normalize: bool):
    candidates = []
    for index, window in enumerate(windows):
        fraction, explained = explain_gpu(window, dictionary, normalize)
        for score, energy, motif, start in place.greedy(fraction, explained, dictionary.widths):
            candidates.append((score, energy, index, motif, start))
    candidates.sort(key=lambda row: -row[0])
    kept = []
    first_energy = None
    for score, energy, index, motif, start in candidates:
        if first_energy is None:
            first_energy = energy
        elif energy < EPS * first_energy:
            break
        unexplained = 1.0 - score
        if unexplained <= TAU:
            kept.append((index, int(dictionary.ids[motif]), int(start), float(unexplained)))
    return kept


def run_placement(all_windows: list[list[np.ndarray]], gpu_dict: place.Dictionary, normalize: bool):
    per_span = []
    all_placements = []  # (span_id, w_idx, m_idx, col, unexplained)
    total_cols = 0
    covered_cols = 0
    id_to_idx = {mid: i for i, mid in enumerate(gpu_dict.ids)}
    for span_id, wins in enumerate(all_windows):
        rows = place_chunk_gpu(wins, gpu_dict, normalize)
        span_unexp = []
        span_cov = sum(int(gpu_dict.widths[id_to_idx[mid]]) for _, mid, _, _ in rows)
        span_tot = sum(w.shape[1] for w in wins)
        total_cols += span_tot
        covered_cols += span_cov
        for w_idx, mid, col, unexp in rows:
            m_idx = id_to_idx[mid]
            all_placements.append((span_id, w_idx, m_idx, col, float(unexp)))
            span_unexp.append(float(unexp))
        per_span.append(
            {
                "span_id": span_id,
                "n_placements": len(rows),
                "coverage": span_cov / span_tot if span_tot else 0.0,
                "mean_unexplained": float(np.mean(span_unexp)) if span_unexp else float("nan"),
            }
        )
    return all_placements, per_span, covered_cols / total_cols, total_cols


def refine_loop(
    label: str,
    ids: list[int],
    base_means: list[np.ndarray],
    base_comps: list[np.ndarray],
    all_windows: list[list[np.ndarray]],
    normalize: bool,
):
    means = [m.copy() for m in base_means]
    comps = [c.copy() for c in base_comps]
    r23.save_atoms(OUT_DIR / f"{label}_iter0", ids, means, comps)

    history = []
    final_placements = []
    for it in range(N_REFINE + 1):
        t_it = time.time()
        gpu_dict = r23.build_gpu_dict(ids, means, comps)
        placements, per_span, cov, total_cols = run_placement(all_windows, gpu_dict, normalize)
        unexps = [p[4] for p in placements]

        by_motif = {i: [] for i in range(len(ids))}
        for span_id, w_idx, m_idx, col, unexp in placements:
            by_motif[m_idx].append((span_id, w_idx, col, unexp))

        motif_stats = []
        for m_idx, mid in enumerate(ids):
            plist = by_motif[m_idx]
            w = int(means[m_idx].shape[1])
            a = means[m_idx].ravel()
            b = base_means[m_idx].ravel()
            cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
            motif_stats.append(
                {
                    "motif_id": mid,
                    "width": w,
                    "n_placements": len(plist),
                    "covered_cols": len(plist) * w,
                    "coverage_frac": (len(plist) * w) / total_cols,
                    "mean_unexplained": float(np.mean([p[3] for p in plist])) if plist else float("nan"),
                    "cos_to_iter0": cos,
                }
            )

        rec = {
            "iteration": it,
            "n_placements": len(placements),
            "coverage": cov,
            "mean_unexplained": float(np.mean(unexps)) if unexps else float("nan"),
            "median_unexplained": float(np.median(unexps)) if unexps else float("nan"),
            "per_span": per_span,
            "per_motif": motif_stats,
        }
        history.append(rec)
        print(
            f"[{label}] Iter {it:2d}: placements={len(placements):5d}, cov={cov:.4f}, "
            f"mean_unexp={rec['mean_unexplained']:.4f} ({time.time() - t_it:.1f}s)",
            flush=True,
        )

        if it == N_REFINE:
            final_placements = [
                {
                    "span_id": int(s),
                    "w_idx": int(wi),
                    "motif_id": int(ids[mi]),
                    "col": int(col),
                    "width": int(means[mi].shape[1]),
                    "unexplained": float(u),
                }
                for s, wi, mi, col, u in placements
            ]
            r23.save_atoms(OUT_DIR / f"{label}_iter{N_REFINE}", ids, means, comps)
        else:
            new_means, new_comps = [], []
            for m_idx, mid in enumerate(ids):
                plist = [p for p in by_motif[m_idx] if p[3] <= TAU]
                w = means[m_idx].shape[1]
                if len(plist) >= 2:
                    patches = np.stack(
                        [all_windows[s][wi][:, col : col + w] for s, wi, col, _ in plist],
                        axis=0,
                    ).astype(np.float64)
                    if normalize:
                        norms = np.linalg.norm(patches.reshape(len(patches), -1), axis=1, keepdims=True)
                        norms = np.maximum(norms, 1e-12)
                        patches = patches / norms[:, :, None]
                    m_new, c_new = r23.rebuild_motif(patches, N_COMPONENTS)
                    new_means.append(m_new)
                    new_comps.append(c_new)
                else:
                    new_means.append(means[m_idx].copy())
                    new_comps.append(comps[m_idx].copy())
            means, comps = new_means, new_comps

    return history, final_placements, means


def compute_correspondence(
    p_unnorm: list[dict],
    p_norm: list[dict],
    ids_u: list[int],
    ids_n: list[int],
    n_spans: int,
    n_wins: int,
    n_cols: int,
):
    """Column-level and placement-level correspondence between unnorm and norm iter10."""
    idx_u = {mid: i for i, mid in enumerate(ids_u)}
    idx_n = {mid: i for i, mid in enumerate(ids_n)}
    col_mat = np.zeros((len(ids_u), len(ids_n)), dtype=np.int64)
    u_only = np.zeros(len(ids_u), dtype=np.int64)
    n_only = np.zeros(len(ids_n), dtype=np.int64)

    by_win_u = defaultdict(list)
    by_win_n = defaultdict(list)
    for p in p_unnorm:
        by_win_u[(p["span_id"], p["w_idx"])].append(p)
    for p in p_norm:
        by_win_n[(p["span_id"], p["w_idx"])].append(p)

    for s in range(n_spans):
        for w in range(n_wins):
            cu = np.full(n_cols, -1, dtype=np.int32)
            cn = np.full(n_cols, -1, dtype=np.int32)
            for p in by_win_u[(s, w)]:
                cu[p["col"] : p["col"] + p["width"]] = idx_u[p["motif_id"]]
            for p in by_win_n[(s, w)]:
                cn[p["col"] : p["col"] + p["width"]] = idx_n[p["motif_id"]]
            both = (cu >= 0) & (cn >= 0)
            if np.any(both):
                np.add.at(col_mat, (cu[both], cn[both]), 1)
            uo = (cu >= 0) & (cn < 0)
            if np.any(uo):
                np.add.at(u_only, cu[uo], 1)
            no = (cn >= 0) & (cu < 0)
            if np.any(no):
                np.add.at(n_only, cn[no], 1)

    return {
        "ids_unnorm": ids_u,
        "ids_norm": ids_n,
        "col_overlap_matrix": col_mat.tolist(),
        "unnorm_only_cols": u_only.tolist(),
        "norm_only_cols": n_only.tolist(),
        "total_both_cols": int(col_mat.sum()),
        "total_unnorm_cols": int(col_mat.sum() + u_only.sum()),
        "total_norm_cols": int(col_mat.sum() + n_only.sum()),
    }


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print("1. Training unnormalized (9-motif) dictionary on wav 3...", flush=True)
    ids_u, means_u, comps_u, meta_u = train_wav3(normalize=False)
    print(f"   unnorm: {meta_u['n_motifs']} motifs, cov={meta_u['coverage_train']:.4f}, stop={meta_u['stop_reason']}", flush=True)

    print("2. Training normalized dictionary on wav 3 (same knobs)...", flush=True)
    ids_n, means_n, comps_n, meta_n = train_wav3(normalize=True)
    print(f"   norm:   {meta_n['n_motifs']} motifs, cov={meta_n['coverage_train']:.4f}, stop={meta_n['stop_reason']}", flush=True)

    spans_df = pd.read_csv(SPANS_CSV)
    print(f"3. Loading {len(spans_df)} 2023 spans ({len(spans_df) * N_WINDOWS} windows)...", flush=True)
    all_windows: list[list[np.ndarray]] = []
    for _, row in spans_df.iterrows():
        wav = Path(row["wav_path"])
        samples = spectro.read_seconds(wav, float(row["start_sec"]), SPAN_SEC)
        wins = [
            spectro.window_spectrogram(samples[i * 75 * 10000 : (i + 1) * 75 * 10000], N_ROWS)
            for i in range(N_WINDOWS)
        ]
        all_windows.append(wins)
    n_cols = all_windows[0][0].shape[1]
    print(f"   Spectrograms ready in {time.time() - t0:.1f}s (n_cols={n_cols})", flush=True)

    print(f"4. Refining unnormalized dictionary {N_REFINE}x...", flush=True)
    hist_u, pl_u, _ = refine_loop("unnorm", ids_u, means_u, comps_u, all_windows, normalize=False)

    print(f"5. Refining normalized dictionary {N_REFINE}x...", flush=True)
    hist_n, pl_n, _ = refine_loop("norm", ids_n, means_n, comps_n, all_windows, normalize=True)

    print("6. Computing correspondence...", flush=True)
    corr = compute_correspondence(pl_u, pl_n, ids_u, ids_n, len(all_windows), N_WINDOWS, n_cols)

    metrics = {
        "train_knobs": TRAIN_KNOBS,
        "n_refine": N_REFINE,
        "unnorm_train": meta_u,
        "norm_train": meta_n,
        "unnorm_history": hist_u,
        "norm_history": hist_n,
        "correspondence": corr,
    }
    (OUT_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    (OUT_DIR / "placements_iter10.json").write_text(
        json.dumps({"unnorm": pl_u, "norm": pl_n}) + "\n"
    )
    print(f"\nDone in {time.time() - t0:.1f}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
