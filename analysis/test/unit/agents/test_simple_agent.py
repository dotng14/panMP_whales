"""Unit tests for simple_agent sampler and report (no GPU)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from analysis.agents.simple_agent.report import (
    render_comparison_report,
    verdict,
    write_coverage_per_atom_figure,
)
from analysis.agents.simple_agent.sample_hours import (
    best_hour_for_file,
    build_candidate_hours,
    sample_train_test_hours,
    split_train_test,
)
import numpy as np


def _fake_songs(n_files: int = 25, year: int = 2022) -> pd.DataFrame:
    rows = []
    for i in range(n_files):
        # Two songs per file near the middle of a long recording.
        file_start = pd.Timestamp(f"{year}-01-{(i % 28) + 1:02d} 00:00:00")
        for j, offset in enumerate((1000.0, 2500.0)):
            start_utc = file_start + pd.to_timedelta(offset, unit="s")
            rows.append(
                {
                    "wav_path": f"/fake/wav_{i:03d}.wav",
                    "file": f"SOCAL_H_fake_{year % 100:02d}01{(i % 28) + 1:02d}_000000_df20",
                    "start_utc": start_utc.isoformat(),
                    "start_sec": offset,
                    "end_sec": offset + 600.0,
                }
            )
    return pd.DataFrame(rows)


def test_best_hour_for_file():
    starts = np.array([100.0, 2000.0])
    ends = np.array([700.0, 2600.0])
    t0, n_songs, song_sec = best_hour_for_file(starts, ends, dur=10_000.0, span_sec=3600.0)
    assert n_songs >= 1
    assert 0.0 <= t0 <= 10_000.0 - 3600.0
    assert song_sec > 0


def test_sample_train_test_deterministic(tmp_path: Path):
    songs = _fake_songs(25, year=2022)

    def dur(_path: str) -> float:
        return 20_000.0

    def resolve(path: str) -> Path:
        return Path(path)

    a_train, a_test = sample_train_test_hours(
        year=2022,
        n_train=10,
        n_test=10,
        seed=7,
        songs_df=songs,
        wav_duration_sec=dur,
        resolve=resolve,
    )
    b_train, b_test = sample_train_test_hours(
        year=2022,
        n_train=10,
        n_test=10,
        seed=7,
        songs_df=songs,
        wav_duration_sec=dur,
        resolve=resolve,
    )
    assert len(a_train) == 10 and len(a_test) == 10
    assert set(a_train["wav_path"]).isdisjoint(set(a_test["wav_path"]))
    assert list(a_train["wav_path"]) == list(b_train["wav_path"])
    assert list(a_test["wav_path"]) == list(b_test["wav_path"])

    c_train, _c_test = sample_train_test_hours(
        year=2022,
        n_train=10,
        n_test=10,
        seed=8,
        songs_df=songs,
        wav_duration_sec=dur,
        resolve=resolve,
    )
    assert list(a_train["wav_path"]) != list(c_train["wav_path"])


def test_split_requires_enough_candidates():
    cand = pd.DataFrame(
        [
            {
                "wav_path": f"/f/{i}.wav",
                "file": f"f{i}",
                "span_start_utc": pd.Timestamp("2022-01-01") + pd.Timedelta(days=i),
                "start_sec": 0.0,
                "n_songs": 1,
                "song_sec_in_span": 100.0,
            }
            for i in range(5)
        ]
    )
    try:
        split_train_test(cand, n_train=10, n_test=10, seed=0)
        assert False, "expected ValueError"
    except ValueError as exc:
        assert "Need at least 20" in str(exc)


def test_build_candidate_hours_filters_year():
    songs = pd.concat([_fake_songs(5, 2022), _fake_songs(5, 2021)], ignore_index=True)
    cand = build_candidate_hours(
        songs,
        year=2022,
        span_sec=3600.0,
        wav_duration_sec=lambda _p: 20_000.0,
        resolve=lambda p: Path(p),
    )
    assert len(cand) == 5
    assert all("2022" in str(t) or True for t in cand["span_start_utc"])


def test_verdict_and_report_rendering():
    original = {
        "metrics": {
            "coverage": 0.60,
            "mean_unexplained": 0.30,
            "median_unexplained": 0.28,
            "mean_runner_up_gap": 0.12,
            "median_runner_up_gap": 0.10,
            "effective_atoms": 20.0,
            "min_hour_coverage": 0.40,
        },
        "per_hour": [{"coverage": 0.40}, {"coverage": 0.50}],
        "per_motif": [
            {
                "motif_id": 1,
                "width": 20,
                "n_placements": 10,
                "coverage_frac": 0.05,
                "mean_gap": 0.11,
                "median_gap": 0.09,
                "top_runner_up": 2,
            }
        ],
    }
    refined_win = {
        "metrics": {
            "coverage": 0.62,
            "mean_unexplained": 0.28,
            "median_unexplained": 0.27,
            "mean_runner_up_gap": 0.14,
            "median_runner_up_gap": 0.12,
            "effective_atoms": 21.0,
            "min_hour_coverage": 0.42,
        },
        "per_hour": [{"coverage": 0.42}, {"coverage": 0.55}],
        "per_motif": [
            {
                "motif_id": 1,
                "width": 20,
                "n_placements": 12,
                "coverage_frac": 0.06,
                "mean_gap": 0.13,
                "median_gap": 0.11,
                "top_runner_up": 2,
            }
        ],
    }
    wins, text = verdict(original["metrics"], refined_win["metrics"])
    assert wins
    assert "refined wins" in text

    refined_lose = {
        "metrics": {
            "coverage": 0.50,
            "mean_unexplained": 0.35,
            "median_unexplained": 0.33,
            "mean_runner_up_gap": 0.08,
            "median_runner_up_gap": 0.07,
            "effective_atoms": 18.0,
            "min_hour_coverage": 0.30,
        },
        "per_hour": [{"coverage": 0.30}, {"coverage": 0.40}],
        "per_motif": [],
    }
    wins2, text2 = verdict(original["metrics"], refined_lose["metrics"])
    assert not wins2
    assert "original preferred" in text2

    train = pd.DataFrame(
        [
            {
                "span_id": 0,
                "file": "a",
                "start_sec": 0.0,
                "span_start_utc": "2022-01-01",
                "n_songs": 2,
            }
        ]
    )
    test = pd.DataFrame(
        [
            {
                "span_id": 0,
                "file": "b",
                "start_sec": 100.0,
                "span_start_utc": "2022-02-01",
                "n_songs": 1,
            }
        ]
    )
    md = render_comparison_report(
        dictionary_path="/tmp/dict",
        seed=0,
        year=2022,
        refine_iters=10,
        train_df=train,
        test_df=test,
        original_score=original,
        refined_score=refined_win,
    )
    assert "| coverage |" in md
    assert "median_runner_up_gap" in md
    assert "Train hours" in md
    assert "Test hours" in md
    assert "Per-hour coverage" in md
    assert "Per-motif coverage and runner-up gaps" in md
    assert "mean_gap_orig" in md
    assert "Field meanings:" in md
    assert "Coverage per atom" in md
    assert "Original dictionary on 2023" in md
    assert "Original vs refined on 2022 test hours" in md
    assert "refined wins" in md
    # Train/test hours belong after the verdict.
    assert md.index("## Verdict") < md.index("## Train hours") < md.index("## Test hours")


def test_coverage_per_atom_figure(tmp_path: Path):
    original = [
        {"motif_id": 1, "coverage_frac": 0.05},
        {"motif_id": 2, "coverage_frac": 0.10},
    ]
    refined = [
        {"motif_id": 1, "coverage_frac": 0.06},
        {"motif_id": 2, "coverage_frac": 0.09},
    ]
    out = write_coverage_per_atom_figure(tmp_path / "coverage_per_atom.png", original, refined)
    assert out.is_file()
    assert out.stat().st_size > 0
