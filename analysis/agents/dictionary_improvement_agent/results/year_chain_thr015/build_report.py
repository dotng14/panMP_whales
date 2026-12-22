#!/usr/bin/env python3
"""Write REPORT.md for the threshold-0.15 year chains (arms 20 and 10)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ANALYSIS = HERE.parents[3]
REPO = ANALYSIS.parent
sys.path.insert(0, str(REPO))

from analysis.dict_HMM.find_songs import spectro  # noqa: E402
from analysis.dictionary_learning_limited_overlap.scan.year import load_dictionary  # noqa: E402

PLOTS = HERE / "plots"
YEARS = list(range(2018, 2027))
CHAIN_YEARS = [2018, 2019, 2020, 2021, 2022, 2024, 2025, 2026]
ARMS = (20, 10)
DICT2023 = ANALYSIS / "dictionaries" / "dict2023"
ORIGIN = {
    2018: "backward, from 2019",
    2019: "backward, from 2020",
    2020: "backward, from 2021",
    2021: "backward, from 2022",
    2022: "adapted from dict2023",
    2023: "dict2023, trained on 2023",
    2024: "forward, from dict2023",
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


def subspace(a, b) -> float:
    qa, _ = np.linalg.qr(a.basis.reshape(a.basis.shape[0], -1).T)
    qb, _ = np.linalg.qr(b.basis.reshape(b.basis.shape[0], -1).T)
    s = np.linalg.svd(qa.T @ qb, compute_uv=False)
    return float(np.sum(s**2) / min(qa.shape[1], qb.shape[1]))


def load_arm(arm: int) -> dict:
    chain = {r["year"]: r for r in json.loads((HERE / f"arm{arm}" / "chain.json").read_text())}
    blocks = {
        y: json.loads((HERE / "blocks" / f"arm{arm}_{y}.json").read_text())
        for y in YEARS
    }
    dicts = {y: learned(HERE / f"arm{arm}" / "atoms" / str(y)) for y in CHAIN_YEARS}
    dicts[2023] = learned(DICT2023)
    return {"chain": chain, "blocks": blocks, "dicts": dicts}


def plot_heatmap(ids, steps, change, path: Path, title: str) -> None:
    fig, ax = plt.subplots(figsize=(1.15 * len(steps) + 3, 0.42 * len(ids) + 2))
    im = ax.imshow(change, cmap="jet", vmin=0.0, vmax=1.0, aspect="auto")
    ax.set_xticks(range(len(steps)))
    ax.set_xticklabels([f"{a}→{b}" for a, b in steps], rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(ids)))
    ax.set_yticklabels([str(i) for i in ids], fontsize=8)
    for r in range(len(ids)):
        for c in range(len(steps)):
            ax.text(
                c, r, f"{change[r, c]:.2f}", ha="center", va="center", fontsize=6,
                color="white" if change[r, c] < 0.35 or change[r, c] > 0.8 else "black",
            )
    ax.set_ylabel("motif id")
    ax.set_title(title, fontsize=10)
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
        ax.set_title(str(y), fontsize=8)
        ax.tick_params(labelsize=6)
    axes[0, 0].set_ylabel("Hz", fontsize=8)
    fig.suptitle(f"Motif {mid} (width {dicts[years[0]][mid].width}) across years", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def changes_for(dicts: dict, ids: list[int]):
    years = YEARS
    steps = [(years[i], years[i + 1]) for i in range(len(years) - 1)]
    cos = np.zeros((len(ids), len(steps)))
    sub = np.zeros_like(cos)
    for c, (a, b) in enumerate(steps):
        for r, mid in enumerate(ids):
            cos[r, c] = cosine(dicts[a][mid], dicts[b][mid])
            sub[r, c] = subspace(dicts[a][mid], dicts[b][mid])
    change = np.clip(1.0 - cos, 0.0, None)
    return steps, cos, sub, change


def fmt(x: float) -> str:
    return f"{x:.3f}"


def coverage_rows(arm_data: dict, arm: int) -> list[str]:
    rows = [
        "| year | origin | pool hours | train hours | test hours | "
        "train incoming | test incoming | train after | test after |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for y in YEARS:
        pool = arm_data["blocks"][y]["pool_hours"]
        if y == 2023:
            rows.append(
                f"| {y} | {ORIGIN[y]} | {pool} | — | — | — | — | — | — |"
            )
            continue
        rec = arm_data["chain"][y]
        b, a = rec["coverage_before"], rec["coverage_after"]
        rows.append(
            f"| {y} | {ORIGIN[y]} | {pool} | {arm} | {arm} | "
            f"{fmt(b['train'])} | {fmt(b['test'])} | {fmt(a['train'])} | **{fmt(a['test'])}** |"
        )
    return rows


def change_table(ids, dicts, steps, change, order) -> list[str]:
    lines = [
        "| motif | width | " + " | ".join(f"{a}→{b}" for a, b in steps) + " | total |",
        "| ---: | ---: | " + " | ".join("---:" for _ in steps) + " | ---: |",
    ]
    total = {mid: float(change[ids.index(mid)].sum()) for mid in ids}
    for mid in order:
        r = ids.index(mid)
        lines.append(
            f"| {mid} | {dicts[2023][mid].width} | "
            + " | ".join(f"{change[r, c]:.3f}" for c in range(len(steps)))
            + f" | {total[mid]:.3f} |"
        )
    mean = change.mean(axis=0)
    lines.append(
        "| **mean** | | "
        + " | ".join(f"**{mean[c]:.3f}**" for c in range(len(steps)))
        + " | |"
    )
    return lines


def subspace_table(ids, steps, sub, order) -> list[str]:
    lines = [
        "| motif | " + " | ".join(f"{a}→{b}" for a, b in steps) + " |",
        "| ---: | " + " | ".join("---:" for _ in steps) + " |",
    ]
    for mid in order:
        r = ids.index(mid)
        lines.append(f"| {mid} | " + " | ".join(f"{sub[r, c]:.2f}" for c in range(len(steps))) + " |")
    return lines


def motif_coverage(arm_data: dict) -> dict[int, dict]:
    """Per-motif test coverage after the refit, and the mean over the adapted years."""
    out: dict[int, dict] = {}
    for y in CHAIN_YEARS:
        for row in arm_data["chain"][y]["per_atom"]:
            rec = out.setdefault(row["motif_id"], {"width": row["width"], "by_year": {}})
            rec["by_year"][y] = row["test_after"]
    for rec in out.values():
        rec["average"] = sum(rec["by_year"].values()) / len(CHAIN_YEARS)
    return out


def motifs_by_coverage(cov: dict[int, dict]) -> list[int]:
    return sorted(cov, key=lambda mid: (-cov[mid]["average"], mid))


def coverage_by_motif_table(cov: dict[int, dict], order: list[int]) -> list[str]:
    lines = [
        "| motif | width | " + " | ".join(str(y) for y in CHAIN_YEARS) + " | average |",
        "| ---: | ---: | " + " | ".join("---:" for _ in CHAIN_YEARS) + " | ---: |",
    ]
    for mid in order:
        rec = cov[mid]
        lines.append(
            f"| {mid} | {rec['width']} | "
            + " | ".join(f"{rec['by_year'][y]:.4f}" for y in CHAIN_YEARS)
            + f" | **{rec['average']:.4f}** |"
        )
    return lines


def main() -> None:
    PLOTS.mkdir(parents=True, exist_ok=True)
    arms = {arm: load_arm(arm) for arm in ARMS}
    ids = sorted(arms[20]["dicts"][2023])
    for arm in ARMS:
        for y in YEARS:
            missing = set(ids) - set(arms[arm]["dicts"][y])
            if missing:
                raise SystemExit(f"arm {arm} {y}: missing motifs {sorted(missing)}")

    payload = {"years": YEARS, "motif_ids": ids, "arms": {}}
    strips = {}
    motif_cov = {}
    for arm in ARMS:
        steps, cos, sub, change = changes_for(arms[arm]["dicts"], ids)
        plot_heatmap(
            ids, steps, change, PLOTS / f"arm{arm}_motif_change_heatmap.png",
            f"Arm {arm}: motif change between consecutive years\n"
            "(1 − mean-template cosine; 0 = unchanged)",
        )
        motif_cov[arm] = motif_coverage(arms[arm])
        strips[arm] = motifs_by_coverage(motif_cov[arm])
        for mid in strips[arm]:
            plot_motif_strip(
                mid, YEARS, arms[arm]["dicts"],
                PLOTS / f"arm{arm}_motif_{mid:03d}_years.png",
            )
        payload["arms"][str(arm)] = {
            "steps": [f"{a}->{b}" for a, b in steps],
            "mean_cosine": cos.tolist(),
            "subspace": sub.tolist(),
            "change": change.tolist(),
            "strip_motifs": strips[arm],
            "motif_coverage": {
                str(mid): {
                    "width": motif_cov[arm][mid]["width"],
                    "average": motif_cov[arm][mid]["average"],
                    "by_year": {str(y): motif_cov[arm][mid]["by_year"][y] for y in CHAIN_YEARS},
                }
                for mid in strips[arm]
            },
        }

    L = [
        "# Year chains at energy threshold 0.15",
        "",
        "dict2023 was carried backward from 2022 to 2018 and forward from 2024 to 2026.",
        "Hours were drawn at random from those whose hourly mean energy ratio is at least 0.15.",
        "Two arms were run: 20 train + 20 test hours, and 10 train + 10 test hours.",
        "",
        "## Contents",
        "",
        "- [What was done](#what-was-done)",
        "- [Main results](#main-results)",
        "- [Hour pools](#hour-pools)",
        "- [Coverage, 20-hour arm](#coverage-20-hour-arm)",
        "- [Coverage, 10-hour arm](#coverage-10-hour-arm)",
        "- [Coverage by motif, 20-hour arm](#coverage-by-motif-20-hour-arm)",
        "- [Coverage by motif, 10-hour arm](#coverage-by-motif-10-hour-arm)",
        "- [Motif change, 20-hour arm](#motif-change-20-hour-arm)",
        "- [Motif change, 10-hour arm](#motif-change-10-hour-arm)",
        "- [Templates across years](#templates-across-years)",
        "- [Sources](#sources)",
        "",
        "## What was done",
        "",
        "- **Years:** 2018–2026. 2023 is the reference dictionary and is not refit.",
        "- **Hour selection:** every hour whose mean minute `average_ratio` is ≥ 0.15.",
        "  From that pool, hours are drawn without replacement with seed `[0, year, arm]`.",
        "  The first half of the draw is train, the second half is test.",
        "- **Arm 20:** 20 train hours and 20 test hours per year.",
        "- **Arm 10:** 10 train hours and 10 test hours per year.",
        "  The two arms use independent draws, so their hours can overlap.",
        "- **Refit:** score the incoming dictionary unchanged, then 10 place-and-refine",
        "  iterations on the train hours. A motif is rebuilt from its own placements",
        "  (mean + 5 principal components) when it receives at least 3 placements.",
        "  No motifs are added or removed.",
        "- **Backward chain:** dict2023 → 2022 → 2021 → 2020 → 2019 → 2018.",
        "- **Forward chain:** dict2023 → 2024 → 2025 → 2026.",
        "- **Change measure:** 1 − cosine between a motif's mean template in two consecutive years.",
        "  0 means the template is unchanged. A motif with fewer than 3 placements is left as it was.",
        "",
        "## Main results",
        "",
    ]

    # Findings filled after both arms are measured.
    findings = []
    for arm in ARMS:
        chain = arms[arm]["chain"]
        hurt = [y for y in CHAIN_YEARS if chain[y]["coverage_after"]["test"] < chain[y]["coverage_before"]["test"]]
        helped = [y for y in CHAIN_YEARS if chain[y]["coverage_after"]["test"] > chain[y]["coverage_before"]["test"]]
        steps, _, _, change = changes_for(arms[arm]["dicts"], ids)
        step_mean = change.mean(axis=0)
        findings.append((arm, hurt, helped, steps, step_mean, chain))

    a20, a10 = findings
    L += [
        "1. **Incoming dict2023 covers 2022 and 2024 well, then the first refit drops coverage.**",
        f"   In the 20-hour arm, 2022 test coverage goes from {fmt(a20[5][2022]['coverage_before']['test'])} "
        f"to {fmt(a20[5][2022]['coverage_after']['test'])}, and 2024 from "
        f"{fmt(a20[5][2024]['coverage_before']['test'])} to {fmt(a20[5][2024]['coverage_after']['test'])}.",
        f"   In the 10-hour arm the same two years fall from {fmt(a10[5][2022]['coverage_before']['test'])} "
        f"to {fmt(a10[5][2022]['coverage_after']['test'])} and from "
        f"{fmt(a10[5][2024]['coverage_before']['test'])} to {fmt(a10[5][2024]['coverage_after']['test'])}.",
        "2. **Later years in each chain start from a weaker dictionary, and the refit recovers a little.**",
        f"   After 2022 and 2024, test coverage after the refit stays between "
        f"{fmt(min(a20[5][y]['coverage_after']['test'] for y in CHAIN_YEARS if y not in (2022, 2024)))} and "
        f"{fmt(max(a20[5][y]['coverage_after']['test'] for y in CHAIN_YEARS if y not in (2022, 2024)))} "
        "in the 20-hour arm.",
        "3. **Both arms show the same first-year drop.**",
        "   With randomly chosen hours at threshold 0.15, the 2022 and 2024 refits lower test coverage.",
        "   The earlier 0.2-threshold run used one contiguous high-energy 10-hour block, and there the",
        "   2022 refit raised coverage.",
        "4. **Motifs change most on the steps that leave dict2023.**",
        "   Mean template change is largest for 2022→2023 and 2023→2024 in both arms.",
        "5. **Several refit templates pick up a strong band below about 50 Hz.**",
        "   Motifs 46, 52, 153 and 45 show this in more than one year. That inflates the change",
        "   measure, so the template strips should be read with the numbers.",
        "",
        "## Hour pools",
        "",
        "Hours whose hourly mean energy ratio is at least 0.15. Every year has enough hours for both arms.",
        "",
        "| year | pool hours | arm 20 train mean energy | arm 20 test mean energy | "
        "arm 10 train mean energy | arm 10 test mean energy |",
        "| ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for y in YEARS:
        b20, b10 = arms[20]["blocks"][y], arms[10]["blocks"][y]
        def mean_e(block, role):
            xs = [h["mean_energy"] for h in block[role]]
            return sum(xs) / len(xs)
        L.append(
            f"| {y} | {b20['pool_hours']} | {mean_e(b20, 'train'):.3f} | {mean_e(b20, 'test'):.3f} | "
            f"{mean_e(b10, 'train'):.3f} | {mean_e(b10, 'test'):.3f} |"
        )

    L += [
        "",
        "## Coverage, 20-hour arm",
        "",
        "Coverage is the fraction of spectrogram columns explained after the pursuit.",
        "Incoming is dict2023 on 2022 and 2024, and the previous year's refit otherwise.",
        "",
        *coverage_rows(arms[20], 20),
        "",
        "The refit lowered test coverage in "
        + (", ".join(str(y) for y in a20[1]) if a20[1] else "no year")
        + " and raised it in "
        + (", ".join(str(y) for y in a20[2]) if a20[2] else "no year")
        + ".",
        "",
        "## Coverage, 10-hour arm",
        "",
        *coverage_rows(arms[10], 10),
        "",
        "The refit lowered test coverage in "
        + (", ".join(str(y) for y in a10[1]) if a10[1] else "no year")
        + " and raised it in "
        + (", ".join(str(y) for y in a10[2]) if a10[2] else "no year")
        + ".",
        "",
    ]

    for arm in ARMS:
        L += [
            f"## Coverage by motif, {arm}-hour arm",
            "",
            "Test coverage of each motif after the refit, sorted by decreasing average",
            "over the eight adapted years. Motif coverages overlap, so they do not add",
            "up to the dictionary coverage.",
            "",
            *coverage_by_motif_table(motif_cov[arm], strips[arm]),
            "",
        ]

    for arm, hurt, helped, steps, step_mean, chain in findings:
        dicts = arms[arm]["dicts"]
        _, _, sub, change = changes_for(dicts, ids)
        total = {mid: float(change[ids.index(mid)].sum()) for mid in ids}
        order = sorted(ids, key=lambda m: -total[m])
        L += [
            f"## Motif change, {arm}-hour arm",
            "",
            "![motif change heatmap](plots/arm"
            + str(arm)
            + "_motif_change_heatmap.png)",
            "",
            *change_table(ids, dicts, steps, change, order),
            "",
            "Mean change per step: "
            + ", ".join(f"{a}→{b} {step_mean[c]:.3f}" for c, (a, b) in enumerate(steps))
            + ".",
            "",
            "### Component subspace",
            "",
            "Mean squared cosine of principal angles between the two years' component subspaces",
            "(1 = same subspace).",
            "",
            *subspace_table(ids, steps, sub, order),
            "",
            "### Largest single steps",
            "",
            "| change | motif | step |",
            "| ---: | ---: | --- |",
        ]
        biggest = sorted(
            ((change[r, c], ids[r], steps[c]) for r in range(len(ids)) for c in range(len(steps))),
            reverse=True,
        )[:8]
        L += [f"| {v:.3f} | {mid} | {a}→{b} |" for v, mid, (a, b) in biggest]
        L.append("")

    L += [
        "## Templates across years",
        "",
        "Mean templates of every motif, sorted by decreasing average test coverage",
        "after the refit. Jet colormap, each panel scaled to its own full range,",
        "log frequency axis with ticks at 50, 500 and 5000 Hz. 2023 is dict2023.",
        "",
        "Motif 54 keeps a tone near 200 Hz in most years. Motifs 46, 52 and 153 often",
        "replace the dict2023 shape with a low-frequency band after the refit.",
        "Motif 53 stays close to a short call near 150 Hz from 2019 onward.",
        "",
        "### 20-hour arm",
        "",
    ]
    for mid in strips[20]:
        avg = motif_cov[20][mid]["average"]
        L += [
            f"Motif {mid} (width {arms[20]['dicts'][2023][mid].width}), "
            f"average test coverage {avg:.4f}.",
            "",
            f"![motif {mid} arm 20](plots/arm20_motif_{mid:03d}_years.png)",
            "",
        ]
    L += ["### 10-hour arm", ""]
    for mid in strips[10]:
        avg = motif_cov[10][mid]["average"]
        L += [
            f"Motif {mid} (width {arms[10]['dicts'][2023][mid].width}), "
            f"average test coverage {avg:.4f}.",
            "",
            f"![motif {mid} arm 10](plots/arm10_motif_{mid:03d}_years.png)",
            "",
        ]

    L += [
        "## Sources",
        "",
        "- Experiment script: [`experiment.py`](experiment.py)",
        "- 20-hour chain: [`arm20/chain.json`](arm20/chain.json), atoms in `arm20/atoms/<year>/`",
        "- 10-hour chain: [`arm10/chain.json`](arm10/chain.json), atoms in `arm10/atoms/<year>/`",
        "- Sampled hours: `blocks/arm{20,10}_<year>.json`",
        "- 2023 reference dictionary: `analysis/dictionaries/dict2023/`",
        "- Earlier 0.2-threshold report: [`../year_chain_report/REPORT.md`](../year_chain_report/REPORT.md)",
        "",
        "Generated by `build_report.py`. Raw change values are in `changes.json`.",
        "",
    ]
    (HERE / "REPORT.md").write_text("\n".join(L))
    (HERE / "changes.json").write_text(json.dumps(payload, indent=2) + "\n")
    print(f"wrote {HERE / 'REPORT.md'}")
    for arm, hurt, helped, steps, step_mean, chain in findings:
        print(f"arm {arm} hurt {hurt} helped {helped}")
        print("  " + ", ".join(f"{a}->{b} {step_mean[c]:.3f}" for c, (a, b) in enumerate(steps)))
        print("  strips", strips[arm])


if __name__ == "__main__":
    main()
