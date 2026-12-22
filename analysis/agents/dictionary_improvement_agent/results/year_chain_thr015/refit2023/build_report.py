#!/usr/bin/env python3
"""Report for the 20-hour chain that refits 2023 before the other years.

The report starts with motif spectrograms, sorted by average test coverage.
Each panel is titled with that motif's test coverage in that year.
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
ROOT = HERE.parent
ANALYSIS = HERE.parents[4]
REPO = ANALYSIS.parent
sys.path.insert(0, str(REPO))

from analysis.dict_HMM.find_songs import spectro  # noqa: E402
from analysis.dictionary_learning_limited_overlap.scan.year import load_dictionary  # noqa: E402

PLOTS = HERE / "plots"
YEARS = list(range(2018, 2027))
ARM = 20
ORIGIN = {
    2018: "backward, from 2019",
    2019: "backward, from 2020",
    2020: "backward, from 2021",
    2021: "backward, from 2022",
    2022: "from refit 2023",
    2023: "refit of dict2023",
    2024: "from refit 2023",
    2025: "forward, from 2024",
    2026: "forward, from 2025",
}


def learned(path: Path) -> dict:
    motifs, _ = load_dictionary(path)
    return {m.motif_id: m for m in motifs if not m.is_length_stats}


def mean_of(m) -> np.ndarray:
    return np.asarray(m.mean if m.mean is not None else m.basis[0], dtype=np.float64)


def cosine(a, b) -> float:
    x, y = mean_of(a), mean_of(b)
    return float(np.sum(x * y) / (np.linalg.norm(x) * np.linalg.norm(y)))


def plot_motif_strip(mid: int, years: list[int], dicts: dict, cov: dict, path: Path) -> None:
    hz = spectro.RATE / spectro.FFTL
    ticks = [50, 500, 5000]
    n = len(years)
    fig, axes = plt.subplots(1, n, figsize=(1.7 * n, 3.15), squeeze=False)
    for c, y in enumerate(years):
        m = dicts[y][mid]
        img = mean_of(m)
        f_edges = (spectro.FIRST_BIN + np.arange(img.shape[0] + 1) - 0.5) * hz
        t_edges = np.arange(m.width + 1) * spectro.STEP / spectro.RATE
        ax = axes[0, c]
        ax.pcolormesh(
            t_edges, f_edges, img, cmap="jet",
            vmin=float(img.min()), vmax=float(img.max()),
            shading="flat", rasterized=True,
        )
        ax.set_yscale("log")
        ax.set_ylim(f_edges[0], ticks[-1])
        ax.set_yticks(ticks if c == 0 else [])
        ax.set_yticklabels([str(t) for t in ticks] if c == 0 else [])
        ax.minorticks_off()
        ax.set_title(f"{y}\n{cov[y]:.4f}", fontsize=8)
        ax.tick_params(labelsize=6)
    axes[0, 0].set_ylabel("Hz", fontsize=8)
    avg = sum(cov[y] for y in years) / len(years)
    fig.suptitle(
        f"Motif {mid} (width {dicts[years[0]][mid].width}), average test coverage {avg:.4f}",
        fontsize=10,
    )
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main() -> None:
    chain_path = HERE / "arm20" / "chain.json"
    chain = {r["year"]: r for r in json.loads(chain_path.read_text())}
    missing = [y for y in YEARS if y not in chain or not (HERE / "arm20" / "atoms" / str(y) / "summary.json").is_file()]
    if missing:
        raise SystemExit(f"unfinished years: {missing}")

    dicts = {y: learned(HERE / "arm20" / "atoms" / str(y)) for y in YEARS}
    ids = sorted(dicts[2023])
    cov = {mid: {} for mid in ids}
    width = {}
    for y in YEARS:
        for row in chain[y]["per_atom"]:
            cov[row["motif_id"]][y] = row["test_after"]
            width[row["motif_id"]] = row["width"]
    average = {mid: sum(cov[mid][y] for y in YEARS) / len(YEARS) for mid in ids}
    order = sorted(ids, key=lambda mid: (-average[mid], mid))

    PLOTS.mkdir(parents=True, exist_ok=True)
    for mid in order:
        plot_motif_strip(mid, YEARS, dicts, cov[mid], PLOTS / f"motif_{mid:03d}_years.png")

    steps = [(YEARS[i], YEARS[i + 1]) for i in range(len(YEARS) - 1)]
    change = {}
    for mid in ids:
        change[mid] = [max(0.0, 1.0 - cosine(dicts[a][mid], dicts[b][mid])) for a, b in steps]

    L = [
        "# Motif spectrograms, 20-hour arm, 2023 refit first",
        "",
        "dict2023 was refit on 2023 hours before any other year. Each later year",
        "starts from the previous year's refit dictionary. Motifs are sorted by",
        "decreasing average test coverage. The number above each spectrogram is",
        "that motif's test coverage in that year, after the refit.",
        "",
    ]
    for mid in order:
        L += [
            f"## Motif {mid}",
            "",
            f"Width {width[mid]}. Average test coverage {average[mid]:.4f}.",
            "",
            f"![motif {mid}](plots/motif_{mid:03d}_years.png)",
            "",
        ]

    L += [
        "## Contents",
        "",
        "- [Motif spectrograms](#motif-spectrograms-20-hour-arm-2023-refit-first)",
        "- [What was done](#what-was-done)",
        "- [Coverage by year](#coverage-by-year)",
        "- [Coverage by motif](#coverage-by-motif)",
        "- [Motif change](#motif-change)",
        "- [Sources](#sources)",
        "",
        "## What was done",
        "",
        "- **Years:** 2018–2026. 2023 is refit first, from dict2023.",
        "- **Hours:** random hours whose hourly mean energy ratio is at least 0.15.",
        "  20 train hours and 20 test hours per year, seed `[0, year, 20]`.",
        "- **Refit:** score the incoming dictionary, then 10 place-and-refine iterations",
        "  on the train hours. A motif is rebuilt when it has at least 3 placements.",
        "- **Backward:** refit 2023 → 2022 → 2021 → 2020 → 2019 → 2018.",
        "- **Forward:** refit 2023 → 2024 → 2025 → 2026.",
        "- **Coverage above each spectrogram:** test coverage of that motif after the refit.",
        "",
        "## Coverage by year",
        "",
        "| year | origin | train incoming | test incoming | train after | test after |",
        "| ---: | --- | ---: | ---: | ---: | ---: |",
    ]
    for y in YEARS:
        b, a = chain[y]["coverage_before"], chain[y]["coverage_after"]
        L.append(
            f"| {y} | {ORIGIN[y]} | {b['train']:.3f} | {b['test']:.3f} | "
            f"{a['train']:.3f} | **{a['test']:.3f}** |"
        )

    L += [
        "",
        "## Coverage by motif",
        "",
        "Test coverage after the refit, sorted by decreasing average.",
        "Motif coverages overlap, so they do not add up to the dictionary coverage.",
        "",
        "| motif | width | " + " | ".join(str(y) for y in YEARS) + " | average |",
        "| ---: | ---: | " + " | ".join("---:" for _ in YEARS) + " | ---: |",
    ]
    for mid in order:
        L.append(
            f"| {mid} | {width[mid]} | "
            + " | ".join(f"{cov[mid][y]:.4f}" for y in YEARS)
            + f" | **{average[mid]:.4f}** |"
        )

    L += [
        "",
        "## Motif change",
        "",
        "Change = 1 − cosine between consecutive years' mean templates.",
        "",
        "| motif | " + " | ".join(f"{a}→{b}" for a, b in steps) + " |",
        "| ---: | " + " | ".join("---:" for _ in steps) + " |",
    ]
    change_order = sorted(ids, key=lambda mid: -sum(change[mid]))
    for mid in change_order:
        L.append(f"| {mid} | " + " | ".join(f"{v:.3f}" for v in change[mid]) + " |")
    means = [float(np.mean([change[mid][c] for mid in ids])) for c in range(len(steps))]
    L.append("| **mean** | " + " | ".join(f"**{v:.3f}**" for v in means) + " |")

    L += [
        "",
        "## Sources",
        "",
        "- Chain: [`arm20/chain.json`](arm20/chain.json), atoms in `arm20/atoms/<year>/`",
        "- Sampled hours: [`../blocks/`](../blocks/)",
        "- Starting dictionary: `analysis/dictionaries/dict2023/`",
        "- Previous run, without a 2023 refit: [`../REPORT.md`](../REPORT.md)",
        "",
        "Generated by `build_report.py`.",
        "",
    ]
    (HERE / "REPORT.md").write_text("\n".join(L))
    print(f"wrote {HERE / 'REPORT.md'}")
    print("order", order)
    print("average", {mid: round(average[mid], 4) for mid in order})


if __name__ == "__main__":
    main()
