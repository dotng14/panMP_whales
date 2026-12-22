"""Score a dictionary on held-out hour spans (coverage + per-motif runner-up gaps)."""

from __future__ import annotations

from collections import Counter
from typing import Any

import numpy as np

from analysis.agents.core.scorer import max_min_coverage_ratio

from .refine import GAP, TAU, _ensure_imports


def score_dictionary(
    ids: list[int],
    means: list[np.ndarray],
    comps: list[np.ndarray],
    all_windows: list[list[np.ndarray]],
    *,
    normalize: bool = True,
    min_placements: int = 10,
    runner_shift: int = 3,
    gap: float = GAP,
) -> dict[str, Any]:
    """Return aggregate, per-hour, and per-motif metrics (coverage + runner-up gaps).

    Runner-up gap at a placement: ``explained_winner - explained_runner`` near the
    placement column (same definition as ``second_best_pairs`` / NORM29 gaps).
    Placements are kept only when unexplained ≤ TAU and gap ≥ ``gap``.
    """
    place, r23, _ = _ensure_imports()
    import refine_unnorm_vs_norm_10x as run10  # type: ignore

    gpu_dict = r23.build_gpu_dict(ids, means, comps)
    n_m = len(ids)
    widths = [int(m.shape[1]) for m in means]
    total_cols = sum(w.shape[1] for wins in all_windows for w in wins)

    n_placements = np.zeros(n_m, dtype=np.int64)
    gap_lists: list[list[float]] = [[] for _ in range(n_m)]
    runner_votes: list[list[int]] = [[] for _ in range(n_m)]
    own_unexp: list[list[float]] = [[] for _ in range(n_m)]

    per_span: list[dict[str, Any]] = []
    placements: list[dict[str, Any]] = []
    covered_cols = 0
    all_unexps: list[float] = []

    for span_id, wins in enumerate(all_windows):
        fracs: list[np.ndarray] = []
        candidates: list[tuple[float, float, int, int, int]] = []
        # (score, energy, window_idx, motif_idx, col)
        for wi, window in enumerate(wins):
            frac, expl = run10.explain_gpu(window, gpu_dict, normalize)
            fracs.append(frac)
            for score, energy, motif, start in place.greedy(frac, expl, gpu_dict.widths):
                candidates.append((float(score), float(energy), wi, int(motif), int(start)))
        candidates.sort(key=lambda row: -row[0])

        kept: list[tuple[float, int, int, int]] = []  # score, wi, m_idx, col
        first_energy = None
        for score, energy, wi, m_idx, col in candidates:
            if first_energy is None:
                first_energy = energy
            elif energy < place.EPS * first_energy:
                break
            unexplained = 1.0 - score
            if unexplained > TAU:
                continue
            frac = fracs[wi]
            lo = max(0, col - runner_shift)
            hi = min(frac.shape[1], col + runner_shift + 1)
            local_best = np.max(frac[:, lo:hi], axis=1).astype(np.float64)
            local_best[m_idx] = -np.inf
            ru_score = float(np.max(local_best)) if local_best.size else float("-inf")
            if np.isfinite(ru_score) and (score - ru_score) < gap:
                continue
            kept.append((score, wi, m_idx, col))
        span_cov = 0
        span_tot = sum(w.shape[1] for w in wins)
        span_unexp: list[float] = []
        for score, wi, m_idx, col in kept:
            unexplained = 1.0 - score
            w = widths[m_idx]
            n_placements[m_idx] += 1
            span_cov += w
            span_unexp.append(unexplained)
            all_unexps.append(unexplained)
            own_unexp[m_idx].append(unexplained)

            frac = fracs[wi]
            n_cols = frac.shape[1]
            lo = max(0, col - runner_shift)
            hi = min(n_cols, col + runner_shift + 1)
            local_best = np.max(frac[:, lo:hi], axis=1).astype(np.float64)
            local_best[m_idx] = -np.inf
            runner_up = int(np.argmax(local_best))
            ru_score = float(local_best[runner_up])
            if np.isfinite(ru_score):
                gap_lists[m_idx].append(max(0.0, score - ru_score))
                runner_votes[m_idx].append(int(ids[runner_up]))
            placements.append(
                {
                    "motif_id": int(ids[m_idx]),
                    "template_id": int(ids[m_idx]),
                    "span_id": int(span_id),
                    "window_index": int(wi),
                    "t_start": int(col),
                    "score": float(score),
                }
            )

        covered_cols += span_cov
        per_span.append(
            {
                "span_id": span_id,
                "n_placements": len(kept),
                "coverage": span_cov / span_tot if span_tot else 0.0,
                "mean_unexplained": float(np.mean(span_unexp)) if span_unexp else float("nan"),
                "median_unexplained": float(np.median(span_unexp)) if span_unexp else float("nan"),
            }
        )

    cov = covered_cols / total_cols if total_cols else 0.0
    hour_coverages = [float(s["coverage"]) for s in per_span]

    per_motif: list[dict[str, Any]] = []
    all_gaps: list[float] = []
    for i, mid in enumerate(ids):
        gaps = gap_lists[i]
        all_gaps.extend(gaps)
        votes = Counter(runner_votes[i])
        top_runner, top_n = (votes.most_common(1)[0] if votes else (None, 0))
        n_p = int(n_placements[i])
        covered = n_p * widths[i]
        per_motif.append(
            {
                "motif_id": int(mid),
                "width": int(widths[i]),
                "n_placements": n_p,
                "covered_cols": int(covered),
                "coverage_frac": float(covered / total_cols) if total_cols else 0.0,
                "mean_unexplained": float(np.mean(own_unexp[i])) if own_unexp[i] else float("nan"),
                "mean_gap": float(np.mean(gaps)) if gaps else float("nan"),
                "median_gap": float(np.median(gaps)) if gaps else float("nan"),
                "top_runner_up": int(top_runner) if top_runner is not None else None,
                "top_runner_up_frac": float(top_n / n_p) if n_p else 0.0,
            }
        )

    atom_cov = [float(r["coverage_frac"]) for r in per_motif]
    metrics = {
        "coverage": float(cov),
        "mean_unexplained": float(np.mean(all_unexps)) if all_unexps else float("nan"),
        "median_unexplained": float(np.median(all_unexps)) if all_unexps else float("nan"),
        "median_runner_up_gap": float(np.median(all_gaps)) if all_gaps else float("nan"),
        "mean_runner_up_gap": float(np.mean(all_gaps)) if all_gaps else float("nan"),
        "effective_atoms": float(sum(1 for n in n_placements if n >= min_placements)),
        "min_hour_coverage": float(min(hour_coverages)) if hour_coverages else 0.0,
        "max_min_coverage_ratio": max_min_coverage_ratio(atom_cov),
        "n_placements": int(n_placements.sum()),
        "n_motifs": int(n_m),
    }
    return {
        "metrics": metrics,
        "per_hour": per_span,
        "per_motif": per_motif,
        "placements": placements,
        "motif_counts": {str(int(mid)): int(n_placements[i]) for i, mid in enumerate(ids)},
        "tau": float(TAU),
        "gap": float(gap),
        "normalize": bool(normalize),
        "runner_shift": int(runner_shift),
    }
