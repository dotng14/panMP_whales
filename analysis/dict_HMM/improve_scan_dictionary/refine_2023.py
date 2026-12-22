#!/usr/bin/env python3
"""Select 10 well-separated 45-minute spans in 2023 with many whale songs,
and run 2 iterations of dictionary refinement on `scan_dictionary`.

Outputs (under results/):
  - selected_2023_spans.csv
  - before_dict/           (baseline 10 kHz-truncated scan_dictionary, float32)
  - after_dict_iter1/      (after refinement iteration 1, float32)
  - after_dict_iter2/      (after refinement iteration 2, float32)
  - refinement_metrics.json
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import cupy as cp
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
FIND_SONGS = REPO_ROOT / "analysis" / "dict_HMM" / "find_songs"
if str(FIND_SONGS) not in sys.path:
    sys.path.insert(0, str(FIND_SONGS))

import place  # noqa: E402
import spectro  # noqa: E402

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
SONGS_CSV = FIND_SONGS / "siteH_all_songs" / "conforming_songs.csv"
SPAN_SEC = 45 * 60  # 2700 s = 36 GPL windows of 75 s
N_WINDOWS = SPAN_SEC // 75
N_SPANS = 10
MIN_SEP_DAYS = 14.0
N_COMPONENTS = 5
N_ROWS = place.N_ROWS  # 736 (12 Hz to 4.5 kHz at 10 kHz)
TAU = place.TAU  # 0.4


def resolve_wav(path_str: str) -> Path:
    p = Path(path_str)
    if p.exists():
        return p
    if path_str.startswith("/mnt/sda/"):
        alt = Path("/mnt/sdb/" + path_str[len("/mnt/sda/"):])
        if alt.exists():
            return alt
    raise FileNotFoundError(f"WAV not found: {path_str}")


def select_10_spans() -> pd.DataFrame:
    """Pick 10 well-separated 45-minute spans in 2023 with high conforming-song counts."""
    df = pd.read_csv(SONGS_CSV)
    df["dt"] = pd.to_datetime(df["start_utc"])
    d23 = df[df["dt"].dt.year == 2023].copy()

    # For each 2023 file, find the 45-minute window with the most conforming songs
    candidates = []
    for wav_path, grp in d23.groupby("wav_path"):
        try:
            real_path = resolve_wav(wav_path)
        except FileNotFoundError:
            continue
        _, rate, n_samples = spectro.wav_layout(real_path)
        dur = n_samples / rate
        if dur < SPAN_SEC:
            continue

        starts = grp["start_sec"].to_numpy(dtype=float)
        ends = grp["end_sec"].to_numpy(dtype=float)
        best_count = -1
        best_start = 0.0
        best_song_sec = 0.0
        # Evaluate candidate 45-min windows anchored at each song start (clamped to file)
        for s0 in starts:
            t0 = max(0.0, min(float(s0) - 60.0, dur - SPAN_SEC))
            t1 = t0 + SPAN_SEC
            ov = np.maximum(0.0, np.minimum(ends, t1) - np.maximum(starts, t0))
            cnt = int(np.sum(ov > 0))
            tot_sec = float(np.sum(ov))
            if (cnt, tot_sec) > (best_count, best_song_sec):
                best_count = cnt
                best_start = t0
                best_song_sec = tot_sec

        # Approximate UTC of the window start
        first_row = grp.iloc[0]
        file_start_utc = pd.to_datetime(first_row["start_utc"]) - pd.to_timedelta(float(first_row["start_sec"]), unit="s")
        span_utc = file_start_utc + pd.to_timedelta(best_start, unit="s")
        candidates.append(
            {
                "wav_path": str(real_path),
                "file": first_row["file"],
                "span_start_utc": span_utc,
                "start_sec": round(best_start, 2),
                "n_songs": best_count,
                "song_sec_in_span": round(best_song_sec, 1),
            }
        )

    cand_df = pd.DataFrame(candidates).sort_values(
        ["n_songs", "song_sec_in_span"], ascending=[False, False]
    )

    # Greedy selection enforcing >= MIN_SEP_DAYS separation
    chosen = []
    for _, row in cand_df.iterrows():
        t = row["span_start_utc"]
        if all(abs((t - c["span_start_utc"]).total_seconds()) >= MIN_SEP_DAYS * 86400 for c in chosen):
            chosen.append(row.to_dict())
            if len(chosen) == N_SPANS:
                break

    out_df = pd.DataFrame(chosen).sort_values("span_start_utc").reset_index(drop=True)
    out_df["span_id"] = np.arange(len(out_df))
    return out_df


def build_gpu_dict(ids: list[int], means: list[np.ndarray], comps: list[np.ndarray]) -> place.Dictionary:
    """Pack (means, comps) into place.Dictionary for GPU pursuit."""
    widths = np.array([m.shape[1] for m in means], dtype=np.int32)
    n_components = comps[0].shape[0]
    mean_energy = []
    mean_coeff = []
    stack = []
    for mean, comp in zip(means, comps):
        # Ensure orthonormal components
        q, _ = np.linalg.qr(comp.reshape(n_components, -1).T, mode="reduced")
        comp = q.T.reshape(n_components, mean.shape[0], mean.shape[1]).astype(np.float64)
        mean = mean.astype(np.float64)
        mean_energy.append(float(np.sum(mean * mean)))
        mean_coeff.append(np.einsum("ij,kij->k", mean, comp))
        stack.append(mean)
        stack.extend(comp)

    rev = np.stack([np.pad(a[:, ::-1], ((0, 0), (0, place.NFFT - a.shape[1]))) for a in stack])
    spectra = np.conj(np.fft.rfft(rev, axis=2)).transpose(2, 0, 1).astype(np.complex64)
    return place.Dictionary(
        ids=list(ids),
        widths=widths,
        mean_energy=cp.asarray(mean_energy, dtype=cp.float32),
        mean_coeff=cp.asarray(mean_coeff, dtype=cp.float32),
        spectra=cp.asarray(spectra),
        n_components=n_components,
    )


def load_baseline_atoms() -> tuple[list[int], list[np.ndarray], list[np.ndarray]]:
    d = place.DICTIONARY / "atoms"
    ids = sorted(int(p.stem.split("_")[1]) for p in d.glob("template_*.npy"))
    means, comps = [], []
    for mid in ids:
        mean = np.load(d / f"mean_{mid:03d}.npy")[:N_ROWS].astype(np.float64)
        comp = np.load(d / f"template_{mid:03d}.npy")[:, :N_ROWS].astype(np.float64)
        q, _ = np.linalg.qr(comp.reshape(comp.shape[0], -1).T, mode="reduced")
        comp = q.T.reshape(comp.shape)
        means.append(mean)
        comps.append(comp)
    return ids, means, comps


def save_atoms(out_dir: Path, ids: list[int], means: list[np.ndarray], comps: list[np.ndarray]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for mid, m, c in zip(ids, means, comps):
        np.save(out_dir / f"mean_{mid:03d}.npy", m.astype(np.float32))
        np.save(out_dir / f"template_{mid:03d}.npy", c.astype(np.float32))


def rebuild_motif(patches: np.ndarray, n_components: int) -> tuple[np.ndarray, np.ndarray]:
    """Rebuild mean + top n_components orthonormal PCs from patches (N, n_freq, width)."""
    n_p, n_freq, width = patches.shape
    mean = patches.mean(axis=0)
    flat = (patches - mean[None, :, :]).reshape(n_p, -1)
    # Gram matrix eigendecomposition (N x N), matching 01_build_dictionary.md
    gram = flat @ flat.T
    evals, evecs = np.linalg.eigh(gram)
    order = np.argsort(evals)[::-1]
    k = min(n_components, n_p)
    comps = []
    mean_flat = mean.ravel()
    for idx in order[:k]:
        if evals[idx] <= 1e-12:
            break
        v = flat.T @ evecs[:, idx]
        norm = np.linalg.norm(v)
        if norm <= 1e-12:
            continue
        v /= norm
        if np.dot(v, mean_flat) < 0:
            v = -v
        comps.append(v)
    # Pad with orthogonalized random/mean vectors if fewer than n_components
    if len(comps) == 0:
        m_norm = np.linalg.norm(mean_flat)
        comps.append(mean_flat / m_norm if m_norm > 0 else np.zeros_like(mean_flat))
    while len(comps) < n_components:
        comps.append(np.zeros_like(mean_flat))
    comp_arr = np.stack(comps, axis=0)
    # Orthonormalize non-zero rows
    nz = np.linalg.norm(comp_arr, axis=1) > 1e-12
    if np.any(nz):
        q, _ = np.linalg.qr(comp_arr[nz].T, mode="reduced")
        comp_arr[nz] = q.T
    return mean, comp_arr.reshape(n_components, n_freq, width)


def explain_gpu(
    window: np.ndarray,
    dictionary: place.Dictionary,
    *,
    normalize: bool = True,
) -> tuple[np.ndarray, np.ndarray]:
    """Per-motif explained-energy maps; delegates to ``place.explain``."""
    return place.explain(window, dictionary, normalize=normalize)


def place_chunk(
    windows: list[np.ndarray],
    dictionary: place.Dictionary,
    *,
    normalize: bool = True,
    device_ids: list[int] | None = None,
    cpu_workers: int | None = None,
) -> list[tuple[int, int, int, float]]:
    """Greedy limited-overlap placement on one span's windows."""
    return place.place_chunk(
        windows,
        dictionary,
        normalize=normalize,
        device_ids=device_ids,
        cpu_workers=cpu_workers,
    )


def run_placement(
    all_windows: list[list[np.ndarray]],
    gpu_dict: place.Dictionary,
    *,
    normalize: bool = True,
):
    """Run placement on each span.

    ``normalize=True`` (default) uses per-patch unit normalization — required for
    dictionaries trained with normalized limited-overlap learning (e.g.
    ``norm_expanded_20``). Pass ``normalize=False`` for classic unnormalized
    ``scan_dictionary`` atoms.

    Each span's windows are scored with ``place_chunk`` (multi-GPU streamed
    explain + OpenMP C gap/greedy). Spans run sequentially so both GPUs stay
    dedicated to the active window batch.
    """
    id_to_idx = {mid: i for i, mid in enumerate(gpu_dict.ids)}
    all_placements = []
    per_span = []
    total_cols = 0
    covered_cols = 0
    for span_id, wins in enumerate(all_windows):
        rows = place_chunk(wins, gpu_dict, normalize=normalize)
        span_unexp = [float(unexp) for _, _, _, unexp in rows]
        span_cov = sum(int(gpu_dict.widths[id_to_idx[mid]]) for _, mid, _, _ in rows)
        span_tot = sum(w.shape[1] for w in wins)
        total_cols += span_tot
        covered_cols += span_cov
        for w_idx, mid, col, unexp in rows:
            all_placements.append((span_id, w_idx, id_to_idx[mid], col, float(unexp)))
        per_span.append(
            {
                "span_id": span_id,
                "n_placements": len(rows),
                "coverage": span_cov / span_tot if span_tot else 0.0,
                "mean_unexplained": float(np.mean(span_unexp)) if span_unexp else float("nan"),
                "median_unexplained": float(np.median(span_unexp)) if span_unexp else float("nan"),
            }
        )
    cov = covered_cols / total_cols if total_cols else 0.0
    return all_placements, per_span, cov


def main() -> None:
    t0 = time.time()
    RESULTS.mkdir(parents=True, exist_ok=True)

    spans_df = select_10_spans()
    spans_csv = HERE / "selected_2023_spans.csv"
    spans_df.to_csv(spans_csv, index=False)
    print(f"Selected {len(spans_df)} 45-min spans in 2023 -> {spans_csv}")
    print(spans_df[["span_id", "span_start_utc", "file", "start_sec", "n_songs"]].to_string(index=False))

    # Precompute whitened spectrograms for all 10 spans (360 windows total)
    print(f"\nComputing whitened 10 kHz spectrograms ({len(spans_df)} x {N_WINDOWS} windows)...")
    all_windows: list[list[np.ndarray]] = []
    for _, row in spans_df.iterrows():
        wav = Path(row["wav_path"])
        samples = spectro.read_seconds(wav, float(row["start_sec"]), SPAN_SEC)
        wins = [
            spectro.window_spectrogram(samples[i * 75 * 10000 : (i + 1) * 75 * 10000], N_ROWS)
            for i in range(N_WINDOWS)
        ]
        all_windows.append(wins)
    print(f"Spectrograms ready in {time.time() - t0:.1f}s")

    ids, base_means, base_comps = load_baseline_atoms()
    save_atoms(RESULTS / "before_dict", ids, base_means, base_comps)

    means = [m.copy() for m in base_means]
    comps = [c.copy() for c in base_comps]

    history = []
    for it in range(3):  # iter 0 = before, iter 1 = after 1st refine, iter 2 = after 2nd refine
        t_it = time.time()
        gpu_dict = build_gpu_dict(ids, means, comps)
        placements, per_span, cov = run_placement(all_windows, gpu_dict)
        unexps = [p[4] for p in placements]

        # Per-motif stats
        by_motif: dict[int, list[tuple[int, int, int, float]]] = {i: [] for i in range(len(ids))}
        for span_id, w_idx, m_idx, col, unexp in placements:
            by_motif[m_idx].append((span_id, w_idx, col, unexp))

        motif_stats = []
        for m_idx, mid in enumerate(ids):
            plist = by_motif[m_idx]
            # Cosine similarity of current mean vs baseline mean
            a = means[m_idx].ravel()
            b = base_means[m_idx].ravel()
            cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
            motif_stats.append(
                {
                    "motif_id": mid,
                    "width": int(means[m_idx].shape[1]),
                    "n_placements": len(plist),
                    "mean_unexplained": float(np.mean([p[3] for p in plist])) if plist else float("nan"),
                    "cos_to_baseline": cos,
                }
            )

        rec = {
            "iteration": it,
            "n_placements": len(placements),
            "coverage": cov,
            "mean_unexplained": float(np.mean(unexps)) if unexps else float("nan"),
            "median_unexplained": float(np.median(unexps)) if unexps else float("nan"),
            "per_span": per_span,
            "per_motif": motif_stats,
        }
        history.append(rec)
        print(
            f"Iter {it}: placements={len(placements)}, coverage={cov:.4f}, "
            f"mean_unexp={rec['mean_unexplained']:.4f}, median_unexp={rec['median_unexplained']:.4f} "
            f"({time.time() - t_it:.1f}s)"
        )

        if it < 2:
            # Rebuild each motif from its accepted placements (unexplained <= TAU)
            new_means, new_comps = [], []
            for m_idx, mid in enumerate(ids):
                plist = [p for p in by_motif[m_idx] if p[3] <= TAU]
                w = means[m_idx].shape[1]
                if len(plist) >= 2:
                    patches = np.stack(
                        [all_windows[s][wi][:, col : col + w] for s, wi, col, _ in plist],
                        axis=0,
                    ).astype(np.float64)
                    m_new, c_new = rebuild_motif(patches, N_COMPONENTS)
                    new_means.append(m_new)
                    new_comps.append(c_new)
                else:
                    new_means.append(means[m_idx].copy())
                    new_comps.append(comps[m_idx].copy())
            means, comps = new_means, new_comps
            save_atoms(RESULTS / f"after_dict_iter{it + 1}", ids, means, comps)

    metrics_path = RESULTS / "refinement_metrics.json"
    metrics_path.write_text(json.dumps({"history": history}, indent=2) + "\n")
    print(f"\nSaved metrics -> {metrics_path} (total {time.time() - t0:.1f}s)")


if __name__ == "__main__":
    main()
