"""Dictionary-only tools: Build / Split / Merge / Refine / prune_small_motifs (+ inspect)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from analysis.agents.core.tools import Tool, ToolRegistry, ToolResult
from analysis.agents.models.motif_dictionary import build_motif_tools


def build_dictionary_tools() -> ToolRegistry:
    """Motif tools plus plan-facing aliases (Build / Split / Merge / Refine)."""
    reg = build_motif_tools()
    # Hard ban: legacy stub must not appear in the LLM tool list.
    reg.unregister("expand_from_uncovered")

    def _call(name: str, args: dict[str, Any]) -> ToolResult:
        return reg.get(name).fn(args)

    def build(args: dict[str, Any]) -> ToolResult:
        """Add atoms via randomized residual expand (empty candidate = cold start)."""
        from analysis.agents.models.from_scratch_build import build_randomized

        if args.get("fresh") or args.get("new_dictionary"):
            _clear_candidate_atoms(args)
        return build_randomized(args)

    def split(args: dict[str, Any]) -> ToolResult:
        mapped = dict(args)
        if "motif_id" not in mapped and "atom_id" in mapped:
            mapped["motif_id"] = mapped["atom_id"]
        result = _call("split_motif", mapped)
        result.tool = "split"
        return result

    def merge(args: dict[str, Any]) -> ToolResult:
        mapped = dict(args)
        # Normalize pair aliases into motif_ids when possible.
        if "keep_id" not in mapped and "leader_id" in mapped:
            mapped["keep_id"] = mapped["leader_id"]
        if "drop_id" not in mapped and "runner_up_id" in mapped:
            mapped["drop_id"] = mapped["runner_up_id"]
        if not mapped.get("motif_ids"):
            ids: list[int] = []
            if mapped.get("keep_id") is not None:
                ids.append(int(mapped["keep_id"]))
            if mapped.get("drop_id") is not None:
                ids.append(int(mapped["drop_id"]))
            if mapped.get("drop_ids"):
                ids.extend(int(x) for x in mapped["drop_ids"])
            if len(ids) >= 2:
                mapped["motif_ids"] = ids
        result = _call("merge_motifs", mapped)
        result.tool = "merge"
        return result

    def refine(args: dict[str, Any]) -> ToolResult:
        n_iters = int(args.get("n_iters") or args.get("refine_iters") or 2)
        n_iters = max(2, min(10, n_iters))
        min_placements = int(
            args["min_placements"] if args.get("min_placements") is not None else 10
        )
        result = _call("refine_dictionary", {**args, "n_iters": n_iters})
        result.tool = "refine"
        # Best-effort GPU refine on train hours when available.
        # After each placement pass, atoms with < min_placements are eliminated.
        note = _try_gpu_refine(args, n_iters, min_placements=min_placements)
        if note and result.data is not None:
            result.data["gpu_refine"] = note
            if note.get("dropped_ids"):
                result.data["dropped"] = note["dropped_ids"]
            if note.get("n_atoms") is not None:
                result.data["n_atoms"] = note["n_atoms"]
            # Re-score after GPU refine mutated atoms (prior metrics were pre-refine).
            from analysis.agents.models.motif_dictionary import (
                _attach_score_to_tool_data,
                _candidate_from_args,
                _scorecard_after_mutation,
            )

            model = _candidate_from_args(args)
            card = _scorecard_after_mutation(model, args)
            result.data = _attach_score_to_tool_data(result.data or {}, card)
        return result

    def merge_dict(args: dict[str, Any]) -> ToolResult:
        """Concatenate two dictionaries' atoms into the working candidate."""
        from analysis.agents.models.motif_dictionary import (
            _atoms_dir,
            _attach_score_to_tool_data,
            _candidate_from_args,
            _scorecard_after_mutation,
            load_atom_arrays,
            save_atom_arrays,
        )

        try:
            path_a = _resolve_dictionary(args, "a")
            path_b = _resolve_dictionary(args, "b")
        except (TypeError, ValueError, FileNotFoundError) as exc:
            return ToolResult(tool="merge_dict", ok=False, returncode=1, stderr_tail=str(exc))

        ids_a, means_a, comps_a = load_atom_arrays(path_a)
        ids_b, means_b, comps_b = load_atom_arrays(path_b)
        if not ids_a or not ids_b:
            return ToolResult(
                tool="merge_dict",
                ok=False,
                returncode=1,
                stderr_tail=(
                    f"both dictionaries need atoms (a={len(ids_a)} at {path_a}, "
                    f"b={len(ids_b)} at {path_b})"
                ),
            )

        ids, means, comps, remapped = _concat_atom_lists(
            ids_a, means_a, comps_a, ids_b, means_b, comps_b
        )
        model = _candidate_from_args(args)
        nested = _atoms_dir(model.path).name == "atoms"
        save_atom_arrays(model.path, ids, means, comps, nested_atoms=nested)
        for stale in ("matchings.json", "summary.json"):
            p = model.path / stale
            if p.is_file():
                p.unlink()
        model.write_meta(
            last_merge_dict={
                "path_a": str(path_a),
                "path_b": str(path_b),
                "n_atoms_a": len(ids_a),
                "n_atoms_b": len(ids_b),
                "n_atoms": len(ids),
                "remapped_b": remapped,
            }
        )
        card = _scorecard_after_mutation(model, args)
        return ToolResult(
            tool="merge_dict",
            ok=True,
            data=_attach_score_to_tool_data(
                {
                    "mutated": True,
                    "candidate_path": str(model.path),
                    "path_a": str(path_a),
                    "path_b": str(path_b),
                    "n_atoms_a": len(ids_a),
                    "n_atoms_b": len(ids_b),
                    "n_atoms": len(ids),
                    "motif_ids": ids,
                    "remapped_b": remapped,
                },
                card,
            ),
        )

    for tool in (
        Tool(
            name="build",
            description=(
                "Add atoms by randomized residual seeding on train hours "
                "(dict_learning). Keeps existing candidate atoms fixed and samples "
                "new unit-L2 seeds from the unexplained residual; an empty candidate "
                "is a cold start. Set fresh=true to discard the current atoms and "
                "start a new dictionary. Use n_new for how many new atoms to attempt, "
                "seed to diversify trials, m_per_outer for seeds per outer pass."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "fresh": {
                        "type": "boolean",
                        "description": "Discard current atoms and cold-start a new dictionary",
                    },
                    "new_dictionary": {
                        "type": "boolean",
                        "description": "Alias for fresh",
                    },
                    "n_new": {
                        "type": "integer",
                        "minimum": 1,
                        "description": "How many new atoms must survive this call",
                    },
                    "n_atoms": {
                        "type": "integer",
                        "minimum": 1,
                        "description": "Alias for n_new",
                    },
                    "m_per_outer": {
                        "type": "integer",
                        "minimum": 1,
                        "description": "Seeds tried per outer-loop pass (default min(5, n_new))",
                    },
                    "seed": {
                        "type": "integer",
                        "description": "RNG seed for residual pool sampling",
                    },
                },
            },
            fn=build,
        ),
        Tool(
            name="split",
            description="Split a high-coverage atom into two children.",
            input_schema={
                "type": "object",
                "properties": {
                    "motif_id": {"type": "integer"},
                    "atom_id": {"type": "integer"},
                    "n_trials": {"type": "integer"},
                },
            },
            fn=split,
        ),
        Tool(
            name="merge",
            description=(
                "Merge two or more near-duplicate atoms: pool train placements, "
                "rebuild mean+PCA, keep the largest (by placement count), delete the others. "
                "Use motif_ids=[...] (≥2). Pair aliases keep_id/drop_id still work."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "motif_ids": {
                        "type": "array",
                        "items": {"type": "integer"},
                        "minItems": 2,
                    },
                    "keep_id": {"type": "integer"},
                    "drop_id": {"type": "integer"},
                    "drop_ids": {"type": "array", "items": {"type": "integer"}},
                    "leader_id": {"type": "integer"},
                    "runner_up_id": {"type": "integer"},
                },
            },
            fn=merge,
        ),
        Tool(
            name="refine",
            description=(
                "Run 2–10 refinement iterations on train hours after an alteration. "
                "After each placement pass, eliminates atoms with fewer than "
                "min_placements (default 10)."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "n_iters": {"type": "integer", "minimum": 2, "maximum": 10},
                    "refine_iters": {"type": "integer", "minimum": 2, "maximum": 10},
                    "min_placements": {
                        "type": "integer",
                        "minimum": 0,
                        "description": "Drop atoms with fewer placements after each step (default 10; 0 disables)",
                    },
                },
            },
            fn=refine,
        ),
        Tool(
            name="merge_dict",
            description=(
                "Concatenate two stored motif dictionaries into the working candidate: "
                "every atom of the first, then every atom of the second. "
                "Pass version_a and version_b (repository versions) or path_a and path_b. "
                "Motif ids from the second dictionary are kept when unused; colliding ids "
                "are renumbered above the current max. Does not blend or drop atoms."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "version_a": {
                        "type": "integer",
                        "description": "Repository version of the first dictionary",
                    },
                    "version_b": {
                        "type": "integer",
                        "description": "Repository version of the second dictionary",
                    },
                    "dict_a": {"type": "integer", "description": "Alias for version_a"},
                    "dict_b": {"type": "integer", "description": "Alias for version_b"},
                    "path_a": {
                        "type": "string",
                        "description": "Filesystem path of the first dictionary",
                    },
                    "path_b": {
                        "type": "string",
                        "description": "Filesystem path of the second dictionary",
                    },
                },
            },
            fn=merge_dict,
        ),
    ):
        if tool.name not in reg.names():
            reg.register(tool)

    return reg


_SIDE_KEYS = {
    "a": ("path_a", "version_a", "dict_a", "left", "a"),
    "b": ("path_b", "version_b", "dict_b", "right", "b"),
}


def _resolve_dictionary(args: dict[str, Any], side: str) -> Path:
    """Resolve one side of merge_dict to a dictionary directory."""
    raw = None
    used = None
    for key in _SIDE_KEYS[side]:
        if args.get(key) is not None:
            raw = args[key]
            used = key
            break
    if raw is None:
        raise ValueError(
            f"merge_dict needs dictionary {side}: version_{side} or path_{side}"
        )
    if used is not None and used.startswith("path"):
        path = Path(str(raw))
    elif isinstance(raw, str) and not str(raw).lstrip("-").isdigit():
        path = Path(raw)
    else:
        version = int(raw)
        loop = args.get("_loop")
        if loop is None:
            raise ValueError(
                f"version_{side}={version} needs the agent registry; pass path_{side} instead"
            )
        entry = loop.registry.get_entry(loop.model_type, loop.season, version)
        if entry is None or not entry.path.exists():
            raise FileNotFoundError(
                f"no dictionary for version_{side}={version} "
                f"({getattr(loop, 'model_type', '?')}/{getattr(loop, 'season', '?')})"
            )
        return entry.path
    if not path.is_dir():
        raise FileNotFoundError(f"dictionary path does not exist: {path}")
    return path


def _concat_atom_lists(
    ids_a: list[int],
    means_a: list[Any],
    comps_a: list[Any],
    ids_b: list[int],
    means_b: list[Any],
    comps_b: list[Any],
) -> tuple[list[int], list[Any], list[Any], list[dict[str, int]]]:
    """Append B's atoms after A's. Remap B ids that are already used."""
    ids = list(ids_a)
    means = list(means_a)
    comps = list(comps_a)
    used = set(ids)
    next_id = max([*ids_a, *ids_b], default=-1) + 1
    remapped: list[dict[str, int]] = []
    for mid, mean, comp in zip(ids_b, means_b, comps_b):
        new_id = int(mid)
        if new_id in used:
            new_id = next_id
            next_id += 1
            remapped.append({"from": int(mid), "to": new_id})
        used.add(new_id)
        ids.append(new_id)
        means.append(mean)
        comps.append(comp)
    return ids, means, comps, remapped


def _clear_candidate_atoms(args: dict[str, Any]) -> None:
    """Drop every atom so the next build is a cold start."""
    from analysis.agents.models.motif_dictionary import _atoms_dir, _candidate_from_args

    model = _candidate_from_args(args)
    root = _atoms_dir(model.path)
    if root.is_dir():
        for old in root.glob("*.npy"):
            old.unlink()
    for stale in ("matchings.json", "summary.json", "agent_metrics.json"):
        path = model.path / stale
        if path.is_file():
            path.unlink()


def _try_gpu_refine(
    args: dict[str, Any],
    n_iters: int,
    *,
    min_placements: int = 10,
) -> dict[str, Any] | None:
    """Optionally run simple_agent GPU refine on the candidate using train spans."""
    try:
        from analysis.agents.models.motif_dictionary import _candidate_from_args
        from analysis.agents.simple_agent.refine import (
            load_dictionary_atoms,
            load_span_windows,
            refine_dictionary,
        )
        import pandas as pd
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "reason": f"import_failed: {exc}"}

    model = _candidate_from_args(args)
    split = args.get("_split")
    if split is None or not getattr(split, "train", None):
        return {"ok": False, "reason": "no_train_split"}

    try:
        train_rows = [s.to_dict() for s in split.train]
        train_df = pd.DataFrame(train_rows)
        ids, means, comps = load_dictionary_atoms(model.path)
        n_before = len(ids)
        windows = load_span_windows(train_df)
        new_ids, new_means, new_comps, history = refine_dictionary(
            ids,
            means,
            comps,
            windows,
            n_iters=n_iters,
            min_placements=min_placements,
        )
        from analysis.agents.models.motif_dictionary import _atoms_dir, save_atom_arrays

        nested = _atoms_dir(model.path).name == "atoms"
        # Clear previous atoms then write kept set (ids may have shrunk).
        save_atom_arrays(model.path, new_ids, new_means, new_comps, nested_atoms=nested)
        dropped = [mid for mid in ids if mid not in set(new_ids)]
        # Prefer history summary if present.
        for rec in reversed(history or []):
            if isinstance(rec, dict) and "all_dropped_ids" in rec:
                dropped = list(rec["all_dropped_ids"])
                break
        model.write_meta(
            last_refine_iters=n_iters,
            gpu_refine=True,
            last_refine_min_placements=min_placements,
            last_refine_dropped=dropped,
            last_refine_n_atoms=len(new_ids),
        )
        return {
            "ok": True,
            "n_iters": n_iters,
            "min_placements": min_placements,
            "n_atoms_before": n_before,
            "n_atoms": len(new_ids),
            "dropped_ids": dropped,
            "history_len": len(history) if history is not None else 0,
        }
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "reason": str(exc)}
