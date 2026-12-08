# Tools and Data Reference

Agents call tools; tools do not replace scoring.

**Archive scans**—Site H energy, song detection, per-minute energy and ACF—are written in **optimized C**. They use OpenMP on the CPU and cuFFT on both GPUs when available. Python only schedules files and writes progress.

The main corpus is Site H `df20` on `/mnt/sda/SiteH` (or `/mnt/sdb/SiteH`), indexed by the manifest in `analysis/dict_HMM/find_songs/siteH_all_songs/`. Local LeiData clips live under `/home/yfreund/whale_processing/LeiData/`.

## Table of Contents

1. [Pairs —](#1-pairs--analysis-matrix-profile-pan) `analysis.matrix_profile pan`
2. [GPL —](#2-gpl--analysis-gpl-python-process-v4) `analysis.GPL_Python.process_v4`
3. [Dictionary —](#3-dictionary--analysis-dict-learning--analysis-dictionary-learning-limited-overlap) `analysis.dict_learning` [&](#3-dictionary--analysis-dict-learning--analysis-dictionary-learning-limited-overlap) `analysis.dictionary_learning_limited_overlap`
   - [3.1](#31-randomized-build) `randomized-build`
   - [3.2](#32-pan-build) `pan-build`
   - [3.3](#33-matching-pursuit) `matching-pursuit`
   - [3.4](#34-split) `split`
   - [3.5](#35-analysis-dictionary-learning-limited-overlap) `analysis.dictionary_learning_limited_overlap`
4. [HMM —](#4-hmm--analysis-hmm-run-train-refresh-metrics-write-report) `analysis.HMM.run_train`[,](#4-hmm--analysis-hmm-run-train-refresh-metrics-write-report) `refresh_metrics()`[,](#4-hmm--analysis-hmm-run-train-refresh-metrics-write-report) `write_report`
5. [Site H Energy —](#5-site-h-energy--energy-filter-minute-energy-minute-acf-hires-energy-ratio-py) `energy_filter`[,](#5-site-h-energy--energy-filter-minute-energy-minute-acf-hires-energy-ratio-py) `minute_energy`[,](#5-site-h-energy--energy-filter-minute-energy-minute-acf-hires-energy-ratio-py) `minute_acf`[,](#5-site-h-energy--energy-filter-minute-energy-minute-acf-hires-energy-ratio-py) `hires_energy_ratio.py`
6. [Site H Songs —](#6-site-h-songs--song-detector--hybrid-run-py) `song_detector` [&](#6-site-h-songs--song-detector--hybrid-run-py) `hybrid_run.py`
7. [Periodicity —](#7-periodicity--repeating-peaks--minute-acf-csvs) `repeating_peaks` [& Minute ACF CSVs](#7-periodicity--repeating-peaks--minute-acf-csvs)

---

## 1. Pairs — `analysis.matrix_profile pan`

Find repeated subsequences (correlated pairs) across a range of lengths using Pan Matrix Profile. Default GPL band is 50–500 Hz.

```bash
python3 -m analysis.matrix_profile pan \
  (--series SERIES | --wav WAV | --gpl-dir GPL_DIR) \
  --out OUT [options]
```

| Parameter | Default / Required | Description |
|---|---|---|
| `--series SERIES` | one of 3 required | 1-D or `(rows, T)` `.npy` array |
| `--wav WAV` | one of 3 required | Mono WAV file |
| `--gpl-dir GPL_DIR` | one of 3 required | GPL output folder |
| `--out OUT` | required | Output directory |
| `--signal SIGNAL` | `rms` (WAV) / `bands` (GPL) | WAV: `rms\|bands`; GPL: `energy\|bands\|pca\|full` |
| `--rate RATE` | native STFT cols (GPL) | Signal samples per second (required for `--wav`) |
| `--band-edges BAND_EDGES` | `50,500` | Frequency band edges in Hz for GPL `--signal bands` |
| `--pca-rows PCA_ROWS` | `8` | Number of PCA frequency patterns kept for `--signal pca` |
| `--min-len MIN_LEN` | auto | Minimum motif length (samples/columns) |
| `--max-len MAX_LEN` | auto | Maximum motif length (samples/columns) |
| `--step STEP` | auto | Step size between motif lengths |
| `--top-k TOP_K` | auto | Number of top pairs to keep |
| `--engine {fast,reference}` | `fast` | Matrix profile computation engine |
| `--threads THREADS` | auto | Number of worker threads |
| `--disallow-overlap` | `False` | Require the two copies of a motif not to overlap |
| `--progress` | `False` | Show progress bar over motif lengths |
| `--plot` | `False` | Also write `pan.png` |

---

## 2. GPL — `analysis.GPL_Python.process_v4`

Compute GPL whitened spectrograms and contour island detections from a WAV file or directory of WAV files.

```bash
python3 -m analysis.GPL_Python.process_v4 INPUT_PATH [options]
```

| Parameter | Default / Required | Description |
|---|---|---|
| `input_path` | required (positional) | WAV file or folder containing WAV files |
| `--output-dir OUTPUT_DIR` | next to input | Output directory for detections CSV/MAT and `spectrogram_npy/` |
| `--freq-lo FREQ_LO` | `10` | Lower frequency bound (Hz) for spectrograms and detection |
| `--freq-hi FREQ_HI` | `10000` | Upper frequency bound (Hz) for spectrograms and detection |
| `--intensity-clip-hi-percentile` | `100` | Upper intensity clip for exported spectrograms as a percentile of `sp_whiten` (`100` = no trim) |
| `--params PARAMS` | humpback defaults | JSON parameters file for contour, measurement, and filter switches |

---

## 3. Dictionary — `analysis.dict_learning` & `analysis.dictionary_learning_limited_overlap`

### 3.1 `randomized-build`

Learn a dictionary via random detection seeds, Mallat matching pursuit + PCA refinement, and a coverage-gated outer loop.

```bash
python3 -m analysis.dict_learning randomized-build \
  --gpl-dir GPL_DIR --out OUT [options]
```

| Parameter | Default / Required | Description |
|---|---|---|
| `--gpl-dir GPL_DIR` | required | GPL output folder |
| `--out OUT` | required | Output folder for dictionary and matchings |
| `--n-windows N_WINDOWS` | `None` (all) | Number of GPL windows to use |
| `--window-offset WINDOW_OFFSET` | `0` | First window index to use |
| `--catalog CATALOG` | `None` | Register output folder in this SQLite catalog file |
| `--m-per-outer M_PER_OUTER` | module default | Candidate seeds sampled per outer pass |
| `--min-coverage MIN_COVERAGE` | module default | Stop when time coverage exceeds this fraction |
| `--max-outer MAX_OUTER` | module default | Maximum number of outer passes |
| `--refine-iters REFINE_ITERS` | module default | MP + PCA refinement rounds per pass |
| `--n-components N_COMPONENTS` | module default | Principal components kept per atom |
| `--n-min N_MIN` | module default | Minimum placements required to keep an atom |
| `--init-dictionary INIT_DICTIONARY` | `None` | Warm-start dictionary whose atoms/placements stay fixed |
| `--min-template-width` / `--max-template-width` | module defaults | Allowed seed template width range (columns) |
| `--seed SEED` | `None` | Random seed |
| `--max-relative-distance` | `None` | Reject placements leaving more than this energy fraction unexplained |
| `--post-refine-max-relative-distance` | `None` | Post-refinement unexplained-energy filter |
| `--mp-mode {global,per_window}` | `global` | Global vs. per-window matching pursuit |
| `--overlap {free,limited}` | `free` | Placement overlap policy (`--max-partial-overlap`, `--max-nested-ratio`) |
| `--workers WORKERS` | `None` | Number of MP worker processes |
| `--compute {cpu,cuda,auto}` | `auto` | Compute backend |
| `--verbose` / `--progress` / `--loop-stats` | `False` | Logging, progress bars, and `loop_stats.json` |

### 3.2 `pan-build`

Same outer loop and MP/PCA refinement as `randomized-build`, but seeded from Pan Matrix Profile pairs.

```bash
python3 -m analysis.dict_learning pan-build \
  --gpl-dir GPL_DIR --out OUT [options]
```

Uses all shared input, outer-loop, and MP options from `randomized-build`, plus pan-seeding parameters:

| Parameter | Default / Required | Description |
|---|---|---|
| `--signal {energy,bands,pca,full}` | `bands` | Signal representation for panMP seeding |
| `--pca-rows PCA_ROWS` | `8` | PCA frequency patterns kept when `--signal pca` |
| `--band-edges BAND_EDGES` | `50,500` | Frequency band edges in Hz for `--signal bands` |
| `--lengths-s LENGTHS_S` | module default | Comma-separated motif lengths in seconds |
| `--decimate DECIMATE` | module default | Time decimation factor before panMP |
| `--copy-threshold COPY_THRESHOLD` | module default | Distance threshold for counting motif copies |
| `--min-copies MIN_COPIES` | module default | Minimum copies required for a panMP seed |
| `--dedupe-corr DEDUPE_CORR` | module default | Correlation threshold for deduplicating seeds |
| `--pan-threads PAN_THREADS` | auto | Threads for panMP computation |

### 3.3 `matching-pursuit`

Place a saved dictionary on GPL windows using Mallat matching pursuit.

```bash
python3 -m analysis.dict_learning matching-pursuit \
  --gpl-dir GPL_DIR --dictionary DICTIONARY --out OUT [options]
```

| Parameter | Default / Required | Description |
|---|---|---|
| `--gpl-dir GPL_DIR` | required | GPL output folder |
| `--dictionary DICTIONARY` | required | Output folder of `randomized-build` or `pan-build` |
| `--out OUT` | required | Output folder for placements |
| `--n-windows` / `--window-offset` | `None` / `0` | Window slice to process |
| `--max-repeats MAX_REPEATS` | module default | Maximum placements per atom |
| `--disallow-overlap` | `False` | Disallow overlapping placements |
| `--eps-step-fraction` | module default | Minimum step energy fraction stop rule |
| `--max-relative-distance` | `None` | Reject placements leaving more than this energy fraction unexplained |
| `--overlap {free,limited}` | `free` | Overlap rule (`--max-partial-overlap 0.25`, `--max-nested-ratio 0.5`) |
| `--workers` / `--compute` | `None` / `auto` | Worker count and `cpu\|cuda\|auto` backend |
| `--catalog CATALOG` | `None` | Register output in SQLite catalog |

### 3.4 `split`

Replace one atom in a saved dictionary by two atoms by splitting its patches into two clusters.

```bash
python3 -m analysis.dict_learning split \
  --gpl-dir GPL_DIR --dictionary DICTIONARY --template TEMPLATE --out OUT [options]
```

| Parameter | Default / Required | Description |
|---|---|---|
| `--gpl-dir GPL_DIR` | required | GPL output folder the dictionary was built on |
| `--dictionary DICTIONARY` | required | Dictionary folder (a build or an earlier split) |
| `--template TEMPLATE` | required | `template_id` of the atom to split |
| `--out OUT` | required | Output folder for the new dictionary |
| `--matchings MATCHINGS` | dictionary's own | Take patches from an alternate matching-pursuit run |
| `--epsilon EPSILON` | `0.1` | Size of the `+-` perturbation relative to the atom |
| `--n-trials N_TRIALS` | `10` | Random `+-` starts; best split is kept |
| `--max-refine MAX_REFINE` | `10` | Assign-and-refit rounds per start |
| `--min-relative-reduction` | `0.1` | Accept only when two atoms cut residual error by this fraction |
| `--min-size MIN_SIZE` | `2` | Minimum patches required on each side |
| `--seed SEED` | `None` | Random seed |
| `--catalog CATALOG` | `None` | Register output in SQLite catalog |

### 3.5 `analysis.dictionary_learning_limited_overlap`

Learn a non-subtractive limited-overlap dictionary (each time column covered at most `k` times). Uses **per-patch unit normalization by default**.

```bash
python3 -m analysis.dictionary_learning_limited_overlap \
  --gpl-dir GPL_DIR --out OUT [options]
```

| Parameter | Default / Required | Description |
|---|---|---|
| `--gpl-dir GPL_DIR` | required | GPL output directory |
| `--out OUT` | required | Directory for motifs, means, placements, and counts |
| `--k K` | `1` | Maximum placements covering any single time column |
| `--eps EPS` | `0.01` | Pursuit energy stop as a fraction of the first placement |
| `--w-min` / `--w-max` | `10` / `40` | Min / max detection-crop width (columns) |
| `--m M` | `10` | Seed motifs sampled per outer pass |
| `--n-min N_MIN` | `10` | Minimum placements required to keep a motif |
| `--refine-iters REFINE_ITERS` | `1` | Rebuild rounds per outer pass |
| `--tau TAU` | `0.9` | Drop placements whose unexplained fraction exceeds `tau` |
| `--max-outer MAX_OUTER` | `50` | Maximum outer passes |
| `--min-coverage MIN_COVERAGE` | `0.5` | Stop when column coverage exceeds this fraction |
| `--n-components N_COMPONENTS` | `1` | Principal components kept per rebuilt motif |
| `--no-normalize-patches` | `normalize=True` | Disable default per-patch unit normalization |
| `--seed SEED` | `0` | RNG seed for drawing detection crops |
| `--n-windows` / `--window-offset` | `None` / `0` | Window slice to process |
| `--verbose` | `False` | Print one summary line per pass |

---

## 4. HMM — `analysis.HMM.run_train`, `refresh_metrics()`, `write_report`

Train and score a soft theme-and-song HMM on motif placement sequences.

```bash
python3 -m analysis.HMM.run_train
```

Note: `analysis/HMM/run_train.py` currently reads its recording path and training configuration from module constants (no CLI flags yet); `refresh_metrics()` and `write_report` are Python entry points under `analysis/HMM/` (`analysis/HMM/write_report.py`) that compute fit/stability/gap metrics and write markdown reports.

| Component | Entry Point | Description |
|---|---|---|
| Train HMM | `python3 -m analysis.HMM.run_train` | Fits theme HMM on placement observations for the configured WAV |
| Refresh metrics | `refresh_metrics()` | Recomputes posterior-weighted fit, stability, gap, and boundary-drop scores |
| Write report | `analysis/HMM/write_report.py` | Renders decoded songs, Viterbi paths, and summary tables |

---

## 5. Site H Energy — `energy_filter`, `minute_energy`, `minute_acf`, `hires_energy_ratio.py`

### `pre_processing/c/energy_filter`

```bash
./pre_processing/c/energy_filter [options] [WAV ...]
```

| Parameter | Default / Required | Description |
|---|---|---|
| `WAV ...` | optional | Explicit WAV paths; if given, `--season`/`--count`/`--seed` are ignored |
| `--root DIR` | archive root | Root directory to scan when no WAVs are given |
| `--count N` | default | Number of WAVs to sample |
| `--seed N` | default | Random seed for sampling |
| `--season spring\|winter` | all | Restrict sampled WAVs by season |
| `--segment-sec N` | default | Segment length in seconds |
| `--out CSV` | stdout / default | Output CSV path |
| `--cpu` / `--gpu` | auto | Force CPU (OpenMP) or GPU (cuFFT) |
| `--self-test` | off | Run internal verification test |

### `pre_processing/c/minute_energy`

Computes per-minute mean of 0.5 s whitened 50–500 Hz energy ratios and the 0.1–1 Hz FFT energy fraction.

```bash
./pre_processing/c/minute_energy [options] WAV [WAV ...]
```

| Parameter | Default / Required | Description |
|---|---|---|
| `WAV [WAV ...]` | required | One or more input WAV files |
| `--out-dir DIR` | `/home/yfreund/whale_processing/12TB_results` | Directory for `<WAV>.minute_energy.csv` outputs |
| `--duration-sec N` | full file | Process only the first `N` seconds |
| `--cpu` / `--gpu` | auto | Force CPU or GPU execution |
| `--self-test` | off | Run internal verification test |

### `pre_processing/c/minute_acf`

Computes per-minute peak height and lag (1–20 s) of the autocorrelation of the 0.2 s whitened 50–500 Hz energy ratio.

```bash
./pre_processing/c/minute_acf [options] WAV [WAV ...]
```

| Parameter | Default / Required | Description |
|---|---|---|
| `WAV [WAV ...]` | required | One or more input WAV files |
| `--out-dir DIR` | `/home/yfreund/whale_processing/12TB_results/minute_acf` | Directory for `<WAV>.minute_acf.csv` outputs |
| `--duration-sec N` | full file | Process only the first `N` seconds |
| `--cpu` / `--gpu` | auto | Force CPU or GPU execution |
| `--self-test` | off | Run internal verification test |

### `analysis/dict_HMM/find_songs/siteH_all_songs/hires_energy_ratio.py`

Python helper script for computing high-resolution energy-ratio series on selected Site H spans (configured via script constants; no CLI flags).

---

## 6. Site H Songs — `song_detector` & `hybrid_run.py`

### `analysis/dict_HMM/find_songs/c/song_detector`

Optimized C/cuFFT song detector that places the exported dictionary + theme HMM model on WAV files.

```bash
./analysis/dict_HMM/find_songs/c/song_detector MODEL OUT_DIR WAV [WAV ...]
```

| Parameter | Default / Required | Description |
|---|---|---|
| `MODEL` | required (positional) | Binary model file (`song_model.bin`) containing dictionary atoms and HMM parameters |
| `OUT_DIR` | required (positional) | Directory for detected song CSVs and logs |
| `WAV [WAV ...]` | required (positional) | One or more 10 kHz WAV files to scan |

### `analysis/dict_HMM/find_songs/siteH_all_songs/hybrid_run.py`

Batch runner that gates `song_detector` on files whose 50–500 Hz energy ratio is at least `0.15` and resumes from already-processed stems.

```bash
python3 analysis/dict_HMM/find_songs/siteH_all_songs/hybrid_run.py
```

Note: `hybrid_run.py` uses fixed archive/manifest paths and resume logic with no command-line flags.

---

## 7. Periodicity — `repeating_peaks` & Minute ACF CSVs

Find peaks that repeat with a fixed period in a 1-D energy-ratio or band-energy series (complementing the per-minute ACF CSVs under `12TB_results/minute_acf/`).

```bash
python3 -m analysis.dict_HMM.find_songs.repeating_peaks SERIES [options]
```

| Parameter | Default / Required | Description |
|---|---|---|
| `series` | required (positional) | `.npz` with `t` + `band_energy`/`y`/`ratio`, or CSV `t,y` |
| `--t0 T0` | first sample | Start time (seconds) |
| `--t1 T1` | last sample | End time (seconds) |
| `--smooth-s SMOOTH_S` | module default | Smoothing window in seconds |
| `--min-separation-s` | module default | Minimum spacing between peaks (seconds) |
| `--height-percentile` | module default | Peak height percentile threshold |
| `--prominence-percentile` | module default | Peak prominence percentile threshold |
| `--min-period-s` / `--max-period-s` | module defaults | Allowed repetition period range (seconds) |
| `--top-k TOP_K` | module default | Number of ACF periods to keep |
| `--gap-tol GAP_TOL` | module default | Relative tolerance for `gap ~= period` |
| `--out-dir OUT_DIR` | `None` | Directory to write summary JSON and figure |
| `--plot` | `False` | Write `repeating_peaks.png` |
