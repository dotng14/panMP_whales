#!/usr/bin/env python3
"""Compare dict2022 learned atoms with dict2023's (warm-start lineage, template drift, usage).

Writes ``DICT2022_VS_DICT2023.md`` and ``compare_2022_2023/*.png`` next to this file.
"""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))

from analysis.dictionary_learning_limited_overlap.scan.year import load_dictionary  # noqa: E402

D23 = HERE / "dict2023"
D22 = HERE / "dict2022"
RUN22 = HERE.parent / "agents/dictionary_improvement_agent/results/dict2022_refine"
OUT_MD = HERE / "DICT2022_VS_DICT2023.md"
PLOTS = HERE / "compare_2022_2023"
FIRST_WARM_ID = 41
HOP_SEC = 0.12288
FIRST_BIN = 2
HZ_PER_BIN = 12500 / 2048


def learned(motifs):
    return [m for m in motifs if not m.is_length_stats]


def mean_of(m) -> np.ndarray:
    return m.mean if m.mean is not None else m.basis[0]


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.sum(a * b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def best_shift_cosine(a: np.ndarray, b: np.ndarray) -> tuple[float, int]:
    """Max over time shifts of <a, b shifted> / (|a||b|) (zero outside the overlap)."""
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    wa, wb = a.shape[1], b.shape[1]
    best, best_s = -1.0, 0
    for s in range(-(wb - 1), wa):
        lo_a, hi_a = max(0, s), min(wa, s + wb)
        if hi_a <= lo_a:
            continue
        v = float(np.sum(a[:, lo_a:hi_a] * b[:, lo_a - s : hi_a - s]) / (na * nb))
        if v > best:
            best, best_s = v, s
    return best, best_s


def subspace_overlap(a, b) -> float:
    """Mean squared cosine of principal angles between two component subspaces (same width)."""
    qa, _ = np.linalg.qr(a.basis.reshape(a.basis.shape[0], -1).T)
    qb, _ = np.linalg.qr(b.basis.reshape(b.basis.shape[0], -1).T)
    s = np.linalg.svd(qa.T @ qb, compute_uv=False)
    return float(np.sum(s**2) / min(qa.shape[1], qb.shape[1]))


def pruned_by_pass() -> dict[int, int]:
    out: dict[int, int] = {}
    for line in (RUN22 / "run.log").read_text().splitlines():
        m = re.match(r"\s*pass (\{.*\})\s*$", line)
        if not m:
            continue
        rec = ast.literal_eval(m.group(1))
        for mid in rec.get("pruned_motif_ids", []):
            out[int(mid)] = int(rec["outer"])
    return out


def score_rows(path: Path) -> dict[str, dict]:
    d = json.loads(path.read_text())
    out = {}
    for split in ("train", "test"):
        tot = d[split]["n_bins_total"]
        out[split] = {
            int(r["motif_id"]): {**r, "coverage": r["n_placements"] * r["width"] / tot}
            for r in d[split]["per_motif"]
        }
    return out


def year_rows(path: Path) -> dict[int, dict] | None:
    agg_p = path / "aggregate.json"
    if not agg_p.is_file():
        return None
    agg = json.loads(agg_p.read_text())
    if agg.get("n_blocks_missing", 1):
        return None
    return {int(r["motif_id"]): r for r in agg["per_atom"]}


def f3(x):
    return "—" if x is None else f"{x:.3f}"


def plot_pairs(pairs, path: Path, title: str) -> None:
    """Rows of (label, motif-or-None) pairs; each mean template scaled to its own full range."""
    n = len(pairs)
    top = 0
    for pair in pairs:
        for _lab, m in pair:
            if m is not None:
                img = mean_of(m)
                lo = float(np.median(img))
                peak_rows = np.flatnonzero(img.max(axis=1) - lo > 0.25 * (img.max() - lo))
                top = max(top, int(peak_rows.max()) + 1)
    n_rows = mean_of(next(m for p in pairs for _l, m in p if m is not None)).shape[0]
    top = min(n_rows, int(top * 1.3) + 10)
    fig, axes = plt.subplots(n, 2, figsize=(7, 1.9 * n + 0.6), squeeze=False)
    for r, ((la, ma), (lb, mb)) in enumerate(pairs):
        for c, (lab, m) in enumerate(((la, ma), (lb, mb))):
            ax = axes[r, c]
            if m is None:
                ax.axis("off")
                ax.text(0.5, 0.5, lab, ha="center", va="center", fontsize=9)
                continue
            img = mean_of(m)[:top]
            ax.imshow(img, aspect="auto", origin="lower", cmap="jet",
                      vmin=float(img.min()), vmax=float(img.max()),
                      extent=(0, m.width * HOP_SEC, FIRST_BIN * HZ_PER_BIN, (FIRST_BIN + img.shape[0]) * HZ_PER_BIN))
            ax.set_title(lab, fontsize=9)
            ax.tick_params(labelsize=7)
            if c == 0:
                ax.set_ylabel("Hz", fontsize=8)
            if r == n - 1:
                ax.set_xlabel("s", fontsize=8)
    fig.suptitle(f"{title}\n(rows 0–{top - 1} of {n_rows} shown, ≤{(FIRST_BIN + top) * HZ_PER_BIN:.0f} Hz)", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 1 - 0.5 / (1.9 * n + 0.6)))
    fig.savefig(path, dpi=110)
    plt.close(fig)


def main() -> int:
    m23, _ = load_dictionary(D23)
    m22, s22 = load_dictionary(D22)
    l23, l22 = learned(m23), learned(m22)
    by22 = {m.motif_id: m for m in l22}
    pruned = pruned_by_pass()
    sc23, sc22 = score_rows(D23 / "score_df20_whitened.json"), score_rows(D22 / "score_df20_whitened.json")
    yr23 = year_rows(D23 / "scan_2023")
    PLOTS.mkdir(exist_ok=True)

    lineage = []
    for i, a in enumerate(l23):
        warm = FIRST_WARM_ID + i
        b = by22.get(warm)
        if b is not None and b.width != a.width:
            raise SystemExit(f"warm id {warm}: width {b.width} != dict2023 {a.motif_id} width {a.width}")
        lineage.append((a, warm, b))
    survivors = [(a, w, b) for a, w, b in lineage if b is not None]
    dropped = [(a, w) for a, w, b in lineage if b is None]
    warm_ids = {w for _, w, _ in lineage}
    new22 = [m for m in l22 if m.motif_id not in warm_ids]

    def u23(mid):
        tr, te = sc23["train"].get(mid, {}), sc23["test"].get(mid, {})
        return tr.get("coverage"), te.get("coverage")

    def u22(mid):
        tr, te = sc22["train"].get(mid, {}), sc22["test"].get(mid, {})
        return tr.get("coverage"), te.get("coverage")

    cov23_sum = sum(c for m in l23 for c in [u23(m.motif_id)[1]] if c)
    lines = [
        "# dict2022 vs dict2023 — learned atoms",
        "",
        "dict2022 was built by warm-starting `learn_limited_overlap` from dict2023's 17 learned atoms "
        "on 2 h train + 2 h test of 2022 SOCAL_H_73_HE (minute energy > 0.2), then letting the learner "
        "prune and add atoms. The warm-started atoms were **renumbered** "
        f"(dict2023 learned atoms in order → ids {FIRST_WARM_ID}…{FIRST_WARM_ID + len(l23) - 1}), "
        "so the same id means different atoms in the two dictionaries. Matching below is by warm-start "
        "order and is checked by width.",
        "",
        "Coverage columns are per-atom (`placements × width / bins`) on each dictionary's own eval hours: "
        "**2023** = dict2023 train/test (SOCAL_H_76, 2023-04-26), **2022** = dict2022 train/test "
        "(SOCAL_H_73_HE, Jan–Apr 2022). Template drift compares the stored atoms: `mean cos` is the "
        "cosine between mean templates, `subspace` the mean squared cosine of principal angles between "
        "the component subspaces (1 = identical).",
        "",
        "## Summary",
        "",
        "| | count |",
        "| --- | ---: |",
        f"| dict2023 learned atoms | {len(l23)} |",
        f"| survived the warm start into dict2022 | **{len(survivors)}** |",
        f"| pruned while training on 2022 | {len(dropped)} |",
        f"| new atoms learned on 2022 | {len(new22)} |",
        f"| dict2022 learned atoms | {len(l22)} |",
        "",
        "## Findings",
        "",
        "- **Survivors are frozen copies.** All 11 surviving atoms are bit-for-bit the dict2023 atoms "
        "(mean cos and subspace overlap 1.000): the learner keeps or prunes warm-started atoms but "
        "does not re-fit them. What changed is only how often they win on 2022 data.",
        "- **The dominant 2023 atom did not survive.** dict2023 45 (31 cols, 3.8 s) covered 0.38–0.45 of "
        "the 2023 eval hours and most of the 2023 year, but was pruned in the first learning pass on "
        "2022 data. 2022 coverage is "
        "instead spread over short new atoms (11–19 cols, 1.4–2.3 s: 97, 91, 157, 212, 148).",
        "- **Short survivors carry over best.** The 10–11 col survivors (dict2023 46, 52, 54 → 45, 51, 53) "
        "are used as much or more on 2022 (51 reaches 0.133 test coverage). The long ones (36–39 cols: "
        "43, 457) and the rarely used 48–51 survive only nominally (≤0.002 coverage).",
        "- **Pruned atoms partly reappear as shorter new atoms.** dict2023 42 and 184 (40 cols) have their "
        "closest dict2022 matches in new 14-col atoms 157 and 91 (best-shift mean cos 0.70, 0.74), "
        "consistent with 2022 units being shorter or less stereotyped. Best-shift cosines between "
        "non-negative whitened means are inflated (visibly different atoms still score 0.4–0.6), so only "
        "values ≳0.7 suggest a real relation.",
        "- **The new short 2022 atoms are mostly steady tones.** 97, 91, 157, 148, 212, 264 and 102 are "
        "flat, constant-frequency bands at about 300–420 Hz that last the whole atom. Their closest "
        "dict2023 atoms (41, 42, 184) are short localized upsweeps in the same band. Either 2022 song "
        "units are held longer and steadier at that pitch, or these atoms model a tonal background "
        "(e.g. instrument or vessel tones) that passes the background-novelty gate — worth checking "
        "against the audio before treating them as song units.",
        "- **New long 2022 atoms overfit.** 87, 90, 94, 98 (35–38 cols) cover 0.039 of the train hours "
        "but ≈0.002 of the test hours — about half of the train/test coverage drop (0.577 → 0.494); "
        "212, 148 and 102 lose most of the rest.",
        "",
        "## Lineage of every dict2023 atom",
        "",
        "| dict2023 id | width (s) | comps | 2023 cov train / test | fate | dict2022 id | 2022 cov train / test |",
        "| ---: | ---: | ---: | --- | --- | ---: | --- |",
    ]
    for a, warm, b in lineage:
        c23 = u23(a.motif_id)
        if b is None:
            fate = f"pruned (pass {pruned.get(warm, '?')})"
            c22s, bid = "—", "—"
        else:
            fate = "**survived**"
            c22 = u22(b.motif_id)
            c22s, bid = f"{f3(c22[0])} / {f3(c22[1])}", str(b.motif_id)
        lines.append(
            f"| {a.motif_id} | {a.width} ({a.width * HOP_SEC:.1f}) | {a.n_components} | "
            f"{f3(c23[0])} / {f3(c23[1])} | {fate} | {bid} | {c22s} |"
        )

    lines += [
        "",
        "## Survivors — how much they changed and how they are used",
        "",
        "| dict2023 → dict2022 | width | comps 23→22 | mean cos | subspace | 2023 test cov | 2022 train cov | 2022 test cov | 2022 test med. div gap |",
        "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    surv_rows = []
    for a, warm, b in survivors:
        mc = cosine(mean_of(a), mean_of(b))
        so = subspace_overlap(a, b)
        c22 = u22(b.motif_id)
        div = sc22["test"].get(b.motif_id, {}).get("median_diversity_gap")
        surv_rows.append((a, b, mc, so))
        lines.append(
            f"| {a.motif_id} → {b.motif_id} | {a.width} | {a.n_components}→{b.n_components} | {mc:.3f} | {so:.3f} | "
            f"{f3(u23(a.motif_id)[1])} | {f3(c22[0])} | {f3(c22[1])} | {f3(div)} |"
        )

    lines += [
        "",
        "## Pruned dict2023 atoms",
        "",
        "| dict2023 id | width | 2023 train cov | 2023 test cov | pruned in pass | closest dict2022 atom (best-shift mean cos) |",
        "| ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for a, warm in dropped:
        best = max(((best_shift_cosine(mean_of(a), mean_of(m))[0], m) for m in l22), key=lambda t: t[0])
        c = u23(a.motif_id)
        lines.append(
            f"| {a.motif_id} | {a.width} | {f3(c[0])} | {f3(c[1])} | {pruned.get(warm, '?')} | "
            f"{best[1].motif_id} (w {best[1].width}, {best[0]:.3f}) |"
        )

    lines += [
        "",
        "## New atoms learned on 2022",
        "",
        "| dict2022 id | width (s) | comps | 2022 train cov | 2022 test cov | test med. div gap | closest dict2023 atom (best-shift mean cos) |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    new_rows = []
    for m in sorted(new22, key=lambda m: -(u22(m.motif_id)[1] or 0)):
        best = max(((best_shift_cosine(mean_of(m), mean_of(a))[0], a) for a in l23), key=lambda t: t[0])
        c = u22(m.motif_id)
        div = sc22["test"].get(m.motif_id, {}).get("median_diversity_gap")
        new_rows.append((m, best[1], best[0]))
        lines.append(
            f"| {m.motif_id} | {m.width} ({m.width * HOP_SEC:.1f}) | {m.n_components} | {f3(c[0])} | {f3(c[1])} | "
            f"{f3(div)} | {best[1].motif_id} (w {best[1].width}, {best[0]:.3f}) |"
        )

    if yr23 is not None:
        lines += [
            "",
            "## dict2023 over all of 2023 (year scan)",
            "",
            "| dict2023 id | fate in dict2022 | year-2023 coverage | median diversity gap |",
            "| ---: | --- | ---: | ---: |",
        ]
        fate = {a.motif_id: ("survived → " + str(b.motif_id)) if b else "pruned" for a, _, b in lineage}
        for a in sorted(l23, key=lambda a: -yr23[a.motif_id]["coverage"]):
            r = yr23[a.motif_id]
            lines.append(f"| {a.motif_id} | {fate[a.motif_id]} | {r['coverage']:.4f} | {f3(r['median_diversity_gap'])} |")

    plot_pairs(
        [((f"dict2023 {a.motif_id} (w{a.width})", a), (f"dict2022 {b.motif_id}  cos {mc:.2f}", b)) for a, b, mc, _ in surv_rows],
        PLOTS / "survivors.png", "Survivors: mean template, dict2023 (left) vs dict2022 (right)",
    )
    plot_pairs(
        [((f"dict2023 {a.motif_id} (w{a.width}) pruned", a), ("", None)) for a, _ in dropped],
        PLOTS / "pruned.png", "dict2023 atoms pruned on 2022",
    )
    plot_pairs(
        [((f"dict2022 {m.motif_id} (w{m.width}) new", m), (f"closest dict2023 {a.motif_id}  cos {c:.2f}", a)) for m, a, c in new_rows],
        PLOTS / "new_2022.png", "New 2022 atoms (left) and closest dict2023 atom (right)",
    )
    lines += [
        "",
        "## Mean templates (jet, each panel scaled to its own range)",
        "",
        "![survivors](compare_2022_2023/survivors.png)",
        "",
        "![pruned](compare_2022_2023/pruned.png)",
        "",
        "![new](compare_2022_2023/new_2022.png)",
        "",
        f"Generated by `{Path(__file__).name}`.",
        "",
    ]
    OUT_MD.write_text("\n".join(lines))
    print(f"wrote {OUT_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
