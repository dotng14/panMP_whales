"""Unit tests for randomized build wiring (no GPU / no Site H WAVs)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import numpy as np

from analysis.agents.models.from_scratch_build import (
    _remap_result_ids,
    candidate_to_initial,
    energy_segment_partition,
    run_randomized_build,
    write_dictionary_to_candidate,
)
from analysis.agents.models.motif_dictionary import (
    MotifDictionaryModel,
    list_template_ids,
    load_atom_arrays,
    save_atom_arrays,
)
from analysis.test.synthetic import planted_stack


def test_energy_segment_partition_unit_energy_crops():
    from analysis.dict_learning.code.core import Window

    rng = np.random.default_rng(0)
    data = rng.standard_normal((736, 80))
    data[:, 20:33] += 5.0
    w = Window(
        window_id="w0",
        data=data,
        start_sample=1,
        end_sample=1000,
        overlap=1536,
        sample_freq=12500.0,
        start_freq=12.0,
        end_freq=4500.0,
    )
    segs = energy_segment_partition([w], w_min=10, w_max=13, stride=5, top_k_per_window=8)
    assert segs
    assert all(10 <= s.data.shape[1] <= 13 for s in segs)
    assert all(s.data.shape[0] == 736 for s in segs)


def test_write_dictionary_to_candidate_normalized_layout(tmp_path: Path):
    from analysis.dict_learning.code.core import Dictionary, Template

    dest = tmp_path / "cand"
    dest.mkdir()
    model = MotifDictionaryModel(dest, season="2023", version=0)
    patch = np.random.default_rng(1).standard_normal((736, 12))
    patch = patch / np.linalg.norm(patch)
    p2 = np.random.default_rng(2).standard_normal((736, 11))
    p2 = p2 / np.linalg.norm(p2)
    d = Dictionary()
    d.add(Template(template_id=0, data=patch))
    d.add(Template(template_id=1, data=p2))

    info = write_dictionary_to_candidate(model, d, n_components=5)
    assert info["n_atoms"] == 2
    ids, means, comps = load_atom_arrays(model.path)
    assert ids == [0, 1]
    assert means[0].shape == (736, 12)
    assert comps[0].shape == (5, 736, 12)
    for c in comps:
        norms = np.linalg.norm(c.reshape(5, -1), axis=1)
        assert np.allclose(norms, 1.0, atol=1e-5)
    assert list_template_ids(model.path) == [0, 1]


def test_write_dictionary_respects_motif_ids(tmp_path: Path):
    from analysis.dict_learning.code.core import Dictionary, Template

    dest = tmp_path / "cand"
    dest.mkdir()
    model = MotifDictionaryModel(dest, season="2023", version=0)
    patch = np.random.default_rng(3).standard_normal((32, 10))
    patch /= np.linalg.norm(patch)
    d = Dictionary()
    d.add(Template(template_id=0, data=patch))
    d.add(Template(template_id=1, data=patch[:, :8] / np.linalg.norm(patch[:, :8])))
    info = write_dictionary_to_candidate(model, d, n_components=5, motif_ids=[8, 100])
    assert info["motif_ids"] == [8, 100]
    assert list_template_ids(model.path) == [8, 100]


def test_remap_result_ids_keeps_original_then_appends():
    from analysis.dict_learning.code.core import Dictionary, Template

    d = Dictionary()
    for i in range(3):
        patch = np.random.default_rng(i).standard_normal((8, 6))
        patch /= np.linalg.norm(patch)
        d.add(Template(template_id=i, data=patch))
    remapped, ids = _remap_result_ids(d, original_ids=[8, 11])
    assert ids == [8, 11, 12]
    assert [t.template_id for t in remapped] == [8, 11, 12]


def test_candidate_to_initial_empty(tmp_path: Path):
    dest = tmp_path / "empty"
    dest.mkdir()
    (dest / "atoms").mkdir()
    model = MotifDictionaryModel(dest, season="2023", version=0)
    dictionary, matchings, ids = candidate_to_initial(model, windows=[])
    assert len(dictionary) == 0
    assert matchings == []
    assert ids == []


def _planted_windows(planted):
    from analysis.dict_learning.code.core import Window

    windows = []
    for wid, arr in planted.stack.items():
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


def test_candidate_to_initial_places_existing_atom(tmp_path: Path):
    planted = planted_stack(seed=0, n_windows=2, counts=(6, 3, 3))
    windows = _planted_windows(planted)
    dest = tmp_path / "cand"
    dest.mkdir()
    model = MotifDictionaryModel(dest, season="2023", version=0)
    motif = np.asarray(planted.motifs[0], dtype=np.float64)
    motif = motif / np.linalg.norm(motif)
    # Store as rank-1 template (F, W); pad path not required for initial conversion.
    save_atom_arrays(model.path, [8], [motif], [motif], nested_atoms=True)

    dictionary, matchings, ids = candidate_to_initial(model, windows)
    assert ids == [8]
    assert len(dictionary) == 1
    assert int(list(dictionary)[0].template_id) == 8
    assert matchings
    assert all(int(m.template_id) == 8 for m in matchings)


def test_run_randomized_build_cold_and_warm(tmp_path: Path, monkeypatch):
    planted = planted_stack(
        seed=1,
        n_windows=4,
        n_time=400,
        counts=(6, 5, 5),
        amplitudes=(2.0, 1.2, 1.0),
    )
    windows = _planted_windows(planted)

    def fake_spans(_train):
        return windows

    monkeypatch.setattr(
        "analysis.agents.models.from_scratch_build.spans_to_dl_windows",
        fake_spans,
    )

    # Cold start from empty candidate.
    cold_dir = tmp_path / "cold"
    cold_dir.mkdir()
    (cold_dir / "atoms").mkdir()
    cold = MotifDictionaryModel(cold_dir, season="2023", version=0)
    split = SimpleNamespace(train=[SimpleNamespace()], test=[])
    info_cold = run_randomized_build(
        cold,
        split,
        n_new=2,
        m_per_outer=2,
        seed=0,
        n_components=1,
        refine_iters=1,
        n_min=2,
    )
    assert info_cold["n_initial"] == 0
    assert info_cold["n_atoms"] >= 1
    assert list_template_ids(cold.path)

    # Warm start: keep planted motif 0 as id 8, add more from residual motifs.
    warm_dir = tmp_path / "warm"
    warm_dir.mkdir()
    warm = MotifDictionaryModel(warm_dir, season="2023", version=0)
    motif = np.asarray(planted.motifs[0], dtype=np.float64)
    motif = motif / np.linalg.norm(motif)
    save_atom_arrays(warm.path, [8], [motif], [motif], nested_atoms=True)
    before = motif.copy()
    info_warm = run_randomized_build(
        warm,
        split,
        n_new=3,
        m_per_outer=3,
        seed=1,
        n_components=1,
        refine_iters=1,
        n_min=2,
    )
    assert info_warm["n_initial"] == 1
    ids, means, _ = load_atom_arrays(warm.path)
    assert 8 in ids
    assert len(ids) >= 2, f"expected new atoms, got ids={ids} info={info_warm}"
    kept = means[ids.index(8)]
    assert kept.shape == before.shape
    # Warm-start atoms are written back unchanged, including sign.
    assert np.array_equal(kept, before)


def test_build_keeps_atom_the_gpu_score_does_not_place(tmp_path: Path, monkeypatch):
    """An atom with no GPU placements stays on disk, byte for byte, and build still adds."""
    from analysis.dict_learning.code.core import Dictionary, Matching, Template, Window
    from analysis.dict_learning.code.learn.randomized_dictionary import RandomizedOuterResult

    dest = tmp_path / "keep"
    dest.mkdir()
    model = MotifDictionaryModel(dest, season="2023", version=0)
    rng = np.random.default_rng(4)
    mean_placed = rng.standard_normal((12, 8))
    mean_missed = rng.standard_normal((12, 9))
    comp_placed = rng.standard_normal((2, 12, 8))
    comp_missed = rng.standard_normal((2, 12, 9))
    save_atom_arrays(
        model.path,
        [8, 30],
        [mean_placed, mean_missed],
        [comp_placed, comp_missed],
        nested_atoms=True,
    )

    def fake_gpu(ids, means, comps, windows):
        del ids, means, comps, windows
        return [Matching(template_id=8, window_id="w0", t_start=3, coeffs=np.ones(2))]

    def fake_outer(_windows, _partition, **kwargs):
        initial = kwargs.get("initial")
        dictionary = Dictionary()
        matchings: list[Matching] = []
        if initial is not None:
            src, src_matchings = initial
            for template in src:
                dictionary.add(template)
            matchings.extend(src_matchings)
        patch = np.ones((12, 10), dtype=np.float64)
        patch /= np.linalg.norm(patch)
        dictionary.add(Template(template_id=0, data=patch, source_segment_id="seed:new"))
        matchings.append(Matching(template_id=0, window_id="w0", t_start=40, amplitude=1.0))
        return RandomizedOuterResult(
            dictionary=dictionary,
            matchings=matchings,
            stop_reason="n_new",
            time_coverage_fraction=0.1,
        )

    data = np.zeros((12, 80), dtype=np.float64)
    data[:, 10:20] = 1.0
    windows = [
        Window(
            window_id="w0",
            data=data,
            start_sample=1,
            end_sample=80,
            overlap=1,
            sample_freq=12500.0,
            start_freq=10.0,
            end_freq=130.0,
        )
    ]
    monkeypatch.setattr(
        "analysis.agents.models.from_scratch_build._gpu_matchings",
        fake_gpu,
    )
    monkeypatch.setattr(
        "analysis.agents.models.from_scratch_build.spans_to_dl_windows",
        lambda _train: windows,
    )
    monkeypatch.setattr(
        "analysis.dict_learning.code.learn.randomized_dictionary.learn_randomized_outer",
        fake_outer,
    )
    split = SimpleNamespace(train=[SimpleNamespace()], test=[])
    info = run_randomized_build(model, split, n_new=1, m_per_outer=1, seed=0, n_components=1, n_min=1)
    ids, means, comps = load_atom_arrays(model.path)
    assert info["n_initial"] == 2
    assert info["n_new_added"] == 1
    assert ids == [8, 30, 31]
    by_id = {mid: (mean, comp) for mid, mean, comp in zip(ids, means, comps)}
    assert np.array_equal(by_id[8][0], mean_placed)
    assert np.array_equal(by_id[8][1], comp_placed)
    assert np.array_equal(by_id[30][0], mean_missed)
    assert np.array_equal(by_id[30][1], comp_missed)


def test_build_tool_dispatches_to_randomized(monkeypatch, tmp_path: Path):
    from analysis.agents.dictionary_improvement_agent.tools import build_dictionary_tools
    from analysis.agents.models.motif_dictionary import write_synthetic_seed_dictionary

    model = write_synthetic_seed_dictionary(tmp_path / "seed", season="2023")
    called = {}

    def fake_build(args):
        called["ok"] = True
        from analysis.agents.core.tools import ToolResult

        return ToolResult(tool="build", ok=True, data={"mutated": True, "n_new": 1})

    monkeypatch.setattr(
        "analysis.agents.models.from_scratch_build.build_randomized",
        fake_build,
    )
    reg = build_dictionary_tools()
    split = SimpleNamespace(train=[SimpleNamespace()], test=[])
    result = reg.call(
        "build",
        {"n_new": 2, "seed": 7, "_candidate": model, "_split": split},
    )
    assert result.ok
    assert called["ok"] is True
    schema = reg.get("build").input_schema
    assert "method" not in schema.get("properties", {})
