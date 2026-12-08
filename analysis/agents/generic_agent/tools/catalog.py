"""Structured Tool wrappers and JSON Schemas for every tool in plans/tools.md."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from analysis.agents.core.tools import REPO_ROOT, Tool, ToolRegistry, ToolResult, run_cli

PY = sys.executable


def _opt(cmd: list[str], flag: str, val: Any) -> None:
    if val is not None:
        cmd.extend([flag, str(val)])


def _flag(cmd: list[str], flag: str, val: Any) -> None:
    if val:
        cmd.append(flag)


def _json_stdout_parser(stdout: str, _stderr: str) -> dict[str, Any]:
    text = stdout.strip()
    if not text:
        return {}
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else {"result": parsed}
    except json.JSONDecodeError:
        return {}


def _out_dir_summary(out_path: str | None) -> dict[str, Any]:
    if not out_path:
        return {}
    p = Path(out_path)
    if not p.exists():
        return {"out": str(p), "exists": False}
    if p.is_file():
        return {"out": str(p), "exists": True, "size_bytes": p.stat().st_size}
    files = sorted(f.name for f in p.iterdir())[:50]
    return {"out": str(p), "exists": True, "files": files, "n_files": len(files)}


def _make_cli_tool(
    *,
    name: str,
    description: str,
    input_schema: dict[str, Any],
    build_cmd,
    out_key: str | None = "out",
    parse_json_stdout: bool = False,
) -> Tool:
    def _fn(params: dict[str, Any]) -> ToolResult:
        cmd = build_cmd(params)
        timeout_s = params.get("timeout_s")

        def _parse(stdout: str, stderr: str) -> dict[str, Any]:
            data: dict[str, Any] = {}
            if parse_json_stdout:
                data.update(_json_stdout_parser(stdout, stderr))
            if out_key and params.get(out_key):
                data.setdefault("output", _out_dir_summary(str(params[out_key])))
            return data

        return run_cli(name, cmd, timeout_s=timeout_s, parse_output=_parse)

    return Tool(
        name=name,
        description=description,
        input_schema=input_schema,
        fn=_fn,
        build_cmd=build_cmd,
    )


# ---------------------------------------------------------------------------
# 1. Pairs — analysis.matrix_profile pan
# ---------------------------------------------------------------------------
def _cmd_pan_mp(p: dict[str, Any]) -> list[str]:
    cmd = [PY, "-m", "analysis.matrix_profile", "pan"]
    _opt(cmd, "--series", p.get("series"))
    _opt(cmd, "--wav", p.get("wav"))
    _opt(cmd, "--gpl-dir", p.get("gpl_dir"))
    _opt(cmd, "--out", p["out"])
    _opt(cmd, "--signal", p.get("signal"))
    _opt(cmd, "--rate", p.get("rate"))
    _opt(cmd, "--band-edges", p.get("band_edges"))
    _opt(cmd, "--pca-rows", p.get("pca_rows"))
    _opt(cmd, "--min-len", p.get("min_len"))
    _opt(cmd, "--max-len", p.get("max_len"))
    _opt(cmd, "--step", p.get("step"))
    _opt(cmd, "--top-k", p.get("top_k"))
    _opt(cmd, "--engine", p.get("engine"))
    _opt(cmd, "--threads", p.get("threads"))
    _flag(cmd, "--disallow-overlap", p.get("disallow_overlap"))
    _flag(cmd, "--plot", p.get("plot"))
    return cmd


# ---------------------------------------------------------------------------
# 2. GPL — analysis.GPL_Python.process_v4
# ---------------------------------------------------------------------------
def _cmd_gpl_process(p: dict[str, Any]) -> list[str]:
    cmd = [PY, "-m", "analysis.GPL_Python.process_v4", str(p["input_path"])]
    _opt(cmd, "--output-dir", p.get("output_dir"))
    _opt(cmd, "--freq-lo", p.get("freq_lo"))
    _opt(cmd, "--freq-hi", p.get("freq_hi"))
    _opt(cmd, "--intensity-clip-hi-percentile", p.get("intensity_clip_hi_percentile"))
    _opt(cmd, "--params", p.get("params"))
    return cmd


# ---------------------------------------------------------------------------
# 3. Dictionary — analysis.dict_learning & dictionary_learning_limited_overlap
# ---------------------------------------------------------------------------
def _append_dict_shared(cmd: list[str], p: dict[str, Any]) -> None:
    _opt(cmd, "--gpl-dir", p["gpl_dir"])
    _opt(cmd, "--out", p["out"])
    _opt(cmd, "--n-windows", p.get("n_windows"))
    _opt(cmd, "--window-offset", p.get("window_offset"))
    _opt(cmd, "--catalog", p.get("catalog"))


def _append_dict_build_shared(cmd: list[str], p: dict[str, Any]) -> None:
    _append_dict_shared(cmd, p)
    _opt(cmd, "--m-per-outer", p.get("m_per_outer"))
    _opt(cmd, "--min-coverage", p.get("min_coverage"))
    _opt(cmd, "--max-outer", p.get("max_outer"))
    _opt(cmd, "--refine-iters", p.get("refine_iters"))
    _opt(cmd, "--n-components", p.get("n_components"))
    _opt(cmd, "--n-min", p.get("n_min"))
    _opt(cmd, "--init-dictionary", p.get("init_dictionary"))
    _opt(cmd, "--max-relative-distance", p.get("max_relative_distance"))
    _opt(cmd, "--post-refine-max-relative-distance", p.get("post_refine_max_relative_distance"))
    _opt(cmd, "--mp-mode", p.get("mp_mode"))
    _opt(cmd, "--overlap", p.get("overlap"))
    _opt(cmd, "--workers", p.get("workers"))
    _opt(cmd, "--compute", p.get("compute"))
    _flag(cmd, "--verbose", p.get("verbose"))


def _cmd_dict_randomized_build(p: dict[str, Any]) -> list[str]:
    cmd = [PY, "-m", "analysis.dict_learning", "randomized-build"]
    _append_dict_build_shared(cmd, p)
    _opt(cmd, "--min-template-width", p.get("min_template_width"))
    _opt(cmd, "--max-template-width", p.get("max_template_width"))
    _opt(cmd, "--seed", p.get("seed"))
    return cmd


def _cmd_dict_pan_build(p: dict[str, Any]) -> list[str]:
    cmd = [PY, "-m", "analysis.dict_learning", "pan-build"]
    _append_dict_build_shared(cmd, p)
    _opt(cmd, "--signal", p.get("signal"))
    _opt(cmd, "--pca-rows", p.get("pca_rows"))
    _opt(cmd, "--band-edges", p.get("band_edges"))
    _opt(cmd, "--lengths-s", p.get("lengths_s"))
    _opt(cmd, "--decimate", p.get("decimate"))
    _opt(cmd, "--copy-threshold", p.get("copy_threshold"))
    _opt(cmd, "--min-copies", p.get("min_copies"))
    _opt(cmd, "--dedupe-corr", p.get("dedupe_corr"))
    _opt(cmd, "--pan-threads", p.get("pan_threads"))
    return cmd


def _cmd_dict_matching_pursuit(p: dict[str, Any]) -> list[str]:
    cmd = [PY, "-m", "analysis.dict_learning", "matching-pursuit"]
    _append_dict_shared(cmd, p)
    _opt(cmd, "--dictionary", p["dictionary"])
    _opt(cmd, "--max-repeats", p.get("max_repeats"))
    _flag(cmd, "--disallow-overlap", p.get("disallow_overlap"))
    _opt(cmd, "--eps-step-fraction", p.get("eps_step_fraction"))
    _opt(cmd, "--max-relative-distance", p.get("max_relative_distance"))
    _opt(cmd, "--mp-mode", p.get("mp_mode"))
    _opt(cmd, "--overlap", p.get("overlap"))
    _opt(cmd, "--workers", p.get("workers"))
    _opt(cmd, "--compute", p.get("compute"))
    return cmd


def _cmd_dict_split(p: dict[str, Any]) -> list[str]:
    cmd = [PY, "-m", "analysis.dict_learning", "split"]
    _opt(cmd, "--gpl-dir", p["gpl_dir"])
    _opt(cmd, "--dictionary", p["dictionary"])
    _opt(cmd, "--template", p["template"])
    _opt(cmd, "--out", p["out"])
    _opt(cmd, "--matchings", p.get("matchings"))
    _opt(cmd, "--epsilon", p.get("epsilon"))
    _opt(cmd, "--n-trials", p.get("n_trials"))
    _opt(cmd, "--max-refine", p.get("max_refine"))
    _opt(cmd, "--min-relative-reduction", p.get("min_relative_reduction"))
    _opt(cmd, "--min-size", p.get("min_size"))
    _opt(cmd, "--seed", p.get("seed"))
    _opt(cmd, "--catalog", p.get("catalog"))
    return cmd


def _cmd_dict_limited_overlap(p: dict[str, Any]) -> list[str]:
    cmd = [PY, "-m", "analysis.dictionary_learning_limited_overlap"]
    _opt(cmd, "--gpl-dir", p["gpl_dir"])
    _opt(cmd, "--out", p["out"])
    _opt(cmd, "--k", p.get("k"))
    _opt(cmd, "--eps", p.get("eps"))
    _opt(cmd, "--w-min", p.get("w_min"))
    _opt(cmd, "--w-max", p.get("w_max"))
    _opt(cmd, "--m", p.get("m"))
    _opt(cmd, "--n-min", p.get("n_min"))
    _opt(cmd, "--refine-iters", p.get("refine_iters"))
    _opt(cmd, "--tau", p.get("tau"))
    _opt(cmd, "--max-outer", p.get("max_outer"))
    _opt(cmd, "--min-coverage", p.get("min_coverage"))
    _opt(cmd, "--n-components", p.get("n_components"))
    if p.get("normalize_patches") is False:
        cmd.append("--no-normalize-patches")
    _opt(cmd, "--seed", p.get("seed"))
    _opt(cmd, "--n-windows", p.get("n_windows"))
    _opt(cmd, "--window-offset", p.get("window_offset"))
    _flag(cmd, "--verbose", p.get("verbose"))
    return cmd


# ---------------------------------------------------------------------------
# 4. HMM — analysis.HMM.run_train
# ---------------------------------------------------------------------------
def _cmd_hmm_train(p: dict[str, Any]) -> list[str]:
    cmd = [PY, "-m", "analysis.HMM.run_train"]
    _opt(cmd, "--wav", p.get("wav"))
    _opt(cmd, "--gpl-dir", p.get("gpl_dir"))
    _opt(cmd, "--csv", p.get("csv"))
    _opt(cmd, "--work-dir", p.get("work_dir"))
    _opt(cmd, "--out-model", p.get("out_model"))
    _opt(cmd, "--max-iter", p.get("max_iter"))
    _opt(cmd, "--tol", p.get("tol"))
    _flag(cmd, "--refresh-metrics", p.get("refresh_metrics"))
    return cmd


# ---------------------------------------------------------------------------
# 5. Site H Energy — C binaries & hires_energy_ratio.py
# ---------------------------------------------------------------------------
def _cmd_energy_filter(p: dict[str, Any]) -> list[str]:
    cmd = [str(REPO_ROOT / "pre_processing" / "c" / "energy_filter")]
    _opt(cmd, "--root", p.get("root"))
    _opt(cmd, "--count", p.get("count"))
    _opt(cmd, "--seed", p.get("seed"))
    _opt(cmd, "--season", p.get("season"))
    _opt(cmd, "--segment-sec", p.get("segment_sec"))
    _opt(cmd, "--out", p.get("out"))
    if p.get("device") == "cpu":
        cmd.append("--cpu")
    elif p.get("device") == "gpu":
        cmd.append("--gpu")
    _flag(cmd, "--self-test", p.get("self_test"))
    for w in p.get("wavs") or []:
        cmd.append(str(w))
    return cmd


def _cmd_minute_energy(p: dict[str, Any]) -> list[str]:
    cmd = [str(REPO_ROOT / "pre_processing" / "c" / "minute_energy")]
    _opt(cmd, "--out-dir", p.get("out_dir"))
    _opt(cmd, "--duration-sec", p.get("duration_sec"))
    if p.get("device") == "cpu":
        cmd.append("--cpu")
    elif p.get("device") == "gpu":
        cmd.append("--gpu")
    _flag(cmd, "--self-test", p.get("self_test"))
    for w in p.get("wavs") or []:
        cmd.append(str(w))
    return cmd


def _cmd_minute_acf(p: dict[str, Any]) -> list[str]:
    cmd = [str(REPO_ROOT / "pre_processing" / "c" / "minute_acf")]
    _opt(cmd, "--out-dir", p.get("out_dir"))
    _opt(cmd, "--duration-sec", p.get("duration_sec"))
    if p.get("device") == "cpu":
        cmd.append("--cpu")
    elif p.get("device") == "gpu":
        cmd.append("--gpu")
    _flag(cmd, "--self-test", p.get("self_test"))
    for w in p.get("wavs") or []:
        cmd.append(str(w))
    return cmd


def _cmd_hires_energy_ratio(p: dict[str, Any]) -> list[str]:
    script = REPO_ROOT / "analysis" / "dict_HMM" / "find_songs" / "siteH_all_songs" / "hires_energy_ratio.py"
    cmd = [PY, str(script), str(p["wav"]), "--t1", str(p["t1"])]
    _opt(cmd, "--t0", p.get("t0"))
    _opt(cmd, "--dt", p.get("dt"))
    _opt(cmd, "--out-npz", p.get("out_npz"))
    return cmd


# ---------------------------------------------------------------------------
# 6. Site H Songs — song_detector & hybrid_run.py
# ---------------------------------------------------------------------------
def _cmd_song_detector(p: dict[str, Any]) -> list[str]:
    binary = REPO_ROOT / "analysis" / "dict_HMM" / "find_songs" / "c" / "song_detector"
    cmd = [str(binary), str(p["model"]), str(p["out_dir"])]
    for w in p["wavs"]:
        cmd.append(str(w))
    return cmd


def _cmd_hybrid_run(p: dict[str, Any]) -> list[str]:
    script = REPO_ROOT / "analysis" / "dict_HMM" / "find_songs" / "siteH_all_songs" / "hybrid_run.py"
    cmd = [PY, str(script)]
    _opt(cmd, "--wav-root", p.get("wav_root"))
    _opt(cmd, "--out-dir", p.get("out_dir"))
    _opt(cmd, "--model", p.get("model"))
    _opt(cmd, "--detector", p.get("detector"))
    _opt(cmd, "--energy-bin", p.get("energy_bin"))
    _opt(cmd, "--energy-thr", p.get("energy_thr"))
    return cmd


# ---------------------------------------------------------------------------
# 7. Periodicity — repeating_peaks
# ---------------------------------------------------------------------------
def _cmd_repeating_peaks(p: dict[str, Any]) -> list[str]:
    cmd = [PY, "-m", "analysis.dict_HMM.find_songs.repeating_peaks", str(p["series"])]
    _opt(cmd, "--t0", p.get("t0"))
    _opt(cmd, "--t1", p.get("t1"))
    _opt(cmd, "--smooth-s", p.get("smooth_s"))
    _opt(cmd, "--min-separation-s", p.get("min_separation_s"))
    _opt(cmd, "--height-percentile", p.get("height_percentile"))
    _opt(cmd, "--prominence-percentile", p.get("prominence_percentile"))
    _opt(cmd, "--min-period-s", p.get("min_period_s"))
    _opt(cmd, "--max-period-s", p.get("max_period_s"))
    _opt(cmd, "--top-k", p.get("top_k"))
    _opt(cmd, "--gap-tol", p.get("gap_tol"))
    _opt(cmd, "--out-dir", p.get("out_dir"))
    _flag(cmd, "--plot", p.get("plot"))
    return cmd


def build_default_registry() -> ToolRegistry:
    """Create a ToolRegistry containing all 15 tools documented in plans/tools.md."""
    reg = ToolRegistry()

    reg.register(
        _make_cli_tool(
            name="pan_matrix_profile",
            description="Find repeated subsequences (correlated pairs) across lengths via Pan Matrix Profile.",
            build_cmd=_cmd_pan_mp,
            out_key="out",
            input_schema={
                "type": "object",
                "properties": {
                    "series": {"type": "string", "description": "1-D or (rows, T) .npy array path"},
                    "wav": {"type": "string", "description": "Mono WAV file path"},
                    "gpl_dir": {"type": "string", "description": "GPL output folder path"},
                    "out": {"type": "string", "description": "Output directory"},
                    "signal": {"type": "string", "enum": ["rms", "energy", "bands", "pca", "full"]},
                    "rate": {"type": "number"},
                    "band_edges": {"type": "string", "description": "Comma-separated Hz edges (default 50,500)"},
                    "pca_rows": {"type": "integer"},
                    "min_len": {"type": "integer"},
                    "max_len": {"type": "integer"},
                    "step": {"type": "integer"},
                    "top_k": {"type": "integer"},
                    "engine": {"type": "string", "enum": ["fast", "reference"]},
                    "threads": {"type": "integer"},
                    "disallow_overlap": {"type": "boolean"},
                    "plot": {"type": "boolean"},
                },
                "required": ["out"],
            },
        )
    )

    reg.register(
        _make_cli_tool(
            name="gpl_process",
            description="Compute GPL whitened spectrograms and contour detections from WAV file(s).",
            build_cmd=_cmd_gpl_process,
            out_key="output_dir",
            input_schema={
                "type": "object",
                "properties": {
                    "input_path": {"type": "string", "description": "WAV file or folder with WAV files"},
                    "output_dir": {"type": "string", "description": "Output directory"},
                    "freq_lo": {"type": "number", "description": "Lower frequency bound in Hz (default 10)"},
                    "freq_hi": {"type": "number", "description": "Upper frequency bound in Hz (default 10000)"},
                    "intensity_clip_hi_percentile": {"type": "number"},
                    "params": {"type": "string", "description": "JSON parameters file path"},
                },
                "required": ["input_path"],
            },
        )
    )

    reg.register(
        _make_cli_tool(
            name="dict_randomized_build",
            description="Learn a motif dictionary with random seeds, Mallat MP + PCA refinement, and coverage-gated outer loop.",
            build_cmd=_cmd_dict_randomized_build,
            out_key="out",
            input_schema={
                "type": "object",
                "properties": {
                    "gpl_dir": {"type": "string"},
                    "out": {"type": "string"},
                    "n_windows": {"type": "integer"},
                    "window_offset": {"type": "integer"},
                    "m_per_outer": {"type": "integer"},
                    "min_coverage": {"type": "number"},
                    "max_outer": {"type": "integer"},
                    "refine_iters": {"type": "integer"},
                    "n_components": {"type": "integer"},
                    "n_min": {"type": "integer"},
                    "init_dictionary": {"type": "string"},
                    "min_template_width": {"type": "integer"},
                    "max_template_width": {"type": "integer"},
                    "seed": {"type": "integer"},
                    "max_relative_distance": {"type": "number"},
                    "overlap": {"type": "string", "enum": ["free", "limited"]},
                    "compute": {"type": "string", "enum": ["cpu", "cuda", "auto"]},
                    "verbose": {"type": "boolean"},
                },
                "required": ["gpl_dir", "out"],
            },
        )
    )

    reg.register(
        _make_cli_tool(
            name="dict_pan_build",
            description="Learn a motif dictionary seeded from Pan Matrix Profile pairs.",
            build_cmd=_cmd_dict_pan_build,
            out_key="out",
            input_schema={
                "type": "object",
                "properties": {
                    "gpl_dir": {"type": "string"},
                    "out": {"type": "string"},
                    "n_windows": {"type": "integer"},
                    "window_offset": {"type": "integer"},
                    "signal": {"type": "string", "enum": ["energy", "bands", "pca", "full"]},
                    "band_edges": {"type": "string"},
                    "lengths_s": {"type": "string"},
                    "min_coverage": {"type": "number"},
                    "max_outer": {"type": "integer"},
                    "refine_iters": {"type": "integer"},
                    "compute": {"type": "string", "enum": ["cpu", "cuda", "auto"]},
                    "verbose": {"type": "boolean"},
                },
                "required": ["gpl_dir", "out"],
            },
        )
    )

    reg.register(
        _make_cli_tool(
            name="dict_matching_pursuit",
            description="Place a saved dictionary on GPL windows using Mallat matching pursuit.",
            build_cmd=_cmd_dict_matching_pursuit,
            out_key="out",
            input_schema={
                "type": "object",
                "properties": {
                    "gpl_dir": {"type": "string"},
                    "dictionary": {"type": "string"},
                    "out": {"type": "string"},
                    "n_windows": {"type": "integer"},
                    "window_offset": {"type": "integer"},
                    "max_repeats": {"type": "integer"},
                    "disallow_overlap": {"type": "boolean"},
                    "max_relative_distance": {"type": "number"},
                    "overlap": {"type": "string", "enum": ["free", "limited"]},
                    "compute": {"type": "string", "enum": ["cpu", "cuda", "auto"]},
                },
                "required": ["gpl_dir", "dictionary", "out"],
            },
        )
    )

    reg.register(
        _make_cli_tool(
            name="dict_split",
            description="Split one dictionary atom into two rank-1 clusters.",
            build_cmd=_cmd_dict_split,
            out_key="out",
            input_schema={
                "type": "object",
                "properties": {
                    "gpl_dir": {"type": "string"},
                    "dictionary": {"type": "string"},
                    "template": {"type": "string", "description": "template_id of atom to split"},
                    "out": {"type": "string"},
                    "matchings": {"type": "string"},
                    "epsilon": {"type": "number"},
                    "n_trials": {"type": "integer"},
                    "max_refine": {"type": "integer"},
                    "min_relative_reduction": {"type": "number"},
                    "min_size": {"type": "integer"},
                    "seed": {"type": "integer"},
                },
                "required": ["gpl_dir", "dictionary", "template", "out"],
            },
        )
    )

    reg.register(
        _make_cli_tool(
            name="dict_limited_overlap",
            description="Learn a limited-overlap dictionary (per-patch unit normalization enabled by default).",
            build_cmd=_cmd_dict_limited_overlap,
            out_key="out",
            input_schema={
                "type": "object",
                "properties": {
                    "gpl_dir": {"type": "string"},
                    "out": {"type": "string"},
                    "k": {"type": "integer"},
                    "eps": {"type": "number"},
                    "w_min": {"type": "integer"},
                    "w_max": {"type": "integer"},
                    "m": {"type": "integer"},
                    "n_min": {"type": "integer"},
                    "refine_iters": {"type": "integer"},
                    "tau": {"type": "number"},
                    "max_outer": {"type": "integer"},
                    "min_coverage": {"type": "number"},
                    "n_components": {"type": "integer"},
                    "normalize_patches": {"type": "boolean", "description": "Default True"},
                    "seed": {"type": "integer"},
                    "n_windows": {"type": "integer"},
                    "window_offset": {"type": "integer"},
                    "verbose": {"type": "boolean"},
                },
                "required": ["gpl_dir", "out"],
            },
        )
    )

    reg.register(
        _make_cli_tool(
            name="hmm_train",
            description="Fit the soft theme-and-song HMM on motif scores or refresh metrics for a saved model.",
            build_cmd=_cmd_hmm_train,
            out_key="out_model",
            input_schema={
                "type": "object",
                "properties": {
                    "wav": {"type": "string"},
                    "gpl_dir": {"type": "string"},
                    "csv": {"type": "string"},
                    "work_dir": {"type": "string"},
                    "out_model": {"type": "string"},
                    "max_iter": {"type": "integer"},
                    "tol": {"type": "number"},
                    "refresh_metrics": {"type": "boolean"},
                },
            },
        )
    )

    reg.register(
        _make_cli_tool(
            name="energy_filter",
            description="Optimized C/cuFFT 50-500 Hz whitened energy-ratio scan over Site H WAVs.",
            build_cmd=_cmd_energy_filter,
            out_key="out",
            input_schema={
                "type": "object",
                "properties": {
                    "wavs": {"type": "array", "items": {"type": "string"}},
                    "root": {"type": "string"},
                    "count": {"type": "integer"},
                    "seed": {"type": "integer"},
                    "season": {"type": "string", "enum": ["spring", "winter"]},
                    "segment_sec": {"type": "integer"},
                    "out": {"type": "string"},
                    "device": {"type": "string", "enum": ["cpu", "gpu"]},
                    "self_test": {"type": "boolean"},
                },
            },
        )
    )

    reg.register(
        _make_cli_tool(
            name="minute_energy",
            description="Optimized C/cuFFT per-minute energy ratio and 0.1-1 Hz FFT energy fraction.",
            build_cmd=_cmd_minute_energy,
            out_key="out_dir",
            input_schema={
                "type": "object",
                "properties": {
                    "wavs": {"type": "array", "items": {"type": "string"}},
                    "out_dir": {"type": "string"},
                    "duration_sec": {"type": "integer"},
                    "device": {"type": "string", "enum": ["cpu", "gpu"]},
                    "self_test": {"type": "boolean"},
                },
                "required": ["wavs"],
            },
        )
    )

    reg.register(
        _make_cli_tool(
            name="minute_acf",
            description="Optimized C/cuFFT per-minute autocorrelation peak height and lag (1-20 s).",
            build_cmd=_cmd_minute_acf,
            out_key="out_dir",
            input_schema={
                "type": "object",
                "properties": {
                    "wavs": {"type": "array", "items": {"type": "string"}},
                    "out_dir": {"type": "string"},
                    "duration_sec": {"type": "integer"},
                    "device": {"type": "string", "enum": ["cpu", "gpu"]},
                    "self_test": {"type": "boolean"},
                },
                "required": ["wavs"],
            },
        )
    )

    reg.register(
        _make_cli_tool(
            name="hires_energy_ratio",
            description="Compute high-resolution (e.g. 0.1 s) whitened 50-500 Hz energy ratio series on [t0, t1).",
            build_cmd=_cmd_hires_energy_ratio,
            out_key="out_npz",
            parse_json_stdout=True,
            input_schema={
                "type": "object",
                "properties": {
                    "wav": {"type": "string"},
                    "t0": {"type": "number"},
                    "t1": {"type": "number"},
                    "dt": {"type": "number"},
                    "out_npz": {"type": "string"},
                },
                "required": ["wav", "t1"],
            },
        )
    )

    reg.register(
        _make_cli_tool(
            name="song_detector",
            description="Optimized C/cuFFT song detector using an exported dictionary + theme HMM binary model.",
            build_cmd=_cmd_song_detector,
            out_key="out_dir",
            input_schema={
                "type": "object",
                "properties": {
                    "model": {"type": "string", "description": "Binary song_model.bin path"},
                    "out_dir": {"type": "string", "description": "Output directory"},
                    "wavs": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["model", "out_dir", "wavs"],
            },
        )
    )

    reg.register(
        _make_cli_tool(
            name="hybrid_run",
            description="Batch Site H runner: energy_filter first, song_detector only on files with ratio >= energy_thr.",
            build_cmd=_cmd_hybrid_run,
            out_key="out_dir",
            input_schema={
                "type": "object",
                "properties": {
                    "wav_root": {"type": "string"},
                    "out_dir": {"type": "string"},
                    "model": {"type": "string"},
                    "detector": {"type": "string"},
                    "energy_bin": {"type": "string"},
                    "energy_thr": {"type": "number"},
                },
            },
        )
    )

    reg.register(
        _make_cli_tool(
            name="repeating_peaks",
            description="Find peaks repeating with a fixed period in a 1-D energy-ratio or band-energy series.",
            build_cmd=_cmd_repeating_peaks,
            out_key="out_dir",
            input_schema={
                "type": "object",
                "properties": {
                    "series": {"type": "string", "description": ".npz or CSV path"},
                    "t0": {"type": "number"},
                    "t1": {"type": "number"},
                    "smooth_s": {"type": "number"},
                    "min_separation_s": {"type": "number"},
                    "height_percentile": {"type": "number"},
                    "prominence_percentile": {"type": "number"},
                    "min_period_s": {"type": "number"},
                    "max_period_s": {"type": "number"},
                    "top_k": {"type": "integer"},
                    "gap_tol": {"type": "number"},
                    "out_dir": {"type": "string"},
                    "plot": {"type": "boolean"},
                },
                "required": ["series"],
            },
        )
    )

    return reg
