#!/usr/bin/env python3
"""Year chains from dict2023 with energy threshold 0.15 and randomly chosen hours.

For every year 2018–2026, hours whose mean minute-energy ``average_ratio`` is at
least 0.15 are collected, and two random samples are drawn (seed 0):
20 train + 20 test hours, and 10 train + 10 test hours.

dict2023 is refit on the 2023 hours first. The other years then chain from that
refit dictionary: backward (2022 → 2018) and forward (2024 → 2026). Each year
the incoming dictionary is scored unchanged on that year's train and test hours,
then refit with 10 place-and-refine iterations on the train hours.

Usage:
  experiment.py --arm 20                 original run, chains start from dict2023
  experiment.py --arm 20 --refit-2023    refit 2023 first, then chain from it
"""
from __future__ import annotations

import argparse
import glob
import importlib.util
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE
ANALYSIS = HERE.parents[3]
REPO = ANALYSIS.parent
sys.path.insert(0, str(REPO))

_spec = importlib.util.spec_from_file_location(
    "adapt", ANALYSIS / "agents/dictionary_improvement_agent/results/dict2022_adapt/build_and_score.py"
)
adapt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(adapt)

import pandas as pd  # noqa: E402

from analysis.dict_HMM.find_songs import spectro  # noqa: E402
from analysis.dictionary_learning_limited_overlap.scan.year import load_dictionary  # noqa: E402

ENERGY_DIR = Path("/home/yfreund/whale_processing/12TB_results")
THRESHOLD = 0.15
N_ADAPT = 10
SEED = 0
YEARS = list(range(2018, 2027))
BACKWARD = [y for y in range(2022, 2017, -1)]
FORWARD = [2024, 2025, 2026]
ARMS = (20, 10)
CSV_RE = re.compile(r"^(?P<stem>.+\.x\.wav)\.minute_energy\.csv$")
WAV_TIME_RE = re.compile(r"_(\d{2})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})")


# ------------------------------------------------------------------ hour pool


def wav_index() -> dict[str, str]:
    idx = {}
    for p in glob.glob("/mnt/sd*/SiteH/*/*/*.wav"):
        idx.setdefault(Path(p).name, p)
    return idx


def hour_pool(year: int, wavs: dict[str, str]) -> list[dict]:
    pool = []
    for f in sorted(glob.glob(str(ENERGY_DIR / "SOCAL_H_*minute_energy.csv"))):
        m = CSV_RE.match(Path(f).name)
        if not m or m.group("stem") not in wavs:
            continue
        d = pd.read_csv(f, usecols=["year", "average_ratio"])
        if int(d.year.iloc[0]) != year:
            continue
        a = d.average_ratio.to_numpy()
        n = a.size // 60 * 60
        if n < 60:
            continue
        means = a[:n].reshape(-1, 60).mean(1)
        wav = wavs[m.group("stem")]
        t = WAV_TIME_RE.search(Path(wav).name)
        start = datetime(2000 + int(t.group(1)), *(int(t.group(i)) for i in range(2, 7)))
        for h, e in enumerate(means):
            if e >= THRESHOLD:
                pool.append({
                    "wav": wav, "start_sec": h * 3600, "mean_energy": float(e),
                    "utc_start": (start + timedelta(hours=h)).strftime("%Y-%m-%d %H:%M:%S"),
                })
    return pool


def sample_blocks(year: int, arm: int, wavs: dict[str, str]) -> dict:
    pool = hour_pool(year, wavs)
    need = 2 * arm
    if len(pool) < need:
        raise SystemExit(f"{year}: only {len(pool)} hours pass {THRESHOLD}, need {need}")
    rng = np.random.default_rng([SEED, year, arm])
    pick = rng.choice(len(pool), size=need, replace=False)
    hours = [pool[i] for i in pick]
    return {
        "year": year, "arm": arm, "threshold": THRESHOLD, "pool_hours": len(pool),
        "train": hours[:arm], "test": hours[arm:],
    }


# ------------------------------------------------------------------ one year


def load_hours(hours: list[dict], role: str):
    wins = []
    for i, h in enumerate(hours):
        adapt.WAV = Path(h["wav"])
        wins.extend(adapt.load_hour(
            {"start_sec": h["start_sec"]}, f"{role}{i:02d}"
        ))
    wins.sort(key=lambda w: (w.window_id))
    return wins


def run_year(year: int, arm: int, blocks: dict, atoms) -> tuple[dict, list]:
    print(f"=== {year} arm {arm}: loading {arm}+{arm} hours ===", flush=True)
    train = load_hours(blocks["train"], "train")
    test = load_hours(blocks["test"], "test")
    train.sort(key=lambda w: (w.start_sample, w.window_id))
    bg = adapt.build_length_stats_motifs(
        train, w_min=adapt.KNOBS["w_min"], w_max=adapt.KNOBS["w_max"],
        n_components=adapt.KNOBS["n_components"], n_min=adapt.KNOBS["n_min"],
        normalize_patches=True, stride=adapt.BG_STRIDE, max_patches=adapt.KNOBS["bg_max_patches"],
        rng=np.random.default_rng(0), per_width=True,
    )
    tr, te = adapt.Scorer(train), adapt.Scorer(test)
    before = {"train": tr.evaluate([*bg, *atoms]), "test": te.evaluate([*bg, *atoms])}
    print(f"  as-is: train {before['train']['coverage']:.4f} test {before['test']['coverage']:.4f}", flush=True)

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
    print(f"  after: train {after['train']['coverage']:.4f} test {after['test']['coverage']:.4f}", flush=True)

    incoming = {m.motif_id: m for m in atoms}
    rows = []
    for m in work:
        src = incoming[m.motif_id]
        def cov(sc, mid):
            return next(r["coverage"] for r in sc["per_motif"] if r["motif_id"] == mid)
        rows.append({
            "motif_id": m.motif_id, "width": m.width,
            "mean_cos_vs_incoming": adapt.mean_cos(src, m),
            "subspace_vs_incoming": adapt.subspace(src, m),
            "test_before": cov(before["test"], m.motif_id), "test_after": cov(after["test"], m.motif_id),
        })
    adapt.save_dictionary(work, OUT / f"arm{arm}" / "atoms" / str(year),
                          {"name": f"thr015_arm{arm}_{year}", "blocks": blocks})
    rec = {
        "year": year, "arm": arm,
        "coverage_before": {s: before[s]["coverage"] for s in ("train", "test")},
        "coverage_after": {s: after[s]["coverage"] for s in ("train", "test")},
        "history": history, "per_atom": rows,
    }
    return rec, work


def run_arm(arm: int, refit_2023: bool = False) -> None:
    out = OUT / f"arm{arm}"
    out.mkdir(parents=True, exist_ok=True)
    wavs = wav_index()
    blocks_dir = HERE / "blocks"
    blocks_dir.mkdir(exist_ok=True)
    blocks = {}
    for y in YEARS:
        p = blocks_dir / f"arm{arm}_{y}.json"
        if p.is_file():
            blocks[y] = json.loads(p.read_text())
        else:
            blocks[y] = sample_blocks(y, arm, wavs)
            p.write_text(json.dumps(blocks[y], indent=2) + "\n")

    motifs, _ = load_dictionary(ANALYSIS / "dictionaries" / "dict2023")
    base = [adapt.copy_motif(m) for m in motifs if not m.is_length_stats]
    results = []
    chain_path = out / "chain.json"
    done = {r["year"]: r for r in json.loads(chain_path.read_text())} if chain_path.is_file() else {}

    if refit_2023:
        if 2023 in done and (out / "atoms" / "2023" / "summary.json").is_file():
            saved, _ = load_dictionary(out / "atoms" / "2023")
            base = [adapt.copy_motif(m) for m in saved if not m.is_length_stats]
            results.append(done[2023])
        else:
            rec, base = run_year(2023, arm, blocks[2023], base)
            results.append(rec)
            chain_path.write_text(json.dumps(results, indent=2) + "\n")

    atoms = base
    for y in BACKWARD:
        if y in done and (out / "atoms" / str(y) / "summary.json").is_file():
            saved, _ = load_dictionary(out / "atoms" / str(y))
            atoms = [adapt.copy_motif(m) for m in saved if not m.is_length_stats]
            results.append(done[y])
            continue
        rec, atoms = run_year(y, arm, blocks[y], atoms)
        results.append(rec)
        chain_path.write_text(json.dumps(results, indent=2) + "\n")
    atoms = base
    for y in FORWARD:
        if y in done and (out / "atoms" / str(y) / "summary.json").is_file():
            saved, _ = load_dictionary(out / "atoms" / str(y))
            atoms = [adapt.copy_motif(m) for m in saved if not m.is_length_stats]
            results.append(done[y])
            continue
        rec, atoms = run_year(y, arm, blocks[y], atoms)
        results.append(rec)
        chain_path.write_text(json.dumps(results, indent=2) + "\n")
    print(f"arm {arm} done", flush=True)


def main() -> None:
    global OUT
    p = argparse.ArgumentParser()
    p.add_argument("--arm", type=int, choices=ARMS)
    p.add_argument("--refit-2023", action="store_true")
    args = p.parse_args()
    if args.refit_2023:
        OUT = HERE / "refit2023"
    if args.arm:
        run_arm(args.arm, refit_2023=args.refit_2023)


if __name__ == "__main__":
    main()
