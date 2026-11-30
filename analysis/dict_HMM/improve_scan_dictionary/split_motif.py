#!/usr/bin/env python3
"""Split one motif (default: M021) from results/after_dict_iter2 into two motifs,
run one refinement pass on the 10 x 45-min 2023 spans, and save results/after_split_M{id}/.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import refine_2023 as r23  # noqa: E402
import spectro  # noqa: E402

RESULTS = HERE / "results"


def load_saved_dict(d: Path) -> tuple[list[int], list[np.ndarray], list[np.ndarray]]:
    ids = sorted(int(p.stem.split("_")[1]) for p in d.glob("template_*.npy"))
    means = [np.load(d / f"mean_{mid:03d}.npy").astype(np.float64) for mid in ids]
    comps = [np.load(d / f"template_{mid:03d}.npy").astype(np.float64) for mid in ids]
    return ids, means, comps


def bipartition_patches(patches: np.ndarray, n_trials: int = 16, max_iter: int = 30, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """2-means bipartition of unit-L2-normalized patches in PC2–PC5 (excluding PC1).
    Returns (labels in {0, 1}, coords_2d [PC2, PC3] for plotting).
    """
    n_p = patches.shape[0]
    flat_raw = patches.reshape(n_p, -1)
    norms = np.linalg.norm(flat_raw, axis=1, keepdims=True)
    flat_unit = flat_raw / np.maximum(norms, 1e-12)
    flat = flat_unit - flat_unit.mean(axis=0, keepdims=True)
    # PC2–PC5 scores via Gram matrix (exclude PC1 at index 0)
    gram = flat @ flat.T
    evals, evecs = np.linalg.eigh(gram)
    order = np.argsort(evals)[::-1][1:5]
    evals_pos = np.maximum(evals[order], 0.0)
    coords = evecs[:, order] * np.sqrt(evals_pos)[None, :]  # (n_p, 4): PC2..PC5

    rng = np.random.default_rng(seed)
    best_sse = float("inf")
    best_labels = np.zeros(n_p, dtype=int)

    for _ in range(n_trials):
        idx = rng.choice(n_p, size=2, replace=False)
        centers = coords[idx].copy()
        labels = np.zeros(n_p, dtype=int)
        for _ in range(max_iter):
            d0 = np.sum((coords - centers[0]) ** 2, axis=1)
            d1 = np.sum((coords - centers[1]) ** 2, axis=1)
            new_labels = (d1 < d0).astype(int)
            if np.array_equal(new_labels, labels):
                break
            labels = new_labels
            if np.all(labels == 0) or np.all(labels == 1):
                break
            centers[0] = coords[labels == 0].mean(axis=0)
            centers[1] = coords[labels == 1].mean(axis=0)
        if np.all(labels == 0) or np.all(labels == 1):
            continue
        sse = float(
            np.sum((coords[labels == 0] - centers[0]) ** 2)
            + np.sum((coords[labels == 1] - centers[1]) ** 2)
        )
        if sse < best_sse:
            best_sse = sse
            best_labels = labels.copy()

    # Order cluster 0 as the larger cluster
    if np.sum(best_labels == 1) > np.sum(best_labels == 0):
        best_labels = 1 - best_labels
    return best_labels, coords[:, :2]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--motif", type=int, default=21, help="Motif ID to split (default: 21)")
    ap.add_argument("--src", type=Path, default=RESULTS / "after_dict_iter2")
    args = ap.parse_args()

    t0 = time.time()
    spans_df = pd.read_csv(HERE / "selected_2023_spans.csv")
    print(f"Loading whitened spectrograms for {len(spans_df)} spans...")
    all_windows = []
    for _, row in spans_df.iterrows():
        samples = spectro.read_seconds(Path(row["wav_path"]), float(row["start_sec"]), r23.SPAN_SEC)
        wins = [
            spectro.window_spectrogram(samples[i * 75 * 10000 : (i + 1) * 75 * 10000], r23.N_ROWS)
            for i in range(r23.N_WINDOWS)
        ]
        all_windows.append(wins)

    ids, means, comps = load_saved_dict(args.src)
    if args.motif not in ids:
        raise SystemExit(f"Motif {args.motif} not found in {ids}")
    target_idx = ids.index(args.motif)
    new_id = max(ids) + 1

    # Place current dictionary to extract target motif's accepted patches
    gpu_dict = r23.build_gpu_dict(ids, means, comps)
    placements_before, _, cov_before = r23.run_placement(all_windows, gpu_dict)
    unexp_before = [p[4] for p in placements_before]
    w = means[target_idx].shape[1]
    target_plist = [
        (s, wi, col, u) for s, wi, m_idx, col, u in placements_before if m_idx == target_idx and u <= r23.TAU
    ]
    print(
        f"Before split: total={len(placements_before)}, cov={cov_before:.4f}, "
        f"mean_unexp={np.mean(unexp_before):.4f} | M{args.motif:03d} patches={len(target_plist)}"
    )

    patches = np.stack(
        [all_windows[s][wi][:, col : col + w] for s, wi, col, _ in target_plist], axis=0
    ).astype(np.float64)
    labels, coords2d = bipartition_patches(patches)
    n0, n1 = int(np.sum(labels == 0)), int(np.sum(labels == 1))
    print(f"Bipartition M{args.motif:03d}: cluster A={n0}, cluster B={n1}")

    m_a, c_a = r23.rebuild_motif(patches[labels == 0], r23.N_COMPONENTS)
    m_b, c_b = r23.rebuild_motif(patches[labels == 1], r23.N_COMPONENTS)

    # Replace target with (M_target = A) and append (M_new_id = B)
    ids_split = list(ids) + [new_id]
    means_split = list(means)
    comps_split = list(comps)
    means_split[target_idx] = m_a
    comps_split[target_idx] = c_a
    means_split.append(m_b)
    comps_split.append(c_b)

    # Run 1 refinement pass with the split dictionary
    gpu_split = r23.build_gpu_dict(ids_split, means_split, comps_split)
    placements_after, _, cov_after = r23.run_placement(all_windows, gpu_split)
    unexp_after = [p[4] for p in placements_after]

    by_motif = {i: [] for i in range(len(ids_split))}
    for s, wi, m_idx, col, u in placements_after:
        by_motif[m_idx].append((s, wi, col, u))

    # Rebuild after placement
    ref_means, ref_comps = [], []
    for m_idx in range(len(ids_split)):
        plist = [p for p in by_motif[m_idx] if p[3] <= r23.TAU]
        wm = means_split[m_idx].shape[1]
        if len(plist) >= 2:
            ps = np.stack([all_windows[s][wi][:, col : col + wm] for s, wi, col, _ in plist], axis=0).astype(np.float64)
            mm, cc = r23.rebuild_motif(ps, r23.N_COMPONENTS)
            ref_means.append(mm)
            ref_comps.append(cc)
        else:
            ref_means.append(means_split[m_idx].copy())
            ref_comps.append(comps_split[m_idx].copy())

    # Final evaluation after 1 refine pass
    gpu_final = r23.build_gpu_dict(ids_split, ref_means, ref_comps)
    placements_final, _, cov_final = r23.run_placement(all_windows, gpu_final)
    unexp_final = [p[4] for p in placements_final]

    n_a_final = sum(1 for p in placements_final if p[2] == target_idx)
    n_b_final = sum(1 for p in placements_final if p[2] == len(ids_split) - 1)
    u_a_final = [p[4] for p in placements_final if p[2] == target_idx]
    u_b_final = [p[4] for p in placements_final if p[2] == len(ids_split) - 1]
    cos_ab = float(
        np.dot(ref_means[target_idx].ravel(), ref_means[-1].ravel())
        / (np.linalg.norm(ref_means[target_idx]) * np.linalg.norm(ref_means[-1]) + 1e-12)
    )

    out_dir = RESULTS / f"after_split_M{args.motif:03d}"
    r23.save_atoms(out_dir, ids_split, ref_means, ref_comps)
    np.savez(out_dir / "split_pca.npz", coords2d=coords2d.astype(np.float32), labels=labels.astype(np.int32))

    per_motif_final = []
    for m_idx, mid in enumerate(ids_split):
        us = [p[4] for p in placements_final if p[2] == m_idx]
        per_motif_final.append(
            {
                "motif_id": int(mid),
                "width": int(ref_means[m_idx].shape[1]),
                "n_placements": len(us),
                "mean_unexplained": float(np.mean(us)) if us else float("nan"),
            }
        )

    summary = {
        "split_motif_id": args.motif,
        "new_motif_id": new_id,
        "before": {
            "n_placements": len(placements_before),
            "coverage": cov_before,
            "mean_unexplained": float(np.mean(unexp_before)),
            "target_placements": len(target_plist),
            "target_mean_unexplained": float(np.mean([p[3] for p in target_plist])),
        },
        "bipartition": {"n_a": n0, "n_b": n1},
        "after_split_refine1": {
            "n_placements": len(placements_final),
            "coverage": cov_final,
            "mean_unexplained": float(np.mean(unexp_final)),
            "a_placements": n_a_final,
            "a_mean_unexplained": float(np.mean(u_a_final)) if u_a_final else float("nan"),
            "b_placements": n_b_final,
            "b_mean_unexplained": float(np.mean(u_b_final)) if u_b_final else float("nan"),
            "cos_a_b": cos_ab,
            "per_motif": per_motif_final,
        },
    }
    (out_dir / "split_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(
        f"After split + 1 refine: total={len(placements_final)}, cov={cov_final:.4f}, "
        f"mean_unexp={np.mean(unexp_final):.4f} | "
        f"M{args.motif:03d}={n_a_final} (unexp {np.mean(u_a_final):.4f}), "
        f"M{new_id:03d}={n_b_final} (unexp {np.mean(u_b_final):.4f}), cos(A,B)={cos_ab:.3f} "
        f"({time.time() - t0:.1f}s)"
    )


if __name__ == "__main__":
    main()
