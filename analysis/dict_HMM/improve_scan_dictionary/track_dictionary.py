"""Tracked dictionary: update each atom's mean from confident placements, month by month.

Question: humpback song drifts, so does a dictionary that follows the drift find
more songs than the frozen 2023 `scan_dictionary`?

Months are walked in the order given. Each month is scored with the dictionary as
it was *before* that month (no peeking), then each atom's mean moves toward the
average patch of its confident placements in that month:

    confident  = inside a conforming song, unexplained <= MAX_UNEXPLAINED
    alpha      = min(n / (n + KAPPA), MAX_ALPHA)      (few matches -> small step)
    new mean   = (1 - alpha) * mean + alpha * average patch
    anchor     = skip the update if cos(new mean, original mean) < MIN_COS

The PCA components and the theme HMM stay frozen; only the 35 means move.
Frozen counts come from the Site H scan (`conforming_songs.csv`) for the same files.

usage: python track_dictionary.py OUT_DIR MONTH [MONTH ...]   (e.g. 2023-11 2023-12 2024-01)
"""

from __future__ import annotations

import csv
import json
import re
import struct
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FIND = HERE.parent / "find_songs"
sys.path.insert(0, str(FIND))

import spectro  # noqa: E402

DICTIONARY = Path(
    "/home/yfreund/whale_processing/result/LeiData/"
    "SOCAL_H_76_230427_014845.x.limited_overlap_k1_w40_pc5_tau04_m8x32_refine2"
)
DETECTOR = FIND / "c" / "song_detector"
SCAN = FIND / "siteH_all_songs"
N_ROWS = 736
KAPPA = 200
MAX_ALPHA = 0.5
MIN_COS = 0.7
MAX_UNEXPLAINED = 0.30
MAX_WINDOWS = 600  # spectrogram windows read per month for patches
BATCH = 8  # recordings per detector call


def load():
    theme = np.load(FIND / "results" / "theme_model.npz")
    ids = [int(i) for i in theme["motif_ids"]]
    means, bases = {}, {}
    for i in ids:
        means[i] = np.load(DICTIONARY / "atoms" / f"mean_{i:03d}.npy")[:N_ROWS].astype(np.float64)
        comps = np.load(DICTIONARY / "atoms" / f"template_{i:03d}.npy")[:, :N_ROWS].astype(np.float64)
        k, _, w = comps.shape
        flat, _ = np.linalg.qr(comps.reshape(k, -1).T)
        bases[i] = flat.T.reshape(k, N_ROWS, w)
    return ids, means, bases, theme


def export(path: Path, ids, means, bases, theme) -> None:
    """Same binary layout as find_songs/c/export_model.py."""
    k = bases[ids[0]].shape[0]
    with open(path, "wb") as f:
        f.write(b"SONGMDL1")
        f.write(struct.pack("<4i", len(ids), k, N_ROWS, theme["log_p"].shape[0]))
        f.write(np.asarray(ids, dtype="<i4").tobytes())
        f.write(np.asarray([means[i].shape[1] for i in ids], dtype="<i4").tobytes())
        for i in ids:
            f.write(np.ascontiguousarray(means[i]).astype("<f8").tobytes())
            f.write(np.ascontiguousarray(bases[i]).astype("<f8").tobytes())
        for name in ("log_p", "mu", "sigma"):
            f.write(np.ascontiguousarray(theme[name], dtype="<f8").tobytes())


def month_files(month: str) -> list[tuple[str, Path]]:
    """Recordings the scan ran the detector on, whose file starts in `month` (YYYY-MM)."""
    out = []
    for row in csv.DictReader(open(SCAN / "manifest.csv")):
        m = re.search(r"_(\d{2})(\d{2})\d{2}_\d{6}", row["stem"])
        if m and f"20{m.group(1)}-{m.group(2)}" == month and row["status"] in ("ok", "ok_song"):
            out.append((row["stem"], Path(row["wav_path"].replace("/mnt/sda/", "/mnt/sdb/"))))
    return out


def frozen_songs(stems: set[str]) -> int:
    return sum(1 for r in csv.DictReader(open(SCAN / "conforming_songs.csv")) if r["file"] in stems)


def detect(model: Path, files, out: Path) -> list[dict]:
    out.mkdir(parents=True, exist_ok=True)
    songs = []
    for b in range(0, len(files), BATCH):
        part = out / f"b{b:03d}"
        part.mkdir(exist_ok=True)
        subprocess.run([str(DETECTOR), str(model), str(part), *[str(p) for _, p in files[b : b + BATCH]]],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for r in csv.DictReader(open(part / "decoded_songs.csv")):
            r["dir"] = str(part)
            songs.append(r)
    return songs


def conforming(r: dict) -> bool:
    return float(r["min_margin"]) > 0 and int(r["shuffles_at_or_above"]) == 0


def confident_placements(songs: list[dict]):
    """(stem, motif, start_sec, unexplained) inside conforming songs."""
    spans = defaultdict(list)
    for r in songs:
        if conforming(r):
            spans[(r["dir"], r["file"])].append((float(r["start_sec"]), float(r["end_sec"])))
    out = []
    for (d, stem), ss in spans.items():
        for p in csv.DictReader(open(Path(d) / f"placements_{stem}.csv")):
            t, u = float(p["start_sec"]), float(p["unexplained"])
            if u <= MAX_UNEXPLAINED and any(a <= t < b for a, b in ss):
                out.append((stem, int(p["motif"]), t, u))
    return out


def unexplained(x, mean, basis) -> float:
    energy = float(np.sum(x * x))
    centered = float(np.sum((x - mean) ** 2))
    projected = float(np.sum((np.tensordot(basis, x, 2) - np.tensordot(basis, mean, 2)) ** 2))
    return max(centered - projected, 0.0) / max(energy, 1e-300)


def collect_patches(placements, paths, means, bases, rng):
    """Average patch per motif, from up to MAX_WINDOWS whitened windows. Also a fidelity check."""
    by_window = defaultdict(list)
    for stem, motif, t, u in placements:
        w = int(t // spectro.WINDOW_SEC)
        by_window[(stem, w)].append((motif, t - w * spectro.WINDOW_SEC, u))
    keys = list(by_window)
    if len(keys) > MAX_WINDOWS:
        keys = [keys[i] for i in rng.choice(len(keys), MAX_WINDOWS, replace=False)]
    sums = {i: np.zeros_like(m) for i, m in means.items()}
    counts = defaultdict(int)
    check = []
    for stem, w in keys:
        audio = spectro.read_seconds(paths[stem], w * spectro.WINDOW_SEC, spectro.WINDOW_SEC)
        if audio.size < spectro.WINDOW_SEC * spectro.SOURCE_RATE:
            continue
        spec = spectro.window_spectrogram(audio, N_ROWS)
        for motif, offset, u in by_window[(stem, w)]:
            col = int(round(offset / spectro.HOP_SEC))
            width = means[motif].shape[1]
            if col + width > spec.shape[1]:
                continue
            x = spec[:, col : col + width]
            sums[motif] += x
            counts[motif] += 1
            if len(check) < 200:
                check.append(abs(unexplained(x, means[motif], bases[motif]) - u))
    return sums, counts, (float(np.median(check)) if check else None)


def main() -> None:
    out = Path(sys.argv[1])
    months = sys.argv[2:]
    out.mkdir(parents=True, exist_ok=True)
    ids, means, bases, theme = load()
    original = {i: m.copy() for i, m in means.items()}
    rng = np.random.default_rng(0)
    log = open(out / "log.jsonl", "a")
    for step, month in enumerate(months):
        files = month_files(month)
        paths = dict(files)
        model = out / f"model_{step:02d}_{month}.bin"
        export(model, ids, means, bases, theme)
        songs = detect(model, files, out / f"run_{month}")
        n_tracked = sum(conforming(r) for r in songs)
        n_frozen = frozen_songs(set(paths))
        conf = confident_placements(songs)
        sums, counts, fidelity = collect_patches(conf, paths, means, bases, rng)
        moved, frozen_atoms, alphas = [], [], {}
        for i in ids:
            n = counts[i]
            if n == 0:
                continue
            alpha = min(n / (n + KAPPA), MAX_ALPHA)
            new = (1 - alpha) * means[i] + alpha * sums[i] / n
            cos = float(np.sum(new * original[i]) / np.sqrt(np.sum(new**2) * np.sum(original[i] ** 2)))
            if cos < MIN_COS:
                frozen_atoms.append(i)
                continue
            means[i] = new
            alphas[i] = round(alpha, 3)
            moved.append(i)
        drift = {i: round(float(np.sum(means[i] * original[i]) /
                                np.sqrt(np.sum(means[i] ** 2) * np.sum(original[i] ** 2))), 4) for i in ids}
        rec = {"step": step, "month": month, "files": len(files), "songs_tracked": n_tracked,
               "songs_frozen": n_frozen, "confident_placements": len(conf),
               "patches": int(sum(counts.values())), "unexplained_check_median_abs_diff": fidelity,
               "atoms_moved": len(moved), "atoms_anchor_frozen": frozen_atoms, "alpha": alphas,
               "cos_to_original": drift}
        log.write(json.dumps(rec) + "\n")
        log.flush()
        np.savez(out / f"means_after_{month}.npz", **{str(i): means[i] for i in ids})
        print(f"{month}: files {len(files)}  songs tracked {n_tracked}  frozen {n_frozen}  "
              f"confident {len(conf)}  moved {len(moved)}  check {fidelity}", flush=True)


if __name__ == "__main__":
    main()
