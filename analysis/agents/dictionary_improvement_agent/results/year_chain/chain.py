#!/usr/bin/env python3
"""Adapt the dictionary backward through the seasons: 2022 → 2021 → 2020 → 2018 → 2017.

Each year: take the previous year's adapted atoms, evaluate them as-is on the
year's 10 h range (5 h train + 5 h test, alternating), then 10 place-and-refine
iterations on the train hours — the same procedure as ``dict2022_adapt``.

Ranges are the 10 consecutive hours with the highest minimum hourly mean
minute-energy ``average_ratio`` in that calendar year (all chosen ranges have
every hour ≥ 0.2). 2019 has no such range, so the chain skips it.

Outputs (this directory):
  chain.json     per-year coverage before/after + per-atom drift
  SUMMARY.md     the report
  atoms/<year>/  adapted atoms after each year
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ANALYSIS = HERE.parents[3]
REPO = ANALYSIS.parent
sys.path.insert(0, str(REPO))

_spec = importlib.util.spec_from_file_location(
    "adapt", ANALYSIS / "agents/dictionary_improvement_agent/results/dict2022_adapt/build_and_score.py"
)
adapt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(adapt)

from analysis.dictionary_learning_limited_overlap.learn import Motif  # noqa: E402
from analysis.dictionary_learning_limited_overlap.scan.year import load_dictionary  # noqa: E402

ADAPT2022 = ANALYSIS / "agents/dictionary_improvement_agent/results/dict2022_adapt/dictionary"
N_ADAPT = 10

# (year, wav, file start UTC, range start minute). Each range: every hour ≥ 0.2.
YEARS = [
    (2021, "/mnt/sdb/SiteH/SOCAL_H_70/SOCAL_H_70_disk03_df20/SOCAL_H_70_210312_012614_df20.x.wav",
     "2021-03-12 01:26:14", 90),
    (2020, "/mnt/sdb/SiteH/SOCAL_H_70/SOCAL_H_70_disk01_df20/SOCAL_H_70_201220_004959_df20.x.wav",
     "2020-12-20 00:49:59", 30),
    (2018, "/mnt/sdb/SiteH/SOCAL_H_64/SOCAL_H_64_disk03_df20/SOCAL_H_64_180526_231730_df20.x.wav",
     "2018-05-26 23:17:30", 690),
    (2017, "/mnt/sdb/SiteH/SOCAL_H_61/SOCAL_H_61_disk01_df20/SOCAL_H_61_170407_175845_df20.x.wav",
     "2017-04-07 17:58:45", 690),
]


def run_year(year: int, wav: str, file_start: str, start_min: int, atoms: list[Motif]) -> dict:
    adapt.WAV = Path(wav)
    adapt.FILE_START = datetime.strptime(file_start, "%Y-%m-%d %H:%M:%S")
    adapt.ENERGY_CSV = Path("/home/yfreund/whale_processing/12TB_results") / f"{Path(wav).name}.minute_energy.csv"
    adapt.RANGE_START_SEC = start_min * 60
    blks = adapt.blocks()
    assert min(b["mean_energy"] for b in blks) >= 0.2, "range below energy threshold"

    train, test = [], []
    for i, bk in enumerate(blks):
        print(f"  load {bk['role']} {bk['utc_start']} energy {bk['mean_energy']:.3f}", flush=True)
        (train if bk["role"] == "train" else test).extend(adapt.load_hour(bk, f"{bk['role']}{i}"))
    train.sort(key=lambda w: (w.start_sample, w.window_id))

    bg = adapt.build_length_stats_motifs(
        train, w_min=adapt.KNOBS["w_min"], w_max=adapt.KNOBS["w_max"],
        n_components=adapt.KNOBS["n_components"], n_min=adapt.KNOBS["n_min"],
        normalize_patches=True, stride=adapt.BG_STRIDE, max_patches=adapt.KNOBS["bg_max_patches"],
        rng=np.random.default_rng(0), per_width=True,
    )
    tr, te = adapt.Scorer(train), adapt.Scorer(test)
    before = {"train": tr.evaluate([*bg, *atoms]), "test": te.evaluate([*bg, *atoms])}
    print(f"  {year} as-is: train {before['train']['coverage']:.4f} test {before['test']['coverage']:.4f}", flush=True)

    work = [adapt.copy_motif(m) for m in atoms]
    specs = {w.window_id: w.data for w in train}
    history = []
    for it in range(1, N_ADAPT + 1):
        placements, _ = tr.place([*bg, *work])
        counts: dict[int, int] = {}
        for p in placements:
            counts[p.motif_id] = counts.get(p.motif_id, 0) + 1
        refit = [m for m in work if counts.get(m.motif_id, 0) >= adapt.KNOBS["n_min"]]
        adapt._rebuild(
            refit, [p for p in placements if counts[p.motif_id] >= adapt.KNOBS["n_min"]],
            specs, adapt.KNOBS["n_components"], normalize_patches=True,
        )
        ev = tr.evaluate([*bg, *work])
        history.append({"iter": it, "train_coverage": ev["coverage"], "n_refit": len(refit)})
        print(f"  iter {it}: train cov {ev['coverage']:.4f} (refit {len(refit)})", flush=True)
    after = {"train": tr.evaluate([*bg, *work]), "test": te.evaluate([*bg, *work])}

    incoming = {m.motif_id: m for m in atoms}
    rows = []
    for m in work:
        src = incoming[m.motif_id]
        def cov(sc, mid):
            return next(r["coverage"] for r in sc["per_motif"] if r["motif_id"] == mid)
        rows.append({
            "motif_id": m.motif_id, "width": m.width,
            "mean_cos_vs_incoming": adapt.mean_cos(src, m), "subspace_vs_incoming": adapt.subspace(src, m),
            "train_before": cov(before["train"], m.motif_id), "train_after": cov(after["train"], m.motif_id),
            "test_before": cov(before["test"], m.motif_id), "test_after": cov(after["test"], m.motif_id),
        })
    out_dir = HERE / "atoms" / str(year)
    adapt.save_dictionary(work, out_dir, {"name": f"adapted_{year}", "from_year_chain": True, "blocks": blks})
    return {
        "year": year, "wav": wav, "file_start_utc": file_start, "start_min": start_min, "blocks": blks,
        "coverage_before": {s: before[s]["coverage"] for s in ("train", "test")},
        "coverage_after": {s: after[s]["coverage"] for s in ("train", "test")},
        "history": history, "per_atom": rows,
    }, work


def f3(x) -> str:
    return f"{x:.3f}"


def write_summary(results: list[dict]) -> None:
    L = [
        "# Backward adaptation chain: 2022 → 2021 → 2020 → 2018 → 2017",
        "",
        "Each year starts from the previous year's adapted atoms (2022 = the dict2023 atoms after the "
        "10 place-and-refine iterations of `dict2022_adapt`) and repeats that procedure: evaluate as-is "
        "on the year's 10 h range, then 10 place-and-refine iterations on its 5 train hours.",
        "",
        "Ranges are the 10 consecutive hours with the highest minimum hourly mean minute-energy "
        "`average_ratio` in that calendar year; every hour is ≥ 0.2. **2019 is skipped**: no 10 h range "
        "in 2019 clears 0.2 (peak energetic month is January, 14% of hours ≥ 0.2). 2016 never reaches "
        "the threshold either, so 2017 is the end of the chain.",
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
    ids = [row["motif_id"] for row in results[0]["per_atom"]]
    by = [{row["motif_id"]: row for row in r["per_atom"]} for r in results]
    for mid in ids:
        cells = []
        for tab in by:
            row = tab[mid]
            cells.append(f"{row['mean_cos_vs_incoming']:.3f} ({row['test_before']:.3f}→{row['test_after']:.3f})")
        L.append(f"| {mid} | {by[0][mid]['width']} | " + " | ".join(cells) + " |")
    L += [
        "",
        "Adapted atoms per year: `atoms/<year>/`. Full numbers: `chain.json`.",
        "",
    ]
    (HERE / "SUMMARY.md").write_text("\n".join(L) + "\n")


def main() -> None:
    motifs, _ = load_dictionary(ADAPT2022)
    atoms = [adapt.copy_motif(m) for m in motifs if not m.is_length_stats]
    results = []
    for year, wav, file_start, start_min in YEARS:
        print(f"=== {year} ===", flush=True)
        rec, atoms = run_year(year, wav, file_start, start_min, atoms)
        results.append(rec)
        (HERE / "chain.json").write_text(json.dumps(results, indent=2) + "\n")
        write_summary(results)
    print(f"done → {HERE / 'SUMMARY.md'}", flush=True)


if __name__ == "__main__":
    main()
