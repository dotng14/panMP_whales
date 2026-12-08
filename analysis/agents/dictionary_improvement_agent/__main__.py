"""CLI: python -m analysis.agents.dictionary_improvement_agent {run,seed,status,score}."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from analysis.agents.core.data_selector import select_train_test
from analysis.agents.core.llm import make_llm_adapter
from analysis.agents.core.loop import AgentLoop
from analysis.agents.core.registry import ModelRegistry
from analysis.agents.core.scorer import MOTIF_DICTIONARY_SPECS
from analysis.agents.core.tools import REPO_ROOT
from analysis.agents.models.motif_dictionary import (
    load_motif_dictionary,
    score_motif_dictionary,
    seed_motif_dictionary_from_dir,
    write_synthetic_seed_dictionary,
)

from .prompt import PROMPT_PATH, load_system_prompt
from .tools import build_dictionary_tools

MODEL_TYPE = "motif_dictionary"


def _default_store() -> Path:
    return REPO_ROOT / "analysis" / "agents" / "store"


def _add_shared(p: argparse.ArgumentParser) -> None:
    p.add_argument("--store", type=Path, default=_default_store(), help="Model registry root")
    p.add_argument("--year", type=int, default=2023, help="Mating-season year (Oct prev → May year)")


def cmd_seed(args: argparse.Namespace) -> int:
    store = ModelRegistry(args.store)
    season = str(args.year)
    staging = args.store / "_seed_staging" / MODEL_TYPE / season
    if args.dictionary:
        model = seed_motif_dictionary_from_dir(args.dictionary, staging, season=season)
    else:
        # Shapes match atoms_final: mean (736, 13), template (5, 736, 13).
        model = write_synthetic_seed_dictionary(staging, season=season)

    split = select_train_test(
        year=args.year,
        n_train=args.n_train,
        n_test=args.n_test,
        energy_threshold=args.energy_threshold,
        seed=args.seed,
        spans_csv=args.spans_csv,
        energy_csv=args.energy_csv,
    )
    score = score_motif_dictionary(model, split)
    entry = store.export(
        model_type=MODEL_TYPE,
        season=season,
        source_model_dir=model.path,
        scorecard=score,
        rationale="seed",
    )
    print(json.dumps(entry.to_dict(), indent=2))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    store = ModelRegistry(args.store)
    season = str(args.year)
    versions = store.list_versions(MODEL_TYPE, season)
    current = store.read_current(MODEL_TYPE, season)
    print(
        json.dumps(
            {
                "store": str(args.store),
                "model": MODEL_TYPE,
                "year": args.year,
                "versions": versions,
                "current": current,
            },
            indent=2,
        )
    )
    return 0


def cmd_score(args: argparse.Namespace) -> int:
    store = ModelRegistry(args.store)
    season = str(args.year)
    entry = store.get_entry(MODEL_TYPE, season, args.version)
    if entry is None:
        print("No model found", file=sys.stderr)
        return 1
    split = select_train_test(
        year=args.year,
        n_train=args.n_train,
        n_test=args.n_test,
        energy_threshold=args.energy_threshold,
        seed=args.seed,
        spans_csv=args.spans_csv,
        energy_csv=args.energy_csv,
    )
    model = load_motif_dictionary(entry.path, season, entry.version)
    score = score_motif_dictionary(model, split)
    print(json.dumps(score.to_dict(), indent=2))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    store = ModelRegistry(args.store)
    season = str(args.year)

    if store.get_entry(MODEL_TYPE, season) is None:
        if not args.dictionary:
            print(
                f"No seeded model for {MODEL_TYPE}/{season}. Pass --dictionary PATH or run seed first.",
                file=sys.stderr,
            )
            return 2
        # Auto-seed from --dictionary before the loop.
        seed_args = argparse.Namespace(
            store=args.store,
            year=args.year,
            dictionary=args.dictionary,
            n_train=args.n_train,
            n_test=args.n_test,
            energy_threshold=args.energy_threshold,
            seed=args.seed,
            spans_csv=args.spans_csv,
            energy_csv=args.energy_csv,
        )
        rc = cmd_seed(seed_args)
        if rc != 0:
            return rc

    llm = make_llm_adapter(provider=args.provider, model=args.llm_model)
    provider_style = "openai" if (args.provider or "").lower() == "openai" else "anthropic"
    audit = args.store / "runs" / "dictionary_improvement" / season / "runs.jsonl"
    work = args.store / "work" / "dictionary_improvement" / season
    # Always reload on-disk prompt.py (+ BUILD.md + log_format.md) so edits take effect.
    system_prompt = load_system_prompt()
    loop = AgentLoop(
        llm=llm,
        registry=store,
        tools=build_dictionary_tools(),
        metric_specs=MOTIF_DICTIONARY_SPECS,
        score_fn=score_motif_dictionary,
        load_model=load_motif_dictionary,
        model_type=MODEL_TYPE,
        season=season,
        n_train=args.n_train,
        n_test=args.n_test,
        energy_threshold=args.energy_threshold,
        seed=args.seed,
        spans_csv=args.spans_csv,
        energy_csv=args.energy_csv,
        system_prompt=system_prompt,
        audit_path=audit,
        work_dir=work,
        provider_style=provider_style,
        verbose=bool(args.verbose),
        force_max_steps=bool(args.force_max_steps),
        guard_refine_cycles=True,
    )
    if args.verbose:
        print(
            f"Starting dictionary_improvement_agent year={season} "
            f"n_train={args.n_train} n_test={args.n_test} "
            f"energy_threshold={args.energy_threshold} "
            f"provider={args.provider or 'default'} max_steps={args.max_steps} "
            f"force_max_steps={bool(args.force_max_steps)}",
            flush=True,
        )
        print(f"store={args.store}", flush=True)
        print(f"audit={audit}", flush=True)
        print(f"system_prompt={PROMPT_PATH} chars={len(system_prompt)}", flush=True)
        print(
            "system_prompt_has_new_build="
            f"{('build(n_new=' in system_prompt) and ('no `method`' in system_prompt.lower() or 'no method' in system_prompt.lower())}",
            flush=True,
        )
    result = loop.run(max_steps=args.max_steps)
    print(
        json.dumps(
            {
                "stored_versions": result.stored_versions,
                "steps": result.steps,
                "final_summary": result.final_summary,
                "log_path": str(result.log_path) if result.log_path else None,
            },
            indent=2,
        )
    )
    return 0


def _add_data_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--n-train", type=int, default=10)
    p.add_argument("--n-test", type=int, default=10)
    p.add_argument("--energy-threshold", type=float, default=0.15)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--spans-csv", type=Path, default=None)
    p.add_argument("--energy-csv", type=Path, default=None)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m analysis.agents.dictionary_improvement_agent",
        description="Improve a motif dictionary for one mating-season year (always-store repository loop).",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    seed = sub.add_parser("seed", help="Seed the repository from --dictionary (or a synthetic dict)")
    _add_shared(seed)
    _add_data_args(seed)
    seed.add_argument("--dictionary", type=Path, default=None, help="Existing dictionary directory")
    seed.set_defaults(func=cmd_seed)

    status = sub.add_parser("status", help="Show repository versions / current pointer")
    _add_shared(status)
    status.set_defaults(func=cmd_status)

    score = sub.add_parser("score", help="Score a repository model on a train/test split")
    _add_shared(score)
    _add_data_args(score)
    score.add_argument("--version", type=int, default=None)
    score.set_defaults(func=cmd_score)

    run = sub.add_parser("run", help="Run the dictionary-improvement LLM loop")
    _add_shared(run)
    _add_data_args(run)
    run.add_argument("--dictionary", type=Path, default=None, help="Seed from this dictionary if repo empty")
    run.add_argument("--provider", default=None, help="anthropic|openai|mock")
    run.add_argument("--llm-model", default=None, help="Provider model name override")
    run.add_argument("--max-steps", type=int, default=10)
    run.add_argument(
        "--force-max-steps",
        action="store_true",
        help=(
            "Refuse early finish and nudge when the LLM returns no tools, "
            "so the loop keeps going until --max-steps"
        ),
    )
    run.add_argument("--verbose", action="store_true", help="Print LLM/tool trace as the loop runs")
    run.set_defaults(func=cmd_run)

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
