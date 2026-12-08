"""Core agent abstractions."""

from .data_selector import (
    DEFAULT_ENERGY_THRESHOLD,
    DataSplit,
    Span,
    filter_spans_by_energy,
    filter_spans_by_mating_window,
    mating_season_window,
    select_train_test,
)
from .llm import AnthropicAdapter, LLMAdapter, MockLLMAdapter, OpenAIAdapter, make_llm_adapter
from .loop import AgentLoop, AgentRunResult
from .registry import ModelRegistry, RegistryEntry
from .scorer import (
    MOTIF_DICTIONARY_SPECS,
    THEME_HMM_SPECS,
    Decision,
    MetricSpec,
    ScoreCard,
    ScoreFeedback,
    compare_scorecards,
    max_min_coverage_ratio,
)
from .smodel import SModel
from .tools import Tool, ToolRegistry, ToolResult, run_cli

__all__ = [
    "DEFAULT_ENERGY_THRESHOLD",
    "AgentLoop",
    "AgentRunResult",
    "AnthropicAdapter",
    "DataSplit",
    "Decision",
    "LLMAdapter",
    "MOTIF_DICTIONARY_SPECS",
    "MetricSpec",
    "MockLLMAdapter",
    "ModelRegistry",
    "OpenAIAdapter",
    "RegistryEntry",
    "SModel",
    "ScoreCard",
    "ScoreFeedback",
    "Span",
    "THEME_HMM_SPECS",
    "Tool",
    "ToolRegistry",
    "ToolResult",
    "compare_scorecards",
    "filter_spans_by_energy",
    "filter_spans_by_mating_window",
    "make_llm_adapter",
    "mating_season_window",
    "max_min_coverage_ratio",
    "run_cli",
    "select_train_test",
]
