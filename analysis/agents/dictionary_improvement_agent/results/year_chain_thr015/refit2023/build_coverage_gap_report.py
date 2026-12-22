#!/usr/bin/env python3
"""Coverage and gap by motif for the 20-hour refit-2023 branch.

Motifs are ordered by decreasing 2023 test coverage. The same order is used
in every year.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
PLOTS = HERE / "coverage_gap_plots"
YEARS = list(range(2018, 2027))


def main() -> None:
    rows = {r["year"]: r for r in json.loads((HERE / "coverage_gap.json").read_text())}
    missing = [y for y in YEARS if y not in rows]
    if missing:
        raise SystemExit(f"unfinished years: {missing}")

    cov_2023 = {r["motif_id"]: r["coverage"] for r in rows[2023]["per_motif"]}
    order = sorted(cov_2023, key=lambda mid: (-cov_2023[mid], mid))
    width = {r["motif_id"]: r["width"] for r in rows[2023]["per_motif"]}

    PLOTS.mkdir(parents=True, exist_ok=True)
    x = np.arange(len(order))
    labels = [str(mid) for mid in order]

    chain = json.loads((HERE / "arm20" / "chain.json").read_text())
    dict2023 = next(r for r in chain if r["year"] == 2023)
    cov_dict = {a["motif_id"]: a["test_before"] for a in dict2023["per_atom"]}
    order_dict = sorted(cov_dict, key=lambda mid: (-cov_dict[mid], mid))
    fig, ax = plt.subplots(figsize=(10.5, 4.4))
    ax.bar(np.arange(len(order_dict)), [cov_dict[mid] for mid in order_dict], color="#1f4e79")
    ax.set_xticks(np.arange(len(order_dict)))
    ax.set_xticklabels([str(mid) for mid in order_dict])
    ax.set_xlabel("motif, ordered by decreasing dict2023 coverage")
    ax.set_ylabel("coverage")
    ax.set_ylim(0, max(0.05, max(cov_dict.values()) * 1.2))
    ax.set_title(
        "dict2023 on 2023, 20 test hours, "
        f"total coverage {dict2023['coverage_before']['test']:.3f}"
    )
    fig.tight_layout()
    fig.savefig(PLOTS / "coverage_dict2023_2023.png", dpi=130)
    plt.close(fig)

    for year in YEARS:
        by = {r["motif_id"]: r for r in rows[year]["per_motif"]}
        cov = [by[mid]["coverage"] for mid in order]
        gap = [by[mid]["median_gap"] if by[mid]["median_gap"] is not None else np.nan for mid in order]
        fig, ax = plt.subplots(figsize=(10.5, 4.4))
        width_bar = 0.38
        ax.bar(x - width_bar / 2, cov, width_bar, color="#1f4e79", label="coverage")
        ax.set_ylabel("coverage", color="#1f4e79")
        ax.tick_params(axis="y", labelcolor="#1f4e79")
        ax.set_ylim(0, max(0.05, max(cov) * 1.2))
        ax2 = ax.twinx()
        ax2.bar(x + width_bar / 2, gap, width_bar, color="#b85c38", label="median gap")
        ax2.set_ylabel("median gap", color="#b85c38")
        ax2.tick_params(axis="y", labelcolor="#b85c38")
        finite = [g for g in gap if np.isfinite(g)]
        ax2.set_ylim(0, max(0.1, max(finite) * 1.2) if finite else 0.1)
        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_xlabel("motif, ordered by decreasing 2023 coverage")
        ax.set_title(
            f"{year}: motif coverage and gap, 20 test hours, "
            f"total coverage {rows[year]['test_coverage']:.3f}"
        )
        handles = [
            plt.Rectangle((0, 0), 1, 1, color="#1f4e79"),
            plt.Rectangle((0, 0), 1, 1, color="#b85c38"),
        ]
        ax.legend(handles, ["coverage", "median gap"], loc="upper right", frameon=False)
        fig.tight_layout()
        fig.savefig(PLOTS / f"coverage_gap_{year}.png", dpi=130)
        plt.close(fig)

    L = [
        "# Coverage and gap by motif, 20-hour branch",
        "",
        "## dict2023 on 2023, total coverage "
        f"{dict2023['coverage_before']['test']:.3f}",
        "",
        "![coverage dict2023 2023](coverage_gap_plots/coverage_dict2023_2023.png)",
        "",
        "This graph is the original dict2023, scored on the same 20 test hours of 2023.",
        "The year graphs below use the refit dictionaries.",
        "",
    ]
    for year in YEARS:
        L += [
            f"## {year}, total coverage {rows[year]['test_coverage']:.3f}",
            "",
            f"![coverage and gap {year}](coverage_gap_plots/coverage_gap_{year}.png)",
            "",
        ]
    L += [
        "Each year uses the refit dictionary from the 20-hour branch that refits 2023 first.",
        "Coverage and gap are measured on that year's 20 test hours.",
        "Coverage is the fraction of spectrogram columns explained by the motif.",
        "Gap is the median, over that motif's kept placements, of the winner's score",
        "minus the best other atom within 3 columns. A motif with no placements has no gap.",
        "",
        "Motifs are ordered by decreasing 2023 coverage. Every year uses that same order.",
        "",
        "2023 order: " + ", ".join(f"{mid} ({cov_2023[mid]:.4f})" for mid in order) + ".",
        "",
    ]
    for year in YEARS:
        L += [
            f"## {year} values",
            "",
            f"Test coverage of the dictionary: {rows[year]['test_coverage']:.3f}.",
            "",
            "| motif | width | placements | coverage | median gap |",
            "| ---: | ---: | ---: | ---: | ---: |",
        ]
        by = {r["motif_id"]: r for r in rows[year]["per_motif"]}
        for mid in order:
            r = by[mid]
            gap = "—" if r["median_gap"] is None else f"{r['median_gap']:.3f}"
            L.append(
                f"| {mid} | {width[mid]} | {r['n_placements']} | {r['coverage']:.4f} | {gap} |"
            )
        L.append("")

    L += [
        "## Sources",
        "",
        "- Scores: [`coverage_gap.json`](coverage_gap.json)",
        "- Dictionaries: `arm20/atoms/<year>/`",
        "- Test hours: [`../blocks/arm20_<year>.json`](../blocks/)",
        "",
    ]
    (HERE / "COVERAGE_GAP.md").write_text("\n".join(L))
    print(f"wrote {HERE / 'COVERAGE_GAP.md'}")
    print("order", order)


if __name__ == "__main__":
    main()
