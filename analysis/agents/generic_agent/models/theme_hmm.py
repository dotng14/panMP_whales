"""Theme-HMM SModel adapter skeleton (second implementation / interface check)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from analysis.agents.core.data_selector import DataSplit
from analysis.agents.core.scorer import ScoreCard
from analysis.agents.core.smodel import SModel
from analysis.agents.core.tools import Tool, ToolRegistry, ToolResult


class ThemeHMMModel(SModel):
    model_type = "theme_hmm"

    def __init__(self, path: Path, season: str = "2023", version: int = 0) -> None:
        self.path = Path(path)
        self.season = season
        self.version = int(version)

    def describe(self) -> dict[str, Any]:
        meta = {}
        meta_path = self.path / "meta.json"
        if meta_path.is_file():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        return {
            "model_type": self.model_type,
            "season": self.season,
            "version": self.version,
            "path": str(self.path),
            "files": sorted(p.name for p in self.path.iterdir()) if self.path.is_dir() else [],
            "meta": meta,
        }

    def validate(self) -> list[str]:
        if not self.path.is_dir():
            return [f"missing model directory: {self.path}"]
        # Accept either a packed npz or a meta stub for skeleton runs.
        has_model = any(self.path.glob("*.npz")) or (self.path / "meta.json").is_file()
        return [] if has_model else ["no HMM .npz or meta.json found"]

    def clone_to(self, staging_dir: Path) -> ThemeHMMModel:
        dest = self.copy_tree(staging_dir)
        return ThemeHMMModel(dest, season=self.season, version=self.version)


def load_theme_hmm(path: Path, season: str, version: int) -> ThemeHMMModel:
    return ThemeHMMModel(path, season=season, version=version)


def score_theme_hmm(model: SModel, split: DataSplit) -> ScoreCard:
    assert isinstance(model, ThemeHMMModel)
    metrics_path = model.path / "agent_metrics.json"
    if metrics_path.is_file():
        data = json.loads(metrics_path.read_text(encoding="utf-8"))
        return ScoreCard(
            metrics={k: float(v) for k, v in data.get("metrics", {}).items()},
            diagnostics=dict(data.get("diagnostics") or {}),
            eval_dataset_id=split.dataset_id,
        )
    # Skeleton defaults so the generic loop can be exercised.
    metrics = {
        "median_fit": 0.0,
        "median_stability": 0.0,
        "median_gap": 0.0,
        "boundary_drop": 0.0,
    }
    return ScoreCard(metrics=metrics, diagnostics={"source": "theme_hmm_skeleton"}, eval_dataset_id=split.dataset_id)


def build_theme_hmm_tools() -> ToolRegistry:
    reg = ToolRegistry()

    def _model(args: dict[str, Any]) -> ThemeHMMModel:
        cand = args.get("_candidate")
        if not isinstance(cand, ThemeHMMModel):
            raise TypeError("theme HMM tools require ThemeHMMModel in _candidate")
        return cand

    def fit_hmm(args: dict[str, Any]) -> ToolResult:
        model = _model(args)
        n_themes = int(args.get("n_themes") or 4)
        meta_path = model.path / "meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
        meta["n_themes"] = n_themes
        meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        metrics = {
            "median_fit": 0.1,
            "median_stability": 0.1,
            "median_gap": 0.1,
            "boundary_drop": 0.1,
        }
        (model.path / "agent_metrics.json").write_text(
            json.dumps({"metrics": metrics, "diagnostics": {"source": "fit_hmm_stub"}}, indent=2) + "\n",
            encoding="utf-8",
        )
        return ToolResult(
            tool="fit_hmm",
            ok=True,
            data={"mutated": True, "candidate_path": str(model.path), "n_themes": n_themes, "metrics": metrics},
        )

    def adjust_transitions(args: dict[str, Any]) -> ToolResult:
        model = _model(args)
        return ToolResult(
            tool="adjust_transitions",
            ok=True,
            data={"mutated": True, "candidate_path": str(model.path), "args": dict(args)},
        )

    def inspect_decode(args: dict[str, Any]) -> ToolResult:
        model = _model(args)
        return ToolResult(
            tool="inspect_decode",
            ok=True,
            data={"mutated": False, "describe": model.describe()},
        )

    reg.register(
        Tool(
            name="fit_hmm",
            description="Fit / refit a theme HMM (skeleton stub).",
            input_schema={
                "type": "object",
                "properties": {
                    "n_themes": {"type": "integer"},
                    "params": {"type": "object"},
                },
            },
            fn=fit_hmm,
        )
    )
    reg.register(
        Tool(
            name="adjust_transitions",
            description="Adjust HMM transition parameters (skeleton stub).",
            input_schema={"type": "object", "properties": {}},
            fn=adjust_transitions,
        )
    )
    reg.register(
        Tool(
            name="inspect_decode",
            description="Inspect decoded songs / Viterbi path (skeleton stub).",
            input_schema={"type": "object", "properties": {}},
            fn=inspect_decode,
        )
    )
    return reg
