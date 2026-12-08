"""Build COMPARISON_REPORT.md and metrics.json payloads."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

METRIC_KEYS = [
    "coverage",
    "mean_unexplained",
    "median_unexplained",
    "mean_runner_up_gap",
    "median_runner_up_gap",
    "effective_atoms",
    "min_hour_coverage",
]

PER_MOTIF_FIELD_HELP = """
Field meanings:

- **motif** — motif / atom id in the dictionary.
- **width** — template width in spectrogram time columns.
- **n_orig / n_ref** — number of accepted placements of that motif on the test hours (original vs refined dictionary).
- **cov_orig / cov_ref** — fraction of all test-hour time columns covered by that motif's placements (`n_placements × width / total_columns`).
- **mean_gap_orig / mean_gap_ref** — mean runner-up gap on that motif's placements: `explained(winner) − explained(best other motif)` near the placement column (higher = more distinctive).
- **med_gap_orig / med_gap_ref** — median of the same runner-up gap.
- **top_RU_orig / top_RU_ref** — motif id that is most often the runner-up (second-best) for this motif's placements.
""".strip()


def verdict(original: dict[str, float], refined: dict[str, float]) -> tuple[bool, str]:
    """Refined wins if coverage and min_hour_coverage do not drop and mean_unexplained does not rise."""
    cov_ok = refined["coverage"] >= original["coverage"]
    min_ok = refined["min_hour_coverage"] >= original["min_hour_coverage"]
    unexp_ok = refined["mean_unexplained"] <= original["mean_unexplained"]
    wins = bool(cov_ok and min_ok and unexp_ok)
    parts = [
        f"coverage {original['coverage']:.4f} → {refined['coverage']:.4f}",
        f"min_hour_coverage {original['min_hour_coverage']:.4f} → {refined['min_hour_coverage']:.4f}",
        f"mean_unexplained {original['mean_unexplained']:.4f} → {refined['mean_unexplained']:.4f}",
    ]
    if wins:
        summary = (
            "Verdict: **refined wins** — coverage and min_hour_coverage did not drop "
            "and mean_unexplained did not rise (" + "; ".join(parts) + ")."
        )
    else:
        fails = []
        if not cov_ok:
            fails.append("coverage dropped")
        if not min_ok:
            fails.append("min_hour_coverage dropped")
        if not unexp_ok:
            fails.append("mean_unexplained rose")
        summary = (
            "Verdict: **original preferred** — " + ", ".join(fails) + " (" + "; ".join(parts) + ")."
        )
    return wins, summary


def _fmt(x: Any) -> str:
    if x is None:
        return ""
    try:
        xf = float(x)
    except (TypeError, ValueError):
        return str(x)
    if xf != xf:  # NaN
        return "nan"
    return f"{xf:.4f}"


def _hours_table(df: pd.DataFrame) -> str:
    cols = [c for c in ("span_id", "file", "start_sec", "span_start_utc", "n_songs") if c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
    for _, row in df.iterrows():
        cells = [str(row[c]) for c in cols]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _metrics_table(original: dict[str, float], refined: dict[str, float]) -> str:
    lines = [
        "| metric | original | refined | delta |",
        "| --- | ---: | ---: | ---: |",
    ]
    for key in METRIC_KEYS:
        o = float(original.get(key, float("nan")))
        r = float(refined.get(key, float("nan")))
        d = r - o
        lines.append(f"| {key} | {_fmt(o)} | {_fmt(r)} | {d:+.4f} |")
    return "\n".join(lines)


def _per_hour_coverage_table(
    original_hours: list[dict[str, Any]],
    refined_hours: list[dict[str, Any]],
) -> str:
    lines = [
        "| hour | original_coverage | refined_coverage | delta |",
        "| ---: | ---: | ---: | ---: |",
    ]
    n = max(len(original_hours), len(refined_hours))
    for i in range(n):
        o = float(original_hours[i]["coverage"]) if i < len(original_hours) else float("nan")
        r = float(refined_hours[i]["coverage"]) if i < len(refined_hours) else float("nan")
        lines.append(f"| {i} | {_fmt(o)} | {_fmt(r)} | {r - o:+.4f} |")
    return "\n".join(lines)


def _per_motif_table(
    original_motifs: list[dict[str, Any]],
    refined_motifs: list[dict[str, Any]],
) -> str:
    """Side-by-side per-motif coverage and runner-up gaps."""
    by_o = {int(r["motif_id"]): r for r in original_motifs}
    by_r = {int(r["motif_id"]): r for r in refined_motifs}
    ids = sorted(set(by_o) | set(by_r))
    lines = [
        "| motif | width | n_orig | n_ref | cov_orig | cov_ref | mean_gap_orig | mean_gap_ref | "
        "med_gap_orig | med_gap_ref | top_RU_orig | top_RU_ref |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for mid in ids:
        o = by_o.get(mid, {})
        r = by_r.get(mid, {})
        lines.append(
            "| "
            + " | ".join(
                [
                    str(mid),
                    str(o.get("width", r.get("width", ""))),
                    str(o.get("n_placements", 0)),
                    str(r.get("n_placements", 0)),
                    _fmt(o.get("coverage_frac")),
                    _fmt(r.get("coverage_frac")),
                    _fmt(o.get("mean_gap")),
                    _fmt(r.get("mean_gap")),
                    _fmt(o.get("median_gap")),
                    _fmt(r.get("median_gap")),
                    str(o.get("top_runner_up", "")),
                    str(r.get("top_runner_up", "")),
                ]
            )
            + " |"
        )
    return "\n".join(lines)


def _matplotlib():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def write_coverage_per_atom_2023_figure(
    out_path: Path,
    motifs_2023: list[dict[str, Any]],
) -> Path:
    """Bar chart of per-motif coverage_frac for the original dictionary on 2023 spans."""
    plt = _matplotlib()
    ids = [int(r["motif_id"]) for r in sorted(motifs_2023, key=lambda r: int(r["motif_id"]))]
    vals = [
        float(next(r["coverage_frac"] for r in motifs_2023 if int(r["motif_id"]) == mid) or 0.0)
        for mid in ids
    ]
    x = np.arange(len(ids))
    fig, ax = plt.subplots(figsize=(max(8.0, 0.35 * len(ids) + 2.0), 4.5))
    ax.bar(x, vals, color="#4C78A8")
    ax.set_xticks(x)
    ax.set_xticklabels([str(mid) for mid in ids], rotation=45, ha="right")
    ax.set_xlabel("motif / atom id")
    ax.set_ylabel("coverage fraction of columns")
    ax.set_title("Coverage per atom — original dictionary on 2023")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=140)
    plt.close(fig)
    return out_path


def write_coverage_per_atom_figure(
    out_path: Path,
    original_motifs: list[dict[str, Any]],
    refined_motifs: list[dict[str, Any]],
) -> Path:
    """Bar chart of per-motif coverage_frac for original vs refined on 2022 test hours."""
    plt = _matplotlib()

    by_o = {int(r["motif_id"]): r for r in original_motifs}
    by_r = {int(r["motif_id"]): r for r in refined_motifs}
    ids = sorted(set(by_o) | set(by_r))
    x = np.arange(len(ids))
    o_vals = [float(by_o.get(mid, {}).get("coverage_frac") or 0.0) for mid in ids]
    r_vals = [float(by_r.get(mid, {}).get("coverage_frac") or 0.0) for mid in ids]
    width = 0.4

    fig, ax = plt.subplots(figsize=(max(8.0, 0.35 * len(ids) + 2.0), 4.5))
    ax.bar(x - width / 2, o_vals, width, label="original", color="#4C78A8")
    ax.bar(x + width / 2, r_vals, width, label="refined", color="#F58518")
    ax.set_xticks(x)
    ax.set_xticklabels([str(mid) for mid in ids], rotation=45, ha="right")
    ax.set_xlabel("motif / atom id")
    ax.set_ylabel("coverage fraction of test columns")
    ax.set_title("Coverage per atom — original vs refined (2022 test hours)")
    ax.legend(frameon=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=140)
    plt.close(fig)
    return out_path


def render_comparison_report(
    *,
    dictionary_path: str,
    seed: int,
    year: int,
    refine_iters: int,
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    original_score: dict[str, Any],
    refined_score: dict[str, Any],
    coverage_figure: str | None = None,
    coverage_figure_2023: str | None = None,
    score_2023: dict[str, Any] | None = None,
) -> str:
    o_metrics = original_score["metrics"]
    r_metrics = refined_score["metrics"]
    wins, verdict_text = verdict(o_metrics, r_metrics)
    lines = [
        "# Simple Agent Comparison Report",
        "",
        f"- **Dictionary:** `{dictionary_path}`",
        f"- **Year:** {year}",
        f"- **Seed:** {seed}",
        f"- **Refine iterations:** {refine_iters}",
        f"- **Train hours:** {len(train_df)}",
        f"- **Test hours:** {len(test_df)}",
        f"- **Refined wins (rule):** {wins}",
        "",
        "## Metrics (test hours)",
        "",
        _metrics_table(o_metrics, r_metrics),
        "",
        "## Per-hour coverage (test)",
        "",
        _per_hour_coverage_table(original_score.get("per_hour") or [], refined_score.get("per_hour") or []),
        "",
        "## Coverage per atom",
        "",
        "### Original dictionary on 2023",
        "",
    ]
    if score_2023 and score_2023.get("metrics"):
        m = score_2023["metrics"]
        lines.append(
            f"Overall on the 10 held-out 2023 spans (`selected_2023_spans.csv`, 45 min each): "
            f"coverage={_fmt(m.get('coverage'))}, "
            f"mean_unexplained={_fmt(m.get('mean_unexplained'))}, "
            f"n_placements={m.get('n_placements', '')}."
        )
        lines.append("")
    if coverage_figure_2023:
        lines.extend([f"![Coverage per atom on 2023]({coverage_figure_2023})", ""])
    else:
        lines.extend(["*(2023 coverage figure not generated)*", ""])
    lines.extend(
        [
            "### Original vs refined on 2022 test hours",
            "",
        ]
    )
    if coverage_figure:
        lines.extend([f"![Coverage per atom on 2022 test]({coverage_figure})", ""])
    else:
        lines.extend(["*(2022 coverage figure not generated)*", ""])
    lines.extend(
        [
            "## Per-motif coverage and runner-up gaps (test)",
            "",
            PER_MOTIF_FIELD_HELP,
            "",
            _per_motif_table(original_score.get("per_motif") or [], refined_score.get("per_motif") or []),
            "",
            "## Verdict",
            "",
            verdict_text,
            "",
            "## Train hours",
            "",
            _hours_table(train_df),
            "",
            "## Test hours",
            "",
            _hours_table(test_df),
            "",
        ]
    )
    return "\n".join(lines)


def write_report_bundle(
    out_dir: Path,
    *,
    dictionary_path: str,
    seed: int,
    year: int,
    refine_iters: int,
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    original_score: dict[str, Any],
    refined_score: dict[str, Any],
    refine_history: list[dict[str, Any]] | None = None,
    score_2023: dict[str, Any] | None = None,
) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fig_name = "coverage_per_atom.png"
    fig_2023_name = "coverage_per_atom_2023.png"
    write_coverage_per_atom_figure(
        out_dir / fig_name,
        original_score.get("per_motif") or [],
        refined_score.get("per_motif") or [],
    )
    if score_2023 and score_2023.get("per_motif"):
        write_coverage_per_atom_2023_figure(out_dir / fig_2023_name, score_2023["per_motif"])
    else:
        fig_2023_name = None
    wins, verdict_text = verdict(original_score["metrics"], refined_score["metrics"])
    payload = {
        "dictionary": dictionary_path,
        "year": year,
        "seed": seed,
        "refine_iters": refine_iters,
        "original": original_score,
        "refined": refined_score,
        "original_on_2023": score_2023,
        "refine_history": refine_history or [],
        "refined_wins": wins,
        "verdict": verdict_text,
        "coverage_figure": fig_name,
        "coverage_figure_2023": fig_2023_name,
    }
    (out_dir / "metrics.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    report = render_comparison_report(
        dictionary_path=dictionary_path,
        seed=seed,
        year=year,
        refine_iters=refine_iters,
        train_df=train_df,
        test_df=test_df,
        original_score=original_score,
        refined_score=refined_score,
        coverage_figure=fig_name,
        coverage_figure_2023=fig_2023_name,
        score_2023=score_2023,
    )
    report_path = out_dir / "COMPARISON_REPORT.md"
    report_path.write_text(report, encoding="utf-8")
    return report_path
