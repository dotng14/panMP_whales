#!/usr/bin/env python3
"""Recompute train coverage + top runner-up; rewrite motif-mean image headers sorted by coverage."""
from __future__ import annotations

import heapq
import json
import re
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from analysis.dict_learning.code.core import Window
from analysis.dictionary_learning_limited_overlap.learn import Motif, _admissible, _explain

import sys

sys.path.insert(0, "analysis/dict_HMM/find_songs")
import spectro  # type: ignore

OUT = Path(__file__).resolve().parent
ATOMS = OUT / "dictionary" / "atoms"
PLOTS = OUT / "plots"
PER_ATOM = PLOTS / "per_atom"
DF20 = Path("/mnt/sdb/SiteH/SOCAL_H_76/SOCAL_H_76_disk01_df20/SOCAL_H_76_230426_054845_df20.x.wav")
BLOCK_SEC = 7200.0
N_ROWS = 736
WINDOW_SEC = 75.0
HOP = int(spectro.STEP)
TAU = 0.4
RUNNER_SHIFT = 3
K = 1
EPS = 0.01
TRAIN_STARTS = [49950.0, 64350.0]


def load_block(start_sec: float, label: str) -> list[Window]:
    n_windows = int(BLOCK_SEC // WINDOW_SEC)
    print(f"Loading {label} @ {start_sec:.0f}s n_win={n_windows}...", flush=True)
    samples = spectro.read_seconds(DF20, float(start_sec), float(BLOCK_SEC))
    rate = 10000
    win_samples = int(WINDOW_SEC * rate)
    windows: list[Window] = []
    for i in range(n_windows):
        chunk = samples[i * win_samples : (i + 1) * win_samples]
        if len(chunk) < win_samples:
            chunk = np.pad(chunk, (0, win_samples - len(chunk)))
        data = spectro.window_spectrogram(chunk, N_ROWS)
        n_cols = int(data.shape[1])
        block_base = int(start_sec * rate)
        start_sample = block_base + 1 + i * HOP * n_cols
        end_sample = start_sample + HOP * n_cols - 1
        hz0 = spectro.FIRST_BIN * spectro.RATE / spectro.FFTL
        windows.append(
            Window(
                window_id=f"{label}_w{i:03d}",
                data=np.asarray(data, dtype=np.float64),
                start_sample=int(start_sample),
                end_sample=int(end_sample),
                overlap=HOP,
                fftl=int(spectro.FFTL),
                sample_freq=float(spectro.RATE),
                start_freq=float(hz0),
                end_freq=float(hz0 + N_ROWS * spectro.RATE / spectro.FFTL),
            )
        )
    return windows


def _fracs_for_spec(spec: np.ndarray, motif_pack_local):
    out = []
    for mid, data, mean in motif_pack_local:
        m = Motif(motif_id=mid, data=data, window_id="x", t_start=0, mean=mean)
        frac, explained, dots = _explain(spec, m, normalize_patches=True)
        out.append((mid, frac, explained, dots))
    return out


def _worker(args):
    wid, spec, pack = args
    return wid, _fracs_for_spec(spec, pack)


def _best_admissible(fraction: np.ndarray, explained: np.ndarray, dots: np.ndarray, counts: np.ndarray, width: int):
    allowed = _admissible(counts, width, K)
    if allowed.size == 0 or not np.any(allowed):
        return None
    masked = np.where(allowed, fraction, -np.inf)
    index = int(np.argmax(masked))
    score = float(masked[index])
    if not np.isfinite(score):
        return None
    return score, index, float(explained[index]), float(dots[index])


def main() -> None:
    summary = json.loads((OUT / "dictionary" / "summary.json").read_text())
    motif_ids = [int(m["motif_id"]) for m in summary["motifs"]]
    motifs: list[Motif] = []
    for mid in motif_ids:
        data = np.load(ATOMS / f"template_{mid:03d}.npy")
        mean = np.load(ATOMS / f"mean_{mid:03d}.npy")
        motifs.append(Motif(motif_id=mid, data=data, window_id="saved", t_start=0, mean=mean))
    id_to_idx = {m.motif_id: i for i, m in enumerate(motifs)}
    widths = {m.motif_id: m.width for m in motifs}

    train_wins: list[Window] = []
    for i, start in enumerate(TRAIN_STARTS, 1):
        train_wins.extend(load_block(start, f"train{i}"))
    print(f"train windows: {len(train_wins)}; motifs: {len(motifs)}", flush=True)

    motif_pack = [
        (int(m.motif_id), np.asarray(m.data), None if m.mean is None else np.asarray(m.mean))
        for m in motifs
    ]
    specs = {w.window_id: np.asarray(w.data, dtype=np.float64) for w in train_wins}
    jobs = [(wid, specs[wid], motif_pack) for wid in specs]

    t0 = time.time()
    print(f"computing explain maps for {len(jobs)} windows...", flush=True)
    frac_by_win: dict[str, np.ndarray] = {}
    # key (mid, wid) -> (fraction, explained, dots)
    maps: dict[tuple[int, str], tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
    with ProcessPoolExecutor(max_workers=8) as ex:
        for i, (wid, rows) in enumerate(ex.map(_worker, jobs, chunksize=2), 1):
            fracs = []
            for mid, frac, explained, dots in rows:
                full = np.full(specs[wid].shape[1], -np.inf, dtype=np.float64)
                full[: frac.shape[0]] = frac
                fracs.append(full)
                maps[(mid, wid)] = (frac, explained, dots)
            frac_by_win[wid] = np.stack(fracs, axis=0)
            if i % 16 == 0 or i == len(jobs):
                print(f"  explain {i}/{len(jobs)} ({time.time() - t0:.1f}s)", flush=True)
    print(f"explain done {time.time() - t0:.1f}s", flush=True)

    counts = {wid: np.zeros(arr.shape[1], dtype=np.int32) for wid, arr in specs.items()}
    # heap entries: (-score, tie, mid, wid, t, energy, amp)
    heap: list[tuple[float, int, int, str, int, float, float]] = []
    tie = 0

    def push_pair(mid: int, wid: str) -> None:
        nonlocal tie
        frac, explained, dots = maps[(mid, wid)]
        best = _best_admissible(frac, explained, dots, counts[wid], widths[mid])
        if best is None:
            return
        score, index, energy, amp = best
        heapq.heappush(heap, (-score, tie, mid, wid, index, energy, amp))
        tie += 1

    for mid, wid in maps:
        push_pair(mid, wid)

    print("pursuit (heap)...", flush=True)
    t1 = time.time()
    placements: list[tuple[int, str, int, float, float]] = []  # mid, wid, t, amp, unexp
    first_energy: float | None = None
    while heap:
        neg_score, _t, mid, wid, index, energy, amp = heapq.heappop(heap)
        score = -neg_score
        # validate still admissible and still the best for this pair
        frac, explained, dots = maps[(mid, wid)]
        cur = _best_admissible(frac, explained, dots, counts[wid], widths[mid])
        if cur is None:
            continue
        score2, index2, energy2, amp2 = cur
        if index2 != index or abs(score2 - score) > 1e-12:
            heapq.heappush(heap, (-score2, tie, mid, wid, index2, energy2, amp2))
            tie += 1
            continue
        if first_energy is None:
            first_energy = energy2
        elif energy2 < EPS * first_energy:
            break
        counts[wid][index2 : index2 + widths[mid]] += 1
        placements.append((mid, wid, index2, amp2, 1.0 - score2))
        # only pairs involving this window need refresh; push updated best for all motifs on wid
        # Invalidate lazily: push refreshed candidate for this (mid,wid); others checked on pop
        push_pair(mid, wid)
        if len(placements) % 1000 == 0:
            print(f"  placements {len(placements)} ({time.time() - t1:.1f}s)", flush=True)

    print(f"raw placements {len(placements)} in {time.time() - t1:.1f}s", flush=True)
    kept = [p for p in placements if p[4] <= TAU]
    print(f"after tau={TAU}: {len(kept)}", flush=True)

    n_tot = int(sum(arr.shape[1] for arr in specs.values()))
    # per-atom stats
    n_place = {mid: 0 for mid in motif_ids}
    covered = {mid: 0 for mid in motif_ids}
    gap_lists: dict[int, list[float]] = {mid: [] for mid in motif_ids}
    ru_counts: dict[int, Counter] = {mid: Counter() for mid in motif_ids}

    for mid, wid, t0p, _amp, _unexp in kept:
        n_place[mid] += 1
        covered[mid] += widths[mid]
        frac = frac_by_win[wid]
        m_idx = id_to_idx[mid]
        col = int(t0p)
        lo = max(0, col - RUNNER_SHIFT)
        hi = min(frac.shape[1], col + RUNNER_SHIFT + 1)
        local_best = np.max(frac[:, lo:hi], axis=1).astype(np.float64)
        winner = float(frac[m_idx, col])
        local_best[m_idx] = -np.inf
        ru_idx = int(np.argmax(local_best))
        ru = float(local_best[ru_idx])
        if np.isfinite(ru) and np.isfinite(winner):
            gap_lists[mid].append(max(0.0, winner - ru))
            ru_counts[mid][motif_ids[ru_idx]] += 1

    rows = []
    for mid in motif_ids:
        cov = covered[mid] / n_tot if n_tot else 0.0
        gaps = gap_lists[mid]
        if ru_counts[mid]:
            top_ru, top_n = ru_counts[mid].most_common(1)[0]
            top_frac = top_n / n_place[mid] if n_place[mid] else 0.0
        else:
            top_ru, top_frac = None, None
        rows.append(
            {
                "motif_id": mid,
                "width": widths[mid],
                "n_placements": n_place[mid],
                "coverage": cov,
                "coverage_pct": 100.0 * cov,
                "median_gap": float(np.median(gaps)) if gaps else None,
                "top_runner_up": top_ru,
                "top_runner_up_frac": top_frac,
                "top_runner_up_pct": None if top_frac is None else 100.0 * top_frac,
            }
        )
    rows.sort(key=lambda r: -r["coverage"])
    (OUT / "train_per_atom_cov_gap_ru.json").write_text(json.dumps(rows, indent=2) + "\n")
    print("top5:", [(r["motif_id"], round(r["coverage_pct"], 2), r["top_runner_up"], None if r["top_runner_up_pct"] is None else round(r["top_runner_up_pct"], 1)) for r in rows[:5]])
    print(f"sum cov={sum(r['coverage'] for r in rows):.4f}", flush=True)

    # Rebuild per-atom mean images with headers, sorted order for SUMMARY
    hz_per_bin = float(spectro.RATE) / float(spectro.FFTL)
    f0 = int(spectro.FIRST_BIN) * hz_per_bin
    n_keep_500 = max(1, min(int(np.floor(500.0 / hz_per_bin - int(spectro.FIRST_BIN))) + 1, N_ROWS))

    means = {m.motif_id: np.asarray(m.mean, dtype=np.float64) for m in motifs}

    def title_for(r: dict) -> str:
        cov_s = f"{r['coverage_pct']:.1f}% cov"
        if r["top_runner_up"] is None:
            ru_s = "RU —"
        else:
            ru_s = f"RU #{r['top_runner_up']} ({r['top_runner_up_pct']:.0f}%)"
        return f"atom {r['motif_id']}  |  {cov_s}  |  {ru_s}"

    for r in rows:
        mid = int(r["motif_id"])
        mean = means[mid]
        arr = mean[:n_keep_500]
        vmax = max(float(np.percentile(np.abs(arr), 99)) if arr.size else 1.0, 1e-6)
        fig, ax = plt.subplots(figsize=(4.8, 3.4))
        extent = [0, arr.shape[1], f0, f0 + arr.shape[0] * hz_per_bin]
        im = ax.imshow(arr, aspect="auto", origin="lower", cmap="magma", vmin=-vmax, vmax=vmax, extent=extent)
        ax.set_title(title_for(r), fontsize=9)
        ax.set_xlabel("time bin")
        ax.set_ylabel("Hz")
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        fig.tight_layout()
        fig.savefig(PER_ATOM / f"mean_{mid:03d}_0_500Hz.png", dpi=120, bbox_inches="tight")
        plt.close(fig)

    # Grid plots sorted by coverage
    def plot_grid(title: str, path: Path, crop: bool) -> None:
        n = len(rows)
        ncols = min(5, max(1, n))
        nrows = max(1, (n + ncols - 1) // ncols)
        fig, axes = plt.subplots(nrows, ncols, figsize=(3.2 * ncols, 2.8 * nrows), squeeze=False)
        for i, r in enumerate(rows):
            ax = axes[i // ncols][i % ncols]
            mean = means[int(r["motif_id"])]
            arr = mean[:n_keep_500] if crop else mean
            vmax = max(float(np.percentile(np.abs(arr), 99)) if arr.size else 1.0, 1e-6)
            extent = [0, arr.shape[1], f0, f0 + arr.shape[0] * hz_per_bin]
            ax.imshow(arr, aspect="auto", origin="lower", cmap="magma", vmin=-vmax, vmax=vmax, extent=extent)
            ax.set_title(title_for(r), fontsize=7)
            ax.set_ylabel("Hz", fontsize=7)
            ax.tick_params(labelsize=6)
        for j in range(n, nrows * ncols):
            axes[j // ncols][j % ncols].axis("off")
        fig.suptitle(title)
        fig.tight_layout()
        fig.savefig(path, dpi=140, bbox_inches="tight")
        plt.close(fig)

    plot_grid("2h-alt df20 — means full (sorted by train coverage)", PLOTS / "all_means_full.png", False)
    plot_grid("2h-alt df20 — means 0–500 Hz (sorted by train coverage)", PLOTS / "all_means_0_500Hz.png", True)

    # Update dual-axis chart (coverage + gap) already exists; refresh with same sort
    ids = [str(r["motif_id"]) for r in rows]
    covs = [r["coverage"] for r in rows]
    gaps = [r["median_gap"] if r["median_gap"] is not None else np.nan for r in rows]
    fig, ax1 = plt.subplots(figsize=(14, 5.2))
    x = np.arange(len(rows))
    ax1.bar(x, covs, color="#4C78A8", width=0.7, label="train coverage", zorder=2)
    ax1.set_ylabel("train coverage (placements × width / bins)")
    ax1.set_xlabel("atom id (sorted by coverage ↓)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(ids, rotation=90, fontsize=8)
    ax1.set_ylim(0, max(covs) * 1.15 if covs else 1)
    ax1.grid(axis="y", alpha=0.25, zorder=0)
    ax2 = ax1.twinx()
    ax2.plot(x, gaps, color="#F58518", marker="o", markersize=4.5, linewidth=1.4, label="train median gap", zorder=3)
    ax2.set_ylabel("train median runner-up gap")
    ax2.set_ylim(0, max(1.05 * np.nanmax(gaps), 0.1))
    ax2.axhline(0.1, color="#F58518", linestyle="--", alpha=0.45, linewidth=1)
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper right", frameon=True)
    fig.suptitle("Train per-atom coverage and median gap (sorted by coverage)", fontsize=12)
    fig.tight_layout()
    fig.savefig(PLOTS / "train_per_atom_coverage_gap.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    # Rewrite SUMMARY per-atom section + grid references already relative
    md_path = OUT / "SUMMARY.md"
    md = md_path.read_text(encoding="utf-8")
    per_atom_md = "\n".join(
        f"### Atom {r['motif_id']} — {r['coverage_pct']:.1f}% cov"
        + (
            f", RU #{r['top_runner_up']} ({r['top_runner_up_pct']:.0f}%)"
            if r["top_runner_up"] is not None
            else ", RU —"
        )
        + f"\n\n![atom {r['motif_id']}](plots/per_atom/mean_{int(r['motif_id']):03d}_0_500Hz.png)\n"
        for r in rows
    )
    # Replace from "## Per-atom means" through EOF (or next major section if any)
    new_section = (
        "## Per-atom means (0–500 Hz), sorted by train coverage\n\n"
        "Title on each image: coverage % on train, most common runner-up atom, "
        "and % of that atom’s placements where it is the runner-up (±3 shift).\n\n"
        f"{per_atom_md}"
    )
    if "## Per-atom means" in md:
        md = re.split(r"\n## Per-atom means[^\n]*\n", md, maxsplit=1)[0].rstrip() + "\n\n" + new_section
    else:
        md = md.rstrip() + "\n\n" + new_section
    md_path.write_text(md, encoding="utf-8")
    print("wrote", md_path)
    print("DONE")


if __name__ == "__main__":
    main()
