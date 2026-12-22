#!/usr/bin/env python3
"""Build with GAP=0.01 on 4×1h alternating train/test/train/test (no Lei2/Lei3)."""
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
    DEFAULT_RUNNER_SHIFT,
)

sys.path.insert(0, "analysis/dict_HMM/find_songs")
import spectro  # type: ignore

DF20 = Path("/mnt/sdb/SiteH/SOCAL_H_76/SOCAL_H_76_disk01_df20/SOCAL_H_76_230426_054845_df20.x.wav")
FILE_START = datetime(2023, 4, 26, 5, 48, 45)
# Four consecutive 1h blocks well before Lei2 (69750s) / Lei3 (72000s).
BLOCK_SEC = 3600.0
BLOCKS = [
    ("train", 49950.0),
    ("test", 53550.0),
    ("train", 57150.0),
    ("test", 60750.0),
]
N_ROWS = 736
WINDOW_SEC = 75.0
HOP = int(spectro.STEP)
W_MIN, W_MAX = 10, 40
TOP_K, STRIDE = 40, 8
TAU = 0.4
GAP = 0.01
RUNNER_SHIFT = DEFAULT_RUNNER_SHIFT
MAX_LEARNED = 20
M = 30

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
    test_wins: list[Window] = []
    block_meta = []
    for role, start in BLOCKS:
        wins = load_block(start, BLOCK_SEC, f"{role}{int(start)}")
        block_meta.append(
            {
                "role": role,
                "start_sec": start,
                "end_sec": start + BLOCK_SEC,
                "utc_start": utc(start),
                "utc_end": utc(start + BLOCK_SEC),
                "n_windows": len(wins),
            }
        )
        if role == "train":
            train_wins.extend(wins)
        else:
            test_wins.extend(wins)

    dets = energy_detections(train_wins)
    print(
        f"Training learn_limited_overlap normalize=True gap={GAP} max_learned={MAX_LEARNED} "
        f"on {len(train_wins)} train windows (test held out: {len(test_wins)})...",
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
        m=M,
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
        f"total={len(result.motifs)} learned={len(learned)} background={len(stats)} "
        f"place={len(result.placements)} cov={result.coverage:.4f}",
        flush=True,
    )
    for p in result.passes:
        print(f"  pass {p}", flush=True)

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
        "name": "df20_1h_alt_gap001_m30",
        "wav": str(DF20),
        "layout": "alternating 1h train,test,train,test (no Lei2/Lei3)",
        "block_sec": BLOCK_SEC,
        "blocks": block_meta,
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
            "m": M,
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

    eval_train = evaluate(result.motifs, train_wins, "train")
    eval_test = evaluate(result.motifs, test_wins, "test")
    (OUT / "score_df20_whitened.json").write_text(
        json.dumps({"train": eval_train, "test": eval_test}, indent=2) + "\n"
    )

    hz_per_bin = float(spectro.RATE) / float(spectro.FFTL)
    f0 = int(spectro.FIRST_BIN) * hz_per_bin
    n_keep_500 = max(1, min(int(np.floor(500.0 / hz_per_bin - int(spectro.FIRST_BIN))) + 1, N_ROWS))
    means = {
        m.motif_id: np.asarray(m.mean if m.mean is not None else m.basis[0], dtype=np.float64)
        for m in result.motifs
    }
    stats_ids = [m.motif_id for m in stats]
    learned_ids = [m.motif_id for m in learned]
    ids = stats_ids + learned_ids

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
            tag = "background" if mid in set(stats_ids) else "learned"
            ax.set_title(f"atom {mid} ({tag})", fontsize=8)
            ax.tick_params(labelsize=6)
        for j in range(n, nrows * ncols):
            axes[j // ncols][j % ncols].axis("off")
        fig.suptitle(title)
        fig.tight_layout()
        fig.savefig(path, dpi=140, bbox_inches="tight")
        plt.close(fig)

    plot_grid("GAP=0.01 1h-alt — means full", PLOTS / "all_means_full.png", False)
    plot_grid("GAP=0.01 1h-alt — means 0–500 Hz", PLOTS / "all_means_0_500Hz.png", True)
    for mid in ids:
        arr = means[mid][:n_keep_500]
        vmax = max(float(np.percentile(np.abs(arr), 99)) if arr.size else 1.0, 1e-6)
        fig, ax = plt.subplots(figsize=(4.5, 3.2))
        extent = [0, arr.shape[1], f0, f0 + arr.shape[0] * hz_per_bin]
        im = ax.imshow(arr, aspect="auto", origin="lower", cmap="magma", vmin=-vmax, vmax=vmax, extent=extent)
        tag = "background" if mid in set(stats_ids) else "learned"
        ax.set_title(f"atom {mid} ({tag})")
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
    block_lines = "\n".join(
        f"| {b['role']} | {b['start_sec']:.0f}–{b['end_sec']:.0f} | {b['utc_start']} | {b['utc_end']} | {b['n_windows']} |"
        for b in block_meta
    )

    def _per_atom_section(section_ids, title: str) -> str:
        parts = [f"### {title}\n"]
        for mid in section_ids:
            parts.append(
                f"#### Atom {mid}\n\n"
                f"![atom {mid}](plots/per_atom/mean_{int(mid):03d}_0_500Hz.png)\n"
            )
        return "\n".join(parts)

    md = f"""# df20 **4×1h alternating train/test** + GAP={GAP} (no Lei2/Lei3)

Layout is **train → test → train → test**, each block **{BLOCK_SEC:.0f}s (1 hour)**.
Blocks sit entirely before Lei2/Lei3 times and those segments are **not** used.

## Block layout

| role | `start_sec`–end | UTC start | UTC end | windows |
| --- | --- | --- | --- | ---: |
{block_lines}

WAV: `{DF20}`

Whitening: 10 kHz → resample 5/4 → STFT → `spectro.whiten`.
Seed pool: energy top-{TOP_K} crops on **train** windows only (widths {W_MIN}–{W_MAX}).

## Train (build)

| field | value |
| --- | --- |
| method | `learn_limited_overlap` |
| `normalize_patches` | **True** |
| `gap` / `runner_shift` | **{GAP}** / {RUNNER_SHIFT} |
| `k` / `tau` / `n_components` | 1 / {TAU} / 5 |
| `m` | {M} |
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

## Evaluate (pooled train vs pooled test)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, `gap={GAP}`, keep unexplained ≤ `τ={TAU}`.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| **train (pooled)** | **{eval_train['coverage']:.4f}** | {eval_train['n_placements']} | {eval_train['median_unexplained']:.4f} | {eval_train['mean_unexplained']:.4f} | {eval_train['median_runner_up_gap']:.4f} |
| **test (pooled)** | **{eval_test['coverage']:.4f}** | {eval_test['n_placements']} | {eval_test['median_unexplained']:.4f} | {eval_test['mean_unexplained']:.4f} | {eval_test['median_runner_up_gap']:.4f} |

Gap = winner explained fraction − best nearby other atom (shift ±{RUNNER_SHIFT}).

### Train — background (length-stats) atoms

{fmt_motif(eval_train['per_motif'], background=True)}

### Train — learned atoms

{fmt_motif(eval_train['per_motif'], background=False)}

### Test — background (length-stats) atoms

{fmt_motif(eval_test['per_motif'], background=True)}

### Test — learned atoms

{fmt_motif(eval_test['per_motif'], background=False)}

## Atom spectrograms (means)

![all means full](plots/all_means_full.png)

![all means 0–500 Hz](plots/all_means_0_500Hz.png)

## Per-atom means (0–500 Hz)

{_per_atom_section(stats_ids, "Background (length-stats) atoms")}

{_per_atom_section(learned_ids, "Learned atoms")}
"""
    (OUT / "SUMMARY.md").write_text(md, encoding="utf-8")
    print("wrote", OUT / "SUMMARY.md")
    print("DONE")


if __name__ == "__main__":
    main()
