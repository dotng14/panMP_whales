"""Fast GPU hybrid song-detector pipeline (2023 dictionary + HMM theme model).

Runs ``analysis/dict_HMM/find_songs/c/song_detector`` (~1-2 s per 22h 10 kHz WAV)
and writes:
  - ``panel.bin`` — slim coarse overview (pooled, not C ``--save-spec`` stride)
  - ``spec_tiles/`` — disk cache of full-res 610-frame tiles (filled on demand / pre-warm)
  - ``song_structure.json``, ``decoded_songs.csv``, ``placements_<stem>.csv``

The web viewer always paints the overview (never blank on scroll) and overlays
full-res tiles from ``/spectrogram-slice`` as they arrive.
"""
from __future__ import annotations

import base64
import bisect
import csv
import functools
import json
import os
import re
import struct
import subprocess
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.signal import argrelmin

from analysis.GPL_Python.gpl_outputs import (
    PANEL_VERSION,
    _MAGNITUDE_PERCENTILE,
    _header_padding,
    clip_intensity_percentile,
    display_from_spwhiten,
    read_panel_header,
)
from app.config import BACKEND_DIR

HYBRID_DIR = BACKEND_DIR.parent / "analysis" / "dict_HMM" / "find_songs" / "c"
HYBRID_DETECTOR_BIN = HYBRID_DIR / "song_detector"
HYBRID_MODEL_BIN = HYBRID_DIR / "build" / "song_model.bin"

SOURCE_RATE = 10000
_STAMP_RE = re.compile(r"_(\d{6})_(\d{6})")

# Coarse overview for the base canvas (well under browser canvas limits).
MAX_OVERVIEW_COLS = int(os.environ.get("HYBRID_MAX_OVERVIEW_COLS", "16384"))
# How many leading full-res tiles to compute right after a hybrid job.
PREWARM_TILE_COUNT = int(os.environ.get("HYBRID_PREWARM_TILES", "8"))

# Full-res tile grid (matches frontend SpectrogramCanvas TILE_SEC).
_SLICE_MAX_SPAN_SEC = 600.0
_SLICE_N_ROWS = 736
TILE_FRAMES = 610  # 74.9568 s; a multiple of 5 so 10 kHz tile starts are integers
CONTEXT_FRAMES = 20  # multiple of 5 for the same reason
DISPLAY_VMIN = 0.35
DISPLAY_VMAX = 1.85
_MODEL_HOP_SEC = 1536.0 / 12500.0


def _read_wav_fmt(path: Path) -> tuple[int, int, int, int] | None:
    try:
        with path.open("rb") as f:
            head = f.read(12)
            if len(head) < 12 or head[:4] != b"RIFF" or head[8:12] != b"WAVE":
                return None
            while True:
                chunk = f.read(8)
                if len(chunk) < 8:
                    return None
                name, size = struct.unpack("<4sI", chunk)
                if name == b"fmt ":
                    body = f.read(size)
                    if len(body) < 16:
                        return None
                    audio, channels, rate = struct.unpack("<HHI", body[:8])
                    bits = struct.unpack("<H", body[14:16])[0]
                    return rate, channels, audio, bits
                f.seek(size + (size & 1), 1)
    except OSError:
        return None


def can_run_hybrid(wav_path: Path) -> bool:
    """True when the C/CUDA song_detector + 2023 model are built and the WAV is 10 kHz mono PCM16."""
    if not HYBRID_DETECTOR_BIN.is_file() or not HYBRID_MODEL_BIN.is_file():
        return False
    fmt = _read_wav_fmt(wav_path)
    if fmt is None:
        return False
    rate, channels, audio, bits = fmt
    return rate == SOURCE_RATE and channels == 1 and audio == 1 and bits == 16


def _wav_start_unix(name: str) -> float:
    m = _STAMP_RE.search(name)
    if not m:
        return 0.0
    yy, mm, dd = int(m.group(1)[:2]), int(m.group(1)[2:4]), int(m.group(1)[4:6])
    hh, mi, ss = int(m.group(2)[:2]), int(m.group(2)[2:4]), int(m.group(2)[4:6])
    try:
        return datetime(2000 + yy, mm, dd, hh, mi, ss, tzinfo=timezone.utc).timestamp()
    except ValueError:
        return 0.0


def _wav_n_samples(wav_path: Path) -> int:
    from analysis.dict_HMM.find_songs import spectro  # noqa: PLC0415

    _rate, _offset, n_total = spectro.wav_layout(wav_path)
    return int(n_total)


def _wav_duration_sec(wav_path: Path) -> float:
    return float(_wav_n_samples(wav_path)) / float(SOURCE_RATE)


def _total_frames(wav_path: Path) -> int:
    from analysis.dict_HMM.find_songs import spectro  # noqa: PLC0415

    return max(1, (_wav_n_samples(wav_path) * 5) // 4 // spectro.STEP)


def _overview_strided_magnitudes(wav_path: Path, stride: int) -> np.ndarray:
    """Magnitudes ``(_SLICE_N_ROWS+1, n_cols)`` at frames ``0, stride, 2*stride, ...``.

    Computes only the overview columns (not every full-res frame), so a 22 h
    file at 16 k overview cols stays interactive at job time.
    """
    from scipy.signal import resample_poly  # noqa: PLC0415

    from analysis.dict_HMM.find_songs import spectro  # noqa: PLC0415

    total_frames = _total_frames(wav_path)
    frame_ids = np.arange(0, total_frames, stride, dtype=np.int64)
    n_cols = int(frame_ids.size)
    out = np.zeros((_SLICE_N_ROWS + 1, n_cols), dtype=np.float64)
    if n_cols == 0:
        return out

    ham = np.hamming(spectro.FFTL)
    batch = 512
    for start in range(0, n_cols, batch):
        ids = frame_ids[start : start + batch]
        samp0 = _frame_to_sample_10k(int(ids[0]))
        need_12k = (int(ids[-1]) - int(ids[0])) * spectro.STEP + spectro.FFTL
        count_10k = -(-need_12k * 4 // 5) + 16
        x = _read_10k_samples(wav_path, samp0, count_10k)
        audio = resample_poly(x, 5, 4)
        base = int(ids[0])
        for j, fid in enumerate(ids):
            off = (int(fid) - base) * spectro.STEP
            if off < 0 or off + spectro.FFTL > audio.size:
                continue
            spectrum = np.abs(np.fft.rfft(audio[off : off + spectro.FFTL] * ham))
            out[:, start + j] = spectrum[spectro.FIRST_BIN : spectro.FIRST_BIN + _SLICE_N_ROWS + 1]
    return out


def _write_hybrid_overview_panel(wav_path: Path, output_dir: Path, title: str) -> Path:
    """Write a slim ``panel.bin`` overview by pooling strided full-band frames.

    Uses the same whitening/display scale as full-res tiles so the base canvas
    matches the overlay when tiles load. Not the C ``--save-spec`` subsample.
    """
    from analysis.dict_HMM.find_songs import spectro  # noqa: PLC0415

    total_frames = _total_frames(wav_path)
    stride = max(1, -(-total_frames // MAX_OVERVIEW_COLS))
    mag = _overview_strided_magnitudes(wav_path, stride)  # (N+1, n_cols)
    n_cols = int(mag.shape[1])
    if n_cols < 1:
        mag = np.zeros((_SLICE_N_ROWS + 1, 1), dtype=np.float64)
        n_cols = 1

    # Whitening floors over overview columns that fall in each tile-sized block.
    white = np.zeros((_SLICE_N_ROWS, n_cols), dtype=np.float64)
    cols_per_block = max(1, TILE_FRAMES // stride)
    for c0 in range(0, n_cols, cols_per_block):
        c1 = min(n_cols, c0 + cols_per_block)
        block = mag[:, c0:c1]
        mu = np.maximum(spectro.shortest_half_mean(block), 1e-12)[:, None]
        white[:, c0:c1] = _whiten_with_floor(block, np.broadcast_to(mu, block.shape))

    display = display_from_spwhiten(white)
    display = gaussian_filter(display, sigma=(1.2, 0.7))

    magnitude_u8 = np.clip(
        (display - DISPLAY_VMIN) / (DISPLAY_VMAX - DISPLAY_VMIN) * 255.0, 0, 255
    ).astype(np.uint8)

    energy_raw = display.sum(axis=0).astype(np.float32)
    energy_smooth = gaussian_filter1d(energy_raw, sigma=3).astype(np.float32)
    cutoffs = argrelmin(energy_smooth, order=5)[0].tolist()

    audio_duration_sec = _wav_duration_sec(wav_path)
    freq_lo = float(spectro.FIRST_BIN) * float(spectro.RATE) / float(spectro.FFTL)
    freq_hi = float(spectro.FIRST_BIN + _SLICE_N_ROWS - 1) * float(spectro.RATE) / float(spectro.FFTL)

    header = {
        "panelVersion": PANEL_VERSION,
        "freqBins": int(_SLICE_N_ROWS),
        "timeCols": int(n_cols),
        "cutoffs": cutoffs,
        "title": title,
        "colormap": "jet",
        "brightness": 1.0,
        "normMax": float(DISPLAY_VMAX),
        "audioDurationSec": audio_duration_sec,
        "freqLo": freq_lo,
        "freqHi": freq_hi,
        "overviewStride": int(stride),
        "arrays": [
            {"name": "magnitude", "dtype": "uint8", "length": int(magnitude_u8.size)},
            {"name": "energyRaw", "dtype": "float32", "length": int(energy_raw.size)},
            {"name": "energySmoothed", "dtype": "float32", "length": int(energy_smooth.size)},
        ],
    }

    header_json = json.dumps(header, separators=(",", ":")).encode("utf-8")
    pad = _header_padding(len(header_json))
    panel_path = output_dir / "panel.bin"
    with panel_path.open("wb") as f:
        f.write(struct.pack("<I", len(header_json)))
        f.write(header_json)
        f.write(b"\x00" * pad)
        f.write(magnitude_u8.tobytes())
        f.write(energy_raw.tobytes())
        f.write(energy_smooth.tobytes())
    return panel_path


# Bump whenever the song_structure.json builder changes so cached files rebuild on read.
SONG_STRUCTURE_VERSION = 2


def _build_song_structure_json(
    output_dir: Path,
    wav_name: str,
) -> dict[str, Any]:
    songs: list[dict[str, Any]] = []
    themes: list[dict[str, Any]] = []

    decoded_csv = output_dir / "decoded_songs.csv"
    if decoded_csv.is_file():
        with decoded_csv.open(newline="") as f:
            for row in csv.DictReader(f):
                try:
                    min_margin = float(row["min_margin"])
                    shuffles = int(float(row["shuffles_at_or_above"]))
                    start_sec = float(row["start_sec"])
                    end_sec = float(row["end_sec"])
                except (KeyError, TypeError, ValueError):
                    continue
                # Only conforming windows count as songs, but every decoded window
                # keeps its themes (themes are not dropped with the song filter).
                if min_margin > 0 and shuffles == 0:
                    songs.append({
                        "song": len(songs) + 1,
                        "startSec": start_sec,
                        "endSec": end_sec,
                    })
                try:
                    t_starts = [float(x) for x in row["theme_starts_sec"].split("/")]
                    t_mins = [float(x) for x in row["theme_minutes"].split("/")]
                    for t_idx, (ts, tm) in enumerate(zip(t_starts, t_mins)):
                        if tm > 0:
                            themes.append({
                                "theme": t_idx,
                                "startSec": ts,
                                "endSec": ts + tm * 60.0,
                            })
                except (KeyError, ValueError):
                    pass

    # The span lookup bisects on start times, so both lists must be time-ordered.
    themes.sort(key=lambda t: t["startSec"])
    songs.sort(key=lambda s: s["startSec"])
    for number, song in enumerate(songs, start=1):
        song["song"] = number

    song_starts = [s["startSec"] for s in songs]
    theme_starts = [t["startSec"] for t in themes]

    def _find_span(starts: list[float], spans: list[dict[str, Any]], t: float, key: str) -> int | None:
        if not starts:
            return None
        idx = bisect.bisect_right(starts, t) - 1
        if idx >= 0 and spans[idx]["startSec"] <= t <= spans[idx]["endSec"]:
            return int(spans[idx][key])
        return None

    stem = wav_name.split(".")[0]
    placements_csv = output_dir / f"placements_{stem}.csv"
    units: list[dict[str, Any]] = []
    if placements_csv.is_file():
        with placements_csv.open(newline="") as f:
            for row in csv.DictReader(f):
                try:
                    s_sec = float(row["start_sec"])
                    e_sec = float(row["end_sec"])
                    motif = str(row["motif"])
                except (KeyError, TypeError, ValueError):
                    continue
                mid = 0.5 * (s_sec + e_sec)
                units.append({
                    "motif": motif,
                    "song": _find_span(song_starts, songs, mid, "song"),
                    "theme": _find_span(theme_starts, themes, mid, "theme"),
                    "phraseId": None,
                    "phraseCount": None,
                    "startSec": s_sec,
                    "endSec": e_sec,
                })

    payload = {
        "version": SONG_STRUCTURE_VERSION,
        "wavStartUnix": _wav_start_unix(wav_name),
        "units": units,
        "songs": songs,
        "themes": themes if themes else None,
    }
    try:
        (output_dir / "song_structure.json").write_text(json.dumps(payload))
    except OSError:
        pass
    return payload


def load_or_rebuild_song_structure(output_dir: Path, wav_name: str) -> dict[str, Any] | None:
    """Return cached ``song_structure.json``, rebuilding from ``decoded_songs.csv`` if stale."""
    hybrid_json = output_dir / "song_structure.json"
    cached: dict[str, Any] | None = None
    if hybrid_json.is_file():
        try:
            cached = json.loads(hybrid_json.read_text())
        except (OSError, ValueError):
            cached = None
        if cached is not None and cached.get("version") == SONG_STRUCTURE_VERSION:
            return cached
    if (output_dir / "decoded_songs.csv").is_file():
        return _build_song_structure_json(output_dir, wav_name)
    return cached


def run_hybrid_pipeline(wav_path: Path, output_dir: Path, title: str) -> dict[str, Any]:
    """Run ``song_detector`` (2023 dictionary + HMM) and write overview ``panel.bin`` + structure."""
    output_dir.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [
            str(HYBRID_DETECTOR_BIN),
            str(HYBRID_MODEL_BIN),
            str(output_dir),
            str(wav_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
        raise RuntimeError(f"song_detector failed: {err}")

    _write_hybrid_overview_panel(wav_path, output_dir, title)
    _build_song_structure_json(output_dir, wav_path.name)
    prewarm_hybrid_spec_tiles(wav_path, output_dir, n_tiles=PREWARM_TILE_COUNT)

    return {"jobId": title, "windows": {}, "source": "hybrid_2023"}


# ── On-demand full-resolution spectrogram slices (0.123 s/col) ───────────────
#
# Tiles lie on the 12.5 kHz frame grid: tile k covers frames [k*TILE_FRAMES,
# (k+1)*TILE_FRAMES), so neighbouring tiles share an exact frame boundary.
# Each column depends only on global data, so tiles agree at their edges:
#   * the noise floor (mu) of each row is estimated once per tile-sized block
#     and linearly interpolated across block centres (no step at tile edges);
#   * the colour scale is fixed (no per-tile percentile);
#   * resampling, whitening and smoothing run on a context of CONTEXT_FRAMES
#     on each side, which is then cropped away.


@functools.lru_cache(maxsize=64)
def _read_wav_fmt_cached(wav_path_str: str) -> tuple[int, int, int, int] | None:
    return _read_wav_fmt(Path(wav_path_str))


def _frame_to_sample_10k(frame: int) -> int:
    """10 kHz sample index of the start of a 12.5 kHz frame (exact for frame % 5 == 0)."""
    return frame * 1536 * 4 // 5


def _read_10k_samples(wav_path: Path, start: int, count: int) -> np.ndarray:
    """``count`` samples from ``start`` in [-1, 1); samples outside the file read as silence."""
    from analysis.dict_HMM.find_songs import spectro  # noqa: PLC0415

    _rate, offset, n_total = spectro.wav_layout(wav_path)
    out = np.zeros(count, dtype=np.float64)
    lo, hi = max(0, start), min(n_total, start + count)
    if hi > lo:
        data = np.fromfile(wav_path, dtype="<i2", count=hi - lo, offset=offset + 2 * lo)
        out[lo - start : hi - start] = data / 32768.0
    return out


def _padded_magnitudes(wav_path: Path, first_frame: int, n_frames: int) -> np.ndarray:
    """Magnitudes (rows 0..N, frames) for global frames [first_frame, first_frame + n_frames)."""
    from scipy.signal import resample_poly  # noqa: PLC0415

    from analysis.dict_HMM.find_songs import spectro  # noqa: PLC0415

    need_12k = (n_frames - 1) * spectro.STEP + spectro.FFTL
    count_10k = -(-need_12k * 4 // 5) + 16
    x = _read_10k_samples(wav_path, _frame_to_sample_10k(first_frame), count_10k)
    audio = resample_poly(x, 5, 4)
    frames = np.lib.stride_tricks.sliding_window_view(audio, spectro.FFTL)[:: spectro.STEP][:n_frames]
    spectrum = np.abs(np.fft.rfft(frames * np.hamming(spectro.FFTL), axis=1))
    # Rows 0..N: one extra row above the kept band so the smoothing sees the same neighbour.
    return spectrum[:, spectro.FIRST_BIN : spectro.FIRST_BIN + _SLICE_N_ROWS + 1].T


def _n_blocks(wav_path: Path) -> int:
    from analysis.dict_HMM.find_songs import spectro  # noqa: PLC0415

    _rate, _offset, n_total = spectro.wav_layout(wav_path)
    total_frames = (n_total * 5) // 4 // spectro.STEP
    return max(1, total_frames // TILE_FRAMES)


@functools.lru_cache(maxsize=256)
def _block_floor(wav_str: str, block: int) -> np.ndarray:
    """Per-row noise floor (N+1,) from the frames of one tile-sized block only."""
    from analysis.dict_HMM.find_songs import spectro  # noqa: PLC0415

    wav_path = Path(wav_str)
    block = min(max(block, 0), _n_blocks(wav_path) - 1)
    mag = _padded_magnitudes(
        wav_path,
        block * TILE_FRAMES - CONTEXT_FRAMES,
        TILE_FRAMES + 2 * CONTEXT_FRAMES,
    )
    mu = spectro.shortest_half_mean(mag[:, CONTEXT_FRAMES : CONTEXT_FRAMES + TILE_FRAMES])
    return np.maximum(mu, 1e-12)


def _column_floors(wav_str: str, tile: int, first_frame: int, n_frames: int) -> np.ndarray:
    """Noise floor for every column (N+1, n_frames): linear between block centres."""
    frames = first_frame + np.arange(n_frames)
    block = frames // TILE_FRAMES
    offset = frames - block * TILE_FRAMES
    frac = (offset + 0.5 - TILE_FRAMES / 2) / TILE_FRAMES  # in [-0.5, 0.5)
    partner = np.where(frac < 0, block - 1, block + 1)
    weight = np.abs(frac)

    # Blocks needed: tile-1, tile, tile+1 (the padded frames never reach further).
    stack = np.stack([_block_floor(wav_str, tile + d) for d in (-1, 0, 1)], axis=0)  # (3, N+1)
    idx_block = block - (tile - 1)
    idx_partner = partner - (tile - 1)
    assert idx_block.min() >= 0 and idx_block.max() <= 2
    assert idx_partner.min() >= 0 and idx_partner.max() <= 2
    mu_block = stack[idx_block].T  # (N+1, n_frames)
    mu_partner = stack[idx_partner].T
    return (1.0 - weight) * mu_block + weight * mu_partner


def _whiten_with_floor(mag: np.ndarray, mu: np.ndarray) -> np.ndarray:
    """Same neighbourhood smoothing as ``spectro.whiten``, with a per-column noise floor."""
    white = np.abs((mag - mu) / mu)
    out = 4.0 * white
    out[1:, :] += white[:-1, :]
    out[:-1, :] += white[1:, :]
    out[:, 1:] += white[:, :-1]
    out[:, :-1] += white[:, 1:]
    return (out / 8.0)[:_SLICE_N_ROWS]


@functools.lru_cache(maxsize=160)
def _tile_u8_compute(wav_str: str, tile: int) -> bytes:
    """Colour-mapped uint8 bytes (N, TILE_FRAMES) of one tile, row 0 = lowest frequency."""
    wav_path = Path(wav_str)
    first = tile * TILE_FRAMES - CONTEXT_FRAMES
    n = TILE_FRAMES + 2 * CONTEXT_FRAMES
    mag = _padded_magnitudes(wav_path, first, n)
    mu = _column_floors(wav_str, tile, first, n)
    white = _whiten_with_floor(mag, mu)
    display = display_from_spwhiten(white)
    display = gaussian_filter(display, sigma=(1.2, 0.7))
    u8 = np.clip((display - DISPLAY_VMIN) / (DISPLAY_VMAX - DISPLAY_VMIN) * 255.0, 0, 255)
    cropped = u8[:, CONTEXT_FRAMES : CONTEXT_FRAMES + TILE_FRAMES].astype(np.uint8)
    return np.ascontiguousarray(cropped).tobytes()


def spec_tiles_dir(output_dir: Path) -> Path:
    return output_dir / "spec_tiles"


def _tile_cache_path(cache_dir: Path, tile: int) -> Path:
    return cache_dir / f"tile_{tile}.u8"


def _load_or_compute_tile(wav_str: str, tile: int, cache_dir: Path | None) -> bytes:
    """Return one tile, reading ``spec_tiles/tile_{k}.u8`` when present."""
    expected = _SLICE_N_ROWS * TILE_FRAMES
    if cache_dir is not None:
        path = _tile_cache_path(cache_dir, tile)
        try:
            if path.is_file():
                data = path.read_bytes()
                if len(data) == expected:
                    return data
        except OSError:
            pass

    raw = _tile_u8_compute(wav_str, tile)

    if cache_dir is not None:
        try:
            cache_dir.mkdir(parents=True, exist_ok=True)
            path = _tile_cache_path(cache_dir, tile)
            tmp = path.with_suffix(".u8.tmp")
            tmp.write_bytes(raw)
            tmp.replace(path)
        except OSError:
            pass
    return raw


# Back-compat alias used by repeat-strip stitching.
def _tile_u8(wav_str: str, tile: int) -> bytes:
    return _tile_u8_compute(wav_str, tile)


_TILE_PREWARM_IN_FLIGHT: set[str] = set()
_TILE_PREWARM_LOCK = threading.Lock()


def prewarm_hybrid_spec_tiles(
    wav_path: Path,
    output_dir: Path,
    *,
    n_tiles: int = PREWARM_TILE_COUNT,
) -> None:
    """Pre-compute the first ``n_tiles`` full-res tiles into ``output/spec_tiles/``."""
    if n_tiles <= 0:
        return
    key = str(output_dir)
    with _TILE_PREWARM_LOCK:
        if key in _TILE_PREWARM_IN_FLIGHT:
            return
        _TILE_PREWARM_IN_FLIGHT.add(key)

    cache_dir = spec_tiles_dir(output_dir)
    wav_str = str(wav_path)

    def _worker() -> None:
        try:
            fmt = _read_wav_fmt_cached(wav_str)
            if fmt is None:
                return
            rate, channels, audio_fmt, bits = fmt
            if rate != SOURCE_RATE or channels != 1 or audio_fmt != 1 or bits != 16:
                return
            max_tile = max(0, _n_blocks(wav_path) - 1)
            for k in range(min(n_tiles, max_tile + 1)):
                _load_or_compute_tile(wav_str, k, cache_dir)
        finally:
            with _TILE_PREWARM_LOCK:
                _TILE_PREWARM_IN_FLIGHT.discard(key)

    threading.Thread(
        target=_worker, name=f"prewarm-tiles-{Path(wav_path).stem}", daemon=True
    ).start()


def render_highres_slice(
    wav_path: Path,
    start_sec: float,
    end_sec: float,
    *,
    cache_dir: Path | None = None,
) -> tuple[bytes, int, int, float, float] | None:
    """Return full-res (0.123 s/col) uint8 spectrogram slice for [start_sec, end_sec].

    Returns ``(raw_u8_bytes, freq_bins, time_cols, actual_start_sec, actual_end_sec)``
    or ``None`` if the WAV is not a readable 10 kHz mono PCM16 file.
    When ``cache_dir`` is set, tiles are read/written under that directory.
    """
    from analysis.dict_HMM.find_songs import spectro  # noqa: PLC0415

    wav_str = str(wav_path)
    fmt = _read_wav_fmt_cached(wav_str)
    if fmt is None:
        return None
    rate, channels, audio_fmt, bits = fmt
    if rate != SOURCE_RATE or channels != 1 or audio_fmt != 1 or bits != 16:
        return None

    hop = float(spectro.HOP_SEC)
    g0 = max(0, int(round(float(start_sec) / hop)))
    g1 = max(g0 + 1, int(round(float(end_sec) / hop)))
    g1 = min(g1, g0 + int(_SLICE_MAX_SPAN_SEC / hop))

    k0 = g0 // TILE_FRAMES
    k1 = (g1 - 1) // TILE_FRAMES
    tiles = [
        np.frombuffer(
            _load_or_compute_tile(wav_str, k, cache_dir),
            dtype=np.uint8,
        ).reshape(_SLICE_N_ROWS, TILE_FRAMES)
        for k in range(k0, k1 + 1)
    ]
    full = np.concatenate(tiles, axis=1)
    off = g0 - k0 * TILE_FRAMES
    sl = np.ascontiguousarray(full[:, off : off + (g1 - g0)])
    return sl.tobytes(), _SLICE_N_ROWS, int(sl.shape[1]), g0 * hop, g1 * hop


# ── Repeated Matches from 2023 motif dictionary (matching-pursuit placements) ─

_HYBRID_REPEATS_MAX_PER_MOTIF = 200
_HYBRID_REPEATS_VERSION = 7


@functools.lru_cache(maxsize=4)
def _load_model_averages(mtime: float) -> dict[int, tuple[int, dict[str, Any]]]:
    """Read 2023 motif averages from ``song_model.bin`` -> ``{motif_id: (width_bins, average_dict)}``."""
    _ = mtime
    out: dict[int, tuple[int, dict[str, Any]]] = {}
    with HYBRID_MODEL_BIN.open("rb") as f:
        if f.read(8) != b"SONGMDL1":
            return out
        n_motifs, n_comp, n_rows, _n_themes = struct.unpack("<4i", f.read(16))
        ids = np.frombuffer(f.read(n_motifs * 4), dtype="<i4").tolist()
        widths = np.frombuffer(f.read(n_motifs * 4), dtype="<i4").tolist()
        for mid, w in zip(ids, widths):
            mean_arr = np.frombuffer(f.read(n_rows * w * 8), dtype="<f8").reshape((n_rows, w))
            f.seek(n_comp * n_rows * w * 8, 1)
            clipped, _, _ = clip_intensity_percentile(mean_arr, hi_percentile=_MAGNITUDE_PERCENTILE)
            display = display_from_spwhiten(clipped)
            norm_max = float(np.percentile(display, _MAGNITUDE_PERCENTILE))
            if norm_max <= 0:
                norm_max = 1.0
            u8 = np.clip(display / norm_max * 255.0, 0, 255).astype(np.uint8)
            out[int(mid)] = (
                int(w),
                {
                    "rows": int(n_rows),
                    "cols": int(w),
                    "durationSec": round(w * _MODEL_HOP_SEC, 4),
                    "normMax": norm_max,
                    "magnitude": base64.b64encode(np.ascontiguousarray(u8).tobytes()).decode("ascii"),
                },
            )
    return out


def build_hybrid_repeats(
    output_dir: Path,
    wav_name: str,
    *,
    max_per_motif: int = _HYBRID_REPEATS_MAX_PER_MOTIF,
    wav_path: Path | None = None,
) -> dict[str, Any] | None:
    """Build a ``RepeatMatches`` payload from ``placements_*.csv`` + 2023 ``song_model.bin``.

    Uses slim overview ``panel.bin`` header for sec↔col mapping when present;
    falls back to WAV duration so repeats still work without a monolithic panel.
    """
    stem = Path(wav_name).stem
    placements_csv = output_dir / f"placements_{stem}.csv"
    if not placements_csv.is_file():
        candidates = sorted(output_dir.glob("placements_*.csv"))
        if not candidates:
            return None
        placements_csv = candidates[0]

    time_cols = 0
    audio_duration_sec = 0.0
    panel_path = output_dir / "panel.bin"
    if panel_path.is_file():
        header = read_panel_header(panel_path) or {}
        time_cols = int(header.get("timeCols", 0) or 0)
        audio_duration_sec = float(header.get("audioDurationSec", 0.0) or 0.0)

    if audio_duration_sec <= 0.0 and wav_path is not None and wav_path.is_file():
        try:
            audio_duration_sec = _wav_duration_sec(wav_path)
        except (OSError, ValueError):
            audio_duration_sec = 0.0
    if time_cols <= 0 and audio_duration_sec > 0.0:
        # Virtual overview columns when panel meta is missing.
        total_frames = max(1, int(round(audio_duration_sec / _MODEL_HOP_SEC)))
        stride = max(1, -(-total_frames // MAX_OVERVIEW_COLS))
        time_cols = max(1, -(-total_frames // stride))
    if time_cols <= 0 or audio_duration_sec <= 0.0:
        return None

    averages: dict[int, tuple[int, dict[str, Any]]] = {}
    if HYBRID_MODEL_BIN.is_file():
        averages = _load_model_averages(HYBRID_MODEL_BIN.stat().st_mtime)

    by_motif: dict[int, list[tuple[float, float, float]]] = {}
    with placements_csv.open(newline="") as f:
        for row in csv.DictReader(f):
            try:
                mid = int(row["motif"])
                s0 = float(row["start_sec"])
                s1 = float(row["end_sec"])
                unexp = float(row["unexplained"])
            except (KeyError, ValueError):
                continue
            by_motif.setdefault(mid, []).append((unexp, s0, s1))

    motif_ids = sorted(set(averages.keys()) | set(by_motif.keys()))
    templates: list[dict[str, Any]] = []
    for mid in motif_ids:
        rows = by_motif.get(mid, [])
        # Best matches first (lowest unexplained energy fraction).
        rows.sort(key=lambda r: r[0])
        if max_per_motif > 0 and len(rows) > max_per_motif:
            rows = rows[:max_per_motif]

        chunks: list[dict[str, Any]] = []
        for idx, (unexp, s0, s1) in enumerate(rows):
            c0 = max(0, min(time_cols - 1, int(round(s0 / audio_duration_sec * time_cols))))
            c1 = max(c0 + 1, min(time_cols, int(round(s1 / audio_duration_sec * time_cols))))
            samp0 = max(0, int(round(s0 * SOURCE_RATE)))
            samp1 = max(samp0 + 1, int(round(s1 * SOURCE_RATE)))
            chunks.append({
                "id": f"template-{mid}:{idx}",
                "sourceStartCol": c0,
                "sourceEndCol": c1,
                "sourceStartSample": samp0,
                "sourceEndSample": samp1,
                "windowId": f"w{int(s0 // 75):06d}",
                "windowStartCol": 0,
                "amplitude": 1.0,
                "originalTemplateNumber": mid,
                "stagedTemplateNumber": mid,
                "distanceNorm": max(0.0, min(1.0, unexp)),
            })

        width_bins, avg = averages.get(mid, (None, None))
        templates.append({
            "id": f"template-{mid}",
            "templateNumber": mid,
            "name": f"M{mid}",
            "sourceSegmentId": None,
            "widthBins": width_bins,
            "chunks": chunks,
            "average": avg,
        })

    return {"version": _HYBRID_REPEATS_VERSION, "templates": templates}


_REPEAT_STRIP_MAGIC = b"RSTRP001"
_PREWARM_IN_FLIGHT: set[str] = set()
_PREWARM_LOCK = threading.Lock()


def _repeat_strip_cache_path(output_dir: Path, motif_id: int) -> Path:
    return output_dir / "repeat_strips" / f"motif_{motif_id}.bin"


def _read_cached_repeat_strip(path: Path) -> tuple[bytes, int, int, list[int]] | None:
    if not path.is_file():
        return None
    try:
        data = path.read_bytes()
        if len(data) < 20 or data[:8] != _REPEAT_STRIP_MAGIC:
            return None
        freq_bins, time_cols, n_chunks = struct.unpack("<3i", data[8:20])
        widths_end = 20 + n_chunks * 4
        if len(data) != widths_end + freq_bins * time_cols:
            return None
        widths = list(struct.unpack(f"<{n_chunks}i", data[20:widths_end]))
        return data[widths_end:], freq_bins, time_cols, widths
    except OSError:
        return None


def _write_cached_repeat_strip(
    path: Path, raw_bytes: bytes, freq_bins: int, time_cols: int, widths: list[int]
) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        header = (
            _REPEAT_STRIP_MAGIC
            + struct.pack("<3i", freq_bins, time_cols, len(widths))
            + struct.pack(f"<{len(widths)}i", *widths)
        )
        tmp = path.with_suffix(".bin.tmp")
        tmp.write_bytes(header + raw_bytes)
        tmp.replace(path)
    except OSError:
        pass


def prewarm_hybrid_repeat_strips(
    wav_path: Path, output_dir: Path, wav_name: str, motif_ids: list[int]
) -> None:
    """Pre-compute and disk-cache repeat strips in a background thread."""
    key = str(output_dir)
    with _PREWARM_LOCK:
        if key in _PREWARM_IN_FLIGHT:
            return
        _PREWARM_IN_FLIGHT.add(key)

    def _worker() -> None:
        try:
            for mid in motif_ids:
                if _repeat_strip_cache_path(output_dir, mid).is_file():
                    continue
                render_hybrid_repeat_strip(wav_path, output_dir, wav_name, mid)
        finally:
            with _PREWARM_LOCK:
                _PREWARM_IN_FLIGHT.discard(key)

    threading.Thread(target=_worker, name=f"prewarm-strips-{Path(wav_name).stem}", daemon=True).start()


def render_hybrid_repeat_strip(
    wav_path: Path,
    output_dir: Path,
    wav_name: str,
    motif_id: int,
    *,
    max_chunks: int = _HYBRID_REPEATS_MAX_PER_MOTIF,
) -> tuple[bytes, int, int, list[int]] | None:
    """Stitch full-resolution (0.123 s/col) patches for one 2023 motif from ``_tile_u8``."""
    cache_path = _repeat_strip_cache_path(output_dir, motif_id)
    cached = _read_cached_repeat_strip(cache_path)
    if cached is not None:
        return cached

    from analysis.dict_HMM.find_songs import spectro  # noqa: PLC0415

    wav_str = str(wav_path)
    fmt = _read_wav_fmt_cached(wav_str)
    if fmt is None:
        return None
    rate, channels, audio_fmt, bits = fmt
    if rate != SOURCE_RATE or channels != 1 or audio_fmt != 1 or bits != 16:
        return None

    stem = Path(wav_name).stem
    placements_csv = output_dir / f"placements_{stem}.csv"
    if not placements_csv.is_file():
        candidates = sorted(output_dir.glob("placements_*.csv"))
        if not candidates:
            return None
        placements_csv = candidates[0]

    rows: list[tuple[float, float, float]] = []
    with placements_csv.open(newline="") as f:
        for row in csv.DictReader(f):
            try:
                if int(row["motif"]) != motif_id:
                    continue
                rows.append((float(row["unexplained"]), float(row["start_sec"]), float(row["end_sec"])))
            except (KeyError, ValueError):
                continue

    if not rows:
        return None
    rows.sort(key=lambda r: r[0])
    if max_chunks > 0 and len(rows) > max_chunks:
        rows = rows[:max_chunks]

    hop = float(spectro.HOP_SEC)
    patches: list[np.ndarray] = []
    widths: list[int] = []
    tile_arrays: dict[int, np.ndarray] = {}
    cache_dir = spec_tiles_dir(output_dir)

    for _unexp, s0, s1 in rows:
        g0 = max(0, int(round(s0 / hop)))
        g1 = max(g0 + 1, int(round(s1 / hop)))
        k0 = g0 // TILE_FRAMES
        k1 = (g1 - 1) // TILE_FRAMES
        parts: list[np.ndarray] = []
        for k in range(k0, k1 + 1):
            arr = tile_arrays.get(k)
            if arr is None:
                arr = np.frombuffer(
                    _load_or_compute_tile(wav_str, k, cache_dir),
                    dtype=np.uint8,
                ).reshape(_SLICE_N_ROWS, TILE_FRAMES)
                tile_arrays[k] = arr
            lo = max(0, g0 - k * TILE_FRAMES)
            hi = min(TILE_FRAMES, g1 - k * TILE_FRAMES)
            parts.append(arr[:, lo:hi])
        patch = parts[0] if len(parts) == 1 else np.concatenate(parts, axis=1)
        patches.append(patch)
        widths.append(int(patch.shape[1]))

    stitched = np.ascontiguousarray(np.concatenate(patches, axis=1))
    raw_bytes = stitched.tobytes()
    time_cols = int(stitched.shape[1])
    _write_cached_repeat_strip(cache_path, raw_bytes, _SLICE_N_ROWS, time_cols, widths)
    return raw_bytes, _SLICE_N_ROWS, time_cols, widths


