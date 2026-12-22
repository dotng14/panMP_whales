#!/usr/bin/env python3
"""Combined report of the backward (2022→2017) and forward (2023→2026) adaptation chains.

Builds the dictionary for every year from the saved atoms, measures how much each
motif changes between consecutive years, and writes REPORT.md + plots/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent
ANALYSIS = HERE.parents[3]
REPO = ANALYSIS.parent
sys.path.insert(0, str(REPO))

from analysis.dict_HMM.find_songs import spectro  # noqa: E402
from analysis.dictionary_learning_limited_overlap.scan.year import load_dictionary  # noqa: E402

PLOTS = HERE / "plots"

# Year -> dictionary directory. 2019 is absent (no 10 h range clears energy 0.2).
DICTS = {
    2017: RESULTS / "year_chain/atoms/2017",
    2018: RESULTS / "year_chain/atoms/2018",
    2020: RESULTS / "year_chain/atoms/2020",
    2021: RESULTS / "year_chain/atoms/2021",
    2022: RESULTS / "dict2022_adapt/dictionary",
    2023: ANALYSIS / "dictionaries/dict2023",
    2024: RESULTS / "year_chain_forward/atoms/2024",
    2025: RESULTS / "year_chain_forward/atoms/2025",
    2026: RESULTS / "year_chain_forward/atoms/2026",
}
# Which chain produced each year's dictionary, and from what.
ORIGIN = {
    2017: "backward, from 2018", 2018: "backward, from 2020", 2020: "backward, from 2021",
    2021: "backward, from 2022", 2022: "adapted from dict2023", 2023: "dict2023 (trained on 2023)",
    2024: "forward, from dict2023", 2025: "forward, from 2024", 2026: "forward, from 2025",
}


def learned(path: Path) -> dict:
    motifs, _ = load_dictionary(path)
    return {m.motif_id: m for m in motifs if not m.is_length_stats}


def mean_of(m) -> np.ndarray:
    return np.asarray(m.mean if m.mean is not None else m.basis[0], dtype=np.float64)


def cosine(a, b) -> float:
    x, y = mean_of(a), mean_of(b)
    return float(np.sum(x * y) / (np.linalg.norm(x) * np.linalg.norm(y)))


def subspace(a, b) -> float:
    qa, _ = np.linalg.qr(a.basis.reshape(a.basis.shape[0], -1).T)
    qb, _ = np.linalg.qr(b.basis.reshape(b.basis.shape[0], -1).T)
    s = np.linalg.svd(qa.T @ qb, compute_uv=False)
    return float(np.sum(s**2) / min(qa.shape[1], qb.shape[1]))


def coverage_table() -> dict:
    """Per-year coverage of the incoming dictionary and of the refit one."""
    out = {}
    for p in (RESULTS / "year_chain/chain.json", RESULTS / "year_chain_forward/chain.json"):
        for r in json.loads(p.read_text()):
            out[r["year"]] = {"before": r["coverage_before"], "after": r["coverage_after"],
                              "range": r["blocks"][0]["utc_start"]}
    adapt = json.loads((RESULTS / "dict2022_adapt/score_df20_whitened.json").read_text())
    out[2022] = {
        "before": {s: adapt["dict2023_asis"][s]["coverage"] for s in ("train", "test")},
        "after": {s: adapt["adapted"][s]["coverage"] for s in ("train", "test")},
        "range": "2022-01-10 03:45:00",
    }
    return out


def plot_heatmap(ids, steps, change, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(1.05 * len(steps) + 3, 0.42 * len(ids) + 2))
    im = ax.imshow(change, cmap="jet", vmin=0.0, vmax=1.0, aspect="auto")
    ax.set_xticks(range(len(steps)))
    ax.set_xticklabels([f"{a}→{b}" for a, b in steps], rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(ids)))
    ax.set_yticklabels([str(i) for i in ids], fontsize=8)
    for r in range(len(ids)):
        for c in range(len(steps)):
            ax.text(c, r, f"{change[r, c]:.2f}", ha="center", va="center", fontsize=6,
                    color="white" if change[r, c] < 0.35 or change[r, c] > 0.8 else "black")
    ax.set_ylabel("motif id")
    ax.set_title("Motif change between consecutive years\n(1 − mean-template cosine; 0 = unchanged)", fontsize=10)
    fig.colorbar(im, ax=ax, fraction=0.03, label="change")
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def plot_motif_strip(mid: int, years: list[int], dicts: dict, path: Path) -> None:
    hz = spectro.RATE / spectro.FFTL
    ticks = [50, 500, 5000]
    n = len(years)
    fig, axes = plt.subplots(1, n, figsize=(1.55 * n, 2.9), squeeze=False)
    for c, y in enumerate(years):
        m = dicts[y][mid]
        img = mean_of(m)
        f_edges = (spectro.FIRST_BIN + np.arange(img.shape[0] + 1) - 0.5) * hz
        t_edges = np.arange(m.width + 1) * spectro.STEP / spectro.RATE
        ax = axes[0, c]
        ax.pcolormesh(t_edges, f_edges, img, cmap="jet", vmin=float(img.min()), vmax=float(img.max()),
                      shading="flat", rasterized=True)
        ax.set_yscale("log")
        ax.set_ylim(f_edges[0], ticks[-1])
        ax.set_yticks(ticks if c == 0 else [])
        ax.set_yticklabels([str(t) for t in ticks] if c == 0 else [])
        ax.minorticks_off()
        ax.set_title(str(y), fontsize=8)
        ax.tick_params(labelsize=6)
    axes[0, 0].set_ylabel("Hz", fontsize=8)
    fig.suptitle(f"Motif {mid} (width {dicts[years[0]][mid].width}) across years", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main() -> None:
    PLOTS.mkdir(parents=True, exist_ok=True)
    years = sorted(DICTS)
    dicts = {y: learned(DICTS[y]) for y in years}
    ids = sorted(dicts[2023])
    for y in years:
        missing = set(ids) - set(dicts[y])
        if missing:
            raise SystemExit(f"{y}: missing motifs {sorted(missing)}")

    steps = [(years[i], years[i + 1]) for i in range(len(years) - 1)]
    cos = np.zeros((len(ids), len(steps)))
    sub = np.zeros_like(cos)
    for c, (a, b) in enumerate(steps):
        for r, mid in enumerate(ids):
            cos[r, c] = cosine(dicts[a][mid], dicts[b][mid])
            sub[r, c] = subspace(dicts[a][mid], dicts[b][mid])
    change = np.clip(1.0 - cos, 0.0, None)
    plot_heatmap(ids, steps, change, PLOTS / "motif_change_heatmap.png")

    # Motifs that carry coverage: the ones worth looking at as images.
    strips = [46, 45, 54, 52, 47, 153]
    for mid in strips:
        plot_motif_strip(mid, years, dicts, PLOTS / f"motif_{mid:03d}_years.png")

    cov = coverage_table()
    total = {mid: float(change[r].sum()) for r, mid in enumerate(ids)}
    order = sorted(ids, key=lambda m: -total[m])

    L = [
        "# Motif changes across years: backward and forward adaptation chains",
        "",
        "Two experiments, one procedure. Each year uses the 10 consecutive hours with the highest "
        "minimum hourly mean energy ratio (every hour ≥ 0.2), split into alternating train and test "
        "hours. The incoming dictionary is evaluated unchanged, then refit with 10 place-and-refine "
        "iterations on the 5 train hours.",
        "",
        "- **Backward:** dict2023 → 2022 → 2021 → 2020 → 2018 → 2017. 2019 is skipped: no 10 h range "
        "in 2019 clears the 0.2 energy threshold.",
        "- **Forward:** dict2023 → 2024 → 2025 → 2026.",
        "",
        "Both chains start from dict2023, so 2023 is the reference year and the two chains diverge "
        "from it in opposite directions.",
        "",
        "## Coverage by year",
        "",
        "| year | dictionary origin | range start (UTC) | test coverage, incoming | test coverage, after refit |",
        "| ---: | --- | --- | ---: | ---: |",
    ]
    for y in years:
        if y == 2023:
            L.append(f"| {y} | {ORIGIN[y]} | — | — | — |")
            continue
        c = cov[y]
        L.append(f"| {y} | {ORIGIN[y]} | {c['range']} | {c['before']['test']:.4f} | **{c['after']['test']:.4f}** |")

    L += [
        "",
        "## How much each motif changes between consecutive years",
        "",
        "Change = 1 − cosine between the motif's mean template in the two years. 0 means the template "
        "is identical; the refit leaves a motif untouched when it gets fewer than 3 placements, which "
        "shows as exactly 0.",
        "",
        "![motif change heatmap](plots/motif_change_heatmap.png)",
        "",
        "| motif | width | " + " | ".join(f"{a}→{b}" for a, b in steps) + " | total |",
        "| ---: | ---: | " + " | ".join("---:" for _ in steps) + " | ---: |",
    ]
    for mid in order:
        r = ids.index(mid)
        L.append(f"| {mid} | {dicts[2023][mid].width} | "
                 + " | ".join(f"{change[r, c]:.3f}" for c in range(len(steps)))
                 + f" | {total[mid]:.3f} |")

    L += [
        "",
        "### Subspace overlap for the same steps",
        "",
        "Mean squared cosine of principal angles between the two years' component subspaces "
        "(1 = same subspace). A template can keep its mean shape while its subspace moves.",
        "",
        "| motif | " + " | ".join(f"{a}→{b}" for a, b in steps) + " |",
        "| ---: | " + " | ".join("---:" for _ in steps) + " |",
    ]
    for mid in order:
        r = ids.index(mid)
        L.append(f"| {mid} | " + " | ".join(f"{sub[r, c]:.2f}" for c in range(len(steps))) + " |")

    biggest = sorted(
        ((change[r, c], ids[r], steps[c]) for r in range(len(ids)) for c in range(len(steps))),
        reverse=True,
    )[:10]
    L += [
        "",
        "### Largest single-step changes",
        "",
        "| change | motif | step |",
        "| ---: | ---: | --- |",
        *[f"| {v:.3f} | {mid} | {a}→{b} |" for v, mid, (a, b) in biggest],
        "",
        "## Motif templates across years",
        "",
        "Mean templates of the motifs that carry most coverage. Jet colormap, each panel scaled to its "
        "own full range, log frequency axis (ticks 50, 500, 5000 Hz).",
        "",
    ]
    for mid in strips:
        L += [f"![motif {mid}](plots/motif_{mid:03d}_years.png)", ""]

    step_mean = change.mean(axis=0)
    refit_hurt = [y for y in years if y in cov and cov[y]["after"]["test"] < cov[y]["before"]["test"]]
    L += [
        "## Findings",
        "",
        "- **Mean change per step:** "
        + ", ".join(f"{a}→{b} {step_mean[c]:.3f}" for c, (a, b) in enumerate(steps))
        + ". The two steps that cross dict2023 are among the largest, which fits dict2023 being the "
        "only dictionary actually trained on 2023 data.",
        f"- **Most mobile motifs:** {', '.join(str(m) for m in order[:4])} "
        f"(total change {total[order[3]]:.2f}–{total[order[0]]:.2f} across the eight steps). "
        f"**Least changed:** {', '.join(str(m) for m in order[-3:])}; these are rarely placed, so the "
        "refit usually leaves them untouched.",
        "- **Refitting sometimes made the dictionary worse.** Test coverage fell after the refit in "
        + ", ".join(str(y) for y in refit_hurt)
        + ". For those years the incoming dictionary scored higher, so the changes recorded at that "
        "step describe a refit that moved away from the data.",
        "- **A large change is not always a change of song shape.** In several refit years a motif's "
        "mean template picks up a strong low-frequency band (visible in the motif strips below) that "
        "the dict2023 template does not have. That inflates the change measure, so read the strips "
        "alongside the numbers.",
        "",
        "## Sources",
        "",
        "- Backward chain: `../year_chain/SUMMARY.md`, atoms in `../year_chain/atoms/<year>/`",
        "- Forward chain: `../year_chain_forward/SUMMARY.md`, atoms in `../year_chain_forward/atoms/<year>/`",
        "- 2022 adaptation: `../dict2022_adapt/SUMMARY.md`",
        "- 2023 reference: `analysis/dictionaries/dict2023/`",
        "",
        f"Generated by `{Path(__file__).name}`.",
        "",
    ]
    (HERE / "REPORT.md").write_text("\n".join(L))
    (HERE / "changes.json").write_text(json.dumps({
        "years": years, "motif_ids": ids,
        "steps": [f"{a}->{b}" for a, b in steps],
        "mean_cosine": cos.tolist(), "subspace": sub.tolist(),
    }, indent=2) + "\n")
    print(f"wrote {HERE / 'REPORT.md'}")


if __name__ == "__main__":
    main()
