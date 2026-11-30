# Generic SModel Agent Architecture

## Architecture Overview

A single generic agent package (`analysis/agents/`) drives iterative improvement of any statistical model (`SModel`), starting with the normalized motif dictionary and extending to theme HMMs and future phrase models. Every mutation runs in a **staging copy**. The **Scorer** evaluates before vs. after on fixed held-out data and either **exports** the new version globally (updating a versioned registry pointer) or **rolls back** and sends structured failure diagnostics back to the LLM.

```mermaid
flowchart TB
  registry["Global SModel Registry (season + element pointer)"]
  workspace["Isolated Staging Copy (SModel candidate)"]
  llm["LLM Adapter (Anthropic / OpenAI)"]
  tools["Tool Registry (typed JSON-schema tools)"]
  scorer["Scorer + Pareto Acceptance Gate"]
  audit["Audit Log (runs.jsonl)"]

  registry -->|"checkout latest"| workspace
  llm -->|"tool_call(name, args)"| tools
  tools -->|"mutate candidate"| workspace
  workspace -->|"evaluate candidate"| scorer
  registry -->|"baseline ScoreCard"| scorer
  scorer -->|"ACCEPTED: export + bump version"| registry
  scorer -->|"REJECTED: delta + regression reasons"| llm
  scorer -->|"record step"| audit
```

## Core Abstractions (`analysis/agents/core/`)

- **`SModel` protocol** ([analysis/agents/core/smodel.py](analysis/agents/core/smodel.py)):
  - `model_type: str` (e.g., `"motif_dictionary"`, `"theme_hmm"`), `season: str`, `version: int`, `path: Path`.
  - `clone_to(staging_dir: Path) -> SModel`: create an isolated mutable copy for one proposal cycle.
  - `describe() -> dict`: compact JSON summary of current state (e.g., motif count, per-atom counts, runner-up gaps, HMM theme count) injected into the LLM prompt.
  - `validate() -> list[str]`: cheap structural checks (file integrity, shapes, normalization invariants) before expensive scoring.

- **`Tool` and `ToolRegistry`** ([analysis/agents/core/tools.py](analysis/agents/core/tools.py)):
  - Each tool declares `name`, `description`, `input_schema` (JSON Schema), and `run(model: SModel, args: dict) -> ToolResult`.
  - Tools operate **only on the staging `SModel`** and return a structured `ToolResult(ok, summary, artifacts, mutated: bool)`.
  - Read-only inspection tools (`inspect_model`, `inspect_diagnostics`) have `mutated=False` and do not trigger a full scoring/export cycle.
  - Mutation tools (`mutated=True`) mark the staging copy dirty; the LLM can chain one or more mutations and call `submit_for_scoring` (or auto-score after each mutation).

- **`ScoreCard`, `MetricSpec`, and `Scorer`** ([analysis/agents/core/scorer.py](analysis/agents/core/scorer.py)):
  - `MetricSpec(name: str, direction: Literal["higher", "lower"], epsilon: float, hard_floor: float | None = None)`: defines what counts as improvement vs. regression for each criterion.
  - `ScoreCard(metrics: dict[str, float], diagnostics: dict[str, Any], eval_dataset_id: str)`: standardized JSON output matching item 1 of [plans/master_plan.md](plans/master_plan.md).
  - **Pareto-with-tolerance acceptance rule** (`compare_scorecards(before, after, specs) -> Decision`):
    - **Hard floors:** reject immediately if any metric violates its `hard_floor`.
    - **No regression:** every metric must satisfy `delta >= -epsilon` (for `"higher"`) or `delta <= +epsilon` (for `"lower"`).
    - **Strict improvement:** at least one metric must improve by strictly more than `epsilon`.
    - **Structured feedback on rejection:** returns `Decision(accepted=False, regressed_metrics=[...], improved_metrics=[...], unchanged_metrics=[...], problem_summary="...")` so the LLM knows exactly which criteria failed, by how much, and relevant per-atom/per-span diagnostics.

- **Global `ModelRegistry` (Export & Rollback)** ([analysis/agents/core/registry.py](analysis/agents/core/registry.py)):
  - Stores immutable snapshots under `<store_root>/<model_type>/<season>/v0001/`, `v0002/`, ... with `scorecard.json` and `manifest.json`.
  - Maintains an atomic `current.json` pointer (write-temp + `os.replace`) so downstream consumers (scans, HMM trainers, viewer) always read a consistent global `SModel`.
  - Optional hook to register accepted dictionaries into [database/catalog.py](database/catalog.py).

- **`LLMAdapter` and `AgentLoop`** ([analysis/agents/core/llm.py](analysis/agents/core/llm.py), [analysis/agents/core/loop.py](analysis/agents/core/loop.py)):
  - Thin provider-agnostic interface (`complete_with_tools(messages, tools) -> LLMResponse`) with two adapters: Anthropic (`anthropic`) and OpenAI (`openai`), selected by config/env var (`AGENT_PROVIDER`, `AGENT_MODEL`).
  - `AgentLoop.run(max_steps, max_consecutive_rejections)`:
    1. Load baseline `SModel` and baseline `ScoreCard` from `ModelRegistry`.
    2. Clone `SModel` into a fresh staging directory.
    3. Send system prompt + `model.describe()` + baseline `ScoreCard` + available tools to the LLM.
    4. Execute requested tool calls. When the LLM calls `evaluate_and_submit` (or after a mutating tool in single-step mode):
       - Run `model.validate()`, then `scorer.score(candidate)`.
       - Run `compare_scorecards(baseline, candidate_score, specs)`.
       - **If accepted:** `registry.export(candidate, candidate_score, rationale)`, update baseline, start a fresh staging clone, and notify the LLM of the new baseline.
       - **If rejected:** discard staging mutations (reset staging from baseline), append `Decision` + diagnostics to the conversation so the LLM can adjust its strategy, and log to `runs.jsonl`.
    5. Stop when `max_steps` is reached, `max_consecutive_rejections` triggers, or the LLM calls `finish(summary)`.

## Concrete SModel Adapters

### 1. Motif Dictionary Adapter (First Implementation)

Location: `analysis/agents/models/motif_dictionary.py`

- **Wraps existing code:**
  - Normalized learner in [analysis/dictionary_learning_limited_overlap/learn.py](analysis/dictionary_learning_limited_overlap/learn.py)
  - GPU placement and refinement in [analysis/dict_HMM/improve_scan_dictionary/refine_unnorm_vs_norm_10x.py](analysis/dict_HMM/improve_scan_dictionary/refine_unnorm_vs_norm_10x.py)
  - Uncovered-segment expansion in [analysis/dict_HMM/improve_scan_dictionary/expand_norm_20x.py](analysis/dict_HMM/improve_scan_dictionary/expand_norm_20x.py)
  - Splitting and mutual runner-up gap logic from `split_M008` and `NORM29_RUNNER_UP_GAPS.md`
- **Tools exposed to the LLM:**
  - `inspect_motifs`: per-motif placements, coverage, mean unexplained, runner-up gap, top runner-up, and uncovered-window energy stats.
  - `refine_dictionary(n_iters: int)`: run `n_iters` of normalized GPU refinement.
  - `split_motif(motif_id: int, n_trials: int = 20)`: best-of-N random median split in span(PC2–PC5) + rebuild.
  - `merge_motifs(keep_id: int, drop_id: int)`: merge a close/mutual runner-up pair + refine.
  - `expand_from_uncovered(n_new: int, n_trials: int = 20)`: add new normalized motifs from uncovered segments.
  - `prune_small_motifs(min_placements: int)`: drop low-count motifs.
- **Scorer metrics (Pareto-with-tolerance):**
  - `coverage` (`higher`, `epsilon=0.003`, `hard_floor=0.50`)
  - `mean_unexplained` (`lower`, `epsilon=0.002`)
  - `median_runner_up_gap` (`higher`, `epsilon=0.005`)
  - `effective_atoms` (`higher`, `epsilon=0.25`): prevents degenerate single-atom takeover
  - `min_window_coverage` (`higher`, `epsilon=0.01`): guards against high-energy / low-motif blind spots

### 2. Theme HMM Adapter (Second Implementation / Interface Verification)

Location: `analysis/agents/models/theme_hmm.py`

- **Wraps existing code:** [analysis/HMM/run_train.py](analysis/HMM/run_train.py), [analysis/HMM/hmm.py](analysis/HMM/hmm.py), and [analysis/HMM/write_report.py](analysis/HMM/write_report.py).
- **Tools:** `fit_hmm(n_themes, params)`, `adjust_transitions(...)`, `inspect_decode(...)`.
- **Scorer metrics:** `median_fit` (`higher`), `median_stability` (`higher`), `median_gap` (`higher`), `boundary_drop` (`higher`), matching [plans/master_plan.md](plans/master_plan.md).

## CLI Entry Point & Testing

- **CLI:** `python -m analysis.agents run --model motif_dictionary --season 2023 --provider anthropic --max-steps 10` ([analysis/agents/__main__.py](analysis/agents/__main__.py)), plus `score` and `status` subcommands for manual/reproducible checks.
- **Dependencies:** add an optional `[project.optional-dependencies] agent = ["anthropic", "openai"]` group in [pyproject.toml](pyproject.toml) so core analysis stays lightweight.
- **Unit & mock-LLM tests** (`analysis/test/unit/agents/`):
  - Deterministic tests for `compare_scorecards` (accept, single-metric regression reject, within-epsilon noise pass, hard-floor reject).
  - Atomic `ModelRegistry` export and rollback tests.
  - End-to-end `AgentLoop` test with a scripted `MockLLMAdapter` verifying accept -> global export and reject -> rollback + error feedback loop without network or GPU.

## Implementation To-Dos

- `core-abstractions`: Create core agent abstractions (SModel, Tool, ToolRegistry, ScoreCard, Pareto Scorer, ModelRegistry) under `analysis/agents/core/`.
- `llm-and-loop`: Implement pluggable LLMAdapter (Anthropic, OpenAI, and MockLLMAdapter for tests) and AgentLoop with staging/export/rollback + `runs.jsonl` logging.
- `motif-dict-adapter`: Extract shared GPU normalized dictionary operations into reusable functions and build MotifDictionaryAdapter (tools + held-out Pareto scorer).
- `cli-and-deps`: Add CLI entry point (`python -m analysis.agents`) and optional agent dependency group in `pyproject.toml`.
- `tests-and-smoke`: Add unit tests for Pareto scorer, atomic export/rollback, and end-to-end MockLLMAdapter loop, then run a live smoke run on 2023 spans.
- `hmm-adapter-skeleton`: Build ThemeHMMAdapter skeleton against `analysis/HMM/` to validate that the generic SModel interface generalizes cleanly beyond dictionaries.
