#!/usr/bin/env python3
"""Iteratively split the largest motif N times (unit-normalized, PC2–PC5 excluding PC1),
running 1 refinement pass on the 10 x 45-min 2023 spans after each split.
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
import split_motif as sm  # noqa: E402
import spectro  # noqa: E402

RESULTS = HERE / "results"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=5, help="Number of largest-cluster splits")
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

    ids, means, comps = sm.load_saved_dict(args.src)
    gpu_dict = r23.build_gpu_dict(ids, means, comps)
    placements, _, cov = r23.run_placement(all_windows, gpu_dict)
    print(
        f"Start ({len(ids)} motifs): total={len(placements)}, cov={cov:.4f}, "
        f"mean_unexp={np.mean([p[4] for p in placements]):.4f}"
    )

    steps_log = []
    for step in range(1, args.steps + 1):
        t_s = time.time()
        by_motif = {i: [] for i in range(len(ids))}
        for s, wi, m_idx, col, u in placements:
            if u <= r23.TAU:
                by_motif[m_idx].append((s, wi, col, u))

        # Pick motif with largest number of accepted placements
        target_idx = max(range(len(ids)), key=lambda i: len(by_motif[i]))
        target_id = ids[target_idx]
        new_id = max(ids) + 1
        target_plist = by_motif[target_idx]
        w = means[target_idx].shape[1]

        patches = np.stack(
            [all_windows[s][wi][:, col : col + w] for s, wi, col, _ in target_plist], axis=0
        ).astype(np.float64)
        labels, _ = sm.bipartition_patches(patches)
        n0, n1 = int(np.sum(labels == 0)), int(np.sum(labels == 1))

        m_a, c_a = r23.rebuild_motif(patches[labels == 0], r23.N_COMPONENTS)
        m_b, c_b = r23.rebuild_motif(patches[labels == 1], r23.N_COMPONENTS)

        ids = list(ids) + [new_id]
        means = list(means)
        comps = list(comps)
        means[target_idx], comps[target_idx] = m_a, c_a
        means.append(m_b)
        comps.append(c_b)

        # 1 refinement pass: place -> rebuild -> re-place
        gpu_dict = r23.build_gpu_dict(ids, means, comps)
        placements_mid, _, _ = r23.run_placement(all_windows, gpu_dict)
        by_mid = {i: [] for i in range(len(ids))}
        for s, wi, m_idx, col, u in placements_mid:
            if u <= r23.TAU:
                by_mid[m_idx].append((s, wi, col, u))

        new_means, new_comps = [], []
        for m_idx in range(len(ids)):
            plist = by_mid[m_idx]
            wm = means[m_idx].shape[1]
            if len(plist) >= 2:
                ps = np.stack([all_windows[s][wi][:, col : col + wm] for s, wi, col, _ in plist], axis=0).astype(np.float64)
                mm, cc = r23.rebuild_motif(ps, r23.N_COMPONENTS)
                new_means.append(mm)
                new_comps.append(cc)
            else:
                new_means.append(means[m_idx].copy())
                new_comps.append(comps[m_idx].copy())
        means, comps = new_means, new_comps

        gpu_dict = r23.build_gpu_dict(ids, means, comps)
        placements, _, cov = r23.run_placement(all_windows, gpu_dict)
        mean_unexp = float(np.mean([p[4] for p in placements]))
        n_a_after = sum(1 for p in placements if p[2] == target_idx)
        n_b_after = sum(1 for p in placements if p[2] == len(ids) - 1)
        cos_ab = float(
            np.dot(means[target_idx].ravel(), means[-1].ravel())
            / (np.linalg.norm(means[target_idx]) * np.linalg.norm(means[-1]) + 1e-12)
        )

        rec = {
            "step": step,
            "n_motifs": len(ids),
            "split_motif_id": int(target_id),
            "new_motif_id": int(new_id),
            "parent_before": len(target_plist),
            "bipartition_a": n0,
            "bipartition_b": n1,
            "a_after": n_a_after,
            "b_after": n_b_after,
            "cos_a_b": cos_ab,
            "total_placements": len(placements),
            "coverage": cov,
            "mean_unexplained": mean_unexp,
        }
        steps_log.append(rec)
        print(
            f"Step {step} ({len(ids)} motifs): split M{target_id:03d} ({len(target_plist)}) -> "
            f"M{target_id:03d}={n_a_after} + M{new_id:03d}={n_b_after} (cos={cos_ab:.3f}) | "
            f"total={len(placements)}, cov={cov:.4f}, unexp={mean_unexp:.4f} ({time.time() - t_s:.1f}s)"
        )

    per_motif_final = []
    for m_idx, mid in enumerate(ids):
        us = [p[4] for p in placements if p[2] == m_idx]
        per_motif_final.append(
            {
                "motif_id": int(mid),
                "width": int(means[m_idx].shape[1]),
                "n_placements": len(us),
                "mean_unexplained": float(np.mean(us)) if us else float("nan"),
            }
        )

    out_dir = RESULTS / f"after_split_{args.steps}x"
    r23.save_atoms(out_dir, ids, means, comps)
    (out_dir / "split_5x_summary.json").write_text(
        json.dumps({"steps": steps_log, "per_motif_final": per_motif_final}, indent=2) + "\n"
    )
    print(f"\nSaved {len(ids)} motifs -> {out_dir} (total {time.time() - t0:.1f}s)")


if __name__ == "__main__":
    main()
