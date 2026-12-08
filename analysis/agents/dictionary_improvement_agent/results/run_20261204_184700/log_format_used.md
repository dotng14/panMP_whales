# Markdown log format

This file defines what the dictionary improvement agent must write to its **run markdown log** (the file whose path is announced on the chat stream). Follow it exactly. Prefer a single growing file (append a new section after each stored version).

## File

- Path: announce once at start (e.g. store `logs/improvement_log_<year>.md` or the run dir `STEPS`-style log).
- Title: `# Dictionary improvement log — <year>`
- Header (once): year, store path, seed/current version, `n_train` / `n_test`, energy threshold, seed.

## When to append

Append a new `## Step N — v<parent> → v<new>` section **after every successful** `score_and_store` (and once at init if scoring the seed). Do not dump raw tool JSON; summarize.

## Required section skeleton

```markdown
## Step N — vP → vQ

### Action
- **Parent:** vP (path or version id)
- **Tools:** ordered list of tools + key args (e.g. `build(method=randomized, n_atoms=5, m_per_outer=20)` → `refine(n_iters=5)` → `score_and_store`)
- **Why:** 1–3 sentences (which goal metric you were chasing)

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | | | ~0.7 ↑ | |
| n_atoms | | | ~25 (smaller better) | |
| effective_atoms | | | — | |
| mean_unexplained | | | ↓ | |
| min_window_coverage | | | ↑ | |
| max_min_coverage_ratio | | | ~10 ↓ | |
| median_runner_up_gap | | | ≥0.1 ↑ | |

`median_runner_up_gap` **must** be the live placement definition:
**min over atoms** of each atom’s **median** (`explained(leader) − explained(runner-up)`), using `diagnostics.per_motif[].median_gap` (ignore stand-in / heuristic gaps).

Note `score_source` if present (`gpu_run_placement` vs heuristic). Flag constraint warnings.

### Per-atom summary

- Binding atom for gap: id, `median_gap`, `top_runner_up`
- High coverage atoms (top few by `coverage_frac`)
- Low / zero coverage atoms (candidates to eliminate)
- Tight pairs (small `median_gap` / mutual runner-ups → merge candidates)

### Plots (required after each store)

Save images next to the log (or under a `plots/` subdir) and embed them:

1. **Coverage per atom** — bar chart of `coverage_frac` vs motif id  
   `![coverage](…/stepN_vQ_coverage_per_atom.png)`
2. **Gap per atom** — bar chart of per-atom `median_gap` vs motif id, with a horizontal line at **0.1**  
   `![gap](…/stepN_vQ_gap_per_atom.png)`

If you cannot write image files, use a Markdown/ASCII bar table for the same two series (motif id → value), still labeled coverage vs gap.

### Decision
- Keep / branch / delete? Next mutation plan in one sentence.
```

## Init section (before first mutation)

Also record baseline scores + both plots for the starting dictionary (empty repo build or seeded current).

## Closing section (on `finish`)

```markdown
## Final

- **Best version:** vK (path)
- **Best test scores:** (table of the seven metrics above)
- **vs targets:** short checklist (met / missed)
- Embed final coverage + gap plots once more
- Brief lineage: which versions mattered; which failed and why
```

## Do / don’t

- **Do** use live GPU / `score_and_store` metrics for tables and plots.
- **Do** keep sections short; tables + two plots carry the detail.
- **Don’t** paste full `per_motif` JSON; only the summary bullets + plots.
- **Don’t** treat heuristic tool bumps as authoritative when `score_source` is not live placement.
