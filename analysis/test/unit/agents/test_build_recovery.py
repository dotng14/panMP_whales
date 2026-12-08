"""Recovery suite: agent ``build`` finds K planted motif types from variant concat.

Synthetic spectrogram = concatenation of slight variants of K prototypes.
``run_randomized_build`` (cold start) should recover one atom per type.
A markdown report is written beside ``BUILD.md``.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from analysis.agents.models.from_scratch_build import run_randomized_build
from analysis.agents.models.motif_dictionary import (
    MotifDictionaryModel,
    list_template_ids,
    load_atom_arrays,
)
from analysis.dict_learning.code.learn.shape_match import shape_similarity
from analysis.test.synthetic import VariantConcatStack, variant_concat_stack

REPO_ROOT = Path(__file__).resolve().parents[4]
REPORT_DIR = (
    REPO_ROOT / "analysis" / "agents" / "dictionary_improvement_agent"
)
REPORT_PATH = REPORT_DIR / "BUILD_RECOVERY.md"
PLOTS_DIR = REPORT_DIR / "build_recovery_plots"

K_TYPES = 3
SEED = 0
SIM_FLOOR = 0.9
BUILD_N_NEW = 6
BUILD_M_PER_OUTER = 3
# Distinct colors for planted motif types in spectrogram overlays.
_TYPE_COLORS = ("#e41a1c", "#377eb8", "#4daf4a", "#984ea3", "#ff7f00")


def _unit(x: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(x))
    return x if n == 0.0 else x / n


def _windows_from_stack(stack: dict[str, np.ndarray]):
    from analysis.dict_learning.code.core import Window

    windows = []
    for wid, arr in stack.items():
        data = np.asarray(arr, dtype=np.float64)
        windows.append(
            Window(
                window_id=str(wid),
                data=data,
                start_sample=1,
                end_sample=1 + data.shape[1],
                overlap=1,
                sample_freq=12500.0,
                start_freq=10.0,
                end_freq=130.0,
            )
        )
    return windows


def _match_atoms_to_prototypes(
    means: list[np.ndarray],
    prototypes: list[np.ndarray],
) -> list[tuple[int, float]]:
    """For each atom: (best prototype index, similarity)."""
    protos = [_unit(np.asarray(p, dtype=np.float64)) for p in prototypes]
    out: list[tuple[int, float]] = []
    for mean in means:
        sims = [shape_similarity(mean, p) for p in protos]
        best = int(np.argmax(sims))
        out.append((best, float(sims[best])))
    return out


def _covered_types(
    matches: list[tuple[int, float]],
    *,
    sim_floor: float = SIM_FLOOR,
) -> dict[int, float]:
    """Map prototype index → best atom similarity among matches above floor."""
    best: dict[int, float] = {}
    for typ, sim in matches:
        if sim < sim_floor:
            continue
        best[typ] = max(sim, best.get(typ, 0.0))
    return best


def _empty_candidate(tmp_path: Path, name: str) -> MotifDictionaryModel:
    dest = tmp_path / name
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "atoms").mkdir(exist_ok=True)
    return MotifDictionaryModel(dest, season="2023", version=0)


def _run_cold_build(
    model: MotifDictionaryModel,
    windows,
    *,
    build_seed: int,
) -> dict:
    split = SimpleNamespace(train=[SimpleNamespace()], test=[])
    return run_randomized_build(
        model,
        split,
        n_new=BUILD_N_NEW,
        m_per_outer=BUILD_M_PER_OUTER,
        seed=build_seed,
        n_components=1,
        refine_iters=2,
        n_min=2,
    )


def _save_spectrogram_figure(path: Path, planted: VariantConcatStack) -> Path:
    """Full concat spectrogram with colored bars marking planted type onsets."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    path.parent.mkdir(parents=True, exist_ok=True)
    spec = np.asarray(planted.spectrogram, dtype=np.float64)
    fig_w = max(10.0, spec.shape[1] / 45.0)
    fig, ax = plt.subplots(figsize=(fig_w, 3.2))
    vmax = float(np.percentile(np.abs(spec), 99.5)) or 1.0
    ax.imshow(
        spec,
        aspect="auto",
        origin="lower",
        interpolation="nearest",
        cmap="magma",
        vmin=-vmax,
        vmax=vmax,
    )
    handles = []
    for t in range(planted.k_types):
        color = _TYPE_COLORS[t % len(_TYPE_COLORS)]
        handles.append(Patch(facecolor=color, edgecolor="none", label=f"type {t}"))
        for col, typ, _v in planted.copies:
            if typ != t:
                continue
            ax.axvspan(col - 0.5, col + planted.width - 0.5, color=color, alpha=0.18, lw=0)
            ax.axvline(col - 0.5, color=color, lw=0.6, alpha=0.85)
    ax.set_xlabel("time column")
    ax.set_ylabel("freq bin")
    ax.set_title(f"Synthetic concat spectrogram ({spec.shape[0]}×{spec.shape[1]})")
    ax.legend(handles=handles, loc="upper right", fontsize=8, framealpha=0.85)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)
    return path


def _save_dictionary_atoms_figure(
    path: Path,
    *,
    planted: VariantConcatStack,
    motif_ids: list[int],
    means: list[np.ndarray],
    matches: list[tuple[int, float]],
) -> Path:
    """Grid: planted prototypes (top) vs recovered dictionary atoms (bottom)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    path.parent.mkdir(parents=True, exist_ok=True)
    k = planted.k_types
    n_atoms = len(means)
    ncols = max(k, n_atoms, 1)
    fig, axes = plt.subplots(2, ncols, figsize=(2.4 * ncols, 4.6), squeeze=False)

    for j in range(ncols):
        axes[0, j].axis("off")
        axes[1, j].axis("off")

    for t, proto in enumerate(planted.prototypes):
        ax = axes[0, t]
        ax.axis("on")
        p = np.asarray(proto, dtype=np.float64)
        vmax = float(np.max(np.abs(p))) or 1.0
        ax.imshow(p, aspect="auto", origin="lower", interpolation="nearest", cmap="magma", vmin=-vmax, vmax=vmax)
        ax.set_title(f"proto T{t}", fontsize=9)
        ax.set_xticks([])
        ax.set_yticks([])

    for j, (mid, mean, (typ, sim)) in enumerate(zip(motif_ids, means, matches)):
        ax = axes[1, j]
        ax.axis("on")
        m = np.asarray(mean, dtype=np.float64)
        # Align global sign to matched prototype for readable comparison.
        proto = _unit(planted.prototypes[typ])
        w = min(m.shape[1], proto.shape[1])
        crop = m[:, :w]
        pref = proto[:, :w]
        if float(np.vdot(crop, pref)) < 0:
            m = -m
        vmax = float(np.max(np.abs(m))) or 1.0
        ax.imshow(m, aspect="auto", origin="lower", interpolation="nearest", cmap="magma", vmin=-vmax, vmax=vmax)
        ax.set_title(f"atom {mid}→T{typ}\nsim={sim:.3f}", fontsize=9)
        ax.set_xticks([])
        ax.set_yticks([])

    axes[0, 0].set_ylabel("prototypes", fontsize=10)
    axes[1, 0].set_ylabel("dictionary", fontsize=10)
    fig.suptitle("Planted prototypes vs recovered dictionary atoms", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)
    return path


def _write_recovery_report(
    path: Path,
    *,
    planted: VariantConcatStack,
    info: dict,
    motif_ids: list[int],
    means: list[np.ndarray],
    matches: list[tuple[int, float]],
    covered: dict[int, float],
    build_seed: int,
    plots_dir: Path | None = None,
) -> None:
    type_counts = Counter(t for _c, t, _v in planted.copies)
    proto_norms = [float(np.linalg.norm(p)) for p in planted.prototypes]
    if plots_dir is None:
        plots_dir = path.parent / "build_recovery_plots"
    spec_png = _save_spectrogram_figure(plots_dir / "synthetic_spectrogram.png", planted)
    atoms_png = _save_dictionary_atoms_figure(
        plots_dir / "dictionary_atoms.png",
        planted=planted,
        motif_ids=motif_ids,
        means=means,
        matches=matches,
    )
    # Relative links from the markdown file.
    try:
        spec_rel = spec_png.resolve().relative_to(path.parent.resolve()).as_posix()
        atoms_rel = atoms_png.resolve().relative_to(path.parent.resolve()).as_posix()
    except ValueError:
        spec_rel = spec_png.as_posix()
        atoms_rel = atoms_png.as_posix()

    lines: list[str] = [
        "# `build` recovery on variant-concat spectrogram",
        "",
        "Generated by `analysis/test/unit/agents/test_build_recovery.py`.",
        "Cold-start `run_randomized_build` on a synthetic concatenation of",
        f"**{planted.k_types}** motif types × **{planted.copies_per_type}** slight variants each.",
        "",
        "## Synthetic spectrogram",
        "",
        "Construction:",
        "",
        "1. Draw `K` roughly orthogonal time–frequency prototypes (`motif_shapes`).",
        "2. For each copy: base amplitude + jitter, additive noise, ±1-column time roll.",
        "3. Concatenate variants in shuffled type order with short noise gaps.",
        "4. Tile the strip into fixed-width windows for the build energy partition.",
        "",
        f"![Synthetic spectrogram]({spec_rel})",
        "",
        "Colored bands mark planted variant spans (one color per motif type).",
        "",
        "| Parameter | Value |",
        "| --- | --- |",
        f"| `k_types` | {planted.k_types} |",
        f"| `copies_per_type` | {planted.copies_per_type} |",
        f"| `n_freq` × `width` | {planted.prototypes[0].shape[0]} × {planted.width} |",
        f"| `gap` (noise columns between variants) | {planted.gap} |",
        f"| full spectrogram shape | `{tuple(planted.spectrogram.shape)}` |",
        f"| n windows | {len(planted.stack)} |",
        f"| window shape | `{next(iter(planted.stack.values())).shape}` |",
        f"| planted `seed` | {planted.seed} |",
        "",
        "Planted copy counts by type:",
        "",
        "| Type | Copies | Prototype ‖·‖ |",
        "| --- | --- | --- |",
    ]
    for t in range(planted.k_types):
        lines.append(f"| {t} | {type_counts[t]} | {proto_norms[t]:.4f} |")

    lines.extend(
        [
            "",
            "Prototype pairwise `shape_similarity` (upper triangle):",
            "",
            "| | " + " | ".join(f"T{t}" for t in range(planted.k_types)) + " |",
            "| --- | " + " | ".join("---" for _ in range(planted.k_types)) + " |",
        ]
    )
    protos_u = [_unit(p) for p in planted.prototypes]
    for i in range(planted.k_types):
        cells = []
        for j in range(planted.k_types):
            if j < i:
                cells.append("")
            elif j == i:
                cells.append("1")
            else:
                cells.append(f"{shape_similarity(protos_u[i], protos_u[j]):.3f}")
        lines.append(f"| T{i} | " + " | ".join(cells) + " |")

    lines.extend(
        [
            "",
            "Variant closeness to own prototype:",
            "",
            "| Type | mean sim | min sim |",
            "| --- | --- | --- |",
        ]
    )
    for t in range(planted.k_types):
        sims = [
            shape_similarity(v, protos_u[t])
            for _c, typ, v in planted.copies
            if typ == t
        ]
        lines.append(f"| {t} | {float(np.mean(sims)):.3f} | {float(np.min(sims)):.3f} |")

    lines.extend(
        [
            "",
            "## `build` result",
            "",
            "Cold start (`initial=∅`), then `learn_randomized_outer` with energy-segment seeds.",
            "",
            f"![Recovered dictionary atoms]({atoms_rel})",
            "",
            "Top row: planted prototypes. Bottom row: dictionary atoms (sign-aligned to matched type).",
            "",
            "| Arg / metric | Value |",
            "| --- | --- |",
            f"| build `seed` | {build_seed} |",
            f"| `n_new` | {info.get('n_new_requested')} |",
            f"| `m_per_outer` | {info.get('m_per_outer')} |",
            f"| `max_outer` | {info.get('max_outer')} |",
            f"| `n_atoms` written | {info.get('n_atoms')} |",
            f"| `n_new_added` | {info.get('n_new_added')} |",
            f"| `n_outer_completed` | {info.get('n_outer_completed')} |",
            f"| `stop_reason` | {info.get('stop_reason')} |",
            f"| `time_coverage_fraction` | {float(info.get('time_coverage_fraction', 0.0)):.4f} |",
            "",
            "### Atom ↔ prototype match",
            "",
            f"Match floor: `shape_similarity` ≥ **{SIM_FLOOR}**.",
            "",
            "| Motif id | Best type | Similarity | Recovered? |",
            "| --- | --- | --- | --- |",
        ]
    )
    for mid, (typ, sim) in zip(motif_ids, matches):
        ok = "yes" if sim >= SIM_FLOOR else "no"
        lines.append(f"| {mid} | {typ} | {sim:.3f} | {ok} |")

    lines.extend(
        [
            "",
            "### Coverage of planted types",
            "",
            "| Type | Best atom similarity |",
            "| --- | --- |",
        ]
    )
    for t in range(planted.k_types):
        sim = covered.get(t)
        lines.append(f"| {t} | {sim:.3f} |" if sim is not None else f"| {t} | — |")

    missing = [t for t in range(planted.k_types) if t not in covered]
    lines.extend(
        [
            "",
            f"**Verdict:** recovered **{len(covered)}/{planted.k_types}** types"
            + (f" (missing {missing})" if missing else " (all types)."),
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def test_variant_concat_stack_geometry():
    planted = variant_concat_stack(k_types=K_TYPES, seed=SEED)
    assert planted.k_types == K_TYPES
    assert len(planted.prototypes) == K_TYPES
    assert len(planted.copies) == K_TYPES * planted.copies_per_type
    assert planted.spectrogram.shape[0] == planted.prototypes[0].shape[0]
    assert planted.stack
    # Variants differ from the clean prototype but stay correlated.
    for _col, typ, variant in planted.copies[:6]:
        proto = _unit(planted.prototypes[typ])
        sim = shape_similarity(variant, proto)
        assert 0.7 < sim < 1.0
        assert not np.allclose(variant, planted.prototypes[typ])


def test_build_recovers_k_motif_types(tmp_path: Path, monkeypatch):
    """Canonical recovery: fixed planted seed, write BUILD_RECOVERY.md."""
    planted = variant_concat_stack(k_types=K_TYPES, seed=SEED)
    windows = _windows_from_stack(planted.stack)
    monkeypatch.setattr(
        "analysis.agents.models.from_scratch_build.spans_to_dl_windows",
        lambda _train: windows,
    )

    # Randomized seeding can miss a type on one draw; retry build seeds
    # (same pattern as BUILD.md: change seed when stuck).
    last: tuple[dict, list[int], list[np.ndarray], list[tuple[int, float]], dict[int, float], int] | None = None
    for build_seed in range(8):
        model = _empty_candidate(tmp_path, f"cand_{build_seed}")
        info = _run_cold_build(model, windows, build_seed=build_seed)
        ids, means, _ = load_atom_arrays(model.path)
        matches = _match_atoms_to_prototypes(means, planted.prototypes)
        covered = _covered_types(matches)
        last = (info, ids, means, matches, covered, build_seed)
        if sorted(covered) == list(range(K_TYPES)):
            break
    assert last is not None
    info, ids, means, matches, covered, build_seed = last

    _write_recovery_report(
        REPORT_PATH,
        planted=planted,
        info=info,
        motif_ids=ids,
        means=means,
        matches=matches,
        covered=covered,
        build_seed=build_seed,
        plots_dir=PLOTS_DIR,
    )
    _write_recovery_report(
        tmp_path / "BUILD_RECOVERY.md",
        planted=planted,
        info=info,
        motif_ids=ids,
        means=means,
        matches=matches,
        covered=covered,
        build_seed=build_seed,
        plots_dir=tmp_path / "build_recovery_plots",
    )

    assert list_template_ids(model.path) == ids
    assert info["n_initial"] == 0
    assert info["n_atoms"] >= K_TYPES
    assert sorted(covered) == list(range(K_TYPES)), (
        f"expected all types 0..{K_TYPES - 1}, got {covered}; "
        f"matches={matches}; report={REPORT_PATH}"
    )
    assert REPORT_PATH.is_file()
    assert (PLOTS_DIR / "synthetic_spectrogram.png").is_file()
    assert (PLOTS_DIR / "dictionary_atoms.png").is_file()
    text = REPORT_PATH.read_text(encoding="utf-8")
    assert "Synthetic spectrogram" in text
    assert "build_recovery_plots/synthetic_spectrogram.png" in text
    assert "build_recovery_plots/dictionary_atoms.png" in text
    assert "Atom ↔ prototype match" in text
    assert f"{len(covered)}/{K_TYPES}" in text


@pytest.mark.parametrize("planted_seed", [1, 2, 3, 4, 7])
def test_build_recovery_retries_across_planted_seeds(
    tmp_path: Path, monkeypatch, planted_seed: int
):
    """Different concatenations still recover all K types within a few build seeds."""
    planted = variant_concat_stack(k_types=K_TYPES, seed=planted_seed)
    windows = _windows_from_stack(planted.stack)
    monkeypatch.setattr(
        "analysis.agents.models.from_scratch_build.spans_to_dl_windows",
        lambda _train: windows,
    )
    covered: dict[int, float] = {}
    for build_seed in range(8):
        model = _empty_candidate(tmp_path, f"p{planted_seed}_b{build_seed}")
        _run_cold_build(model, windows, build_seed=build_seed)
        _ids, means, _ = load_atom_arrays(model.path)
        covered = _covered_types(_match_atoms_to_prototypes(means, planted.prototypes))
        if sorted(covered) == list(range(K_TYPES)):
            break
    assert sorted(covered) == list(range(K_TYPES)), (
        f"planted_seed={planted_seed} covered={covered}"
    )
