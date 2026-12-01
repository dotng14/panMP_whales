# Improve-motif-dictionary agent: plan

Status: plan only, written 2026-12-01 against `main` at `92e621f`. Nothing here is implemented yet.
The experiments behind it live on branch `ulingampalli_branch`, in
`analysis/dict_HMM/improve_scan_dictionary/ulingampalli_experiments/`. That folder holds `synth.py`, `score.py`
and `ops.py`, and `run_all.sh` reproduces every number below in about 5 minutes on a laptop CPU.

This is the **Improve motif dictionary** agent of the [master plan](master_plan.md): it splits atoms that cover
more than one call, merges atoms that compete for the same calls, and adds atoms where coverage is low. It plugs
into the staging/scorer/registry loop of the [generic agent plan](Generic_agent_plan.md). Short motifs
(0.5–4 s) only. Phrases are covered by [surya_motif_improvement_plan.md](surya_motif_improvement_plan.md).

## 1. Goal

For a named season (e.g. `H_2023`, December–April), start from an accepted motif dictionary. Propose one edit at
a time (split, merge, add, prune, refine, or change the number of components) and keep an edit only when the
held-out ScoreCard says it helps. Every accepted version goes into the registry with its lineage. Success means:

1. on held-out song spans of that season, motifs are explained better *and* each call is owned by one atom;
2. off-song stretches stay quiet;
3. downstream, the theme HMM / `song_detector` finds at least as many conforming songs on held-out recordings,
   with margins no worse than before.

## 2. Why it is needed (from the 12 TB scan)

The Site H scan ([ENERGY_AND_SONGS_PROCESS.md](../analysis/dict_HMM/find_songs/siteH_all_songs/ENERGY_AND_SONGS_PROCESS.md))
ran `song_detector` with `song_model.bin`. That model is the 35-atom `scan_dictionary` (learned from one 2023
recording, wav 3 `SOCAL_H_76_230427_014845`, limited overlap, k=5 PCs, τ=0.4, truncated to 736 rows for 10 kHz
data) plus a 4-theme HMM fitted on a 75-minute span of 27 April 2023. Over 6,795 eligible files it found
2,546 conforming songs, distributed like this:

| years | conforming songs |
|---|---|
| 2008–2017 (10 years) | 105 in total, at most 25 in any year |
| 2018–2021 | 32, 62, 103, 84 |
| 2022 | 359 |
| **2023** | **968** |
| 2024–2026 | 225, 181, 427 |

Songs drift from year to year, so the scan mostly measures how close each year's song is to the 2023 dictionary.
Per-season dictionaries, warm-started from the neighbouring year, are the main reason this agent exists.
Within 2023, the earlier notes ([HIGH_ENERGY_LOW_MOTIFS](../analysis/dict_HMM/improve_scan_dictionary/HIGH_ENERGY_LOW_MOTIFS.md),
[NORMALIZED_PLACEMENTS_SAMPLE](../analysis/dict_HMM/improve_scan_dictionary/NORMALIZED_PLACEMENTS_SAMPLE.md),
[NORM29_RUNNER_UP_GAPS](../analysis/dict_HMM/improve_scan_dictionary/NORM29_RUNNER_UP_GAPS.md)) already found three
problems:
- uncovered high-energy calls;
- one atom (`M008`) absorbing background;
- near-duplicate pairs (`M106`↔`M111`, mean runner-up gap 0.03).

These are exactly what split, merge and add are meant to fix.

## 3. What the experiments showed

I generated synthetic GPL folders with known call types and measured each edit on a held-out folder:
- train and test are separate seeds, 12 windows of 609 columns × 32 rows each, about 230 calls;
- `up` and `down` sweep the same band in opposite directions, the pair a split should separate;
- `tone` and `stack` are clearly distinct types;
- `rare` is about 8% of calls;
- calls have ±1-row frequency jitter and a 12 dB amplitude spread, on half-normal noise.

Ground truth (purity, which types are owned, per-type recall, false-positive placements) checked each metric the
agent would see on real data. Findings, each followed by the design decision it drives:

**F1. A noise floor makes flat "background" atoms win.** Whitened spectrogram magnitudes are non-negative, so
noise has a non-zero mean. A flat positive atom explains 2/π ≈ **0.64** of a pure-noise patch's energy, so its
unexplained fraction is about 0.36, below any usual τ (τ=0.4, 0.5 and 0.7 all failed to stop it). Refining the
raw-data dictionary turned one atom into a background atom: 254 of its 263 held-out placements were on noise,
and specificity fell from 4.8 to 1.1. Merges did the same (false-positive rate 0.29–0.48). After removing the
per-row median floor per window, the same refine kept specificity at about 20, raised purity from 0.88 to 0.96,
and owned all four common types with recall 1.0.
→ **Remove the per-row noise floor before learning *and* scoring**, and score background placements explicitly
(§5). This is very likely what happened to `M008`.

**F2. Mean unexplained over placements is the wrong fidelity metric.** On raw data, the background-atom refine
*improved* mean unexplained from 0.62 to 0.34 while the dictionary got worse. Adding an atom for a real but
hard-to-fit call type made the mean *worse* in 4 of 5 seeds. The residual energy fraction over the evaluation
spans (`energy_after / energy_before` from MP) gets both cases right: 0.66 → 0.72 for the background refine,
and 0.631 → 0.607–0.614 for every correct add.
→ Use residual energy fraction. Drop `mean_unexplained` from the acceptance rule (keep it as a diagnostic only).

**F3. The `split` CLI's own acceptance test cannot tell a mixed atom from a pure one.** It accepted all five
splits on the raw-data dictionary and all five on the refined one:
- relative SSE reduction was 0.13–0.43 for pure and mixed atoms alike;
- the cosine between the two halves overlapped too: 0.47–0.60 for the up/down mixtures, 0.51–0.67 for pure
  atoms.

Splits must be judged on held-out data. With floor-removed data, held-out metrics did separate them:

| split candidate | truth | Δ residual energy | Δ median gap | new mutual pair between edited atoms |
|---|---|---|---|---|
| stack+rare atom (t1, t3) | correct | −0.021 / −0.037 | +0.014 / +0.021 | no |
| pure atoms t0, t2 | spurious | −0.010 / −0.008 | **−0.072 / −0.085** | yes |
| pure tone t4 | spurious (jitter variants) | −0.034 | +0.003 | **yes** |

Residual energy alone accepted the spurious t4 split. Only the new mutual-runner-up pair caught it.
→ Acceptance needs **structural guards** on top of the Pareto rule (§6).

**F4. Merging = fold placements + rebuild, and the rebuild is the dangerous part.** Pruning the redundant atom
alone kept false positives at 0.004–0.033. Folding its placements into the kept atom and rebuilding with PCA
(raw data) created a background atom. On floor-removed data, merging a pair whose dropped atom also owned a type
(`rare`) correctly *raised* residual energy, 0.608 → 0.627. Mutual runner-up does not mean duplicate: here it
meant "one atom of the pair is a mixture".
→ Before merging, check the dropped atom's placements: if the pair is also a split candidate, split first.
Rebuild only from aligned, gated patches, and compare merge against plain prune.

**F5. Add one atom per proposal.** Seeding from poorly explained detections with
`randomized-build --init-dictionary --m-per-outer 1 --max-outer 1` recovered the missing type in **5/5** seeds,
with purity 1.0 and false positives about unchanged (0.15 → 0.15–0.18). The default 5 atoms per pass added duplicates (false positives
0.15 → 0.26). Running to a coverage target with limited overlap kept adding noise atoms: 23 atoms, coverage 0.81,
false positives 0.46.
→ One atom per proposal, and never stop on an absolute coverage target. Coverage must be measured inside
energy-gated song spans, and background placements must be scored.

**F6. Subspace atoms trade identity for energy.** k=3 or 5 PCs per atom gave the lowest residual (0.49–0.53, vs
0.66 for k=1), but purity collapsed to 0.56–0.64: one atom's subspace spans several call types. The
production dictionary uses k=5.
→ Treat k as a per-atom edit gated by the identity metrics (gap, mutual pairs, a cross-atom subspace check), not
as a global constant.

**F7. Plumbing traps the tools must handle:**
- atom `.npy` files from `randomized-build` are **not unit norm** (norms 1.2–1.6, while `split` writes unit
  norm). MP is invariant to this, but any home-grown scorer must normalize;
- the library's `tools.matching_pursuit` defaults to `eps_step_fraction=0.5`, but the CLI uses **0.01**;
- `MatchingPursuitResult` exposes placements as `.loop.matchings`;
- rank-1 builds with free overlap write **4–9% zero-amplitude placements** into `matchings.json`, which inflate
  `n_patches` and feed into `split`. Feed `split` with `--matchings` from a limited-overlap MP run instead;
- there is no merge, prune or refine CLI; `ops.py` on the experiment branch is a prototype.

Caveat: synthetic calls are cleaner than real song. The thresholds in §6 are starting points, to be recalibrated
on 2023 data in milestone M1.

## 4. Data for one season

All of this comes from scan outputs already on disk. No new archive scan is needed to start.

| set | source | use |
|---|---|---|
| song spans | `conforming_songs.csv` (start/end, file, theme starts) for the season | positives: fidelity, ownership, coverage |
| missed-song candidates | minute energy ratios (`/home/yfreund/whale_processing/12TB_results/`, see `MINUTE_ENERGY_SCAN.md`) ≥ 0.15 with no conforming song | where *add* finds seeds; reported separately |
| background controls | minutes with energy ratio < 0.05, same deployments | false-positive and background-atom guard |
| fixed 2023 reference | `selected_2023_spans.csv` (10 spans) | regression anchor, comparable to earlier notes |

- **Split before any learning**, by deployment and day: **train** (edits are learned here), **dev** (the agent
  sees these scores), **test** (seen only at milestone reviews). Keep all of one song in one split.
- **Sample size:** start with about 20 song spans of 10–15 min plus 20 background minutes per split. The median
  conforming song is 750 s.
- **Preprocessing, pinned per dataset:**
  - GPL at the scan settings;
  - 736 rows (12 Hz–4.5 kHz) for 10 kHz `df20` files;
  - per-window, per-row median floor removed (F1).

  Store a `dataset_id` hash of the span list, the preprocessing parameters and the code version.
- **Weak seasons** (2008–2017 have ≤ 25 songs a year): pool adjacent years, or use the energy-gated
  missed-song minutes as unlabeled training data. Song spans then come from the improved dictionary itself, so
  freeze the test spans first.

## 5. ScoreCard

Computed on dev, and on test at reviews, by one deterministic scorer. It wraps the `matching-pursuit` CLI with
`--overlap limited` and the season's pinned options, plus the per-atom score maps prototyped in `score.py`.

| metric | definition | direction | role |
|---|---|---|---|
| `resid_energy` | Σ residual energy / Σ energy over song spans after MP | lower | fidelity (replaces `mean_unexplained`, F2) |
| `span_coverage` | fraction of song-span columns inside a placement | higher | coverage, only inside gated spans |
| `background_rate` | placements per minute on background controls | lower | F1 / F5 guard |
| `median_gap` | explained(winner) − best other atom within ±2 columns | higher | identity |
| `median_specificity` | explained at start / max explained at ±W/2 | higher | rejects flat / blurred atoms |
| `effective_atoms` | exp(entropy of placement shares) | higher, ε | no single-atom takeover |
| `min_span_coverage` | worst song span's coverage | higher | blind-spot guard |
| `n_mutual_pairs` | atom pairs that are each other's most common runner-up | lower | duplicate / mixture signal (F3, F4) |
| `songs_conforming` | conforming songs on dev spans after refitting the theme model (`fit_theme_model.py` → `song_detector`) | higher | downstream check, run at milestone checkpoints, not every step |

Per-atom diagnostics go in the ScoreCard, are shown to the LLM, and drive the proposals:
- placement count;
- background placements;
- specificity;
- gap and top runner-up;
- the variance spectrum of the atom's patches (PC2/PC1 ratio);
- shifted cosine to every other atom;
- k, and whether its subspace contains another atom (projection ≥ 0.8).

## 6. Acceptance rule

Use the generic plan's Pareto-with-tolerance rule on the metrics above, with these ε (to recalibrate in M1):

| metric | ε |
|---|---|
| `resid_energy` | 0.003 |
| `span_coverage` | 0.005 |
| `background_rate` | 5% relative |
| `median_gap` | 0.01 |
| `median_specificity` | 5% relative |
| `effective_atoms` | 0.25 |
| `min_span_coverage` | 0.01 |

On top of that, a candidate is rejected if any of these **guards** fails:
1. **No new mutual-runner-up pair** between two edited atoms (e.g. the two halves of a split) (F3).
2. **No background atom:** every atom has specificity ≥ 2 and ≤ 20% of its placements on background controls (F1).
3. **Support:** every new or edited atom owns ≥ `n_min` dev placements (start at 10; 3 under limited overlap, as on 014845).
4. **Complexity:** an edit that adds atoms must cut `resid_energy` by at least δ = 0.005 per added atom. Otherwise
   it is fitting noise or jitter variants.
5. **Downstream:** at a checkpoint (every 5 accepted edits), `songs_conforming` must not drop. If it drops,
   roll back to the previous checkpoint.

A rejection returns the regressed metrics and failed guards, so the LLM can change its next proposal.

## 7. Tools

Wrap the tools as typed entries in `analysis/agents/tools/` (registry from `analysis/agents/core/tools.py`). Each
mutation runs on the staging copy only and writes a dictionary folder the existing CLIs and catalog can read
(`atoms/`, `matchings.json`, `summary.json`, plus a `lineage.json` that maps old atom ids to new ones).

| tool | when the agent should use it | implementation | work needed |
|---|---|---|---|
| `inspect_dictionary` | every step (read-only) | scorer diagnostics (§5) | port `score.py` without truth; add score-map caching |
| `split_atom(id, n_trials)` | atom with high PC2/PC1, low purity proxy (two runner-up clusters), or many placements | `dict_learning split`, fed `--matchings` from limited-overlap MP on train | held-out acceptance (F3); writes unit-norm atoms |
| `merge_atoms(keep, drop)` | mutual runner-up pair with shifted cos ≥ 0.9 **and** neither atom a split candidate | fold with best shift + gated, aligned rebuild (`merge_similar_atoms` / `ops.py merge`) | CLI; always score against `prune_atom(drop)` as an alternative |
| `prune_atom(id)` | atom failing support or the background guard | drop + re-place | CLI |
| `add_atom(source, seed)` | high-energy uncovered columns in song spans or missed-song minutes | `randomized-build --init-dictionary --m-per-outer 1 --max-outer 1`; alternative: seeds from uncovered segments (`expand_norm_20x.py`) | CLI flags exist; needs seeding restricted to gated spans |
| `refine(iters, tau)` | after a batch of accepted edits | `refine_dictionary` with overlap rule and gate | CLI; only on floor-removed data |
| `set_components(id, k)` | atom with good gap but high residual (raise k), or a subspace containing another atom (lower k) | rebuild that atom with k PCs | per-atom k in the dictionary format |

All tools share one MP configuration: limited overlap and `eps_step_fraction` 0.01, passed explicitly (F7). Use
the GPU path (`--compute cuda`, as in `refine_unnorm_vs_norm_10x.py`) for season-size runs.

## 8. Agent loop

1. Check out the season's current dictionary from the registry. For a new season, warm-start from the nearest
   season's accepted version, re-placed on this season's train spans. Never start from scratch while a neighbour
   exists.
2. Compute the baseline ScoreCard on dev.
3. Each step, the LLM sees the ScoreCard, the per-atom diagnostics, and the last 10 decisions. It proposes **one**
   edit with a stated rationale ("atom 7: two runner-up clusters, PC2/PC1 = 0.6 → split").
4. Apply the edit in staging, check the structure (unit norm, shapes, ids, no NaNs), score, then accept or reject.
5. Fixed order of preference when several diagnostics fire: background/prune → split → merge → add →
   set_components → refine. A split is followed by an automatic merge check on its two halves (F4).
6. Stop at a step budget (e.g. 40), at 8 consecutive rejections, or when no diagnostic fires.
7. Log every step to `runs.jsonl`: proposal, ScoreCard delta, guards, decision, wall time.
8. At each checkpoint, also export the dictionary to the catalog (`python -m database register`) so that
   placements can be inspected in the viewer's Repeated Matches panel.

Human review: the agent's owner looks at the checkpoint report (atom gallery, placements per atom, worst
background placements, songs found) before a version is promoted for scanning.

## 9. Output and handoff

- The registry holds `motif_dictionary/<season>/vNNNN/`: atoms, `lineage.json`, `scorecard.json`,
  `manifest.json` (dataset_id, preprocessing, code commit, parent version).
- Atom ids are never reused. `lineage.json` records splits (`a → a, b`), merges (`a, b → a`), adds and prunes,
  so the theme model and viewer can follow motifs across versions.
- A dictionary change invalidates `theme_model.npz` and `song_model.bin`. The handoff is a refit with
  `fit_theme_model.py` + `export_model.py` to a *new* versioned `song_model.bin`, never overwriting the scan
  model. It also has to record which dictionary and HMM version produced which overlay, as the
  [USER_GUIDE](../USER_GUIDE.md) note asks.

## 10. Milestones

| | deliverable | done when |
|---|---|---|
| M0 | Synthetic harness in `analysis/test/`: generator, truth-aware scorer, the F1–F6 cases as tests | the guards make the right decision on every case in `run_all.sh` |
| M1 | 2023 dataset + scorer on real data; reproduce the `scan_dictionary` and normalized-29 numbers on `selected_2023_spans.csv` | ScoreCard for both, ε and guard thresholds recalibrated from split/merge/add trials checked by eye |
| M2 | Tools of §7 as CLIs + agent tool wrappers, with integration tests on synthetic folders | each tool round-trips a dictionary folder the MP CLI and catalog accept |
| M3 | Agent run on H_2023 starting from `scan_dictionary` | accepted version beats it on test (§6) and on `songs_conforming`; `M106`/`M111` and `M008` resolved or explained |
| M4 | Warm-started runs for 2022 and 2024, then the weak years (pooled) | per-season versions in the registry; drift table (atoms added, split, merged per year) |
| M5 | Rescan a stratified sample (e.g. 5% of files per year) with per-season models | conforming-song counts per year compared with the 2023-model scan |

## 11. Open questions

- **Floor removal on real GPL output:** is a per-row median the right floor estimate, or should it be per
  75-s window percentiles? It must match the C `song_detector` scoring if dictionaries are exported there.
- **Atom width:** 10–40 columns (1.2–4.9 s). Should the agent be allowed to change an atom's width (trim/extend),
  or leave that to the phrase agent?
- **Jitter variants:** when two split halves are frequency-shifted copies of one call (F3, t4), the decision
  should be biological. Keep them merged by default unless the HMM separates them by theme.
- **Concurrent edits:** two agents (motif and phrase) editing linked models need a frozen dictionary version for
  the phrase agent during a run. Coordinate through the registry pointer.
