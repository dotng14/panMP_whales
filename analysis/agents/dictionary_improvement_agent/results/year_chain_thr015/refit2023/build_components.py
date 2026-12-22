#!/usr/bin/env python3
"""Component grids for the top-coverage motifs, years 2019-2026."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ANALYSIS = HERE.parents[4]
REPO = ANALYSIS.parent
sys.path.insert(0, str(REPO))

from analysis.dict_HMM.find_songs import spectro  # noqa: E402
from analysis.dictionary_learning_limited_overlap.scan.year import load_dictionary  # noqa: E402

PLOTS = HERE / "components"
YEARS = list(range(2019, 2027))
MIN_AVERAGE = 0.01


def learned(year: int) -> dict:
    motifs, _ = load_dictionary(HERE / "arm20" / "atoms" / str(year))
    return {m.motif_id: m for m in motifs if not m.is_length_stats}


def panels(motif) -> list[np.ndarray]:
    mean = np.asarray(motif.mean if motif.mean is not None else motif.basis[0], dtype=np.float64)
    comps = [np.asarray(c, dtype=np.float64) for c in motif.basis]
    if len(comps) != 5:
        raise SystemExit(f"motif {motif.motif_id}: expected 5 components, got {len(comps)}")
    return [mean, *comps]


def plot_grid(mid: int, dicts: dict, path: Path) -> None:
    hz = spectro.RATE / spectro.FFTL
    ticks = [50, 500, 5000]
    fig, axes = plt.subplots(len(YEARS), 6, figsize=(10.2, 13.6), squeeze=False)
    width = dicts[YEARS[0]][mid].width
    for r, year in enumerate(YEARS):
        imgs = panels(dicts[year][mid])
        for c, img in enumerate(imgs):
            ax = axes[r, c]
            f_edges = (spectro.FIRST_BIN + np.arange(img.shape[0] + 1) - 0.5) * hz
            t_edges = np.arange(width + 1) * spectro.STEP / spectro.RATE
            ax.pcolormesh(
                t_edges, f_edges, img, cmap="jet",
                vmin=float(img.min()), vmax=float(img.max()),
                shading="flat", rasterized=True,
            )
            ax.set_yscale("log")
            ax.set_ylim(f_edges[0], ticks[-1])
            if c == 0:
                ax.set_yticks(ticks)
                ax.set_yticklabels([str(t) for t in ticks])
                ax.set_ylabel(str(year), fontsize=8)
            else:
                ax.set_yticks([])
            ax.minorticks_off()
            ax.tick_params(labelsize=5)
            if r == 0:
                ax.set_title("0 mean" if c == 0 else str(c), fontsize=8)
            if r == len(YEARS) - 1:
                ax.set_xlabel("s", fontsize=6)
    fig.suptitle(f"Motif {mid} (width {width}): mean and components 1–5", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def main() -> None:
    chain = {r["year"]: r for r in json.loads((HERE / "arm20" / "chain.json").read_text())}
    dicts = {y: learned(y) for y in YEARS}
    ids = sorted(dicts[2023])
    average = {}
    width = {}
    for mid in ids:
        vals = []
        for y in YEARS:
            row = next(r for r in chain[y]["per_atom"] if r["motif_id"] == mid)
            vals.append(row["test_after"])
            width[mid] = row["width"]
        average[mid] = sum(vals) / len(vals)
    order = [mid for mid in sorted(ids, key=lambda m: (-average[m], m)) if average[mid] >= MIN_AVERAGE]

    PLOTS.mkdir(parents=True, exist_ok=True)
    for mid in order:
        plot_grid(mid, dicts, PLOTS / f"motif_{mid:03d}_components.png")

    L = [
        "# Motif components, 2019–2026",
        "",
        "Top-coverage motifs from the 20-hour arm that refits 2023 first.",
        "A motif is included when its average test coverage over 2019–2026 is at least 0.01.",
        "2018 is excluded.",
        "",
        "Each figure is a grid. Columns are component 0, the mean, and components 1–5,",
        "the five principal components. Rows are years. Jet colormap, each panel scaled",
        "to its own full range, log frequency with ticks at 50, 500 and 5000 Hz.",
        "",
    ]
    for mid in order:
        L += [
            f"## Motif {mid}",
            "",
            f"Width {width[mid]}. Average test coverage {average[mid]:.4f}.",
            "",
            f"![motif {mid} components](components/motif_{mid:03d}_components.png)",
            "",
        ]
    L += [
        "## Sources",
        "",
        "- Atoms: `arm20/atoms/<year>/`",
        "- Coverage: [`REPORT.md`](REPORT.md)",
        "",
    ]
    (HERE / "COMPONENTS.md").write_text("\n".join(L))
    print(f"wrote {HERE / 'COMPONENTS.md'}")
    print("motifs", order)


if __name__ == "__main__":
    main()
