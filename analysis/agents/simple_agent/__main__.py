"""CLI: python -m analysis.agents.simple_agent ..."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

from .refine import (
    DEFAULT_DICTIONARY,
    copy_dictionary,
    load_dictionary_atoms,
    load_span_windows,
    refine_dictionary,
    save_dictionary_atoms,
)
import pandas as pd

from .report import write_report_bundle
from .sample_hours import SPAN_SEC, sample_train_test_hours, write_hours_csv
from .score import score_dictionary

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
DEFAULT_SPANS_2023 = (
    REPO_ROOT
    / "analysis"
    / "dict_HMM"
    / "improve_scan_dictionary"
    / "selected_2023_spans.csv"
)
SPAN_SEC_2023 = 45 * 60  # standard 2023 eval spans (36 × 75 s windows)


def _default_out() -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return HERE / "results" / f"run_{stamp}"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m analysis.agents.simple_agent",
        description="Refine a 2023 dictionary on 2022 hours and compare on held-out 2022 hours.",
    )
    p.add_argument(
        "--dictionary",
        type=Path,
        default=DEFAULT_DICTIONARY,
        help=f"Input dictionary atoms dir (default: {DEFAULT_DICTIONARY})",
    )
    p.add_argument("--year", type=int, default=2022)
    p.add_argument("--n-train", type=int, default=10)
    p.add_argument("--n-test", type=int, default=10)
    p.add_argument("--refine-iters", type=int, default=2)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--songs-csv", type=Path, default=None)
    p.add_argument(
        "--spans-2023",
        type=Path,
        default=DEFAULT_SPANS_2023,
        help="CSV of 2023 spans for original-dictionary coverage figure",
    )
    p.add_argument("--out", type=Path, default=None, help="Output run directory")
    p.add_argument("--no-normalize", action="store_true", help="Disable per-patch unit normalization")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    out = Path(args.out) if args.out is not None else _default_out()
    out.mkdir(parents=True, exist_ok=True)
    normalize = not args.no_normalize
    dictionary = Path(args.dictionary)

    print(f"Sampling {args.n_train}+{args.n_test} hours from {args.year} (seed={args.seed})...", flush=True)
    train_df, test_df = sample_train_test_hours(
        year=args.year,
        n_train=args.n_train,
        n_test=args.n_test,
        seed=args.seed,
        span_sec=SPAN_SEC,
        songs_csv=args.songs_csv,
    )
    write_hours_csv(train_df, out / "train_hours.csv")
    write_hours_csv(test_df, out / "test_hours.csv")
    print(f"Wrote {out / 'train_hours.csv'} and {out / 'test_hours.csv'}", flush=True)

    original_dir = out / "original"
    refined_dir = out / "refined"
    copy_dictionary(dictionary, original_dir)
    ids, means, comps = load_dictionary_atoms(original_dir)
    print(f"Loaded dictionary: {len(ids)} motifs from {dictionary}", flush=True)

    print("Loading train-hour spectrograms...", flush=True)
    train_windows = load_span_windows(train_df, span_sec=SPAN_SEC)
    print("Loading test-hour spectrograms...", flush=True)
    test_windows = load_span_windows(test_df, span_sec=SPAN_SEC)

    print("Scoring original dictionary on 2023 spans...", flush=True)
    spans_2023 = pd.read_csv(args.spans_2023)
    write_hours_csv(spans_2023, out / "spans_2023.csv")
    windows_2023 = load_span_windows(spans_2023, span_sec=SPAN_SEC_2023, n_windows=SPAN_SEC_2023 // 75)
    score_2023 = score_dictionary(ids, means, comps, windows_2023, normalize=normalize)
    print(f"  original@2023 coverage={score_2023['metrics']['coverage']:.4f}", flush=True)

    print("Scoring original dictionary on 2022 test hours...", flush=True)
    original_score = score_dictionary(
        ids, means, comps, test_windows, normalize=normalize
    )
    print(f"  original@2022 coverage={original_score['metrics']['coverage']:.4f}", flush=True)

    print(f"Refining {args.refine_iters} iterations on train hours...", flush=True)
    ids, new_means, new_comps, history = refine_dictionary(
        ids,
        means,
        comps,
        train_windows,
        n_iters=args.refine_iters,
        normalize=normalize,
        min_placements=10,
    )
    save_dictionary_atoms(refined_dir, ids, new_means, new_comps)

    print("Scoring refined dictionary on test hours...", flush=True)
    refined_score = score_dictionary(
        ids, new_means, new_comps, test_windows, normalize=normalize
    )
    print(f"  refined coverage={refined_score['metrics']['coverage']:.4f}", flush=True)

    # Drop bulky arrays from history for JSON
    slim_history = []
    for rec in history:
        slim = {k: v for k, v in rec.items() if k != "per_span"}
        slim["per_span"] = rec.get("per_span")
        slim_history.append(slim)

    report_path = write_report_bundle(
        out,
        dictionary_path=str(dictionary),
        seed=args.seed,
        year=args.year,
        refine_iters=args.refine_iters,
        train_df=train_df,
        test_df=test_df,
        original_score=original_score,
        refined_score=refined_score,
        refine_history=slim_history,
        score_2023=score_2023,
    )
    print(f"Wrote {report_path}", flush=True)
    print(f"Wrote {out / 'metrics.json'}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
