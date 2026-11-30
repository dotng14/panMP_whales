# Repository Directory Organization

Overview of the top-level directories in `panMP_whales` and the main files in each.

## Root (`/`)

- `README.md` — Project overview and setup.
- `FILES.md` — File index and notes.
- `pyproject.toml` — Python project configuration and dependencies.
- `.gitignore` — Ignored paths (including files > 10 MB).

## `analysis/`

Core signal-processing, detection, dictionary learning, and song-modeling code.

- `README.md`, `analysis.md`, `analysis_cli.md` — Analysis overview and CLI docs.
- `bands.py` — Frequency band definitions.
- `siteH_deployments.md` — Site H deployment metadata.
- `.cursor/rules/project.mdc` — Cursor project rules (spectrogram colormap, 10 MB git limit).

### `analysis/GPL_Python/`
Python port of the GPL whale-call detector, whitening, contours, and measurements.
- `process_v4.py` — `ProcessingOrchestrator` for running GPL on WAV files.
- `gpl_detector.py`, `gpl_signal.py`, `gpl_contour.py`, `gpl_outputs.py` — Detector, STFT/whitening, contour extraction/measurements, and `.npy`/CSV output I/O.
- `notebooks/` — Exploration notebooks (e.g., `wav3_014845_contours_and_measurements.ipynb`, `wav3_014845_energy_ratio_and_detections.ipynb`).

### `analysis/dict_HMM/`
Dictionary placement, 4-theme HMM song segmentation, and Site H scans.
- `01_build_dictionary.md`, `02_place_dictionary.md`, `03_themes_and_songs.md` — Pipeline documentation.
- `c/` — C implementation of the theme HMM (`build/hmm_run`).
- `find_songs/` — Song detection pipeline (`place.py`, `themes.py`, `fit_theme_model.py`, `songs.py`, `c/song_detector.c`, `c/export_model.py`, `c/build/song_model.bin`).
- `find_songs/siteH_all_songs/` — 20-year Site H scan (`run_all.py`, `hybrid_run.py`, `backfill_energy.py`, `run_minute_energy.py`, `conforming_songs.csv`, `manifest.csv`, `energy_and_songs_by_year.md`, `ENERGY_AND_SONGS_PROCESS.md`, `MINUTE_ENERGY_SCAN.md`).
- `improve_scan_dictionary/` — Experiment directory for improving `scan_dictionary`.

### `analysis/dict_learning/` & `analysis/dictionary_learning_limited_overlap/`
Dictionary learning algorithms, matching pursuit, and experiments.
- `dict_learning/code/` — Core dictionary learning and matching pursuit (`core.py`, `mp.py`, `cli.py`, `io.py`, `learn/`).
- `dict_learning/experiments/` — Dictionary learning benchmarks and comparisons.
- `dictionary_learning_limited_overlap/` — Limited-overlap dictionary learner (`learn.py`, `cli.py`).

### `analysis/matrix_profile/`
Pan-Matrix Profile / Matrix Profile signal and motif analysis.
- `signals.py` — Spectrogram signal construction.
- `replicate_report/` — Matrix profile replication reports.

### `analysis/HMM/`
Python HMM training and observation utilities (`run_train.py`, `observations.py`, `plan.md`).

### `analysis/evaluation/` & `analysis/test/`
- `evaluation/core.py` — Evaluation metrics.
- `test/` — Unit and integration test suites (`unit/`, `integration/`).

## `pre_processing/`

Fast C/CUDA pre-processing tools for whitened energy ratios and periodicity across large archives.

- `Initial_plan.md`, `hypothesis_energy_songs.md`, `h81_high_ratio_nosong.md` — Design and energy-vs-song notes.
- `c/` — C/CUDA binaries and source (`energy_filter.c`, `minute_energy.c`, `minute_acf.c`, `Makefile`).
- `results/` — Pre-processing CSVs and yearly energy summaries.

## `backend/`

Web backend API for serving spectrograms, dictionaries, and catalog data.

- `README.md`, `env.example`, `preprocess.py` — Setup and preprocessing entry point.
- `app/` — Application services and routes.
- `scripts/` — Backend utility scripts.

## `frontend/`

React/Vite web UI for browsing recordings, spectrograms, and motifs.

- `README.md`, `recording-picker.md` — UI docs.
- `package.json`, `vite.config.ts`, `index.html` — Build configuration.
- `src/` — Frontend TypeScript/React source.

## `database/`

SQLite catalog for indexing WAV recordings and song segments.

- `README.md`, `schema.sql` — Schema and usage.
- `catalog.py`, `index_existing.py`, `song_segments.py`, `recording_when.py`, `wav_name.py` — Indexing and timestamp parsing.

## `plans/`

Architecture notes, terminology, and project plans.

- `agent_plan1.md` — Current project roadmap and terminology.
- `how_motifs_are_modeled.md` — Motif, atom, and placement modeling overview.
- `whale_song_pipeline.md`, `stage1_panmp_to_mp_design.md`, `catalog_and_picker.md` — Pipeline and UI designs.

## `papers/`

Reference literature on humpback whale song structure.

- `CLAUDE.md` — Notes for working with the papers directory.
- `Payne-SongsHumpbackWhales-1971.pdf`, `Payne - Large Scale Changes over 19 Years in Songs of Humpback.pdf` — Reference PDFs.
- `payne-mcvay-1971-humpback-song.md`, `payne_mcvay_1971_song_structure.md` — Summaries.
