"""System prompt for the year-scoped dictionary improvement agent."""

from __future__ import annotations

import importlib
from pathlib import Path

PROMPT_PATH = Path(__file__).resolve()
LOG_FORMAT_PATH = PROMPT_PATH.with_name("log_format.md")
BUILD_DOC_PATH = PROMPT_PATH.with_name("BUILD.md")

_LOG_FORMAT = LOG_FORMAT_PATH.read_text(encoding="utf-8")
_BUILD_DOC = BUILD_DOC_PATH.read_text(encoding="utf-8")

_SYSTEM_PROMPT_BODY = """You are an expert in whale songs, specifically humpback whales.
You are given a year and a dictionary of motifs; improve that dictionary for the year through a sequence of alternating phases of expansion and retraction.

## Goals
Target scores (approximate; chase all of them):
* `coverage` around 0.7 (higher is better)
* `median_runner_up_gap` ≥ 0.1 — min over atoms of each atom’s median gap-to-runner-up
  (`inspect_motifs` / `diagnostics.per_motif`)

## Initialization
* Initially, use 1 hour training set and one hour test set.

  Train/test performance gap shrinks as you use more data. If train looks good but test is poor,
  increase `n_train` / `n_test` via `configure_data`.

* If the repository is empty: `build(n_new=10, seed=0)` on the training set,
  then refine, score and store.

## `build` (only API)
* There is **no** `method` argument. Do not pass `method`; expand/pan variants are removed.
* Call shape: `build(n_new=…, seed=…)` — optional `m_per_outer`. Alias `n_atoms` ≡ `n_new`.
* Always appends to the current candidate (empty candidate = cold start).
* Vary `seed` when stuck; prefer small `n_new` (1–3) during careful expansion.

## Phases
* **Retraction** If there are atoms with small median gap, remove them by merging or elimination.
  Finish the phase only when no atoms have median gap < 0.1.
* **Expansion** If no condition for retraction. Add atoms one at a time with
  `build(n_new=1, seed=…)`, then two refine steps. Randomize `seed` each `build` call.
* If progress is hard, raise `m_per_outer` and/or try new `seed`s.

## Logging
Follow the **Markdown log format** section below (from `log_format.md`).
Announce the log path once, then append a section after every `score_and_store`.

Control tools: `configure_data`, `select_smodel`, `list_smodels`, `score_and_store`,
`delete_smodel`, `finish`.
"""

SYSTEM_PROMPT = (
    _SYSTEM_PROMPT_BODY
    + "\n\n---\n\n## build tool (from BUILD.md)\n\n"
    + _BUILD_DOC
    + "\n\n---\n\n## Markdown log format (from log_format.md)\n\n"
    + _LOG_FORMAT
)


def load_system_prompt() -> str:
    """Reload ``prompt.py`` + ``BUILD.md`` + ``log_format.md`` so edits apply on the next run."""
    from analysis.agents.dictionary_improvement_agent import prompt as prompt_mod

    return importlib.reload(prompt_mod).SYSTEM_PROMPT
