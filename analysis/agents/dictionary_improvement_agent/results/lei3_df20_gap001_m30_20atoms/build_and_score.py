#!/usr/bin/env python3
"""Build 20 learned atoms (GAP=0.01, m=30) on 2h×2 train; score Lei3/Lei2 like lei3_df20 SUMMARY."""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from analysis.dict_learning.code.core import Window
from analysis.dict_learning.code.io import Detection
from analysis.dictionary_learning_limited_overlap.learn import (
    learn_limited_overlap,
    _pursuit,
    _explain,
    _coverage,
    DEFAULT_GAP,
    DEFAULT_RUNNER_SHIFT,
)

sys.path.insert(0, "analysis/dict_HMM/find_songs")
import spectro  # type: ignore

DF20 = Path("/mnt/sdb/SiteH/SOCAL_H_76/SOCAL_H_76_disk01_df20/SOCAL_H_76_230426_054845_df20.x.wav")
FILE_START = datetime(2023, 4, 26, 5, 48, 45)
LEI2_START = 69750.0
LEI3_START = 72000.0
SEG_SEC = 2250.0
# Same train blocks as D0 (enough data for ~20 learned atoms under GAP=0.1)
TRAIN_BLOCKS = [49950.0, 64350.0]
BLOCK_SEC = 7200.0
N_ROWS = 736
WINDOW_SEC = 75.0
HOP = int(spectro.STEP)
W_MIN, W_MAX = 10, 40
TOP_K, STRIDE = 40, 8
TAU = 0.4
GAP = 0.01
RUNNER_SHIFT = DEFAULT_RUNNER_SHIFT
MAX_LEARNED = 20

OUT = Path(__file__).resolve().parent
ATOMS = OUT / "dictionary"
PLOTS = OUT / "plots"
PER_ATOM = PLOTS / "per_atom"


def utc(start_sec: float) -> str:
    return (FILE_START + timedelta(seconds=start_sec)).strftime("%Y-%m-%d %H:%M:%S")


def load_block(start_sec: float, dur: float, label: str) -> list[Window]:
    n_windows = int(dur // WINDOW_SEC)
    print(f"Loading {label} @ {start_sec:.0f}s ({utc(start_sec)}) n_win={n_windows}...", flush=True)
    samples = spectro.read_seconds(DF20, float(start_sec), float(dur))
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
    print(f"  shape {windows[0].data.shape}", flush=True)
    return windows


def energy_detections(windows: list[Window]) -> list[Detection]:
    dets: list[Detection] = []
    idx = 0
    for w in windows:
        data = w.data
        t_len = data.shape[1]
        scored: list[tuple[float, int, int]] = []
        for width in range(W_MIN, W_MAX + 1):
            if width > t_len:
                continue
            for t0 in range(0, t_len - width + 1, STRIDE):
                e = float(np.linalg.norm(data[:, t0 : t0 + width]))
                if e > 0:
                    scored.append((e, t0, width))
        scored.sort(key=lambda x: -x[0])
        for _e, t0, width in scored[:TOP_K]:
            g0 = int(w.start_sample) + t0 * HOP
            g1 = int(w.start_sample) + (t0 + width) * HOP - 1
            dets.append(Detection(start_time=g0, end_time=g1, index=idx, fname=w.window_id))
            idx += 1
    print(f"energy detections: {len(dets)}", flush=True)
    return dets


def evaluate(motifs, wins: list[Window], label: str) -> dict:
    ids = [m.motif_id for m in motifs]
    id_to_idx = {mid: i for i, mid in enumerate(ids)}
    widths = {m.motif_id: m.width for m in motifs}
    specs = {w.window_id: np.asarray(w.data, dtype=np.float64) for w in wins}
    print(f"eval {label}: explain+pursuit ({len(motifs)} motifs, {len(wins)} wins)...", flush=True)
    t0 = time.time()
    counts = {wid: np.zeros(arr.shape[1], dtype=np.int32) for wid, arr in specs.items()}
    placements = _pursuit(
        motifs,
        specs,
        counts,
        k=1,
        eps=0.01,
        normalize_patches=True,
        gap=GAP,
        runner_shift=RUNNER_SHIFT,
    )
    before = len(placements)
    placements = [p for p in placements if p.unexplained <= TAU]

    frac_by_win: dict[str, np.ndarray] = {}
    for wid, spec in specs.items():
        fracs = []
        for m in motifs:
            frac, _, _ = _explain(spec, m, normalize_patches=True)
            full = np.full(spec.shape[1], -np.inf, dtype=np.float64)
            full[: frac.shape[0]] = frac
            fracs.append(full)
        frac_by_win[wid] = np.stack(fracs, axis=0)

    gap_lists: dict[int, list[float]] = {mid: [] for mid in ids}
    n_place = {mid: 0 for mid in ids}
    counts2 = {wid: np.zeros(arr.shape[1], dtype=np.int32) for wid, arr in specs.items()}
    for p in placements:
        counts2[p.window_id][p.t_start : p.t_start + widths[p.motif_id]] += 1
        n_place[p.motif_id] += 1
        frac = frac_by_win[p.window_id]
        m_idx = id_to_idx[p.motif_id]
        col = int(p.t_start)
        lo = max(0, col - RUNNER_SHIFT)
        hi = min(frac.shape[1], col + RUNNER_SHIFT + 1)
        local_best = np.max(frac[:, lo:hi], axis=1).astype(np.float64)
        winner = float(frac[m_idx, col])
        local_best[m_idx] = -np.inf
        ru = float(np.max(local_best))
        if np.isfinite(ru) and np.isfinite(winner):
            gap_lists[p.motif_id].append(max(0.0, winner - ru))

    cov, n_cov, n_tot = _coverage(counts2)
    per_motif = []
    all_gaps = []
    for mid in ids:
        gaps = gap_lists[mid]
        all_gaps.extend(gaps)
        per_motif.append(
            {
                "motif_id": mid,
                "width": widths[mid],
                "n_placements": n_place[mid],
                "median_gap": float(np.median(gaps)) if gaps else None,
                "is_length_stats": bool(motifs[id_to_idx[mid]].is_length_stats),
            }
        )
    out = {
        "label": label,
        "coverage": cov,
        "n_bins_covered": n_cov,
        "n_bins_total": n_tot,
        "n_placements": len(placements),
        "n_placements_before_tau": before,
        "mean_unexplained": float(np.mean([p.unexplained for p in placements])) if placements else None,
        "median_unexplained": float(np.median([p.unexplained for p in placements])) if placements else None,
        "median_runner_up_gap": float(np.median(all_gaps)) if all_gaps else None,
        "per_motif": per_motif,
    }
    print(
        f"eval {label}: cov={cov:.4f} place={len(placements)} gap={out['median_runner_up_gap']} "
        f"({time.time() - t0:.1f}s)",
        flush=True,
    )
    return out


def fmt_motif(rows, *, background: bool) -> str:
    lines = [
        "| atom | width | placements | median_gap |",
        "| ---: | ---: | ---: | ---: |",
    ]
    n = 0
    for r in rows:
        if bool(r.get("is_length_stats")) != background:
            continue
        n += 1
        mg = r["median_gap"]
        mg_s = f"{mg:.4f}" if mg is not None else "—"
        lines.append(f"| {r['motif_id']} | {r['width']} | {r['n_placements']} | {mg_s} |")
    if n == 0:
        lines.append("| — | — | 0 | — |")
    return "\n".join(lines)


def main() -> None:
    for d in (ATOMS / "atoms", PLOTS, PER_ATOM):
        d.mkdir(parents=True, exist_ok=True)

    train_wins: list[Window] = []
    for i, start in enumerate(TRAIN_BLOCKS, 1):
        train_wins.extend(load_block(start, BLOCK_SEC, f"train{i}"))
    lei3_wins = load_block(LEI3_START, SEG_SEC, "lei3")
    lei2_wins = load_block(LEI2_START, SEG_SEC, "lei2")
    dets = energy_detections(train_wins)

    print(
        f"Training learn_limited_overlap normalize=True gap={GAP} max_learned={MAX_LEARNED} "
        f"on {len(train_wins)} windows...",
        flush=True,
    )
    t0 = time.time()
    result = learn_limited_overlap(
        train_wins,
        dets,
        k=1,
        eps=0.01,
        w_min=W_MIN,
        w_max=W_MAX,
        m=30,
        n_min=5,
        refine_iters=2,
        tau=TAU,
        max_outer=80,
        min_coverage=0.95,
        n_components=5,
        normalize_patches=True,
        gap=GAP,
        runner_shift=RUNNER_SHIFT,
        max_learned=MAX_LEARNED,
        rng=0,
    )
    train_sec = time.time() - t0
    learned = [m for m in result.motifs if not m.is_length_stats]
    stats = [m for m in result.motifs if m.is_length_stats]
    print(
        f"train done {train_sec:.1f}s stop={result.stop_reason} "
        f"total={len(result.motifs)} learned={len(learned)} length_stats={len(stats)} "
        f"place={len(result.placements)} cov={result.coverage:.4f}",
        flush=True,
    )
    for p in result.passes:
        print(f"  pass {p}", flush=True)

    # If we overshot in the last pass, keep first max_learned learned atoms by id order of addition
    if len(learned) > MAX_LEARNED:
        keep_learned = {m.motif_id for m in learned[:MAX_LEARNED]}
        result.motifs = [m for m in result.motifs if m.is_length_stats or m.motif_id in keep_learned]
        keep_ids = {m.motif_id for m in result.motifs}
        result.placements = [p for p in result.placements if p.motif_id in keep_ids]
        learned = [m for m in result.motifs if not m.is_length_stats]
        stats = [m for m in result.motifs if m.is_length_stats]

    for motif in result.motifs:
        mid = motif.motif_id
        np.save(ATOMS / "atoms" / f"template_{mid:03d}.npy", motif.data)
        if motif.mean is not None:
            np.save(ATOMS / "atoms" / f"mean_{mid:03d}.npy", motif.mean)

    motif_rows = []
    for motif in result.motifs:
        mid = motif.motif_id
        n_pl = sum(1 for pl in result.placements if pl.motif_id == mid)
        motif_rows.append(
            {
                "motif_id": mid,
                "width": motif.width,
                "n_freq": motif.n_freq,
                "n_components": motif.n_components,
                "n_placements": n_pl,
                "frozen": bool(motif.frozen),
                "is_length_stats": bool(motif.is_length_stats),
            }
        )
    summary = {
        "name": "lei3_df20_gap001_m30_20atoms",
        "wav": str(DF20),
        "train_blocks": TRAIN_BLOCKS,
        "block_sec": BLOCK_SEC,
        "score_train_segment": {"label": "Lei3", "start_sec": LEI3_START, "duration_sec": SEG_SEC},
        "score_test_segment": {"label": "Lei2", "start_sec": LEI2_START, "duration_sec": SEG_SEC},
        "stop_reason": result.stop_reason,
        "coverage": result.coverage,
        "n_motifs": len(result.motifs),
        "n_learned": len(learned),
        "n_length_stats": len(stats),
        "n_placements": len(result.placements),
        "train_wall_sec": train_sec,
        "knobs": {
            "k": 1,
            "eps": 0.01,
            "w_min": W_MIN,
            "w_max": W_MAX,
            "m": 30,
            "n_min": 5,
            "refine_iters": 2,
            "tau": TAU,
            "gap": GAP,
            "runner_shift": RUNNER_SHIFT,
            "max_learned": MAX_LEARNED,
            "n_components": 5,
            "normalize_patches": True,
            "seed": 0,
        },
        "passes": result.passes,
        "motifs": motif_rows,
    }
    (ATOMS / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    # Score like lei3_df20 SUMMARY: Lei3 as "train" metrics, Lei2 as test
    eval_lei3 = evaluate(result.motifs, lei3_wins, "Lei3")
    eval_lei2 = evaluate(result.motifs, lei2_wins, "Lei2")
    (OUT / "score_df20_whitened.json").write_text(
        json.dumps({"Lei3": eval_lei3, "Lei2": eval_lei2}, indent=2) + "\n"
    )

    hz_per_bin = float(spectro.RATE) / float(spectro.FFTL)
    f0 = int(spectro.FIRST_BIN) * hz_per_bin
    n_keep_500 = max(1, min(int(np.floor(500.0 / hz_per_bin - int(spectro.FIRST_BIN))) + 1, N_ROWS))
    means = {
        m.motif_id: np.asarray(m.mean if m.mean is not None else m.basis[0], dtype=np.float64)
        for m in result.motifs
    }
    ids = [m.motif_id for m in result.motifs]

    def plot_grid(title: str, path: Path, crop: bool) -> None:
        n = len(ids)
        ncols = min(5, max(1, n))
        nrows = max(1, (n + ncols - 1) // ncols)
        fig, axes = plt.subplots(nrows, ncols, figsize=(3.0 * ncols, 2.6 * nrows), squeeze=False)
        for i, mid in enumerate(ids):
            ax = axes[i // ncols][i % ncols]
            arr = means[mid][:n_keep_500] if crop else means[mid]
            vmax = max(float(np.percentile(np.abs(arr), 99)) if arr.size else 1.0, 1e-6)
            extent = [0, arr.shape[1], f0, f0 + arr.shape[0] * hz_per_bin]
            ax.imshow(arr, aspect="auto", origin="lower", cmap="magma", vmin=-vmax, vmax=vmax, extent=extent)
            tag = "stats" if result.motifs[i].is_length_stats else "learned"
            ax.set_title(f"atom {mid} ({tag})", fontsize=8)
            ax.tick_params(labelsize=6)
        for j in range(n, nrows * ncols):
            axes[j // ncols][j % ncols].axis("off")
        fig.suptitle(title)
        fig.tight_layout()
        fig.savefig(path, dpi=140, bbox_inches="tight")
        plt.close(fig)

    plot_grid("GAP=0.01 m=30 20-learned — means full", PLOTS / "all_means_full.png", False)
    plot_grid("GAP=0.01 m=30 20-learned — means 0–500 Hz", PLOTS / "all_means_0_500Hz.png", True)
    for mid in ids:
        arr = means[mid][:n_keep_500]
        vmax = max(float(np.percentile(np.abs(arr), 99)) if arr.size else 1.0, 1e-6)
        fig, ax = plt.subplots(figsize=(4.5, 3.2))
        extent = [0, arr.shape[1], f0, f0 + arr.shape[0] * hz_per_bin]
        im = ax.imshow(arr, aspect="auto", origin="lower", cmap="magma", vmin=-vmax, vmax=vmax, extent=extent)
        ax.set_title(f"atom {mid}")
        ax.set_xlabel("time bin")
        ax.set_ylabel("Hz")
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        fig.tight_layout()
        fig.savefig(PER_ATOM / f"mean_{int(mid):03d}_0_500Hz.png", dpi=120, bbox_inches="tight")
        plt.close(fig)

    pass_lines = "\n".join(
        f"| {p['outer']} | {p['n_sampled']} | {p['n_motifs']} | {p['n_placements']} | {float(p.get('coverage') or 0):.4f} |"
        for p in result.passes
    )
    learned_ids = [m.motif_id for m in learned]
    stats_ids = [m.motif_id for m in stats]

    def _per_atom_section(section_ids, title: str) -> str:
        parts = [f"### {title}\n"]
        for mid in section_ids:
            parts.append(
                f"#### Atom {mid}\n\n"
                f"![atom {mid}](plots/per_atom/mean_{int(mid):03d}_0_500Hz.png)\n"
            )
        return "\n".join(parts)

    per_atom_md = (
        _per_atom_section(stats_ids, "Background (length-stats) atoms")
        + "\n"
        + _per_atom_section(learned_ids, "Learned atoms")
    )

    md = f"""# Lei3→Lei2 limited-overlap **with normalization + GAP={GAP}** (df20 whitened)

From-scratch build targeting **{MAX_LEARNED} learned atoms** plus frozen per-width **background (length-stats)** atoms
(`motif_id == width`). Dictionary is trained on the same alternating **2h×2 train blocks** as D0,
then **scored on Lei3 / Lei2**.

## Data

| role | segment | `start_sec` in df20 | duration | spectrogram |
| --- | --- | ---: | ---: | --- |
| **build train** | 2h + 2h | {TRAIN_BLOCKS[0]:.0f}, {TRAIN_BLOCKS[1]:.0f} | 2×{BLOCK_SEC:.0f}s | `spectro.window_spectrogram`, {N_ROWS} rows |
| **score (train table)** | Lei3 | {LEI3_START:.0f} | {SEG_SEC:.0f}s (30×75s) | same |
| **score (test table)** | Lei2 | {LEI2_START:.0f} | {SEG_SEC:.0f}s (30×75s) | same |

WAV: `{DF20}`

Whitening: 10 kHz → resample 5/4 → STFT → `spectro.whiten` (same as agent / `place.py` 10 kHz path).
Seed pool: energy top-{TOP_K} crops per window (widths {W_MIN}–{W_MAX}), not GPL CSV detections.

## Train (build)

| field | value |
| --- | --- |
| method | `learn_limited_overlap` |
| `normalize_patches` | **True** |
| `gap` / `runner_shift` | **{GAP}** / {RUNNER_SHIFT} |
| `k` / `tau` / `n_components` | 1 / {TAU} / 5 |
| `m` | 30 |
| `n_min` | 5 |
| `refine_iters` | 2 |
| `max_learned` | {MAX_LEARNED} |
| `min_coverage` | 0.95 |
| seed | 0 |
| stop_reason | `{result.stop_reason}` |
| **build coverage** | **{result.coverage:.4f}** |
| motifs (total) | {len(result.motifs)} |
| learned / background | {len(learned)} / {len(stats)} |
| placements | {len(result.placements)} |
| wall time | {train_sec:.1f}s |
| **learned** motif ids | `{learned_ids}` |
| **background** motif ids | `{stats_ids}` |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
{pass_lines}

Dictionary: `{ATOMS}`

## Evaluate (same whitened df20 windows)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, `gap={GAP}`, keep unexplained ≤ `τ={TAU}`.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Lei3 (train)** | **{eval_lei3['coverage']:.4f}** | {eval_lei3['n_placements']} | {eval_lei3['median_unexplained']:.4f} | {eval_lei3['mean_unexplained']:.4f} | {eval_lei3['median_runner_up_gap']:.4f} |
| **Lei2 (test)** | **{eval_lei2['coverage']:.4f}** | {eval_lei2['n_placements']} | {eval_lei2['median_unexplained']:.4f} | {eval_lei2['mean_unexplained']:.4f} | {eval_lei2['median_runner_up_gap']:.4f} |

Gap = winner explained fraction − best nearby other atom (shift ±{RUNNER_SHIFT}).

### Lei2 — background (length-stats) atoms

{fmt_motif(eval_lei2['per_motif'], background=True)}

### Lei2 — learned atoms

{fmt_motif(eval_lei2['per_motif'], background=False)}

### Lei3 — background (length-stats) atoms

{fmt_motif(eval_lei3['per_motif'], background=True)}

### Lei3 — learned atoms

{fmt_motif(eval_lei3['per_motif'], background=False)}

## Atom spectrograms (means)

![all means full](plots/all_means_full.png)

![all means 0–500 Hz](plots/all_means_0_500Hz.png)

## Per-atom means (0–500 Hz)

{per_atom_md}
"""
    (OUT / "SUMMARY.md").write_text(md, encoding="utf-8")
    print("wrote", OUT / "SUMMARY.md")
    print("DONE")


if __name__ == "__main__":
    main()
