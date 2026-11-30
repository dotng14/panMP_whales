"""Unit tests for the agent ToolRegistry and all 15 panMP_whales tool wrappers."""

from __future__ import annotations

import subprocess
import sys

import pytest

from analysis.agents.core.tools import REPO_ROOT
from analysis.agents.tools import build_default_registry

EXPECTED_TOOLS = {
    "pan_matrix_profile",
    "gpl_process",
    "dict_randomized_build",
    "dict_pan_build",
    "dict_matching_pursuit",
    "dict_split",
    "dict_limited_overlap",
    "hmm_train",
    "energy_filter",
    "minute_energy",
    "minute_acf",
    "hires_energy_ratio",
    "song_detector",
    "hybrid_run",
    "repeating_peaks",
}


def test_registry_has_all_tools_and_valid_schemas():
    reg = build_default_registry()
    assert set(reg.names()) == EXPECTED_TOOLS
    anthropic = reg.anthropic_schemas()
    openai = reg.openai_schemas()
    assert len(anthropic) == len(EXPECTED_TOOLS)
    assert len(openai) == len(EXPECTED_TOOLS)
    for schema in anthropic:
        assert "name" in schema and "description" in schema and "input_schema" in schema
        assert schema["input_schema"]["type"] == "object"
    for schema in openai:
        assert schema["type"] == "function"
        assert "parameters" in schema["function"]


def test_missing_required_params_returns_structured_error():
    reg = build_default_registry()
    res = reg.call("dict_split", {"gpl_dir": "/tmp/gpl"})
    assert not res.ok
    assert res.returncode == 2
    assert "Missing required parameters" in res.stderr_tail


def test_command_builders():
    reg = build_default_registry()
    cmd = reg.get("dict_limited_overlap").build_cmd(
        {"gpl_dir": "/tmp/gpl", "out": "/tmp/out", "normalize_patches": False, "tau": 0.4}
    )
    assert "--no-normalize-patches" in cmd
    assert "--tau" in cmd and "0.4" in cmd

    cmd_song = reg.get("song_detector").build_cmd(
        {"model": "/tmp/m.bin", "out_dir": "/tmp/o", "wavs": ["a.wav", "b.wav"]}
    )
    assert cmd_song[-2:] == ["a.wav", "b.wav"]


@pytest.mark.parametrize(
    "cmd",
    [
        [sys.executable, "-m", "analysis.HMM.run_train", "--help"],
        [sys.executable, str(REPO_ROOT / "analysis/dict_HMM/find_songs/siteH_all_songs/hybrid_run.py"), "--help"],
        [sys.executable, str(REPO_ROOT / "analysis/dict_HMM/find_songs/siteH_all_songs/hires_energy_ratio.py"), "--help"],
    ],
)
def test_newly_parameterized_scripts_help(cmd):
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr
    assert "usage:" in proc.stdout.lower()
