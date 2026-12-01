# Surya: phrase dictionary creation and iterative improvement

Status: implementation plan, written 2026-12-01 against repository commit `eb78443`.
The requested filename is retained; the model developed here is specifically a **phrase dictionary**.
Work and feasibility checks belong on `codex/surya-phrase-dictionary-plan`.

## 1. Objective and decisions

Learn season-specific, reusable models of repeated 2–20-second phrases from GPL whitened audio. Produce phrase placements and continuous phrase scores suitable for inspection and a later theme model. Start with Site H 2023, then evaluate transfer to adjacent seasons. A larger short-motif dictionary, or a collection of energy peaks, does not by itself fulfill this objective.

Use multi-band matrix profile to discover candidate phrase intervals, FFT distance profiles to find additional copies, and normalized full-spectrogram template fitting to learn and place phrases. Begin with fixed-duration templates and bounded time shifts. Add duration variants only through scored proposals; defer unconstrained time warping until the fixed-duration baseline is measured. This preserves an implementable starting point and makes phrase length, identity, and boundaries inspectable.

Freeze the short-motif dictionary during a phrase experiment. Its placements are optional diagnostics describing phrase composition, not required inputs or phrase labels. Freeze the preprocessing, split manifest, scoring policy, and feature transform while comparing candidate phrase models.

## 2. Terminology

| Term | Meaning in this plan |
|---|---|
| Short motif / unit | Roughly 0.5–4-second sound below a phrase in the master-plan hierarchy. |
| Atom | A reusable template or low-dimensional patch model; say **phrase atom** for this plan's 2–20-second model. |
| Phrase | An ordered acoustic pattern of units and intervening gaps that recurs. Repeated peaks alone are evidence of periodicity, not proof of a phrase. |
| Phrase dictionary | A versioned set of phrase atoms, preprocessing metadata, thresholds, and provenance. |
| Placement / detection | A scored occurrence of a phrase atom: recording, start, end, identity, fit, and runner-up. |
| Theme / song | A repeated phrase forms a theme; ordered themes form a song. Phrase learning does not assume a universal number of themes. |
| Search signal | Compact band-energy rows used to discover repeats; distinct from the full spectrogram used to learn templates. |
| Matrix profile / distance profile | All-subsequence nearest-neighbor discovery versus one known candidate's distance to every possible start. |
| Support | Independent copies supporting a phrase, with their recording/song/block provenance. Overlapping starts of one occurrence count once. |
| Residual | Full spectrogram minus accepted fitted templates; used to propose additional atoms, never substituted for original audio during evaluation. |
| Staging model | Isolated editable dictionary copied from an accepted version. |
| Harness | Deterministic data preparation, validation, scoring, comparison, logging, and model export; it controls acceptance. |
| Season | Explicit date interval and site, e.g. `H_2023_reference`; do not silently equate calendar years with mating seasons. |

## 3. Relationship to all existing plans

| Reference | How this plan uses it |
|---|---|
| [Master plan](master_plan.md) | Implements the phrase-dictionary agent and the missing phrase scoring layer between motifs and themes; retains the no-regression principle. |
| [Generic agent architecture](Generic_agent_plan.md) | Supplies staging, `SModel`, `ScoreCard`, acceptance, registry, rollback, and agent-loop design. These are proposed interfaces; only parts of the tool layer exist. |
| [Tools reference](tools.md) | Existing GPL, panMP, dictionary, scan, and periodicity commands provide reusable components; the phrase tools below must be added. |
| [Whale song pipeline](whale_song_pipeline.md) | Documents the separate six-theme Gaussian HMM with 12 energy-derived prototype scores. Phrase outputs require a new observation adapter; that HMM is not already consuming this dictionary. |
| [panMP-to-MP design](stage1_panmp_to_mp_design.md) | Reuse batch discovery, distance-profile copies, masking, shifted duplicate checks, and joint refinement. Prefer implemented code over historical “not yet” statements. |
| [Motif representation](how_motifs_are_modeled.md) | Supplies spectrogram-template, placement, and subspace vocabulary. Keep phrase IDs separate from short-motif IDs. |
| [Baseline CLI/tests](baseline_cli_and_tests.md) | Follow file-based reproducible commands, synthetic fixtures, and unit/integration separation; old completion claims do not verify new phrase code. |
| [Catalog and picker](catalog_and_picker.md) | Guides later lineage, naming, and viewer overlays; current dictionary registration does not establish phrase-schema support. |
| [Deployment workflow](production_deploy_workflow.md) | Production automation is a separate proposed task. Accepting a research model does not deploy it. |

Also consult the [root CLI overview](../README.md), [file contracts](../FILES.md), [analysis module map](../analysis/analysis.md), [dictionary implementation](../analysis/dict_learning/README.md), and [viewer guide](../USER_GUIDE.md). Some overview links still use the old `agent_plan1.md` name; the master-plan link above is the current target.

## 4. Inputs from the 12 TB scan

The actual scan reference is [ENERGY_AND_SONGS_PROCESS.md](../analysis/dict_HMM/find_songs/siteH_all_songs/ENERGY_AND_SONGS_PROCESS.md), under `find_songs/siteH_all_songs/`. It reports 6,795 completed eligible 10 kHz df20 files, 2,546 conforming songs, and 879,704 energy segments. These are historical scan counts, not a fresh inventory of available files.

The archive scan used the 35-short-motif `scan_dictionary` plus a four-theme cyclic model exported as `song_model.bin`. The hybrid pass ran energy filtering on each remaining file and invoked the song detector on the **whole file** when any 600-second segment reached ratio 0.15. It did not directly detect phrases. Its 2023-derived model can miss other seasons or unfamiliar phrases.

| Input | Required fields/content | Use and validation |
|---|---|---|
| Archive manifest | recording ID, WAV locator, sample rate, status, acquisition date | Resolve paths through a configurable archive root; validate actual WAV headers and availability. |
| `conforming_songs.csv` | `wav_path`, `file`, `start_sec`, `end_sec`, theme starts and confidence fields | Candidate positive spans and model provenance; pseudo-labels only. Never use detector theme labels as phrase truth. |
| Scan energy tables | recording, interval, whitened band/total ratio | Sample high-energy intervals omitted by song detection and low-energy controls. Historical `energy_segments.csv` is explicitly absent; locate minute results under `/home/yfreund/whale_processing/12TB_results/` or recompute bounded subsets. |
| WAV spans | mono audio, exact file sample offsets | Required acoustic source. Linux paths in scan CSVs must be resolvable on the execution machine. The local Windows checkout does not imply archive access. |
| GPL windows + sidecars | `(F,T)` whitened arrays; sample bounds, hop, FFT length, sample rate, frequency rows | Reuse a compatible cache or run GPL; reject mixed frequency grids until explicitly converted and versioned. |
| Optional short placements | dictionary hash, motif ID, times, fit | Summarize the internal ordering of units; must not determine acceptance labels. |
| Human-reviewed phrases | recording, start/end seconds, phrase-type ID, uncertainty, reviewer | Development calibration and independent test of boundaries/type separation. Include repeated phrases and confusing isolated calls. |

Build `dataset.parquet` with one row per span: `span_id`, `recording_id`, `wav_locator`, `source_hash`, `start_sample0`, `end_sample0`, `sample_rate_hz`, `site`, `season_id`, `split`, `sampling_stratum`, `scan_model_hash`, and optional annotation locator. Intervals are zero-based and half-open. Store `dataset_id = hash(manifest + annotation version + split policy)`.

Split by recording and contiguous deployment/day groups **before** discovery. Put all excerpts of one song and adjacent windows in one split. Use training data to learn atoms and calibration data to freeze thresholds; use a separate development validation set for agent feedback. Keep a final test set inaccessible to proposals, including new dates and negative controls. Repeated feedback makes development validation a tuning set, not an untouched test set. Sample across season dates and sound levels, including energy-positive/detector-negative intervals, to reduce scan-selection bias. First pilot: bounded hours, not all 12 TB.

## 5. Representation and intermediate variables

| Variable | Shape / units | Definition and persistence |
|---|---|---|
| `X_b` | `(F,T_b)`, whitened magnitude | Original GPL data for contiguous block `b`; float32 cache, float64 computations where needed. Never use display/cube-rooted arrays for learning. |
| `time_b` / `valid_b` | `(T_b,)`, file seconds / boolean | Actual frame coordinates and usable frames; preserve missing audio and window-edge gaps. |
| `B` | integer Hz edges | Initial search bands `[50,100,200,300,500,1000]`, clipped only through a declared compatible frequency configuration. Do not mix the 1 kHz-limited 193500 source with 4.5 kHz data without a declared common grid. |
| `Y_b` | `(C,N_b)` | Sum whitened magnitudes within bands, aggregate by actual frame centers to 10 Hz, then standardize with training-only per-band statistics; persist edges, means, scales, binning, and occupancy mask. This is not the scan's sum-of-squares energy ratio. |
| `lengths` | search samples | Initial seconds `{2,3,4,6,8,10,12,16,20}` times 10 Hz. Test denser lengths later. |
| `P_l`, `I_l`, `Z_l` | per valid start | Nearest distance, neighbor index, within-length unusualness; record block IDs and exclusion zone. |
| `copies_q` | rows `(block,start,end,distance)` | Disjoint copies of seed `q`, mapped from search to native audio coordinates. |
| `patch_qi` | `(F,W_q)` | Original spectrogram crop at copy `i`, locally aligned; normalize by Frobenius norm, reject nearly zero patches. |
| `mu_q`, `U_q` | `(F,W_q)`, `(K,F,W_q)` | Mean normalized copy and orthonormal PCA directions of centered copies. Initial `K=1`, increase only with support and validation. |
| `S_qb(t)` | dimensionless | Continuous phrase similarity, evaluated on original data, with invalid starts masked. |
| `placements` | tabular | Thresholded, overlap-resolved events; runner-up and shift specificity calculated before suppression. |
| `R_b`, `covered_b` | `(F,T_b)`, `(T_b,)` | Training residual and union of placement intervals for expansion; save summary rather than every residual by default. |
| `ScoreCard`, `Decision` | JSON | Versioned metrics, sufficient statistics, validation conditions, per-stratum results, and accept/reject reasons. |

Time mapping is a first implementation task. GPL sidecars use 1-based source samples: native column start is `(start_sample - 1 + t_start * hop) / sample_rate`. Record frame-center offsets for binning, FFT support, and crop endpoints explicitly. Existing `ColumnMap` detects crossings and maps columns within windows, but it deliberately rejects cross-window crops. Phrases near 75-second boundaries would be biased by that restriction. Implement a span loader that rereads a contiguous WAV context with the same pinned GPL settings, produces overlapping blocks with at least 20 seconds of context, scores only each core, and deduplicates global placements. Never concatenate unrelated songs, gaps, or recordings as if continuous.

## 6. Build and place the first phrase dictionary

1. **Ingest and cache.** Resolve the dataset, extract bounded contiguous audio, and produce `X_b`, time coordinates, and validity masks. Cache by audio fingerprint, bounds, GPL parameters, and code version. Validate time mapping on a known marker before discovery.
2. **Make search features.** Construct `Y_b` and fixed train/calibration transforms. Use bands first to retain pitch information at manageable cost; energy-only and PCA are explicit ablations. A PCA alternative must persist its training basis rather than refit on evaluation audio.
3. **Discover pairs.** Run `pan_profile` at the phrase lengths in each training block with full-width non-overlap exclusion. Use bounded blocks (initially five minutes of core audio plus context) to control quadratic work. Keep within-length ranks, cycle lengths longest-first, and pool candidates across blocks. If cross-block-only phrases are missed, evaluate a separately budgeted cross-block retrieval pass later.
4. **Find supporting copies.** Use `distance_profile` for a selected seed. Initialize the distance gate as `d_pair + 0.5*(median_valid_distance - d_pair)`, then find non-overlapping local minima, excluding invalid/flat starts. It is a proposal heuristic, not a confidence probability. Start with at least three copies; require support across two distinct song/span groups for promotion. Copies within one song can seed a candidate but cannot establish generalization.
5. **Align and build.** Extract original-resolution copies, align by at most 10% of phrase width in time, normalize, and build `mu_q,U_q`. Mask all copies and reject shifted duplicates at cosine >=0.9. Record original and adjusted endpoints. Check that the mean spans a repeatable multi-unit pattern; an isolated call with padded silence is a negative control, not automatically a phrase.
6. **Jointly place and refine.** For normalized patch `x`, compute `r_q=||x-mu_q-U_q^T U_q(x-mu_q)||^2` and `S_q=clip(1-r_q,0,1)`. Orthonormalize flattened component rows; do not flatten time into frequency order inconsistently. Allow a bounded shift while comparing atoms and apply the same alignment rules in training and inference. Compete all phrase atoms on original data, suppress overlapping phrase events (initial intersection divided by shorter duration >0.25), rebuild from training placements, and repeat at most three times. Record threshold-filtered placements and coverage. Place short motifs independently; their overlap with phrases is expected.
7. **Calibrate detection.** Choose per-atom score thresholds using calibration positives/negatives; freeze them before development validation. Report full precision-recall behavior and calibration sample support. Do not recompute per-recording normalization or choose a threshold on validation to raise coverage.
8. **Inspect failures and iterate.** Use diagnostics to split mixed phrases, merge true duplicates, add uncovered phrase types, adjust boundaries, or prune unsupported atoms. Recompute original-data scores after every proposal, including all unchanged atoms.
9. **Export.** Save immutable phrase dictionary and placements. Generate a review report showing templates, spectrogram copies, internal short-motif sequence diagnostics, competing atoms, failures, and representative negative matches. Preserve stable phrase lineage across edits.

Version 1 uses fixed widths. A later duration-variant proposal resamples training copies into a canonical width and stores an explicit finite duration grid (e.g. 0.9, 1.0, 1.1 times nominal); its score must include multiple-search effects in calibration and original-duration boundaries. No implicit stretching in evaluation.

## 7. Outputs and file contracts

All new commands below are **proposed**, not existing entry points. Keep outputs in a configured research artifact root outside Git for real audio-scale runs.

```text
phrase_runs/<run_id>/
  manifest.json             # schema, commit, source/config/dataset hashes, seed, parent
  config.json               # every option including time/feature/normalization rules
  dataset.parquet           # immutable split manifest; audio locators, not copied audio
  transform.npz             # band scaling; optional trained PCA basis
  candidates.parquet        # pair, length, block/start indices, distance, rank, skip reason
  support.parquet           # seed-to-copy provenance, alignments and distances
  atoms/P0001.npz           # mean, component basis, dimensions, nominal duration
  dictionary.json           # IDs, metadata, per-atom thresholds, support and lineage
  placements/<split>.parquet
  scores/<split>/<block>.npz # file-time start grid, score matrix and validity mask
  metrics/<split>.json      # ScoreCard with units, aggregation, uncertainty, per-stratum metrics
  report.html               # templates, matched/failed patches, timing and ablations
  events.jsonl              # outer-pass logs, failures, wall time, cache hits
```

Placement schema: `placement_id`, `dictionary_version`, `phrase_id`, `recording_id`, `span_id`, `start_sample0`, `end_sample0`, `start_sec`, `end_sec`, `score`, `residual_fraction`, `runner_up_id`, `runner_up_score`, `gap`, `specificity`, `alignment_shift_sec`, `threshold`, `accepted`, `rejection_reason`, `support_group`. Unsupported fields are null with a reason, never fabricated zeros. Store IDs as phrase IDs (`P...`), not the current motif lane's `M...` IDs.

Downstream output `phrase_observations.npz`: score matrix `(n_frames,n_phrases)`, recording-local timestamps, validity mask, phrase-ID ordering, dictionary/transform/calibration hashes. A future HMM adapter can pool these to one-second observations. Phrase scores are features, not normalized emission probabilities. Changing the dictionary requires a compatible downstream refit and paired evaluation; do not overwrite `song_model.bin` or the six-theme NPZ in place.

## 8. Existing code to reuse, and limits

| Implemented source | Pass in / reuse | Required work |
|---|---|---|
| [GPL process](../analysis/GPL_Python/process_v4.py), [loader](../analysis/dict_learning/code/io.py) | WAV, pinned frequency/whitening config; load whitened arrays and sidecars | Bounded span/context extraction, verified time grid, cross-window phrase support. Current detections are not phrase boundaries. |
| [Matrix profile](../analysis/matrix_profile/__init__.py) | `(C,T)` search rows to `pan_profile`, `pan_top_pairs`, `distance_profile` | Valid-start masking, pooled block candidates and search/native index mapping. Flat rows can generate perfect trivial matches; explicitly reject flat candidates. |
| [Signals](../analysis/matrix_profile/signals.py) | Band extraction and optional frequency PCA | Training-only fit/transform API, bin-occupancy metadata and serialized transforms. Current `gpl_rows(kind='pca')` fits a basis on supplied blocks. |
| [Pan seeder](../analysis/dict_learning/code/learn/pan_seeds.py) | Copy thresholding, masking, recentering, shifted similarity patterns | Extract phrase-safe reusable helpers; current seeding assumes per-window placement and native columns. Raising lengths alone does not implement this plan. |
| [Dictionary MP](../analysis/dict_learning/code/mp.py), [tools](../analysis/dict_learning/code/tools.py), [limited-overlap learner](../analysis/dictionary_learning_limited_overlap/learn.py) | Placement optimizations, rebuild/PCA and overlap algorithms | Explicit normalized mean-plus-subspace phrase scorer and adapters; validate CPU implementation first, then GPU parity. Keep spectral and search distances separate. |
| [Report repeat grouping](../analysis/matrix_profile/replicate_report/report_193500.py) | `phrase_groups`, `dedupe_phrase_groups` as algorithm references | Historical report uses different durations/assumptions; extract tested logic rather than importing report side effects or assuming its “phrase” groups satisfy 2–20 s. |
| [Repeating peaks](../analysis/dict_HMM/find_songs/repeating_peaks.py) | Period proposals and periodicity diagnostics | Compare inferred periods to placement sequences; it is not a phrase dictionary or a boundary labeler. |
| [Improvement experiments](../analysis/dict_HMM/improve_scan_dictionary/README.md) | Refinement, normalized fits, split/expansion and runner-up diagnostics | Remove hardcoded short-motif paths; separate development fitting from validation; make generic phrase operations. |
| [Agent tools](../analysis/agents/core/tools.py), [CLI wrappers](../analysis/agents/tools/catalog.py) | `Tool`, `ToolResult`, `ToolRegistry`, schema export and dispatch | Add strict types/ranges, explicit staging ownership and mutation metadata; current tool callbacks receive params and do not enforce the proposed staging protocol. |
| [Catalog](../database/README.md), [viewer backend](../backend/README.md) | Model lineage patterns, tabular annotations and spectrogram review | Versioned phrase records/observation adapters and phrase-ID rendering; do not register phrase folders as short-motif dictionaries without schema support. |

## 9. Tools and agent responsibilities

Reuse the tools documented in [tools.md](tools.md): `gpl_process` for compatible GPL caches; `pan_matrix_profile` for repeat search; `energy_filter`, `minute_energy`, `minute_acf`, `hires_energy_ratio` and `repeating_peaks` for selection/diagnostics; `song_detector` and `hybrid_run` for existing candidate scans. `dict_pan_build`, `dict_matching_pursuit`, `dict_split`, and `dict_limited_overlap` supply algorithms and baselines, not a ready phrase lifecycle. `hmm_train` targets the existing HMM; use a new phrase-observation adapter before downstream experiments. Reuse existing scan tables before scheduling another archive scan.

Implement under `analysis/phrase_dictionary/` (`data.py`, `features.py`, `discover.py`, `model.py`, `place.py`, `edits.py`, `evaluate.py`, `cli.py`, `__main__.py`) and `analysis/agents/models/phrase_dictionary.py`. Expose these tools through `analysis/agents/tools/catalog.py` and document exact flags and units in `tools.md` as they become executable:

| Proposed tool | Inputs | Outputs / model effect |
|---|---|---|
| `phrase_prepare` | dataset manifest, GPL config, cache root | Validated blocks, feature/time caches; no model mutation. |
| `phrase_discover` | training block IDs, lengths, copy/dedupe settings, seed | Candidate/support tables; no accepted model mutation. |
| `phrase_build` | approved candidate IDs, training data, model config | Initial staging dictionary. |
| `phrase_inspect` | candidate ID, optional phrase/span filter | Diagnostics, example patches and suggested failure categories; read-only. |
| `phrase_place` | dictionary version, dataset split, fixed inference config | Scores and placements; no fitting. |
| `phrase_refine` | staging ID, training IDs, bounded iteration count | Rebuilt atoms and placement changes. |
| `phrase_split` | staging ID, phrase ID, trial count, seed | Two children proposed from mixed support, followed by refinement. |
| `phrase_merge` | staging ID, phrase pair, seed | Rebuilt union of training support, one surviving lineage ID. |
| `phrase_expand` | staging ID, uncovered training regions, max new atoms | New seeded phrase atoms; cannot access test data. |
| `phrase_adjust_duration` | staging ID, phrase ID, duration/boundary proposal | Explicit template/grid revision with recalibration on calibration data. |
| `phrase_prune` | staging ID, phrase IDs/support limits | Removed atoms with full provenance. |
| `phrase_evaluate_submit` | staging ID, locked evaluation policy ID | ScoreCard and Decision; registry export only through the harness. |

One orchestrated phrase agent can perform three roles initially: **discover/create** from pairs; **diagnose/improve** using edits; **inspect/report** failures. The deterministic harness owns acceptance. The LLM cannot change validation data, score definitions, thresholds on validation, artifact roots, or registry pointers through mutation tools. Separate correlated-pair and HMM agents may supply candidates or consume outputs through pinned version contracts; simultaneous updates must not invalidate comparisons.

## 10. Harness engineering and scoring policy

Implement the missing generic components proposed in [Generic_agent_plan.md](Generic_agent_plan.md): `SModel`, `MetricSpec`, `ScoreCard`, `Decision`, `Scorer`, `ModelRegistry`, `LLMAdapter`, and `AgentLoop`. Add a `PhraseDictionaryAdapter` with `clone_to`, `describe`, `validate`, and training-only edit operations. Freeze the evaluator implementation hash and policy per campaign; evaluator changes create a new campaign and require rescoring both baseline and candidate.

### Phrase score definitions

Use labeled positive phrase intervals for primary coverage and negative intervals for false positives. Whole-recording coverage is a diagnostic: maximizing it rewards background matching. Report metrics per recording and stratum, with macro averages so a few long/loud files cannot dominate.

| Metric | Definition / direction |
|---|---|
| Phrase event F1 | One-to-one matching to reviewed phrase events at temporal IoU >=0.5, ignoring type for detection; unmatched detections count as false positives. Higher is better. Report type-confusion separately using a training-frozen label map. |
| Positive interval coverage | Length of union of accepted placements intersecting positive annotation intervals, divided by annotated positive duration. Higher; cap at 1. |
| Negative false events/hour | Accepted placements in reviewed non-phrase controls divided by negative hours. Lower. Include isolated-unit, noise and shuffled-order controls. |
| Gap | `S_winner(t)-max_{q!=winner} S_q(t)` at a winner's start, allowing the same bounded alignment for all atoms; own-width comparisons stated explicitly. Report median and lower tail, per phrase. Single-atom models have undefined gap and cannot pass an improvement gate requiring it. |
| Specificity | Half-length shift margin: `S_q(t)-mean(S_q(t-L_q/2),S_q(t+L_q/2))`. Higher. Use a difference because ratios fail near zero. Report valid count, and compare fixed human-positive anchors as well as accepted hits to avoid survivor bias. This is the phrase policy's explicit specialization of the master-plan shifted-score idea. |
| Boundary error | Mean absolute start/end error on matched labeled events, plus event recall so dropping difficult events cannot masquerade as improvement. Lower; unmatched events remain errors in F1. |
| Residual fraction | Mean normalized reconstruction error on fixed annotated phrase crops, with unmatched crops assigned error 1. Lower; also report error conditional on accepted placements. |
| Complexity/support | Atom count, effective used atoms `exp(-sum p_q log p_q)`, independent support groups, parameter count, and per-phrase counts. Diagnostics and predeclared bounds, not automatic rewards for adding atoms. |
| Runtime/memory | Wall time per audio hour and peak memory under a fixed backend and concurrency. Budget gates. |

Initial labeled data may be small. In that case export an exploratory baseline and diagnostics, but do not call unlabeled coverage a validated phrase-quality result. Require positive and negative reviewed support before enabling autonomous promotion. Human review must check ordered multi-unit content, not only acoustic fit. ACF periodicity, adjacent repetition consistency, and short-motif order are supporting diagnostics rather than hard universal criteria.

### Acceptance and reproducibility

Bootstrap a baseline on training and calibration data, then freeze its policy. Set tolerances from repeated deterministic/backend checks and development calibration, with numeric values stored in `evaluation_policy.json` before proposals. Do not borrow the generic short-motif coverage floor of 0.50 for phrase detection. Gate on event F1, positive coverage, negative false events/hour, gap, specificity, boundary error, and fixed-crop residual. Require all enabled metrics within tolerance and at least one strict improvement. Hard gates also enforce valid models, minimum independent support, declared complexity/runtime budgets, complete evaluation, and no missing required metric. Reject failed jobs, nonfinite values, mismatched hashes, insufficient positive/negative exposure, or silently skipped spans.

Store per-recording sufficient statistics and paired recording-level bootstrap intervals. Flag improvements smaller than measured variability; tolerances are fixed policy, not tuned after seeing a candidate. No metric can be silently dropped to make a proposal pass. Zero predictions, zero negatives, no runner-up, and no matched events each have explicit invalid/diagnostic outcomes.

Cache inference by dataset/audio, transform, dictionary, calibration, code and backend hashes. Record seeds, wall time, peak memory, skipped inputs and reasons. Run CPU reference scoring first and compare accelerated scores/placements within declared tolerance. Concurrent proposals share an immutable parent; atomic compare-and-swap promotion rejects or rescores stale-parent proposals. Never expose arbitrary output paths to the LLM. Validate schemas, bound expensive parameters, use subprocess timeouts, and permit writes only inside the assigned staging root.

## 11. Iterating model-improvement loop

```mermaid
flowchart TD
  A[Accepted phrase version + fixed dataset/policy] --> B[Clone staging model]
  B --> C[Inspect poor support, confusion, uncovered regions]
  C --> D[Split / merge / expand / refine / adjust duration / prune]
  D --> E[Validate and calibrate using allowed data]
  E --> F[Score candidate and parent on development validation]
  F --> G{Harness accepts?}
  G -->|yes| H[Immutable new version + lineage + scorecard]
  G -->|no| I[Log regressions; discard mutations]
  H --> B
  I --> B
```

Every proposal records its hypothesis: for example, “two phrase atoms are mutual runner-ups with low gaps; merge them without losing event recall.” Fit only on training data, recalibrate only on calibration data, then submit. The agent receives per-phrase and per-stratum regressions and chooses the next edit. Start with one edit per proposal to make failures attributable. Allow compound edits later if their provenance is recorded.

Initial campaign budget: at most 10 proposals, three consecutive rejections, or a configured GPU-hour limit, whichever comes first. Stop on no useful proposals or budget exhaustion; do not relax the policy automatically. End with the best accepted version, unchanged baseline if none passed, and a report of rejected hypotheses. Run the final test once for the selected version; a test failure sends the work into a new development campaign with a new future test set, rather than repeated tuning on the same test.

Year-to-year warm starts are a later campaign: copy a prior season's accepted dictionary, retain lineage, fit on the new season's training split, and compare against both a from-scratch baseline and the frozen transferred model. Matching phrase identities across seasons is an explicit comparison task; IDs alone do not establish biological continuity.

## 12. Implementation sequence and completion evidence

| Milestone | Build | Completion evidence |
|---|---|---|
| P0: data and contracts | Dataset/time schemas, artifact writer, split audit, archive-path configuration | Same audio cannot leak across splits; known sample markers round-trip; missing archive data produces a useful manifest error. |
| P1: numerical baseline | Band transform, block search, copies, template builder, CPU placement | Planted 2/8/20-second multi-unit phrases recovered; flat/noise and isolated-call padding controls rejected; gaps and window edges handled. |
| P2: real pilot | Bounded 2023 training/calibration/validation spans and reviewed labels | Auditable baseline scorecard and review report; measured runtime and negative false positives; compare energy-only vs bands with fixed data. |
| P3: edit tools | Refine, split, merge, expansion, duration and pruning | Each edit produces a structurally valid isolated candidate; controlled examples show intended behavior and failure cases. |
| P4: harness | Scorer, policy, registry, adapter, logs and CLI | Accept, reject, stale-parent, crash recovery, invalid scores, immutable baseline and cache invalidation tested. |
| P5: agent | Scripted/mock adapter then one configured LLM provider | Scripted accept/reject cycle passes without network/GPU; bounded live run produces replayable tool calls and decisions. |
| P6: integration | Phrase scores/placements, catalog adapter and review lane; downstream comparison | Distinct phrase IDs/times displayed; compatible HMM refit evaluated separately; final held-out phrase report and versioned export. |

Proposed CLIs: `python -m analysis.phrase_dictionary {prepare,discover,build,place,edit,evaluate}` with `--dataset`, `--config`, `--dictionary`, `--out`, and fixed seed where applicable; then `python -m analysis.agents run --model phrase_dictionary --season H_2023_reference ...`. These must be implemented before use. Add independent `score` and `status` commands for reproducible manual operation.

Tests belong under `analysis/test/unit/phrase_dictionary/`, `analysis/test/integration/test_phrase_dictionary_cli.py`, and `analysis/test/unit/agents/`. Verify synthetic ground truth, timing, copy independence, held-out transform behavior, scoring degeneracies, overlap suppression, cross-window deduplication, normalized fit invariants, export/rollback and CLI artifact contracts. GPU tests should compare to the reference rather than only check execution. Keep scientific acceptance tests distinct from code-coverage checks.

## 13. Branch feasibility checks and remaining experiments

The accompanying [contract probe](experiments/surya_phrase_contract_probe.ps1) checks proposed phrase lengths and actual source-sample timing arithmetic using PowerShell, plus existence of the reuse sources. It is a narrow engineering check; it does not measure phrase discovery or quality. See its [result record](experiments/surya_phrase_feasibility.md).

Before implementing the first real pilot, run a seeded numerical experiment against existing `pan_profile` and `distance_profile`: plant two distinct multi-unit patterns at varying amplitudes in multi-band noise, search lengths 2/8/20 seconds, recover disjoint copies, and compare nearest-neighbor and distance-profile distances. Include flat stretches, half-pattern repetitions, boundary-straddling copies, shifted duplicates, and shuffled internal units. Measure recall and false positives at frozen thresholds. Run under a separate experiment directory on this branch, using a clean Python environment; do not write generated audio/arrays or modify accepted dictionaries in Git.

Real data experiments require archive access, compatible GPL caches, the split manifest, reviewed positive/negative phrase spans, and CPU scientific Python (GPU optional until parity). The current Windows host has no discoverable usable Python interpreter (`python` resolves to an inaccessible WindowsApps alias and `uv python find --offline` finds none). Therefore the numerical experiment and archive validation have not been run as part of writing this plan. The branch contract check and static source review must not be cited as scientific validation.
