#!/usr/bin/env python3
"""Find pairs of motifs in a dictionary that are frequently second-best for each other
relative to min(n_placements_a, n_placements_b).
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import refine_2023 as r23  # noqa: E402
import place  # noqa: E402
import split_motif as sm  # noqa: E402
import spectro  # noqa: E402

RESULTS = HERE / "results"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, default=RESULTS / "after_split_5x")
    ap.add_argument("--shift", type=int, default=3, help="Max +/- column shift when scoring runner-up")
    ap.add_argument("--min-n", type=int, default=10, help="Min placements for smaller motif in summary")
    args = ap.parse_args()

    t0 = time.time()
    spans_df = pd.read_csv(HERE / "selected_2023_spans.csv")
    ids, means, comps = sm.load_saved_dict(args.src)
    n_m = len(ids)
    gpu_dict = r23.build_gpu_dict(ids, means, comps)
    id_to_idx = {mid: i for i, mid in enumerate(ids)}

    counts = np.zeros(n_m, dtype=np.int64)
    second_counts = np.zeros((n_m, n_m), dtype=np.int64)
    gap_sums = np.zeros((n_m, n_m), dtype=np.float64)

    for _, row in spans_df.iterrows():
        samples = spectro.read_seconds(Path(row["wav_path"]), float(row["start_sec"]), r23.SPAN_SEC)
        wins = [
            spectro.window_spectrogram(samples[i * 75 * 10000 : (i + 1) * 75 * 10000], r23.N_ROWS)
            for i in range(r23.N_WINDOWS)
        ]
        # Compute explain() once per window and also run place_chunk()
        fracs = []
        candidates = []
        for wi, w in enumerate(wins):
            frac, expl = place.explain(w, gpu_dict, normalize=True)
            fracs.append(frac)
            for score, energy, motif, start in place.greedy(frac, expl, gpu_dict.widths):
                candidates.append((score, energy, wi, motif, start))
        candidates.sort(key=lambda r: -r[0])

        first_energy = None
        for score, energy, wi, m_idx, col in candidates:
            if first_energy is None:
                first_energy = energy
            elif energy < place.EPS * first_energy:
                break
            if 1.0 - score > place.TAU:
                continue

            counts[m_idx] += 1
            frac = fracs[wi]  # (n_m, n_cols)
            n_cols = frac.shape[1]
            lo = max(0, col - args.shift)
            hi = min(n_cols, col + args.shift + 1)
            # Best score of each motif near col
            local_best = np.max(frac[:, lo:hi], axis=1)
            local_best[m_idx] = -np.inf
            runner_up = int(np.argmax(local_best))
            ru_score = float(local_best[runner_up])
            if np.isfinite(ru_score):
                second_counts[m_idx, runner_up] += 1
                gap_sums[m_idx, runner_up] += max(0.0, float(score) - ru_score)

    rows = []
    for i in range(n_m):
        for j in range(i + 1, n_m):
            c_ij = int(second_counts[i, j])
            c_ji = int(second_counts[j, i])
            tot = c_ij + c_ji
            if tot == 0:
                continue
            ni, nj = int(counts[i]), int(counts[j])
            mn = min(ni, nj)
            if mn < args.min_n:
                continue
            avg_gap = float((gap_sums[i, j] + gap_sums[j, i]) / tot)
            rows.append(
                {
                    "motif_a": ids[i],
                    "motif_b": ids[j],
                    "n_a": ni,
                    "n_b": nj,
                    "min_n": mn,
                    "b_2nd_for_a": c_ij,
                    "a_2nd_for_b": c_ji,
                    "mutual_2nd": tot,
                    "ratio_to_min_n": tot / mn,
                    "mean_score_gap": avg_gap,
                }
            )

    out_df = pd.DataFrame(rows).sort_values("ratio_to_min_n", ascending=False).reset_index(drop=True)
    out_csv = args.src / "second_best_pairs.csv"
    out_df.to_csv(out_csv, index=False)
    print(f"Computed second-best pairs for {n_m} motifs in {time.time() - t0:.1f}s -> {out_csv}\n")
    print(out_df.head(20).to_string(index=False))


if __name__ == "__main__":
    main()
