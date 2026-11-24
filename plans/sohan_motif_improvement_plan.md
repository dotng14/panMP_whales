# Sohan: improve-motif-dictionary agent plan

Owner: Sohan. Element: motif dictionary. Season: 2023 at Site H.

This plan is the **Improve motif dictionary** agent from [`master_plan.md`](master_plan.md), built on the architecture in [`Generic_agent_plan.md`](Generic_agent_plan.md). The agent starts from an existing dictionary and improves it with three moves: split, merge and add. The harness scores every move and keeps it only if no score gets worse.

My focus is **the judge**: the scorer, the accept/reject gate and the held-out data. Teammates' plans cover the moves in depth (Uday's experiments F1–F7, Andrew's move rules). The moves are only as good as the rule that decides whether to keep them, and that rule doesn't exist in code yet.

## What exists today

| Piece (from `Generic_agent_plan.md`) | Status |
|---|---|
| `Tool`, `ToolRegistry`, CLI tool catalog | **Exists.** `analysis/agents/core/tools.py`, `analysis/agents/tools/catalog.py` (wraps `split`, `matching-pursuit`, `randomized-build`, …) |
| `SModel` (staging copy, `describe`, `validate`) | Missing |
| `ScoreCard`, `MetricSpec`, `compare_scorecards` (Pareto gate) | Missing |
| `ModelRegistry` (versions + `current.json`) | Missing |
| `AgentLoop`, `LLMAdapter`, mock LLM | Missing |
| Motif tools: `inspect_motifs`, `merge_motifs`, one-atom `expand_from_uncovered`, `prune_small_motifs` | Missing (code exists as scripts: `merge_similar_atoms` in `dict_learning/code/learn/randomized_dictionary.py:423`, `expand_norm_20x.py`, `split_motif.py`, `second_best_pairs.py`) |

## Starting point and data

- **Dictionary:** `scan_dictionary`, 35 atoms, 5 PCs + mean each:
  `/home/yfreund/whale_processing/result/LeiData/SOCAL_H_76_230427_014845.x.limited_overlap_k1_w40_pc5_tau04_m8x32_refine2`
- **Spans:** the 10 song spans in `analysis/dict_HMM/improve_scan_dictionary/selected_2023_spans.csv` (H_75 Jan–Apr, H_76 Sep, H_77 Nov–Dec).
- **Split by recording, before any move is tried:**
  - **train (6 spans):** tools learn from these (refine, expand, split).
  - **dev (2 spans):** the gate scores every move here.
  - **test (2 spans):** scored once at the end, never during the loop.
  - Keep one H_77 span in dev or test so we can see whether a better dictionary holds up later in the season.
- **Background minutes:** about 20 minutes from 2023 Site H with no detected song, taken from the per-minute energy scan in `find_songs/siteH_all_songs/` and including some with high 50–500 Hz energy (ships, other noise). Atoms should not fire here. (`HIGH_ENERGY_LOW_MOTIFS.md` only covers windows inside song spans, so it can't supply these.)

## Scores

These are the `Generic_agent_plan.md` metrics, scored on dev:

| Metric | Better | Tolerance (ε) | Floor |
|---|---|---|---|
| `coverage` | higher | 0.003 | 0.50 |
| `mean_unexplained` | lower | 0.002 | – |
| `median_runner_up_gap` | higher | 0.005 | – |
| `effective_atoms` | higher | 0.25 | – |
| `min_window_coverage` | higher | 0.01 | – |
| `background_fire_rate` (new) | lower | to set from baseline noise | – |

**Gate (Pareto with tolerance):** reject if any floor is broken, or if any metric gets worse by more than its ε. Accept only if at least one metric improves by more than its ε. On reject, send the LLM which metrics failed and by how much.

**Why I added `background_fire_rate`:** coverage can be raised by atoms that fire on noise. Uday's F1 shows flat "background" atoms win once there's a noise floor. This metric catches that.

**Guard, not part of the gate yet:** `dict_HMM` should still find the 7 reference songs on wav 2 + wav 3.

**Setting ε from data:** score the unchanged baseline 5 times with different seeds. If a metric moves more than its ε with no change at all, its ε is too small.

## The loop

1. Check out the current dictionary from the registry into a staging copy.
2. The LLM reads `describe()`: per-atom placements, residual, runner-up and gap, plus the current ScoreCard.
3. The LLM picks **one** move and gives a one-line reason ("atom 21: 3x median placements, residual 0.41 → split").
4. The tool runs on the staging copy, then re-places on train + dev and refines once.
5. `validate()`, then score on dev, then `compare_scorecards`.
6. **Accepted:** export as a new version and bump `current.json`. **Rejected:** throw away the staging copy and send the failure reasons back.
7. Log one line to `runs.jsonl`. Stop after N rejections in a row or at the step budget.

The LLM only picks moves. Tools compute, and the gate decides.

## Log line (`runs.jsonl`)

```json
{"season": "2023", "step": 12, "parent": "v0011", "move": "split",
 "args": {"motif_id": 21, "n_trials": 20, "seed": 0}, "reason": "atom 21: 3x median placements, residual 0.41",
 "before": {"coverage": 0.61, "mean_unexplained": 0.52, "median_runner_up_gap": 0.07},
 "after":  {"coverage": 0.61, "mean_unexplained": 0.50, "median_runner_up_gap": 0.09},
 "decision": "accept", "regressed": [], "improved": ["mean_unexplained", "median_runner_up_gap"], "version": "v0012"}
```

## What I'll build this week

These map to Yoav's to-dos `core-abstractions` (scorer + registry part) and `tests-and-smoke`.

1. **`core/scorer.py`:** `MetricSpec`, `ScoreCard` and `compare_scorecards`, with unit tests for four cases: accept, one-metric regression, change within ε passes, floor broken.
2. **`core/registry.py`:** versioned snapshots plus an atomic `current.json`. Tests for export and rollback.
3. **Dictionary loader fix:** `scan_dictionary`'s `summary.json` lists `"motifs"`, but the loader (`dict_learning/code/cli.py:417`) wants `"atoms"`, and each mean is a separate `mean_NNN.npy`. Without a fix, the tools can't open the starting dictionary.
4. **Scorer for one dictionary folder:** compute the six metrics above on dev from a dictionary folder + placements. Reuse the code in `refine_unnorm_vs_norm_10x.py` and `evaluation/core.py`.
5. **Baseline = v0001:** score `scan_dictionary`, run the 5-seed noise check, and set ε.
6. **Hand-run 3 moves through the gate** (one split, one merge, one add) before an LLM drives it.

**Done when:** tests pass, v0001 and its ScoreCard are in the registry, and 3 hand moves each have a logged accept/reject.

## Risks

- **Matching pursuit bug.** In global mode, `mp_step` subtracts the winning placement before the stopping check, so a step that should be rejected still changes the residual. Subspace MP always runs global, so this touches every re-placement. Fix it, or show it doesn't move the scores, before trusting small deltas.
- **Split shape.** The `split` CLI makes rank-1 halves, but our atoms are 5-PC. Yoav's `split_motif` (median split in PC2–PC5) should be the version the agent uses. Uday's F3 shows the CLI's own test accepts bad splits.
- **Overfitting dev.** The gate looks at dev hundreds of times. That's why test is separate and used once.
- **Two agents, one dictionary.** If the phrase agent (Surya) reads the dictionary while this agent edits it, it should pin a version, not read `current.json`.

## Questions for Yoav

1. Is the gate on dev only, or must a move also not hurt train?
2. Should `background_fire_rate` be a gate metric?
3. Which split of the 10 spans into train/dev/test do you want, or is splitting by recording fine?
4. Who owns which to-do in `Generic_agent_plan.md`? I'd like the scorer, the registry and the tests.
