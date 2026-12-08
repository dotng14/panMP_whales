"""CLI: python -m analysis.agents {run,seed,score,status}."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from analysis.agents.core.data_selector import select_train_test
from analysis.agents.core.llm import make_llm_adapter
from analysis.agents.core.loop import AgentLoop
from analysis.agents.core.registry import ModelRegistry
from analysis.agents.core.scorer import MOTIF_DICTIONARY_SPECS, THEME_HMM_SPECS
from analysis.agents.core.tools import REPO_ROOT
from analysis.agents.models.motif_dictionary import (
    build_motif_tools,
    load_motif_dictionary,
    score_motif_dictionary,
    seed_motif_dictionary_from_dir,
    write_synthetic_seed_dictionary,
)
from analysis.agents.models.theme_hmm import (
    build_theme_hmm_tools,
    load_theme_hmm,
    score_theme_hmm,
)


def _default_store() -> Path:
    return REPO_ROOT / "analysis" / "agents" / "store"


def _add_shared(p: argparse.ArgumentParser) -> None:
    p.add_argument("--store", type=Path, default=_default_store(), help="Model registry root")
    p.add_argument("--model", choices=["motif_dictionary", "theme_hmm"], default="motif_dictionary")
    p.add_argument("--season", default="2023", help="Mating-season year label (alias of --year)")
    p.add_argument("--year", default=None, help="Mating-season year (overrides --season when set)")


def _season(args: argparse.Namespace) -> str:
    return str(args.year if getattr(args, "year", None) is not None else args.season)


def _select_split(args: argparse.Namespace):
    season = _season(args)
    n_train = getattr(args, "n_train", None)
    n_test = getattr(args, "n_test", None)
    energy_threshold = float(getattr(args, "energy_threshold", 0.15))
    if n_train is not None or n_test is not None:
        return select_train_test(
            year=season,
            n_train=int(n_train or 0),
            n_test=int(n_test or 0),
            energy_threshold=energy_threshold,
            seed=args.seed,
            spans_csv=getattr(args, "spans_csv", None),
            energy_csv=getattr(args, "energy_csv", None),
        )
    return select_train_test(
        year=season,
        sample_size=args.sample_size,
        energy_threshold=energy_threshold,
        seed=args.seed,
        spans_csv=getattr(args, "spans_csv", None),
        energy_csv=getattr(args, "energy_csv", None),
    )


def cmd_seed(args: argparse.Namespace) -> int:
    store = ModelRegistry(args.store)
    season = _season(args)
    if args.model == "motif_dictionary":
        if args.source:
            staging = args.store / "_seed_staging" / args.model / season
            model = seed_motif_dictionary_from_dir(args.source, staging, season=season)
        else:
            # Synthetic seed with atoms_final-compatible shapes (736×13, 5 comps).
            staging = args.store / "_seed_staging" / args.model / season
            model = write_synthetic_seed_dictionary(staging, season=season)
        split = _select_split(args)
        score = score_motif_dictionary(model, split)
        entry = store.export(
            model_type="motif_dictionary",
            season=season,
            source_model_dir=model.path,
            scorecard=score,
            rationale="seed",
        )
        print(json.dumps(entry.to_dict(), indent=2))
        return 0

    # theme_hmm skeleton seed
    staging = args.store / "_seed_staging" / args.model / season
    staging.mkdir(parents=True, exist_ok=True)
    (staging / "meta.json").write_text(json.dumps({"n_themes": 4}, indent=2) + "\n", encoding="utf-8")
    (staging / "agent_metrics.json").write_text(
        json.dumps(
            {
                "metrics": {
                    "median_fit": 0.0,
                    "median_stability": 0.0,
                    "median_gap": 0.0,
                    "boundary_drop": 0.0,
                }
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    split = _select_split(args)
    model = load_theme_hmm(staging, season, 0)
    score = score_theme_hmm(model, split)
    entry = store.export(
        model_type="theme_hmm",
        season=season,
        source_model_dir=model.path,
        scorecard=score,
        rationale="seed",
    )
    print(json.dumps(entry.to_dict(), indent=2))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    store = ModelRegistry(args.store)
    season = _season(args)
    versions = store.list_versions(args.model, season)
    current = store.read_current(args.model, season)
    print(
        json.dumps(
            {
                "store": str(args.store),
                "model": args.model,
                "season": season,
                "versions": versions,
                "current": current,
            },
            indent=2,
        )
    )
    return 0


def cmd_score(args: argparse.Namespace) -> int:
    store = ModelRegistry(args.store)
    season = _season(args)
    entry = store.get_entry(args.model, season, args.version)
    if entry is None:
        print("No model found", file=sys.stderr)
        return 1
    split = _select_split(args)
    if args.model == "motif_dictionary":
        model = load_motif_dictionary(entry.path, season, entry.version)
        score = score_motif_dictionary(model, split)
    else:
        model = load_theme_hmm(entry.path, season, entry.version)
        score = score_theme_hmm(model, split)
    print(json.dumps(score.to_dict(), indent=2))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    store = ModelRegistry(args.store)
    season = _season(args)
    if store.get_entry(args.model, season) is None:
        print(
            f"No seeded model for {args.model}/{season}. Run: "
            f"python -m analysis.agents.generic_agent seed --model {args.model} --season {season}",
            file=sys.stderr,
        )
        return 2

    if args.model == "motif_dictionary":
        tools = build_motif_tools()
        specs = MOTIF_DICTIONARY_SPECS
        score_fn = score_motif_dictionary
        load_fn = load_motif_dictionary
    else:
        tools = build_theme_hmm_tools()
        specs = THEME_HMM_SPECS
        score_fn = score_theme_hmm
        load_fn = load_theme_hmm

    llm = make_llm_adapter(provider=args.provider, model=args.llm_model)
    provider_style = "openai" if (args.provider or "").lower() == "openai" else "anthropic"
    audit = args.store / "runs" / args.model / season / "runs.jsonl"
    work = args.store / "work" / args.model / season
    loop = AgentLoop(
        llm=llm,
        registry=store,
        tools=tools,
        metric_specs=specs,
        score_fn=score_fn,
        load_model=load_fn,
        model_type=args.model,
        season=season,
        sample_size=args.sample_size,
        n_train=getattr(args, "n_train", None),
        n_test=getattr(args, "n_test", None),
        energy_threshold=float(getattr(args, "energy_threshold", 0.15)),
        seed=args.seed,
        spans_csv=args.spans_csv,
        energy_csv=getattr(args, "energy_csv", None),
        audit_path=audit,
        work_dir=work,
        provider_style=provider_style,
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


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m analysis.agents")
    sub = p.add_subparsers(dest="cmd", required=True)

    def _add_data(p: argparse.ArgumentParser) -> None:
        p.add_argument("--sample-size", type=int, default=10)
        p.add_argument("--n-train", type=int, default=None)
        p.add_argument("--n-test", type=int, default=None)
        p.add_argument("--energy-threshold", type=float, default=0.15)
        p.add_argument("--seed", type=int, default=0)
        p.add_argument("--spans-csv", type=Path, default=None)
        p.add_argument("--energy-csv", type=Path, default=None)

    seed = sub.add_parser("seed", help="Seed the repository with an initial SModel")
    _add_shared(seed)
    _add_data(seed)
    seed.add_argument("--source", type=Path, default=None, help="Existing dictionary/HMM directory to copy")
    seed.set_defaults(func=cmd_seed)

    status = sub.add_parser("status", help="Show repository versions / current pointer")
    _add_shared(status)
    status.set_defaults(func=cmd_status)

    score = sub.add_parser("score", help="Score a repository model on a train/test split")
    _add_shared(score)
    _add_data(score)
    score.add_argument("--version", type=int, default=None)
    score.set_defaults(func=cmd_score)

    run = sub.add_parser("run", help="Run the LLM agent loop")
    _add_shared(run)
    _add_data(run)
    run.add_argument("--provider", default=None, help="anthropic|openai|mock (default: AGENT_PROVIDER or anthropic)")
    run.add_argument("--llm-model", default=None, help="Provider model name override")
    run.add_argument("--max-steps", type=int, default=10)
    run.set_defaults(func=cmd_run)

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
