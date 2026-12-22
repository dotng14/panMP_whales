# Covsep knob sweep + C+ attempts — cross-run comparison

Goal: raise `n_learned` and coverage while holding diversity `gap=0.05` (train median diversity gap ≥ 0.05).

| Run | Change | Build cov | Train / test cov | n_learned | Train med div gap | Notes |
| --- | --- | ---: | --- | ---: | ---: | --- |
| baseline [`covsep`](lei23_df20_2h_alt_normalized_covsep/SUMMARY.md) | `τ_bg=-0.08` | 0.31 | 0.51 / 0.53 | 9 | 0.088 | |
| **A** [`nmin3`](lei23_df20_2h_alt_normalized_covsep_nmin3/SUMMARY.md) | `n_min=3`, empty=10, stride=4 | 0.35 | 0.51 / 0.49 | 15 | 0.242 | motifs↑ |
| **B** [`tau07`](lei23_df20_2h_alt_normalized_covsep_nmin3_tau07/SUMMARY.md) | A + `tau=0.7` | 0.32 | 0.52 / 0.52 | 9 | 0.194 | motifs↓ |
| **C** [`taubg12`](lei23_df20_2h_alt_normalized_covsep_nmin3_taubg12/SUMMARY.md) | B + `τ_bg=-0.12` | 0.38 | 0.54 / 0.55 | 15 | 0.125 | best in sweep |
| C+ always-on local div | local diversity | 0.32 | 0.38 / 0.31 | 13 | 0.122 | **regression** |
| C+2 on_empty local | local when stuck | 0.41 | 0.37 / 0.27 | 30 | 0.115 | motifs↑ eval↓ |
| C+3 `w_min=15` | longer atoms | 0.31 | 0.53 / 0.54 | 7 | — | ≈C cov, fewer motifs |
| C+4 `τ_bg=-0.16` | softer novelty | 0.44 | 0.48 / 0.51 | 7 | — | worse than C |
| **dict2023** (ex-C+5) [`warm-start`](lei23_df20_2h_alt_normalized_covsep_cplus5/SUMMARY.md) | continue from C, `max_learned=45` | 0.27 | **0.67 / 0.68** | **17** | **0.114** | **beats C**; frozen at `dictionaries/dict2023/` |

## Verdict

- Knob-only moves past C did not raise **eval** coverage; local uncovered diversity raised motif count but hurt eval.
- **C+5 warm-start** (keep C’s 15 atoms, continue learning under global diversity) reaches train/test cov **0.67 / 0.68** with 17 learned atoms and train median diversity gap **0.11** (above 0.05).
- Clears the prior 0.60 train-cov bar while keeping gaps.
