"""Dictionary edits the dict_learning CLI lacks: merge, prune, refine. Writes CLI-compatible folders.

  python ops.py merge  GPL DICT OUT --keep A --drop B      fold B's placements into A (best shift), rebuild A
  python ops.py automerge GPL DICT OUT --min-corr 0.8      merge_similar_atoms over the whole dictionary
  python ops.py prune  GPL DICT OUT --drop B               remove B (its placements go nowhere)
  python ops.py refine GPL DICT OUT --iters 2              refine_dictionary: MP + PCA rebuild + n_min prune

Placements are re-derived with MP on GPL (limited overlap) before merge/prune, so the edit
starts from the current dictionary's own assignments, not from stale build matchings.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from analysis.dict_learning.code import mp as mp_module
from analysis.dict_learning.code.cli import _matching_rows, load_dictionary, load_windows
from analysis.dict_learning.code.core import Dictionary, Matching
from analysis.dict_learning.code.learn.randomized_dictionary import merge_similar_atoms, refine_dictionary
from analysis.dict_learning.code.learn.shape_match import best_shift
from analysis.dict_learning.code.tools import matching_pursuit, rebuild_template_from_matchings

LIMITED = mp_module.OverlapRule(max_partial=0.25, max_nested=0.5)


def place(stack, dictionary) -> list[Matching]:
    res = matching_pursuit(stack, dictionary, n_workers=1, overlap=LIMITED, eps_step_fraction=0.01)  # CLI default; library default is 0.5
    return [m for m in res.loop.matchings if abs(m.amplitude) > 1e-6]


def write(out: Path, dictionary: Dictionary, matchings, note: dict) -> None:
    (out / "atoms").mkdir(parents=True, exist_ok=True)
    counts: dict[int, int] = {}
    for m in matchings:
        counts[int(m.template_id)] = counts.get(int(m.template_id), 0) + 1
    atoms = []
    for t in dictionary:
        rel = f"atoms/template_{t.template_id:03d}.npy"
        np.save(out / rel, t.data)
        atoms.append({"template_id": int(t.template_id), "width": t.width, "n_freq": t.n_freq,
                      "n_components": t.n_components, "n_patches": counts.get(int(t.template_id), 0),
                      "source_segment_id": t.source_segment_id, "path": rel})
    (out / "matchings.json").write_text(json.dumps(_matching_rows(matchings), indent=1))
    (out / "summary.json").write_text(json.dumps({"command": "ops", **note, "atoms": atoms}, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("op", choices=["merge", "automerge", "prune", "refine"])
    ap.add_argument("gpl", type=Path)
    ap.add_argument("dict", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--keep", type=int)
    ap.add_argument("--drop", type=int)
    ap.add_argument("--min-corr", type=float, default=0.8)
    ap.add_argument("--iters", type=int, default=2)
    ap.add_argument("--n-min", type=int, default=5)
    ap.add_argument("--tau", type=float, default=None,
                    help="relative-distance gate: rebuild only from placements with unexplained <= tau")
    args = ap.parse_args()

    windows = load_windows(args.gpl, None, 0)
    stack = {w.window_id: w.data for w in windows}
    d = load_dictionary(args.dict)
    note = {"op": args.op, "parent": str(args.dict), "tau": args.tau}
    if args.op == "refine":
        res = refine_dictionary(stack, d, iter=args.iters, n_min=args.n_min, n_workers=1, overlap=LIMITED,
                                post_refine_max_relative_distance=args.tau, max_relative_distance=args.tau)
        write(args.out, res.dictionary, res.matchings, note)
        return
    ms = place(stack, d)
    if args.op == "automerge":
        d2, ms2, n = merge_similar_atoms(stack, d, ms, min_corr=args.min_corr, overlap=LIMITED,
                                         max_relative_distance=args.tau)
        note["n_folded"] = n
        write(args.out, d2, place(stack, d2), note)
        return
    atoms = {int(t.template_id): t for t in d}
    out = Dictionary()
    if args.op == "prune":
        for tid, t in atoms.items():
            if tid != args.drop:
                out.add(t)
        write(args.out, out, place(stack, out), note)
        return
    keep, drop = atoms[args.keep], atoms[args.drop]
    corr, shift = best_shift(keep.basis[0], drop.basis[0])
    moved = []
    for m in ms:
        if m.template_id == args.drop:
            t0 = m.t_start + shift
            if 0 <= t0 and t0 + keep.width <= stack[m.window_id].shape[1]:
                moved.append(Matching(template_id=args.keep, window_id=m.window_id, t_start=t0, amplitude=m.amplitude))
        elif m.template_id == args.keep:
            moved.append(m)
    rebuilt = rebuild_template_from_matchings(stack, keep, moved, n_components=keep.n_components, method="pca",
                                              max_relative_distance=args.tau)
    for tid, t in atoms.items():
        if tid == args.keep:
            out.add(rebuilt)
        elif tid != args.drop:
            out.add(t)
    note.update(keep=args.keep, drop=args.drop, shifted_cos=corr, shift=shift)
    write(args.out, out, place(stack, out), note)


if __name__ == "__main__":
    main()
