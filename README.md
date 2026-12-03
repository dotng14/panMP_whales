# panMP_whales

## Command-line tools

Every command, in the order a pipeline uses them. Run them from the repo root
(so `analysis` and `database` import from this checkout, not another one in the
same environment). `--help` on any command prints its full usage.

| Step | Command | Reads | Writes |
|---|---|---|---|
| 1. Spectrogram + detections | `python -m analysis.GPL_Python.process_v4` | WAV (or a folder of WAVs) | GPL output folder |
| 2. Build a dictionary | `python -m analysis.dict_learning randomized-build` (random seeds) or `pan-build` (pan matrix profile seeds) | GPL output folder | dictionary folder |
| 3. Place a dictionary | `python -m analysis.dict_learning matching-pursuit` | GPL output folder + dictionary folder | MP folder |
| — Split one atom in two | `python -m analysis.dict_learning split` | GPL output folder + dictionary folder (+ MP folder) | dictionary folder |
| — Find repeats (no dictionary) | `python -m analysis.matrix_profile pan` | `.npy` series, WAV or GPL output folder | pan folder |
| — Catalog for the web viewer | `python -m database index` / `register` | WAV library, run folders, CSVs | catalog SQLite file |

A whole run, end to end:

```bash
python -m analysis.GPL_Python.process_v4 recording.wav --output-dir GPL_OUT
python -m analysis.dict_learning randomized-build --gpl-dir GPL_OUT --out DICT --seed 0 --catalog catalog.sqlite
#   or: python -m analysis.dict_learning pan-build --gpl-dir GPL_OUT --out DICT --catalog catalog.sqlite
python -m analysis.dict_learning matching-pursuit --gpl-dir GPL_OUT --dictionary DICT --out MP --catalog catalog.sqlite
python -m analysis.matrix_profile pan --gpl-dir GPL_OUT --rate 10 --out PAN --plot
```

The same pipelines as scripts with configured options, one per command:
[`analysis/scripts/pipeline/`](analysis/scripts/pipeline/README.md). Every
file these commands read and write: [`FILES.md`](FILES.md).

### 1. GPL: `process_v4`

```bash
python -m analysis.GPL_Python.process_v4 recording.wav --output-dir GPL_OUT
```

| Option | Default | Meaning |
|---|---|---|
| `input_path` | required | A WAV file, or a folder of WAV files |
| `--output-dir` | | Where `spectrogram_npy/` and the detection CSV go |
| `--freq-lo` / `--freq-hi` | 10 / 10000 Hz | Frequency range for spectrograms and detection |
| `--intensity-clip-hi-percentile` | 100 (no trim) | Upper clip for exported spectrograms, as a percentile of `sp_whiten` |

Details: [`analysis/GPL_Python/README.md`](analysis/GPL_Python/README.md).

### 2. `randomized-build`

```bash
python -m analysis.dict_learning randomized-build --gpl-dir GPL_OUT --out DICT \
  --m-per-outer 5 --n-min 10 --min-coverage 0.2 --seed 0 --verbose
```

Each outer pass samples poorly explained detection patches as atoms, refines
them with matching pursuit, keeps the ones enough patches support, and
subtracts them from the residual. It stops at the first of: coverage reached,
`--max-outer` passes, or no patches left to sample.

| Option | Default | Meaning |
|---|---|---|
| `--gpl-dir`, `--out` | required | Input GPL folder, output folder |
| `--seed` | random | Fix it to make a run repeatable |
| `--m-per-outer` | 5 | Atoms sampled per outer pass |
| `--min-coverage` | 0.2 | Stop once more than this fraction of time bins is explained |
| `--max-outer` | 10 | Stop after this many outer passes |
| `--refine-iters` | 1 | MP + rebuild rounds per pass |
| `--n-min` | 10 | Drop an atom matched to fewer patches than this |
| `--n-components` | 1 | PCA modes per atom; `>1` is subspace MP (not stored in the catalog schema) |
| `--epsilon` | 0.9 | Only sample patches whose residual keeps more than this fraction of their norm (‖r‖ / ‖x‖ > ε) |
| `--min-template-width` / `--max-template-width` | 10 / 20 columns | Detections outside this width are not sampled (`none` = no limit) |
| `--post-refine-max-relative-distance` | 0.9 | After refining, drop placements leaving more than this fraction of energy unexplained (`none` = off) |
| `--verbose` | off | One line per outer pass on stderr |
| `--init-dictionary` | off | Start from this dictionary folder: its atoms and placements stay fixed, and the passes look for new atoms in what they leave. With `--overlap limited`, new placements keep to the rule against the fixed ones. Used for a second stage after a no-overlap build |
| `--n-windows`, `--window-offset` | all, 0 | Use a slice of the windows |
| `--catalog DB` | off | Also register the output in the catalog |

Plus the [shared MP options](#shared-mp-options). Exit codes: 0 success,
1 no atoms survived, 2 bad input. Output files:
[`analysis/dict_learning/README.md`](analysis/dict_learning/README.md#randomized-build).

### 2b. `pan-build`

```bash
python -m analysis.dict_learning pan-build --gpl-dir GPL_OUT --out DICT \
  --lengths-s 1,2,3,4 --m-per-outer 5 --n-min 10 --verbose
```

The same outer loop as `randomized-build`, but each pass takes its seeds from
the pan matrix profile of the residual instead of random detection patches. It
runs the profile once, takes the most unusual pairs, finds every copy of each
pair with one distance profile, averages the copies into a seed, and masks them
so the same call is not seeded twice. MP then refines the seeds, as in
`randomized-build`. It needs no detection CSV.

Takes `--m-per-outer`, `--min-coverage`, `--max-outer`, `--refine-iters`,
`--n-components`, `--n-min`, `--post-refine-max-relative-distance`, `--verbose`,
`--n-windows`, `--window-offset` and `--catalog` with the defaults above, plus
the [shared MP options](#shared-mp-options) and:

| Option | Default | Meaning |
|---|---|---|
| `--signal` | `bands` | What the matrix profile searches: `bands` (default one band, 50–500 Hz), `pca` (top frequency patterns), `full` (every frequency row), `energy` (sum over frequency) |
| `--pca-rows` | 8 | Frequency patterns kept with `--signal pca` |
| `--band-edges` | `50,500` | Band edges in Hz with `--signal bands` |
| `--lengths-s` | 1,2,3,4 | Motif lengths in seconds; each becomes a whole number of STFT columns, and the atom width |
| `--decimate` | 1 | Average every N columns for the search (faster on long recordings); copies are re-aligned to the column afterwards |
| `--copy-threshold` | 0.5 | A copy is closer to the pair's first copy than this fraction of the way from the pair's own distance to the median distance |
| `--min-copies` | 3 | Drop a pair with fewer copies |
| `--dedupe-corr` | 0.9 | Drop a seed whose best shifted cosine with a seed or atom already taken is at least this; after refinement, fold an atom this similar to a busier one of the same pass into it |
| `--pan-threads` | 1 | Matrix-profile threads |

Writes what `randomized-build` writes, with `"command": "pan-build"` and a
`seeder` block in `summary.json`, plus `pan_seeds.jsonl` (per pass: the signal
size, pairs tried, why pairs were skipped, and every seed's pair and copies).
Exit codes as above; a pass that finds no pair with enough copies ends the run
with `empty_pool`. How it works:
[`analysis/dict_learning/README.md`](analysis/dict_learning/README.md#pan-build).

### 3. `matching-pursuit`

```bash
python -m analysis.dict_learning matching-pursuit --gpl-dir GPL_OUT --dictionary DICT --out MP
```

Places a saved dictionary's atoms on the windows and writes the placements
(`matchings.json`) and the energy left (`summary.json`).

| Option | Default | Meaning |
|---|---|---|
| `--gpl-dir`, `--dictionary`, `--out` | required | GPL folder, a `randomized-build` or `pan-build` output folder, output folder |
| `--max-repeats` | no limit | Stop after this many placements |
| `--disallow-overlap` | off | Don't let placements overlap in time within a window |
| `--n-windows`, `--window-offset` | all, 0 | Use a slice of the windows |
| `--catalog DB` | off | Also register the output (and its dictionary, if needed) |

Plus the shared MP options below.

### 3b. `split`

```bash
python -m analysis.dict_learning split --gpl-dir GPL_OUT --dictionary DICT --template 3 --out DICT2
```

Splits the patches of one atom into two rank-1 clusters: it perturbs the atom
by ±ε in a direction uniform on the unit sphere of PCA components 2–5 of the
patches, assigns each patch to the closer of the two, refits each by its first
principal component, and keeps the best of `--n-trials` starts. When two
atoms cut the residual error by at least `--min-relative-reduction`, it writes
a new dictionary folder. The split atom becomes half `a` (same id), half `b`
gets a new id, and the other atoms and placements carry over. Otherwise it
exits 1 and writes only `summary.json`.

| Option | Default | Meaning |
|---|---|---|
| `--gpl-dir`, `--dictionary`, `--template`, `--out` | required | GPL folder, the dictionary folder (a build or an earlier split), the `template_id` to split, output folder |
| `--matchings` | the dictionary's own | Take the atom's patches from this `matching-pursuit` run of the dictionary instead |
| `--epsilon` | 0.1 | Size of the ± perturbation, relative to the atom |
| `--n-trials` | 10 | Random ± starts; the best split is kept |
| `--max-refine` | 10 | Assign-and-refit rounds per start |
| `--min-relative-reduction` | 0.1 | Accept only when two atoms cut the residual error by this fraction |
| `--min-size` | 2 | Fewest patches on each side |
| `--seed` | random | Random seed |
| `--catalog DB` | off | Also register the output, as an edit of its parent dictionary |

### Shared MP options

`randomized-build`, `pan-build` and `matching-pursuit` all take these.

| Option | Default | Meaning |
|---|---|---|
| `--mp-mode` | `per_window` | `per_window`: each window on its own, in parallel. `global`: one best atom per step over all windows |
| `--overlap` | `free` | `free`: placements may overlap freely. `limited`: two placements may share at most `--max-partial-overlap` of the narrower width, or one may lie wholly inside another at least 1 ÷ `--max-nested-ratio` times as wide (a unit in a phrase). With `limited`, use a lower `--n-min` (3 on 014845): each call then counts once |
| `--max-partial-overlap` | 0.25 | With `--overlap limited`. 0: no shared columns except nesting |
| `--max-nested-ratio` | 0.5 | With `--overlap limited`. 0: no nesting; with `--max-partial-overlap 0` too, no two placements share a column |
| `--workers` | all CPUs | Processes for `per_window`; `1` runs serially |
| `--compute` | `auto` | `cpu`, `cuda`, or `auto` (GPU only when it works and the problem is large) |
| `--eps-step-fraction` | 0.01 | Stop when a step removes less than this fraction of the first step's energy |
| `--max-relative-distance` | off | Reject placements leaving more than this fraction of energy unexplained |
| `--progress` | off | Progress bars on stderr |
| `--loop-stats` | off | Write MP counters to `loop_stats.json` |

`--mp-mode`, `--workers` and `--compute` also read `DICT_LEARNING_MP_MODE`,
`DICT_LEARNING_MP_WORKERS` and `DICT_LEARNING_MP_COMPUTE` (then `GPL_COMPUTE`).
`--workers` defaults to every CPU, so on a shared server pass a small number.

### `pan` (pan matrix profile)

```bash
python -m analysis.matrix_profile pan --gpl-dir GPL_OUT --rate 10 \
  --min-len 10 --max-len 50 --step 10 --out PAN --plot
```

| Option | Default | Meaning |
|---|---|---|
| `--series FILE.npy` / `--wav FILE` / `--gpl-dir DIR` | one required | Input: a 1-D or `(rows, T)` array, a mono WAV, or a GPL folder |
| `--signal` | WAV: `rms`; GPL: `bands` | WAV: `rms` or `bands`. GPL: `bands` (default one band, 50–500 Hz), `energy`, `pca`, or `full` |
| `--rate` | GPL: native columns | Samples per second of the signal; required with `--wav` |
| `--band-edges` | `50,500` | Band edges in Hz for `--signal bands` |
| `--pca-rows` | 8 | Frequency patterns kept for `--signal pca` |
| `--min-len` / `--max-len` / `--step` | 32 / 128 / 32 | Motif lengths to scan, in samples of the signal |
| `--top-k` | 10 | Motif pairs to report |
| `--engine` | `fast` | `fast` (numba) or `reference` (MATLAB port, 1 row, slow) |
| `--threads` | 1 | Threads for the fast engine |
| `--plot` | off | Also write `pan.png` |
| `--out` | required | Output folder |

Writes `pan.npy`, `pairs.json`, `pan.json` (and `pan.png`). The signal
options and output format in detail: [`analysis/README.md`](analysis/README.md#pan-matrix-profile).

### Catalog: `python -m database`

```bash
# Scan everything (defaults come from WAV_LIBRARY_ROOTS, CATALOG_RUNS_ROOTS, CATALOG_CSV_ROOTS)
python -m database index --db catalog.sqlite --wav-root /data/recordings --runs-root runs --csv-root csvs

# Add specific run folders or *.motif_segments.csv files
python -m database register --db catalog.sqlite runs/build_a my.motif_segments.csv --label "first try"
```

The web viewer's backend does the same scan on `POST /api/catalog/reindex`.
Details: [`database/README.md`](database/README.md).

The spectrogram UI for hybrid (GPU) jobs paints a slim overview immediately and
streams disk-cached full-res tiles on top so scrolling never blanks — see
[`frontend/spectrogram-loading.md`](frontend/spectrogram-loading.md) and
[`backend/README.md`](backend/README.md). C `song_detector --save-spec` is
optional/offline only; the web path does not use it.

### Tests

```bash
python -m pytest analysis --continue-on-collection-errors
```

The suites, the coverage gate and the parameters the CLI tests use:
[`analysis/test/README.md`](analysis/test/README.md).

## Notes

Deploying

To deploy first commit the code to branch `main` in the github repository.

Then use the command 
```bash
sudo deploy-webserver --pmp
```

Bug
Chrome has a minimum sampling frequency required in order to play a wav file.
