"""OpenMP per-window pursuit (``c/libscan_window.so``) and the per-block merge.

``learn._pursuit`` is a global greedy over all windows of a block. Counts are
per window, so each window's pick sequence is independent; the global order is
those sequences merged by descending score (ties: earlier window first). The
eps stop (relative to the first accepted energy of the block) is applied on the
merged order, then the ``tau`` acceptance filter.
"""

from __future__ import annotations

import ctypes
from dataclasses import dataclass
from pathlib import Path

import numpy as np

_LIB_PATH = Path(__file__).resolve().parents[1] / "c" / "libscan_window.so"
_LIB: ctypes.CDLL | None = None

_D = ctypes.POINTER(ctypes.c_double)
_I = ctypes.POINTER(ctypes.c_int)
_U8 = ctypes.POINTER(ctypes.c_ubyte)


def _lib() -> ctypes.CDLL:
    global _LIB
    if _LIB is None:
        if not _LIB_PATH.is_file():
            raise FileNotFoundError(
                f"{_LIB_PATH} missing; run make -C {_LIB_PATH.parent}"
            )
        lib = ctypes.CDLL(str(_LIB_PATH))
        lib.scan_windows.argtypes = [
            _D, _D, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            _I, _U8, _I,
            ctypes.c_double, ctypes.c_double, ctypes.c_int,
            ctypes.c_int, ctypes.c_int,
            _I, _I, _I, _D, _D, _D, _D,
        ]
        lib.scan_windows.restype = ctypes.c_int
        _LIB = lib
    return _LIB


@dataclass(frozen=True)
class DictLayout:
    """Per-motif arrays the C scan needs (row order = motif order)."""

    motif_ids: np.ndarray  # int64 (M,)
    widths: np.ndarray  # int32 (M,)
    is_bg: np.ndarray  # uint8 (M,)
    bg_row: np.ndarray  # int32 (M,), same-width background row or -1

    @classmethod
    def from_motifs(cls, motifs) -> "DictLayout":
        widths = np.array([int(m.width) for m in motifs], dtype=np.int32)
        is_bg = np.array([bool(m.is_length_stats) for m in motifs], dtype=np.uint8)
        bg_for_width: dict[int, int] = {}
        for i, m in enumerate(motifs):
            if m.is_length_stats:
                bg_for_width[int(m.width)] = i  # last wins, as in learn
        bg_row = np.array(
            [-1 if is_bg[i] else bg_for_width.get(int(widths[i]), -1) for i in range(len(motifs))],
            dtype=np.int32,
        )
        ids = np.array([int(m.motif_id) for m in motifs], dtype=np.int64)
        return cls(motif_ids=ids, widths=widths, is_bg=is_bg, bg_row=bg_row)


@dataclass
class WindowPicks:
    """Concatenated per-window greedy sequences (before eps / tau)."""

    window: np.ndarray  # int32
    rank: np.ndarray  # int32, position within the window's sequence
    motif: np.ndarray  # int32 row index
    start: np.ndarray  # int32
    score: np.ndarray  # float64 explained fraction
    energy: np.ndarray  # float64 explained energy (eps test)
    gap: np.ndarray  # float64 (NaN = undefined)
    div: np.ndarray  # float64


def scan_windows(
    frac: np.ndarray,
    expl: np.ndarray,
    layout: DictLayout,
    *,
    gap: float,
    tau_bg: float,
    runner_shift: int,
    n_threads: int = 1,
) -> WindowPicks:
    """Run the per-window masks + greedy on ``(n_win, n_motifs, n_time)`` maps."""
    frac = np.ascontiguousarray(frac, dtype=np.float64)
    expl = np.ascontiguousarray(expl, dtype=np.float64)
    if frac.ndim != 3 or frac.shape != expl.shape:
        raise ValueError(f"frac/expl must be matching 3-D arrays, got {frac.shape} {expl.shape}")
    n_win, n_motifs, n_time = frac.shape
    if n_motifs != layout.widths.size:
        raise ValueError(f"maps have {n_motifs} motifs, layout has {layout.widths.size}")
    max_out = max(1, n_time)
    out_n = np.zeros(n_win, dtype=np.int32)
    o_m = np.empty((n_win, max_out), dtype=np.int32)
    o_t = np.empty((n_win, max_out), dtype=np.int32)
    o_s = np.empty((n_win, max_out), dtype=np.float64)
    o_e = np.empty((n_win, max_out), dtype=np.float64)
    o_g = np.empty((n_win, max_out), dtype=np.float64)
    o_d = np.empty((n_win, max_out), dtype=np.float64)
    rc = _lib().scan_windows(
        frac.ctypes.data_as(_D), expl.ctypes.data_as(_D),
        n_win, n_motifs, n_time,
        layout.widths.ctypes.data_as(_I), layout.is_bg.ctypes.data_as(_U8),
        layout.bg_row.ctypes.data_as(_I),
        float(gap), float(tau_bg), int(runner_shift),
        max_out, int(max(1, n_threads)),
        out_n.ctypes.data_as(_I), o_m.ctypes.data_as(_I), o_t.ctypes.data_as(_I),
        o_s.ctypes.data_as(_D), o_e.ctypes.data_as(_D),
        o_g.ctypes.data_as(_D), o_d.ctypes.data_as(_D),
    )
    if rc != 0:
        raise MemoryError("scan_windows: allocation failed")
    keep = np.arange(max_out)[None, :] < out_n[:, None]
    win = np.broadcast_to(np.arange(n_win, dtype=np.int32)[:, None], keep.shape)
    rank = np.broadcast_to(np.arange(max_out, dtype=np.int32)[None, :], keep.shape)
    return WindowPicks(
        window=win[keep], rank=rank[keep], motif=o_m[keep], start=o_t[keep],
        score=o_s[keep], energy=o_e[keep], gap=o_g[keep], div=o_d[keep],
    )


def merge_block(picks: WindowPicks, *, eps: float) -> np.ndarray:
    """Indices into ``picks`` accepted by ``_pursuit`` for one block, in order."""
    if picks.score.size == 0:
        return np.zeros(0, dtype=np.int64)
    order = np.lexsort((picks.rank, picks.window, -picks.score))
    energy = picks.energy[order]
    below = np.flatnonzero(energy[1:] < eps * energy[0])
    stop = int(below[0]) + 1 if below.size else order.size
    return order[:stop]
