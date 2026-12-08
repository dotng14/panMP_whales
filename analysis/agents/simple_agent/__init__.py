"""Simple non-LLM agent: refine a 2023 dictionary on 2022 hours and compare."""

from .sample_hours import sample_train_test_hours
from .report import render_comparison_report, verdict

__all__ = [
    "sample_train_test_hours",
    "render_comparison_report",
    "verdict",
]
