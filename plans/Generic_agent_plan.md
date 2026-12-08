# Generic SModel Agent Architecture

## Loop

The **LLM** chooses any **SModel** from the **repository** and how the **data selector** builds train/test splits. **Tools** take that starting SModel plus training data and produce a **new SModel**. The new model is **always scored** on held-out **test** data; the full `ScoreCard` feedback is returned to the LLM, and the new model is **always stored** in the repository as a new immutable version. The LLM may later **delete** versions it no longer needs. There is no accept/reject gate — lineage is free: any past version can be the next starting point.

```mermaid
flowchart TB
  llm["LLM"]
  repo["SModel repository"]
  dataSel["Data selector<br/>year, n_train, n_test, energy_thr"]
  train["Train data"]
  test["Test data"]
  tools["Tools"]
  candidate["New SModel"]
  scorer["Score on test data"]

  llm -->|"select any SModel / delete"| repo
  llm -->|"set year / n_train / n_test / energy_thr"| dataSel
  dataSel --> train
  dataSel --> test
  repo -->|"chosen SModel"| tools
  train --> tools
  tools -->|"mutate"| candidate
  candidate --> scorer
  test --> scorer
  scorer -->|"always store + ScoreCard feedback"| repo
  scorer -->|"ScoreCard feedback"| llm
```

1. **LLM configures the data selector** (`year`, `n_train`, `n_test`, `energy_threshold`, optional seed) → fixed **train** and **test** hour sets for this proposal (or for the run).
2. **LLM selects any SModel** from the repository (or a seed / empty model) — not restricted to `current` or to a single linear progression.
3. **Tools** operate on that chosen SModel using **training** data and produce a **new SModel**.
4. **Score** the new SModel on **test** data → a `ScoreCard` of metrics (plus optional deltas / constraint warnings vs. the parent version).
5. **Always store** the new SModel in the repository as a new immutable version (with parent lineage) and return the full ScoreCard feedback to the LLM.
6. Optionally, the LLM **deletes** repository versions that are no longer useful.

Rejected candidates and Pareto gates are gone: every scored candidate that validates is kept until the LLM deletes it.

## Core pieces

- **LLM**: chooses which repository SModel to start from and the data-selector settings; chooses which tool + args to run; may delete versions.
- **Data selector**: builds train vs. test hour sets. Inputs:
  - `year` — mating-season year label (e.g. `2023`)
  - `n_train` — number of hours in the training set
  - `n_test` — number of hours in the test set
  - `energy_threshold` — default **0.15**; keep only hours whose **average** whitened 50–500 Hz energy fraction exceeds this
  - optional `seed` for deterministic sampling

  **Eligible window:** from **October of the previous year** through **the end of May of `year`** (e.g. for `year=2023`: 2022-10-01 … 2023-05-31).

  **Energy gate:** among hours in that window, restrict to those with mean energy fraction > `energy_threshold` (same 0.15 hybrid gate used in the 20-year Site H scan). Then sample `n_train + n_test` eligible hours and split into disjoint train / test. Train feeds tools; test feeds the scorer only.

- **`SModel`**: one versioned model (e.g. motif dictionary, theme HMM) with `describe()`, `validate()`, and a path on disk.
- **Tools**: typed operations that take a chosen SModel + args, run on **training** data, and return a **new** SModel (plus a short summary).
- **Scorer**: evaluates an SModel on fixed **test** data and returns a `ScoreCard`. Metric specs (direction, epsilon, hard floors/ceilings) are **guidance for the LLM** and appear as informational deltas / constraint warnings — they do **not** gate storage.
- **Repository**: immutable versions (`v0001`, `v0002`, …) plus a `current` pointer (updated on each store). Every successful `score_and_store` appends a version with parent lineage. `delete_smodel` removes a version; if it was `current`, the pointer moves to the latest remaining version. The LLM may pick **any** remaining version as the next starting SModel.

## First adapters

### Motif dictionary

Wraps normalized limited-overlap learning / refine / expand / split / merge code under `analysis/dictionary_learning_limited_overlap/` and `analysis/dict_HMM/improve_scan_dictionary/`.

**Tools (on train, from chosen → new):** `inspect_motifs`, `refine_dictionary`, `split_motif`, `merge_motifs`, `expand_from_uncovered`, `prune_small_motifs`.

**Test metrics (guidance):** `coverage` (↑), `mean_unexplained` (↓), `median_runner_up_gap` (↑), `effective_atoms` (↓), `n_atoms` (↓), `min_window_coverage` (↑), `max_min_coverage_ratio` (↓).

### Theme HMM (second)

Wraps `analysis/HMM/`. Tools: `fit_hmm`, `adjust_transitions`, `inspect_decode`. Metrics: fit / stability / gap / boundary_drop as in [master_plan.md](master_plan.md).

## CLI & tests (sketch)

- `python -m analysis.agents run --model motif_dictionary --year 2023 --n-train 10 --n-test 10 --energy-threshold 0.15 --max-steps 10`
- Mock LLM end-to-end: mutate → `score_and_store` → repo gains a version; `delete_smodel` removes one; `select_smodel` can start from any remaining version.
- Unit tests for data selector (season window Oct→May, energy gate, train/test split), scorecard diff feedback, repository versioning + delete.

## Implementation status

Implemented under `analysis/agents/`:

- Core: data selector, `SModel`, tools registry, `ScoreCard`, repository (store + delete), LLM loop.
- LLM loop: Anthropic / OpenAI / Mock; control tools `configure_data`, `select_smodel`, `list_smodels`, `score_and_store`, `delete_smodel`, `finish`.
- Motif dictionary adapter + tools + scorer (GPU live score when available; CPU/metrics fallback otherwise).
- Theme HMM adapter skeleton.
- CLI: `python -m analysis.agents {seed,status,score,run}` and optional `[project.optional-dependencies] agent`.
- Unit tests in `analysis/test/unit/agents/`.

**Data selector:** aligned to `year` / `n_train` / `n_test` / `energy_threshold=0.15`, Oct(prev)–May(year) window, and mean-energy gate when `energy_segments.csv` (or `--energy-csv`) has data. Legacy `sample_size` still works. Year-scoped dictionary loop: `python -m analysis.agents.dictionary_improvement_agent`.

To run with Anthropic:

```bash
pip install -e '.[agent]'
python -m analysis.agents seed --model motif_dictionary --season 2023
# optional: --source /path/to/existing/dictionary
python -m analysis.agents run --model motif_dictionary --year 2023 --n-train 10 --n-test 10 --energy-threshold 0.15 --provider anthropic --max-steps 10
```
