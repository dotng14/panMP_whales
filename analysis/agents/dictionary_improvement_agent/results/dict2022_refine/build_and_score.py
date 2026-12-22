#!/usr/bin/env python3
"""Refine dict2023 → dict2022 on 2h train + 2h test (2022, energy > 0.2)."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from analysis.dict_learning.code.core import Window
from analysis.dict_learning.code.io import Detection
from analysis.dictionary_learning_limited_overlap.learn import (
    Motif,
    _coverage,
    _explain,
    _pursuit,
    gap_violation_stats_from_maps,
    learn_limited_overlap,
    DEFAULT_BG_MAX_PATCHES,
    DEFAULT_EPS,
    DEFAULT_M,
    DEFAULT_MAX_OUTER,
    DEFAULT_MIN_COVERAGE,
    DEFAULT_N_COMPONENTS,
    DEFAULT_REFINE_ITERS,
    DEFAULT_RUNNER_SHIFT,
    DEFAULT_W_MAX,
    DEFAULT_W_MIN,
    default_bg_stride,
)

sys.path.insert(0, "analysis/dict_HMM/find_songs")
import spectro  # type: ignore

# .../panMP_whales/analysis/agents/dictionary_improvement_agent/results/dict2022_refine
REPO = Path(__file__).resolve().parents[5]  # panMP_whales
ANALYSIS = Path(__file__).resolve().parents[4]  # analysis
DICT2023 = ANALYSIS / "dictionaries" / "dict2023" / "dictionary"
OUT = Path(__file__).resolve().parent
ATOMS = OUT / "dictionary"
PLOTS = OUT / "plots"
FREEZE = ANALYSIS / "dictionaries" / "dict2022"

N_ROWS = 736
WINDOW_SEC = 75.0
BLOCK_SEC = 3600.0
HOP = int(spectro.STEP)
W_MIN, W_MAX = DEFAULT_W_MIN, DEFAULT_W_MAX
TOP_K, STRIDE = 40, 8
BG_STRIDE = default_bg_stride(W_MAX)
BG_MAX_PATCHES = DEFAULT_BG_MAX_PATCHES
TAU = 0.7
GAP = 0.05
TAU_BG = -0.12
RUNNER_SHIFT = DEFAULT_RUNNER_SHIFT
MAX_LEARNED = 45
M = DEFAULT_M
K = 1
EPS = DEFAULT_EPS
N_MIN = 3
REFINE_ITERS = DEFAULT_REFINE_ITERS
MAX_OUTER = DEFAULT_MAX_OUTER
MIN_COVERAGE = DEFAULT_MIN_COVERAGE
N_COMPONENTS = DEFAULT_N_COMPONENTS
MAX_EMPTY_PASSES = 10
BG_PER_WIDTH = True
SEED_STRIDE = 4
AFFINITY_RHO = 0.85

BLOCKS = json.loads((OUT / "BLOCKS.json").read_text())["blocks"]


def code_version_info() -> dict[str, str]:
    here = Path(__file__).resolve()
    out: dict[str, str] = {
        "produced_utc": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
        "driver": str(here),
        "learner": "analysis/dictionary_learning_limited_overlap/learn.py → learn_limited_overlap",
        "warm_start": str(DICT2023),
        "features": (
            f"refine dict2023 on 2022 hours energy>0.2; "
            f"gap={GAP}, tau_bg={TAU_BG}, k={K}, affinity_rho={AFFINITY_RHO}"
        ),
    }
    try:
        repo = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"], cwd=here.parent, text=True
        ).strip()
        out["git_short"] = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=repo, text=True
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        out["git_error"] = str(exc)
    return out


def load_hour(wav: Path, start_sec: float, label: str, file_start: datetime) -> list[Window]:
    n_windows = int(BLOCK_SEC // WINDOW_SEC)
    print(
        f"Loading {label} {wav.name} @ {start_sec:.0f}s "
        f"({(file_start + timedelta(seconds=start_sec)).strftime('%Y-%m-%d %H:%M:%S')}) "
        f"n_win={n_windows}...",
        flush=True,
    )
    samples = spectro.read_seconds(wav, float(start_sec), float(BLOCK_SEC))
    rate = spectro.SOURCE_RATE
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


def load_dict2023_learned() -> list[Motif]:
    rows = json.loads((DICT2023 / "summary.json").read_text())["motifs"]
    out: list[Motif] = []
    for row in rows:
        if row.get("is_length_stats"):
            continue
        mid = int(row["motif_id"])
        data = np.load(DICT2023 / "atoms" / f"template_{mid:03d}.npy")
        mean_p = DICT2023 / "atoms" / f"mean_{mid:03d}.npy"
        mean = np.load(mean_p) if mean_p.exists() else None
        out.append(
            Motif(
                motif_id=mid,
                data=data,
                window_id="dict2023",
                t_start=0,
                mean=mean,
            )
        )
    return out


def evaluate(motifs: list[Motif], wins: list[Window], label: str) -> dict:
    ids = [m.motif_id for m in motifs]
    id_to_idx = {mid: i for i, mid in enumerate(ids)}
    widths = {m.motif_id: m.width for m in motifs}
    accept_ids = {m.motif_id for m in motifs if not m.is_length_stats}
    specs = {w.window_id: np.asarray(w.data, dtype=np.float64) for w in wins}
    print(f"eval {label}: explain+pursuit ({len(motifs)} motifs, {len(wins)} wins)...", flush=True)
    t0 = time.time()
    counts = {wid: np.zeros(arr.shape[1], dtype=np.int32) for wid, arr in specs.items()}
    placements = _pursuit(
        motifs,
        specs,
        counts,
        k=K,
        eps=EPS,
        normalize_patches=True,
        gap=GAP,
        runner_shift=RUNNER_SHIFT,
        accept_ids=accept_ids if accept_ids else None,
        tau_bg=TAU_BG,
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
    div_lists: dict[int, list[float]] = {mid: [] for mid in ids}
    nov_lists: dict[int, list[float]] = {mid: [] for mid in ids}
    n_place = {mid: 0 for mid in ids}
    is_bg_arr = np.array([bool(m.is_length_stats) for m in motifs], dtype=bool)
    width_by_idx = [int(m.width) for m in motifs]
    bg_row_for_width: dict[int, int] = {}
    for i, m in enumerate(motifs):
        if m.is_length_stats:
            bg_row_for_width[int(m.width)] = i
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
        learned_local = local_best.copy()
        learned_local[is_bg_arr] = -np.inf
        ru_learned = float(np.max(learned_local))
        if np.isfinite(winner):
            div_lists[p.motif_id].append(
                winner - ru_learned if np.isfinite(ru_learned) else winner
            )
        w = width_by_idx[m_idx]
        bg_i = bg_row_for_width.get(w)
        if bg_i is not None and np.isfinite(winner):
            e_bg = float(frac[bg_i, col]) if col < frac.shape[1] else float("nan")
            if np.isfinite(e_bg):
                nov_lists[p.motif_id].append(winner - e_bg)

    is_bg = [bool(m.is_length_stats) for m in motifs]
    gap_viol = gap_violation_stats_from_maps(
        frac_by_win,
        motif_ids=ids,
        is_background=is_bg,
        widths=width_by_idx,
        gap=GAP,
        runner_shift=RUNNER_SHIFT,
        tau_bg=TAU_BG,
    )
    cov, n_cov, n_tot = _coverage(counts2)
    per_motif = []
    all_gaps: list[float] = []
    all_div: list[float] = []
    all_nov: list[float] = []
    for mid in ids:
        gaps = gap_lists[mid]
        divs = div_lists[mid]
        novs = nov_lists[mid]
        all_gaps.extend(gaps)
        if not motifs[id_to_idx[mid]].is_length_stats:
            all_div.extend(divs)
            all_nov.extend(novs)
        per_motif.append(
            {
                "motif_id": mid,
                "width": widths[mid],
                "n_placements": n_place[mid],
                "median_gap": float(np.median(gaps)) if gaps else None,
                "median_diversity_gap": float(np.median(divs)) if divs else None,
                "median_novelty_delta": float(np.median(novs)) if novs else None,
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
        "mean_unexplained": float(np.mean([p.unexplained for p in placements]))
        if placements
        else None,
        "median_unexplained": float(np.median([p.unexplained for p in placements]))
        if placements
        else None,
        "median_runner_up_gap": float(np.median(all_gaps)) if all_gaps else None,
        "median_diversity_gap_learned": float(np.median(all_div)) if all_div else None,
        "median_novelty_delta_learned": float(np.median(all_nov)) if all_nov else None,
        "per_motif": per_motif,
        "gap_violations": gap_viol,
    }
    print(
        f"eval {label}: cov={cov:.4f} place={len(placements)} "
        f"div_gap={out['median_diversity_gap_learned']} ({time.time() - t0:.1f}s)",
        flush=True,
    )
    return out


def fmt_motif(rows: list[dict], *, background: bool) -> str:
    lines = [
        "| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |",
        "| ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    n = 0
    for r in rows:
        if bool(r.get("is_length_stats")) != background:
            continue
        n += 1

        def _f(key: str) -> str:
            v = r.get(key)
            return "—" if v is None else f"{float(v):.4f}"

        lines.append(
            f"| {r['motif_id']} | {r['width']} | {r['n_placements']} | "
            f"{_f('median_gap')} | {_f('median_novelty_delta')} | {_f('median_diversity_gap')} |"
        )
    if n == 0:
        lines.append("| — | — | 0 | — | — | — |")
    return "\n".join(lines)


def atoms_sha256(atoms_dir: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    files = sorted(atoms_dir.glob("*.npy"))
    for path in files:
        h.update(path.name.encode())
        h.update(path.read_bytes())
    return h.hexdigest(), len(files)


def freeze_dict2022(
    *,
    eval_train: dict,
    eval_test: dict,
    n_learned: int,
    learned_ids: list[int],
    knobs: dict,
) -> None:
    FREEZE.mkdir(parents=True, exist_ok=True)
    dest_dict = FREEZE / "dictionary"
    if dest_dict.exists():
        shutil.rmtree(dest_dict)
    shutil.copytree(ATOMS, dest_dict)
    for name in (
        "SUMMARY.md",
        "score_df20_whitened.json",
        "BLOCKS.json",
        "GAP_VIOLATION_STATS.md",
    ):
        src = OUT / name
        if src.exists():
            shutil.copy2(src, FREEZE / name)
    sha, n_files = atoms_sha256(dest_dict / "atoms")
    manifest = {
        "id": "dict2022",
        "aka": [],
        "name": "dict2022_refine_from_dict2023",
        "stored_utc": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
        "canonical_path": str(FREEZE),
        "source_run": str(OUT),
        "warm_start": str(DICT2023.parent),
        "n_learned": n_learned,
        "learned_motif_ids": learned_ids,
        "train_coverage": eval_train["coverage"],
        "test_coverage": eval_test["coverage"],
        "train_median_diversity_gap": eval_train.get("median_diversity_gap_learned"),
        "test_median_diversity_gap": eval_test.get("median_diversity_gap_learned"),
        "knobs": knobs,
        "atoms_sha256": sha,
        "n_atom_files": n_files,
        "blocks": BLOCKS,
    }
    (FREEZE / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    readme = f"""# Dictionary **dict2022** (canonical forever copy)

Refined from **dict2023** on 2022 SOCAL_H_73_HE hours with minute-energy
`average_ratio` mean > **0.2** (2h train + 2h test).

| | |
| --- | --- |
| **Canonical path** | `analysis/dictionaries/dict2022/` |
| **Warm-start** | `analysis/dictionaries/dict2023/` |
| **Source run** | `agents/dictionary_improvement_agent/results/dict2022_refine/` |
| **Atoms** | `dictionary/atoms/template_*.npy`, `mean_*.npy` |

## Metrics (eval re-mark)

| Split | Coverage | Median diversity gap |
| --- | ---: | ---: |
| train | **{eval_train['coverage']:.3f}** | **{(eval_train.get('median_diversity_gap_learned') or 0):.3f}** |
| test | **{eval_test['coverage']:.3f}** | **{(eval_test.get('median_diversity_gap_learned') or 0):.3f}** |

- **{n_learned}** learned atoms (+ per-width background null family)
- Learned ids: `{', '.join(str(i) for i in learned_ids)}`
- Knobs: `gap={GAP}`, `tau_bg={TAU_BG}`, `k={K}`, `n_min={N_MIN}`, `tau={TAU}`

See [`BLOCKS.json`](BLOCKS.json) for the four selected hours.
"""
    (FREEZE / "README.md").write_text(readme)
    print(f"froze → {FREEZE}", flush=True)


def main() -> None:
    for d in (ATOMS / "atoms", PLOTS):
        d.mkdir(parents=True, exist_ok=True)

    train_wins: list[Window] = []
    test_wins: list[Window] = []
    block_meta = []
    for i, blk in enumerate(BLOCKS):
        wav = Path(blk["wav"])
        file_start = datetime.strptime(blk["file_start_utc"], "%Y-%m-%d %H:%M:%S")
        start = float(blk["start_sec"])
        role = blk["role"]
        label = f"{role}{i}_{int(start)}"
        wins = load_hour(wav, start, label, file_start)
        utc0 = (file_start + timedelta(seconds=start)).strftime("%Y-%m-%d %H:%M:%S")
        utc1 = (file_start + timedelta(seconds=start + BLOCK_SEC)).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        block_meta.append(
            {
                "role": role,
                "wav": str(wav),
                "start_sec": start,
                "end_sec": start + BLOCK_SEC,
                "utc_start": utc0,
                "utc_end": utc1,
                "mean_energy": blk["mean_energy"],
                "n_windows": len(wins),
            }
        )
        if role == "train":
            train_wins.extend(wins)
        else:
            test_wins.extend(wins)

    dets = energy_detections(train_wins)
    initial_learned = load_dict2023_learned()
    print(f"warm-start from dict2023: {len(initial_learned)} learned atoms", flush=True)

    print(
        f"Training learn_limited_overlap normalize=True gap={GAP} tau_bg={TAU_BG} "
        f"k={K} max_learned={MAX_LEARNED} on {len(train_wins)} train / "
        f"{len(test_wins)} test windows...",
        flush=True,
    )
    t0 = time.time()
    result = learn_limited_overlap(
        train_wins,
        dets,
        k=K,
        eps=EPS,
        w_min=W_MIN,
        w_max=W_MAX,
        m=M,
        n_min=N_MIN,
        refine_iters=REFINE_ITERS,
        tau=TAU,
        max_outer=MAX_OUTER,
        min_coverage=MIN_COVERAGE,
        n_components=N_COMPONENTS,
        normalize_patches=True,
        gap=GAP,
        runner_shift=RUNNER_SHIFT,
        max_learned=MAX_LEARNED,
        bg_stride=BG_STRIDE,
        bg_max_patches=BG_MAX_PATCHES,
        tau_bg=TAU_BG,
        max_empty_passes=MAX_EMPTY_PASSES,
        bg_per_width=BG_PER_WIDTH,
        seed_stride=SEED_STRIDE,
        affinity_rho=AFFINITY_RHO,
        local_uncovered_diversity=False,
        initial_learned=initial_learned,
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
    knobs = {
        "k": K,
        "eps": EPS,
        "w_min": W_MIN,
        "w_max": W_MAX,
        "m": M,
        "n_min": N_MIN,
        "refine_iters": REFINE_ITERS,
        "tau": TAU,
        "max_outer": MAX_OUTER,
        "min_coverage": MIN_COVERAGE,
        "gap": GAP,
        "tau_bg": TAU_BG,
        "runner_shift": RUNNER_SHIFT,
        "max_learned": MAX_LEARNED,
        "n_components": N_COMPONENTS,
        "normalize_patches": True,
        "bg_stride": BG_STRIDE,
        "bg_max_patches": BG_MAX_PATCHES,
        "bg_per_width": BG_PER_WIDTH,
        "max_empty_passes": MAX_EMPTY_PASSES,
        "seed_stride": SEED_STRIDE,
        "affinity_rho": AFFINITY_RHO,
        "background": "per_width_pca_novelty_null",
        "seeding": "residual_uncovered_birth_filtered_novelty_ranked",
        "seed": 0,
        "energy_threshold": 0.2,
    }
    code_ver = code_version_info()
    summary = {
        "name": "dict2022",
        "layout": "2h train + 2h test from 2022 (energy>0.2)",
        "block_sec": BLOCK_SEC,
        "blocks": block_meta,
        "code_version": code_ver,
        "stop_reason": result.stop_reason,
        "coverage": result.coverage,
        "n_motifs": len(result.motifs),
        "n_learned": len(learned),
        "n_length_stats": len(stats),
        "n_placements": len(result.placements),
        "train_wall_sec": train_sec,
        "knobs": knobs,
        "passes": result.passes,
        "motifs": motif_rows,
        "warm_start": "dict2023",
    }
    (ATOMS / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    eval_train = evaluate(result.motifs, train_wins, "train")
    eval_test = evaluate(result.motifs, test_wins, "test")
    (OUT / "score_df20_whitened.json").write_text(
        json.dumps({"train": eval_train, "test": eval_test}, indent=2) + "\n"
    )

    def _fmt(x):
        return "—" if x is None else f"{float(x):.4f}"

    md = f"""# Dictionary **dict2022** — refine dict2023 on 2022 (energy > 0.2)

Warm-start from **dict2023** (17 learned atoms), continue `learn_limited_overlap`
on **2h train + 2h test** from SOCAL_H_73_HE 2022 hours with 60-min mean
`average_ratio` > **0.2**.

## Block layout

| role | wav | start_sec | UTC start | mean energy | windows |
| --- | --- | ---: | --- | ---: | ---: |
"""
    for b in block_meta:
        md += (
            f"| {b['role']} | `{Path(b['wav']).name}` | {b['start_sec']:.0f} | "
            f"{b['utc_start']} | {b['mean_energy']:.3f} | {b['n_windows']} |\n"
        )
    md += f"""
## Train (build)

| field | value |
| --- | --- |
| warm-start | dict2023 ({len(initial_learned)} learned) |
| `gap` / `tau_bg` / `k` / `tau` | **{GAP}** / **{TAU_BG}** / **{K}** / **{TAU}** |
| `max_learned` / `n_min` | {MAX_LEARNED} / {N_MIN} |
| stop_reason | `{result.stop_reason}` |
| **build coverage** (learned only) | **{result.coverage:.4f}** |
| motifs learned / background | {len(learned)} / {len(stats)} |
| train wall | {train_sec:.1f}s |

## Evaluate

| split | coverage | placements | median unexplained | median diversity gap | median novelty Δ |
| --- | ---: | ---: | ---: | ---: | ---: |
| **train** | **{eval_train['coverage']:.4f}** | {eval_train['n_placements']} | {_fmt(eval_train['median_unexplained'])} | {_fmt(eval_train.get('median_diversity_gap_learned'))} | {_fmt(eval_train.get('median_novelty_delta_learned'))} |
| **test** | **{eval_test['coverage']:.4f}** | {eval_test['n_placements']} | {_fmt(eval_test['median_unexplained'])} | {_fmt(eval_test.get('median_diversity_gap_learned'))} | {_fmt(eval_test.get('median_novelty_delta_learned'))} |

### Train — learned atoms

{fmt_motif(eval_train['per_motif'], background=False)}

### Test — learned atoms

{fmt_motif(eval_test['per_motif'], background=False)}
"""
    (OUT / "SUMMARY.md").write_text(md)
    print(md[:800], flush=True)

    freeze_dict2022(
        eval_train=eval_train,
        eval_test=eval_test,
        n_learned=len(learned),
        learned_ids=[int(m.motif_id) for m in learned],
        knobs=knobs,
    )


if __name__ == "__main__":
    main()
