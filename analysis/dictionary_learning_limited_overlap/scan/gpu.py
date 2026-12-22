"""GPU (CuPy, float64) whitening and explained-fraction maps.

``GpuWhitener`` mirrors ``spectro.window_spectrogram`` (polyphase 5/4 resample
with SciPy's ``resample_poly`` filter, Hamming STFT, shortest-half row mean,
abs relative deviation, 3x3 cross smoothing). ``GpuExplainer`` mirrors
``learn._explain(normalize_patches=True)`` for every motif at once: all
templates are correlated with all windows by one batched complex matmul per
frequency bin.
"""

from __future__ import annotations

from math import gcd

import cupy as cp
import numpy as np
from scipy.fft import next_fast_len
from scipy.signal import firwin, resample_poly

from analysis.dict_HMM.find_songs import spectro


def _resample_filter(up: int, down: int) -> tuple[int, int, np.ndarray, int]:
    """(up, down, padded taps, n_pre_remove) exactly as ``resample_poly`` builds them."""
    g = gcd(up, down)
    up //= g
    down //= g
    max_rate = max(up, down)
    half_len = 10 * max_rate
    h = firwin(2 * half_len + 1, 1.0 / max_rate, window=("kaiser", 5.0)) * up
    n_pre_pad = down - half_len % down
    n_pre_remove = (half_len + n_pre_pad) // down
    h = np.concatenate([np.zeros(n_pre_pad), h])
    return up, down, h, n_pre_remove


class _Resampler:
    """``y[k] = sum_j h[j] * x_up[(n_pre_remove + k) * down - j]`` by output phase."""

    def __init__(self, n_in: int, up: int, down: int):
        self.up, self.down, h, n_pre_remove = _resample_filter(up, down)
        up, down = self.up, self.down
        self.n_in = n_in
        n_out = n_in * up
        self.n_out = n_out // down + bool(n_out % down)
        self.phases: list[tuple[int, int, list[tuple[float, int]]]] = []
        lo, hi = 0, 0
        for r in range(min(up, self.n_out)):
            n_q = len(range(r, self.n_out, up))
            m_r = (n_pre_remove + r) * down
            taps = []
            for j, hj in enumerate(h):
                if hj == 0.0 or (m_r - j) % up:
                    continue
                base = (m_r - j) // up
                taps.append((float(hj), base))
                lo = min(lo, base)
                hi = max(hi, base + down * (n_q - 1))
            self.phases.append((r, n_q, taps))
        self.pad_left = -lo
        self.pad_right = max(0, hi - (n_in - 1))

    def __call__(self, x: cp.ndarray) -> cp.ndarray:
        b = x.shape[0]
        xp = cp.zeros((b, self.pad_left + self.n_in + self.pad_right), dtype=cp.float64)
        xp[:, self.pad_left : self.pad_left + self.n_in] = x
        y = cp.zeros((b, self.n_out), dtype=cp.float64)
        d = self.down
        for r, n_q, taps in self.phases:
            acc = cp.zeros((b, n_q), dtype=cp.float64)
            for hj, base in taps:
                s = self.pad_left + base
                acc += hj * xp[:, s : s + d * (n_q - 1) + 1 : d]
            y[:, r :: self.up] = acc
        return y

    def check_against_scipy(self, rng_seed: int = 0) -> float:
        x = np.random.default_rng(rng_seed).standard_normal((1, self.n_in))
        ref = resample_poly(x[0], self.up, self.down)
        got = cp.asnumpy(self(cp.asarray(x)))[0]
        return float(np.max(np.abs(got - ref)) / max(1e-30, np.max(np.abs(ref))))


class GpuWhitener:
    """Batch of raw 75 s windows (float64, source rate) -> whitened ``(B, rows, T)``."""

    def __init__(self, n_rows: int, window_samples: int, *, batch: int = 16):
        self.n_rows = int(n_rows)
        self.batch = int(batch)
        g = gcd(spectro.SOURCE_RATE, spectro.RATE)
        self.resample = _Resampler(window_samples, spectro.RATE // g, spectro.SOURCE_RATE // g)
        n = self.resample.n_out
        self.n_frames = (n - spectro.FFTL) // spectro.STEP
        self.n_mag = self.n_rows + 1
        self.window = cp.asarray(np.hamming(spectro.FFTL))

    def _shortest_half_mean(self, rows: cp.ndarray) -> cp.ndarray:
        ordered = cp.sort(rows, axis=-1)
        n = ordered.shape[-1] - (ordered.shape[-1] % 2)
        half = n // 2
        spread = ordered[..., half:n] - ordered[..., :half]
        pick = cp.argmin(spread, axis=-1)[..., None]
        low = cp.take_along_axis(ordered, pick, axis=-1)
        high = cp.take_along_axis(ordered, pick + half, axis=-1)
        inside = (rows >= low) & (rows <= high)
        return cp.sum(cp.where(inside, rows, 0.0), axis=-1) / cp.sum(inside, axis=-1)

    def _one_batch(self, x: cp.ndarray) -> cp.ndarray:
        audio = self.resample(x)
        b = audio.shape[0]
        s0, s1 = audio.strides
        frames = cp.lib.stride_tricks.as_strided(
            audio, shape=(b, self.n_frames, spectro.FFTL), strides=(s0, spectro.STEP * s1, s1)
        )
        spec = cp.fft.rfft(frames * self.window, axis=-1)
        first = spectro.FIRST_BIN
        mag = cp.abs(spec[..., first : first + self.n_mag]).transpose(0, 2, 1)
        del spec, frames
        mu = self._shortest_half_mean(mag)[..., None]
        white = cp.abs((mag - mu) / mu)
        out = 4.0 * white
        out[:, 1:, :] += white[:, :-1, :]
        out[:, :-1, :] += white[:, 1:, :]
        out[:, :, 1:] += white[:, :, :-1]
        out[:, :, :-1] += white[:, :, 1:]
        out /= 8.0
        return cp.ascontiguousarray(out[:, : self.n_rows, :])

    def __call__(self, x: cp.ndarray) -> cp.ndarray:
        parts = [self._one_batch(x[i : i + self.batch]) for i in range(0, x.shape[0], self.batch)]
        return parts[0] if len(parts) == 1 else cp.concatenate(parts, axis=0)


class GpuExplainer:
    """All-motif ``_explain(normalize_patches=True)`` for a batch of windows."""

    def __init__(self, motifs, *, n_time: int):
        self.n_time = int(n_time)
        self.n_motifs = len(motifs)
        n_rows = {int(m.n_freq) for m in motifs}
        if len(n_rows) != 1:
            raise ValueError(f"motifs disagree on frequency rows: {sorted(n_rows)}")
        self.n_rows = n_rows.pop()
        self.n_comp = max(int(m.n_components) for m in motifs)
        self.slots = 1 + self.n_comp
        widths = np.array([int(m.width) for m in motifs], dtype=np.int64)
        self.nfft = int(next_fast_len(self.n_time + int(widths.max()) - 1))
        n_freq_bins = self.nfft // 2 + 1
        n_tmpl = self.n_motifs * self.slots

        mean_energy = np.zeros(self.n_motifs)
        mean_coeff = np.zeros((self.n_motifs, self.n_comp))
        self.has_mean = np.zeros(self.n_motifs, dtype=bool)
        tm = cp.empty((n_freq_bins, n_tmpl, self.n_rows), dtype=cp.complex128)
        for i, m in enumerate(motifs):
            w = int(m.width)
            blk = np.zeros((self.slots, self.n_rows, self.nfft))
            if m.mean is not None:
                self.has_mean[i] = True
                blk[0, :, :w] = m.mean[:, ::-1]
                mean_energy[i] = float(np.sum(m.mean * m.mean))
            for c, comp in enumerate(m.basis):
                blk[1 + c, :, :w] = comp[:, ::-1]
                if m.mean is not None:
                    mean_coeff[i, c] = float(np.sum(m.mean * comp))
            f = cp.fft.rfft(cp.asarray(blk), axis=-1)
            tm[:, i * self.slots : (i + 1) * self.slots, :] = f.transpose(2, 0, 1)
        self.tm = tm

        t = np.arange(self.n_time)
        tmpl_w = np.repeat(widths, self.slots)
        self.j_idx = cp.asarray(np.arange(n_tmpl)[:, None])
        self.t_idx = cp.asarray(np.clip(tmpl_w[:, None] - 1 + t[None, :], 0, self.nfft - 1))
        self.e_hi = cp.asarray(np.clip(t[None, :] + widths[:, None], 0, self.n_time))
        self.e_lo = cp.asarray(np.broadcast_to(t[None, :], (self.n_motifs, self.n_time)).copy())
        self.valid = cp.asarray(t[None, :] < (self.n_time - widths[:, None] + 1))
        self.mean_energy = cp.asarray(mean_energy)[None, :, None]
        self.mean_coeff = cp.asarray(mean_coeff)
        self.has_mean_c = cp.asarray(self.has_mean)[None, :, None]

    def __call__(self, spec: cp.ndarray) -> tuple[cp.ndarray, cp.ndarray]:
        """``spec`` (W, rows, T) -> fraction, explained, each (W, M, T); invalid -> -inf / 0."""
        n_win = spec.shape[0]
        s = cp.fft.rfft(spec, n=self.nfft, axis=-1)
        s = cp.ascontiguousarray(s.transpose(2, 1, 0))
        d = cp.matmul(self.tm, s)
        del s
        d = cp.ascontiguousarray(d.transpose(2, 1, 0))
        full = cp.fft.irfft(d, n=self.nfft, axis=-1)
        del d
        dots = full[:, self.j_idx, self.t_idx].reshape(n_win, self.n_motifs, self.slots, self.n_time)
        del full

        column = cp.sum(spec * spec, axis=1)
        cum = cp.concatenate([cp.zeros((n_win, 1)), cp.cumsum(column, axis=1)], axis=1)
        energy = cum[:, self.e_hi] - cum[:, self.e_lo]
        scale = 1.0 / cp.sqrt(cp.maximum(energy, 1e-300))

        centered = 1.0 + self.mean_energy - 2.0 * (dots[:, :, 0, :] * scale)
        projected = cp.zeros_like(scale)
        for c in range(self.n_comp):
            projected += (dots[:, :, 1 + c, :] * scale - self.mean_coeff[None, :, c, None]) ** 2
        explained = cp.where(
            self.has_mean_c, 1.0 - cp.maximum(centered - projected, 0.0), projected
        )
        fraction = cp.where(energy > 0.0, explained, -cp.inf)
        fraction = cp.where(self.valid[None], fraction, -cp.inf)
        explained = cp.where(self.valid[None], explained, 0.0)
        return fraction, explained
