"""ScoreCard, MetricSpec, and informational scorecard diffs (no accept/reject gate)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass(frozen=True)
class MetricSpec:
    """Metric guidance for the LLM (direction, epsilon, optional hard floors/ceilings).

    Specs are **not** used to gate repository storage. Hard floors/ceilings surface
    as constraint warnings in scorecard feedback.
    """

    name: str
    direction: Literal["higher", "lower"]
    epsilon: float
    hard_floor: float | None = None
    hard_ceiling: float | None = None


@dataclass
class ScoreCard:
    metrics: dict[str, float]
    diagnostics: dict[str, Any] = field(default_factory=dict)
    eval_dataset_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "metrics": dict(self.metrics),
            "diagnostics": dict(self.diagnostics),
            "eval_dataset_id": self.eval_dataset_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScoreCard:
        return cls(
            metrics={k: float(v) for k, v in data.get("metrics", {}).items()},
            diagnostics=dict(data.get("diagnostics") or {}),
            eval_dataset_id=str(data.get("eval_dataset_id") or ""),
        )


@dataclass
class ScoreFeedback:
    """Informational comparison of before/after ScoreCards (no accept/reject)."""

    improved_metrics: list[str] = field(default_factory=list)
    regressed_metrics: list[str] = field(default_factory=list)
    unchanged_metrics: list[str] = field(default_factory=list)
    deltas: dict[str, float] = field(default_factory=dict)
    constraint_warnings: list[str] = field(default_factory=list)
    summary: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "improved_metrics": list(self.improved_metrics),
            "regressed_metrics": list(self.regressed_metrics),
            "unchanged_metrics": list(self.unchanged_metrics),
            "deltas": dict(self.deltas),
            "constraint_warnings": list(self.constraint_warnings),
            "summary": self.summary,
        }


# Backward-compatible alias used by older imports/tests.
Decision = ScoreFeedback


def compare_scorecards(
    before: ScoreCard,
    after: ScoreCard,
    specs: list[MetricSpec],
    *,
    allow_regressions: bool = True,  # unused; kept for call-site compatibility
) -> ScoreFeedback:
    """Diff two ScoreCards for LLM feedback (never gates storage).

    ``allow_regressions`` is ignored — there is no accept/reject decision.
    """
    del allow_regressions
    improved: list[str] = []
    regressed: list[str] = []
    unchanged: list[str] = []
    deltas: dict[str, float] = {}
    warnings: list[str] = []

    for spec in specs:
        if spec.name not in after.metrics:
            warnings.append(f"missing metric {spec.name} in candidate ScoreCard")
            continue
        if spec.name not in before.metrics:
            warnings.append(f"missing metric {spec.name} in baseline ScoreCard")
            continue

        b = float(before.metrics[spec.name])
        a = float(after.metrics[spec.name])
        delta = a - b
        deltas[spec.name] = delta

        if spec.hard_floor is not None and a < spec.hard_floor:
            warnings.append(
                f"{spec.name}={a:.6g} below hard_floor={spec.hard_floor:.6g}"
            )
        if spec.hard_ceiling is not None and a > spec.hard_ceiling:
            warnings.append(
                f"{spec.name}={a:.6g} above hard_ceiling={spec.hard_ceiling:.6g}"
            )

        eps = float(spec.epsilon)
        if spec.direction == "higher":
            if delta < -eps:
                regressed.append(spec.name)
            elif delta > eps:
                improved.append(spec.name)
            else:
                unchanged.append(spec.name)
        else:
            if delta > eps:
                regressed.append(spec.name)
            elif delta < -eps:
                improved.append(spec.name)
            else:
                unchanged.append(spec.name)

    bits: list[str] = []
    if improved:
        bits.append("improved: " + ", ".join(improved))
    if regressed:
        bits.append("regressed: " + ", ".join(regressed))
    if warnings:
        bits.append("warnings: " + "; ".join(warnings))
    if not bits:
        bits.append("no metric moved beyond epsilon")

    return ScoreFeedback(
        improved_metrics=improved,
        regressed_metrics=regressed,
        unchanged_metrics=unchanged,
        deltas=deltas,
        constraint_warnings=warnings,
        summary="; ".join(bits),
    )


def max_min_coverage_ratio(coverage_fracs: list[float]) -> float:
    """max(atom coverage) / min(atom coverage) among atoms with coverage > 0.

    Lower is more balanced. Zero-coverage / unused atoms are excluded so a single
    unused motif does not explode the ratio to a 1e9 sentinel; those atoms are
    already handled by ``effective_atoms`` and prune/eliminate tools. Non-finite
    values are ignored. With fewer than two positive coverages, returns 1.0.
    """
    vals = [float(v) for v in coverage_fracs if v == v and float(v) > 0.0]
    if len(vals) < 2:
        return 1.0
    return float(max(vals) / min(vals))


# Motif-dictionary metric guidance. Hard floors/ceilings are warnings only.
# Targets: n_atoms ≤ 35, coverage ≥ 0.7, median_runner_up_gap ≥ 0.1,
# max_min_coverage_ratio ≤ 100.
MOTIF_DICTIONARY_SPECS: list[MetricSpec] = [
    MetricSpec("coverage", "higher", epsilon=0.003, hard_floor=0.70),
    MetricSpec("mean_unexplained", "lower", epsilon=0.002),
    MetricSpec("median_runner_up_gap", "higher", epsilon=0.005, hard_floor=0.10),
    MetricSpec("effective_atoms", "lower", epsilon=4.0),
    MetricSpec("n_atoms", "lower", epsilon=0.5, hard_ceiling=35.0),
    MetricSpec("min_window_coverage", "higher", epsilon=0.01),
    MetricSpec("max_min_coverage_ratio", "lower", epsilon=5.0, hard_ceiling=100.0),
]

THEME_HMM_SPECS: list[MetricSpec] = [
    MetricSpec("median_fit", "higher", epsilon=0.01),
    MetricSpec("median_stability", "higher", epsilon=0.01),
    MetricSpec("median_gap", "higher", epsilon=0.01),
    MetricSpec("boundary_drop", "higher", epsilon=0.01),
]
