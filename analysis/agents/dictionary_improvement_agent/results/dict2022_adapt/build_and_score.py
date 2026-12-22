#!/usr/bin/env python3
"""Adapt dict2023 to 2022: place/refine the 17 dict2023 atoms, then grow if needed.

Data: 10 consecutive hours of SOCAL_H_73_HE (every hourly mean minute-energy
``average_ratio`` >= 0.2), alternating train, test, train, ... (5 h + 5 h).

1. Copy dict2023's 17 learned atoms (ids kept).
2. ``N_ADAPT`` iterations on train: place all atoms (``learn._pursuit``
   semantics, GPU explain + C greedy), then refit every atom with >= ``n_min``
   placements from its placements (``_rebuild`` PCA, as the learner's refine).
3. If train coverage < ``GROW_BELOW``: continue with ``learn_limited_overlap``
   warm-started from the adapted atoms (adds and refines new atoms).
4. Evaluate train and test; write SUMMARY.md.
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ANALYSIS = HERE.parents[3]
REPO = ANALYSIS.parent
sys.path.insert(0, str(REPO))

import cupy as cp  # noqa: E402
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from analysis.dict_HMM.find_songs import spectro  # noqa: E402
from analysis.dict_learning.code.core import Window  # noqa: E402
from analysis.dict_learning.code.io import Detection  # noqa: E402
from analysis.dictionary_learning_limited_overlap import learn as learn_mod  # noqa: E402
from analysis.dictionary_learning_limited_overlap.learn import (  # noqa: E402
    Motif,
    Placement,
    _rebuild,
    build_length_stats_motifs,
    default_bg_stride,
    learn_limited_overlap,
)
from analysis.dictionary_learning_limited_overlap.scan import gpu, native  # noqa: E402
from analysis.dictionary_learning_limited_overlap.scan.year import load_dictionary  # noqa: E402

DICT2023 = ANALYSIS / "dictionaries" / "dict2023"
WAV = Path("/mnt/sdb/SiteH/SOCAL_H_73_HE/SOCAL_H_73_HE_disk01_df20/SOCAL_H_73_HE_220110_021000_df20.x.wav")
FILE_START = datetime(2022, 1, 10, 2, 10, 0)
ENERGY_CSV = Path("/home/yfreund/whale_processing/12TB_results") / f"{WAV.name}.minute_energy.csv"
RANGE_START_SEC = 95 * 60
N_HOURS = 10

N_ROWS = 736
WINDOW_SEC = 75
BLOCK_SEC = 3600
HOP = int(spectro.STEP)
N_ADAPT = 10
GROW_BELOW = 0.5
KNOBS = {
    "k": 1, "eps": 0.01, "tau": 0.7, "gap": 0.05, "tau_bg": -0.12, "runner_shift": 3,
    "n_min": 3, "n_components": 5, "w_min": 10, "w_max": 40, "m": 30, "refine_iters": 2,
    "max_outer": 80, "min_coverage": 0.95, "max_learned": 45, "bg_max_patches": 50_000,
    "max_empty_passes": 10, "seed_stride": 4, "affinity_rho": 0.85, "normalize_patches": True,
}
BG_STRIDE = default_bg_stride(KNOBS["w_max"])
NEW_ID_OFFSET = 1000
DEVICE = 0
EXACT_PCA_MAX_PATCHES = 3000

_exact_principal_components = learn_mod._principal_components


def _principal_components_fast(patches, n_components):
    """``learn._principal_components`` with a randomized top-k SVD for large patch sets.

    The exact version eigendecomposes the n×n Gram matrix (n³); with ~14k
    background patches per width that is minutes per width.
    """
    if len(patches) <= EXACT_PCA_MAX_PATCHES:
        return _exact_principal_components(patches, n_components)
    from sklearn.utils.extmath import randomized_svd

    stacked = np.stack([np.asarray(p, dtype=np.float64) for p in patches], axis=0)
    mean = stacked.mean(axis=0)
    flat = (stacked - mean).reshape(len(patches), -1)
    del stacked
    k = min(int(n_components), len(patches))
    _u, s, vt = randomized_svd(flat, k, n_oversamples=20, n_iter=10, random_state=0)
    basis = []
    for sv, comp in zip(s, vt):
        if sv <= 0.0:
            break
        if float(np.dot(comp, mean.ravel())) < 0.0:
            comp = -comp
        basis.append(comp.reshape(mean.shape))
    if not basis:
        return (mean / np.linalg.norm(mean))[None]
    return np.stack(basis)


learn_mod._principal_components = _principal_components_fast


# --------------------------------------------------------------------------- data


def blocks() -> list[dict]:
    import pandas as pd

    e = pd.read_csv(ENERGY_CSV, usecols=["minute_index", "average_ratio"])["average_ratio"].to_numpy()
    out = []
    for i in range(N_HOURS):
        s = RANGE_START_SEC + i * BLOCK_SEC
        m0 = s // 60
        out.append({
            "role": "train" if i % 2 == 0 else "test",
            "wav": str(WAV),
            "start_sec": s,
            "utc_start": (FILE_START + timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M:%S"),
            "mean_energy": float(e[m0 : m0 + 60].mean()),
        })
    return out


def load_hour(blk: dict, label: str) -> list[Window]:
    samples = spectro.read_seconds(WAV, float(blk["start_sec"]), float(BLOCK_SEC))
    win = WINDOW_SEC * spectro.SOURCE_RATE
    hz0 = spectro.FIRST_BIN * spectro.RATE / spectro.FFTL
    out = []
    for i in range(BLOCK_SEC // WINDOW_SEC):
        data = spectro.window_spectrogram(samples[i * win : (i + 1) * win], N_ROWS)
        n_cols = int(data.shape[1])
        start = int(blk["start_sec"] * spectro.SOURCE_RATE) + 1 + i * HOP * n_cols
        out.append(Window(
            window_id=f"{label}_w{i:03d}", data=np.asarray(data, dtype=np.float64),
            start_sample=start, end_sample=start + HOP * n_cols - 1, overlap=HOP,
            fftl=int(spectro.FFTL), sample_freq=float(spectro.RATE),
            start_freq=float(hz0), end_freq=float(hz0 + N_ROWS * spectro.RATE / spectro.FFTL),
        ))
    return out


def energy_detections(windows: list[Window], top_k: int = 40, stride: int = 8) -> list[Detection]:
    dets, idx = [], 0
    for w in windows:
        scored = []
        for width in range(KNOBS["w_min"], KNOBS["w_max"] + 1):
            for t0 in range(0, w.data.shape[1] - width + 1, stride):
                e = float(np.linalg.norm(w.data[:, t0 : t0 + width]))
                if e > 0:
                    scored.append((e, t0, width))
        scored.sort(key=lambda x: -x[0])
        for _e, t0, width in scored[:top_k]:
            g0 = int(w.start_sample) + t0 * HOP
            dets.append(Detection(start_time=g0, end_time=g0 + width * HOP - 1, index=idx, fname=w.window_id))
            idx += 1
    return dets


# --------------------------------------------------------------------------- fast place / score


class Scorer:
    """GPU maps + C pursuit over a fixed window set (identical to ``learn._pursuit``)."""

    def __init__(self, windows: list[Window]):
        self.ids = [w.window_id for w in windows]
        self.specs = {w.window_id: w.data for w in windows}
        with cp.cuda.Device(DEVICE):
            self.stack = cp.asarray(np.stack([w.data for w in windows]))
        self.n_time = int(windows[0].data.shape[1])

    def maps(self, motifs: list[Motif], chunk: int = 48):
        with cp.cuda.Device(DEVICE):
            ex = gpu.GpuExplainer(motifs, n_time=self.n_time)
            fr, en = [], []
            for i in range(0, self.stack.shape[0], chunk):
                f, e = ex(self.stack[i : i + chunk])
                fr.append(cp.asnumpy(f))
                en.append(cp.asnumpy(e))
            del ex
            cp.get_default_memory_pool().free_all_blocks()
        return np.concatenate(fr), np.concatenate(en)

    def place(self, motifs: list[Motif]):
        """All eps-accepted placements (pre-tau) + per-placement stats."""
        fr, en = self.maps(motifs)
        layout = native.DictLayout.from_motifs(motifs)
        picks = native.scan_windows(
            fr, en, layout, gap=KNOBS["gap"], tau_bg=KNOBS["tau_bg"],
            runner_shift=KNOBS["runner_shift"], n_threads=16,
        )
        idx = native.merge_block(picks, eps=KNOBS["eps"])
        placements = [
            Placement(
                motif_id=int(layout.motif_ids[picks.motif[j]]), window_id=self.ids[picks.window[j]],
                t_start=int(picks.start[j]), amplitude=0.0, unexplained=float(1.0 - picks.score[j]),
            )
            for j in idx
        ]
        win, mot, st = picks.window[idx], picks.motif[idx], picks.start[idx]
        bg = layout.bg_row[mot]
        winner = fr[win, mot, st]
        nov = np.where(bg >= 0, winner - fr[win, np.maximum(bg, 0), st], np.nan)
        stats = {"gap": picks.gap[idx], "div": picks.div[idx], "novelty": nov}
        return placements, stats

    def evaluate(self, motifs: list[Motif]) -> dict:
        placements, stats = self.place(motifs)
        keep = np.array([p.unexplained <= KNOBS["tau"] for p in placements], dtype=bool)
        widths = {m.motif_id: m.width for m in motifs}
        n_tot = len(self.ids) * self.n_time
        covered = sum(widths[p.motif_id] for p, k in zip(placements, keep) if k)

        def med(a):
            a = np.asarray(a, dtype=np.float64)
            a = a[np.isfinite(a)]
            return float(np.median(a)) if a.size else None

        mids = np.array([p.motif_id for p in placements])
        unexp = np.array([p.unexplained for p in placements])
        per = []
        for m in motifs:
            if m.is_length_stats:
                continue
            sel = keep & (mids == m.motif_id) if mids.size else np.zeros(0, bool)
            n = int(sel.sum())
            per.append({
                "motif_id": m.motif_id, "width": m.width, "n_placements": n,
                "coverage": n * m.width / n_tot,
                "median_unexplained": med(unexp[sel]) if n else None,
                "median_gap": med(stats["gap"][sel]) if n else None,
                "median_diversity_gap": med(stats["div"][sel]) if n else None,
                "median_novelty_delta": med(stats["novelty"][sel]) if n else None,
            })
        return {
            "coverage": covered / n_tot, "n_bins_total": n_tot, "n_bins_covered": int(covered),
            "n_placements": int(keep.sum()), "n_placements_before_tau": len(placements),
            "median_unexplained": med(unexp[keep]) if keep.any() else None,
            "median_gap": med(stats["gap"][keep]) if keep.any() else None,
            "median_diversity_gap": med(stats["div"][keep]) if keep.any() else None,
            "median_novelty_delta": med(stats["novelty"][keep]) if keep.any() else None,
            "per_motif": per,
        }


# --------------------------------------------------------------------------- helpers


def copy_motif(m: Motif, *, motif_id: int | None = None) -> Motif:
    return Motif(
        motif_id=m.motif_id if motif_id is None else motif_id,
        data=np.array(m.data, dtype=np.float64, copy=True), window_id=str(m.window_id), t_start=int(m.t_start),
        mean=None if m.mean is None else np.array(m.mean, dtype=np.float64, copy=True), frozen=bool(m.frozen),
    )


def mean_cos(a: Motif, b: Motif) -> float:
    x = a.mean if a.mean is not None else a.basis[0]
    y = b.mean if b.mean is not None else b.basis[0]
    return float(np.sum(x * y) / (np.linalg.norm(x) * np.linalg.norm(y)))


def subspace(a: Motif, b: Motif) -> float:
    qa, _ = np.linalg.qr(a.basis.reshape(a.basis.shape[0], -1).T)
    qb, _ = np.linalg.qr(b.basis.reshape(b.basis.shape[0], -1).T)
    s = np.linalg.svd(qa.T @ qb, compute_uv=False)
    return float(np.sum(s**2) / min(qa.shape[1], qb.shape[1]))


def save_dictionary(motifs: list[Motif], out: Path, summary: dict) -> None:
    atoms = out / "atoms"
    atoms.mkdir(parents=True, exist_ok=True)
    for old in atoms.glob("*.npy"):
        old.unlink()
    for m in motifs:
        np.save(atoms / f"template_{m.motif_id:03d}.npy", m.data)
        if m.mean is not None:
            np.save(atoms / f"mean_{m.motif_id:03d}.npy", m.mean)
    summary = {**summary, "motifs": [
        {"motif_id": m.motif_id, "width": m.width, "n_freq": m.n_freq, "n_components": m.n_components,
         "frozen": bool(m.frozen), "is_length_stats": bool(m.is_length_stats)} for m in motifs
    ]}
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


def plot_adapted(orig: list[Motif], adapted: dict[int, Motif], path: Path) -> None:
    hz = spectro.RATE / spectro.FFTL
    ticks = [50, 500, 5000]
    n = len(orig)
    fig, axes = plt.subplots(n, 2, figsize=(7, 1.9 * n + 0.6), squeeze=False)
    for r, a in enumerate(orig):
        for c, (lab, m) in enumerate(((f"dict2023 {a.motif_id} (w{a.width})", a),
                                      (f"adapted {a.motif_id}  cos {mean_cos(a, adapted[a.motif_id]):.2f}", adapted[a.motif_id]))):
            img = m.mean if m.mean is not None else m.basis[0]
            f_edges = (spectro.FIRST_BIN + np.arange(img.shape[0] + 1) - 0.5) * hz
            t_edges = np.arange(m.width + 1) * spectro.STEP / spectro.RATE
            ax = axes[r, c]
            ax.pcolormesh(t_edges, f_edges, img, cmap="jet", vmin=float(img.min()), vmax=float(img.max()),
                          shading="flat", rasterized=True)
            ax.set_yscale("log")
            ax.set_ylim(f_edges[0], ticks[-1])
            ax.set_yticks(ticks)
            ax.set_yticklabels([str(t) for t in ticks])
            ax.minorticks_off()
            ax.set_title(lab, fontsize=9)
            ax.tick_params(labelsize=7)
            if c == 0:
                ax.set_ylabel("Hz", fontsize=8)
    fig.suptitle(f"Mean templates: dict2023 (left) vs adapted after {N_ADAPT} iterations (right); "
                 f"data band {f_edges[0]:.0f}–{f_edges[-1]:.0f} Hz", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 1 - 0.5 / (1.9 * n + 0.6)))
    fig.savefig(path, dpi=110)
    plt.close(fig)


# --------------------------------------------------------------------------- main


def main() -> None:
    t_start = time.time()
    blks = blocks()
    (HERE / "BLOCKS.json").write_text(json.dumps({
        "energy_source": str(ENERGY_CSV), "energy_threshold": 0.2,
        "layout": "10 consecutive hours, alternating train/test", "blocks": blks}, indent=2) + "\n")
    train_wins, test_wins = [], []
    for i, b in enumerate(blks):
        print(f"load {b['role']} {b['utc_start']} energy {b['mean_energy']:.3f}", flush=True)
        (train_wins if b["role"] == "train" else test_wins).extend(load_hour(b, f"{b['role']}{i}"))
    train_wins.sort(key=lambda w: (w.start_sample, w.window_id))
    train_specs = {w.window_id: w.data for w in train_wins}

    bg = build_length_stats_motifs(
        train_wins, w_min=KNOBS["w_min"], w_max=KNOBS["w_max"], n_components=KNOBS["n_components"],
        n_min=KNOBS["n_min"], normalize_patches=True, stride=BG_STRIDE,
        max_patches=KNOBS["bg_max_patches"], rng=np.random.default_rng(0), per_width=True,
    )
    m23, _ = load_dictionary(DICT2023)
    orig = [copy_motif(m) for m in m23 if not m.is_length_stats]
    atoms = [copy_motif(m) for m in orig]
    for m in atoms:
        m.frozen = False
    print(f"background {len(bg)} widths; warm atoms {len(atoms)}", flush=True)

    train_sc, test_sc = Scorer(train_wins), Scorer(test_wins)
    base_train = train_sc.evaluate([*bg, *atoms])
    base_test = test_sc.evaluate([*bg, *atoms])
    print(f"dict2023 as-is: train {base_train['coverage']:.4f} test {base_test['coverage']:.4f}", flush=True)

    history = []
    prev = {m.motif_id: copy_motif(m) for m in atoms}
    for it in range(1, N_ADAPT + 1):
        placements, _ = train_sc.place([*bg, *atoms])
        counts = {}
        for p in placements:
            counts[p.motif_id] = counts.get(p.motif_id, 0) + 1
        refit = [m for m in atoms if counts.get(m.motif_id, 0) >= KNOBS["n_min"]]
        _rebuild(refit, [p for p in placements if counts[p.motif_id] >= KNOBS["n_min"]],
                 train_specs, KNOBS["n_components"], normalize_patches=True)
        ev = train_sc.evaluate([*bg, *atoms])
        step = [mean_cos(prev[m.motif_id], m) for m in refit]
        history.append({
            "iter": it, "placements_used_for_refit": len(placements), "n_refit": len(refit),
            "not_refit": [m.motif_id for m in atoms if m not in refit],
            "train_coverage_after_refit": ev["coverage"], "n_placements_after_tau": ev["n_placements"],
            "min_step_mean_cos": min(step) if step else None, "median_step_mean_cos": float(np.median(step)) if step else None,
        })
        print(f"iter {it}: refit {len(refit)}/{len(atoms)} on {len(placements)} placements → train cov "
              f"{ev['coverage']:.4f} (min step cos {history[-1]['min_step_mean_cos']})", flush=True)
        prev = {m.motif_id: copy_motif(m) for m in atoms}

    adapt_train = train_sc.evaluate([*bg, *atoms])
    adapt_test = test_sc.evaluate([*bg, *atoms])
    adapted = {m.motif_id: copy_motif(m) for m in atoms}
    final = [*bg, *atoms]
    grow = None
    if adapt_train["coverage"] < GROW_BELOW:
        print(f"train coverage {adapt_train['coverage']:.4f} < {GROW_BELOW}: growing new atoms", flush=True)
        t0 = time.time()
        res = learn_limited_overlap(
            train_wins, energy_detections(train_wins),
            k=KNOBS["k"], eps=KNOBS["eps"], w_min=KNOBS["w_min"], w_max=KNOBS["w_max"], m=KNOBS["m"],
            n_min=KNOBS["n_min"], refine_iters=KNOBS["refine_iters"], tau=KNOBS["tau"],
            max_outer=KNOBS["max_outer"], min_coverage=KNOBS["min_coverage"],
            n_components=KNOBS["n_components"], normalize_patches=True, gap=KNOBS["gap"],
            runner_shift=KNOBS["runner_shift"], max_learned=KNOBS["max_learned"], bg_stride=BG_STRIDE,
            bg_max_patches=KNOBS["bg_max_patches"], tau_bg=KNOBS["tau_bg"],
            max_empty_passes=KNOBS["max_empty_passes"], bg_per_width=True, seed_stride=KNOBS["seed_stride"],
            affinity_rho=KNOBS["affinity_rho"], local_uncovered_diversity=False,
            initial_learned=atoms, rng=0,
        )
        warm_first = KNOBS["w_max"] + 1
        id_map = {warm_first + i: m.motif_id for i, m in enumerate(atoms)}
        final = []
        for m in res.motifs:
            if m.is_length_stats:
                final.append(m)
            elif m.motif_id in id_map:
                src = adapted[id_map[m.motif_id]]
                assert np.array_equal(m.data, src.data), "warm-start id mapping broken"
                final.append(copy_motif(m, motif_id=src.motif_id))
            else:
                final.append(copy_motif(m, motif_id=NEW_ID_OFFSET + m.motif_id))
        kept_ids = {m.motif_id for m in final}
        grow = {
            "wall_sec": time.time() - t0, "stop_reason": res.stop_reason, "passes": res.passes,
            "pruned_adapted": [m.motif_id for m in atoms if m.motif_id not in kept_ids],
            "new_ids": [m.motif_id for m in final if not m.is_length_stats and m.motif_id >= NEW_ID_OFFSET],
        }
        print(f"grow done {grow['wall_sec']:.0f}s: +{len(grow['new_ids'])} new, pruned {grow['pruned_adapted']}", flush=True)

    final_train = train_sc.evaluate(final)
    final_test = test_sc.evaluate(final)
    learned = [m for m in final if not m.is_length_stats]
    save_dictionary(final, HERE / "dictionary", {
        "name": "dict2022_adapt", "warm_start": str(DICT2023), "blocks": blks, "knobs": KNOBS,
        "n_adapt_iterations": N_ADAPT, "grow_below": GROW_BELOW, "grew": grow is not None,
        "produced_utc": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
    })
    (HERE / "plots").mkdir(exist_ok=True)
    plot_adapted(orig, adapted, HERE / "plots" / "adapted_vs_dict2023.png")
    scores = {"dict2023_asis": {"train": base_train, "test": base_test},
              "adapted": {"train": adapt_train, "test": adapt_test},
              "final": {"train": final_train, "test": final_test},
              "history": history, "grow": grow}
    (HERE / "score_df20_whitened.json").write_text(json.dumps(scores, indent=2) + "\n")
    write_summary(blks, orig, adapted, history, scores, grow, learned, time.time() - t_start)
    print(f"done in {time.time() - t_start:.0f}s → {HERE / 'SUMMARY.md'}", flush=True)


def f4(x):
    return "—" if x is None else f"{x:.4f}"


def write_summary(blks, orig, adapted, history, scores, grow, learned, wall) -> None:
    b, a, f = scores["dict2023_asis"], scores["adapted"], scores["final"]
    L = [
        "# dict2022 by adaptation of dict2023",
        "",
        f"10 consecutive hours of `{WAV.name}` (every hourly mean minute-energy `average_ratio` ≥ 0.2), "
        "alternating train / test (5 h + 5 h). The 17 dict2023 learned atoms were copied as the starting "
        f"dictionary and put through **{N_ADAPT} place-and-refine iterations** on the train hours: place all "
        "atoms with the dictionary's pursuit (novelty and diversity gates, k=1), then refit each atom with at "
        f"least `n_min={KNOBS['n_min']}` placements from its placements (mean + {KNOBS['n_components']} PCA "
        "components of the unit-normalized patches, as in the learner's refine). "
        f"New atoms are added only if train coverage stays below {GROW_BELOW:.0%}.",
        "",
        "## Blocks",
        "",
        "| role | UTC start | start_sec in file | mean energy |",
        "| --- | --- | ---: | ---: |",
        *[f"| {x['role']} | {x['utc_start']} | {x['start_sec']} | {x['mean_energy']:.3f} |" for x in blks],
        "",
        "## Performance",
        "",
        "| dictionary | split | coverage | placements | median unexplained | median gap | median diversity gap | median novelty Δ |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, sc in (("dict2023 as-is", b), (f"adapted ({N_ADAPT} iters)", a)) + ((("adapted + new atoms", f),) if grow else ()):
        for split in ("train", "test"):
            s = sc[split]
            L.append(f"| {name} | {split} | **{s['coverage']:.4f}** | {s['n_placements']} | {f4(s['median_unexplained'])} | "
                     f"{f4(s['median_gap'])} | {f4(s['median_diversity_gap'])} | {f4(s['median_novelty_delta'])} |")
    L += [
        "",
        "Coverage = fraction of spectrogram columns covered by placements with unexplained ≤ "
        f"`tau={KNOBS['tau']}`. Gates: `gap={KNOBS['gap']}`, `tau_bg={KNOBS['tau_bg']}`, `k=1`, `eps={KNOBS['eps']}`.",
        "",
        "## Adaptation iterations (train)",
        "",
        "| iter | placements used | atoms refit | train coverage after refit | min / median step mean-cos | not refit (< n_min placements) |",
        "| ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for h in history:
        L.append(f"| {h['iter']} | {h['placements_used_for_refit']} | {h['n_refit']} | {h['train_coverage_after_refit']:.4f} | "
                 f"{f4(h['min_step_mean_cos'])} / {f4(h['median_step_mean_cos'])} | {', '.join(map(str, h['not_refit'])) or '—'} |")
    L += [
        "",
        "Step mean-cos = cosine between an atom's mean template before and after that iteration (1 = no change).",
        "",
        "## The 17 dict2023 atoms after adaptation",
        "",
        "| atom | width | comps 2023→adapted | mean cos vs 2023 | subspace vs 2023 | train cov as-is → adapted | test cov as-is → adapted | test median div gap (adapted) |",
        "| ---: | ---: | --- | ---: | ---: | --- | --- | ---: |",
    ]
    pa = {r["motif_id"]: r for r in a["test"]["per_motif"]}
    ptr = {r["motif_id"]: r for r in a["train"]["per_motif"]}
    bte = {r["motif_id"]: r for r in b["test"]["per_motif"]}
    btr = {r["motif_id"]: r for r in b["train"]["per_motif"]}
    for o in sorted(orig, key=lambda o: -pa[o.motif_id]["coverage"]):
        m = adapted[o.motif_id]
        L.append(f"| {o.motif_id} | {o.width} | {o.n_components}→{m.n_components} | {mean_cos(o, m):.3f} | {subspace(o, m):.3f} | "
                 f"{btr[o.motif_id]['coverage']:.4f} → {ptr[o.motif_id]['coverage']:.4f} | "
                 f"{bte[o.motif_id]['coverage']:.4f} → {pa[o.motif_id]['coverage']:.4f} | {f4(pa[o.motif_id]['median_diversity_gap'])} |")
    if grow:
        ftr = {r["motif_id"]: r for r in f["train"]["per_motif"]}
        fte = {r["motif_id"]: r for r in f["test"]["per_motif"]}
        L += [
            "",
            "## Growth (new atoms)",
            "",
            f"`learn_limited_overlap` warm-started from the adapted atoms: stop `{grow['stop_reason']}`, "
            f"{len(grow['new_ids'])} new atoms, adapted atoms pruned: {', '.join(map(str, grow['pruned_adapted'])) or 'none'} "
            f"({grow['wall_sec'] / 60:.1f} min).",
            "",
            "| atom | width | origin | train cov | test cov | test median div gap |",
            "| ---: | ---: | --- | ---: | ---: | ---: |",
        ]
        for m in sorted(learned, key=lambda m: -fte[m.motif_id]["coverage"]):
            L.append(f"| {m.motif_id} | {m.width} | {'new 2022' if m.motif_id >= NEW_ID_OFFSET else 'adapted dict2023'} | "
                     f"{ftr[m.motif_id]['coverage']:.4f} | {fte[m.motif_id]['coverage']:.4f} | {f4(fte[m.motif_id]['median_diversity_gap'])} |")
    else:
        L += ["", f"Train coverage after adaptation ≥ {GROW_BELOW:.0%}, so no new atoms were added."]
    L += [
        "",
        "## Templates",
        "",
        "![adapted vs dict2023](plots/adapted_vs_dict2023.png)",
        "",
        f"Dictionary: `dictionary/` ({len(learned)} learned atoms; new atoms have ids ≥ {NEW_ID_OFFSET}). "
        f"Scores: `score_df20_whitened.json`. Wall time {wall / 60:.1f} min. Driver: `build_and_score.py`.",
        "",
    ]
    (HERE / "SUMMARY.md").write_text("\n".join(L))


def plot_only() -> None:
    m23, _ = load_dictionary(DICT2023)
    orig = [m for m in m23 if not m.is_length_stats]
    saved, _ = load_dictionary(HERE / "dictionary")
    adapted = {m.motif_id: m for m in saved if not m.is_length_stats}
    plot_adapted(orig, adapted, HERE / "plots" / "adapted_vs_dict2023.png")


if __name__ == "__main__":
    plot_only() if "--plot-only" in sys.argv else main()
