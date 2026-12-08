"""Agent loop: LLM selects any repo model, tools mutate, score_and_store always persists."""

from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .data_selector import DataSplit, select_train_test
from .llm import LLMAdapter, LLMResponse, ToolCall
from .registry import ModelRegistry
from .scorer import MetricSpec, ScoreCard, compare_scorecards
from .smodel import SModel
from .tools import Tool, ToolRegistry, ToolResult


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


# One refine, then one store, and only after a real dictionary change.
_STRUCTURAL_TOOLS = frozenset(
    {
        "build",
        "merge",
        "merge_dict",
        "eliminate",
        "split",
        "merge_motifs",
        "split_motif",
        "prune_small_motifs",
    }
)
_REFINE_TOOLS = frozenset({"refine", "refine_dictionary"})
_STORE_TOOLS = frozenset({"score_and_store", "evaluate_and_submit"})
# Full scorecards fill the 200k window after a few dozen steps. Keep a short tail.
_KEEP_RECENT_TOOL_RESULTS = 4


CONTROL_TOOLS = frozenset(
    {
        "configure_data",
        "select_smodel",
        "list_smodels",
        "score_and_store",
        "delete_smodel",
        "finish",
        # Alias kept so older prompts / mock scripts still work.
        "evaluate_and_submit",
    }
)

# Keep LLM context small on long forced runs: full per_motif tables blow past
# Anthropic's 200k limit within a few dozen steps. Audit logs still get the
# complete ToolResult via `_log`.
_PER_MOTIF_KEEP = 8


def _finite(x: Any) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    if v != v:  # NaN
        return None
    return v


def _summarize_per_motif(rows: Any, *, keep: int = _PER_MOTIF_KEEP) -> dict[str, Any]:
    """Compact per-atom table: counts + extremes the agent usually acts on."""
    if not isinstance(rows, list):
        return {"n": 0, "note": "no per_motif"}
    cleaned: list[dict[str, Any]] = [r for r in rows if isinstance(r, dict)]

    def _key_gap(r: dict[str, Any]) -> float:
        g = _finite(r.get("median_gap"))
        return g if g is not None else 1e9

    def _key_cov(r: dict[str, Any]) -> float:
        c = _finite(r.get("coverage_frac"))
        return c if c is not None else 1e9

    by_gap = sorted(cleaned, key=_key_gap)[:keep]
    by_cov_low = sorted(cleaned, key=_key_cov)[:keep]
    by_cov_high = sorted(cleaned, key=_key_cov, reverse=True)[:keep]
    slim_keys = (
        "motif_id",
        "n_placements",
        "coverage_frac",
        "median_gap",
        "mean_gap",
        "top_runner_up",
        "top_runner_up_frac",
        "width",
    )

    def _slim_rows(rs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        out = []
        for r in rs:
            out.append({k: r.get(k) for k in slim_keys if k in r})
        return out

    return {
        "n": len(cleaned),
        "lowest_median_gap": _slim_rows(by_gap),
        "lowest_coverage": _slim_rows(by_cov_low),
        "highest_coverage": _slim_rows(by_cov_high),
        "note": "full per_motif omitted; call inspect_motifs for complete rows",
    }


def _slim_scorecard_dict(card: Any) -> dict[str, Any]:
    if not isinstance(card, dict):
        return {}
    out: dict[str, Any] = {}
    if "metrics" in card:
        out["metrics"] = card.get("metrics")
    diag = card.get("diagnostics") if isinstance(card.get("diagnostics"), dict) else {}
    if diag:
        slim_diag = {k: diag[k] for k in ("source", "n_placements", "gap_definition") if k in diag}
        if "per_motif" in diag:
            slim_diag["per_motif_summary"] = _summarize_per_motif(diag.get("per_motif"))
        out["diagnostics"] = slim_diag
    if "eval_dataset_id" in card:
        out["eval_dataset_id"] = card.get("eval_dataset_id")
    return out


def llm_facing_tool_dict(result: ToolResult) -> dict[str, Any]:
    """Shrink ToolResult JSON for the LLM transcript (audit log stays full)."""
    raw = result.to_dict()
    data = dict(raw.get("data") or {})
    if "per_motif" in data:
        data["per_motif_summary"] = _summarize_per_motif(data.pop("per_motif"))
    # score_and_store / evaluate payloads embed full ScoreCards + repository lists
    if "baseline" in data:
        data["baseline"] = _slim_scorecard_dict(data.get("baseline"))
    if "candidate" in data:
        data["candidate"] = _slim_scorecard_dict(data.get("candidate"))
    if "repository" in data and isinstance(data["repository"], list) and len(data["repository"]) > 12:
        data["repository"] = data["repository"][-12:]
        data["repository_truncated"] = True
    # inspect_motifs also returns a full atoms list; keep summary if huge
    if result.tool == "inspect_motifs" and isinstance(data.get("atoms"), list) and len(data["atoms"]) > 40:
        data["atoms_truncated"] = True
        data["atoms_n"] = len(data["atoms"])
        data["atoms"] = data["atoms"][:40]
    raw["data"] = data
    # Drop bulky tails from the LLM view
    if len(str(raw.get("stdout_tail") or "")) > 500:
        raw["stdout_tail"] = str(raw["stdout_tail"])[:500] + "…"
    if len(str(raw.get("stderr_tail") or "")) > 500:
        raw["stderr_tail"] = str(raw["stderr_tail"])[:500] + "…"
    return raw


@dataclass
class AgentRunResult:
    stored_versions: list[int] = field(default_factory=list)
    steps: int = 0
    final_summary: str = ""
    log_path: Path | None = None

    @property
    def accepted_versions(self) -> list[int]:
        """Deprecated alias for ``stored_versions``."""
        return self.stored_versions


class AgentLoop:
    """Train-tool → test-score → always-store loop with free repository lineage."""

    def __init__(
        self,
        *,
        llm: LLMAdapter,
        registry: ModelRegistry,
        tools: ToolRegistry,
        metric_specs: list[MetricSpec],
        score_fn: Callable[[SModel, DataSplit], ScoreCard],
        load_model: Callable[[Path, str, int], SModel],
        model_type: str,
        season: str,
        sample_size: int = 10,
        n_train: int | None = None,
        n_test: int | None = None,
        energy_threshold: float = 0.15,
        seed: int = 0,
        spans_csv: Path | None = None,
        energy_csv: Path | None = None,
        system_prompt: str | None = None,
        audit_path: Path | None = None,
        work_dir: Path | None = None,
        provider_style: str = "anthropic",
        verbose: bool = False,
        allow_regressions: bool = True,  # unused; kept for call-site compatibility
        force_max_steps: bool = False,
        guard_refine_cycles: bool = False,
    ) -> None:
        del allow_regressions
        self.llm = llm
        self.registry = registry
        self.tools = tools
        self.metric_specs = metric_specs
        self.score_fn = score_fn
        self.load_model = load_model
        self.model_type = model_type
        self.season = season
        self.sample_size = sample_size
        self.n_train = n_train
        self.n_test = n_test
        self.energy_threshold = float(energy_threshold)
        self.seed = seed
        self.spans_csv = spans_csv
        self.energy_csv = energy_csv
        self.system_prompt = system_prompt or DEFAULT_SYSTEM_PROMPT
        self.audit_path = Path(audit_path) if audit_path else None
        self.work_dir = Path(work_dir) if work_dir else Path(tempfile.mkdtemp(prefix="agent_work_"))
        self.provider_style = provider_style
        self.verbose = bool(verbose)
        self.force_max_steps = bool(force_max_steps)
        self.guard_refine_cycles = bool(guard_refine_cycles)
        self._steps = 0
        self._max_steps = 0
        self._empty_tool_replies = 0
        self._repeat_blocks = 0
        # need_change → may_refine (after build/merge/…) → need_store (after refine) → need_change
        self._edit_phase = "need_change"
        self._register_control_tools()

    def _register_control_tools(self) -> None:
        """Loop-level tools the LLM can call in addition to model-mutation tools."""

        def configure_data(params: dict[str, Any]) -> ToolResult:
            season = str(params.get("year") or params.get("season") or self.season)
            seed = int(params.get("seed") if params.get("seed") is not None else self.seed)
            energy_threshold = float(
                params["energy_threshold"]
                if params.get("energy_threshold") is not None
                else self.energy_threshold
            )
            n_train = params.get("n_train")
            n_test = params.get("n_test")
            sample_size = params.get("sample_size")
            if n_train is not None or n_test is not None:
                n_train_i = int(n_train if n_train is not None else (self.n_train or 0))
                n_test_i = int(n_test if n_test is not None else (self.n_test or 0))
                split = select_train_test(
                    year=season,
                    n_train=n_train_i,
                    n_test=n_test_i,
                    energy_threshold=energy_threshold,
                    seed=seed,
                    spans_csv=self.spans_csv,
                    energy_csv=self.energy_csv,
                )
                self.n_train = n_train_i
                self.n_test = n_test_i
                self.sample_size = n_train_i + n_test_i
            else:
                sample_size_i = int(sample_size if sample_size is not None else self.sample_size)
                split = select_train_test(
                    year=season,
                    sample_size=sample_size_i,
                    energy_threshold=energy_threshold,
                    seed=seed,
                    spans_csv=self.spans_csv,
                    energy_csv=self.energy_csv,
                )
                self.sample_size = sample_size_i
                self.n_train = split.n_train
                self.n_test = split.n_test
            self.season = season
            self.seed = seed
            self.energy_threshold = energy_threshold
            self._split = split
            return ToolResult(
                tool="configure_data",
                ok=True,
                data={"split": split.to_dict()},
            )

        def select_smodel(params: dict[str, Any]) -> ToolResult:
            version = params.get("version")
            entry = self.registry.get_entry(
                self.model_type,
                self.season,
                int(version) if version is not None else None,
            )
            if entry is None or not entry.path.exists():
                return ToolResult(
                    tool="select_smodel",
                    ok=False,
                    returncode=1,
                    stderr_tail=f"No model found for {self.model_type}/{self.season} version={version}",
                )
            self._current = self.load_model(entry.path, self.season, entry.version)
            self._baseline_score = entry.scorecard
            self._parent_version = entry.version
            self._reset_candidate_from_current()
            return ToolResult(
                tool="select_smodel",
                ok=True,
                data={
                    "entry": entry.to_dict(),
                    "describe": self._current.describe(),
                    "repository": self.registry.list_entries(self.model_type, self.season),
                },
            )

        def list_smodels(params: dict[str, Any]) -> ToolResult:
            del params
            entries = self.registry.list_entries(self.model_type, self.season)
            cur = self.registry.read_current(self.model_type, self.season)
            return ToolResult(
                tool="list_smodels",
                ok=True,
                data={
                    "versions": entries,
                    "current_version": int(cur["version"]) if cur else None,
                },
            )

        def score_and_store(params: dict[str, Any]) -> ToolResult:
            rationale = str(params.get("rationale") or "")
            return self._score_and_store(rationale=rationale)

        def delete_smodel(params: dict[str, Any]) -> ToolResult:
            if params.get("version") is None:
                return ToolResult(
                    tool="delete_smodel",
                    ok=False,
                    returncode=2,
                    stderr_tail="version is required",
                )
            version = int(params["version"])
            try:
                info = self.registry.delete(self.model_type, self.season, version)
            except FileNotFoundError as exc:
                return ToolResult(
                    tool="delete_smodel",
                    ok=False,
                    returncode=1,
                    stderr_tail=str(exc),
                )
            # If the deleted version was the in-memory parent/current, retarget.
            if getattr(self, "_parent_version", None) == version or (
                getattr(self, "_current", None) is not None
                and getattr(self._current, "version", None) == version
            ):
                new_cur = info.get("current_version")
                if new_cur is None:
                    self._current = None  # type: ignore[assignment]
                    self._baseline_score = None
                    self._parent_version = None
                else:
                    entry = self.registry.get_entry(self.model_type, self.season, int(new_cur))
                    if entry is not None:
                        self._current = self.load_model(entry.path, self.season, entry.version)
                        self._baseline_score = entry.scorecard
                        self._parent_version = entry.version
                        self._reset_candidate_from_current()
            self._log({"event": "delete", **info})
            return ToolResult(tool="delete_smodel", ok=True, data=info)

        def finish(params: dict[str, Any]) -> ToolResult:
            summary = str(params.get("summary") or "")
            # Allow finish on the last budgeted step (this call will count as that step).
            if self.force_max_steps and self._steps < self._max_steps - 1:
                remaining = self._max_steps - self._steps
                msg = (
                    f"finish refused: forced run requires {self._max_steps} steps "
                    f"({self._steps} done, {remaining} remaining). Continue mutating / "
                    "score_and_store; call finish only on the final step."
                )
                self._log(
                    {
                        "event": "finish_refused",
                        "steps": self._steps,
                        "max_steps": self._max_steps,
                        "summary": summary,
                    }
                )
                return ToolResult(
                    tool="finish",
                    ok=False,
                    returncode=1,
                    stderr_tail=msg,
                    data={"summary": summary, "refused": True, "remaining_steps": remaining},
                )
            self._finished = True
            self._final_summary = summary
            return ToolResult(tool="finish", ok=True, data={"summary": summary})

        for tool in (
            Tool(
                name="configure_data",
                description=(
                    "Set year / n_train / n_test / energy_threshold / seed and rebuild "
                    "the Oct→May train/test split (energy-gated)."
                ),
                input_schema={
                    "type": "object",
                    "properties": {
                        "year": {"type": "integer"},
                        "season": {"type": "string", "description": "Alias for year"},
                        "n_train": {"type": "integer"},
                        "n_test": {"type": "integer"},
                        "sample_size": {
                            "type": "integer",
                            "description": "Legacy total size when n_train/n_test omitted",
                        },
                        "energy_threshold": {"type": "number"},
                        "seed": {"type": "integer"},
                    },
                },
                fn=configure_data,
            ),
            Tool(
                name="select_smodel",
                description=(
                    "Select any SModel version from the repository as the starting point "
                    "for the next mutation (omit version for current)."
                ),
                input_schema={
                    "type": "object",
                    "properties": {"version": {"type": "integer"}},
                },
                fn=select_smodel,
            ),
            Tool(
                name="list_smodels",
                description="List all SModel versions in the repository with metrics and parent lineage.",
                input_schema={"type": "object", "properties": {}},
                fn=list_smodels,
            ),
            Tool(
                name="score_and_store",
                description=(
                    "Score the candidate SModel on test data, always store it as a new "
                    "repository version, and return full ScoreCard feedback."
                ),
                input_schema={
                    "type": "object",
                    "properties": {"rationale": {"type": "string"}},
                },
                fn=score_and_store,
            ),
            Tool(
                name="evaluate_and_submit",
                description=(
                    "Alias for score_and_store: score the candidate, always store it, "
                    "and return ScoreCard feedback (no accept/reject gate)."
                ),
                input_schema={
                    "type": "object",
                    "properties": {"rationale": {"type": "string"}},
                },
                fn=score_and_store,
            ),
            Tool(
                name="delete_smodel",
                description="Delete a repository SModel version that is no longer needed.",
                input_schema={
                    "type": "object",
                    "properties": {"version": {"type": "integer"}},
                    "required": ["version"],
                },
                fn=delete_smodel,
            ),
            Tool(
                name="finish",
                description=(
                    "Stop the agent loop with a short summary. "
                    "When force_max_steps is enabled, finish is refused until max_steps is reached."
                ),
                input_schema={
                    "type": "object",
                    "properties": {"summary": {"type": "string"}},
                    "required": ["summary"],
                },
                fn=finish,
            ),
        ):
            if tool.name not in self.tools.names():
                self.tools.register(tool)

    def _log(self, event: dict[str, Any]) -> None:
        if self.verbose:
            self._print_trace(event)
        if self.audit_path is None:
            return
        self.audit_path.parent.mkdir(parents=True, exist_ok=True)
        with self.audit_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"ts": _utc_now(), **event}) + "\n")

    def _print_trace(self, event: dict[str, Any]) -> None:
        """Human-readable step trace for ``verbose=True`` runs."""
        kind = event.get("event", "?")
        if kind == "llm_response":
            content = (event.get("content") or "").strip()
            calls = event.get("tool_calls") or []
            print("\n=== LLM ===", flush=True)
            if content:
                print(content[:2000], flush=True)
            for call in calls:
                args = call.get("arguments") or {}
                print(f"→ tool {call.get('name')}({json.dumps(args, default=str)[:500]})", flush=True)
            return
        if kind == "tool_result":
            tool = event.get("tool", "?")
            result = event.get("result") or {}
            ok = result.get("ok")
            data = result.get("data") or {}
            slim = {
                k: data[k]
                for k in (
                    "mutated",
                    "n_iters",
                    "n_new",
                    "method",
                    "note",
                    "parent",
                    "child",
                    "keep_id",
                    "drop_id",
                    "dropped",
                    "stored_version",
                    "exported_version",
                    "gpu_refine",
                    "feedback",
                    "metrics",
                    "per_motif",
                    "score_source",
                    "rationale",
                    "deleted_version",
                    "remaining_versions",
                    "versions",
                )
                if k in data
            }
            if "feedback" in data and isinstance(data["feedback"], dict):
                slim["feedback"] = {
                    k: data["feedback"].get(k)
                    for k in (
                        "improved_metrics",
                        "regressed_metrics",
                        "constraint_warnings",
                        "summary",
                    )
                }
            if "baseline" in data:
                slim["baseline_metrics"] = (data.get("baseline") or {}).get("metrics")
            if "candidate" in data:
                cand = data.get("candidate") or {}
                slim["candidate_metrics"] = cand.get("metrics")
                cand_diag = cand.get("diagnostics") or {}
                if cand_diag.get("per_motif") is not None:
                    slim["per_motif"] = cand_diag["per_motif"]
            print(f"← {tool} ok={ok} {json.dumps(slim, default=str)[:2500]}", flush=True)
            err = result.get("stderr_tail")
            if err and not ok:
                print(f"  stderr: {str(err)[:400]}", flush=True)
            return
        if kind in {"store", "delete", "reject_validate"}:
            print(f"*** {kind.upper()} {json.dumps(event, default=str)[:800]}", flush=True)
            return
        print(f"-- {kind}: {json.dumps(event, default=str)[:800]}", flush=True)

    def _ensure_split(self) -> DataSplit:
        if getattr(self, "_split", None) is None:
            if self.n_train is not None or self.n_test is not None:
                self._split = select_train_test(
                    year=self.season,
                    n_train=int(self.n_train or 0),
                    n_test=int(self.n_test or 0),
                    energy_threshold=self.energy_threshold,
                    seed=self.seed,
                    spans_csv=self.spans_csv,
                    energy_csv=self.energy_csv,
                )
            else:
                self._split = select_train_test(
                    year=self.season,
                    sample_size=self.sample_size,
                    energy_threshold=self.energy_threshold,
                    seed=self.seed,
                    spans_csv=self.spans_csv,
                    energy_csv=self.energy_csv,
                )
        return self._split

    def _ensure_current(self) -> SModel:
        if getattr(self, "_current", None) is None:
            entry = self.registry.get_entry(self.model_type, self.season)
            if entry is None:
                raise RuntimeError(
                    f"Repository has no {self.model_type}/{self.season} model. "
                    "Seed one with `python -m analysis.agents seed ...` first."
                )
            self._current = self.load_model(entry.path, self.season, entry.version)
            self._baseline_score = entry.scorecard
            self._parent_version = entry.version
        return self._current

    def _reset_candidate_from_current(self) -> SModel:
        current = self._ensure_current()
        staging = self.work_dir / "candidate"
        if staging.exists():
            shutil.rmtree(staging)
        self._candidate = current.clone_to(staging)
        self._candidate_dirty = False
        return self._candidate

    def _score_and_store(self, *, rationale: str) -> ToolResult:
        split = self._ensure_split()
        current = self._ensure_current()
        candidate = getattr(self, "_candidate", None)
        if candidate is None:
            candidate = self._reset_candidate_from_current()

        problems = candidate.validate()
        if problems:
            payload = {
                "feedback": {
                    "summary": "validate failed: " + "; ".join(problems),
                    "constraint_warnings": list(problems),
                    "improved_metrics": [],
                    "regressed_metrics": [],
                    "unchanged_metrics": [],
                    "deltas": {},
                },
                "rationale": rationale,
            }
            self._reset_candidate_from_current()
            self._log({"event": "reject_validate", **payload})
            return ToolResult(tool="score_and_store", ok=False, data=payload)

        if self._baseline_score is None:
            self._baseline_score = self.score_fn(current, split)

        baseline = self._baseline_score
        after = self.score_fn(candidate, split)
        feedback = compare_scorecards(baseline, after, self.metric_specs)
        parent_version = getattr(self, "_parent_version", None)
        if parent_version is None:
            parent_version = getattr(current, "version", None)

        entry = self.registry.export(
            model_type=self.model_type,
            season=self.season,
            source_model_dir=candidate.path,
            scorecard=after,
            rationale=rationale,
            parent_version=int(parent_version) if parent_version is not None else None,
        )
        self._current = self.load_model(entry.path, self.season, entry.version)
        self._baseline_score = after
        self._parent_version = entry.version
        self._stored_versions.append(entry.version)
        self._reset_candidate_from_current()

        payload: dict[str, Any] = {
            "stored_version": entry.version,
            "exported_version": entry.version,  # alias for older auditors
            "parent_version": parent_version,
            "feedback": feedback.to_dict(),
            "baseline": baseline.to_dict(),
            "candidate": after.to_dict(),
            "rationale": rationale,
            "repository": self.registry.list_entries(self.model_type, self.season),
        }
        self._log({"event": "store", **payload})
        return ToolResult(tool="score_and_store", ok=True, data=payload)

    def _tool_schemas(self) -> list[dict[str, Any]]:
        if self.provider_style == "openai":
            return self.tools.openai_schemas()
        return self.tools.anthropic_schemas()

    def _append_tool_results(self, messages: list[dict[str, Any]], calls: list[ToolCall], results: list[ToolResult]) -> None:
        if self.provider_style == "openai":
            for call, result in zip(calls, results):
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": json.dumps(llm_facing_tool_dict(result)),
                    }
                )
            return

        assistant_content: list[dict[str, Any]] = []
        for call in calls:
            assistant_content.append(
                {"type": "tool_use", "id": call.id, "name": call.name, "input": call.arguments}
            )
        messages.append({"role": "assistant", "content": assistant_content})
        user_content = [
            {
                "type": "tool_result",
                "tool_use_id": call.id,
                "content": json.dumps(llm_facing_tool_dict(result)),
                "is_error": not result.ok,
            }
            for call, result in zip(calls, results)
        ]
        messages.append({"role": "user", "content": user_content})

    def _compact_old_tool_results(self, messages: list[dict[str, Any]], *, keep_recent: int = 24) -> int:
        """Replace older tool_result payloads with stubs to reclaim context tokens.

        Returns how many tool_result blocks were compacted.
        """
        # Collect (msg_idx, block_idx) for anthropic-style tool_result user messages,
        # and openai-style role=tool messages, oldest first.
        targets: list[tuple[int, int | None]] = []
        for mi, msg in enumerate(messages):
            role = msg.get("role")
            content = msg.get("content")
            if role == "tool":
                targets.append((mi, None))
            elif role == "user" and isinstance(content, list):
                for bi, block in enumerate(content):
                    if isinstance(block, dict) and block.get("type") == "tool_result":
                        targets.append((mi, bi))
        if len(targets) <= keep_recent:
            return 0
        compacted = 0
        stub = json.dumps({"compacted": True, "note": "older tool result dropped to fit context"})
        for mi, bi in targets[:-keep_recent]:
            msg = messages[mi]
            if bi is None:
                if msg.get("content") != stub:
                    msg["content"] = stub
                    compacted += 1
                continue
            block = msg["content"][bi]
            if block.get("content") != stub:
                block["content"] = stub
                compacted += 1
        return compacted

    def _blocked_repeat(self, name: str) -> ToolResult | None:
        """Refuse a second refine, or a store, when nothing new has changed the candidate."""
        if not self.guard_refine_cycles:
            return None
        phase = self._edit_phase
        if name in _REFINE_TOOLS and phase != "may_refine":
            return ToolResult(
                tool=name,
                ok=False,
                returncode=1,
                stderr_tail=(
                    "refine refused: call it once after build, merge, merge_dict, split, "
                    "or prune_small_motifs, and not again until the next one of those. "
                    "Repeating refine and score_and_store does not count. "
                    "Start a new dictionary with build(fresh=true, ...)."
                ),
                data={"repeat_blocked": True, "refused": True},
            )
        if name in _STORE_TOOLS and phase == "need_change":
            return ToolResult(
                tool=name,
                ok=False,
                returncode=1,
                stderr_tail=(
                    "score_and_store refused: the candidate has not changed since the last store. "
                    "Call build, merge, merge_dict, split, or prune_small_motifs first."
                ),
                data={"repeat_blocked": True, "refused": True},
            )
        return None

    def _note_edit_phase(self, name: str, result: ToolResult) -> None:
        if not self.guard_refine_cycles or not result.ok:
            return
        if name in _STRUCTURAL_TOOLS:
            self._edit_phase = "may_refine"
        elif name in _REFINE_TOOLS:
            self._edit_phase = "need_store"
        elif name in _STORE_TOOLS:
            self._edit_phase = "need_change"
        elif name == "select_smodel":
            self._edit_phase = "need_change"

    def _dispatch_model_tool(self, name: str, arguments: dict[str, Any]) -> ToolResult:
        """Mutation/inspection tools receive the candidate model + train split via closure context."""
        tool = self.tools.get(name)
        args = dict(arguments)
        args.setdefault("_candidate", getattr(self, "_candidate", None) or self._reset_candidate_from_current())
        args.setdefault("_split", self._ensure_split())
        args.setdefault("_loop", self)
        try:
            result = tool.fn(args)
        except Exception as exc:  # noqa: BLE001 — keep the agent loop alive on tool bugs
            result = ToolResult(
                tool=name,
                ok=False,
                returncode=1,
                stderr_tail=f"{type(exc).__name__}: {exc}",
                data={"error": str(exc)},
            )
            self._log({"event": "tool_error", "tool": name, "error": str(exc)})
            return result
        if result.data.get("mutated") or result.data.get("candidate_path"):
            self._candidate_dirty = True
            cand_path = result.data.get("candidate_path")
            if cand_path:
                self._candidate = self.load_model(Path(cand_path), self.season, getattr(self._candidate, "version", 0))
        return result

    def run(self, *, max_steps: int = 10, max_consecutive_rejections: int | None = None) -> AgentRunResult:
        del max_consecutive_rejections  # no longer used (no reject gate)
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self._stored_versions: list[int] = []
        self._finished = False
        self._final_summary = ""
        self._steps = 0
        self._max_steps = int(max_steps)
        self._empty_tool_replies = 0
        self._ensure_split()
        self._ensure_current()
        self._reset_candidate_from_current()

        if self._baseline_score is None:
            self._baseline_score = self.score_fn(self._current, self._split)

        if self.force_max_steps:
            instructions = (
                "Use configure_data / select_smodel / list_smodels as needed. "
                "Mutate via domain tools, then call score_and_store. "
                "Use delete_smodel to prune unused versions. "
                f"You MUST keep calling tools until {max_steps} steps are completed. "
                "Do not stop early; finish is refused until the step budget is exhausted. "
                "Spend those steps the way the system prompt says. "
                "If it says to create new dictionaries, do that with a fresh build and a new seed; "
                "do not repeat refine and score_and_store on a dictionary you already stored. "
                "If you are stuck, try a different version or tool — keep going."
            )
        else:
            instructions = (
                "Use configure_data / select_smodel / list_smodels as needed. "
                "Mutate via domain tools, then call score_and_store. "
                "Use delete_smodel to prune unused versions. "
                "Call finish when done."
            )

        messages: list[dict[str, Any]] = [
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "task": (
                            "Improve the SModel. Every score_and_store writes a new "
                            "repository version; start the next mutation from any version."
                        ),
                        "model_type": self.model_type,
                        "season": self.season,
                        "year": self.season,
                        "max_steps": max_steps,
                        "force_max_steps": self.force_max_steps,
                        "data_selector": {
                            "year": self.season,
                            "n_train": self.n_train or self._split.n_train,
                            "n_test": self.n_test or self._split.n_test,
                            "energy_threshold": self.energy_threshold,
                            "seed": self.seed,
                        },
                        "data_split": self._split.to_dict(),
                        "current_model": self._current.describe(),
                        "baseline_scorecard": _slim_scorecard_dict(self._baseline_score.to_dict()),
                        "repository": self.registry.list_entries(self.model_type, self.season),
                        "metric_specs": [
                            {
                                "name": s.name,
                                "direction": s.direction,
                                "epsilon": s.epsilon,
                                "hard_floor": s.hard_floor,
                                "hard_ceiling": s.hard_ceiling,
                            }
                            for s in self.metric_specs
                        ],
                        "instructions": instructions,
                    },
                    indent=2,
                ),
            }
        ]

        steps = 0
        while steps < max_steps and not self._finished:
            n_proactive = self._compact_old_tool_results(
                messages, keep_recent=_KEEP_RECENT_TOOL_RESULTS
            )
            if n_proactive:
                self._log(
                    {
                        "event": "context_compacted",
                        "steps": steps,
                        "compacted_blocks": n_proactive,
                        "keep_recent": _KEEP_RECENT_TOOL_RESULTS,
                        "attempt": 0,
                        "reason": "proactive",
                    }
                )
            response: LLMResponse | None = None
            for compact_attempt in range(4):
                try:
                    response = self.llm.complete_with_tools(
                        messages,
                        self._tool_schemas(),
                        system=self.system_prompt,
                    )
                    break
                except RuntimeError as exc:
                    msg = str(exc).lower()
                    too_long = "prompt is too long" in msg or "context" in msg and "long" in msg
                    if not too_long or compact_attempt >= 3:
                        raise
                    keep = max(1, _KEEP_RECENT_TOOL_RESULTS // (compact_attempt + 1))
                    n = self._compact_old_tool_results(messages, keep_recent=keep)
                    self._log(
                        {
                            "event": "context_compacted",
                            "steps": steps,
                            "compacted_blocks": n,
                            "keep_recent": keep,
                            "attempt": compact_attempt + 1,
                            "error": str(exc)[:300],
                        }
                    )
                    if n == 0:
                        raise
            assert response is not None
            usage = response.raw.get("usage") if isinstance(response.raw, dict) else None
            self._log(
                {
                    "event": "llm_response",
                    "content": response.content,
                    "tool_calls": [{"name": c.name, "arguments": c.arguments} for c in response.tool_calls],
                    "usage": usage,
                }
            )

            if not response.tool_calls:
                if self.force_max_steps and steps < max_steps:
                    self._empty_tool_replies += 1
                    remaining = max_steps - steps
                    nudge = (
                        f"You returned no tool calls, but this run requires {max_steps} steps "
                        f"({steps} done, {remaining} remaining). Continue with the system prompt's "
                        "next step (a new dictionary when that is the job). "
                        "Do not repeat refine and score_and_store to fill the budget. "
                        "finish is refused until the budget is exhausted."
                    )
                    self._log(
                        {
                            "event": "nudge_continue",
                            "steps": steps,
                            "max_steps": max_steps,
                            "empty_replies": self._empty_tool_replies,
                        }
                    )
                    if self._empty_tool_replies >= 8:
                        self._final_summary = (
                            response.content
                            or "Gave up after repeated empty tool replies under force_max_steps."
                        )
                        break
                    if response.content:
                        messages.append({"role": "assistant", "content": response.content})
                    messages.append({"role": "user", "content": nudge})
                    continue
                self._final_summary = response.content or "LLM returned no tool calls."
                break

            self._empty_tool_replies = 0

            if self.provider_style == "openai":
                messages.append(
                    {
                        "role": "assistant",
                        "content": response.content,
                        "tool_calls": [
                            {
                                "id": c.id,
                                "type": "function",
                                "function": {
                                    "name": c.name,
                                    "arguments": json.dumps(c.arguments),
                                },
                            }
                            for c in response.tool_calls
                        ],
                    }
                )

            results: list[ToolResult] = []
            for call in response.tool_calls:
                blocked = self._blocked_repeat(call.name)
                if blocked is not None:
                    result = blocked
                elif call.name in CONTROL_TOOLS:
                    result = self.tools.call(call.name, call.arguments)
                else:
                    result = self._dispatch_model_tool(call.name, call.arguments)
                self._note_edit_phase(call.name, result)
                results.append(result)
                self._log({"event": "tool_result", "tool": call.name, "result": result.to_dict()})

            self._append_tool_results(messages, response.tool_calls, results)
            blocked_only = bool(results) and all(r.data.get("repeat_blocked") for r in results)
            if blocked_only:
                self._repeat_blocks += 1
                # A few refusals are free retries. After that they consume the budget
                # so a model that ignores the refusal still terminates.
                if self._repeat_blocks >= 3:
                    steps += 1
                    self._steps = steps
                    self._repeat_blocks = 0
            else:
                self._repeat_blocks = 0
                steps += 1
                self._steps = steps

        return AgentRunResult(
            stored_versions=list(self._stored_versions),
            steps=steps,
            final_summary=self._final_summary,
            log_path=self.audit_path,
        )


DEFAULT_SYSTEM_PROMPT = """You are an SModel improvement agent for whale-song analysis.
You choose train/test data settings and which repository model to start from.
You call typed tools that mutate a candidate model on training data only.
You must call score_and_store to score candidates on held-out test data; every
validated candidate is stored as a new repository version and you receive full
ScoreCard feedback (deltas and constraint warnings). There is no accept/reject gate.
Use select_smodel / list_smodels to branch from any past version, and delete_smodel
to remove versions you no longer need. Call finish with a short summary when done.
"""
