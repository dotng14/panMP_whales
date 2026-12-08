#!/usr/bin/env python3
"""Build D1 from D0: drop median_gap < 0.03, refine 3×, evaluate, write D0-format SUMMARY."""
from __future__ import annotations

import heapq
import json
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from analysis.dict_learning.code.core import Window
from analysis.dictionary_learning_limited_overlap.learn import (
    Motif,
    Placement,
    _admissible,
    _apply_tau,
    _coverage,
    _drop_small,
    _explain,
    _rebuild,
    _recompute_counts,
    _rescore,
)

import sys

sys.path.insert(0, "analysis/dict_HMM/find_songs")
import spectro  # type: ignore

OUT = Path(__file__).resolve().parent
D0 = OUT.parent / "lei23_df20_2h_alt_normalized"
ATOMS = OUT / "dictionary" / "atoms"
PLOTS = OUT / "plots"
PER_ATOM = PLOTS / "per_atom"

DF20 = Path("/mnt/sdb/SiteH/SOCAL_H_76/SOCAL_H_76_disk01_df20/SOCAL_H_76_230426_054845_df20.x.wav")
FILE_START = datetime(2023, 4, 26, 5, 48, 45)
FILE_DUR = 78750.0
LEI2_START = 69750.0
LEI3_START = 72000.0
BLOCK_SEC = 7200.0
N_ROWS = 736
WINDOW_SEC = 75.0
HOP = int(spectro.STEP)
TAU = 0.4
K = 1
EPS = 0.01
N_MIN = 10
N_COMPONENTS = 5
REFINE_ROUNDS = 3
RUNNER_SHIFT = 3
GAP_KEEP = 0.03
BLOCKS = [
    ("train", 49950.0),
    ("test", 57150.0),
    ("train", 64350.0),
    ("test", 71550.0),
]


def utc(start_sec: float) -> str:
    return (FILE_START + timedelta(seconds=start_sec)).strftime("%Y-%m-%d %H:%M:%S")


def load_block(start_sec: float, label: str) -> list[Window]:
    n_windows = int(BLOCK_SEC // WINDOW_SEC)
    print(f"Loading {label} @ {start_sec:.0f}s ({utc(start_sec)}) n_win={n_windows}...", flush=True)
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
    print(f"  shape {windows[0].data.shape}", flush=True)
    return windows


def _worker(args):
    wid, spec, pack = args
    out = []
    for mid, data, mean in pack:
        m = Motif(motif_id=mid, data=data, window_id="x", t_start=0, mean=mean)
        frac, explained, dots = _explain(spec, m, normalize_patches=True)
        out.append((mid, frac, explained, dots))
    return wid, out


def _best_admissible(fraction, explained, dots, counts, width):
    allowed = _admissible(counts, width, K)
    if allowed.size == 0 or not np.any(allowed):
        return None
    masked = np.where(allowed, fraction, -np.inf)
    index = int(np.argmax(masked))
    score = float(masked[index])
    if not np.isfinite(score):
        return None
    return score, index, float(explained[index]), float(dots[index])


def explain_maps(specs: dict[str, np.ndarray], motifs: list[Motif]):
    pack = [
        (int(m.motif_id), np.asarray(m.data), None if m.mean is None else np.asarray(m.mean))
        for m in motifs
    ]
    jobs = [(wid, specs[wid], pack) for wid in specs]
    maps = {}
    frac_by_win = {}
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=8) as ex:
        for i, (wid, rows) in enumerate(ex.map(_worker, jobs, chunksize=2), 1):
            fracs = []
            for mid, frac, explained, dots in rows:
                full = np.full(specs[wid].shape[1], -np.inf, dtype=np.float64)
                full[: frac.shape[0]] = frac
                fracs.append(full)
                maps[(mid, wid)] = (frac, explained, dots)
            frac_by_win[wid] = np.stack(fracs, axis=0) if fracs else np.zeros((0, specs[wid].shape[1]))
            if i % 32 == 0 or i == len(jobs):
                print(f"  explain {i}/{len(jobs)} ({time.time() - t0:.1f}s)", flush=True)
    return maps, frac_by_win


def heap_pursuit(maps, specs, motifs) -> list[Placement]:
    widths = {m.motif_id: m.width for m in motifs}
    counts = {wid: np.zeros(arr.shape[1], dtype=np.int32) for wid, arr in specs.items()}
    heap: list = []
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

    placements: list[Placement] = []
    first_energy = None
    while heap:
        neg_score, _t, mid, wid, index, energy, amp = heapq.heappop(heap)
        score = -neg_score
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
        placements.append(
            Placement(
                motif_id=mid,
                window_id=wid,
                t_start=index2,
                amplitude=amp2,
                unexplained=1.0 - score2,
            )
        )
        push_pair(mid, wid)
    return placements


def refine_rounds(motifs: list[Motif], specs: dict[str, np.ndarray], rounds: int):
    seeds = list(motifs)
    logs = []
    kept: list[Placement] = []
    for r in range(1, rounds + 1):
        print(f"refine round {r}/{rounds}: explain+pursuit on {len(seeds)} motifs...", flush=True)
        t0 = time.time()
        maps, _frac = explain_maps(specs, seeds)
        print(f"  explain done {time.time() - t0:.1f}s; pursuit...", flush=True)
        t1 = time.time()
        kept = heap_pursuit(maps, specs, seeds)
        print(f"  pursuit {len(kept)} placements in {time.time() - t1:.1f}s", flush=True)
        seeds, kept = _drop_small(seeds, kept, N_MIN)
        if seeds:
            _rebuild(seeds, kept, specs, N_COMPONENTS, normalize_patches=True)
            _rescore(seeds, kept, specs, normalize_patches=True)
            seeds, kept = _apply_tau(seeds, kept, TAU, N_MIN)
        widths = {m.motif_id: m.width for m in seeds}
        counts = _recompute_counts(specs, kept, widths)
        cov, n_cov, n_tot = _coverage(counts)
        logs.append(
            {
                "round": r,
                "n_motifs": len(seeds),
                "n_placements": len(kept),
                "coverage": cov,
                "motif_ids": [m.motif_id for m in seeds],
            }
        )
        print(
            f"  after refine {r}: motifs={len(seeds)} place={len(kept)} cov={cov:.4f}",
            flush=True,
        )
        if not seeds:
            break
    return seeds, kept, logs


def evaluate(motifs: list[Motif], wins: list[Window], label: str) -> dict:
    ids = [m.motif_id for m in motifs]
    id_to_idx = {mid: i for i, mid in enumerate(ids)}
    widths = {m.motif_id: m.width for m in motifs}
    specs = {w.window_id: np.asarray(w.data, dtype=np.float64) for w in wins}
    print(f"eval {label}: explain...", flush=True)
    maps, frac_by_win = explain_maps(specs, motifs)
    placements = heap_pursuit(maps, specs, motifs)
    before = len(placements)
    placements = [p for p in placements if p.unexplained <= TAU]

    gap_lists: dict[int, list[float]] = {mid: [] for mid in ids}
    ru_counts: dict[int, Counter] = {mid: Counter() for mid in ids}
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
        ru_idx = int(np.argmax(local_best))
        ru = float(local_best[ru_idx])
        if np.isfinite(ru) and np.isfinite(winner):
            gap_lists[p.motif_id].append(max(0.0, winner - ru))
            ru_counts[p.motif_id][ids[ru_idx]] += 1

    cov, n_cov, n_tot = _coverage(counts2)
    per_motif = []
    all_gaps = []
    for mid in ids:
        gaps = gap_lists[mid]
        all_gaps.extend(gaps)
        if ru_counts[mid] and n_place[mid]:
            top_ru, top_n = ru_counts[mid].most_common(1)[0]
            top_frac = top_n / n_place[mid]
        else:
            top_ru, top_frac = None, None
        per_motif.append(
            {
                "motif_id": mid,
                "width": widths[mid],
                "n_placements": n_place[mid],
                "coverage": (n_place[mid] * widths[mid]) / n_tot if n_tot else 0.0,
                "median_gap": float(np.median(gaps)) if gaps else None,
                "top_runner_up": top_ru,
                "top_runner_up_frac": top_frac,
                "top_runner_up_pct": None if top_frac is None else 100.0 * top_frac,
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
        f"eval {label}: cov={cov:.4f} place={len(placements)} gap={out['median_runner_up_gap']}",
        flush=True,
    )
    return out


def title_for(r: dict) -> str:
    cov_s = f"{100.0 * r['coverage']:.1f}% cov"
    gap = r.get("median_gap")
    gap_s = f"gap {gap:.4f}" if gap is not None else "gap —"
    if r.get("top_runner_up") is None:
        ru_s = "RU —"
    else:
        ru_s = f"RU #{r['top_runner_up']} ({r['top_runner_up_pct']:.0f}%)"
    return f"atom {r['motif_id']}  |  {cov_s}  |  {gap_s}  |  {ru_s}"


def main() -> None:
    for d in (ATOMS, PLOTS, PER_ATOM):
        d.mkdir(parents=True, exist_ok=True)

    d0_stats = json.loads((D0 / "train_per_atom_cov_gap_ru.json").read_text())
    keep_ids = sorted(
        int(r["motif_id"])
        for r in d0_stats
        if r.get("median_gap") is not None and float(r["median_gap"]) >= GAP_KEEP
    )
    drop_ids = sorted(
        int(r["motif_id"])
        for r in d0_stats
        if r.get("median_gap") is None or float(r["median_gap"]) < GAP_KEEP
    )
    print(f"D0 → D1 filter gap>={GAP_KEEP}: keep {len(keep_ids)} drop {drop_ids}", flush=True)

    motifs = []
    d0_atoms = D0 / "dictionary" / "atoms"
    for mid in keep_ids:
        data = np.load(d0_atoms / f"template_{mid:03d}.npy")
        mean = np.load(d0_atoms / f"mean_{mid:03d}.npy")
        motifs.append(Motif(motif_id=mid, data=data, window_id="d0", t_start=0, mean=mean))

    loaded = []
    for role, start in BLOCKS:
        tag = f"{role}{sum(1 for r, _, _ in loaded if r == role) + 1}"
        loaded.append((role, start, load_block(start, tag)))
    train_wins = [w for role, _s, wins in loaded if role == "train" for w in wins]
    test_blocks = [(start, wins) for role, start, wins in loaded if role == "test"]
    train_specs = {w.window_id: np.asarray(w.data, dtype=np.float64) for w in train_wins}
    print(f"train windows: {len(train_wins)}; test blocks: {len(test_blocks)}", flush=True)

    t_ref = time.time()
    motifs, train_placements, refine_logs = refine_rounds(motifs, train_specs, REFINE_ROUNDS)
    refine_sec = time.time() - t_ref
    widths = {m.motif_id: m.width for m in motifs}
    counts = _recompute_counts(train_specs, train_placements, widths)
    train_cov, n_cov, n_tot = _coverage(counts)
    print(
        f"refine done {refine_sec:.1f}s motifs={len(motifs)} place={len(train_placements)} cov={train_cov:.4f}",
        flush=True,
    )

    # save dictionary
    motif_rows = []
    for m in motifs:
        mid = m.motif_id
        np.save(ATOMS / f"template_{mid:03d}.npy", m.data)
        if m.mean is not None:
            np.save(ATOMS / f"mean_{mid:03d}.npy", m.mean)
        n_pl = sum(1 for p in train_placements if p.motif_id == mid)
        motif_rows.append(
            {
                "motif_id": mid,
                "width": m.width,
                "n_freq": m.n_freq,
                "n_components": m.n_components,
                "n_placements": n_pl,
            }
        )
    summary = {
        "name": "D1",
        "parent": "D0",
        "filter": f"drop D0 atoms with train median_gap < {GAP_KEEP}",
        "dropped_motif_ids": drop_ids,
        "kept_from_d0": keep_ids,
        "refine_rounds": REFINE_ROUNDS,
        "refine_logs": refine_logs,
        "wav": str(DF20),
        "layout": "alternating 2h train,test,train,test",
        "block_sec": BLOCK_SEC,
        "blocks": [
            {
                "role": role,
                "start_sec": start,
                "end_sec": start + BLOCK_SEC,
                "utc_start": utc(start),
                "utc_end": utc(start + BLOCK_SEC),
                "contains_lei2": start <= LEI2_START < start + BLOCK_SEC,
                "contains_lei3": start <= LEI3_START < start + BLOCK_SEC,
                "n_windows": len(wins),
            }
            for role, start, wins in loaded
        ],
        "whitening": "spectro.window_spectrogram",
        "n_rows": N_ROWS,
        "coverage": train_cov,
        "n_bins_covered": n_cov,
        "n_bins_total": n_tot,
        "n_motifs": len(motifs),
        "n_placements": len(train_placements),
        "refine_wall_sec": refine_sec,
        "knobs": {
            "k": K,
            "eps": EPS,
            "tau": TAU,
            "n_min": N_MIN,
            "n_components": N_COMPONENTS,
            "normalize_patches": True,
            "refine_rounds": REFINE_ROUNDS,
            "gap_keep": GAP_KEEP,
        },
        "motifs": motif_rows,
    }
    (OUT / "dictionary" / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    # evaluate
    evals = {}
    for i, (start, wins) in enumerate(test_blocks, 1):
        evals[f"test{i}"] = {**evaluate(motifs, wins, f"test{i}"), "start_sec": start, "utc_start": utc(start)}
    all_test = [w for _s, wins in test_blocks for w in wins]
    evals["test_all"] = evaluate(motifs, all_test, "test_all")
    evals["train_all"] = evaluate(motifs, train_wins, "train_all")
    (OUT / "score_df20_whitened.json").write_text(json.dumps(evals, indent=2) + "\n")

    # train sorted rows for plots
    train_rows = sorted(evals["train_all"]["per_motif"], key=lambda r: -r["coverage"])
    for r in train_rows:
        r["coverage_pct"] = 100.0 * r["coverage"]
    (OUT / "train_per_atom_cov_gap_ru.json").write_text(json.dumps(train_rows, indent=2) + "\n")

    hz_per_bin = float(spectro.RATE) / float(spectro.FFTL)
    f0 = int(spectro.FIRST_BIN) * hz_per_bin
    n_keep = min(N_ROWS, max(1, int(np.floor((5000.0 - f0) / hz_per_bin)) + 1))
    means = {m.motif_id: np.asarray(m.mean if m.mean is not None else m.basis[0]) for m in motifs}

    for r in train_rows:
        mid = int(r["motif_id"])
        arr = means[mid][:n_keep]
        vmax = max(float(np.percentile(np.abs(arr), 99)) if arr.size else 1.0, 1e-6)
        fig, ax = plt.subplots(figsize=(5.0, 3.6))
        extent = [0, arr.shape[1], f0, f0 + arr.shape[0] * hz_per_bin]
        im = ax.imshow(arr, aspect="auto", origin="lower", cmap="magma", vmin=-vmax, vmax=vmax, extent=extent)
        ax.set_title(title_for(r), fontsize=8)
        ax.set_xlabel("time bin")
        ax.set_ylabel("Hz")
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        fig.tight_layout()
        fig.savefig(PER_ATOM / f"mean_{mid:03d}_0_5000Hz.png", dpi=120, bbox_inches="tight")
        plt.close(fig)

    def plot_grid(title: str, path: Path) -> None:
        n = len(train_rows)
        ncols = min(5, max(1, n))
        nrows = max(1, (n + ncols - 1) // ncols)
        fig, axes = plt.subplots(nrows, ncols, figsize=(3.4 * ncols, 3.0 * nrows), squeeze=False)
        for i, r in enumerate(train_rows):
            ax = axes[i // ncols][i % ncols]
            arr = means[int(r["motif_id"])][:n_keep]
            vmax = max(float(np.percentile(np.abs(arr), 99)) if arr.size else 1.0, 1e-6)
            extent = [0, arr.shape[1], f0, f0 + arr.shape[0] * hz_per_bin]
            ax.imshow(arr, aspect="auto", origin="lower", cmap="magma", vmin=-vmax, vmax=vmax, extent=extent)
            ax.set_title(title_for(r), fontsize=6.5)
            ax.set_ylabel("Hz", fontsize=7)
            ax.tick_params(labelsize=6)
        for j in range(n, nrows * ncols):
            axes[j // ncols][j % ncols].axis("off")
        fig.suptitle(title)
        fig.tight_layout()
        fig.savefig(path, dpi=140, bbox_inches="tight")
        plt.close(fig)

    plot_grid("D1 — means full / 0–5000 Hz (sorted by train coverage)", PLOTS / "all_means_full.png")
    plot_grid("D1 — means 0–5000 Hz (sorted by train coverage)", PLOTS / "all_means_0_5000Hz.png")

    # coverage vs gap chart
    ids = [str(r["motif_id"]) for r in train_rows]
    covs = [r["coverage"] for r in train_rows]
    gaps = [r["median_gap"] if r["median_gap"] is not None else np.nan for r in train_rows]
    fig, ax1 = plt.subplots(figsize=(14, 5.2))
    x = np.arange(len(train_rows))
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
    finite = [g for g in gaps if np.isfinite(g)]
    ax2.set_ylim(0, max(1.05 * max(finite), 0.1) if finite else 0.1)
    ax2.axhline(0.1, color="#F58518", linestyle="--", alpha=0.45, linewidth=1)
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper right", frameon=True)
    fig.suptitle("D1 train per-atom coverage and median gap (sorted by coverage)", fontsize=12)
    fig.tight_layout()
    fig.savefig(PLOTS / "train_per_atom_coverage_gap.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    def fmt_motif(rows):
        lines = ["| atom | width | placements | median_gap |", "| ---: | ---: | ---: | ---: |"]
        for r in rows:
            mg = r["median_gap"]
            mg_s = f"{mg:.4f}" if mg is not None else "—"
            lines.append(f"| {r['motif_id']} | {r['width']} | {r['n_placements']} | {mg_s} |")
        return "\n".join(lines)

    block_lines = []
    for b in summary["blocks"]:
        flags = []
        if b["contains_lei2"]:
            flags.append("Lei2")
        if b["contains_lei3"]:
            flags.append("Lei3")
        flag = ", ".join(flags) if flags else "—"
        block_lines.append(
            f"| {b['role']} | {b['start_sec']:.0f}–{b['end_sec']:.0f} | {b['utc_start']} | {b['utc_end']} | {b['n_windows']} | {flag} |"
        )
    refine_lines = "\n".join(
        f"| {p['round']} | {p['n_motifs']} | {p['n_placements']} | {float(p['coverage']):.4f} |"
        for p in refine_logs
    )
    ids_final = [m.motif_id for m in motifs]
    ta, te = evals["train_all"], evals["test_all"]
    t1, t2 = evals["test1"], evals["test2"]
    per_atom_imgs = "\n".join(
        f"![atom {r['motif_id']}](plots/per_atom/mean_{int(r['motif_id']):03d}_0_5000Hz.png)\n"
        for r in train_rows
    )

    md = f"""# Dictionary **D1** — from D0 (gap≥{GAP_KEEP}), refine×{REFINE_ROUNDS} (df20 whitened, normalized)

**Name: D1**

Derived from **D0** (`lei23_df20_2h_alt_normalized`) by removing atoms whose **train median gap < {GAP_KEEP}**,
then running **{REFINE_ROUNDS}** pursue → rebuild → τ-filter refine rounds on the same alternating
2-hour train blocks.

Dropped from D0: `{drop_ids}`  
Kept from D0 (before refine): `{keep_ids}`

## Block layout

| role | `start_sec`–end | UTC start | UTC end | windows | contains |
| --- | --- | --- | --- | ---: | --- |
{chr(10).join(block_lines)}

Lei2 starts at {LEI2_START:.0f}s; Lei3 at {LEI3_START:.0f}s.

WAV: `{DF20}`  
Whitening: `spectro.window_spectrogram` ({N_ROWS} rows).

## Build (filter + refine on pooled train, {len(train_wins)} windows)

| field | value |
| --- | --- |
| parent | D0 |
| filter | drop train median_gap < {GAP_KEEP} |
| method | heap pursuit + `_rebuild` / `_rescore` / `_apply_tau` |
| `normalize_patches` | **True** |
| `k` / `tau` / `n_components` | {K} / {TAU} / {N_COMPONENTS} |
| `n_min` | {N_MIN} |
| refine rounds | {REFINE_ROUNDS} |
| **train coverage (after refine)** | **{train_cov:.4f}** |
| motifs | {len(motifs)} |
| placements | {len(train_placements)} |
| wall time | {refine_sec:.1f}s |
| motif ids | `{ids_final}` |

| refine | motifs | placements | coverage |
| ---: | ---: | ---: | ---: |
{refine_lines}

Dictionary **D1**: `{OUT / "dictionary"}`

## Evaluate (whitened df20, normalize=True, τ={TAU})

Gap = winner explained fraction − best nearby other atom (shift ±{RUNNER_SHIFT}).

| split | coverage | placements | median unexplained | median_runner_up_gap |
| --- | ---: | ---: | ---: | ---: |
| **train (pooled)** | **{ta['coverage']:.4f}** | {ta['n_placements']} | {ta['median_unexplained']:.4f} | {ta['median_runner_up_gap']:.4f} |
| **test (pooled)** | **{te['coverage']:.4f}** | {te['n_placements']} | {te['median_unexplained']:.4f} | {te['median_runner_up_gap']:.4f} |
| test1 @ {t1['start_sec']:.0f}s | {t1['coverage']:.4f} | {t1['n_placements']} | {t1['median_unexplained']:.4f} | {t1['median_runner_up_gap']:.4f} |
| test2 @ {t2['start_sec']:.0f}s | {t2['coverage']:.4f} | {t2['n_placements']} | {t2['median_unexplained']:.4f} | {t2['median_runner_up_gap']:.4f} |

### Train coverage vs median gap (per atom, sorted by coverage)

Coverage per atom = `(placements × width) / n_bins_total` on the pooled train split.

![train per-atom coverage and median gap](plots/train_per_atom_coverage_gap.png)

### Per-motif — test (pooled)

{fmt_motif(te['per_motif'])}

### Per-motif — train (pooled)

{fmt_motif(ta['per_motif'])}

### Per-motif — test1

{fmt_motif(t1['per_motif'])}

### Per-motif — test2

{fmt_motif(t2['per_motif'])}

## Atom spectrograms (means, 0–5000 Hz)

![all means full](plots/all_means_full.png)

![all means 0–5000 Hz](plots/all_means_0_5000Hz.png)

## Per-atom means (0–5000 Hz), sorted by train coverage

Figure title: coverage %, median gap, most common runner-up and its share of placements.

{per_atom_imgs}
"""
    (OUT / "SUMMARY.md").write_text(md, encoding="utf-8")
    print("wrote", OUT / "SUMMARY.md")
    print("DONE")


if __name__ == "__main__":
    main()
