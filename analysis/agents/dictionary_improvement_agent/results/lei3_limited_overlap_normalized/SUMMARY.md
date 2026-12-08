# Lei3 limited-overlap dictionary **with normalization** (GPL whitened)

Training and evaluation both use **GPL whitened spectrograms** (same representation).

## Train (Lei3 GPL)

| field | value |
| --- | --- |
| method | `analysis.dictionary_learning_limited_overlap` |
| GPL | `/home/yfreund/whale_processing/result/LeiData/SOCAL_H_76_230427_014845.x.gpl/output` |
| `normalize_patches` | **True** |
| `k` / `tau` / `n_components` | 1 / 0.4 / 5 |
| `w_min`–`w_max` | 10–40 |
| `m` | 32 |
| `refine_iters` | 2 |
| `min_coverage` | 0.95 |
| seed | 0 |
| stop_reason | `no_survivors` |
| **train coverage** | **0.7350** |
| motifs | 11 |
| placements (during learn) | 1293 |
| motif ids | `[2, 3, 5, 9, 15, 21, 22, 26, 27, 56, 72]` |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 32 | 9 | 1252 | 0.7113 |
| 2 | 26 | 1 | 19 | 0.7217 |
| 3 | 18 | 1 | 22 | 0.7350 |
| 4 | 15 | 0 | 0 | 0.0000 |

Atoms: `dictionary_hirate/`

## Evaluate on GPL whitened spectrograms

Same pursuit as learning: `k=1`, `eps=0.01`, `normalize_patches=True`, keep placements with unexplained ≤ `tau=0.4`.
Coverage = covered time columns / total columns on the GPL windows.

| split | GPL folder | windows | coverage | placements | median unexplained | mean unexplained |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| **Lei3 (train)** | `…/014845.x.gpl/output` | 30 | **0.7375** | 1295 | 0.2193 | 0.2325 |
| **Lei2 (test)** | `…/011115.x.gpl/output` | 30 | **0.5665** | 995 | 0.2546 | 0.2681 |

Lei3 eval coverage can differ slightly from the learn-time coverage because eval re-runs a single pursuit of the finished dictionary (no refine loop).

### Per-motif placements — Lei2

| atom | placements |
| ---: | ---: |
| 2 | 17 |
| 3 | 50 |
| 5 | 33 |
| 9 | 21 |
| 15 | 9 |
| 21 | 24 |
| 22 | 7 |
| 26 | 8 |
| 27 | 768 |
| 56 | 31 |
| 72 | 27 |

### Per-motif placements — Lei3

| atom | placements |
| ---: | ---: |
| 2 | 16 |
| 3 | 41 |
| 5 | 20 |
| 9 | 27 |
| 15 | 27 |
| 21 | 34 |
| 22 | 22 |
| 26 | 15 |
| 27 | 1056 |
| 56 | 14 |
| 72 | 23 |

## Atom spectrograms

Means truncated for display only (full atoms remain 1637-row GPL). Plots under `plots/` from the prior 10 kHz adaptation pass:

![all means 0–500 Hz](plots/all_means_0_500Hz.png)

![all means full](plots/all_means_full.png)

See `plots/per_atom/` for individual atoms.
