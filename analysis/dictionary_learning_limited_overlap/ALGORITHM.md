# Limited-overlap dictionary build algorithm

Implementation: [`learn.py`](learn.py) (`learn_limited_overlap`). Typical D0 driver: [`lei23_df20_2h_alt_normalized/build_and_score.py`](../agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized/build_and_score.py).

## Goal

Learn a dictionary of spectrogram atoms (motifs) that **cover** time columns under a hard overlap budget, without subtracting energy from the spectrogram. Placements compete by **explained fraction**; a placement is accepted only if it beats nearby alternatives by a margin (**GAP**).

Coverage of a time column is the number of kept placements that include that column. Each column may be covered by at most **`k`** placements.

## Inputs

| Input | Role |
| --- | --- |
| Train spectrogram windows | Columns to cover; also used to fit the background |
| Seed detections / crops | Candidate patches for new learned atoms (e.g. energy top-K) |
| Width band `[w_min, w_max]` | Allowed atom widths (default 10–40) |

## Outputs

- **Background atoms** (frozen): one family derived from a max-width sliding-window model; used as a **same-width null** for novelty (never marked).
- **Learned atoms**: PCA-refined seeds that survive pursuit, `n_min`, and `tau`.
- **Placements** of learned atoms only, plus per-window coverage counts.

## Scoring a patch

For motif \(M\) and spectrogram crop \(x\) of the same size (optionally unit-normalized):

- Fit coefficients of \(x\) in the motif basis (mean + principal components when `n_components > 1`).
- **Explained fraction** \(e \in (-\infty, 1]\): energy captured by the reconstruction divided by patch energy.
- **Unexplained fraction** \(u = 1 - e\).

Pursuit builds an explained-fraction map for every motif at every valid start time.

## Background (sliding window, per-width null model)

1. For each width \(w \in [w_{\min}, w_{\max}]\), collect sliding crops of width \(w\) (`stride` default `max(1, w_max // 4)`, optional patch cap) and fit an independent frozen mean + top `n_components` PCs. `motif_id == w`.
2. (Legacy) `per_width=False` fits once at `w_max` and truncates to shorter widths.
3. Background is a **same-width null** for novelty only. Placement uses two gates:
   - **Novelty:** \(e_{\text{learned}} - e_{\text{bg},W} \ge \tau_{\text{bg}}\) at the same start (default \(\tau_{\text{bg}}=-0.08\)).
   - **Diversity:** \(e_{\text{learned}}\) beats the best nearby *other learned* score in \(\pm\)`runner_shift` by at least **`gap`** (default `0.05`).
   - **Local uncovered diversity (build):** new seeds on a fully uncovered support diversity-race only other current-pass seeds; committed learned atoms are diversity runners only where the candidate support already overlaps coverage. Default mode is **`on_empty`** (enable only after a failed outer pass); always-on local diversity can hurt eval coverage.
   Background never enters `accept_ids` and is not a diversity runner-up.

## Seeding (coverage-aware residual + birth filters)

1. Build a residual spectrogram by **zeroing already-covered columns**.
2. Prefer detection segments with high uncovered fraction; collect residual-energy crops (plus extras).
3. **Birth filters** (before pursuit), scored on the **full** spectrogram crop:
   - **Novelty at birth:** \(e_{\text{seed}} - e_{\text{bg},W} \ge \tau_{\text{bg}}\) (same threshold as placement).
   - **Affinity reject:** drop if max subspace affinity to any existing *learned* atom \(> \rho\) (default \(\rho=0.85\)): explained fraction of the seed in that atom's basis, or absolute cosine of leading components.
4. Rank surviving seeds by novelty Δ (descending), not raw residual energy.
5. Empty outer passes do not stop immediately — retry with a stricter uncovered policy up to `max_empty_passes`.

## Outer loop (create → pursue → refine)

Initialize dictionary = background family; placements = empty; coverage counts = 0.

Repeat up to `max_outer` passes:

### 1. Sample seeds

- Eligible seed pool: detection crops whose columns still have room under budget `k`, with width in `[w_min, w_max]`.
- Draw up to **`m`** crops at random; each becomes a new unit-norm seed motif (ids start at `w_max + 1`).

### 2. Refine rounds (`refine_iters`)

Each round:

1. **Pursuit** over `dictionary ∪ seeds`:
   - All motifs compete for GAP runner-up scores.
   - Only **current seeds** may accept new placements (`accept_ids = seed_ids`).
   - Previously kept learned placements stay fixed for this pass (`base_kept`).
2. Keep seed placements; drop seeds with fewer than **`n_min`** placements.
3. **Rebuild** each surviving seed from its placement crops (PCA / mean).
4. **Rescore** those placements; drop any with unexplained \(u >\) **`tau`**.
5. Drop seeds that fall below `n_min` after the tau filter.
6. Recompute coverage counts from `base_kept ∪` current seed placements.

### 3. Commit, prune, or stop

- If no seeds survive → stop with `no_survivors` (after `max_empty_passes` empty streak).
- Else append surviving seeds and their placements to the dictionary / kept set.
- **Post-pass prune:** drop learned atoms with \(n_{\text{placements}} \ge n_{\min}\) whose placements have median novelty Δ \(< 0\) or median diversity gap \(< 0.02\).
- Stop early if coverage \(>\) `min_coverage`, or learned count \(\ge\) `max_learned`, or no eligible seeds remain (`no_seeds`), else continue until `max_outer`.

```mermaid
flowchart TD
  bg[Fit sliding W_max BG and truncate]
  seeds[Sample m energy seeds]
  pursue[Pursuit: seeds accept; BG runner-up only]
  dropN[Drop seeds with fewer than n_min placements]
  rebuild[Rebuild PCA on seed placements]
  tau[Drop placements with unexplained greater than tau]
  commit[Commit survivors to dictionary]
  bg --> seeds --> pursue --> dropN --> rebuild --> tau
  tau -->|survivors| commit
  tau -->|none| stopNS[stop no_survivors]
  commit -->|more room| seeds
```

## Pursuit (greedy placement)

For the current compete set and coverage counts:

1. Compute explained-fraction maps for every motif × window.
2. **GAP prefilter** (optional accel): at each start, mask motif scores that do not beat the best *other* motif in a neighborhood of width `± runner_shift` by at least **`gap`**.
3. Repeatedly pick the globally best remaining (motif, window, start) among:
   - motifs in `accept_ids` (if set),
   - starts whose columns all still have count \(< k\),
   - finite (GAP-surviving) scores.
4. Accept that placement, increment column counts over its width, set unexplained \(= 1 - e\).
5. Stop when nothing admissible remains, or explained energy falls below `eps` × the first accepted energy.

Placements **do not** subtract from the spectrogram; overlap is controlled only by the count budget `k`.

## Key knobs (defaults)

Constants in [`learn.py`](learn.py). Values below are the current D0 / lei23 1h-alt settings and the library defaults.

| Knob | Default | Definition |
| --- | ---: | --- |
| `k` | **1** | Max placements covering one time column |
| `max_empty_passes` | **5** | Empty outer passes before stop |
| `bg_per_width` | **True** | Independent PCA null per width (else truncate \(W_{\max}\)) |
| `eps` | **0.01** | Stop pursuit when explained energy \(<\) `eps` × first placement energy |
| `w_min` / `w_max` | **10** / **40** | Allowed atom widths |
| `m` | **30** | Seeds sampled per outer pass |
| `n_min` | **5** | Min placements for a learned atom to survive |
| `refine_iters` | **2** | Rebuild / rescore / tau rounds per outer pass |
| `tau` | **0.6** | Max unexplained fraction \(u = 1 - e\) to keep a placement |
| `max_outer` | **80** | Maximum outer create–pursue–refine passes |
| `min_coverage` | **0.95** | Early stop when fraction of covered columns exceeds this |
| `n_components` | **5** | PCA rank when fitting / rebuilding atoms (incl. background) |
| `normalize_patches` | **True** | Unit-normalize crops for score / rebuild |
| `gap` | **0.05** | Diversity: min margin over nearby *learned* runners-up |
| `tau_bg` | **-0.08** | Novelty: min \(e_{\text{learned}} - e_{\text{bg},W}\) at same width/start |
| `affinity_rho` | **0.85** | Birth: reject seed if max learned affinity exceeds this |
| `runner_shift` | **3** | Half-width (columns) of the learned runner-up neighborhood |
| `max_learned` | **30** | Cap on non-background atoms (`None` disables the cap) |
| `bg_stride` | **`max(1, w_max // 4)`** (= **10** at `w_max=40`) | Sliding-window stride for the `w_max` background fit |
| `bg_max_patches` | **50_000** | Cap on sliding-window patches used to fit background |

Seed-pool helpers used by the D0 builder (not `learn_limited_overlap` knobs): energy **top-K = 40**, detection scan **stride = 8**.

## Evaluate / apply (marking)

When applying the dictionary to a spectrogram (train/test scoring):

- Run the same pursuit with **learned atoms only** in `accept_ids`.
- Background is the same-width novelty null; diversity GAP is learned-only.
- Keep placements with unexplained \(\le tau\).
- Reported coverage and placement tables are **learned-only** (background unmarked).

## D0 builder data path (summary)

1. Load 4×1h whitened df20 blocks: train / test / train / test.
2. Build energy top-K seed detections on **train** only.
3. Call `learn_limited_overlap` with the knobs above.
4. Score pooled train and pooled test with runner-up-only background; write dictionary, plots, and `SUMMARY.md`.
