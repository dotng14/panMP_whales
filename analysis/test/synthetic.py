"""Synthetic inputs for the CLI tests: GPL output folders, WAV files and series.

A GPL folder has the layout ``GPL_Python`` writes: ``spectrogram_npy/`` with
``spwhiten_*.npy`` windows and JSON sidecars, plus a ``CSV_*.csv`` detection
table. Motif shapes are planted at known places in low noise, and the
detections sit on the planted copies, so the builders find real atoms.
"""

from __future__ import annotations

import csv
import json
import wave
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

# This checkout. Subprocesses run from here with it first on PYTHONPATH, so
# `python -m analysis...` never picks up another installed checkout.
REPO_ROOT = Path(__file__).resolve().parents[2]

SAMPLE_FREQ = 1000.0
SILENT_COLUMNS = 8
HOP = 10
FFTL = 20


@dataclass
class GplFolder:
    """Where a synthetic GPL folder was written and what was planted in it."""

    root: Path
    n_freq: int
    n_time: int
    motifs: list[np.ndarray]
    # (window index, motif index, column) for every planted copy.
    copies: list[tuple[int, int, int]] = field(default_factory=list)

    @property
    def npy_dir(self) -> Path:
        return self.root / "spectrogram_npy"


def motif_shapes(n_freq: int, width: int, n_motifs: int) -> list[np.ndarray]:
    """Distinct, roughly orthogonal time–frequency shapes."""
    shapes = []
    t = np.linspace(0.0, 1.0, width)
    for k in range(n_motifs):
        shape = np.zeros((n_freq, width))
        band = slice((k * n_freq) // n_motifs, ((k + 1) * n_freq) // n_motifs)
        shape[band, :] = np.sin(np.pi * (k + 1) * t)[None, :]
        shapes.append(shape)
    return shapes


def write_gpl_folder(
    root: Path,
    *,
    n_windows: int = 3,
    n_freq: int = 12,
    n_time: int = 240,
    n_motifs: int = 3,
    width: int = 12,
    copies_per_window: int = 4,
    noise: float = 0.05,
    detections: str = "planted",
    sidecar_sample_freq: bool = True,
    stem: str = "synthetic",
    seed: int = 0,
) -> GplFolder:
    """Write a GPL output folder.

    The last ``SILENT_COLUMNS`` columns of every window are exactly zero.
    ``detections`` picks the CSV:

    - ``planted``: one detection over every planted copy, plus per window one
      over noise, one wider than the default width limit, one on the silent
      stretch, and one shorter than an STFT hop.
    - ``narrow``: detections only 2 columns wide (below any width limit).
    - ``empty``: a CSV with a header and no rows.
    - ``none``: no CSV at all.

    ``sidecar_sample_freq=False`` leaves ``sample_freq`` out of the sidecars.
    ``stem`` is the WAV stem inside the window ids (``spwhiten_<stem>_w000001_…``).
    """
    rng = np.random.default_rng(seed)
    root.mkdir(parents=True, exist_ok=True)
    npy_dir = root / "spectrogram_npy"
    npy_dir.mkdir(exist_ok=True)
    motifs = motif_shapes(n_freq, width, n_motifs)
    folder = GplFolder(root=root, n_freq=n_freq, n_time=n_time, motifs=motifs)
    rows: list[dict[str, object]] = []
    window_samples = n_time * HOP
    body = n_time - SILENT_COLUMNS
    slot = body // copies_per_window
    for w in range(n_windows):
        start_sample = 1 + w * window_samples
        data = noise * rng.standard_normal((n_freq, n_time))
        data[:, body:] = 0.0
        for c in range(copies_per_window):
            motif = (w + c) % n_motifs
            column = c * slot + int(rng.integers(2, max(3, slot - width - 2)))
            data[:, column : column + width] += (1.0 + 0.1 * rng.standard_normal()) * motifs[motif]
            folder.copies.append((w, motif, column))
            span = width if detections != "narrow" else 2
            rows.append(_detection(start_sample, column, span))
        if detections == "planted":
            rows.append(_detection(start_sample, body - width - 1, width))
            rows.append(_detection(start_sample, 0, 2 * width + 1))
            rows.append(_detection(start_sample, body + 2, 4))
            sub_hop = start_sample + 3
            rows.append({**_detection(start_sample, 0, 1), "start_time": sub_hop, "end_time": sub_hop + 4})
        window_id = f"spwhiten_{stem}_w{w + 1:06d}_s{start_sample:09d}_e{start_sample + window_samples - 1:09d}"
        np.save(npy_dir / f"{window_id}.npy", data.astype(np.float32))
        sidecar = {
            "rows": n_freq,
            "cols": n_time,
            "sample_freq": SAMPLE_FREQ,
            "fftl": FFTL,
            "overlap": HOP,
            "start_sample": start_sample,
            "end_sample": start_sample + window_samples - 1,
            "start_freq": 10.0,
            "end_freq": 10.0 + 10.0 * n_freq,
        }
        if not sidecar_sample_freq:
            del sidecar["sample_freq"]
        (npy_dir / f"{window_id}.json").write_text(json.dumps(sidecar))
        # Display arrays sit next to the windows in real GPL output; loaders skip them.
        np.save(npy_dir / f"{window_id}_display.npy", np.zeros((2, 2), dtype=np.uint8))
    # An array without a sidecar: window loaders must skip it.
    np.save(npy_dir / "notes.npy", np.zeros(3))
    if detections != "none":
        with (root / "CSV_synthetic.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(
                handle, fieldnames=["start_time", "end_time", "boundary_cross_flag", "fname"]
            )
            writer.writeheader()
            if detections != "empty":
                writer.writerows(rows)
    return folder


def _detection(window_start_sample: int, column: int, span: int) -> dict[str, object]:
    start = window_start_sample + column * HOP
    return {
        "start_time": start,
        "end_time": start + span * HOP - 1,
        "boundary_cross_flag": 0,
        "fname": "synthetic.wav",
    }


def planted_series(
    n: int = 600,
    *,
    rows: int = 1,
    length: int = 24,
    starts: tuple[int, ...] = (40, 220, 420),
    noise: float = 0.05,
    seed: int = 0,
) -> np.ndarray:
    """``(rows, n)`` noise with one shape repeated at ``starts`` (1-D when ``rows == 1``)."""
    rng = np.random.default_rng(seed)
    series = noise * rng.standard_normal((rows, n))
    t = np.linspace(0.0, 1.0, length)
    for r in range(rows):
        shape = np.sin(2.0 * np.pi * (r + 1) * t)
        for start in starts:
            series[r, start : start + length] += shape
    return series[0] if rows == 1 else series


def write_wav(
    path: Path, *, sample_rate: int = 2000, seconds: float = 6.0, channels: int = 1, seed: int = 0
) -> Path:
    """16-bit WAV: noise plus a 150 Hz burst and a 350 Hz burst, each repeated."""
    rng = np.random.default_rng(seed)
    n = int(sample_rate * seconds)
    t = np.arange(n) / sample_rate
    audio = 0.02 * rng.standard_normal(n)
    for start_s in (0.5, 2.5, 4.5):
        on = (t >= start_s) & (t < start_s + 0.4)
        audio[on] += 0.5 * np.sin(2.0 * np.pi * 150.0 * t[on])
        on = (t >= start_s + 0.6) & (t < start_s + 0.9)
        audio[on] += 0.5 * np.sin(2.0 * np.pi * 350.0 * t[on])
    pcm = np.clip(audio * 32767.0, -32768, 32767).astype(np.int16)
    pcm = np.repeat(pcm[:, None], channels, axis=1)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(pcm.tobytes())
    return path


def write_motif_csv(path: Path, *, start_unix: float, n_songs: int = 2, units_per_song: int = 3) -> Path:
    """A song-structure CSV (``*.motif_segments.csv``): one-second units from ``start_unix``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["motif", "song", "theme", "phrase_id", "phrase_count", "start_unix", "end_unix"])
        t = start_unix
        for song in range(1, n_songs + 1):
            for unit in range(units_per_song):
                writer.writerow([f"U{unit + 1}", song, 1, 1, 1, t, t + 1.0])
                t += 1.0
    return path


def read_json(path: Path):
    return json.loads(Path(path).read_text())


def run_module(*args: str):
    """Run ``python -m <args>`` from this checkout and return the completed process."""
    import os
    import subprocess
    import sys

    env = dict(os.environ, PYTHONPATH=os.pathsep.join(
        filter(None, [str(REPO_ROOT), os.environ.get("PYTHONPATH")])
    ))
    return subprocess.run(
        [sys.executable, "-m", *args],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


@dataclass
class PlantedStack:
    """A window stack (window id → ``(F, T)``) with motif copies at known places."""

    stack: dict[str, np.ndarray]
    motifs: list[np.ndarray]
    # (window index, column, motif index) for every planted copy.
    copies: list[tuple[int, int, int]]


def planted_stack(
    *,
    n_windows: int = 3,
    n_freq: int = 12,
    n_time: int = 300,
    width: int = 12,
    counts: tuple[int, ...] = (10, 5, 5),
    amplitudes: tuple[float, ...] = (2.0, 1.0, 1.0),
    noise: float = 0.05,
    seed: int = 0,
) -> PlantedStack:
    """``counts[k]`` copies of motif ``k`` at ``amplitudes[k]``, in shuffled 40-column slots.

    The defaults make motif 0 dominant: twice as many copies, twice as loud.
    """
    rng = np.random.default_rng(seed)
    motifs = motif_shapes(n_freq, width, len(counts))
    plan = [k for k, count in enumerate(counts) for _ in range(count)]
    rng.shuffle(plan)
    slots = [(w, c) for w in range(n_windows) for c in range(5, n_time - width - 5, 40)]
    if len(plan) > len(slots):
        raise ValueError(f"{len(plan)} copies do not fit in {len(slots)} slots")
    chosen = [slots[i] for i in rng.permutation(len(slots))[: len(plan)]]
    data = [noise * rng.standard_normal((n_freq, n_time)) for _ in range(n_windows)]
    copies = []
    for k, (w, c) in zip(plan, chosen):
        data[w][:, c : c + width] += amplitudes[k] * motifs[k]
        copies.append((w, c, k))
    return PlantedStack({f"w{i}": d for i, d in enumerate(data)}, motifs, copies)


@dataclass
class VariantConcatStack:
    """Concatenation of slight motif variants, tiled into fixed-width windows.

    ``spectrogram`` is the full ``(F, T)`` concatenation (variants + gaps).
    ``stack`` splits that strip into windows of ``window_cols`` columns for
    dict-learning / agent ``build``. ``prototypes`` are the K clean base shapes;
    each planted copy is a noisy / amplitude-scaled / time-jittered variant.
    """

    spectrogram: np.ndarray
    stack: dict[str, np.ndarray]
    prototypes: list[np.ndarray]
    # (global_column, motif_type, variant_patch) for every planted copy.
    copies: list[tuple[int, int, np.ndarray]]
    k_types: int
    width: int
    gap: int
    copies_per_type: int
    seed: int


def variant_concat_stack(
    *,
    k_types: int = 3,
    copies_per_type: int = 10,
    n_freq: int = 12,
    width: int = 12,
    gap: int = 6,
    variant_noise: float = 0.08,
    base_amplitude: float = 2.0,
    amplitude_jitter: float = 0.2,
    background: float = 0.01,
    window_cols: int = 220,
    seed: int = 0,
) -> VariantConcatStack:
    """Build a spectrogram by concatenating slight variants of ``k_types`` motifs.

    Order of copies is shuffled. Between variants sit ``gap`` columns of weak
    background noise. The strip is then tiled into ``window_cols``-wide windows
    (zero-padded on the last tile if needed).

    Defaults are sized so cold-start randomized ``build`` can recover every
    prototype (see ``test_build_recovery``).
    """
    if k_types < 1:
        raise ValueError("k_types must be >= 1")
    if copies_per_type < 1:
        raise ValueError("copies_per_type must be >= 1")
    rng = np.random.default_rng(seed)
    prototypes = motif_shapes(n_freq, width, k_types)
    order = [t for _ in range(copies_per_type) for t in range(k_types)]
    rng.shuffle(order)

    pieces: list[np.ndarray] = []
    copies: list[tuple[int, int, np.ndarray]] = []
    col = 0
    for t in order:
        base = prototypes[t]
        amp = float(base_amplitude) + float(amplitude_jitter) * float(rng.standard_normal())
        variant = amp * base + float(variant_noise) * rng.standard_normal(base.shape)
        shift = int(rng.integers(-1, 2))
        if shift:
            variant = np.roll(variant, shift, axis=1)
        pieces.append(variant.astype(np.float64))
        copies.append((col, int(t), variant.astype(np.float64).copy()))
        col += width
        if gap > 0:
            pieces.append(float(background) * rng.standard_normal((n_freq, gap)))
            col += gap

    spectrogram = np.concatenate(pieces, axis=1)
    stack: dict[str, np.ndarray] = {}
    for i, start in enumerate(range(0, spectrogram.shape[1], window_cols)):
        chunk = spectrogram[:, start : start + window_cols]
        if chunk.shape[1] < width + 2:
            break
        if chunk.shape[1] < window_cols:
            pad = np.zeros((n_freq, window_cols - chunk.shape[1]), dtype=np.float64)
            chunk = np.concatenate([chunk, pad], axis=1)
        stack[f"w{i}"] = chunk

    return VariantConcatStack(
        spectrogram=spectrogram,
        stack=stack,
        prototypes=prototypes,
        copies=copies,
        k_types=k_types,
        width=width,
        gap=gap,
        copies_per_type=copies_per_type,
        seed=seed,
    )
