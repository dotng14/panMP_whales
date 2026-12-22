#!/usr/bin/env python3
"""Forward adaptation chain: dict2023 → 2024 → 2025 → 2026.

Same procedure as the backward chain (``year_chain/chain.py``): each year
starts from the previous year's adapted atoms, is evaluated as-is on the
year's 10 h range, then gets 10 place-and-refine iterations on its 5 train
hours. The 2023 starting point is the original dict2023 atoms (trained on
2023-04-26), not the 2022-adapted ones.

Ranges are the 10 consecutive hours with the highest minimum hourly mean
minute-energy ``average_ratio`` in that calendar year (every hour ≥ 0.2).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ANALYSIS = HERE.parents[3]
REPO = ANALYSIS.parent
sys.path.insert(0, str(REPO))

_spec = importlib.util.spec_from_file_location(
    "chain", ANALYSIS / "agents/dictionary_improvement_agent/results/year_chain/chain.py"
)
chain = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(chain)

from analysis.dictionary_learning_limited_overlap.scan.year import load_dictionary  # noqa: E402

DICT2023 = ANALYSIS / "dictionaries" / "dict2023"

YEARS = [
    (2024, "/mnt/sdb/SiteH/SOCAL_H_77/SOCAL_H_77_disk04_df20/SOCAL_H_77_240217_150615_df20.x.wav",
     "2024-02-17 15:06:15", 570),
    (2025, "/mnt/sdb/SiteH/SOCAL_H_79/SOCAL_H_79_disk03_df20/SOCAL_H_79_250125_194315_df20.x.wav",
     "2025-01-25 19:43:15", 180),
    (2026, "/mnt/sdb/SiteH/SOCAL_H_81/SOCAL_H_81_disk04_df20/SOCAL_H_81_260323_115852_df20.x.wav",
     "2026-03-23 11:58:52", 270),
]


def write_summary(results: list[dict]) -> None:
    L = [
        "# Forward adaptation chain: dict2023 → 2024 → 2025 → 2026",
        "",
        "Each year starts from the previous year's adapted atoms (2024 starts from the original "
        "dict2023 atoms) and repeats the `dict2022_adapt` procedure: evaluate as-is on the year's "
        "10 h range, then 10 place-and-refine iterations on its 5 train hours.",
        "",
        "Ranges are the 10 consecutive hours with the highest minimum hourly mean minute-energy "
        "`average_ratio` in that calendar year; every hour is ≥ 0.2.",
        "",
        "## Coverage",
        "",
        "| year | range (UTC) | min hourly energy | train before → after | test before → after |",
        "| ---: | --- | ---: | --- | --- |",
    ]
    for r in results:
        L.append(
            f"| {r['year']} | {r['blocks'][0]['utc_start']} → {r['blocks'][-1]['utc_start'][:13]}h | "
            f"{min(b['mean_energy'] for b in r['blocks']):.3f} | "
            f"{r['coverage_before']['train']:.4f} → **{r['coverage_after']['train']:.4f}** | "
            f"{r['coverage_before']['test']:.4f} → **{r['coverage_after']['test']:.4f}** |"
        )
    L += [
        "",
        "\"Before\" = previous year's atoms unchanged; \"after\" = 10 refit iterations on this year's "
        "train hours. Test hours alternate with train hours inside the range.",
        "",
        "## Per-atom drift (mean-template cosine vs the incoming atom)",
        "",
        "Cosine 1.000 means the atom was not refit (fewer than `n_min=3` placements).",
        "",
        "| atom | width | " + " | ".join(f"{r['year']} cos (test cov before→after)" for r in results) + " |",
        "| ---: | ---: | " + " | ".join("---" for _ in results) + " |",
    ]
    by = [{row["motif_id"]: row for row in r["per_atom"]} for r in results]
    for mid in [row["motif_id"] for row in results[0]["per_atom"]]:
        cells = [
            f"{tab[mid]['mean_cos_vs_incoming']:.3f} ({tab[mid]['test_before']:.3f}→{tab[mid]['test_after']:.3f})"
            for tab in by
        ]
        L.append(f"| {mid} | {by[0][mid]['width']} | " + " | ".join(cells) + " |")
    L += ["", "Adapted atoms per year: `atoms/<year>/`. Full numbers: `chain.json`.", ""]
    (HERE / "SUMMARY.md").write_text("\n".join(L) + "\n")


def main() -> None:
    # chain.run_year saves atoms under chain.HERE; point it at this directory.
    chain.HERE = HERE
    motifs, _ = load_dictionary(DICT2023)
    atoms = [chain.adapt.copy_motif(m) for m in motifs if not m.is_length_stats]
    results = []
    for year, wav, file_start, start_min in YEARS:
        print(f"=== {year} ===", flush=True)
        rec, atoms = chain.run_year(year, wav, file_start, start_min, atoms)
        results.append(rec)
        (HERE / "chain.json").write_text(json.dumps(results, indent=2) + "\n")
        write_summary(results)
    print(f"done → {HERE / 'SUMMARY.md'}", flush=True)


if __name__ == "__main__":
    main()
