# Simple Agent (2022 refine / compare)

## Goal

A fixed pipeline (no LLM) that:

1. Loads the **latest 2023-trained dictionary**
2. **Refines it 10 times** on **10 randomly selected 1-hour spans from 2022** (train)
3. **Scores** original and refined dictionaries on a **disjoint** set of **10 hours from 2022** (test)
4. Writes a **markdown comparison report**

Deliverables:

- This design doc: [simple_agent.md](simple_agent.md) (in this package)
- Package: [analysis/agents/simple_agent/](.) (sibling of [analysis/agents/generic_agent/](../generic_agent/))

```mermaid
flowchart TB
  dict2023["2023 dictionary atoms_final"]
  sample["Sample 20 disjoint 2022 hours"]
  train["Train: 10 hours"]
  test["Test: 10 hours"]
  refine["Refine 10 iterations"]
  dictNew["Refined dictionary"]
  score["Score both on test"]
  report["COMPARISON_REPORT.md"]

  dict2023 --> refine
  sample --> train
  sample --> test
  train --> refine
  refine --> dictNew
  dict2023 --> score
  dictNew --> score
  test --> score
  score --> report
```

## Locked defaults

- **Input dictionary:** [../../dict_HMM/improve_scan_dictionary/results/unnorm_vs_norm_10x/norm_expanded_20/atoms_final/](../../dict_HMM/improve_scan_dictionary/results/unnorm_vs_norm_10x/norm_expanded_20/atoms_final/) (29-motif normalized expand; latest 2023-trained eval dictionary in-repo). Override via `--dictionary`.
- **Span length:** true **hours** — `SPAN_SEC = 3600`, `N_WINDOWS = 48` (48 × 75 s GPL windows). Existing refine scripts use 45 min; this agent intentionally uses 1 hour.
- **Year:** 2022 only, from [../../dict_HMM/find_songs/siteH_all_songs/conforming_songs.csv](../../dict_HMM/find_songs/siteH_all_songs/conforming_songs.csv), same WAV resolve pattern as `refine_2023.resolve_wav`.
- **Sampling:** with fixed `--seed` (default `0`), build candidate 1-hour windows anchored near conforming-song starts (fork of `select_10_spans` in [refine_2023.py](../../dict_HMM/improve_scan_dictionary/refine_2023.py) with `year==2022` and `SPAN_SEC=3600`), shuffle deterministically, take **20** spans, split into **train[0:10]** and **test[10:20]** (disjoint). Persist CSVs under the run output dir.
- **Refine:** 10 iterations of place → keep placements with `unexplained ≤ TAU` (0.4) → `rebuild_motif`, reusing [refine_2023.run_placement](../../dict_HMM/improve_scan_dictionary/refine_2023.py) / `rebuild_motif` / `build_gpu_dict` and the normalized patch handling from [refine_unnorm_vs_norm_10x.refine_loop](../../dict_HMM/improve_scan_dictionary/refine_unnorm_vs_norm_10x.py) (`normalize=True`).
- **Score metrics (test hours only):** `coverage`, `mean_unexplained`, `median_unexplained`, `effective_atoms` (motifs with ≥10 placements), `min_hour_coverage` (min over the 10 test hours). Same metrics for original and refined.
- **Output dir (default):** `analysis/agents/simple_agent/results/run_YYYYMMDD_HHMMSS/` containing `train_hours.csv`, `test_hours.csv`, `original/`, `refined/` (atoms after iter 10), `metrics.json`, `COMPARISON_REPORT.md`.

## Package layout

```
analysis/agents/simple_agent/
  simple_agent.md      # this design doc
  __init__.py
  __main__.py          # python -m analysis.agents.simple_agent
  sample_hours.py      # 2022 hour sampling + train/test split
  refine.py            # load dict, 10× refine on train hours
  score.py             # score a dict on test hours
  report.py            # markdown + metrics.json
  results/             # gitignored run outputs
```

## CLI

```bash
python -m analysis.agents.simple_agent \
  --dictionary analysis/dict_HMM/improve_scan_dictionary/results/unnorm_vs_norm_10x/norm_expanded_20/atoms_final \
  --year 2022 --n-train 10 --n-test 10 --refine-iters 10 --seed 0 \
  --out analysis/agents/simple_agent/results/run_...
```

Requires GPU/CuPy (same as existing refine scripts).

## Report contents

`COMPARISON_REPORT.md` will include:

- Dictionary path, seed, train/test hour lists (file, start_sec, utc)
- Side-by-side metric table (original vs refined, deltas)
- Per-hour coverage table for both dictionaries
- One-paragraph verdict: refined wins if coverage and min_hour_coverage do not drop and mean_unexplained does not rise (simple deterministic rule; no Pareto LLM gate)

## Tests

- Unit test: hour sampler with a tiny fake `conforming_songs`-like frame → 20 spans, disjoint train/test, deterministic under seed
- Unit test: report renderer from two fixed metric dicts → expected markdown table strings
- No GPU required in CI; refine/score remain integration/manual

## Implementation order

1. This design doc ([simple_agent.md](simple_agent.md))
2. Implement `sample_hours.py` (2022, 3600 s, seed, CSV export)
3. Implement `refine.py` wrapping existing GPU refine helpers
4. Implement `score.py` + `report.py`
5. Wire `__main__.py` CLI; gitignore `analysis/agents/simple_agent/results/`
6. Add unit tests for sampler + report
