#!/usr/bin/env python3
"""Plot a few spectrogram stretches with C+5 learned placements overlaid."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

from analysis.dict_learning.code.core import Window
from analysis.dictionary_learning_limited_overlap.learn import (
    Motif,
    _coverage,
    _pursuit,
)

sys.path.insert(0, "analysis/dict_HMM/find_songs")
import spectro  # type: ignore

OUT = Path(__file__).resolve().parent
ATOMS = OUT / "dictionary" / "atoms"
PLOTS = OUT / "plots" / "marked_stretches"
SUMMARY = json.loads((OUT / "dictionary" / "summary.json").read_text())

DF20 = Path(SUMMARY["wav"])
FILE_START = datetime(2023, 4, 26, 5, 48, 45)
N_ROWS = 736
WINDOW_SEC = 75.0
HOP = int(spectro.STEP)
GAP = float(SUMMARY["knobs"]["gap"])
TAU = float(SUMMARY["knobs"]["tau"])
TAU_BG = float(SUMMARY["knobs"]["tau_bg"])
K = int(SUMMARY["knobs"]["k"])
EPS = float(SUMMARY["knobs"]["eps"])
RUNNER_SHIFT = int(SUMMARY["knobs"]["runner_shift"])

# Windows across both train and both test hours (48 wins/hour, ~75s each).
PICK = [
    # original four
    ("train", 49950.0, 0),
    ("train", 49950.0, 12),
    ("train", 57150.0, 20),
    ("test", 53550.0, 8),
    # ten more
    ("train", 49950.0, 24),
    ("train", 49950.0, 36),
    ("train", 49950.0, 47),
    ("train", 57150.0, 4),
    ("train", 57150.0, 16),
    ("train", 57150.0, 32),
    ("test", 53550.0, 20),
    ("test", 53550.0, 40),
    ("test", 60750.0, 10),
    ("test", 60750.0, 30),
]


def load_window(start_sec: float, win_i: int, label: str) -> Window:
    rate = 10000
    win_samples = int(WINDOW_SEC * rate)
    samples = spectro.read_seconds(DF20, float(start_sec), WINDOW_SEC * (win_i + 1) + 1.0)
    chunk = samples[win_i * win_samples : (win_i + 1) * win_samples]
    if len(chunk) < win_samples:
        chunk = np.pad(chunk, (0, win_samples - len(chunk)))
    data = spectro.window_spectrogram(chunk, N_ROWS)
    n_cols = int(data.shape[1])
    block_base = int(start_sec * rate)
    start_sample = block_base + 1 + win_i * HOP * n_cols
    end_sample = start_sample + HOP * n_cols - 1
    hz0 = spectro.FIRST_BIN * spectro.RATE / spectro.FFTL
    return Window(
        window_id=f"{label}_s{int(start_sec)}_w{win_i:03d}",
        data=np.asarray(data, dtype=np.float64),
        start_sample=int(start_sample),
        end_sample=int(end_sample),
        overlap=HOP,
        fftl=int(spectro.FFTL),
        sample_freq=float(spectro.RATE),
        start_freq=float(hz0),
        end_freq=float(hz0 + N_ROWS * spectro.RATE / spectro.FFTL),
    )


def load_motifs() -> list[Motif]:
    motifs: list[Motif] = []
    for row in SUMMARY["motifs"]:
        mid = int(row["motif_id"])
        data = np.load(ATOMS / f"template_{mid:03d}.npy")
        mean_path = ATOMS / f"mean_{mid:03d}.npy"
        mean = np.load(mean_path) if mean_path.exists() else None
        motifs.append(
            Motif(
                motif_id=mid,
                data=data,
                window_id="dict",
                t_start=0,
                mean=mean,
                frozen=bool(row.get("is_length_stats") or row.get("frozen")),
            )
        )
    return motifs


def best_stretch(n_cols: int, placements: list, widths: dict[int, int], length: int = 160):
    """Return (t0, t1) maximizing number of placement overlaps in the window."""
    length = min(length, n_cols)
    score = np.zeros(n_cols, dtype=np.int32)
    for p in placements:
        w = widths[p.motif_id]
        score[p.t_start : p.t_start + w] += 1
    # sliding sum of covered columns
    csum = np.cumsum(score > 0)
    best_t0, best = 0, -1
    for t0 in range(0, n_cols - length + 1, 4):
        t1 = t0 + length
        covered = int(csum[t1 - 1] - (csum[t0 - 1] if t0 else 0))
        if covered > best:
            best, best_t0 = covered, t0
    return best_t0, best_t0 + length


def plot_stretch(
    win: Window,
    placements: list,
    widths: dict[int, int],
    learned_ids: set[int],
    path: Path,
    title: str,
) -> dict:
    spec = np.asarray(win.data, dtype=np.float64)
    local = [p for p in placements if p.window_id == win.window_id and p.motif_id in learned_ids]
    t0, t1 = best_stretch(spec.shape[1], local, widths)
    crop = spec[:, t0:t1]
    # 0–500 Hz rows
    hz_per_bin = float(spectro.RATE) / float(spectro.FFTL)
    f0 = int(spectro.FIRST_BIN) * hz_per_bin
    n_keep = max(1, min(int(np.floor(500.0 / hz_per_bin - int(spectro.FIRST_BIN))) + 1, crop.shape[0]))
    view = crop[:n_keep]

    # Scale to full jet range (project rule).
    lo, hi = np.percentile(view, [1, 99])
    if hi <= lo:
        lo, hi = float(view.min()), float(view.max()) + 1e-9
    scaled = np.clip((view - lo) / (hi - lo), 0.0, 1.0)

    # High-contrast marker colors (not washed out on jet).
    bold_palette = [
        "#FFFFFF",  # white
        "#00FF66",  # neon green
        "#FF00AA",  # magenta
        "#FFFF00",  # yellow
        "#00E5FF",  # cyan
        "#FF6600",  # orange
        "#AAFF00",  # lime
        "#FF3333",  # red
    ]
    id_list = sorted(
        {
            p.motif_id
            for p in local
            if p.t_start < t1 and p.t_start + widths[p.motif_id] > t0
        }
    )
    color = {mid: bold_palette[i % len(bold_palette)] for i, mid in enumerate(id_list)}

    fig, ax = plt.subplots(figsize=(11, 3.6))
    extent = [t0, t1, f0, f0 + n_keep * hz_per_bin]
    ax.imshow(scaled, aspect="auto", origin="lower", cmap="jet", vmin=0.0, vmax=1.0, extent=extent)
    y_lo = f0
    y_hi = f0 + n_keep * hz_per_bin
    y_bar = f0 + 0.04 * (y_hi - y_lo)
    shown = []
    for p in local:
        w = widths[p.motif_id]
        if p.t_start + w <= t0 or p.t_start >= t1:
            continue
        x0 = max(p.t_start, t0)
        x1 = min(p.t_start + w, t1)
        c = color[p.motif_id]
        # Bold translucent band + thick baseline with dark outline.
        ax.axvspan(x0, x1, color=c, alpha=0.50, linewidth=0, zorder=3)
        ax.plot([x0, x1], [y_bar, y_bar], color="black", lw=8.0, solid_capstyle="butt", zorder=4)
        ax.plot([x0, x1], [y_bar, y_bar], color=c, lw=5.5, solid_capstyle="butt", zorder=5)
        # Full-height start (solid) / end (dashed), black underlay then color.
        for x, ls in ((x0, "-"), (x1, "--")):
            ax.axvline(x, color="black", lw=5.0, linestyle=ls, zorder=6)
            ax.axvline(x, color=c, lw=3.2, linestyle=ls, zorder=7)
        # Explicit start/end markers at top: ▲ start, ▼ end.
        ax.scatter(
            [x0], [y_hi], marker="v", s=120, c=c, edgecolors="black", linewidths=1.2, zorder=8, clip_on=False
        )
        ax.scatter(
            [x1], [y_hi], marker="^", s=120, c=c, edgecolors="black", linewidths=1.2, zorder=8, clip_on=False
        )
        ax.scatter(
            [x0], [y_lo], marker="^", s=120, c=c, edgecolors="black", linewidths=1.2, zorder=8, clip_on=False
        )
        ax.scatter(
            [x1], [y_lo], marker="v", s=120, c=c, edgecolors="black", linewidths=1.2, zorder=8, clip_on=False
        )
        shown.append(p)

    handles = [
        mpatches.Patch(
            facecolor=color[mid],
            edgecolor="black",
            linewidth=1.2,
            label=f"atom {mid} (W={widths[mid]})  | ▼/▲ + solid=start, dashed=end",
        )
        for mid in id_list
        if any(p.motif_id == mid for p in shown)
    ]
    if handles:
        ax.legend(handles=handles, loc="upper right", fontsize=8, framealpha=0.92, ncol=1)
    ax.set_xlabel("time bin")
    ax.set_ylabel("Hz")
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)

    utc0 = FILE_START + timedelta(seconds=win.start_sample / 10000.0)
    return {
        "window_id": win.window_id,
        "utc_window_start": utc0.strftime("%Y-%m-%d %H:%M:%S"),
        "t0": t0,
        "t1": t1,
        "n_placements_in_stretch": len(shown),
        "atom_ids": sorted({p.motif_id for p in shown}),
        "plot": str(path.relative_to(OUT)),
    }


def main() -> None:
    PLOTS.mkdir(parents=True, exist_ok=True)
    motifs = load_motifs()
    widths = {m.motif_id: m.width for m in motifs}
    learned_ids = {m.motif_id for m in motifs if not m.is_length_stats}
    accept_ids = set(learned_ids)

    rows = []
    for role, start, wi in PICK:
        win = load_window(start, wi, role)
        print(f"marking {win.window_id} shape={win.data.shape}", flush=True)
        specs = {win.window_id: np.asarray(win.data, dtype=np.float64)}
        counts = {win.window_id: np.zeros(win.data.shape[1], dtype=np.int32)}
        placements = _pursuit(
            motifs,
            specs,
            counts,
            k=K,
            eps=EPS,
            normalize_patches=True,
            gap=GAP,
            runner_shift=RUNNER_SHIFT,
            accept_ids=accept_ids,
            tau_bg=TAU_BG,
            local_uncovered_diversity=False,
        )
        placements = [p for p in placements if p.unexplained <= TAU and p.motif_id in learned_ids]
        cov, n_cov, n_tot = _coverage(counts)
        print(f"  placements={len(placements)} cov={cov:.3f}", flush=True)
        meta = plot_stretch(
            win,
            placements,
            widths,
            learned_ids,
            PLOTS / f"{win.window_id}_marked.png",
            title=(
                f"C+5 marked stretch — {role} @ {start:.0f}s win {wi} "
                f"(window cov={cov:.2f}, {len(placements)} placements)"
            ),
        )
        meta["role"] = role
        meta["block_start_sec"] = start
        meta["window_index"] = wi
        meta["window_coverage"] = cov
        meta["n_placements_window"] = len(placements)
        rows.append(meta)

    lines = [
        "# C+5 — example marked stretches",
        "",
        "Spectrogram crops from the C+5 dictionary (`lei23_df20_2h_alt_normalized_covsep_cplus5`),",
        f"re-marked with pursuit (`gap={GAP}`, `tau_bg={TAU_BG}`, `k={K}`, unexplained ≤ `{TAU}`).",
        "Colored bands = learned placements (bold neon overlays).",
        "**Solid** vertical line = placement start; **dashed** = end.",
        "Colormap **jet**, values scaled to [0, 1] via 1–99% percentiles.",
        "",
    ]
    for i, r in enumerate(rows, 1):
        lines += [
            f"## Stretch {i}: `{r['window_id']}`",
            "",
            f"- Role / block: **{r['role']}** starting `{r['block_start_sec']:.0f}` s",
            f"- Window UTC start: `{r['utc_window_start']}`",
            f"- Crop time bins: `{r['t0']}`–`{r['t1']}`",
            f"- Placements in crop: **{r['n_placements_in_stretch']}** (atoms `{r['atom_ids']}`)",
            f"- Whole-window coverage: **{r['window_coverage']:.3f}** ({r['n_placements_window']} placements)",
            "",
            f"![stretch {i}]({r['plot']})",
            "",
        ]
    md = OUT / "MARKED_STRETCHES.md"
    md.write_text("\n".join(lines), encoding="utf-8")
    print("wrote", md, flush=True)


if __name__ == "__main__":
    main()
