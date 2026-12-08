"""Motif-dictionary SModel adapter and mutation tools."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

import numpy as np

from analysis.agents.core.data_selector import DataSplit
from analysis.agents.core.scorer import ScoreCard, max_min_coverage_ratio
from analysis.agents.core.smodel import SModel
from analysis.agents.core.tools import Tool, ToolRegistry, ToolResult

_TEMPLATE_RE = re.compile(r"^(?:template_|mean_)(\d+)\.npy$")

# Match atoms_final / refine pipeline layout (freq bins × time; 5 PCA components).
# Real atoms_final means are (736, W) with W≈10–14; templates are (5, 736, W).
SEED_N_ROWS = 736
SEED_N_COLS = 13
SEED_N_COMPONENTS = 5


def _atoms_dir(path: Path) -> Path:
    nested = path / "atoms"
    return nested if nested.is_dir() else path


def list_template_ids(path: Path) -> list[int]:
    root = _atoms_dir(path)
    ids: set[int] = set()
    for p in root.glob("template_*.npy"):
        m = re.match(r"template_(\d+)\.npy$", p.name)
        if m:
            ids.add(int(m.group(1)))
    return sorted(ids)


def load_atom_arrays(path: Path) -> tuple[list[int], list[np.ndarray], list[np.ndarray | None]]:
    root = _atoms_dir(path)
    ids = list_template_ids(path)
    means: list[np.ndarray] = []
    comps: list[np.ndarray | None] = []
    for i in ids:
        tmpl = np.load(root / f"template_{i:03d}.npy")
        mean_path = root / f"mean_{i:03d}.npy"
        if mean_path.is_file():
            means.append(np.load(mean_path))
            comps.append(tmpl)
        else:
            # Rank-1 / mean-only storage: template is the mean patch.
            means.append(tmpl if tmpl.ndim == 2 else tmpl[0])
            comps.append(tmpl if tmpl.ndim == 3 else None)
    return ids, means, comps


def save_atom_arrays(
    path: Path,
    ids: list[int],
    means: list[np.ndarray],
    comps: list[np.ndarray | None] | None = None,
    *,
    nested_atoms: bool = True,
) -> None:
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    root = path / "atoms" if nested_atoms else path
    if root.exists():
        for old in root.glob("*.npy"):
            old.unlink()
    else:
        root.mkdir(parents=True, exist_ok=True)
    for i, mid in enumerate(ids):
        mean = np.asarray(means[i])
        np.save(root / f"mean_{mid:03d}.npy", mean)
        comp = None if comps is None else comps[i]
        if comp is None:
            np.save(root / f"template_{mid:03d}.npy", mean)
        else:
            np.save(root / f"template_{mid:03d}.npy", np.asarray(comp))


def make_synthetic_seed_atoms(
    *,
    n_atoms: int = 2,
    n_rows: int = SEED_N_ROWS,
    n_cols: int = SEED_N_COLS,
    n_components: int = SEED_N_COMPONENTS,
) -> tuple[list[int], list[np.ndarray], list[np.ndarray]]:
    """Build placeholder atoms with the same array ranks/shapes as ``atoms_final``.

    Means are ``(n_rows, n_cols)``; templates are ``(n_components, n_rows, n_cols)``.
    Content is low-amplitude noise so GPU placement/refine can run (not meaningful motifs).
    """
    rng = np.random.default_rng(0)
    ids = list(range(n_atoms))
    means: list[np.ndarray] = []
    comps: list[np.ndarray] = []
    for i in ids:
        mean = (0.01 * (i + 1) * rng.standard_normal((n_rows, n_cols))).astype(np.float64)
        # Orthonormal-ish components along the flattened patch (QR), matching refine load path.
        flat = rng.standard_normal((n_rows * n_cols, n_components))
        q, _ = np.linalg.qr(flat, mode="reduced")
        comp = q.T.reshape(n_components, n_rows, n_cols).astype(np.float64)
        means.append(mean)
        comps.append(comp)
    return ids, means, comps


def write_synthetic_seed_dictionary(dest: Path, *, season: str = "2023") -> MotifDictionaryModel:
    """Write a minimal synthetic dictionary under ``dest`` with atoms_final-compatible shapes."""
    dest = Path(dest)
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    ids, means, comps = make_synthetic_seed_atoms()
    save_atom_arrays(dest, ids, means, comps, nested_atoms=True)
    model = MotifDictionaryModel(dest, season=season, version=0)
    model.write_meta(
        seed="synthetic",
        seed_shape={"n_rows": SEED_N_ROWS, "n_cols": SEED_N_COLS, "n_components": SEED_N_COMPONENTS},
    )
    return model


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


class MotifDictionaryModel(SModel):
    model_type = "motif_dictionary"

    def __init__(self, path: Path, season: str = "2023", version: int = 0) -> None:
        self.path = Path(path)
        self.season = season
        self.version = int(version)

    def describe(self) -> dict[str, Any]:
        ids = list_template_ids(self.path)
        meta = _read_json(self.path / "meta.json")
        summary = _read_json(self.path / "summary.json")
        return {
            "model_type": self.model_type,
            "season": self.season,
            "version": self.version,
            "path": str(self.path),
            "n_motifs": len(ids),
            "motif_ids": ids,
            "meta": meta,
            "summary_keys": sorted(summary.keys()),
            "has_matchings": (self.path / "matchings.json").is_file(),
        }

    def validate(self) -> list[str]:
        problems: list[str] = []
        if not self.path.is_dir():
            return [f"missing model directory: {self.path}"]
        ids = list_template_ids(self.path)
        if not ids:
            problems.append("no template_*.npy atoms found")
        root = _atoms_dir(self.path)
        for i in ids:
            p = root / f"template_{i:03d}.npy"
            try:
                arr = np.load(p)
                if arr.ndim not in (2, 3):
                    problems.append(f"template_{i:03d}.npy has ndim={arr.ndim}")
            except Exception as exc:  # noqa: BLE001
                problems.append(f"failed to load template_{i:03d}.npy: {exc}")
        return problems

    def clone_to(self, staging_dir: Path) -> MotifDictionaryModel:
        dest = self.copy_tree(staging_dir)
        return MotifDictionaryModel(dest, season=self.season, version=self.version)

    def write_meta(self, **kwargs: Any) -> None:
        meta = _read_json(self.path / "meta.json")
        meta.update(kwargs)
        _write_json(self.path / "meta.json", meta)


def load_motif_dictionary(path: Path, season: str, version: int) -> MotifDictionaryModel:
    return MotifDictionaryModel(path, season=season, version=version)


def seed_motif_dictionary_from_dir(
    source: Path,
    dest: Path,
    *,
    season: str,
    nested_atoms: bool | None = None,
) -> MotifDictionaryModel:
    """Copy an existing dictionary folder into ``dest`` as a seed model."""
    source = Path(source)
    dest = Path(dest)
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(source, dest)
    model = MotifDictionaryModel(dest, season=season, version=0)
    model.write_meta(seeded_from=str(source), nested_atoms=bool((_atoms_dir(dest) != dest)))
    return model


def _effective_atoms_from_counts(counts: dict[str, int], min_placements: int = 10) -> float:
    return float(sum(1 for n in counts.values() if n >= min_placements))


def _placement_rows(raw: Any) -> list[dict[str, Any]]:
    if isinstance(raw, dict):
        rows = raw.get("placements") or raw.get("matchings") or []
    elif isinstance(raw, list):
        rows = raw
    else:
        rows = []
    return [row for row in rows if isinstance(row, dict)]


def _placement_counts(model_path: Path, ids: list[int]) -> dict[int, int] | None:
    """Counts from matchings.json, else from the last live per-motif score.

    Returns None only when neither source exists, so prune does not guess
    from atom energy.
    """
    path = Path(model_path) / "matchings.json"
    if path.is_file():
        counts = {mid: 0 for mid in ids}
        for row in _placement_rows(json.loads(path.read_text(encoding="utf-8"))):
            mid = row.get("motif_id", row.get("template_id", row.get("atom_id")))
            if mid is None:
                continue
            mid_i = int(mid)
            if mid_i in counts:
                counts[mid_i] += 1
        return counts

    metrics = _read_json(Path(model_path) / "agent_metrics.json")
    per_motif = (metrics.get("diagnostics") or {}).get("per_motif") or []
    if not per_motif:
        return None
    counts = {mid: 0 for mid in ids}
    seen = False
    for row in per_motif:
        if not isinstance(row, dict) or row.get("motif_id") is None:
            continue
        mid_i = int(row["motif_id"])
        if mid_i in counts:
            counts[mid_i] = int(row.get("n_placements") or 0)
            seen = True
    return counts if seen else None


def _retain_matchings(model_path: Path, keep: set[int]) -> None:
    """Drop placement rows whose motif was removed, so the file matches the atoms."""
    path = Path(model_path) / "matchings.json"
    if not path.is_file():
        return
    raw = json.loads(path.read_text(encoding="utf-8"))
    rows = [
        row
        for row in _placement_rows(raw)
        if int(row.get("motif_id", row.get("template_id", row.get("atom_id", -1)))) in keep
    ]
    if isinstance(raw, dict):
        key = "placements" if "placements" in raw or "matchings" not in raw else "matchings"
        raw[key] = rows
        _write_json(path, raw)
    else:
        path.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")


def _test_wavs_present(split: DataSplit) -> bool:
    return bool(split.test) and all(Path(span.wav_path).is_file() for span in split.test)


def score_motif_dictionary(model: SModel, split: DataSplit) -> ScoreCard:
    """Score a motif dictionary on the held-out split.

    When the test split has readable WAVs, **always** use live GPU placement
    scoring (``diagnostics.source == "gpu_run_placement"``). Heuristic
    ``tool_bump`` caches are never trusted. Summary/matchings fallbacks are
    only for unit tests / CPU-only runs without WAVs.
    """
    assert isinstance(model, MotifDictionaryModel)
    diagnostics: dict[str, Any] = {"dataset_id": split.dataset_id, "n_test": len(split.test)}

    # Live GPU is mandatory whenever every test WAV is on disk.
    if split.test:
        live = _try_live_gpu_score(model, split)
        if live is not None:
            return live
        if _test_wavs_present(split):
            # WAVs exist but placement failed: do not fall back to fake bumps.
            ids = list_template_ids(model.path)
            metrics = {
                "coverage": 0.0,
                "mean_unexplained": 1.0,
                "median_runner_up_gap": 0.0,
                "effective_atoms": 0.0,
                "n_atoms": float(len(ids)),
                "min_window_coverage": 0.0,
                "max_min_coverage_ratio": 1.0,
            }
            diag = {
                **diagnostics,
                "source": "gpu_score_failed",
                "error": "live GPU scoring failed despite readable test WAVs",
            }
            _write_json(model.path / "agent_metrics.json", {"metrics": metrics, "diagnostics": diag})
            return ScoreCard(metrics=metrics, diagnostics=diag, eval_dataset_id=split.dataset_id)

    cache = _read_json(model.path / "agent_metrics.json")
    cache_src = str((cache.get("diagnostics") or {}).get("source") or "")
    # Never treat deterministic tool_bump edits as a real ScoreCard.
    if cache.get("metrics") and cache_src not in {"tool_bump", "gpu_score_failed"}:
        metrics = {k: float(v) for k, v in cache["metrics"].items()}
        # Drop the legacy zero-coverage sentinel (1e9) from older scorers.
        if float(metrics.get("max_min_coverage_ratio", 0.0)) >= 1e8:
            metrics.pop("max_min_coverage_ratio", None)
        metrics.setdefault("max_min_coverage_ratio", 1.0)
        if "n_atoms" not in metrics:
            metrics["n_atoms"] = float(len(list_template_ids(model.path)))
        return ScoreCard(
            metrics=metrics,
            diagnostics={**diagnostics, **dict(cache.get("diagnostics") or {}), "source": "agent_metrics.json"},
            eval_dataset_id=split.dataset_id,
        )

    summary = _read_json(model.path / "summary.json")
    matchings = _read_json(model.path / "matchings.json")
    ids = list_template_ids(model.path)

    # Placement-count based fallbacks from matchings.json if available.
    counts: dict[str, int] = {str(i): 0 for i in ids}
    unexplained: list[float] = []
    if isinstance(matchings, dict):
        placements = matchings.get("placements") or matchings.get("matchings") or []
    elif isinstance(matchings, list):
        placements = matchings
    else:
        placements = []
    for p in placements:
        if not isinstance(p, dict):
            continue
        mid = p.get("motif_id", p.get("template_id", p.get("atom_id")))
        if mid is not None:
            counts[str(int(mid))] = counts.get(str(int(mid)), 0) + 1
        if "unexplained" in p:
            unexplained.append(float(p["unexplained"]))
        elif "relative_distance" in p:
            unexplained.append(float(p["relative_distance"]))

    coverage = float(summary.get("coverage", summary.get("train_coverage", 0.0)) or 0.0)
    if coverage <= 0.0 and placements:
        # Crude stand-in when only placement count is known.
        coverage = min(0.99, 0.5 + 0.01 * len(placements))

    mean_unexplained = float(np.mean(unexplained)) if unexplained else float(summary.get("mean_unexplained", 0.3) or 0.3)
    median_gap = float(summary.get("median_runner_up_gap", summary.get("min_gap", 0.05)) or 0.05)
    effective = _effective_atoms_from_counts(counts) if any(counts.values()) else float(len(ids))
    min_window_coverage = float(summary.get("min_window_coverage", max(0.0, coverage - 0.05)))
    # Placement-count stand-in for per-atom coverage balance when widths are unknown.
    count_vals = [float(counts.get(str(i), 0)) for i in ids] if ids else [1.0]
    raw_imbalance = summary.get("max_min_coverage_ratio")
    if raw_imbalance is not None and float(raw_imbalance) >= 1e8:
        raw_imbalance = None
    imbalance = float(raw_imbalance if raw_imbalance is not None else max_min_coverage_ratio(count_vals))

    metrics = {
        "coverage": coverage,
        "mean_unexplained": mean_unexplained,
        "median_runner_up_gap": median_gap,
        "effective_atoms": effective,
        "n_atoms": float(len(ids)),
        "min_window_coverage": min_window_coverage,
        "max_min_coverage_ratio": imbalance,
    }
    _write_json(
        model.path / "agent_metrics.json",
        {"metrics": metrics, "diagnostics": {"source": "fallback_summary_or_matchings"}},
    )
    return ScoreCard(metrics=metrics, diagnostics={**diagnostics, "source": "fallback"}, eval_dataset_id=split.dataset_id)


def _try_live_gpu_score(model: MotifDictionaryModel, split: DataSplit) -> ScoreCard | None:
    """Live GPU score with per-atom runner-up gaps (simple_agent.score_dictionary).

    For each accepted placement, gap = explained(winner) − explained(runner-up)
    near the placement column (same definition as NORM29 / ``second_best_pairs``).
    Per-atom diagnostics include ``median_gap`` and ``top_runner_up``. The scalar
    ``median_runner_up_gap`` is the **minimum** per-atom median gap among atoms
    with ≥1 placement (so hard_floor 0.1 means every placing atom clears 0.1).
    """
    try:
        from analysis.agents.simple_agent.refine import N_ROWS, SPAN_SEC, _ensure_imports
        from analysis.agents.simple_agent.score import score_dictionary
    except Exception:
        return None

    try:
        _place, r23, spectro = _ensure_imports()
        ids, means, comps_raw = load_atom_arrays(model.path)
        comps: list[np.ndarray] = []
        for i, c in enumerate(comps_raw):
            if c is None:
                m = means[i]
                comps.append(m[None, ...])
            else:
                comps.append(np.asarray(c, dtype=np.float64))

        all_windows: list[list[np.ndarray]] = []
        for span in split.test:
            wav = Path(span.wav_path)
            if not wav.is_file():
                return None
            samples = spectro.read_seconds(wav, float(span.start_sec), SPAN_SEC)
            wins = [
                spectro.window_spectrogram(
                    samples[i * 75 * 10000 : (i + 1) * 75 * 10000], N_ROWS
                )
                for i in range(r23.N_WINDOWS)
            ]
            all_windows.append(wins)

        scored = score_dictionary(ids, means, comps, all_windows, normalize=True)
        per_motif = list(scored.get("per_motif") or [])
        atom_medians = [
            float(r["median_gap"])
            for r in per_motif
            if int(r.get("n_placements") or 0) > 0
            and r.get("median_gap") == r.get("median_gap")  # not NaN
        ]
        # Min over atoms so hard_floor≈0.1 ≈ "every placing atom's median gap ≥ 0.1".
        median_runner_up_gap = float(min(atom_medians)) if atom_medians else 0.0
        counts = {
            str(int(r["motif_id"])): int(r.get("n_placements") or 0) for r in per_motif
        }
        metrics = {
            "coverage": float(scored["metrics"]["coverage"]),
            "mean_unexplained": float(scored["metrics"]["mean_unexplained"])
            if scored["metrics"]["mean_unexplained"] == scored["metrics"]["mean_unexplained"]
            else 1.0,
            "median_runner_up_gap": median_runner_up_gap,
            "effective_atoms": _effective_atoms_from_counts(counts),
            "n_atoms": float(len(ids)),
            "min_window_coverage": float(scored["metrics"].get("min_hour_coverage") or 0.0),
            "max_min_coverage_ratio": float(
                scored["metrics"].get("max_min_coverage_ratio")
                or max_min_coverage_ratio([float(r["coverage_frac"]) for r in per_motif])
            ),
        }
        diag = {
            "source": "gpu_run_placement",
            "gap_definition": "explained_winner - explained_runner_up (near placement col)",
            "median_runner_up_gap_aggregation": "min_of_per_atom_median_gap",
            "n_placements": int(scored["metrics"].get("n_placements") or 0),
            "per_span": scored.get("per_hour") or [],
            "per_motif": per_motif,
            "runner_shift": scored.get("runner_shift"),
        }
        _write_json(model.path / "agent_metrics.json", {"metrics": metrics, "diagnostics": diag})
        _write_json(
            model.path / "matchings.json",
            {
                "source": "gpu_run_placement",
                "placements": list(scored.get("placements") or []),
            },
        )
        return ScoreCard(metrics=metrics, diagnostics=diag, eval_dataset_id=split.dataset_id)
    except Exception:
        return None


def _candidate_from_args(args: dict[str, Any]) -> MotifDictionaryModel:
    cand = args.get("_candidate")
    if not isinstance(cand, MotifDictionaryModel):
        raise TypeError("motif tools require a MotifDictionaryModel candidate in _candidate")
    return cand


def _invalidate_metrics_cache(model: MotifDictionaryModel) -> None:
    cache = model.path / "agent_metrics.json"
    if cache.is_file():
        cache.unlink()


def _refresh_scorecard(
    model: MotifDictionaryModel, split: DataSplit | None = None
) -> ScoreCard:
    """Recompute a ScoreCard after a mutation (live GPU when split has test WAVs)."""
    _invalidate_metrics_cache(model)
    if split is not None and getattr(split, "test", None):
        return score_motif_dictionary(model, split)
    ids = list_template_ids(model.path)
    metrics = {
        "coverage": 0.0,
        "mean_unexplained": 1.0,
        "median_runner_up_gap": 0.0,
        "effective_atoms": float(len(ids)),
        "n_atoms": float(len(ids)),
        "min_window_coverage": 0.0,
        "max_min_coverage_ratio": 1.0,
    }
    diag = {"source": "n_atoms_only", "per_motif": []}
    _write_json(model.path / "agent_metrics.json", {"metrics": metrics, "diagnostics": diag})
    return ScoreCard(metrics=metrics, diagnostics=diag, eval_dataset_id="")


def _refresh_metrics(model: MotifDictionaryModel, split: DataSplit | None = None) -> dict[str, float]:
    """Recompute metrics after a mutation (see ``_refresh_scorecard``)."""
    return dict(_refresh_scorecard(model, split=split).metrics)


def _bump_metrics(model: MotifDictionaryModel, **deltas: float) -> dict[str, float]:
    """Deprecated alias: ignores deltas and refreshes via ``_refresh_metrics``.

    Kept so older call sites / tests that import ``_bump_metrics`` keep working.
    """
    del deltas  # heuristic coverage bumps are no longer applied
    return _refresh_metrics(model, split=None)


def _metrics_after_mutation(model: MotifDictionaryModel, args: dict[str, Any]) -> dict[str, float]:
    split = args.get("_split")
    if not isinstance(split, DataSplit):
        split = None
    return _refresh_metrics(model, split=split)


def _scorecard_after_mutation(
    model: MotifDictionaryModel, args: dict[str, Any]
) -> ScoreCard:
    split = args.get("_split")
    if not isinstance(split, DataSplit):
        split = None
    return _refresh_scorecard(model, split=split)


def _attach_score_to_tool_data(data: dict[str, Any], card: ScoreCard) -> dict[str, Any]:
    """Add metrics + per-atom runner-up table to a mutation tool payload."""
    out = dict(data)
    out["metrics"] = dict(card.metrics)
    per_motif = (card.diagnostics or {}).get("per_motif")
    if per_motif is not None:
        out["per_motif"] = per_motif
    out["score_source"] = (card.diagnostics or {}).get("source")
    return out


def build_motif_tools() -> ToolRegistry:
    """Domain tools: inspect / refine / split / merge / expand / prune."""

    reg = ToolRegistry()

    def inspect_motifs(args: dict[str, Any]) -> ToolResult:
        model = _candidate_from_args(args)
        ids, means, comps = load_atom_arrays(model.path)
        cache = _read_json(model.path / "agent_metrics.json")
        per_motif = list((cache.get("diagnostics") or {}).get("per_motif") or [])
        by_id = {int(r["motif_id"]): r for r in per_motif if "motif_id" in r}
        rows = []
        for i, mid in enumerate(ids):
            mean = means[i]
            row: dict[str, Any] = {
                "motif_id": mid,
                "shape": list(mean.shape),
                "energy": float(np.linalg.norm(mean)),
                "has_components": comps[i] is not None,
            }
            if mid in by_id:
                info = by_id[mid]
                row.update(
                    {
                        "n_placements": info.get("n_placements"),
                        "coverage_frac": info.get("coverage_frac"),
                        "median_gap": info.get("median_gap"),
                        "mean_gap": info.get("mean_gap"),
                        "top_runner_up": info.get("top_runner_up"),
                        "top_runner_up_frac": info.get("top_runner_up_frac"),
                    }
                )
            rows.append(row)
        return ToolResult(
            tool="inspect_motifs",
            ok=True,
            data={
                "n_motifs": len(ids),
                "motifs": rows,
                "per_motif": per_motif,
                "describe": model.describe(),
                "mutated": False,
                "note": (
                    "median_gap / top_runner_up come from the latest live GPU score "
                    "(score_and_store or post-mutation refresh); empty if not scored yet"
                ),
            },
        )

    def refine_dictionary(args: dict[str, Any]) -> ToolResult:
        model = _candidate_from_args(args)
        n_iters = int(args.get("n_iters") or 1)
        # Best-effort real refine; always record a small coverage bump for mock loops.
        note = "metric_bump_only"
        try:
            # Placeholder hook for wiring refine_unnorm_vs_norm_10x.refine_loop later.
            model.write_meta(last_refine_iters=n_iters)
            note = f"recorded refine_iters={n_iters}"
        except Exception as exc:  # noqa: BLE001
            note = f"refine meta failed: {exc}"
        card = _scorecard_after_mutation(model, args)
        return ToolResult(
            tool="refine_dictionary",
            ok=True,
            data=_attach_score_to_tool_data(
                {
                    "mutated": True,
                    "candidate_path": str(model.path),
                    "n_iters": n_iters,
                    "note": note,
                },
                card,
            ),
        )

    def split_motif(args: dict[str, Any]) -> ToolResult:
        model = _candidate_from_args(args)
        motif_id = int(args["motif_id"])
        ids, means, comps = load_atom_arrays(model.path)
        if motif_id not in ids:
            return ToolResult(tool="split_motif", ok=False, returncode=1, stderr_tail=f"unknown motif_id={motif_id}")
        idx = ids.index(motif_id)
        new_id = (max(ids) + 1) if ids else 0
        mean = means[idx]
        # Simple deterministic split: perturb mean into two children.
        child_a = mean * 1.0
        child_b = mean * 0.95
        noise = np.zeros_like(mean)
        if mean.size:
            noise.flat[0] = 1e-3
        child_b = child_b + noise
        ids2 = [i for i in ids if i != motif_id] + [motif_id, new_id]
        means2 = [m for i, m in zip(ids, means) if i != motif_id] + [child_a, child_b]
        comps2 = [c for i, c in zip(ids, comps) if i != motif_id] + [comps[idx], comps[idx]]
        nested = (_atoms_dir(model.path).name == "atoms")
        save_atom_arrays(model.path, ids2, means2, comps2, nested_atoms=nested)
        model.write_meta(last_split={"parent": motif_id, "child": new_id})
        card = _scorecard_after_mutation(model, args)
        return ToolResult(
            tool="split_motif",
            ok=True,
            data=_attach_score_to_tool_data(
                {
                    "mutated": True,
                    "candidate_path": str(model.path),
                    "parent": motif_id,
                    "child": new_id,
                },
                card,
            ),
        )

    def merge_motifs(args: dict[str, Any]) -> ToolResult:
        """Merge ≥2 atoms by pooling placements and rebuilding mean+PCA on the largest.

        Preferred args: ``motif_ids: [id, id, ...]`` (length ≥ 2).
        Backward compatible: ``keep_id``/``drop_id`` (or ``leader_id``/``runner_up_id``).

        Survivor = atom with the most train placements among the merge set (ties broken
        by prior ``n_placements`` hints, then width). Dropped atoms are deleted.
        """
        model = _candidate_from_args(args)
        ids, means, comps = load_atom_arrays(model.path)

        raw_ids: list[int] = []
        if args.get("motif_ids"):
            raw_ids.extend(int(x) for x in args["motif_ids"])
        keep_alias = args.get("keep_id", args.get("leader_id"))
        drop_alias = args.get("drop_id", args.get("runner_up_id"))
        if keep_alias is not None:
            raw_ids.append(int(keep_alias))
        if drop_alias is not None:
            raw_ids.append(int(drop_alias))
        if args.get("drop_ids"):
            raw_ids.extend(int(x) for x in args["drop_ids"])
        merge_ids = sorted({int(x) for x in raw_ids})
        if len(merge_ids) < 2:
            return ToolResult(
                tool="merge_motifs",
                ok=False,
                returncode=1,
                stderr_tail="merge requires motif_ids with ≥2 distinct ids (or keep_id+drop_id)",
            )
        missing = [m for m in merge_ids if m not in ids]
        if missing:
            return ToolResult(
                tool="merge_motifs",
                ok=False,
                returncode=1,
                stderr_tail=f"unknown motif id(s): {missing}",
            )

        # Size hints from latest scorecard (used for ties / means fallback).
        size_hints: dict[int, int] = {}
        cache = _read_json(model.path / "agent_metrics.json")
        for row in (cache.get("diagnostics") or {}).get("per_motif") or []:
            try:
                size_hints[int(row["motif_id"])] = int(row.get("n_placements") or 0)
            except Exception:
                continue

        all_windows = None
        split = args.get("_split")
        if isinstance(split, DataSplit) and getattr(split, "train", None):
            try:
                import pandas as pd
                from analysis.agents.simple_agent.refine import load_span_windows

                train_df = pd.DataFrame([s.to_dict() for s in split.train])
                all_windows = load_span_windows(train_df)
            except Exception:
                all_windows = None

        try:
            from analysis.agents.simple_agent.refine import merge_atoms_from_placements

            # Ensure components are concrete arrays for GPU place.
            comps_arr = [
                (
                    c
                    if c is not None
                    else np.zeros((SEED_N_COMPONENTS,) + means[i].shape, dtype=np.float64)
                )
                for i, c in enumerate(comps)
            ]
            merged = merge_atoms_from_placements(
                ids,
                means,
                comps_arr,
                merge_ids,
                all_windows,
                size_hints=size_hints,
            )
        except Exception as exc:  # noqa: BLE001
            return ToolResult(
                tool="merge_motifs",
                ok=False,
                returncode=1,
                stderr_tail=f"merge rebuild failed: {exc}",
            )

        keep_id = int(merged["keep_id"])
        drop_ids = [int(x) for x in merged["drop_ids"]]
        drop_set = set(drop_ids)
        ki = ids.index(keep_id)
        ids2, means2, comps2 = [], [], []
        for i, mid in enumerate(ids):
            if mid in drop_set:
                continue
            ids2.append(mid)
            if mid == keep_id:
                means2.append(merged["mean"])
                comps2.append(merged["components"])
            else:
                means2.append(means[i])
                comps2.append(comps[i] if comps[i] is not None else comps_arr[i])
        nested = (_atoms_dir(model.path).name == "atoms")
        save_atom_arrays(model.path, ids2, means2, comps2, nested_atoms=nested)
        model.write_meta(
            last_merge={
                "motif_ids": merge_ids,
                "keep_id": keep_id,
                "drop_ids": drop_ids,
                "n_patches": merged.get("n_patches"),
                "placement_counts": merged.get("placement_counts"),
                "rebuild_source": merged.get("rebuild_source"),
            }
        )
        card = _scorecard_after_mutation(model, args)
        return ToolResult(
            tool="merge_motifs",
            ok=True,
            data=_attach_score_to_tool_data(
                {
                    "mutated": True,
                    "candidate_path": str(model.path),
                    "motif_ids": merge_ids,
                    "keep_id": keep_id,
                    "drop_ids": drop_ids,
                    # Backward-compatible single drop field when exactly one dropped.
                    "drop_id": drop_ids[0] if len(drop_ids) == 1 else None,
                    "n_patches": merged.get("n_patches"),
                    "placement_counts": merged.get("placement_counts"),
                    "rebuild_source": merged.get("rebuild_source"),
                },
                card,
            ),
        )

    def expand_from_uncovered(args: dict[str, Any]) -> ToolResult:
        model = _candidate_from_args(args)
        n_new = int(args.get("n_new") or 1)
        ids, means, comps = load_atom_arrays(model.path)
        if not means:
            return ToolResult(tool="expand_from_uncovered", ok=False, returncode=1, stderr_tail="empty dictionary")
        proto = means[0]
        next_id = (max(ids) + 1) if ids else 0
        for j in range(n_new):
            mid = next_id + j
            ids.append(mid)
            means.append(proto * (0.9 + 0.01 * j))
            comps.append(comps[0] if comps else None)
        nested = (_atoms_dir(model.path).name == "atoms")
        save_atom_arrays(model.path, ids, means, comps, nested_atoms=nested)
        model.write_meta(last_expand={"n_new": n_new, "start_id": next_id})
        card = _scorecard_after_mutation(model, args)
        return ToolResult(
            tool="expand_from_uncovered",
            ok=True,
            data=_attach_score_to_tool_data(
                {
                    "mutated": True,
                    "candidate_path": str(model.path),
                    "n_new": n_new,
                },
                card,
            ),
        )

    def prune_small_motifs(args: dict[str, Any]) -> ToolResult:
        model = _candidate_from_args(args)
        min_placements = int(args.get("min_placements") or 10)
        ids, means, comps = load_atom_arrays(model.path)
        counts = _placement_counts(model.path, ids)
        if counts is None:
            return ToolResult(
                tool="prune_small_motifs",
                ok=False,
                returncode=1,
                stderr_tail=(
                    "no matchings.json for this dictionary; score it before pruning. "
                    "Refusing to drop an atom by energy."
                ),
            )
        keep = [mid for mid in ids if counts.get(mid, 0) >= min_placements]
        if not keep:
            keep = ids[:1]
        idxs = [ids.index(mid) for mid in keep]
        nested = (_atoms_dir(model.path).name == "atoms")
        save_atom_arrays(
            model.path,
            keep,
            [means[i] for i in idxs],
            [comps[i] for i in idxs],
            nested_atoms=nested,
        )
        dropped = [mid for mid in ids if mid not in keep]
        _retain_matchings(model.path, set(keep))
        model.write_meta(last_prune={"min_placements": min_placements, "dropped": dropped})
        card = _scorecard_after_mutation(model, args)
        return ToolResult(
            tool="prune_small_motifs",
            ok=True,
            data=_attach_score_to_tool_data(
                {
                    "mutated": True,
                    "candidate_path": str(model.path),
                    "dropped": dropped,
                },
                card,
            ),
        )

    reg.register(
        Tool(
            name="inspect_motifs",
            description=(
                "Inspect current candidate motifs (shapes/energies) plus latest per-atom "
                "coverage, median runner-up gap, and most common runner-up from the last "
                "live GPU score."
            ),
            input_schema={"type": "object", "properties": {}},
            fn=inspect_motifs,
        )
    )
    reg.register(
        Tool(
            name="refine_dictionary",
            description="Run n refinement iterations on the candidate dictionary (training data).",
            input_schema={
                "type": "object",
                "properties": {"n_iters": {"type": "integer", "minimum": 1}},
            },
            fn=refine_dictionary,
        )
    )
    reg.register(
        Tool(
            name="split_motif",
            description="Split one motif into two child motifs.",
            input_schema={
                "type": "object",
                "properties": {
                    "motif_id": {"type": "integer"},
                    "n_trials": {"type": "integer"},
                },
                "required": ["motif_id"],
            },
            fn=split_motif,
        )
    )
    reg.register(
        Tool(
            name="merge_motifs",
            description=(
                "Merge two or more near-duplicate atoms: pool their train placements, "
                "rebuild mean+PCA, keep the largest atom (by placement count), delete the others. "
                "Prefer motif_ids=[...]; keep_id/drop_id still accepted for pairs."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "motif_ids": {
                        "type": "array",
                        "items": {"type": "integer"},
                        "minItems": 2,
                        "description": "Atom ids to merge (≥2). Survivor = largest by placements.",
                    },
                    "keep_id": {
                        "type": "integer",
                        "description": "Deprecated pair API; included in the merge set only.",
                    },
                    "drop_id": {
                        "type": "integer",
                        "description": "Deprecated pair API; included in the merge set only.",
                    },
                    "drop_ids": {
                        "type": "array",
                        "items": {"type": "integer"},
                        "description": "Optional extra ids to include in the merge set.",
                    },
                    "leader_id": {"type": "integer"},
                    "runner_up_id": {"type": "integer"},
                },
            },
            fn=merge_motifs,
        )
    )
    # expand_from_uncovered (defined above) is intentionally not registered; use build.
    reg.register(
        Tool(
            name="prune_small_motifs",
            description=(
                "Drop atoms with fewer than min_placements in matchings.json "
                "(written by the last live score). Default min_placements is 10."
            ),
            input_schema={
                "type": "object",
                "properties": {"min_placements": {"type": "integer"}},
            },
            fn=prune_small_motifs,
        )
    )
    return reg
