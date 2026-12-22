"""Fixed-dictionary scan: C per-window pursuit + merge == learn._pursuit; GPU maps == CPU."""

from __future__ import annotations

import numpy as np
import pytest

from analysis.dictionary_learning_limited_overlap.learn import Motif, _explain, _pursuit
from analysis.dictionary_learning_limited_overlap.scan import native

N_ROWS, N_TIME, N_WIN = 24, 90, 5


def _motif(rng, mid, width, *, frozen, n_comp=3, with_mean=True):
    q, _ = np.linalg.qr(rng.standard_normal((N_ROWS * width, n_comp)))
    basis = q.T.reshape(n_comp, N_ROWS, width)
    mean = None
    if with_mean:
        mean = np.abs(rng.standard_normal((N_ROWS, width)))
        mean /= np.linalg.norm(mean) * 1.5
    return Motif(motif_id=mid, data=basis, window_id="t", t_start=0, mean=mean, frozen=frozen)


def _setup(seed=0):
    rng = np.random.default_rng(seed)
    motifs = [
        _motif(rng, 1, 6, frozen=True),
        _motif(rng, 2, 9, frozen=True),
        _motif(rng, 10, 6, frozen=False),
        _motif(rng, 11, 9, frozen=False),
        _motif(rng, 12, 6, frozen=False, with_mean=False),
        _motif(rng, 13, 12, frozen=False),
    ]
    windows = {}
    for w in range(N_WIN):
        spec = np.abs(rng.standard_normal((N_ROWS, N_TIME))) * 0.3
        for m in motifs[2:]:
            for t0 in rng.integers(0, N_TIME - m.width, size=3):
                spec[:, t0 : t0 + m.width] += 3.0 * np.abs(m.basis[0]) + (m.mean if m.mean is not None else 0)
        windows[f"w{w}"] = spec
    return motifs, windows


def _maps(motifs, windows):
    fr = np.full((len(windows), len(motifs), N_TIME), -np.inf)
    en = np.zeros_like(fr)
    for w, key in enumerate(windows):
        for i, m in enumerate(motifs):
            f, e, _ = _explain(windows[key], m, normalize_patches=True)
            fr[w, i, : f.size] = f
            en[w, i, : f.size] = e
    return fr, en


@pytest.mark.parametrize("gap,tau_bg,eps", [(0.0, -1.0, 0.0), (0.02, -0.12, 0.01), (0.05, 0.0, 0.3)])
def test_native_scan_matches_pursuit(gap, tau_bg, eps):
    motifs, windows = _setup()
    counts = {k: np.zeros(N_TIME, dtype=np.int32) for k in windows}
    accept = {m.motif_id for m in motifs if not m.is_length_stats}
    ref = _pursuit(
        motifs, windows, counts, k=1, eps=eps, normalize_patches=True,
        gap=gap, runner_shift=3, accept_ids=accept, tau_bg=tau_bg,
    )
    fr, en = _maps(motifs, windows)
    layout = native.DictLayout.from_motifs(motifs)
    picks = native.scan_windows(fr, en, layout, gap=gap, tau_bg=tau_bg, runner_shift=3, n_threads=2)
    idx = native.merge_block(picks, eps=eps)
    keys = list(windows)
    got = [(keys[picks.window[j]], int(layout.motif_ids[picks.motif[j]]), int(picks.start[j])) for j in idx]
    assert got == [(p.window_id, p.motif_id, p.t_start) for p in ref]
    assert len(ref) > 0
    np.testing.assert_allclose(1.0 - picks.score[idx], [p.unexplained for p in ref], atol=1e-12)


def test_gpu_explain_matches_cpu():
    cp = pytest.importorskip("cupy")
    try:
        if cp.cuda.runtime.getDeviceCount() < 1:
            pytest.skip("no CUDA device")
    except Exception:  # noqa: BLE001
        pytest.skip("no CUDA runtime")
    from analysis.dictionary_learning_limited_overlap.scan import gpu

    motifs, windows = _setup(1)
    fr, en = _maps(motifs, windows)
    ex = gpu.GpuExplainer(motifs, n_time=N_TIME)
    gfr, gen = ex(cp.asarray(np.stack(list(windows.values()))))
    gfr, gen = cp.asnumpy(gfr), cp.asnumpy(gen)
    assert np.array_equal(np.isfinite(fr), np.isfinite(gfr))
    fin = np.isfinite(fr)
    np.testing.assert_allclose(gfr[fin], fr[fin], atol=1e-11)
    np.testing.assert_allclose(gen[fin], en[fin], atol=1e-11)


def test_gpu_whitener_matches_spectro():
    cp = pytest.importorskip("cupy")
    try:
        if cp.cuda.runtime.getDeviceCount() < 1:
            pytest.skip("no CUDA device")
    except Exception:  # noqa: BLE001
        pytest.skip("no CUDA runtime")
    from analysis.dict_HMM.find_songs import spectro
    from analysis.dictionary_learning_limited_overlap.scan import gpu

    n_samples = 40_000
    x = np.random.default_rng(2).standard_normal((3, n_samples)) * 0.1
    wh = gpu.GpuWhitener(64, n_samples)
    assert wh.resample.check_against_scipy() < 1e-12
    got = cp.asnumpy(wh(cp.asarray(x)))
    for i in range(3):
        np.testing.assert_allclose(got[i], spectro.window_spectrogram(x[i], 64), atol=1e-10)
