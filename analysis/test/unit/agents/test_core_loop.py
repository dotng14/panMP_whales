"""Unit tests for scorecard feedback, registry store/delete, data selector, and mock AgentLoop."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from analysis.agents.core.data_selector import Span, select_train_test
from analysis.agents.core.llm import MockLLMAdapter
from analysis.agents.core.loop import AgentLoop
from analysis.agents.core.registry import ModelRegistry
from analysis.agents.core.scorer import (
    MOTIF_DICTIONARY_SPECS,
    MetricSpec,
    ScoreCard,
    compare_scorecards,
)
from analysis.agents.models.motif_dictionary import (
    MotifDictionaryModel,
    build_motif_tools,
    load_motif_dictionary,
    save_atom_arrays,
    score_motif_dictionary,
)


def test_compare_scorecards_feedback_only():
    specs = [
        MetricSpec("coverage", "higher", epsilon=0.01),
        MetricSpec("mean_unexplained", "lower", epsilon=0.01),
    ]
    before = ScoreCard(metrics={"coverage": 0.70, "mean_unexplained": 0.30})
    better = ScoreCard(metrics={"coverage": 0.73, "mean_unexplained": 0.29})
    feedback = compare_scorecards(before, better, specs)
    assert "coverage" in feedback.improved_metrics
    assert not feedback.constraint_warnings

    worse = ScoreCard(metrics={"coverage": 0.60, "mean_unexplained": 0.29})
    feedback = compare_scorecards(before, worse, specs)
    assert "coverage" in feedback.regressed_metrics

    noisy = ScoreCard(metrics={"coverage": 0.705, "mean_unexplained": 0.295})
    feedback = compare_scorecards(before, noisy, specs)
    assert "no metric moved" in feedback.summary

    floored = compare_scorecards(
        before,
        ScoreCard(metrics={"coverage": 0.40, "mean_unexplained": 0.10}),
        [MetricSpec("coverage", "higher", epsilon=0.01, hard_floor=0.50), specs[1]],
    )
    assert any("hard_floor" in w for w in floored.constraint_warnings)

    # Regressions are informational only — still returned, never gated.
    mixed = ScoreCard(metrics={"coverage": 0.75, "mean_unexplained": 0.40})
    feedback = compare_scorecards(before, mixed, specs)
    assert "coverage" in feedback.improved_metrics
    assert "mean_unexplained" in feedback.regressed_metrics


def test_model_registry_export_and_delete(tmp_path: Path):
    store = ModelRegistry(tmp_path / "store")
    src = tmp_path / "src"
    src.mkdir()
    (src / "hello.txt").write_text("v1\n", encoding="utf-8")
    card = ScoreCard(metrics={"coverage": 0.7}, eval_dataset_id="x")
    e1 = store.export(
        model_type="motif_dictionary",
        season="2023",
        source_model_dir=src,
        scorecard=card,
        rationale="first",
    )
    assert e1.version == 1
    assert store.read_current("motif_dictionary", "2023")["version"] == 1
    (src / "hello.txt").write_text("v2\n", encoding="utf-8")
    e2 = store.export(
        model_type="motif_dictionary",
        season="2023",
        source_model_dir=src,
        scorecard=ScoreCard(metrics={"coverage": 0.8}),
        rationale="second",
        parent_version=1,
    )
    assert e2.version == 2
    assert e2.manifest.get("parent_version") == 1
    assert (store.version_dir("motif_dictionary", "2023", 1) / "model" / "hello.txt").read_text() == "v1\n"
    assert (store.version_dir("motif_dictionary", "2023", 2) / "model" / "hello.txt").read_text() == "v2\n"

    info = store.delete("motif_dictionary", "2023", 2)
    assert info["deleted_version"] == 2
    assert info["was_current"] is True
    assert info["current_version"] == 1
    assert store.list_versions("motif_dictionary", "2023") == [1]
    assert store.read_current("motif_dictionary", "2023")["version"] == 1


def test_data_selector_deterministic():
    spans = [
        Span(span_id=i, wav_path=f"/tmp/{i}.wav", file=f"SOCAL_H_76_23010{i}_000000_df20", start_sec=0.0)
        for i in range(10)
    ]
    a = select_train_test(season="2023", sample_size=6, seed=3, spans=spans)
    b = select_train_test(season="2023", sample_size=6, seed=3, spans=spans)
    assert [s.span_id for s in a.train] == [s.span_id for s in b.train]
    assert [s.span_id for s in a.test] == [s.span_id for s in b.test]
    assert a.dataset_id == b.dataset_id
    assert set(s.span_id for s in a.train).isdisjoint(s.span_id for s in a.test) or len(a.train) + len(a.test) == 1


def _seed_dict(path: Path) -> MotifDictionaryModel:
    save_atom_arrays(
        path,
        [0, 1],
        [np.zeros((4, 6)), np.ones((4, 6)) * 0.2],
        nested_atoms=True,
    )
    model = MotifDictionaryModel(path, season="2023", version=0)
    (path / "agent_metrics.json").write_text(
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
    return model


def test_agent_loop_always_stores(tmp_path: Path):
    store = ModelRegistry(tmp_path / "store")
    seed_dir = tmp_path / "seed"
    model = _seed_dict(seed_dir)
    split_spans = [
        Span(span_id=i, wav_path=f"/tmp/{i}.wav", file=f"x_23010{i}_df20", start_sec=0.0) for i in range(4)
    ]
    from analysis.agents.core import data_selector as ds

    card = score_motif_dictionary(model, ds.DataSplit("2023", 4, 0, split_spans[:2], split_spans[2:]))
    store.export(
        model_type="motif_dictionary",
        season="2023",
        source_model_dir=model.path,
        scorecard=card,
        rationale="seed",
    )

    # refine → store; merge → store (even if metrics regress); finish
    llm = MockLLMAdapter(
        [
            {"tool_calls": [{"name": "refine_dictionary", "arguments": {"n_iters": 2}}]},
            {"tool_calls": [{"name": "score_and_store", "arguments": {"rationale": "refine2"}}]},
            {
                "tool_calls": [
                    {
                        "name": "merge_motifs",
                        "arguments": {"keep_id": 0, "drop_id": 1},
                    }
                ]
            },
            {"tool_calls": [{"name": "score_and_store", "arguments": {"rationale": "merge"}}]},
            {"tool_calls": [{"name": "list_smodels", "arguments": {}}]},
            {"tool_calls": [{"name": "select_smodel", "arguments": {"version": 1}}]},
            {"tool_calls": [{"name": "delete_smodel", "arguments": {"version": 3}}]},
            {"tool_calls": [{"name": "finish", "arguments": {"summary": "done"}}]},
        ]
    )

    csv_path = tmp_path / "spans.csv"
    csv_path.write_text(
        "wav_path,file,span_start_utc,start_sec,n_songs,song_sec_in_span,span_id\n"
        + "".join(
            f"/tmp/{i}.wav,SOCAL_23010{i}_df20,2023-01-0{i+1},0,1,100,{i}\n" for i in range(4)
        ),
        encoding="utf-8",
    )

    loop = AgentLoop(
        llm=llm,
        registry=store,
        tools=build_motif_tools(),
        metric_specs=MOTIF_DICTIONARY_SPECS,
        score_fn=score_motif_dictionary,
        load_model=load_motif_dictionary,
        model_type="motif_dictionary",
        season="2023",
        sample_size=4,
        seed=0,
        spans_csv=csv_path,
        audit_path=tmp_path / "runs.jsonl",
        work_dir=tmp_path / "work",
        provider_style="anthropic",
    )
    result = loop.run(max_steps=10)
    assert result.steps >= 2
    assert result.stored_versions, "expected at least one stored version after score_and_store"
    # Both refine and merge should store (no reject gate).
    assert len(result.stored_versions) >= 2
    assert 3 not in store.list_versions("motif_dictionary", "2023")
    assert (tmp_path / "runs.jsonl").is_file()
    assert result.final_summary == "done"


def test_llm_facing_tool_dict_summarizes_per_motif():
    from analysis.agents.core.loop import llm_facing_tool_dict
    from analysis.agents.core.tools import ToolResult

    rows = [
        {
            "motif_id": i,
            "n_placements": i + 1,
            "coverage_frac": 0.01 * i,
            "median_gap": 0.001 * (30 - i),
            "width": 10,
            "extra_blob": "x" * 200,
        }
        for i in range(30)
    ]
    result = ToolResult(
        tool="refine",
        ok=True,
        data={"mutated": True, "metrics": {"coverage": 0.5}, "per_motif": rows},
    )
    slim = llm_facing_tool_dict(result)
    assert "per_motif" not in slim["data"]
    assert slim["data"]["per_motif_summary"]["n"] == 30
    assert len(slim["data"]["per_motif_summary"]["lowest_median_gap"]) <= 8
    # score_and_store style
    big = ToolResult(
        tool="score_and_store",
        ok=True,
        data={
            "stored_version": 2,
            "baseline": {"metrics": {"coverage": 0.6}, "diagnostics": {"per_motif": rows}},
            "candidate": {"metrics": {"coverage": 0.7}, "diagnostics": {"per_motif": rows}},
            "repository": [{"version": i} for i in range(20)],
        },
    )
    slim2 = llm_facing_tool_dict(big)
    assert "per_motif" not in (slim2["data"]["candidate"].get("diagnostics") or {})
    assert "per_motif_summary" in slim2["data"]["candidate"]["diagnostics"]
    assert len(slim2["data"]["repository"]) == 12


def test_agent_loop_force_max_steps_refuses_early_stop(tmp_path: Path):
    store = ModelRegistry(tmp_path / "store")
    seed_dir = tmp_path / "seed"
    model = _seed_dict(seed_dir)
    split_spans = [
        Span(span_id=i, wav_path=f"/tmp/{i}.wav", file=f"x_23010{i}_df20", start_sec=0.0) for i in range(4)
    ]
    from analysis.agents.core import data_selector as ds

    card = score_motif_dictionary(model, ds.DataSplit("2023", 4, 0, split_spans[:2], split_spans[2:]))
    store.export(
        model_type="motif_dictionary",
        season="2023",
        source_model_dir=model.path,
        scorecard=card,
        rationale="seed",
    )

    # Empty reply → nudge; early finish → refused; then pad with list_smodels to budget.
    llm = MockLLMAdapter(
        [
            {"content": "stopping early with prose"},
            {"tool_calls": [{"name": "finish", "arguments": {"summary": "too soon"}}]},
            {"tool_calls": [{"name": "list_smodels", "arguments": {}}]},
            {"tool_calls": [{"name": "list_smodels", "arguments": {}}]},
            {"tool_calls": [{"name": "finish", "arguments": {"summary": "budget done"}}]},
        ]
    )
    csv_path = tmp_path / "spans.csv"
    csv_path.write_text(
        "wav_path,file,span_start_utc,start_sec,n_songs,song_sec_in_span,span_id\n"
        + "".join(
            f"/tmp/{i}.wav,SOCAL_23010{i}_df20,2023-01-0{i+1},0,1,100,{i}\n" for i in range(4)
        ),
        encoding="utf-8",
    )
    loop = AgentLoop(
        llm=llm,
        registry=store,
        tools=build_motif_tools(),
        metric_specs=MOTIF_DICTIONARY_SPECS,
        score_fn=score_motif_dictionary,
        load_model=load_motif_dictionary,
        model_type="motif_dictionary",
        season="2023",
        sample_size=4,
        seed=0,
        spans_csv=csv_path,
        audit_path=tmp_path / "runs.jsonl",
        work_dir=tmp_path / "work",
        provider_style="anthropic",
        force_max_steps=True,
    )
    result = loop.run(max_steps=4)
    assert result.steps == 4
    assert result.final_summary == "budget done"
    events = [
        json.loads(line)["event"]
        for line in (tmp_path / "runs.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert "nudge_continue" in events
    assert "finish_refused" in events


def test_motif_dictionary_specs_match_plan():
    by_name = {s.name: s for s in MOTIF_DICTIONARY_SPECS}
    assert set(by_name) == {
        "coverage",
        "mean_unexplained",
        "median_runner_up_gap",
        "effective_atoms",
        "n_atoms",
        "min_window_coverage",
        "max_min_coverage_ratio",
    }
    assert by_name["coverage"].hard_floor == 0.70
    assert by_name["median_runner_up_gap"].hard_floor == 0.10
    assert by_name["n_atoms"].hard_ceiling == 35.0
    assert by_name["max_min_coverage_ratio"].hard_ceiling == 100.0
    assert by_name["effective_atoms"].direction == "lower"
    assert by_name["effective_atoms"].epsilon == 4.0
    assert by_name["max_min_coverage_ratio"].direction == "lower"
    assert by_name["max_min_coverage_ratio"].epsilon == 5.0


def test_guard_refuses_refine_store_repeats(tmp_path: Path):
    """A second refine, or a store with no new change, is refused."""
    from analysis.agents.core.tools import ToolRegistry, ToolResult

    loop = AgentLoop(
        llm=MockLLMAdapter([]),
        registry=ModelRegistry(tmp_path / "store"),
        tools=ToolRegistry(),
        metric_specs=[],
        score_fn=lambda model, split: ScoreCard(metrics={}, diagnostics={}),
        load_model=lambda path, season, version: None,  # type: ignore[return-value]
        model_type="motif_dictionary",
        season="2023",
        guard_refine_cycles=True,
    )
    assert loop._blocked_repeat("refine_dictionary") is not None
    assert loop._blocked_repeat("score_and_store") is not None

    loop._note_edit_phase("build", ToolResult(tool="build", ok=True, data={"mutated": True}))
    assert loop._blocked_repeat("refine") is None
    loop._note_edit_phase("refine", ToolResult(tool="refine", ok=True))
    assert loop._blocked_repeat("refine_dictionary") is not None
    assert loop._blocked_repeat("score_and_store") is None
    loop._note_edit_phase("score_and_store", ToolResult(tool="score_and_store", ok=True))
    assert loop._blocked_repeat("score_and_store") is not None
    assert loop._blocked_repeat("refine") is not None

    loop._note_edit_phase("merge_dict", ToolResult(tool="merge_dict", ok=True))
    assert loop._blocked_repeat("refine") is None


def test_compact_keeps_four_recent_tool_results(tmp_path: Path):
    from analysis.agents.core.tools import ToolRegistry

    loop = AgentLoop(
        llm=MockLLMAdapter([]),
        registry=ModelRegistry(tmp_path / "store"),
        tools=ToolRegistry(),
        metric_specs=[],
        score_fn=lambda model, split: ScoreCard(metrics={}, diagnostics={}),
        load_model=lambda path, season, version: None,  # type: ignore[return-value]
        model_type="motif_dictionary",
        season="2023",
    )
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "tool_result", "tool_use_id": str(i), "content": f"payload-{i}"}
            ],
        }
        for i in range(6)
    ]
    n = loop._compact_old_tool_results(messages, keep_recent=4)
    assert n == 2
    assert "compacted" in messages[0]["content"][0]["content"]
    assert "compacted" in messages[1]["content"][0]["content"]
    assert messages[2]["content"][0]["content"] == "payload-2"
    assert messages[5]["content"][0]["content"] == "payload-5"
    assert loop._compact_old_tool_results(messages, keep_recent=4) == 0


def test_cache_stable_prefix_marks_first_message_only():
    from analysis.agents.core.llm import cache_stable_prefix

    messages = [
        {"role": "user", "content": "task"},
        {"role": "user", "content": [{"type": "tool_result", "content": "fresh"}]},
    ]
    system, tools, cached = cache_stable_prefix(
        "be brief", [{"name": "build"}], messages
    )
    assert system == "be brief"
    assert "cache_control" not in tools[0]
    assert cached[0]["content"][0]["cache_control"] == {"type": "ephemeral"}
    assert cached[0]["content"][0]["text"] == "task"
    assert "cache_control" not in cached[1]["content"][0]
    # The loop's own transcript is not rewritten.
    assert messages[0]["content"] == "task"


def test_max_min_coverage_ratio():
    from analysis.agents.core.scorer import max_min_coverage_ratio

    assert max_min_coverage_ratio([0.2, 0.1, 0.05]) == pytest.approx(4.0)
    # Zero-coverage atoms are excluded (not a 1e9 sentinel).
    assert max_min_coverage_ratio([0.2, 0.0]) == 1.0
    assert max_min_coverage_ratio([0.2, 0.1, 0.0]) == pytest.approx(2.0)
    assert max_min_coverage_ratio([]) == 1.0
    assert max_min_coverage_ratio([0.0, 0.0]) == 1.0
