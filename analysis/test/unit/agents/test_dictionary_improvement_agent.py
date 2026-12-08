"""Unit tests for dictionary_improvement_agent data selector + tools (no GPU)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from analysis.agents.core.data_selector import (
    Span,
    filter_spans_by_energy,
    filter_spans_by_mating_window,
    mating_season_window,
    select_train_test,
)
from analysis.agents.core.llm import MockLLMAdapter
from analysis.agents.core.loop import AgentLoop
from analysis.agents.core.registry import ModelRegistry
from analysis.agents.core.scorer import MOTIF_DICTIONARY_SPECS
from analysis.agents.dictionary_improvement_agent.prompt import SYSTEM_PROMPT
from analysis.agents.dictionary_improvement_agent.tools import build_dictionary_tools
from analysis.agents.models.motif_dictionary import (
    MotifDictionaryModel,
    load_motif_dictionary,
    save_atom_arrays,
    score_motif_dictionary,
)


def test_mating_season_window():
    start, end = mating_season_window(2023)
    assert start.isoformat() == "2022-10-01"
    assert end.isoformat() == "2023-05-31"


def test_filter_spans_by_mating_window():
    spans = [
        Span(0, "/a.wav", "f", 0.0, span_start_utc="2022-11-15"),
        Span(1, "/b.wav", "f", 0.0, span_start_utc="2023-03-01"),
        Span(2, "/c.wav", "f", 0.0, span_start_utc="2023-07-01"),
        Span(3, "/d.wav", "f", 0.0, span_start_utc="2022-09-01"),
    ]
    kept = filter_spans_by_mating_window(spans, 2023)
    assert [s.span_id for s in kept] == [0, 1]


def test_filter_spans_by_energy():
    spans = [
        Span(0, "/a.wav", "a", 0.0, mean_energy=0.20),
        Span(1, "/b.wav", "b", 0.0, mean_energy=0.10),
        Span(2, "/c.wav", "c", 0.0, mean_energy=None),
    ]
    kept = filter_spans_by_energy(spans, 0.15, require_energy=False)
    assert [s.span_id for s in kept] == [0, 2]
    kept_req = filter_spans_by_energy(spans, 0.15, require_energy=True)
    assert [s.span_id for s in kept_req] == [0]


def test_select_train_test_n_train_n_test():
    spans = [
        Span(
            span_id=i,
            wav_path=f"/tmp/{i}.wav",
            file=f"SOCAL_H_76_23010{(i % 9) + 1}_000000_df20",
            start_sec=0.0,
            span_start_utc=f"2023-0{(i % 5) + 1}-15",
            mean_energy=0.2,
        )
        for i in range(12)
    ]
    split = select_train_test(
        year=2023,
        n_train=4,
        n_test=3,
        energy_threshold=0.15,
        seed=3,
        spans=spans,
    )
    assert len(split.train) == 4
    assert len(split.test) == 3
    assert split.year == 2023
    assert split.energy_threshold == 0.15
    assert split.window_start == "2022-10-01"
    assert set(s.span_id for s in split.train).isdisjoint(s.span_id for s in split.test)


def test_system_prompt_contains_hints():
    from analysis.agents.dictionary_improvement_agent.prompt import load_system_prompt

    prompt = load_system_prompt()
    assert "humpback" in prompt.lower()
    assert "build(n_new=" in prompt
    assert "expand_from_uncovered" in prompt  # ban instruction
    assert "Never use `expand_from_uncovered`" in prompt
    assert "method=\"expand\"" not in prompt
    assert "method=\"pan\"" not in prompt
    assert "method=\"randomized\"" not in prompt
    assert "0.7" in prompt
    assert "score_and_store" in prompt
    assert "prune_small_motifs" in prompt
    assert "delete_smodel" in prompt
    assert "log_format" in prompt


def test_dictionary_tools_aliases(tmp_path: Path):
    model_dir = tmp_path / "dict"
    save_atom_arrays(
        model_dir,
        [0, 1],
        [np.zeros((4, 6)), np.ones((4, 6)) * 0.2],
        nested_atoms=True,
    )
    (model_dir / "agent_metrics.json").write_text(
        json.dumps(
            {
                "metrics": {
                    "coverage": 0.72,
                    "mean_unexplained": 0.30,
                    "median_runner_up_gap": 0.15,
                    "effective_atoms": 2.0,
                    "n_atoms": 2.0,
                    "min_window_coverage": 0.70,
                    "max_min_coverage_ratio": 5.0,
                }
            }
        ),
        encoding="utf-8",
    )
    model = MotifDictionaryModel(model_dir, season="2023", version=0)
    reg = build_dictionary_tools()
    for name in (
        "build",
        "split",
        "merge",
        "merge_dict",
        "refine",
        "prune_small_motifs",
        "inspect_motifs",
    ):
        assert name in reg.names()
    assert "eliminate" not in reg.names()
    assert "expand_from_uncovered" not in reg.names()

    from analysis.agents.core.tools import ToolResult

    def _fake_build(args):
        return ToolResult(tool="build", ok=True, data={"mutated": True, "n_new": 1})

    import analysis.agents.models.from_scratch_build as fsb

    old = fsb.build_randomized
    fsb.build_randomized = _fake_build  # type: ignore[assignment]
    try:
        built = reg.call("build", {"n_new": 1, "_candidate": model})
    finally:
        fsb.build_randomized = old  # type: ignore[assignment]
    assert built.ok
    assert built.data.get("mutated")
    assert "method" not in reg.get("build").input_schema.get("properties", {})

    refined = reg.call("refine", {"n_iters": 2, "_candidate": model})
    assert refined.ok
    assert refined.data.get("n_iters") == 2


def test_prune_small_motifs_uses_matchings_not_energy(tmp_path: Path):
    """A missing matchings file must not drop the lowest-energy atom."""
    from analysis.agents.models.motif_dictionary import list_template_ids

    model_dir = tmp_path / "dict"
    # Atom 0 has the lower L2 energy and is the one the old fallback deleted.
    save_atom_arrays(
        model_dir,
        [0, 1],
        [np.zeros((4, 6)), np.ones((4, 6)) * 0.2],
        nested_atoms=True,
    )
    model = MotifDictionaryModel(model_dir, season="2023", version=0)
    reg = build_dictionary_tools()

    refused = reg.call("prune_small_motifs", {"min_placements": 1, "_candidate": model})
    assert not refused.ok
    assert list_template_ids(model_dir) == [0, 1]

    (model_dir / "matchings.json").write_text(
        json.dumps(
            {
                "source": "gpu_run_placement",
                "placements": [{"motif_id": 0, "template_id": 0, "t_start": 0}] * 12,
            }
        ),
        encoding="utf-8",
    )
    pruned = reg.call("prune_small_motifs", {"min_placements": 1, "_candidate": model})
    assert pruned.ok
    assert pruned.data["dropped"] == [1]
    assert list_template_ids(model_dir) == [0]
    kept = json.loads((model_dir / "matchings.json").read_text(encoding="utf-8"))
    assert kept["placements"]
    assert all(row["motif_id"] == 0 for row in kept["placements"])


def test_build_fresh_clears_atoms_before_expand(tmp_path: Path):
    """fresh=true drops the candidate atoms so build cold-starts."""
    from analysis.agents.core.tools import ToolResult
    from analysis.agents.models.motif_dictionary import list_template_ids
    import analysis.agents.models.from_scratch_build as fsb

    model_dir = tmp_path / "dict"
    save_atom_arrays(
        model_dir,
        [1, 2],
        [np.zeros((4, 6)), np.ones((4, 6))],
        nested_atoms=True,
    )
    model = MotifDictionaryModel(model_dir, season="2023", version=0)
    seen: dict[str, int] = {}

    def _fake_build(args):
        seen["n_atoms"] = len(list_template_ids(args["_candidate"].path))
        return ToolResult(tool="build", ok=True, data={"mutated": True, "n_new": 6})

    old = fsb.build_randomized
    fsb.build_randomized = _fake_build  # type: ignore[assignment]
    try:
        reg = build_dictionary_tools()
        result = reg.call("build", {"n_new": 6, "fresh": True, "_candidate": model})
    finally:
        fsb.build_randomized = old  # type: ignore[assignment]
    assert result.ok
    assert seen["n_atoms"] == 0


def test_merge_dict_concatenates(tmp_path: Path):
    """merge_dict appends every atom of B onto A and remaps colliding ids."""
    from analysis.agents.models.motif_dictionary import list_template_ids

    dict_a = tmp_path / "a"
    dict_b = tmp_path / "b"
    out = tmp_path / "out"
    save_atom_arrays(
        dict_a,
        [1, 2],
        [np.full((4, 3), 0.1), np.full((4, 5), 0.2)],
        [np.full((2, 4, 3), 1.0), np.full((2, 4, 5), 2.0)],
        nested_atoms=True,
    )
    save_atom_arrays(
        dict_b,
        [2, 7],
        [np.full((4, 4), 0.3), np.full((4, 6), 0.4)],
        [np.full((2, 4, 4), 3.0), np.full((2, 4, 6), 4.0)],
        nested_atoms=True,
    )
    save_atom_arrays(out, [0], [np.zeros((4, 3))], nested_atoms=True)
    model = MotifDictionaryModel(out, season="2023", version=0)
    reg = build_dictionary_tools()
    result = reg.call(
        "merge_dict",
        {"path_a": str(dict_a), "path_b": str(dict_b), "_candidate": model},
    )
    assert result.ok, result.stderr_tail
    assert result.data["n_atoms_a"] == 2
    assert result.data["n_atoms_b"] == 2
    assert result.data["n_atoms"] == 4
    assert result.data["motif_ids"] == [1, 2, 8, 7]
    assert result.data["remapped_b"] == [{"from": 2, "to": 8}]
    assert list_template_ids(model.path) == [1, 2, 7, 8]
    assert np.allclose(np.load(out / "atoms" / "mean_001.npy"), np.full((4, 3), 0.1))
    assert np.allclose(np.load(out / "atoms" / "mean_002.npy"), np.full((4, 5), 0.2))
    assert np.allclose(np.load(out / "atoms" / "mean_008.npy"), np.full((4, 4), 0.3))
    assert np.allclose(np.load(out / "atoms" / "mean_007.npy"), np.full((4, 6), 0.4))
    assert result.data["metrics"]["n_atoms"] == 4.0


def test_merge_multi_atom_means_fallback(tmp_path: Path):
    """merge(motif_ids=...) rebuilds PCA onto the largest atom and drops the others."""
    from analysis.agents.models.motif_dictionary import list_template_ids

    model_dir = tmp_path / "dict"
    # Atom 2 is "largest" via scorecard placement hints.
    save_atom_arrays(
        model_dir,
        [0, 1, 2],
        [
            np.ones((8, 5), dtype=np.float64) * 0.1,
            np.ones((8, 6), dtype=np.float64) * 0.2,
            np.ones((8, 7), dtype=np.float64) * 0.3,
        ],
        [
            np.zeros((5, 8, 5), dtype=np.float64),
            np.zeros((5, 8, 6), dtype=np.float64),
            np.zeros((5, 8, 7), dtype=np.float64),
        ],
        nested_atoms=True,
    )
    (model_dir / "agent_metrics.json").write_text(
        json.dumps(
            {
                "metrics": {
                    "coverage": 0.5,
                    "mean_unexplained": 0.3,
                    "median_runner_up_gap": 0.05,
                    "effective_atoms": 3.0,
                    "n_atoms": 3.0,
                    "min_window_coverage": 0.5,
                    "max_min_coverage_ratio": 4.0,
                },
                "diagnostics": {
                    "source": "test",
                    "per_motif": [
                        {"motif_id": 0, "n_placements": 2},
                        {"motif_id": 1, "n_placements": 5},
                        {"motif_id": 2, "n_placements": 40},
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    model = MotifDictionaryModel(model_dir, season="2023", version=0)
    reg = build_dictionary_tools()
    result = reg.call("merge", {"motif_ids": [0, 1, 2], "_candidate": model})
    assert result.ok, result.stderr_tail
    assert result.data["keep_id"] == 2
    assert set(result.data["drop_ids"]) == {0, 1}
    assert set(list_template_ids(model.path)) == {2}
    assert result.data.get("rebuild_source") in {
        "means_fallback",
        "placements_plus_means",
        "gpu_placements",
    }
    # Surviving atom width remains the largest atom's width.
    mean2 = np.load(model.path / "atoms" / "mean_002.npy")
    assert mean2.shape == (8, 7)


def test_dictionary_agent_loop_mock(tmp_path: Path, monkeypatch):
    from analysis.agents.core.tools import ToolResult

    def _fake_build(args):
        return ToolResult(
            tool="build",
            ok=True,
            data={"mutated": True, "n_new": 1, "n_atoms_after": 3},
        )

    monkeypatch.setattr(
        "analysis.agents.models.from_scratch_build.build_randomized",
        _fake_build,
    )

    store = ModelRegistry(tmp_path / "store")
    seed_dir = tmp_path / "seed"
    save_atom_arrays(
        seed_dir,
        [0, 1],
        [np.zeros((4, 6)), np.ones((4, 6)) * 0.2],
        nested_atoms=True,
    )
    model = MotifDictionaryModel(seed_dir, season="2023", version=0)
    (seed_dir / "agent_metrics.json").write_text(
        json.dumps(
            {
                "metrics": {
                    "coverage": 0.72,
                    "mean_unexplained": 0.30,
                    "median_runner_up_gap": 0.15,
                    "effective_atoms": 2.0,
                    "n_atoms": 2.0,
                    "min_window_coverage": 0.70,
                    "max_min_coverage_ratio": 5.0,
                }
            }
        ),
        encoding="utf-8",
    )
    spans = [
        Span(
            span_id=i,
            wav_path=f"/tmp/{i}.wav",
            file=f"SOCAL_23010{i}_df20",
            start_sec=0.0,
            span_start_utc=f"2023-01-0{i + 1}",
            mean_energy=0.2,
        )
        for i in range(6)
    ]
    split = select_train_test(year=2023, n_train=3, n_test=2, seed=0, spans=spans)
    card = score_motif_dictionary(model, split)
    store.export(
        model_type="motif_dictionary",
        season="2023",
        source_model_dir=model.path,
        scorecard=card,
        rationale="seed",
    )

    csv_path = tmp_path / "spans.csv"
    csv_path.write_text(
        "wav_path,file,span_start_utc,start_sec,n_songs,song_sec_in_span,span_id,mean_energy\n"
        + "".join(
            f"/tmp/{i}.wav,SOCAL_23010{i}_df20,2023-01-0{i + 1},0,1,100,{i},0.2\n" for i in range(6)
        ),
        encoding="utf-8",
    )

    llm = MockLLMAdapter(
        [
            {"tool_calls": [{"name": "build", "arguments": {"n_new": 1, "seed": 0}}]},
            {"tool_calls": [{"name": "refine", "arguments": {"n_iters": 2}}]},
            {"tool_calls": [{"name": "score_and_store", "arguments": {"rationale": "build+refine"}}]},
            {"tool_calls": [{"name": "finish", "arguments": {"summary": "improved"}}]},
        ]
    )
    loop = AgentLoop(
        llm=llm,
        registry=store,
        tools=build_dictionary_tools(),
        metric_specs=MOTIF_DICTIONARY_SPECS,
        score_fn=score_motif_dictionary,
        load_model=load_motif_dictionary,
        model_type="motif_dictionary",
        season="2023",
        n_train=3,
        n_test=2,
        energy_threshold=0.15,
        seed=0,
        spans_csv=csv_path,
        system_prompt=SYSTEM_PROMPT,
        audit_path=tmp_path / "runs.jsonl",
        work_dir=tmp_path / "work",
        provider_style="anthropic",
    )
    result = loop.run(max_steps=10)
    assert result.steps >= 3
    assert result.stored_versions
    assert result.final_summary == "improved"
