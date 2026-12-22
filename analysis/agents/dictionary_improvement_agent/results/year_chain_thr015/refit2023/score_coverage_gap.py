#!/usr/bin/env python3
"""Score each year's refit dictionary on that year's 20 test hours.

Writes coverage and median gap for every learned motif. Gap is the winner's
score minus the best other atom within ±3 columns.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ANALYSIS = HERE.parents[4]
REPO = ANALYSIS.parent
sys.path.insert(0, str(REPO))

_spec = importlib.util.spec_from_file_location(
    "adapt", ANALYSIS / "agents/dictionary_improvement_agent/results/dict2022_adapt/build_and_score.py"
)
adapt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(adapt)

from analysis.dictionary_learning_limited_overlap.scan.year import load_dictionary  # noqa: E402

YEARS = list(range(2018, 2027))
OUT = HERE / "coverage_gap.json"


def load_hours(hours: list[dict], role: str):
    wins = []
    for i, h in enumerate(hours):
        adapt.WAV = Path(h["wav"])
        wins.extend(adapt.load_hour({"start_sec": h["start_sec"]}, f"{role}{i:02d}"))
    wins.sort(key=lambda w: w.window_id)
    return wins


def score_year(year: int) -> dict:
    blocks = json.loads((ROOT / "blocks" / f"arm20_{year}.json").read_text())
    print(f"=== {year}: loading 20+20 hours ===", flush=True)
    train = load_hours(blocks["train"], "train")
    test = load_hours(blocks["test"], "test")
    train.sort(key=lambda w: (w.start_sample, w.window_id))
    print(f"  background", flush=True)
    bg = adapt.build_length_stats_motifs(
        train, w_min=adapt.KNOBS["w_min"], w_max=adapt.KNOBS["w_max"],
        n_components=adapt.KNOBS["n_components"], n_min=adapt.KNOBS["n_min"],
        normalize_patches=True, stride=adapt.BG_STRIDE, max_patches=adapt.KNOBS["bg_max_patches"],
        rng=np_rng(), per_width=True,
    )
    motifs, _ = load_dictionary(HERE / "arm20" / "atoms" / str(year))
    atoms = [m for m in motifs if not m.is_length_stats]
    ev = adapt.Scorer(test).evaluate([*bg, *atoms])
    print(f"  test coverage {ev['coverage']:.4f}  median gap {ev['median_gap']}", flush=True)
    return {
        "year": year,
        "test_coverage": ev["coverage"],
        "median_gap": ev["median_gap"],
        "median_diversity_gap": ev["median_diversity_gap"],
        "per_motif": [
            {
                "motif_id": r["motif_id"],
                "width": r["width"],
                "n_placements": r["n_placements"],
                "coverage": r["coverage"],
                "median_gap": r["median_gap"],
                "median_diversity_gap": r["median_diversity_gap"],
            }
            for r in ev["per_motif"]
        ],
    }


def np_rng():
    import numpy as np
    return np.random.default_rng(0)


def main() -> None:
    done = {}
    if OUT.is_file():
        done = {r["year"]: r for r in json.loads(OUT.read_text())}
    rows = []
    for year in YEARS:
        if year in done:
            print(f"=== {year}: already scored ===", flush=True)
            rows.append(done[year])
            continue
        rows.append(score_year(year))
        OUT.write_text(json.dumps(rows, indent=2) + "\n")
    print(f"wrote {OUT}", flush=True)


if __name__ == "__main__":
    main()
