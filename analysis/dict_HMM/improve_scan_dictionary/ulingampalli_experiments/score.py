"""Score a dictionary on a (held-out) synthetic GPL folder: harness metrics + ground truth.

Runs `python -m analysis.dict_learning matching-pursuit` on GPL_DIR with DICT, then computes,
from the placements and from per-atom explained-fraction maps:

  harness metrics (what an agent can see on real data, master_plan.md):
    coverage            fraction of time bins inside some placement
    mean_unexplained    mean (1 - explained fraction) of placements
    median_gap          explained(winner) - best other atom within +-2 columns  (runner-up gap)
    median_specificity  explained at the start / best explained at +-W/2 (same atom)
    effective_atoms     exp(entropy of placement shares)
    mutual_runner_up    atom pairs that are each other's most common runner-up (merge candidates)
  ground truth (synthetic only):
    purity              share of placements whose majority-type label matches the planted type
    types_owned         planted types that are the majority type of at least one atom
    recall              planted copies overlapped >=50% by a placement of an atom owning that type
    false_pos_rate      placements not overlapping any planted copy

Usage: python score.py GPL_DIR DICT_DIR OUT_DIR [--overlap limited] [--name label]
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
MIN_AMP = 1e-6


def load_atoms(dict_dir: Path) -> dict[int, tuple[np.ndarray, np.ndarray | None]]:
    atoms = {}
    for p in sorted((dict_dir / "atoms").glob("template_*.npy")):
        tid = int(p.stem.split("_")[1])
        a = np.load(p).astype(float)
        if a.ndim == 2:
            a = a[None]
        # Saved atoms are not always unit norm (randomized-build writes PCA data scaled by
        # sqrt(variance) in some paths); MP divides by ||T||^2, so normalize to match it.
        if a.shape[0] == 1:
            a = a / np.linalg.norm(a)
        mean_p = dict_dir / "atoms" / f"mean_{p.stem.split('_')[1]}.npy"
        atoms[tid] = (a, np.load(mean_p).astype(float) if mean_p.exists() else None)
    return atoms


def explained_map(x: np.ndarray, comps: np.ndarray) -> np.ndarray:
    """Explained fraction of the patch at every valid start, for orthonormal components (k,F,W)."""
    k, f, w = comps.shape
    n = x.shape[1] - w + 1
    if n <= 0:
        return np.zeros(0)
    win = np.lib.stride_tricks.sliding_window_view(x, w, axis=1)  # (F, n, W)
    energy = np.einsum("fnw,fnw->n", win, win)
    dots = np.einsum("fnw,kfw->kn", win, comps)
    expl = np.sum(dots**2, axis=0)
    # orientation: rank-1 atoms only explain positively correlated patches
    if k == 1:
        expl = np.where(dots[0] > 0, expl, 0.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.where(energy > 1e-12, expl / energy, 0.0)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("gpl", type=Path)
    ap.add_argument("dict", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--overlap", default="limited")
    ap.add_argument("--name", default=None)
    args = ap.parse_args()

    mp_out = args.out / "mp"
    cmd = [sys.executable, "-m", "analysis.dict_learning", "matching-pursuit", "--gpl-dir", str(args.gpl),
           "--dictionary", str(args.dict), "--out", str(mp_out), "--workers", "1", "--overlap", args.overlap]
    r = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"matching-pursuit failed: {r.stderr[-2000:]}")
    matchings = [m for m in json.loads((mp_out / "matchings.json").read_text()) if abs(m["amplitude"]) > MIN_AMP]
    n_zero = len(json.loads((mp_out / "matchings.json").read_text())) - len(matchings)
    mp_sum = json.loads((mp_out / "summary.json").read_text())

    atoms = load_atoms(args.dict)
    windows = {}
    for p in sorted((args.gpl / "spectrogram_npy").glob("spwhiten_*.npy")):
        if p.with_suffix(".json").exists():
            windows[p.stem] = np.load(p).astype(float)
    maps = {(wid, tid): explained_map(x, comps) for wid, x in windows.items() for tid, (comps, _) in atoms.items()}
    widths = {tid: c.shape[2] for tid, (c, _) in atoms.items()}

    truth = json.loads((args.gpl / "truth.json").read_text())
    copies_by_w = defaultdict(list)
    for c in truth["copies"]:
        copies_by_w[c["window_id"]].append(c)

    def planted_type(wid: str, t0: int, w: int) -> str | None:
        best, best_ov = None, 0
        for c in copies_by_w[wid]:
            ov = min(t0 + w, c["column"] + c["width"]) - max(t0, c["column"])
            if ov > best_ov:
                best, best_ov = c["type"], ov
        return best if best_ov >= 0.5 * min(w, 14) else None

    covered = {wid: np.zeros(x.shape[1], bool) for wid, x in windows.items()}
    unexpl, gaps, specs, runner = [], [], [], defaultdict(Counter)
    labels = defaultdict(Counter)
    per_atom = Counter()
    false_pos = 0
    for m in matchings:
        wid, tid, t0 = m["window_id"], m["template_id"], m["t_start"]
        w = widths[tid]
        covered[wid][t0 : t0 + w] = True
        e = maps[(wid, tid)][t0]
        unexpl.append(1 - e)
        best_other, best_id = 0.0, None
        for oid in atoms:
            if oid == tid:
                continue
            mo = maps[(wid, oid)]
            seg = mo[max(0, t0 - 2) : t0 + 3]
            if len(seg) and seg.max() > best_other:
                best_other, best_id = float(seg.max()), oid
        gaps.append(e - best_other)
        if best_id is not None:
            runner[tid][best_id] += 1
        own = maps[(wid, tid)]
        h = max(1, w // 2)
        side = [own[t] for t in (t0 - h, t0 + h) if 0 <= t < len(own)]
        specs.append(e / max(max(side) if side else 0.0, 1e-9))
        lab = planted_type(wid, t0, w)
        labels[tid][lab] += 1
        per_atom[tid] += 1
        false_pos += lab is None

    total_cols = sum(len(c) for c in covered.values())
    owner = {tid: max((k for k in labels[tid] if k), key=lambda k: labels[tid][k], default=None) for tid in atoms}
    pure = sum(labels[tid][owner[tid]] for tid in atoms if owner[tid])
    owned_types = sorted({o for o in owner.values() if o})
    # recall per type
    hit = Counter()
    for m in matchings:
        tid = m["template_id"]
        if owner.get(tid) is None:
            continue
        wid, t0, w = m["window_id"], m["t_start"], widths[tid]
        for c in copies_by_w[wid]:
            ov = min(t0 + w, c["column"] + c["width"]) - max(t0, c["column"])
            if c["type"] == owner[tid] and ov >= 0.5 * c["width"]:
                c.setdefault("_hit", True)
    for c in truth["copies"]:
        hit[c["type"]] += bool(c.get("_hit"))
    n_type = Counter(c["type"] for c in truth["copies"])
    shares = np.array([per_atom[t] for t in atoms if per_atom[t]], float)
    shares = shares / shares.sum() if shares.size else shares
    mutual = []
    top = {t: runner[t].most_common(1)[0][0] for t in runner if runner[t]}
    for a, b in top.items():
        if a < b and top.get(b) == a:
            mutual.append([a, b])

    res = {
        "name": args.name or args.dict.name,
        "n_atoms": len(atoms),
        "n_placements": len(matchings),
        "n_zero_amp_records": n_zero,
        "resid_energy_frac": round(float(mp_sum["energy_after"] / mp_sum["energy_before"]), 4),
        "coverage": round(float(sum(c.sum() for c in covered.values()) / total_cols), 4),
        "mean_unexplained": round(float(np.mean(unexpl)), 4) if unexpl else None,
        "median_gap": round(float(np.median(gaps)), 4) if gaps else None,
        "median_specificity": round(float(np.median(specs)), 3) if specs else None,
        "effective_atoms": round(float(math.exp(-(shares * np.log(shares)).sum())), 2) if shares.size else 0,
        "mutual_runner_up": mutual,
        "truth": {
            "purity": round(pure / max(1, len(matchings) - false_pos), 3),
            "types_owned": owned_types,
            "recall": {k: round(hit[k] / n_type[k], 3) for k in sorted(n_type)},
            "false_pos_rate": round(false_pos / max(1, len(matchings)), 3),
            "atoms": {str(t): {"n": per_atom[t], "owner": owner[t], "labels": dict(labels[t]),
                               "top_runner_up": top.get(t)} for t in atoms},
        },
    }
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "score.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: v for k, v in res.items() if k != "truth"} | {
        "purity": res["truth"]["purity"], "owned": owned_types, "recall": res["truth"]["recall"],
        "fp": res["truth"]["false_pos_rate"]}))


if __name__ == "__main__":
    main()
