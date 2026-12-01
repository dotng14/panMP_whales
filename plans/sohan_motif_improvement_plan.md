# Sohan: improve-motif-dictionary plan — noise stamps and tracked stamps

Owner: Sohan. Element: motif dictionary. Builds on [`master_plan.md`](master_plan.md) and
[`Generic_agent_plan.md`](Generic_agent_plan.md).

**Scope.** This plan adds two things the other motif plans don't cover:

1. **Noise stamps:** atoms whose job is to absorb background, so whale atoms stop doing it.
2. **Tracked stamps:** each atom follows the song's slow drift through time, month by month, from 2023 outward.

It reuses Uday's ScoreCard, acceptance rule and guards
([`ulingampalli-motif_improvement_plan.md`](ulingampalli-motif_improvement_plan.md) §5–6) as the judge, and his
split/merge/add/prune agent loop (§7–8) for structural edits. It does not redefine them.

## 1. Problems this plan targets (measured)

| Problem | Evidence |
|---|---|
| The dictionary only fits 2023 | Site H scan with `scan_dictionary`: 968 conforming songs in 2023, 359 in 2022, 225 in 2024, ≤ 25 per year in 2008–2017 (`conforming_songs.csv`). By season: 2021-22 333, 2022-23 773, 2023-24 427. |
| Atoms absorb noise | Atom 21 is a broadband smear (mean image) and takes 2,163 of 10,999 placements (20%) on the 10 spans in `selected_2023_spans.csv`; the median atom has 293. A flat positive atom explains about 64% of pure-noise energy (Uday F1). |
| Fit drifts inside 2023 (weak evidence) | The dictionary was learned on 27 Apr 2023. On 17 Apr: coverage 0.60, unexplained 0.258 (best of the 10 spans). On Jan–Mar: 0.35–0.49 and 0.29–0.30. But Sep and Nov fit well (0.67–0.69), so this is a hint, not proof. One span per date. |

## 2. Part A — noise stamps

**Idea.** Like dark-frame subtraction in a camera: model the noise explicitly instead of hoping atoms ignore it.
Speech recognition does this with "garbage" or "filler" models: a keyword only counts if it beats the filler.

**Recipe.**
1. **Zero-mean atoms for scoring.** Subtract each atom's per-row mean before computing the fit, so a flat noise
   floor scores about 0 (normalized cross-correlation, Lewis 1995). This attacks the 64% problem at its root and
   complements Uday's per-row floor removal.
2. **Add 2–4 noise atoms:** flat, broadband, and ship-tonal. Learn them from background minutes (energy ratio
   < 0.05, same deployments, as in Uday §4). They take part in matching pursuit like any atom. Their placements are
   dropped before the theme HMM, so the HMM and `theme_model.npz` don't change.
3. **Margin rule:** a whale placement is kept only if its fit beats the best noise atom on the same columns by
   a margin `m` (likelihood ratio against a background model, as in GMM-UBM speaker verification).
4. **Later option:** replace the static per-row floor with PCEN (per-channel energy normalization), which follows
   ship and seasonal noise. Google's humpback detector uses it.

**Expected effect:** atom 21 loses most of its placements to the noise atoms, and `background_rate` drops.

**Work needed:** noise atoms in the dictionary format, a flag in the placement code (`place.py` and
`song_detector.c`) to drop noise-atom placements before the HMM, and the margin rule.

## 3. Part B — tracked stamps

**Idea.** The song drifts slowly (Payne & McVay 1971; Payne & Payne 1985), so each atom should drift with it,
instead of freezing in April 2023.

**Recipe.** Walk the recordings in time order, month by month, forward from Apr 2023 and backward from it.
For each month:

1. **Score first:** run the detector with the dictionary *as it was before this month*, and count conforming
   songs. This is a fair, no-peeking test.
2. **Pick confident placements only:** inside a conforming song, with unexplained ≤ 0.30.
3. **Nudge each atom's mean** toward the average patch of its confident placements:
   `new = (1 − α)·old + α·avg`, with `α = n / (n + κ)`, capped at 0.5. An atom with few matches barely moves.
   This is MAP adaptation from speaker recognition (Reynolds et al. 2000), which uses `κ = 16` per Gaussian. We start
   at κ = 200 because one month gives thousands of placements.
4. **Anchor:** skip the update if the new mean's cosine to the April 2023 mean falls below 0.7. This guards against
   the "template update problem" from visual tracking, where a blindly updated template drifts into background
   (Matthews, Ishikawa & Baker 2004). That drift is probably how atom 21 became a smear.

The PCA components and the theme HMM stay fixed in version 1. Only the 35 means move.

**Precedent.** Kilosort 2 (spike sorting) updates each template with a running average over batches of the
recording, and starts in the middle and sweeps both ways, which is the same design.

**What it gives for free.** Each atom keeps its ID across 20 years, so we can plot how one sound changes
(pitch, length) from year to year. That is the master plan's second aim, characterizing drift, which the
per-season agent runs only give as counts of edits.

**When tracking isn't enough.** Song "revolutions" replace whole themes in about a year (Noad et al. 2000;
Garland et al. 2011). Tracking can't invent a new sound. Signals to watch, each of which hands off to Uday's agent loop:

| Signal | Hand off to |
|---|---|
| An atom's confident placements fall to near 0 for a season | prune |
| Loud song columns with no placement keep rising | add |
| Two tracked atoms converge (shifted cosine ≥ 0.9) | merge |
| An atom hits the anchor limit | split or re-seed |

## 4. First experiment: frozen vs tracked (built, not run)

- **Script:** `analysis/dict_HMM/improve_scan_dictionary/track_dictionary.py`, on branch `sshingade_branch`
  (experiments stay off main).
- **Usage:** `python track_dictionary.py OUT_DIR 2023-11 2023-12 2024-01 ...`
- **Checks already done on ensemble:**
  - Exporting `scan_dictionary` and running the built `song_detector` on `SOCAL_H_73_HE_220322_081615` gives 14
    conforming songs, the same as the scan.
  - Patches cut by the Python front end (`spectro.py`) reproduce the detector's own unexplained values
    (median |diff| 5.6e-7).
- **Frozen baseline:** the scan's counts for the same files (`conforming_songs.csv`). The first month of each
  chain uses the unchanged dictionary, so it must equal the scan. That re-checks the setup.
- **Runs:**
  - **Small (about 30 min):** forward, Nov 2023–Apr 2024. Compare with the frozen 427 songs that season.
  - **Full (about 2 h on both GPUs):** forward to Apr 2026 and backward to Jan 2021.
- **Success:** tracked finds clearly more conforming songs than frozen in 2023-24 and 2021-22, with no loss in
  the training season.
- **Caveat:** more songs could also mean looser matches. So check the extra songs' margins and order scores, and
  look at a sample by eye.

## 5. How it fits with the other plans

| | Andrew | Uday | Surya | Sohan (this plan) |
|---|---|---|---|---|
| Element | motif dictionary | motif dictionary | **phrase** dictionary (2–20 s) | motif dictionary |
| Main idea | LLM picks one move, keep if better | Same loop, backed by synthetic experiments F1–F7 | Matrix profile → phrase templates | Noise atoms + atoms that follow drift |
| Scores | Not fixed yet | Full ScoreCard + guards | Phrase F1, false events/hour | Uses Uday's |
| Noise | Score the quiet parts | Floor removal, background guard | Negative controls | **Explicit noise atoms + margin** |
| Across years | — | Warm-start each season, rerun the loop | Later campaign | **Continuous monthly tracking; atom IDs kept** |
| Status | Plan | Plan + synthetic experiments | Plan | Plan + verified experiment script |

**Division of work.**
- Uday's loop makes **structural** changes (split, merge, add, prune) and judges them.
- This plan handles **noise** and **gradual drift** between those changes.
- Surya's phrase model sits above both, reading a pinned dictionary version.

## 6. Milestones

| | Deliverable | Done when |
|---|---|---|
| S1 | Frozen vs tracked, small run (2023-24) | Table of songs per month, frozen vs tracked, with margins |
| S2 | Full run both directions | Songs per season 2021–2026, and a plot of atom drift (cosine to April 2023) per month |
| S3 | Noise atoms + margin in `place.py` | Atom 21's placement share and `background_rate` on the 10 spans, before vs after |
| S4 | Noise atoms in `song_detector.c` | Scan sample (5% of files per year) with noise atoms, songs per year vs the current scan |
| S5 | Tracking + Uday's loop together | Tracking flags drive split/merge/add/prune proposals through his acceptance rule |

## 7. Questions for Yoav

1. Is song count (conforming songs) an acceptable first success measure for tracking, or should it wait for Uday's
   ScoreCard?
2. Can noise atoms go into `song_detector.c` (placements dropped before the HMM)?
3. Monthly steps, or per-deployment?
4. Should the theme HMM be tracked the same way later (its `log_p` is also frozen at 2023)?

## Sources

- Payne & McVay 1971, *Songs of humpback whales*, Science 173:585.
- Noad et al. 2000, Nature 408:537; Garland et al. 2011, Current Biology 21:687 (song revolutions).
- Lewis 1995, *Fast normalized cross-correlation*: https://scribblethink.org/Work/nvisionInterface/nip.html
- Reynolds, Quatieri & Dunn 2000, *Speaker verification using adapted GMMs*, DSP 10:19: https://doi.org/10.1006/dspr.1999.0361
- Matthews, Ishikawa & Baker 2004, *The template update problem*, IEEE PAMI 26(6): https://www.ri.cmu.edu/publications/the-template-update-problem
- Kilosort 2.0 template learning (`learnTemplates.m`): https://github.com/MouseLand/Kilosort
- Lostanlen et al. 2019, *Per-channel energy normalization: why and how*, IEEE SPL 26(1): https://par.nsf.gov/servlets/purl/10313542
- Mackevicius et al. 2019, *seqNMF*, eLife (row-shift significance test for atoms): https://elifesciences.org/articles/38471
- Allen et al. 2017, JASA (one unit dictionary across 13 years of humpback song): https://research-repository.st-andrews.ac.uk/bitstream/10023/13109/1/Allen_2017_Self_organizing_JASA_AAM.pdf
