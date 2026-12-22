"""CPU/GPU acceleration for limited-overlap build and refine.

- OpenMP C: gap pre-filter and per-window greedy placement
- Multi-GPU: batched motif explain via ``place.explain``-style FFT packs
- Thread pools: CPU explain for rank-1 / mean-less seeds; window/span fan-out
"""

from __future__ import annotations

import ctypes
import os
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Sequence

import numpy as np

_LIB: ctypes.CDLL | None = None
_LIB_FAILED = False


def _cpu_count() -> int:
    try:
        return max(1, len(os.sched_getaffinity(0)))
    except (AttributeError, OSError):
        return max(1, int(os.cpu_count() or 1))


def _lib() -> ctypes.CDLL | None:
    global _LIB, _LIB_FAILED
    if _LIB is not None:
        return _LIB
    if _LIB_FAILED:
        return None
    path = Path(__file__).resolve().parent / "c" / "libgap_filter.so"
    if not path.is_file():
        _LIB_FAILED = True
        return None
    try:
        lib = ctypes.CDLL(str(path))
        lib.gap_set_threads.argtypes = [ctypes.c_int]
        lib.gap_set_threads.restype = None
        lib.gap_prefilter.argtypes = [
            ctypes.POINTER(ctypes.c_double),
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_double,
            ctypes.c_int,
        ]
        lib.gap_prefilter.restype = None
        lib.greedy_place_window.argtypes = [
            ctypes.POINTER(ctypes.c_double),
            ctypes.POINTER(ctypes.c_double),
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_ubyte),
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_double,
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_double),
            ctypes.POINTER(ctypes.c_double),
            ctypes.c_int,
        ]
        lib.greedy_place_window.restype = ctypes.c_int
        _LIB = lib
        return _LIB
    except OSError:
        _LIB_FAILED = True
        return None


def set_omp_threads(n: int) -> None:
    """Cap OpenMP threads inside the C library (avoid oversubscription)."""
    lib = _lib()
    if lib is not None:
        lib.gap_set_threads(int(max(1, n)))


def gap_prefilter_inplace(
    stacked: np.ndarray,
    *,
    gap: float,
    runner_shift: int,
    is_background: np.ndarray | None = None,
    gap_background: float | None = None,
) -> None:
    """In-place mask starts failing GAP on a (n_motifs, n_time) score map.

    When ``gap_background`` is set, the margin depends on the best nearby
    runner-up type: background runners use ``gap_background``, learned runners
    use ``gap``. Requires ``is_background`` of shape ``(n_motifs,)``.
    """
    if stacked.ndim != 2 or stacked.shape[0] <= 1:
        return
    use_asym = gap_background is not None
    if use_asym:
        if is_background is None:
            raise ValueError("is_background is required when gap_background is set")
        bg = np.asarray(is_background, dtype=bool)
        if bg.shape != (stacked.shape[0],):
            raise ValueError(
                f"is_background shape {bg.shape} != ({stacked.shape[0]},)"
            )
    elif gap <= 0.0:
        return

    arr = np.ascontiguousarray(stacked, dtype=np.float64)
    # Symmetric positive gap: prefer the OpenMP C path.
    if not use_asym and gap > 0.0:
        lib = _lib()
        if lib is not None:
            n_motifs, n_time = arr.shape
            lib.gap_prefilter(
                arr.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
                int(n_motifs),
                int(n_time),
                float(gap),
                int(runner_shift),
            )
            if arr is not stacked:
                stacked[:] = arr
            return

    # NumPy path (symmetric fallback or asymmetric background/learned margins).
    n_motifs, n_time = arr.shape
    rs = int(runner_shift)
    orig = arr.copy()
    if rs > 0:
        padded = np.pad(orig, ((0, 0), (rs, rs)), constant_values=-np.inf)
        views = np.lib.stride_tricks.sliding_window_view(padded, 2 * rs + 1, axis=1)
        dilated = np.max(views, axis=-1)
    else:
        dilated = orig
    for i in range(n_motifs):
        others = np.array(dilated, copy=True)
        others[i] = -np.inf
        runner = np.max(others, axis=0)
        ru_idx = np.argmax(others, axis=0)
        row = arr[i]
        if use_asym:
            thresh = np.where(bg[ru_idx], float(gap_background), float(gap))
        else:
            thresh = float(gap)
        with np.errstate(invalid="ignore"):
            fail = np.isfinite(row) & np.isfinite(runner) & ((row - runner) < thresh)
        row[fail] = -np.inf
    if arr is not stacked:
        stacked[:] = arr


def greedy_place_window(
    fraction: np.ndarray,
    explained: np.ndarray,
    widths: np.ndarray,
    *,
    k_cover: int = 1,
    eps: float = 0.01,
    accept_mask: np.ndarray | None = None,
    max_out: int | None = None,
) -> list[tuple[int, int, float, float]]:
    """Return ``(motif_idx, start, score, energy)`` for one window."""
    frac = np.ascontiguousarray(fraction, dtype=np.float64)
    expl = np.ascontiguousarray(explained, dtype=np.float64)
    w = np.ascontiguousarray(widths, dtype=np.int32)
    n_motifs, n_time = frac.shape
    if max_out is None:
        max_out = max(1, n_time)
    lib = _lib()
    if lib is not None:
        if accept_mask is None:
            mask = np.ones(n_motifs, dtype=np.uint8)
        else:
            mask = np.ascontiguousarray(accept_mask, dtype=np.uint8)
        out_m = np.empty(max_out, dtype=np.int32)
        out_t = np.empty(max_out, dtype=np.int32)
        out_s = np.empty(max_out, dtype=np.float64)
        out_e = np.empty(max_out, dtype=np.float64)
        n = int(
            lib.greedy_place_window(
                frac.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
                expl.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
                w.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                mask.ctypes.data_as(ctypes.POINTER(ctypes.c_ubyte)),
                int(n_motifs),
                int(n_time),
                int(k_cover),
                float(eps),
                out_m.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                out_t.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                out_s.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
                out_e.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
                int(max_out),
            )
        )
        return [
            (int(out_m[i]), int(out_t[i]), float(out_s[i]), float(out_e[i]))
            for i in range(n)
        ]

    # Python fallback matching place.greedy + k-cover / accept_mask
    score = frac.copy()
    if accept_mask is not None:
        for m in range(n_motifs):
            if not accept_mask[m]:
                score[m, :] = -np.inf
    counts = np.zeros(n_time, dtype=np.int32)
    out: list[tuple[int, int, float, float]] = []
    first_energy: float | None = None
    while len(out) < max_out:
        best = -np.inf
        best_m = -1
        best_t = -1
        for m in range(n_motifs):
            width = int(w[m])
            if width < 1 or width > n_time:
                continue
            n_valid = n_time - width + 1
            for t in range(n_valid):
                if np.any(counts[t : t + width] > k_cover - 1):
                    continue
                s = score[m, t]
                if np.isfinite(s) and s > best:
                    best = float(s)
                    best_m = m
                    best_t = t
        if best_m < 0:
            break
        energy = float(expl[best_m, best_t])
        if first_energy is None:
            first_energy = energy
        elif energy < eps * first_energy:
            break
        width = int(w[best_m])
        counts[best_t : best_t + width] += 1
        for m in range(n_motifs):
            wm = int(w[m])
            lo = max(0, best_t - wm + 1)
            hi = min(n_time, best_t + width)
            score[m, lo:hi] = -np.inf
        out.append((best_m, best_t, best, energy))
    return out


def gpu_count() -> int:
    try:
        import cupy as cp

        return int(cp.cuda.runtime.getDeviceCount())
    except Exception:
        return 0


def motifs_to_place_dictionary(motifs: Sequence, *, nfft: int = 1024):
    """Pack Motifs that have a stored mean into ``place.Dictionary`` (on GPU 0)."""
    import cupy as cp
    from analysis.dict_HMM.find_songs import place

    usable = [m for m in motifs if getattr(m, "mean", None) is not None]
    if not usable:
        return None, []
    n_components = max(int(m.n_components) for m in usable)
    ids = [int(m.motif_id) for m in usable]
    widths = np.array([int(m.width) for m in usable], dtype=np.int32)
    mean_energy = []
    mean_coeff = []
    stack = []
    n_rows = int(usable[0].n_freq)
    for motif in usable:
        mean = np.asarray(motif.mean, dtype=np.float64)
        basis = np.asarray(motif.basis, dtype=np.float64)
        if basis.shape[0] < n_components:
            pad = np.zeros((n_components - basis.shape[0],) + basis.shape[1:], dtype=np.float64)
            basis = np.concatenate([basis, pad], axis=0)
        elif basis.shape[0] > n_components:
            basis = basis[:n_components]
        q, _ = np.linalg.qr(basis.reshape(n_components, -1).T, mode="reduced")
        basis = q.T.reshape(n_components, mean.shape[0], mean.shape[1])
        mean_energy.append(float(np.sum(mean * mean)))
        mean_coeff.append(np.einsum("ij,kij->k", mean, basis))
        for template in (mean, *basis):
            padded = np.zeros((n_rows, nfft), dtype=np.float64)
            padded[:, : template.shape[1]] = template[:, ::-1]
            stack.append(np.conj(np.fft.rfft(padded, axis=1)))
    spectra = np.transpose(np.stack(stack), (2, 0, 1)).astype(np.complex64)
    dictionary = place.Dictionary(
        ids=ids,
        widths=widths,
        mean_energy=cp.asarray(mean_energy, dtype=cp.float32),
        mean_coeff=cp.asarray(np.asarray(mean_coeff), dtype=cp.float32),
        spectra=cp.asarray(spectra),
        n_components=n_components,
    )
    return dictionary, usable


def dictionary_on_device(dictionary, device_id: int):
    """Copy a ``place.Dictionary`` onto ``device_id`` (delegates to place cache)."""
    from analysis.dict_HMM.find_songs import place

    return place.dictionary_on_device(dictionary, device_id)


def explain_windows_multi_gpu(
    windows: Sequence[np.ndarray],
    dictionary,
    *,
    normalize: bool = True,
    device_ids: Sequence[int] | None = None,
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Explain each window; fan out across GPUs with threads."""
    from analysis.dict_HMM.find_songs import place

    if not windows:
        return []
    n_gpus = gpu_count()
    if n_gpus <= 0:
        return [place.explain(w, dictionary, normalize=normalize) for w in windows]

    if device_ids is None:
        import os

        env = os.environ.get("PANMP_PLACE_DEVICES", "").strip()
        if env:
            devices = [int(x) % n_gpus for x in env.split(",") if x.strip() != ""]
            devices = devices or [0]
        else:
            # Prefer GPU 0; dual-GPU H2D on PHB topology is usually slower.
            devices = [0]
    else:
        devices = [int(d) % n_gpus for d in device_ids]
        if not devices:
            devices = [0]
    dicts = {d: dictionary_on_device(dictionary, d) for d in sorted(set(devices))}

    results: list[tuple[np.ndarray, np.ndarray] | None] = [None] * len(windows)

    def _job(index: int, window: np.ndarray, device_id: int):
        import cupy as cp

        with cp.cuda.Device(device_id):
            return index, place.explain(
                window, dicts[device_id], normalize=normalize, device_id=device_id
            )

    workers = min(len(windows), max(1, len(dicts)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [
            pool.submit(_job, i, windows[i], devices[i % len(devices)])
            for i in range(len(windows))
        ]
        for fut in as_completed(futs):
            index, pair = fut.result()
            results[index] = pair
    return [(f, e) for f, e in results]  # type: ignore[misc]


def _explain_one_window(args: tuple) -> list[tuple]:
    """Process-pool worker: score every motif on one spectrogram window."""
    motifs, wid, spec, normalize_patches = args
    from analysis.dictionary_learning_limited_overlap.learn import _explain

    out: list[tuple] = []
    for motif in motifs:
        if spec.shape[1] < motif.width:
            continue
        fraction, explained, dots = _explain(
            spec, motif, normalize_patches=normalize_patches
        )
        out.append((motif, wid, fraction, explained, dots))
    return out


def prepare_pursuit_maps(
    motifs: Sequence,
    windows: dict[str, np.ndarray],
    *,
    normalize_patches: bool = True,
    explain_fn=None,
    max_workers: int | None = None,
    prefer_threads: bool = False,
) -> list[tuple]:
    """Build ``(motif, window_id, fraction, explained, dots)`` in parallel.

    Fans out **per window** across CPU processes (FFT releases poorly under the
    GIL). Uses ``learn._explain`` so build/pursuit stays numerically identical
    to the serial path. Set ``prefer_threads=True`` when already inside a
    process pool (avoids nested-fork deadlocks).
    """
    del explain_fn  # workers always import learn._explain (picklable entrypoint)
    motif_list = list(motifs)
    for motif in motif_list:
        for wid, spec in windows.items():
            if spec.shape[0] != motif.n_freq:
                raise ValueError(
                    f"motif {motif.motif_id} has {motif.n_freq} frequency rows, "
                    f"window {wid} has {spec.shape[0]}"
                )

    jobs = [
        (motif_list, wid, np.asarray(spec, dtype=np.float64), normalize_patches)
        for wid, spec in windows.items()
    ]
    if not jobs:
        return []
    workers_cap = _cpu_count() if max_workers is None else max(1, int(max_workers))
    if len(jobs) == 1 or workers_cap <= 1:
        return [row for job in jobs for row in _explain_one_window(job)]

    workers = min(workers_cap, len(jobs))
    if prefer_threads:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            parts = list(pool.map(_explain_one_window, jobs))
    else:
        # Prefer fork on Linux (fast, shared read-only pages); fall back to threads.
        try:
            from multiprocessing import get_context

            ctx = get_context("fork")
            with ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as pool:
                parts = list(pool.map(_explain_one_window, jobs))
        except Exception:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                parts = list(pool.map(_explain_one_window, jobs))
    prepared: list[tuple] = []
    for part in parts:
        prepared.extend(part)
    return prepared
