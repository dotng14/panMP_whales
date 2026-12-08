"""Autonomous agent framework for improving SModels (see plans/Generic_agent_plan.md)."""

from analysis.agents.core import (
    AgentLoop,
    Decision,
    MockLLMAdapter,
    ModelRegistry,
    ScoreCard,
    ToolRegistry,
    compare_scorecards,
    make_llm_adapter,
    select_train_test,
)

__all__ = [
    "AgentLoop",
    "Decision",
    "MockLLMAdapter",
    "ModelRegistry",
    "ScoreCard",
    "ToolRegistry",
    "compare_scorecards",
    "make_llm_adapter",
    "select_train_test",
]
