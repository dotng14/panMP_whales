"""Wire agent ``build`` to randomized residual expand via ``dict_learning``.

``build`` always runs ``learn_randomized_outer(..., initial=...)``:

* Empty candidate → empty ``initial`` (cold start).
* Nonempty candidate → every current atom is kept, mean and components unchanged.
  Atoms the GPU scorer places are fixed inputs; new seeds are sampled from the
  residual after those placements are subtracted. Atoms the GPU scorer does not
  place are still written back unchanged.

Normalization (confirmed against ``dict_learning`` sources)
----------------------------------------------------------
* **Randomized seeds** (``create_dictionary``): each crop is stored as
  ``data / ‖data‖`` — unit-L2 rank-1 motifs.
* **Subspace refine** (``n_components>1``): PCA components are orthonormal.
  Agent refine/score place with ``normalize=True``, matching the
  ``norm_expanded_20`` / ``atoms_final`` pipeline.
"""

from __future__ import annotations

import sys
from typing import Any, Sequence

import numpy as np
import pandas as pd

from analysis.agents.core.data_selector import DataSplit, Span
from analysis.agents.core.tools import REPO_ROOT, ToolResult
from analysis.agents.models.motif_dictionary import (
    MotifDictionaryModel,
    _atoms_dir,
    load_atom_arrays,
    save_atom_arrays,
)
from analysis.agents.simple_agent.refine import N_COMPONENTS, N_ROWS, load_span_windows

# Match refine_2023 / live GPU score span geometry (36 × 75 s).
BUILD_SPAN_SEC = 45 * 60
BUILD_N_WINDOWS = BUILD_SPAN_SEC // 75


def _ensure_dict_learning_imports() -> tuple[Any, Any, Any, Any, Any]:
    improve = REPO_ROOT / "analysis" / "dict_HMM" / "improve_scan_dictionary"
    find_songs = REPO_ROOT / "analysis" / "dict_HMM" / "find_songs"
    for p in (improve, find_songs):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    from analysis.dict_learning.code import core as dl_core  # type: ignore
    from analysis.dict_learning.code.learn import randomized_dictionary as rd  # type: ignore
    from analysis.dict_learning.code.mp import overlap_rule  # type: ignore
    from analysis.dict_learning.code.tools import matching_pursuit  # type: ignore
    import spectro  # type: ignore

    return dl_core, rd, overlap_rule, matching_pursuit, spectro


def _hz_geometry(n_rows: int = N_ROWS) -> tuple[float, float, float]:
    """Return (start_freq_hz, end_freq_hz, sec_per_bin) for Site H whitened rows."""
    *_rest, spectro = _ensure_dict_learning_imports()
    del _rest
    hz_per_bin = float(spectro.RATE) / float(spectro.FFTL)
    start = float(spectro.FIRST_BIN) * hz_per_bin
    end = start + float(n_rows) * hz_per_bin
    sec_per_bin = float(spectro.HOP_SEC)
    return start, end, sec_per_bin


def spans_to_dl_windows(train: Sequence[Span]) -> list[Any]:
    """Whitened spectrogram tiles for train spans → ``dict_learning`` Windows."""
    dl_core, _, _, _, spectro = _ensure_dict_learning_imports()
    if not train:
        raise ValueError("train split is empty")
    rows = [s.to_dict() for s in train]
    df = pd.DataFrame(rows)
    nested = load_span_windows(
        df,
        span_sec=float(BUILD_SPAN_SEC),
        n_windows=int(BUILD_N_WINDOWS),
        n_rows=N_ROWS,
    )
    start_freq, end_freq, _ = _hz_geometry(N_ROWS)
    hop = int(spectro.STEP)
    windows: list[Any] = []
    for span_i, wins in enumerate(nested):
        for w_i, arr in enumerate(wins):
            data = np.asarray(arr, dtype=np.float64)
            if data.ndim != 2 or data.shape[0] != N_ROWS:
                raise ValueError(f"unexpected spectro shape {data.shape}")
            wid = f"span{span_i}_w{w_i}"
            start_sample = 1 + w_i * hop * data.shape[1]
            end_sample = start_sample + hop * data.shape[1] - 1
            windows.append(
                dl_core.Window(
                    window_id=wid,
                    data=data,
                    start_sample=int(start_sample),
                    end_sample=int(end_sample),
                    overlap=hop,
                    fftl=int(spectro.FFTL),
                    sample_freq=float(spectro.RATE),
                    start_freq=float(start_freq),
                    end_freq=float(end_freq),
                )
            )
    if not windows:
        raise ValueError("no spectrogram windows loaded from train spans")
    return windows


def energy_segment_partition(
    windows: Sequence[Any],
    *,
    w_min: int = 10,
    w_max: int = 20,
    stride: int = 8,
    top_k_per_window: int = 40,
) -> list[Any]:
    """Build a Segment pool from high-energy crops (no GPL detection CSV required)."""
    dl_core, _, _, _, _ = _ensure_dict_learning_imports()
    segs: list[Any] = []
    sid = 0
    for w in windows:
        data = np.asarray(w.data, dtype=np.float64)
        _f, t_len = data.shape
        scored: list[tuple[float, int, int, np.ndarray]] = []
        for width in range(int(w_min), int(w_max) + 1):
            if width > t_len:
                continue
            for t0 in range(0, t_len - width + 1, int(stride)):
                patch = data[:, t0 : t0 + width]
                e = float(np.linalg.norm(patch))
                if e > 0.0:
                    scored.append((e, t0, width, patch))
        scored.sort(key=lambda x: x[0], reverse=True)
        for e, t0, width, patch in scored[: int(top_k_per_window)]:
            segs.append(
                dl_core.Segment(
                    segment_id=f"{w.window_id}_s{sid}",
                    data=np.asarray(patch, dtype=np.float64),
                    window_id=str(w.window_id),
                    t_start=int(t0),
                    t_end=int(t0 + width),
                    global_start_sample=int(w.start_sample) + int(t0) * int(w.overlap),
                    global_end_sample=int(w.start_sample) + int(t0 + width) * int(w.overlap),
                    detection_index=sid,
                )
            )
            sid += 1
    return segs


def _pad_components(basis: np.ndarray, n_components: int = N_COMPONENTS) -> np.ndarray:
    """Ensure ``(k, F, W)`` with orthonormal rows, padded/truncated to ``n_components``."""
    b = np.asarray(basis, dtype=np.float64)
    if b.ndim == 2:
        b = b[None, ...]
    k, f, w = b.shape
    flat = b.reshape(k, -1)
    if k < n_components:
        extra = np.random.default_rng(0).standard_normal((n_components - k, f * w))
        flat = np.concatenate([flat, extra], axis=0)
    elif k > n_components:
        flat = flat[:n_components]
    q, _ = np.linalg.qr(flat.T, mode="reduced")
    return q.T.reshape(n_components, f, w)


def _as_component_stack(mean: np.ndarray, comp: np.ndarray | None) -> np.ndarray:
    """Return ``(k, F, W)`` components for the GPU scorer."""
    data = np.asarray(mean if comp is None else comp, dtype=np.float64)
    if data.ndim == 2:
        return data[np.newaxis, ...]
    if data.ndim == 3:
        return data
    raise ValueError(f"atom array must be (F, W) or (k, F, W), got {data.shape}")


def _new_atom_arrays(template: Any, *, n_components: int) -> tuple[np.ndarray, np.ndarray]:
    """Mean and components for an atom the builder just added.

    The mean is the unit-L2 first component. Existing atoms do not go through
    this path.
    """
    basis = _pad_components(np.asarray(template.basis, dtype=np.float64), n_components=n_components)
    mean = basis[0].copy()
    nrm = float(np.linalg.norm(mean))
    if nrm > 0:
        mean = mean / nrm
    return mean, basis


def _alloc_ids(n: int, reserved: set[int]) -> list[int]:
    out: list[int] = []
    nxt = (max(reserved) + 1) if reserved else 0
    while len(out) < n:
        if nxt not in reserved:
            out.append(nxt)
        nxt += 1
    return out


def _gpu_matchings(
    ids: Sequence[int],
    means: Sequence[np.ndarray],
    comps: Sequence[np.ndarray | None],
    windows: Sequence[Any],
) -> list[Any]:
    """Placements the GPU score keeps, as ``dict_learning`` matchings.

    Same gate as ``score_dictionary``: unit-normalized patches, mean plus
    components, unexplained fraction at most ``TAU``, winner−runner-up at least
    ``GAP``, explained energy at least ``EPS`` times the window's first hit.
    """
    if not ids or not windows:
        return []
    dl_core, _, _, _, _ = _ensure_dict_learning_imports()
    from analysis.agents.simple_agent.refine import GAP, TAU, _ensure_imports

    place, r23, _spectro = _ensure_imports()
    gpu_comps = [_as_component_stack(mean, comp) for mean, comp in zip(means, comps)]
    gpu_means = [np.asarray(mean, dtype=np.float64) for mean in means]
    gpu_dict = r23.build_gpu_dict([int(i) for i in ids], gpu_means, gpu_comps)
    gap = float(getattr(place, "GAP", GAP))
    # Multi-GPU place_chunk: GAP pre-mask + C greedy when accel is available.
    arrays = [np.asarray(w.data, dtype=np.float64) for w in windows]
    kept = place.place_chunk(arrays, gpu_dict, normalize=True, gap=gap)
    id_to_idx = {int(mid): i for i, mid in enumerate(ids)}
    matchings: list[Any] = []
    for w_idx, motif_id, start, _unexp in kept:
        motif = id_to_idx.get(int(motif_id))
        if motif is None:
            continue
        k = int(gpu_comps[motif].shape[0])
        matchings.append(
            dl_core.Matching(
                template_id=int(motif_id),
                window_id=str(windows[w_idx].window_id),
                t_start=int(start),
                coeffs=np.ones(k, dtype=np.float64),
            )
        )
    return matchings


def write_dictionary_to_candidate(
    model: MotifDictionaryModel,
    dictionary: Any,
    *,
    n_components: int = N_COMPONENTS,
    motif_ids: list[int] | None = None,
) -> dict[str, Any]:
    """Write ``dict_learning`` Templates into the candidate motif layout.

    If ``motif_ids`` is provided it must match ``len(dictionary)`` and is used
    as the on-disk motif id sequence (otherwise ``template_id`` values are used).
    """
    templates = list(dictionary)
    if motif_ids is not None and len(motif_ids) != len(templates):
        raise ValueError(
            f"motif_ids length {len(motif_ids)} != dictionary size {len(templates)}"
        )
    ids: list[int] = []
    means: list[np.ndarray] = []
    comps: list[np.ndarray] = []
    for i, tmpl in enumerate(templates):
        tid = int(motif_ids[i]) if motif_ids is not None else int(tmpl.template_id)
        mean, basis = _new_atom_arrays(tmpl, n_components=n_components)
        ids.append(tid)
        means.append(mean)
        comps.append(basis)
    if not ids:
        raise ValueError("build produced zero atoms")
    nested = (_atoms_dir(model.path).name == "atoms")
    save_atom_arrays(model.path, ids, means, comps, nested_atoms=nested)
    cache = model.path / "agent_metrics.json"
    if cache.is_file():
        cache.unlink()
    model.write_meta(
        last_build={
            "n_atoms": len(ids),
            "n_components": n_components,
            "normalized": True,
            "motif_ids": ids,
        }
    )
    return {"n_atoms": len(ids), "motif_ids": ids, "n_components": n_components}


def candidate_to_initial(
    model: MotifDictionaryModel,
    windows: Sequence[Any],
) -> tuple[Any, list[Any], list[int]]:
    """Convert candidate atoms → ``(Dictionary, matchings, original_motif_ids)``.

    Empty candidate yields an empty dictionary (cold start). Every stored atom
    is returned, including atoms the GPU scorer does not place. Matchings are
    that scorer's accepted placements (unit-norm patch, mean plus components).

    ``learn_randomized_outer`` drops atoms that have no matchings, so
    ``run_randomized_build`` passes only the placed subset as ``initial`` and
    writes every original atom back unchanged.
    """
    dl_core, _, _, _matching_pursuit, _ = _ensure_dict_learning_imports()
    ids, means, comps = load_atom_arrays(model.path)
    if not ids:
        return dl_core.Dictionary(), [], []

    dictionary = dl_core.Dictionary()
    for mid, mean, comp in zip(ids, means, comps):
        data = np.asarray(mean if comp is None else comp, dtype=np.float64)
        if data.ndim not in (2, 3):
            raise ValueError(f"motif {mid}: unexpected template shape {data.shape}")
        dictionary.add(
            dl_core.Template(
                template_id=int(mid),
                data=data,
                source_segment_id=f"candidate:{int(mid)}",
            )
        )
    matchings = _gpu_matchings(ids, means, comps, windows)
    return dictionary, matchings, [int(i) for i in ids]


def _is_new_template(template: Any) -> bool:
    """True for atoms the outer loop created, false for warm-start atoms."""
    source = str(getattr(template, "source_segment_id", "") or "")
    return not source.startswith("candidate:")


def _save_expanded_candidate(
    model: MotifDictionaryModel,
    *,
    original_ids: list[int],
    original_means: list[np.ndarray],
    original_comps: list[np.ndarray | None],
    new_templates: list[Any],
    n_components: int,
) -> dict[str, Any]:
    """Write original atoms unchanged, then atoms the builder added."""
    ids = [int(i) for i in original_ids]
    means: list[np.ndarray] = [np.array(m, dtype=np.float64, copy=True) for m in original_means]
    comps: list[np.ndarray | None] = [
        None if c is None else np.array(c, dtype=np.float64, copy=True) for c in original_comps
    ]
    reserved = set(ids)
    # Keep length-stats id band (motif_id == width) clear for frozen stats atoms.
    reserved.update(range(1, 41))
    for tid, tmpl in zip(_alloc_ids(len(new_templates), reserved), new_templates):
        mean, basis = _new_atom_arrays(tmpl, n_components=n_components)
        ids.append(int(tid))
        means.append(mean)
        comps.append(basis)
    if not ids:
        raise ValueError("build produced zero atoms")
    nested = _atoms_dir(model.path).name == "atoms"
    save_atom_arrays(model.path, ids, means, comps, nested_atoms=nested)
    cache = model.path / "agent_metrics.json"
    if cache.is_file():
        cache.unlink()
    model.write_meta(
        last_build={
            "n_atoms": len(ids),
            "n_components": n_components,
            "normalized": True,
            "motif_ids": ids,
        }
    )
    return {"n_atoms": len(ids), "motif_ids": ids, "n_components": n_components}


def _remap_result_ids(
    result_dictionary: Any,
    *,
    original_ids: list[int],
) -> tuple[Any, list[int]]:
    """Map outer-loop templates back to original motif ids + new sequential ids."""
    dl_core, _, _, _, _ = _ensure_dict_learning_imports()
    templates = list(result_dictionary)
    n0 = len(original_ids)
    if len(templates) < n0:
        raise RuntimeError(
            f"build result has {len(templates)} atoms but expected ≥ {n0} kept initial"
        )
    next_id = (max(original_ids) + 1) if original_ids else 0
    out_ids: list[int] = []
    out = dl_core.Dictionary()
    for i, tmpl in enumerate(templates):
        if i < n0:
            tid = int(original_ids[i])
        else:
            tid = next_id
            next_id += 1
        out_ids.append(tid)
        out.add(
            dl_core.Template(
                template_id=tid,
                data=np.asarray(tmpl.data, dtype=np.float64).copy(),
                source_segment_id=tmpl.source_segment_id,
                variances=(
                    None
                    if tmpl.variances is None
                    else np.asarray(tmpl.variances).copy()
                ),
            )
        )
    return out, out_ids


def ensure_length_stats_atoms(
    model: MotifDictionaryModel,
    windows: Sequence[Any],
    *,
    w_min: int = 10,
    w_max: int = 20,
    n_components: int = N_COMPONENTS,
    n_min: int = 5,
) -> list[int]:
    """Add frozen sliding-window background atoms (``motif_id == W``) if missing.

    Fits one ``w_max`` model and truncates to each width. Returns the motif ids
    that are length-stats / background after the call.
    """
    from analysis.dictionary_learning_limited_overlap.learn import build_length_stats_motifs

    stats = build_length_stats_motifs(
        windows,
        w_min=w_min,
        w_max=w_max,
        n_components=n_components,
        n_min=n_min,
        normalize_patches=True,
    )
    stats_ids = [int(m.motif_id) for m in stats]
    if not stats_ids:
        return []

    ids, means, comps = load_atom_arrays(model.path)
    have = {int(i) for i in ids}
    added = False
    for motif in stats:
        mid = int(motif.motif_id)
        if mid in have:
            continue
        mean = np.asarray(
            motif.mean if motif.mean is not None else motif.basis[0], dtype=np.float64
        )
        basis = _pad_components(motif.basis, n_components=n_components)
        ids.append(mid)
        means.append(mean)
        comps.append(basis)
        have.add(mid)
        added = True
    if added:
        # Keep stable order: length-stats ids ascending, then others ascending.
        order = sorted(range(len(ids)), key=lambda i: (0 if int(ids[i]) in set(stats_ids) else 1, int(ids[i])))
        ids = [ids[i] for i in order]
        means = [means[i] for i in order]
        comps = [comps[i] for i in order]
        nested = _atoms_dir(model.path).name == "atoms"
        save_atom_arrays(model.path, ids, means, comps, nested_atoms=nested)
        cache = model.path / "agent_metrics.json"
        if cache.is_file():
            cache.unlink()
        model.write_meta(
            length_stats_ids=stats_ids,
            last_build={
                "n_atoms": len(ids),
                "n_components": n_components,
                "normalized": True,
                "motif_ids": [int(i) for i in ids],
                "length_stats_ids": stats_ids,
            },
        )
    return stats_ids


def run_randomized_build(
    model: MotifDictionaryModel,
    split: DataSplit,
    *,
    n_new: int = 10,
    m_per_outer: int | None = None,
    seed: int | None = 0,
    refine_iters: int = 1,
    n_components: int = N_COMPONENTS,
    n_min: int = 5,
    w_min: int = 10,
    w_max: int = 20,
) -> dict[str, Any]:
    """Randomized residual expand into ``model`` (empty candidate = cold start)."""
    _dl, rd, overlap_rule, _mp, _spectro = _ensure_dict_learning_imports()
    windows = spans_to_dl_windows(split.train)
    n_new = max(1, int(n_new))
    outer_m = max(1, int(m_per_outer)) if m_per_outer is not None else min(5, n_new)

    length_stats_ids = ensure_length_stats_atoms(
        model,
        windows,
        w_min=w_min,
        w_max=w_max,
        n_components=n_components,
        n_min=n_min,
    )

    raw_ids, raw_means, raw_comps = load_atom_arrays(model.path)
    original_ids = [int(i) for i in raw_ids]
    original_means = [np.array(m, dtype=np.float64, copy=True) for m in raw_means]
    original_comps: list[np.ndarray | None] = [
        None if c is None else np.array(c, dtype=np.float64, copy=True) for c in raw_comps
    ]
    initial_dict, initial_matchings, _loaded_ids = candidate_to_initial(model, windows)
    placed = {int(m.template_id) for m in initial_matchings}
    placed_dict = _dl.Dictionary()
    for tmpl in initial_dict:
        if int(tmpl.template_id) in placed:
            placed_dict.add(tmpl)
    placed_matchings = [m for m in initial_matchings if int(m.template_id) in placed]
    n_initial = len(original_ids)

    partition = energy_segment_partition(windows, w_min=w_min, w_max=w_max)
    if not partition:
        raise RuntimeError("randomized build: empty energy segment partition")
    # One outer pass often keeps fewer seeds than it tries (n_min pruning).
    # Keep passing until n_new new atoms survive, or retries run out.
    # Only GPU-placed atoms are handed to the learner: it drops atoms that
    # have no matchings. Unplaced atoms are restored from ``original_*``.
    overlap = overlap_rule("limited", 0.25, 0.5)
    gen = np.random.default_rng(0 if seed is None else int(seed))
    accum_dict, accum_match = placed_dict, placed_matchings
    passes = 0
    failures = 0
    max_passes = max(n_new * 4, 8)
    max_failures = 4
    last_stop = "max_outer"
    last_matchings = 0
    last_coverage = 0.0

    def _n_new_in(dictionary: Any) -> int:
        return sum(1 for tmpl in dictionary if _is_new_template(tmpl))

    while _n_new_in(accum_dict) < n_new and passes < max_passes and failures < max_failures:
        passes += 1
        before_new = _n_new_in(accum_dict)
        result = rd.learn_randomized_outer(
            windows,
            partition,
            m_per_outer=outer_m,
            min_coverage=1.0,
            max_outer=1,
            refine_iters=int(refine_iters),
            n_components=int(n_components),
            n_min=max(1, int(n_min)),
            post_refine_max_relative_distance=0.9,
            epsilon=0.9,
            min_template_width=10,
            max_template_width=20,
            rng=gen,
            overlap=overlap,
            show_progress=False,
            initial=(accum_dict, accum_match) if len(accum_dict) else None,
        )
        last_stop = result.stop_reason or last_stop
        last_matchings = result.n_matchings
        last_coverage = result.time_coverage_fraction
        if _n_new_in(result.dictionary) > before_new:
            accum_dict = result.dictionary
            accum_match = list(result.matchings)
            failures = 0
        else:
            failures += 1

    new_templates = [tmpl for tmpl in accum_dict if _is_new_template(tmpl)]
    written = _save_expanded_candidate(
        model,
        original_ids=original_ids,
        original_means=original_means,
        original_comps=original_comps,
        new_templates=new_templates,
        n_components=n_components,
    )
    n_added = len(new_templates)
    return {
        "n_new_requested": n_new,
        "n_new_added": n_added,
        "n_initial": n_initial,
        "length_stats_ids": list(length_stats_ids),
        "m_per_outer": outer_m,
        "max_outer": passes,
        "stop_reason": "n_new" if n_added >= n_new else last_stop,
        "n_outer_completed": passes,
        "n_matchings": last_matchings,
        "time_coverage_fraction": last_coverage,
        "normalized_motifs": True,
        "unit_l2_seeds": True,
        **written,
    }


def build_randomized(args: dict[str, Any]) -> ToolResult:
    """Tool entry: randomized expand (cold = empty candidate) into the loop candidate."""
    from analysis.agents.models.motif_dictionary import (
        _attach_score_to_tool_data,
        _candidate_from_args,
        _scorecard_after_mutation,
    )

    model = _candidate_from_args(args)
    split = args.get("_split")
    if split is None or not getattr(split, "train", None):
        return ToolResult(
            tool="build",
            ok=False,
            returncode=2,
            stderr_tail="build requires a train split (call configure_data first)",
        )
    n_new = int(args.get("n_new") or args.get("n_atoms") or 10)
    try:
        info = run_randomized_build(
            model,
            split,
            n_new=n_new,
            m_per_outer=(
                int(args["m_per_outer"]) if args.get("m_per_outer") is not None else None
            ),
            seed=int(args["seed"]) if args.get("seed") is not None else 0,
        )
    except Exception as exc:  # noqa: BLE001
        return ToolResult(
            tool="build",
            ok=False,
            returncode=1,
            stderr_tail=f"{type(exc).__name__}: {exc}",
            data={"error": str(exc)},
        )
    card = _scorecard_after_mutation(model, args)
    return ToolResult(
        tool="build",
        ok=True,
        data=_attach_score_to_tool_data(
            {
                "mutated": True,
                "candidate_path": str(model.path),
                "n_new": info["n_new_added"],
                "n_atoms_after": info["n_atoms"],
                "note": (
                    "dict_learning randomized expand on train spans "
                    f"(initial={info['n_initial']}, added={info['n_new_added']}); "
                    "unit-L2 seeds; wrote mean+template atoms"
                ),
                **info,
            },
            card,
        ),
    )


# Back-compat alias used by older tests / imports.
def build_pan_or_randomized(args: dict[str, Any], *, method: str = "randomized") -> ToolResult:
    """Deprecated: pan is no longer exposed; always runs randomized expand."""
    del method
    return build_randomized(args)
