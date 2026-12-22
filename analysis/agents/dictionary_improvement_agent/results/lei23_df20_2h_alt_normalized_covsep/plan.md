# Coverage up, motifs stay separated

## Diagnosis (why last run failed)

| Run | Build cov | Train/test cov | Notes |
| --- | ---: | --- | --- |
| Asymmetric `gap_bg=-0.2` | 0.74 | 0.77 / 0.75 | High cov; weak separation (`median_runner_up_gap=0`) |
| Split gates `τ_bg=0` | 0.36 | 0.45 / 0.40 | Novelty kills ~99% of starts |
| + residual seeds, per-width bg, `k=2` | **0.27** | **0.36 / 0.30** | Worse: stricter null + stacking on covered columns |

Gate stats still show **~99% novelty failures** at `τ_bg=0`. Several kept atoms have placement `median_gap≈0` (e.g. 174, 179, 202, 366) — not well separated. Short widths (10–17) dominate placement counts.

```mermaid
flowchart LR
  seed[Seed crop] --> birth{Birth checks}
  birth -->|fail affinity or novelty| drop[Reject seed]
  birth -->|pass| place[Pursuit]
  place --> nov{Novelty vs bg_W}
  place --> div{Diversity vs learned}
  nov -->|e - e_bg less than tau_bg| mask1[Mask start]
  div -->|margin less than gap| mask2[Mask start]
  nov --> keep[Place if both pass]
  div --> keep
```

## Chosen approach

Keep the split novelty/diversity architecture. Change knobs and add **birth-time** filters so coverage rises without returning to a single soft GAP race against background.

### A. Soften novelty; tighten diversity
In [`learn.py`](analysis/dictionary_learning_limited_overlap/learn.py) defaults / build knobs:

- `tau_bg = -0.05` — allow a small deficit vs same-width null (coverage)
- `gap = 0.05` — stronger learned-vs-learned margin (separation)
- `k = 1` — unique-column coverage; drop `k=2` (it raised placements, not coverage)
- Keep `runner_shift = 3`

### B. Birth-time significance + separation
Before a seed enters pursuit:

1. **Novelty at birth:** on the seed crop, require `e_seed - e_bg_W >= tau_bg` (same threshold as placement).
2. **Affinity reject:** reject if max subspace affinity to any existing learned atom `> rho` with `rho = 0.85` (cosine of leading components / explained fraction of seed in existing basis).
3. Rank candidate seeds by novelty Δ (not raw residual energy).

Implement helpers next to seeding in [`learn.py`](analysis/dictionary_learning_limited_overlap/learn.py) (`_seed_novelty_delta`, `_max_learned_affinity`) and filter inside `learn_limited_overlap` after residual crop collection.

### C. Background null
Keep **per-width PCA** (principled) with the softer `tau_bg`. Do not go back to competing background runners.

### D. Post-pass prune (significance)
After each outer refine, drop learned atoms whose placements have median `(e - e_bg_W) < 0` or median diversity gap `< 0.02`, unless that would remove the only atom covering a region (simple: apply prune only when `n_placements >= n_min`).

### E. Build + report
- New results dir: `lei23_df20_2h_alt_normalized_covsep/` (do not overwrite the failed run).
- Copy/adapt [`build_and_score.py`](analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_bgap_m0p2/build_and_score.py) with knobs above.
- SUMMARY adds a comparison table vs the last three runs and reports per-atom median novelty Δ and median diversity gap.
- Target (success bar): train coverage **≥ 0.50** and median diversity gap of kept atoms **≥ 0.05**; if coverage still < 0.45 after one run, only then nudge `tau_bg` to `-0.08` (do not loosen `gap`).

### F. Tests
Extend [`test_gap_and_length_stats.py`](analysis/test/unit/dictionary_learning_limited_overlap/test_gap_and_length_stats.py):

- seed rejected when affinity to existing learned is high
- seed rejected when novelty Δ < `tau_bg`
- placement still requires both gates with `tau_bg=-0.05` / `gap=0.05`

## Files to change

- [`analysis/dictionary_learning_limited_overlap/learn.py`](analysis/dictionary_learning_limited_overlap/learn.py) — birth filters, seed ranking, prune, knobs
- [`analysis/dictionary_learning_limited_overlap/ALGORITHM.md`](analysis/dictionary_learning_limited_overlap/ALGORITHM.md) — document birth novelty/affinity
- New `.../results/lei23_df20_2h_alt_normalized_covsep/build_and_score.py` + SUMMARY after rerun
- Unit tests as above
