# Dictionary Improvement Agent

Specialized agent that **inherits** the loop from [Generic_agent_plan.md](Generic_agent_plan.md) and narrows it to **improving a motif dictionary for one year**.

Package path when implemented: `analysis/agents/dictionary_improvement_agent/` (sibling of `generic_agent` / `simple_agent`).

## Directions to the LLM (system prompt)

Use this text in full:

---

You are an expert in whale songs, specifically humpback whales. You are given a year and a dictionary and your goal is to improve the performance of the dictionary with respect to the given year.

In each improvement operation you direct the data selector to select training and test data for the year.

Some hints about using the tools and the results from the scorer:

- If coverage is low, use pan_build or randomized_build to add atoms to the dictionary.
- If the coverage of an atom is very low, eliminate it.
- If the coverage of an atom is very high, split it.
- If there are two atoms that are paired as leader and runner-up with a small gap many times, merge them.
- Follow each alteration with 2–10 iterations of refinement.

After you produce a new dictionary, call `score_and_store` so it is scored on test data and **always written** into the repository as a new version. You get the full ScoreCard feedback (metrics, deltas vs parent, constraint warnings). There is no accept/reject gate. Use `select_smodel` to start the next mutation from **any** stored version (not only the latest). Use `delete_smodel` to drop versions you no longer need. Use `list_smodels` to see what is in the repository.

---

Supporting context the runtime also injects each turn (not part of the prose above): current dictionary `describe()`, baseline ScoreCard, Data Selector knobs (`year`, `n_train`, `n_test`, `energy_threshold`, seed), repository version list, and tool schemas for Build / Split / Merge / Refine / Eliminate / `configure_data` / `select_smodel` / `list_smodels` / `score_and_store` / `delete_smodel`.

## Shared loop

Same architecture as [Generic_agent_plan.md](Generic_agent_plan.md):

- LLM selects **any** dictionary version from the repository and configures the data selector.
- Tools mutate a candidate on **train** hours only.
- Scorer evaluates on **test** hours; ScoreCard feedback **always** returns to the LLM.
- **Every** validated candidate is stored as a new immutable version (with parent lineage).
- LLM may delete unused versions; next steps may branch from any remaining version.

```mermaid
flowchart TB
  llm["LLM dictionary expert"]
  dataSel["Data selector year n_train n_test energy_thr"]
  train["Train hours"]
  test["Test hours"]
  tools["Build Split Merge Refine Eliminate"]
  candidate["New dictionary"]
  scorer["Score on test"]
  repo["Dictionary repository"]

  llm --> dataSel
  dataSel --> train
  dataSel --> test
  llm -->|"select any / delete"| repo
  repo --> tools
  train --> tools
  tools --> candidate
  candidate --> scorer
  test --> scorer
  scorer -->|"always store + ScoreCard feedback"| repo
  scorer -->|"ScoreCard feedback"| llm
```

## Data Selector

Same contract as the Generic plan.

**Inputs:**

| Parameter | Meaning |
|---|---|
| `year` | Mating-season year label (e.g. `2023`) |
| `n_train` | Number of hours in the training set |
| `n_test` | Number of hours in the test set |
| `energy_threshold` | Default **0.15**; keep hours whose mean whitened 50–500 Hz energy fraction exceeds this |
| `seed` | Optional; deterministic sampling |

**Eligible window:** October of the previous year through the end of May of `year` (e.g. for `year=2023`: 2022-10-01 … 2023-05-31).

**Energy gate:** Among hours in that window, keep only those with mean energy fraction > `energy_threshold` (same hybrid gate as the 20-year Site H scan). Then sample `n_train + n_test` eligible hours into disjoint train / test sets.

Train feeds mutation tools; test feeds the scorer only.

## Tools

| Tool | Role |
|---|---|
| **Build** | Add atoms when overall coverage is low: `pan_build` or `randomized_build` ([tools.md](tools.md) / `analysis.dict_learning`), warm-start / expand from uncovered segments |
| **Split** | If an atom’s coverage is **very high**, split it (`dict_split` / limited-overlap split) |
| **Merge** | If two atoms are often leader/runner-up with a **small gap**, merge them |
| **Refine** | After each alteration, run **2–10** refinement iterations on train hours |
| **Eliminate** (prune) | If an atom’s coverage is **very low**, drop it |

Read-only helpers: `inspect_motifs` and scorer per-motif tables (coverage, runner-up gap, top runner-up).

### Decision hints (defaults; LLM may override with rationale)

- **Low overall coverage** → Build
- **Atom `coverage_frac` ≪ median** (below a floor or much below peers) → Eliminate
- **Atom `coverage_frac` ≫ peers** / large `n_placements` → Split
- **Mutual or frequent runner-up + small mean/median gap** → Merge
- Always **Refine(2..10)** after Build / Split / Merge / Eliminate before `score_and_store`

## Scorer (feedback only — no gate)

Motif metrics (guidance for the LLM):

- `coverage` (↑)
- `mean_unexplained` (↓)
- `median_runner_up_gap` (↑)
- `effective_atoms` (↓)
- `n_atoms` (↓) — dictionary size
- `min_window_coverage` / min-hour coverage (↑)
- `max_min_coverage_ratio` (↓) — max atom `coverage_frac` / min atom `coverage_frac` among atoms with coverage > 0

**Target constraints** (surfaced as warnings in ScoreCard feedback; they do **not** block storage):

- `n_atoms` ≤ 35
- `coverage` ≥ 0.7
- `median_runner_up_gap` ≥ 0.1
- `max_min_coverage_ratio` ≤ 100

Plus per-motif diagnostics (as in `simple_agent`): placements, `coverage_frac`, mean/median runner-up gap, top runner-up — so Merge / Split / Eliminate decisions are grounded.

- Every validated candidate is **stored** and the full ScoreCard (vs parent) is returned to the LLM.
- The LLM decides which stored versions to keep, delete, or branch from next.

## CLI sketch

```bash
python -m analysis.agents.dictionary_improvement_agent run \
  --year 2023 \
  --dictionary PATH \
  --n-train 10 \
  --n-test 10 \
  --energy-threshold 0.15 \
  --provider anthropic \
  --max-steps 10
```

## Implementation notes

- Reuse `analysis/agents/generic_agent/` loop, registry (store + delete), and LLM adapters.
- Align Data Selector with Generic plan (Oct→May window + energy gate); current generic/simple selectors still need that update.
- **Build** → `pan_build` / `randomized_build` or uncovered-segment expand.
- **Refine** → existing GPU refine (e.g. simple_agent / `refine_unnorm_vs_norm_10x` path).
- **Merge / Split / Eliminate** → motif adapter / `dict_learning` split + limited-overlap prune/merge patterns.
- Per-motif gap tables: same approach as `simple_agent` scorer / `second_best_pairs`.
