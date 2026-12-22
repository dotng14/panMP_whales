"""Place the 35-motif dictionary on whitened windows of a 10 kHz recording.

The rule is the one in `02_place_dictionary.md`, applied to the dictionary
rows that a 10 kHz file can represent (below 4.5 kHz). Components are made
orthonormal again after the rows are cut. One pursuit covers 30 windows
(37.5 minutes), the length of the recordings the dictionary was scored on.
"""

from __future__ import annotations

import glob
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import cupy as cp
import numpy as np

import spectro

DICTIONARY = Path(
    "/home/yfreund/whale_processing/result/LeiData/"
    "SOCAL_H_76_230427_014845.x.limited_overlap_k1_w40_pc5_tau04_m8x32_refine2"
)
N_ROWS = 736  # dictionary rows 0..735, 12 Hz to 4.5 kHz
K = 1
EPS = 0.01
TAU = 0.4
GAP = 0.1
RUNNER_SHIFT = 3
CHUNK_WINDOWS = 30
NFFT = 1024


@dataclass
class Dictionary:
    ids: list[int]
    widths: np.ndarray
    mean_energy: cp.ndarray  # (n_motifs,)
    mean_coeff: cp.ndarray  # (n_motifs, n_components)
    spectra: cp.ndarray  # (NFFT/2+1, n_motifs * (1 + n_components), N_ROWS), conjugated
    n_components: int


def load_dictionary(n_rows: int = N_ROWS) -> Dictionary:
    ids = sorted(int(Path(p).stem.split("_")[1]) for p in glob.glob(str(DICTIONARY / "atoms" / "template_*.npy")))
    widths, mean_energy, mean_coeff, stack = [], [], [], []
    n_components = 0
    for motif_id in ids:
        components = np.load(DICTIONARY / "atoms" / f"template_{motif_id:03d}.npy")[:, :n_rows, :].astype(np.float64)
        mean = np.load(DICTIONARY / "atoms" / f"mean_{motif_id:03d}.npy")[:n_rows, :].astype(np.float64)
        n_components, _rows, width = components.shape
        flat, _ = np.linalg.qr(components.reshape(n_components, -1).T)
        basis = flat.T.reshape(n_components, n_rows, width)
        widths.append(width)
        mean_energy.append(float(np.sum(mean * mean)))
        mean_coeff.append([float(np.sum(mean * b)) for b in basis])
        for template in (mean, *basis):
            padded = np.zeros((n_rows, NFFT))
            padded[:, :width] = template
            stack.append(np.conj(np.fft.rfft(padded, axis=1)))
    spectra = np.transpose(np.stack(stack), (2, 0, 1))  # (omega, template, row)
    return Dictionary(
        ids=ids,
        widths=np.array(widths),
        mean_energy=cp.asarray(mean_energy),
        mean_coeff=cp.asarray(mean_coeff),
        spectra=cp.asarray(spectra),
        n_components=n_components,
    )


_DEVICE_DICT_CACHE: dict[tuple[int, int], Dictionary] = {}


def dictionary_on_device(dictionary: Dictionary, device_id: int) -> Dictionary:
    """Copy dictionary CuPy buffers onto ``device_id`` (cached per object/device)."""
    key = (id(dictionary), int(device_id))
    cached = _DEVICE_DICT_CACHE.get(key)
    if cached is not None:
        return cached
    with cp.cuda.Device(int(device_id)):
        cloned = Dictionary(
            ids=list(dictionary.ids),
            widths=np.asarray(dictionary.widths),
            mean_energy=cp.asarray(cp.asnumpy(dictionary.mean_energy)),
            mean_coeff=cp.asarray(cp.asnumpy(dictionary.mean_coeff)),
            spectra=cp.asarray(cp.asnumpy(dictionary.spectra)),
            n_components=int(dictionary.n_components),
        )
    _DEVICE_DICT_CACHE[key] = cloned
    # Bound cache growth from refine rebuilds.
    if len(_DEVICE_DICT_CACHE) > 16:
        for old_key in list(_DEVICE_DICT_CACHE.keys())[:8]:
            _DEVICE_DICT_CACHE.pop(old_key, None)
    return cloned


def _explain_cupy(
    window: np.ndarray,
    dictionary: Dictionary,
    *,
    normalize: bool = True,
) -> tuple[cp.ndarray, cp.ndarray]:
    """Device-side explain maps (caller sets the CuPy device)."""
    spec = cp.asarray(window)
    n_time = int(spec.shape[1])
    transform = cp.fft.rfft(spec, n=NFFT, axis=1)  # (row, omega)
    product = cp.matmul(dictionary.spectra, transform.T[:, :, None])[:, :, 0]  # (omega, template)
    dots = cp.fft.irfft(product.T, n=NFFT, axis=1)[:, :n_time]
    per = 1 + dictionary.n_components
    dots = dots.reshape(len(dictionary.ids), per, n_time)
    column = cp.concatenate([cp.zeros(1), cp.cumsum(cp.sum(spec * spec, axis=0))])
    fraction = cp.full((len(dictionary.ids), n_time), -cp.inf)
    explained = cp.zeros((len(dictionary.ids), n_time))
    for index, width in enumerate(dictionary.widths):
        n_valid = n_time - int(width) + 1
        energy = column[int(width) : int(width) + n_valid] - column[:n_valid]
        if normalize:
            scale = 1.0 / cp.sqrt(cp.maximum(energy, 1e-300))
            mean_dots = dots[index, 0, :n_valid] * scale
            comp_dots = dots[index, 1:, :n_valid] * scale
            centered = 1.0 + dictionary.mean_energy[index] - 2.0 * mean_dots
            projected = cp.sum((comp_dots - dictionary.mean_coeff[index][:, None]) ** 2, axis=0)
            residual = cp.maximum(centered - projected, 0.0)
            gain = 1.0 - residual
            explained[index, :n_valid] = gain
            fraction[index, :n_valid] = cp.where(energy > 0.0, gain, -cp.inf)
        else:
            centered = energy + dictionary.mean_energy[index] - 2.0 * dots[index, 0, :n_valid]
            projected = cp.sum(
                (dots[index, 1:, :n_valid] - dictionary.mean_coeff[index][:, None]) ** 2, axis=0
            )
            residual = cp.maximum(centered - projected, 0.0)
            gain = energy - residual
            explained[index, :n_valid] = gain
            fraction[index, :n_valid] = cp.where(
                energy > 0.0, gain / cp.maximum(energy, 1e-300), -cp.inf
            )
    return fraction, explained


def explain(
    window: np.ndarray,
    dictionary: Dictionary,
    *,
    normalize: bool = True,
    device_id: int | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Explained fraction and explained energy, shape (n_motifs, n_time).

    Invalid starts are -inf. ``normalize=True`` (default) unit-normalizes each
    candidate patch before scoring — required for dictionaries trained with
    per-patch normalization. Pass ``normalize=False`` for classic unnormalized
    ``scan_dictionary`` atoms.
    """
    if device_id is None:
        fraction, explained = _explain_cupy(window, dictionary, normalize=normalize)
    else:
        with cp.cuda.Device(int(device_id)):
            fraction, explained = _explain_cupy(window, dictionary, normalize=normalize)
    return cp.asnumpy(fraction), cp.asnumpy(explained)


def explain_windows(
    windows: list[np.ndarray],
    dictionary: Dictionary,
    *,
    normalize: bool = True,
    device_ids: list[int] | None = None,
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Explain many windows, overlapping compute across GPUs via CUDA streams.

    Each device gets a non-blocking stream. Host→device copies and FFTs are
    enqueued without synchronizing per window; a single sync+D2H happens at the
    end per device. This keeps both GPUs busy without Python-thread CuPy fights.
    """
    if not windows:
        return []
    n_gpus = int(cp.cuda.runtime.getDeviceCount())
    if device_ids is None:
        devices = list(range(max(1, n_gpus)))
    else:
        devices = [int(d) % max(1, n_gpus) for d in device_ids] or [0]
    dicts = {d: dictionary_on_device(dictionary, d) for d in sorted(set(devices))}

    # Per-device worklists of (index, window)
    buckets: dict[int, list[tuple[int, np.ndarray]]] = {d: [] for d in devices}
    for i, window in enumerate(windows):
        buckets[devices[i % len(devices)]].append((i, window))

    results: list[tuple[np.ndarray, np.ndarray] | None] = [None] * len(windows)

    def _run_device(device_id: int, jobs: list[tuple[int, np.ndarray]]) -> None:
        if not jobs:
            return
        dct = dicts[device_id]
        with cp.cuda.Device(device_id):
            stream = cp.cuda.Stream(non_blocking=True)
            staged: list[tuple[int, cp.ndarray, cp.ndarray]] = []
            with stream:
                for index, window in jobs:
                    frac_g, expl_g = _explain_cupy(window, dct, normalize=normalize)
                    staged.append((index, frac_g, expl_g))
            stream.synchronize()
            for index, frac_g, expl_g in staged:
                results[index] = (cp.asnumpy(frac_g), cp.asnumpy(expl_g))

    if len(devices) == 1:
        _run_device(devices[0], buckets[devices[0]])
    else:
        with ThreadPoolExecutor(max_workers=len(devices)) as pool:
            futs = [pool.submit(_run_device, d, buckets[d]) for d in devices]
            for fut in futs:
                fut.result()
    return [(f, e) for f, e in results]  # type: ignore[misc]


def greedy(fraction: np.ndarray, explained: np.ndarray, widths: np.ndarray) -> list[tuple[float, float, int, int]]:
    """Placements of one window in the order pursuit accepts them: (fraction, energy, motif index, start)."""
    score = fraction.copy()
    n_time = score.shape[1]
    out = []
    while True:
        flat = int(np.argmax(score))
        motif, start = divmod(flat, n_time)
        best = score[motif, start]
        if not np.isfinite(best):
            return out
        out.append((float(best), float(explained[motif, start]), motif, start))
        end = start + int(widths[motif])
        for other, width in enumerate(widths):
            score[other, max(0, start - int(width) + 1) : end] = -np.inf


def _runner_up_score(fraction: np.ndarray, motif: int, start: int, runner_shift: int = RUNNER_SHIFT) -> float:
    """Best explained fraction of any other motif near ``start``."""
    n_cols = fraction.shape[1]
    lo = max(0, start - runner_shift)
    hi = min(n_cols, start + runner_shift + 1)
    local_best = np.max(fraction[:, lo:hi], axis=1).astype(np.float64)
    local_best[motif] = -np.inf
    ru = float(np.max(local_best)) if local_best.size else float("-inf")
    return ru


def place_chunk(
    windows: list[np.ndarray],
    dictionary: Dictionary,
    *,
    normalize: bool = True,
    gap: float = GAP,
    runner_shift: int = RUNNER_SHIFT,
    device_ids: list[int] | None = None,
    cpu_workers: int | None = None,
) -> list[tuple[int, int, int, float]]:
    """Kept placements of one pursuit: (window index, motif id, start column, unexplained).

    A placement is kept only when unexplained ≤ TAU and the winner beats the
    ±``runner_shift`` runner-up by at least ``gap``.

    Explains run on the pinned GPU(s); gap/greedy use OpenMP C across
    ``cpu_workers`` threads. Pass ``device_ids=[g]`` to pin work to one GPU.
    """
    if not windows:
        return []

    try:
        from analysis.dictionary_learning_limited_overlap import accel
    except Exception:  # pragma: no cover - import path issues in some CLIs
        accel = None

    n_gpus = int(cp.cuda.runtime.getDeviceCount())
    if device_ids is None:
        # Default GPU 0: on PHB-connected cards, concurrent H2D to both GPUs is
        # slower. Opt in with device_ids=[0,1] or PANMP_PLACE_DEVICES=0,1.
        import os

        env = os.environ.get("PANMP_PLACE_DEVICES", "").strip()
        if env:
            devices = [int(x) % max(1, n_gpus) for x in env.split(",") if x.strip() != ""]
            devices = devices or [0]
        else:
            devices = [0]
    else:
        devices = [int(d) % max(1, n_gpus) for d in device_ids] or [0]

    widths = np.asarray(dictionary.widths)
    explained_maps = explain_windows(
        windows, dictionary, normalize=normalize, device_ids=devices
    )
    fracs = [pair[0] for pair in explained_maps]
    expls = [pair[1] for pair in explained_maps]

    def _cpu_one(index: int):
        fraction = fracs[index]
        explained = expls[index]
        assert fraction is not None and explained is not None
        if accel is not None and gap > 0.0 and fraction.shape[0] > 1:
            accel.gap_prefilter_inplace(fraction, gap=gap, runner_shift=runner_shift)
        if accel is not None:
            # eps=0: collect all non-overlapping hits; EPS is applied globally below.
            placed = accel.greedy_place_window(
                fraction, explained, widths, k_cover=K, eps=0.0
            )
            return [
                (score, energy, index, motif, start)
                for motif, start, score, energy in placed
            ]
        return [
            (score, energy, index, motif, start)
            for score, energy, motif, start in greedy(fraction, explained, widths)
        ]

    candidates = []
    n_cpu = _cpu_workers() if cpu_workers is None else max(1, int(cpu_workers))
    n_cpu = min(len(windows), n_cpu)
    if accel is not None:
        # Prefer OpenMP inside C for gap/greedy; keep Python workers modest.
        omp = max(1, _cpu_workers() // max(1, n_cpu))
        accel.set_omp_threads(omp)
    if n_cpu <= 1:
        for i in range(len(windows)):
            candidates.extend(_cpu_one(i))
    else:
        with ThreadPoolExecutor(max_workers=n_cpu) as pool:
            for rows in pool.map(_cpu_one, range(len(windows))):
                candidates.extend(rows)

    candidates.sort(key=lambda row: -row[0])
    kept = []
    first_energy = None
    for score, energy, index, motif, start in candidates:
        if first_energy is None:
            first_energy = energy
        elif energy < EPS * first_energy:
            break
        if 1.0 - score > TAU:
            continue
        # GAP already pre-masked when accel is available; keep a cheap check for fallback.
        if accel is None and gap > 0.0:
            runner = _runner_up_score(fracs[index], int(motif), int(start), runner_shift=runner_shift)
            if np.isfinite(runner) and (score - runner) < gap:
                continue
        kept.append((index, dictionary.ids[motif], start, 1.0 - score))
    return kept


def _cpu_workers() -> int:
    import os

    try:
        return max(1, len(os.sched_getaffinity(0)))
    except (AttributeError, OSError):
        return max(1, int(os.cpu_count() or 1))


def place_span(
    wav: Path,
    start_sec: float,
    n_windows: int,
    dictionary: Dictionary,
    *,
    normalize: bool = True,
):
    """Rows (motif id, start seconds from the file start, end seconds, unexplained)."""
    rows = []
    for first in range(0, n_windows, CHUNK_WINDOWS):
        count = min(CHUNK_WINDOWS, n_windows - first)
        chunk_start = start_sec + first * spectro.WINDOW_SEC
        audio = spectro.read_seconds(wav, chunk_start, count * spectro.WINDOW_SEC)
        size = spectro.WINDOW_SEC * spectro.SOURCE_RATE
        windows = [
            spectro.window_spectrogram(audio[i * size : (i + 1) * size], N_ROWS)
            for i in range(audio.size // size)
        ]
        for index, motif_id, column, unexplained in place_chunk(
            windows, dictionary, normalize=normalize
        ):
            begin = chunk_start + index * spectro.WINDOW_SEC + column * spectro.HOP_SEC
            width = int(dictionary.widths[dictionary.ids.index(motif_id)])
            rows.append((motif_id, begin, begin + width * spectro.HOP_SEC, unexplained))
    rows.sort(key=lambda row: row[1])
    return rows
