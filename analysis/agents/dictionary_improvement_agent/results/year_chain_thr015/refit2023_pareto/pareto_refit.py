#!/usr/bin/env python3
"""Pareto place-and-refine of dict2023 on the 2023 20-hour branch.

Each iteration places the current dictionary on the 20 train hours. Motifs
with at least 3 placements are then rebuilt one at a time, highest train
coverage first. A rebuild is kept only when that motif's train coverage or
median gap improves significantly, and the other score drops by at most a
small amount.

Significant improvement: coverage +0.005, or median gap +0.020.
Allowed degradation: coverage -0.002, or median gap -0.010.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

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

N_ADAPT = 10
COV_GAIN = 0.005
COV_LOSS = 0.002
GAP_GAIN = 0.020
GAP_LOSS = 0.010
BLOCKS = ROOT / "blocks" / "arm20_2023.json"
OUT = HERE / "atoms" / "2023"
RESULT = HERE / "result.json"


def load_hours(hours: list[dict], role: str):
    wins = []
    for i, h in enumerate(hours):
        adapt.WAV = Path(h["wav"])
        wins.extend(adapt.load_hour({"start_sec": h["start_sec"]}, f"{role}{i:02d}"))
    wins.sort(key=lambda w: w.window_id)
    return wins


def by_id(ev: dict) -> dict[int, dict]:
    return {r["motif_id"]: r for r in ev["per_motif"]}


def gap_delta(old, new):
    if old is None and new is None:
        return 0.0
    if old is None:
        return None
    if new is None:
        return float("-inf")
    return float(new) - float(old)


def accept(before: dict, after: dict) -> tuple[bool, str]:
    dc = float(after["coverage"]) - float(before["coverage"])
    dg = gap_delta(before["median_gap"], after["median_gap"])
    cov_sig = dc >= COV_GAIN
    gap_sig = dg is not None and dg >= GAP_GAIN
    cov_ok = dc >= -COV_LOSS
    gap_ok = dg is None or dg >= -GAP_LOSS
    if (cov_sig or gap_sig) and cov_ok and gap_ok:
        reasons = []
        if cov_sig:
            reasons.append(f"coverage {dc:+.4f}")
        if gap_sig:
            reasons.append(f"gap {dg:+.4f}")
        return True, ", ".join(reasons)
    why = []
    if not cov_sig and not gap_sig:
        why.append("no significant gain")
    if not cov_ok:
        why.append(f"coverage {dc:+.4f}")
    if not gap_ok:
        why.append("gap lost" if dg == float("-inf") else f"gap {dg:+.4f}")
    return False, "; ".join(why)


def restore(dst, src) -> None:
    dst.data = np.array(src.data, dtype=np.float64, copy=True)
    dst.mean = None if src.mean is None else np.array(src.mean, dtype=np.float64, copy=True)


def snapshot(motifs) -> dict:
    return {m.motif_id: adapt.copy_motif(m) for m in motifs}


def main() -> None:
    blocks = json.loads(BLOCKS.read_text())
    print("loading 20+20 hours", flush=True)
    train = load_hours(blocks["train"], "train")
    test = load_hours(blocks["test"], "test")
    train.sort(key=lambda w: (w.start_sample, w.window_id))
    print("building background", flush=True)
    bg = adapt.build_length_stats_motifs(
        train, w_min=adapt.KNOBS["w_min"], w_max=adapt.KNOBS["w_max"],
        n_components=adapt.KNOBS["n_components"], n_min=adapt.KNOBS["n_min"],
        normalize_patches=True, stride=adapt.BG_STRIDE, max_patches=adapt.KNOBS["bg_max_patches"],
        rng=np.random.default_rng(0), per_width=True,
    )
    motifs, _ = load_dictionary(ANALYSIS / "dictionaries" / "dict2023")
    work = [adapt.copy_motif(m) for m in motifs if not m.is_length_stats]
    incoming = snapshot(work)
    tr, te = adapt.Scorer(train), adapt.Scorer(test)
    specs = {w.window_id: w.data for w in train}

    before = {"train": tr.evaluate([*bg, *work]), "test": te.evaluate([*bg, *work])}
    print(
        f"as-is: train {before['train']['coverage']:.4f} test {before['test']['coverage']:.4f}",
        flush=True,
    )

    history = []
    current = before["train"]
    for it in range(1, N_ADAPT + 1):
        placements, _ = tr.place([*bg, *work])
        counts: dict[int, int] = {}
        for p in placements:
            counts[p.motif_id] = counts.get(p.motif_id, 0) + 1
        order = sorted(
            [m for m in work if counts.get(m.motif_id, 0) >= adapt.KNOBS["n_min"]],
            key=lambda m: (-by_id(current)[m.motif_id]["coverage"], m.motif_id),
        )
        decisions = []
        accepted = 0
        dirty = False
        for motif in order:
            if dirty:
                placements, _ = tr.place([*bg, *work])
                counts = {}
                for p in placements:
                    counts[p.motif_id] = counts.get(p.motif_id, 0) + 1
                dirty = False
            if counts.get(motif.motif_id, 0) < adapt.KNOBS["n_min"]:
                decisions.append({
                    "motif_id": motif.motif_id,
                    "accepted": False,
                    "reason": "fewer than 3 placements after earlier accepts",
                    "coverage_before": by_id(current)[motif.motif_id]["coverage"],
                    "coverage_after": by_id(current)[motif.motif_id]["coverage"],
                    "gap_before": by_id(current)[motif.motif_id]["median_gap"],
                    "gap_after": by_id(current)[motif.motif_id]["median_gap"],
                    "train_coverage_if_kept": current["coverage"],
                })
                print(f"  iter {it} motif {motif.motif_id}: skip (fewer than 3 placements)", flush=True)
                continue
            old = adapt.copy_motif(motif)
            adapt._rebuild(
                [motif],
                [p for p in placements if p.motif_id == motif.motif_id],
                specs, adapt.KNOBS["n_components"], normalize_patches=True,
            )
            trial = tr.evaluate([*bg, *work])
            ok, reason = accept(by_id(current)[motif.motif_id], by_id(trial)[motif.motif_id])
            row = {
                "motif_id": motif.motif_id,
                "accepted": ok,
                "reason": reason,
                "coverage_before": by_id(current)[motif.motif_id]["coverage"],
                "coverage_after": by_id(trial)[motif.motif_id]["coverage"],
                "gap_before": by_id(current)[motif.motif_id]["median_gap"],
                "gap_after": by_id(trial)[motif.motif_id]["median_gap"],
                "train_coverage_if_kept": trial["coverage"],
            }
            if ok:
                current = trial
                accepted += 1
                dirty = True
            else:
                restore(motif, old)
            decisions.append(row)
            print(
                f"  iter {it} motif {motif.motif_id}: "
                f"{'keep' if ok else 'reject'} ({reason}); "
                f"train {current['coverage']:.4f}",
                flush=True,
            )
        history.append({
            "iter": it,
            "n_candidates": len(order),
            "n_accepted": accepted,
            "train_coverage": current["coverage"],
            "decisions": decisions,
        })
        print(
            f"iter {it}: accepted {accepted}/{len(order)} train cov {current['coverage']:.4f}",
            flush=True,
        )
        if accepted == 0:
            break

    after = {"train": tr.evaluate([*bg, *work]), "test": te.evaluate([*bg, *work])}
    print(
        f"after: train {after['train']['coverage']:.4f} test {after['test']['coverage']:.4f}",
        flush=True,
    )
    adapt.save_dictionary(
        work, OUT, {"name": "thr015_arm20_2023_pareto", "blocks": blocks},
    )
    rows = []
    btr, atr = by_id(before["train"]), by_id(after["train"])
    bte, ate = by_id(before["test"]), by_id(after["test"])
    for m in work:
        src = incoming[m.motif_id]
        rows.append({
            "motif_id": m.motif_id,
            "width": m.width,
            "mean_cos_vs_incoming": adapt.mean_cos(src, m),
            "train_coverage_before": btr[m.motif_id]["coverage"],
            "train_coverage_after": atr[m.motif_id]["coverage"],
            "train_gap_before": btr[m.motif_id]["median_gap"],
            "train_gap_after": atr[m.motif_id]["median_gap"],
            "test_coverage_before": bte[m.motif_id]["coverage"],
            "test_coverage_after": ate[m.motif_id]["coverage"],
            "test_gap_before": bte[m.motif_id]["median_gap"],
            "test_gap_after": ate[m.motif_id]["median_gap"],
            "test_placements_before": bte[m.motif_id]["n_placements"],
            "test_placements_after": ate[m.motif_id]["n_placements"],
        })
    rec = {
        "year": 2023,
        "arm": 20,
        "rule": {
            "coverage_gain": COV_GAIN,
            "coverage_loss": COV_LOSS,
            "gap_gain": GAP_GAIN,
            "gap_loss": GAP_LOSS,
        },
        "coverage_before": {s: before[s]["coverage"] for s in ("train", "test")},
        "coverage_after": {s: after[s]["coverage"] for s in ("train", "test")},
        "median_gap_before": {s: before[s]["median_gap"] for s in ("train", "test")},
        "median_gap_after": {s: after[s]["median_gap"] for s in ("train", "test")},
        "history": history,
        "per_atom": rows,
    }
    RESULT.write_text(json.dumps(rec, indent=2) + "\n")
    print(f"wrote {RESULT}", flush=True)


if __name__ == "__main__":
    main()
