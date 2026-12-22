#!/usr/bin/env python3
"""Build 30 learned atoms; covsep C+5: warm-start from sweep C dictionary, continue to max_learned=45; 4×1h alt."""
from __future__ import annotations

import json
import subprocess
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
    gap_violation_stats_from_maps,
    DEFAULT_BG_MAX_PATCHES,
    DEFAULT_EPS,
    DEFAULT_GAP,
    DEFAULT_K,
    DEFAULT_M,
    DEFAULT_MAX_LEARNED,
    DEFAULT_MAX_OUTER,
    DEFAULT_MIN_COVERAGE,
    DEFAULT_N_COMPONENTS,
    DEFAULT_N_MIN,
    DEFAULT_REFINE_ITERS,
    DEFAULT_RUNNER_SHIFT,
    DEFAULT_TAU,
    DEFAULT_TAU_BG,
    DEFAULT_MAX_EMPTY_PASSES,
    DEFAULT_W_MAX,
    DEFAULT_W_MIN,
    default_bg_stride,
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
W_MIN, W_MAX = DEFAULT_W_MIN, DEFAULT_W_MAX
TOP_K, STRIDE = 40, 8
BG_STRIDE = default_bg_stride(W_MAX)
BG_MAX_PATCHES = DEFAULT_BG_MAX_PATCHES
TAU = 0.7  # sweep B: looser fit after rebuild
GAP = 0.05  # diversity vs learned (covsep)
# First run at -0.05 had train cov 0.41 (< 0.45); plan allows one nudge only:
TAU_BG = -0.12  # sweep C: soft novelty only
RUNNER_SHIFT = DEFAULT_RUNNER_SHIFT
MAX_LEARNED = 45  # C+5: room beyond C's 15
M = DEFAULT_M
K = 1  # unique-column coverage
EPS = DEFAULT_EPS
N_MIN = 3  # sweep A: admit rarer motifs
REFINE_ITERS = DEFAULT_REFINE_ITERS
MAX_OUTER = DEFAULT_MAX_OUTER
MIN_COVERAGE = DEFAULT_MIN_COVERAGE
N_COMPONENTS = DEFAULT_N_COMPONENTS
MAX_EMPTY_PASSES = 10  # sweep A
BG_PER_WIDTH = True
SEED_STRIDE = 4  # sweep A: denser residual crops
AFFINITY_RHO = 0.85

OUT = Path(__file__).resolve().parent
ATOMS = OUT / "dictionary"
PLOTS = OUT / "plots"
PER_ATOM = PLOTS / "per_atom"


def utc(start_sec: float) -> str:
    return (FILE_START + timedelta(seconds=start_sec)).strftime("%Y-%m-%d %H:%M:%S")


def code_version_info() -> dict[str, str]:
    """Capture git identity of the tree that is running this build."""
    here = Path(__file__).resolve()
    out: dict[str, str] = {
        "produced_utc": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
        "driver": str(here),
        "learner": "analysis/dictionary_learning_limited_overlap/learn.py → learn_limited_overlap",
        "algorithm_doc": "analysis/dictionary_learning_limited_overlap/ALGORITHM.md",
        "features": (
            "per-width background PCA null; "
            "novelty+diversity gates "
            f"(gap={GAP}, tau_bg={TAU_BG}); "
            "birth novelty+affinity filters; "
            "coverage-aware residual seeding ranked by novelty Δ; "
            f"k={K}; affinity_rho={AFFINITY_RHO}; "
            f"max_empty_passes={MAX_EMPTY_PASSES}"
        ),
    }
    try:
        repo = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"], cwd=here.parent, text=True
        ).strip()
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=repo, text=True
        ).strip()
        short = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=repo, text=True
        ).strip()
        subject = subprocess.check_output(
            ["git", "log", "-1", "--format=%s"], cwd=repo, text=True
        ).strip()
        date = subprocess.check_output(
            ["git", "log", "-1", "--format=%ci"], cwd=repo, text=True
        ).strip()
        dirty = subprocess.check_output(
            ["git", "status", "--porcelain"], cwd=repo, text=True
        ).strip()
        out.update(
            {
                "git_head": head,
                "git_short": short,
                "git_subject": subject,
                "git_date": date,
                "git_dirty": "yes" if dirty else "no",
            }
        )
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        out["git_error"] = str(exc)
    return out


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
    # Background is same-width novelty null only; never mark placements.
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
    bg_row_for_width = {}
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
        # Diversity vs learned only
        learned_local = local_best.copy()
        learned_local[is_bg_arr] = -np.inf
        ru_learned = float(np.max(learned_local))
        if np.isfinite(winner):
            if np.isfinite(ru_learned):
                div_lists[p.motif_id].append(winner - ru_learned)
            else:
                div_lists[p.motif_id].append(winner)
        # Novelty Δ vs same-width background
        w = width_by_idx[m_idx]
        bg_i = bg_row_for_width.get(w)
        if bg_i is not None and np.isfinite(winner):
            e_bg = float(frac[bg_i, col]) if col < frac.shape[1] else float("nan")
            if np.isfinite(e_bg):
                nov_lists[p.motif_id].append(winner - e_bg)

    is_bg = [bool(m.is_length_stats) for m in motifs]
    width_list = [int(m.width) for m in motifs]
    gap_viol = gap_violation_stats_from_maps(
        frac_by_win,
        motif_ids=ids,
        is_background=is_bg,
        widths=width_list,
        gap=GAP,
        runner_shift=RUNNER_SHIFT,
        tau_bg=TAU_BG,
    )
    print(
        f"eval {label}: gate fails novelty={gap_viol['n_novelty_failures']} "
        f"diversity={gap_viol['n_diversity_failures']} "
        f"either={gap_viol['n_either_failures']}",
        flush=True,
    )

    cov, n_cov, n_tot = _coverage(counts2)
    per_motif = []
    all_gaps = []
    all_div = []
    all_nov = []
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
        "mean_unexplained": float(np.mean([p.unexplained for p in placements])) if placements else None,
        "median_unexplained": float(np.median([p.unexplained for p in placements])) if placements else None,
        "median_runner_up_gap": float(np.median(all_gaps)) if all_gaps else None,
        "median_diversity_gap_learned": float(np.median(all_div)) if all_div else None,
        "median_novelty_delta_learned": float(np.median(all_nov)) if all_nov else None,
        "per_motif": per_motif,
        "gap_violations": gap_viol,
    }
    print(
        f"eval {label}: cov={cov:.4f} place={len(placements)} gap={out['median_runner_up_gap']} "
        f"({time.time() - t0:.1f}s)",
        flush=True,
    )
    return out


def write_gap_violation_md(eval_train: dict, eval_test: dict, path: Path) -> None:
    """Summarize split novelty (vs bg) vs diversity (vs learned) failures."""

    def _pct(n: int, d: int) -> str:
        return f"{100.0 * n / d:.1f}%" if d else "—"

    def _section(label: str, stats: dict) -> str:
        n_nov = int(stats["n_novelty_failures"])
        n_div = int(stats["n_diversity_failures"])
        n_either = int(stats["n_either_failures"])
        lines = [
            f"### {label}",
            "",
            f"Finite **learned** explained-fraction scores: **{stats['n_finite_learned_scores']}**.",
            f"Fails novelty (`e − e_bg_W < τ_bg={stats['tau_bg']}`): **{n_nov}**.",
            f"Fails diversity (`e − max nearby learned < gap={stats['gap']}`, "
            f"±{stats['runner_shift']}): **{n_div}**.",
            f"Fails either gate: **{n_either}** "
            f"(novelty share {_pct(n_nov, n_either)}, diversity share {_pct(n_div, n_either)}).",
            "",
            "Top learned atoms blocking other learned candidates (diversity):",
            "",
            "| learned motif_id | n_blocks |",
            "| ---: | ---: |",
        ]
        top_lr = stats.get("top_learned_runners_blocking_learned") or []
        if top_lr:
            for row in top_lr[:15]:
                lines.append(f"| {row['motif_id']} | {row['n']} |")
        else:
            lines.append("| — | 0 |")
        lines.append("")
        lines.append("Per learned candidate:")
        lines.append("")
        lines.append(
            "| learned motif_id | n_finite | novelty_fail | diversity_fail | either |"
        )
        lines.append("| ---: | ---: | ---: | ---: | ---: |")
        for row in stats.get("per_learned_candidate") or []:
            lines.append(
                f"| {row['motif_id']} | {row['n_finite']} | {row['blocked_novelty']} | "
                f"{row['blocked_diversity']} | {row['blocked_either']} |"
            )
        lines.append("")
        return "\n".join(lines)

    md = f"""# Placement-gate statistics — novelty vs diversity

Rebuild: `lei23_df20_2h_alt_normalized_covsep_cplus5`
(`gap={GAP}` diversity among learned, `tau_bg={TAU_BG}` novelty vs same-width background,
`runner_shift=±{RUNNER_SHIFT}`, birth `affinity_rho={AFFINITY_RHO}`).

Split tests (suggestion 1):

- **Novelty:** at each start, learned width-`W` score must beat the same-width
  background null: `e_learned − e_bg_W ≥ tau_bg`.
- **Diversity:** learned score must beat the best nearby *other learned* score
  in `±runner_shift` by at least `gap`.
- Background never places and is not a diversity runner-up.

{_section("Train (pooled)", eval_train["gap_violations"])}

{_section("Test (pooled)", eval_test["gap_violations"])}
"""
    path.write_text(md, encoding="utf-8")
    print("wrote", path, flush=True)


def fmt_motif(rows, *, background: bool, background_ids: set[int] | None = None) -> str:
    """Format per-motif table. For background, optionally keep only listed ids (e.g. longest)."""
    lines = [
        "| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |",
        "| ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    n = 0
    for r in rows:
        if bool(r.get("is_length_stats")) != background:
            continue
        if background and background_ids is not None and int(r["motif_id"]) not in background_ids:
            continue
        n += 1
        def _f(key: str) -> str:
            v = r.get(key)
            return f"{v:.4f}" if v is not None else "—"

        lines.append(
            f"| {r['motif_id']} | {r['width']} | {r['n_placements']} | "
            f"{_f('median_gap')} | {_f('median_novelty_delta')} | {_f('median_diversity_gap')} |"
        )
    if n == 0:
        lines.append("| — | — | 0 | — | — | — |")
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

    # Warm-start from sweep C learned atoms (templates + optional means).
    from analysis.dictionary_learning_limited_overlap.learn import Motif as _Motif
    _warm_dir = Path(__file__).resolve().parent.parent / "lei23_df20_2h_alt_normalized_covsep_nmin3_taubg12" / "dictionary" / "atoms"
    _warm_summary = json.loads((_warm_dir.parent / "summary.json").read_text())
    initial_learned = []
    for row in _warm_summary.get("motifs", []):
        if row.get("is_length_stats"):
            continue
        mid = int(row["motif_id"])
        data = np.load(_warm_dir / f"template_{mid:03d}.npy")
        mean_path = _warm_dir / f"mean_{mid:03d}.npy"
        mean = np.load(mean_path) if mean_path.exists() else None
        initial_learned.append(
            _Motif(motif_id=mid, data=data, window_id="warm", t_start=0, mean=mean)
        )
    print(f"warm-start learned atoms: {len(initial_learned)}", flush=True)

    print(
        f"Training learn_limited_overlap normalize=True gap={GAP} "
        f"tau_bg={TAU_BG} k={K} affinity_rho={AFFINITY_RHO} "
        f"bg_per_width={BG_PER_WIDTH} "
        f"max_empty_passes={MAX_EMPTY_PASSES} max_learned={MAX_LEARNED} "
        f"on {len(train_wins)} train windows (test held out: {len(test_wins)})...",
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
    code_ver = code_version_info()
    summary = {
        "name": "lei23_df20_2h_alt_normalized_covsep_cplus5",
        "wav": str(DF20),
        "layout": "alternating 1h train,test,train,test (no Lei2/Lei3)",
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
        "knobs": {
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
    write_gap_violation_md(eval_train, eval_test, OUT / "GAP_VIOLATION_STATS.md")
    (OUT / "gap_violation_stats.json").write_text(
        json.dumps(
            {"train": eval_train["gap_violations"], "test": eval_test["gap_violations"]},
            indent=2,
        )
        + "\n"
    )

    # Coverage + median gap for non-background (learned) atoms on train and test.
    def _learned_cov_gap_rows(ev: dict) -> list[dict]:
        n_tot = float(ev["n_bins_total"] or 0)
        rows = []
        for r in ev["per_motif"]:
            if r.get("is_length_stats"):
                continue
            n_pl = int(r["n_placements"])
            w = int(r["width"])
            cov = (n_pl * w) / n_tot if n_tot else 0.0
            rows.append(
                {
                    "motif_id": int(r["motif_id"]),
                    "width": w,
                    "n_placements": n_pl,
                    "coverage": cov,
                    "median_gap": r["median_gap"],
                }
            )
        rows.sort(key=lambda x: -x["coverage"])
        return rows

    train_learned_rows = _learned_cov_gap_rows(eval_train)
    test_learned_rows = _learned_cov_gap_rows(eval_test)
    (OUT / "train_learned_cov_gap.json").write_text(json.dumps(train_learned_rows, indent=2) + "\n")
    (OUT / "test_learned_cov_gap.json").write_text(json.dumps(test_learned_rows, indent=2) + "\n")

    def _plot_cov_gap(rows: list[dict], title: str, path: Path) -> None:
        if not rows:
            fig, ax = plt.subplots(figsize=(8, 3))
            ax.set_title(title + " (no learned placements)")
            ax.axis("off")
            fig.savefig(path, dpi=140, bbox_inches="tight")
            plt.close(fig)
            return
        ids = [str(r["motif_id"]) for r in rows]
        covs = [r["coverage"] for r in rows]
        gaps = [r["median_gap"] if r["median_gap"] is not None else float("nan") for r in rows]
        x = np.arange(len(ids))
        fig, ax1 = plt.subplots(figsize=(max(8.0, 0.35 * len(ids)), 4.2))
        ax1.bar(x - 0.18, covs, width=0.36, color="#4C78A8", label="coverage")
        ax1.set_ylabel("coverage (placements × width / bins)")
        ax1.set_xticks(x)
        ax1.set_xticklabels(ids, rotation=90, fontsize=8)
        ax1.set_xlabel("learned atom id (sorted by coverage)")
        ax2 = ax1.twinx()
        ax2.plot(x, gaps, "o-", color="#F58518", label="median gap")
        ax2.set_ylabel("median runner-up gap")
        ax2.axhline(GAP, color="#54A24B", linestyle="--", linewidth=1, label=f"GAP={GAP}")
        ax1.set_title(title)
        h1, l1 = ax1.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        ax1.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=8)
        fig.tight_layout()
        fig.savefig(path, dpi=140, bbox_inches="tight")
        plt.close(fig)

    _plot_cov_gap(
        train_learned_rows,
        "Train — learned atoms: coverage and median gap",
        PLOTS / "train_learned_coverage_gap.png",
    )
    _plot_cov_gap(
        test_learned_rows,
        "Test — learned atoms: coverage and median gap",
        PLOTS / "test_learned_coverage_gap.png",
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
    # Summary / grids show only the longest background atom (W_max); shorter truncations stay in the dictionary.
    bg_show_ids = [max(stats_ids)] if stats_ids else []
    bg_show_set = set(bg_show_ids)
    ids = bg_show_ids + learned_ids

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

    plot_grid(
        f"novelty+diversity — means full (bg={bg_show_ids[0] if bg_show_ids else '—'} + learned)",
        PLOTS / "all_means_full.png",
        False,
    )
    plot_grid(
        f"novelty+diversity — means 0–500 Hz (bg={bg_show_ids[0] if bg_show_ids else '—'} + learned)",
        PLOTS / "all_means_0_500Hz.png",
        True,
    )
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

    code_ver_rows = "\n".join(f"| {k} | `{v}` |" for k, v in code_ver.items())

    def _fmt_opt(v) -> str:
        return f"{v:.4f}" if v is not None else "—"

    md = f"""# Dictionary **covsep** — 4×1h alt + τ_bg={TAU_BG} / gap={GAP} / k={K} / birth filters, **30 learned atoms** (no Lei2/Lei3)

Layout is **train → test → train → test**, each block **{BLOCK_SEC:.0f}s (1 hour)**.
Blocks sit entirely before Lei2/Lei3 times and those segments are **not** used.

C+5: warm-start from sweep C’s 15 learned atoms and continue learning (global diversity,
`max_learned=45`). Goal: train cov > 0.54 with more motifs; gap ≥ 0.05.

## Comparison vs recent runs

| Run | Build cov | Train / test cov | n_learned | Notes |
| --- | ---: | --- | ---: | --- |
| sweep C | 0.38 | 0.54 / 0.55 | 15 | prior best eval cov |
| C+ local / w_min / softer τ_bg | — | ≤0.53 | — | did not beat C on eval |
| **This run (C+5 warm-start)** | **{result.coverage:.4f}** | **{_fmt_opt(eval_train['coverage'])} / {_fmt_opt(eval_test['coverage'])}** | {len(learned)} | continue from C |


## Quality (learned placements)

| split | median novelty Δ | median diversity gap |
| --- | ---: | ---: |
| train | {_fmt_opt(eval_train.get('median_novelty_delta_learned'))} | {_fmt_opt(eval_train.get('median_diversity_gap_learned'))} |
| test | {_fmt_opt(eval_test.get('median_novelty_delta_learned'))} | {_fmt_opt(eval_test.get('median_diversity_gap_learned'))} |

## Code version

| field | value |
| --- | --- |
{code_ver_rows}

See also `analysis/dictionary_learning_limited_overlap/ALGORITHM.md` and [`plan.md`](plan.md).

## Block layout

| role | `start_sec`–end | UTC start | UTC end | windows |
| --- | --- | --- | --- | ---: |
{block_lines}

WAV: `{DF20}`

Whitening: 10 kHz → resample 5/4 → STFT → `spectro.whiten`.
Seed pool: energy detections + **coverage-aware residual** crops on **train** (widths {W_MIN}–{W_MAX}),
birth novelty + affinity (`ρ={AFFINITY_RHO}`), ranked by novelty Δ.
Background: **per-width** PCA null at each width (stride `{BG_STRIDE}`, cap `{BG_MAX_PATCHES}`); never marked. Summary displays the longest background atom only.

## Train (build)

| field | value |
| --- | --- |
| method | `learn_limited_overlap` |
| `normalize_patches` | **True** |
| `gap` (diversity vs learned) / `tau_bg` (novelty vs bg) | **{GAP}** / **{TAU_BG}** |
| `affinity_rho` (birth) | **{AFFINITY_RHO}** |
| `runner_shift` | {RUNNER_SHIFT} |
| `k` / `tau` / `n_components` | **{K}** / {TAU} / {N_COMPONENTS} |
| `m` | {M} |
| `n_min` | {N_MIN} |
| `refine_iters` | {REFINE_ITERS} |
| `max_learned` | {MAX_LEARNED} |
| `max_outer` / `max_empty_passes` | {MAX_OUTER} / {MAX_EMPTY_PASSES} |
| `min_coverage` | {MIN_COVERAGE} |
| `bg_stride` / `bg_max_patches` / `bg_per_width` | {BG_STRIDE} / {BG_MAX_PATCHES} / **{BG_PER_WIDTH}** |
| seeding | residual + birth novelty/affinity, ranked by novelty Δ |
| seed | 0 |
| stop_reason | `{result.stop_reason}` |
| **build coverage** (learned only) | **{result.coverage:.4f}** |
| motifs (total) | {len(result.motifs)} |
| learned / background | {len(learned)} / {len(stats)} |
| placements | {len(result.placements)} |
| wall time | {train_sec:.1f}s |
| **learned** motif ids | `{learned_ids}` |
| **background** motif ids | `{stats_ids}` (family; summary shows longest only: `{bg_show_ids}`) |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
{pass_lines}

Dictionary: `{ATOMS}`

## Evaluate (pooled train vs pooled test)

Pursuit: `k={K}`, `eps={EPS}`, `normalize_patches=True`, diversity `gap={GAP}` among learned /
novelty `tau_bg={TAU_BG}` vs same-width background, keep unexplained ≤ `τ={TAU}`.
Background is a same-width null model only and is **not** marked on the spectrogram.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap | median novelty Δ | median diversity gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **train (pooled)** | **{eval_train['coverage']:.4f}** | {eval_train['n_placements']} | {eval_train['median_unexplained']:.4f} | {eval_train['mean_unexplained']:.4f} | {_fmt_opt(eval_train['median_runner_up_gap'])} | {_fmt_opt(eval_train.get('median_novelty_delta_learned'))} | {_fmt_opt(eval_train.get('median_diversity_gap_learned'))} |
| **test (pooled)** | **{eval_test['coverage']:.4f}** | {eval_test['n_placements']} | {eval_test['median_unexplained']:.4f} | {eval_test['mean_unexplained']:.4f} | {_fmt_opt(eval_test['median_runner_up_gap'])} | {_fmt_opt(eval_test.get('median_novelty_delta_learned'))} | {_fmt_opt(eval_test.get('median_diversity_gap_learned'))} |

Gap = winner explained fraction − best nearby other atom (shift ±{RUNNER_SHIFT}).

See **[GAP_VIOLATION_STATS.md](GAP_VIOLATION_STATS.md)** for counts of min-gap failures
classified by whether the blocking runner-up was a **background** atom or a **learned** atom.

### Learned atoms — coverage vs median gap

Coverage per learned atom = `(placements × width) / n_bins_total` (background atoms excluded).

![train learned coverage and median gap](plots/train_learned_coverage_gap.png)

![test learned coverage and median gap](plots/test_learned_coverage_gap.png)

### Train — background atom (longest / `W_max` only; runner-up only)

{fmt_motif(eval_train['per_motif'], background=True, background_ids=bg_show_set)}

### Train — learned atoms

{fmt_motif(eval_train['per_motif'], background=False)}

### Test — background atom (longest / `W_max` only; runner-up only)

{fmt_motif(eval_test['per_motif'], background=True, background_ids=bg_show_set)}

### Test — learned atoms

{fmt_motif(eval_test['per_motif'], background=False)}

## Atom spectrograms (means)

Grids include the **longest background** atom (`W_max`) plus all learned atoms.

![all means full](plots/all_means_full.png)

![all means 0–500 Hz](plots/all_means_0_500Hz.png)

## Per-atom means (0–500 Hz)

{_per_atom_section(bg_show_ids, "Background (longest / W_max only)")}

{_per_atom_section(learned_ids, "Learned atoms")}
"""
    (OUT / "SUMMARY.md").write_text(md, encoding="utf-8")
    print("wrote", OUT / "SUMMARY.md")
    print("DONE")


if __name__ == "__main__":
    main()
