#!/usr/bin/env python3
"""Controlled retrain on wav 2 + wav 3 with the current limited-overlap learner,
then a common evaluation on the 10 held-out 2023 spans.

    python retrain_controlled.py train --normalize 0 --out DIR
    python retrain_controlled.py train --normalize 1 --out DIR
    python retrain_controlled.py evaluate DIR [DIR ...]

--normalize 1 unit-normalizes every patch used for scoring and rebuilding:
the per-start explain divides dot products by the patch norm, the crops used by
rebuild are unit norm, and rescoring normalizes each patch. Everything else is
the learner's own code (imported from analysis/dictionary_learning_limited_overlap).
Atoms are saved truncated to 736 rows (12 Hz to 4.5 kHz), as the scan uses them.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
FIND_SONGS = REPO / "analysis" / "dict_HMM" / "find_songs"
if str(FIND_SONGS) not in sys.path:
    sys.path.insert(0, str(FIND_SONGS))

from analysis.dict_learning.code.cli import load_detections, load_windows  # noqa: E402
from analysis.dict_learning.code.io import detections_to_segments  # noqa: E402
from analysis.dictionary_learning_limited_overlap import learn as L  # noqa: E402

import spectro  # noqa: E402
import refine_2023 as r23  # noqa: E402

GPL = {
    "wav2": Path("/home/yfreund/whale_processing/result/LeiData/SOCAL_H_76_230427_011115.x.gpl/output"),
    "wav3": Path("/home/yfreund/whale_processing/result/LeiData/SOCAL_H_76_230427_014845.x.gpl/output"),
}
N_ROWS = r23.N_ROWS
KNOBS = dict(k=1, eps=0.01, w_min=10, w_max=40, m=10, n_min=10, refine_iters=2, tau=0.4,
             max_outer=50, min_coverage=0.7, n_components=5, seed=0)


# ---------- normalized variants (monkeypatched into the learner) ----------

def norm_crop(spectrogram: np.ndarray, start: int, width: int) -> np.ndarray:
    crop = np.array(spectrogram[:, start : start + width], dtype=np.float64, copy=True)
    norm = float(np.linalg.norm(crop))
    return crop / norm if norm > 0.0 else crop


def norm_explain(spectrogram: np.ndarray, motif) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Explained fraction for unit-norm patches: each start's dot products are
    divided by its patch norm, so the patch energy is 1 everywhere."""
    basis = motif.basis
    energy = L._patch_energy(spectrogram, motif.width)
    scale = 1.0 / np.sqrt(np.maximum(energy, 1e-300))
    first = L._dot_products(spectrogram, basis[0]) * scale
    if motif.mean is None:
        explained = np.zeros(energy.shape, dtype=np.float64)
        for index, component in enumerate(basis):
            dots = first if index == 0 else L._dot_products(spectrogram, component) * scale
            explained += dots * dots
    else:
        mean_energy = float(np.sum(motif.mean * motif.mean))
        mean_dots = L._dot_products(spectrogram, motif.mean) * scale
        centered = 1.0 + mean_energy - 2.0 * mean_dots
        projected = np.zeros(energy.shape, dtype=np.float64)
        for component in basis:
            dots = L._dot_products(spectrogram, component) * scale
            mean_coeff = float(np.sum(motif.mean * component))
            projected += (dots - mean_coeff) ** 2
        explained = 1.0 - np.maximum(centered - projected, 0.0)
    fraction = np.where(energy > 0.0, explained, -np.inf)
    return fraction, explained, first


def norm_rescore(motifs, placements, windows) -> None:
    by_id = {motif.motif_id: motif for motif in motifs}
    for placement in placements:
        motif = by_id[placement.motif_id]
        patch = norm_crop(windows[placement.window_id], placement.t_start, motif.width)
        coeffs, unexplained = L._fit(patch, motif)
        placement.coeffs = coeffs
        placement.amplitude = float(coeffs[0] if coeffs.size == 1 else np.linalg.norm(coeffs))
        placement.unexplained = unexplained


# ---------- training ----------

def pooled_inputs():
    spectrograms: dict[str, np.ndarray] = {}
    segments = []
    for tag, gdir in GPL.items():
        wins = sorted(load_windows(gdir, None, 0), key=lambda w: (w.start_sample, w.window_id))
        dets = load_detections(gdir)
        wins = [replace(w, window_id=f"{tag}:{w.window_id}") for w in wins]
        for w in wins:
            spectrograms[w.window_id] = np.asarray(w.data, dtype=np.float64)
        segments.extend(detections_to_segments(wins, dets))
    return spectrograms, segments


def train(normalize: bool, out: Path, knobs: dict) -> dict:
    if normalize:
        L._explain = norm_explain
        L._crop = norm_crop
        L._rescore = norm_rescore
    k, eps, tau = knobs["k"], knobs["eps"], knobs["tau"]
    spectrograms, segments = pooled_inputs()
    counts = {wid: np.zeros(d.shape[1], dtype=np.int32) for wid, d in spectrograms.items()}
    gen = np.random.default_rng(knobs["seed"])
    n_comp = knobs["n_components"]

    dictionary, kept, logs = [], [], []
    next_id, stop_reason = 0, "max_outer"
    for outer in range(1, knobs["max_outer"] + 1):
        pool = L._eligible(segments, counts, knobs["w_min"], knobs["w_max"], k)
        if not pool:
            stop_reason = "no_seeds"
            break
        take = min(knobs["m"], len(pool))
        picked = [pool[int(i)] for i in gen.choice(len(pool), size=take, replace=False)]
        seeds = []
        for seg in picked:
            patch = np.asarray(seg.data, dtype=np.float64)
            seeds.append(L.Motif(motif_id=next_id, data=patch / np.linalg.norm(patch),
                                 window_id=seg.window_id, t_start=int(seg.t_start)))
            next_id += 1

        pass_pl = []
        for _ in range(knobs["refine_iters"]):
            working = {w: c.copy() for w, c in counts.items()}
            pass_pl.extend(L._pursuit(seeds, spectrograms, working, k=k, eps=eps))
            seeds, pass_pl = L._drop_small(seeds, pass_pl, knobs["n_min"])
            if seeds:
                L._rebuild(seeds, pass_pl, spectrograms, n_comp)
                L._rescore(seeds, pass_pl, spectrograms)
                seeds, pass_pl = L._apply_tau(seeds, pass_pl, tau, knobs["n_min"])
            widths = {m.motif_id: m.width for m in dictionary}
            widths.update({m.motif_id: m.width for m in seeds})
            counts = L._recompute_counts(spectrograms, [*kept, *pass_pl], widths)

        if not seeds:
            stop_reason = "no_survivors"
            logs.append({"outer": outer, "n_motifs": 0, "n_placements": 0})
            break
        dictionary.extend(seeds)
        kept.extend(pass_pl)
        cov = L._coverage(counts)[0]
        logs.append({"outer": outer, "n_sampled": len(picked), "n_motifs": len(seeds),
                     "n_placements": len(pass_pl), "coverage": cov})
        print(f"  pass {outer}: motifs={len(seeds)} placements={len(pass_pl)} coverage={cov:.4f}", flush=True)
        if cov > float(knobs["min_coverage"]):
            stop_reason = "coverage"
            break

    # save atoms in the scan layout: 736 rows, components re-orthonormalized
    atoms = out / "atoms"
    atoms.mkdir(parents=True, exist_ok=True)
    for m in dictionary:
        basis = m.basis[:, :N_ROWS, :].astype(np.float64)
        q, _ = np.linalg.qr(basis.reshape(basis.shape[0], -1).T, mode="reduced")
        basis = q.T.reshape(basis.shape)
        np.save(atoms / f"template_{m.motif_id:03d}.npy", basis.astype(np.float32))
        if m.mean is not None:
            np.save(atoms / f"mean_{m.motif_id:03d}.npy", m.mean[:N_ROWS].astype(np.float32))
    summary = {"normalize": normalize, "knobs": knobs, "stop_reason": stop_reason,
               "n_motifs": len(dictionary), "n_placements": len(kept), "passes": logs}
    (out / "train_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"saved {len(dictionary)} motifs, {len(kept)} placements, stop={stop_reason} -> {out}", flush=True)
    return summary


# ---------- common evaluation on held-out 10 kHz spans ----------

def load_dict_736(d: Path):
    if (d / "atoms").is_dir():
        d = d / "atoms"
    ids = sorted(int(p.stem.split("_")[1]) for p in d.glob("template_*.npy"))
    motifs = []
    for mid in ids:
        comp = np.load(d / f"template_{mid:03d}.npy").astype(np.float64)
        mean_path = d / f"mean_{mid:03d}.npy"
        mean = np.load(mean_path).astype(np.float64) if mean_path.exists() else None
        if comp.ndim == 2:
            comp = comp[None]
        motifs.append(L.Motif(motif_id=mid, data=comp if comp.shape[0] > 1 else comp[0],
                              window_id="", t_start=0, mean=mean))
    return motifs


def eval_pursuit(motifs, windows, counts, explain, *, k, eps, tau):
    """Learner-style greedy pursuit with the tau gate applied to candidates."""
    prepared = []
    for motif in motifs:
        for wid, spec in windows.items():
            if spec.shape[1] < motif.width:
                continue
            frac, expl, _ = explain(spec, motif)
            prepared.append([motif, wid, frac, expl, None])
    if not prepared:
        return []
    by_window: dict[str, list[int]] = {}
    for j, p in enumerate(prepared):
        by_window.setdefault(p[1], []).append(j)

    def refresh(j):
        motif, wid, frac, _expl, _ = prepared[j]
        allowed = L._admissible(counts[wid], motif.width, k) & (frac >= 1.0 - tau)
        if not np.any(allowed):
            return -np.inf, -1
        masked = np.where(allowed, frac, -np.inf)
        idx = int(np.argmax(masked))
        return float(masked[idx]), idx

    cache = [refresh(j) for j in range(len(prepared))]
    accepted, first = [], None
    while True:
        scores = np.array([c[0] for c in cache])
        j = int(np.argmax(scores))
        if not np.isfinite(scores[j]):
            break
        score, idx = cache[j]
        motif, wid, _frac, expl, _ = prepared[j]
        energy = float(expl[idx])
        if first is None:
            first = energy
        elif energy < eps * first:
            break
        counts[wid][idx: idx + motif.width] += 1
        accepted.append((motif.motif_id, wid, idx, 1.0 - score))
        for jj in by_window[wid]:
            cache[jj] = refresh(jj)
    return accepted


def span_windows():
    spans = pd.read_csv(HERE / "selected_2023_spans.csv")
    windows = {}
    for si, row in spans.iterrows():
        samples = spectro.read_seconds(Path(row["wav_path"]), float(row["start_sec"]), r23.SPAN_SEC)
        for i in range(r23.N_WINDOWS):
            windows[f"span{si}:w{i}"] = spectro.window_spectrogram(
                samples[i * 75 * 10000: (i + 1) * 75 * 10000], N_ROWS)
    return windows


def evaluate(dirs: list[Path], knobs: dict) -> pd.DataFrame:
    windows = span_windows()
    total_cols = sum(w.shape[1] for w in windows.values())
    rows = []
    specs = [("scan_dictionary (saved)", Path("")), *[(str(d.name), d) for d in dirs]]
    for label, d in specs:
        if d == Path(""):
            motifs = load_dict_736(HERE / "results" / "before_dict")
            normalized = False
        else:
            motifs = load_dict_736(d)
            normalized = json.loads((d / "train_summary.json").read_text())["normalize"]
        explain = norm_explain if normalized else L._explain
        counts = {wid: np.zeros(w.shape[1], dtype=np.int32) for wid, w in windows.items()}
        acc = eval_pursuit(motifs, windows, counts, explain, k=knobs["k"], eps=knobs["eps"], tau=knobs["tau"])
        covered = sum(int(np.count_nonzero(c)) for c in counts.values())
        unexp = np.array([a[3] for a in acc]) if acc else np.array([np.nan])
        per_motif = pd.Series([a[0] for a in acc]).value_counts() if acc else pd.Series(dtype=int)
        rows.append({
            "dictionary": label, "normalized_scoring": normalized, "n_motifs": len(motifs),
            "n_placements": len(acc), "coverage": covered / total_cols,
            "mean_unexplained": float(np.nanmean(unexp)), "median_unexplained": float(np.nanmedian(unexp)),
            "motifs_with_placements": int(per_motif.size), "median_placements_per_motif": float(per_motif.median()) if per_motif.size else 0.0,
        })
        print(f"{label}: motifs={len(motifs)} placements={len(acc)} cov={covered / total_cols:.4f} "
              f"unexp={np.nanmean(unexp):.4f}", flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(HERE / "results" / "controlled_retrain_eval.csv", index=False)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    tr = sub.add_parser("train")
    tr.add_argument("--normalize", type=int, choices=[0, 1], required=True)
    tr.add_argument("--out", type=Path, required=True)
    tr.add_argument("--min-coverage", type=float, default=KNOBS["min_coverage"])
    tr.add_argument("--max-outer", type=int, default=KNOBS["max_outer"])
    ev = sub.add_parser("evaluate")
    ev.add_argument("dirs", type=Path, nargs="*")
    args = ap.parse_args()
    knobs = dict(KNOBS)
    if args.cmd == "train":
        knobs["min_coverage"] = args.min_coverage
        knobs["max_outer"] = args.max_outer
        train(bool(args.normalize), args.out, knobs)
    else:
        print(evaluate(args.dirs, knobs).to_string(index=False))


if __name__ == "__main__":
    main()
