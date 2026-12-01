"""Song-like synthetic GPL folders with known call types, for dictionary-improvement experiments.

Writes the same layout as analysis/test/synthetic.py (spectrogram_npy/ windows + JSON
sidecars + a detection CSV) plus truth.json: every planted copy (window, column, width, type).

Call types (n_freq rows, `width` columns):
  up      upsweep in the low band                    } same band, opposite sweep:
  down    downsweep in the same low band             } the split / variant pair
  tone    flat tone in a mid band
  stack   two-harmonic stack
  rare    broadband click train (planted at `rare_rate` of the slots)

Usage: python synth.py OUT_DIR --seed 0 --n-windows 12 [--types up,down,tone,stack,rare]
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

SAMPLE_FREQ = 1000.0
HOP = 10
import os
JIT = int(os.environ.get("SYNTH_JITTER", "1"))
FFTL = 20


def call_shapes(n_freq: int, width: int) -> dict[str, np.ndarray]:
    t = np.arange(width)
    shapes: dict[str, np.ndarray] = {}

    def sweep(f0: float, f1: float, bw: float = 1.2) -> np.ndarray:
        s = np.zeros((n_freq, width))
        f = np.linspace(f0, f1, width)
        rows = np.arange(n_freq)[:, None]
        s += np.exp(-0.5 * ((rows - f[None, :]) / bw) ** 2)
        return s * np.hanning(width + 2)[1:-1][None, :]

    shapes["up"] = sweep(3, 11)
    shapes["down"] = sweep(11, 3)
    shapes["tone"] = sweep(16, 16, 1.0)
    shapes["stack"] = sweep(8, 9, 0.8) + 0.7 * sweep(17, 19, 0.8)
    rare = np.zeros((n_freq, width))
    rare[4:28, ::3] = 1.0
    shapes["rare"] = rare * np.hanning(width + 2)[1:-1][None, :]
    return {k: v / np.linalg.norm(v) for k, v in shapes.items()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n-windows", type=int, default=12)
    ap.add_argument("--n-freq", type=int, default=32)
    ap.add_argument("--n-time", type=int, default=609)
    ap.add_argument("--width", type=int, default=14)
    ap.add_argument("--noise", type=float, default=0.08)
    ap.add_argument("--types", default="up,down,tone,stack,rare")
    ap.add_argument("--rare-rate", type=float, default=0.08)
    ap.add_argument("--amp-db-range", type=float, default=12.0, help="copy amplitudes spread over this many dB")
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    types = args.types.split(",")
    common = [t for t in types if t != "rare"]
    shapes = call_shapes(args.n_freq, args.width)
    npy = args.out / "spectrogram_npy"
    npy.mkdir(parents=True, exist_ok=True)
    window_samples = args.n_time * HOP
    slot = args.width + 10
    rows, truth = [], []
    for w in range(args.n_windows):
        start_sample = 1 + w * window_samples
        data = args.noise * np.abs(rng.standard_normal((args.n_freq, args.n_time)))
        col = int(rng.integers(2, 8))
        while col + args.width < args.n_time - 2:
            if rng.random() < 0.15:  # a gap (silence between phrases)
                col += slot
                continue
            kind = "rare" if ("rare" in types and rng.random() < args.rare_rate) else str(rng.choice(common))
            amp = 10 ** (rng.uniform(-args.amp_db_range, 0) / 20) * 3.0
            jitter = int(rng.integers(-JIT, JIT + 1))  # +-JIT row frequency jitter
            shape = np.roll(shapes[kind], jitter, axis=0)
            data[:, col : col + args.width] += amp * shape
            truth.append({"window": w, "column": col, "width": args.width, "type": kind, "amp": amp})
            start = start_sample + col * HOP
            rows.append({"start_time": start, "end_time": start + args.width * HOP - 1,
                         "boundary_cross_flag": 0, "fname": "synthetic.wav"})
            col += slot + int(rng.integers(0, 6))
        wid = f"spwhiten_synth_w{w + 1:06d}_s{start_sample:09d}_e{start_sample + window_samples - 1:09d}"
        np.save(npy / f"{wid}.npy", data.astype(np.float32))
        (npy / f"{wid}.json").write_text(json.dumps({
            "rows": args.n_freq, "cols": args.n_time, "sample_freq": SAMPLE_FREQ, "fftl": FFTL,
            "overlap": HOP, "start_sample": start_sample, "end_sample": start_sample + window_samples - 1,
            "start_freq": 10.0, "end_freq": 10.0 + 10.0 * args.n_freq}))
        truth_w = [t for t in truth if t["window"] == w]
        for t in truth_w:
            t["window_id"] = wid
    with (args.out / "CSV_synth.csv").open("w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=["start_time", "end_time", "boundary_cross_flag", "fname"])
        wr.writeheader()
        wr.writerows(rows)
    (args.out / "truth.json").write_text(json.dumps({"types": types, "copies": truth}, indent=0))
    counts = {k: sum(t["type"] == k for t in truth) for k in types}
    print(json.dumps({"out": str(args.out), "copies": len(truth), "per_type": counts}))


if __name__ == "__main__":
    main()
