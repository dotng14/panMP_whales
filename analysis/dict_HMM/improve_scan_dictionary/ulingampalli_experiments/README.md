# Dictionary create / refine / split / merge / add experiments (synthetic)

Evidence for [`plans/ulingampalli-motif_improvement_plan.md`](../../../../plans/ulingampalli-motif_improvement_plan.md).
These files live only on branch `ulingampalli_branch`.

```bash
bash analysis/dict_HMM/improve_scan_dictionary/ulingampalli_experiments/run_all.sh /tmp/dict_exp   # ~5 min, CPU
```

| file | what |
|---|---|
| `synth.py` | GPL-format folders with known call types (`up`/`down` same-band opposite sweeps, `tone`, `stack`, `rare` ≈8%), ±1-row jitter, 12 dB amplitude spread, half-normal noise; writes `truth.json` |
| `score.py` | runs the `matching-pursuit` CLI (limited overlap), then: residual energy fraction, coverage, runner-up gap, specificity, effective atoms, mutual runner-up pairs, and ground truth (purity, types owned, recall, false positives) |
| `ops.py` | merge / automerge / prune / refine, which have no CLI, written as CLI-compatible dictionary folders |
| `run_all.sh` | every run below |

Train seed 1, held-out seed 2. `_c` = per-window, per-row median noise floor removed. `resid` = MP `energy_after/energy_before` on held-out data.

| run | atoms | resid | cov | gap | spec | eff | purity | types owned | false pos |
|---|---|---|---|---|---|---|---|---|---|
| base (raw) | 5 | 0.658 | 0.454 | 0.108 | 4.8 | 4.85 | 0.85 | 4 | 0.008 |
| split t0 (up/down mix) | 6 | 0.613 | 0.454 | 0.128 | 5.7 | 5.18 | 0.95 | 4 | 0.008 |
| refine raw | 5 | **0.721** | 0.870 | 0.197 | **1.1** | 3.91 | 1.00 | 5 | **0.54** |
| merge+rebuild raw (dup pair) | 5 | 0.675 | 0.693 | 0.144 | 3.1 | 4.14 | 0.78 | 4 | 0.40 |
| prune raw (same dup) | 5 | 0.637 | 0.456 | 0.144 | 5.3 | 4.81 | 0.83 | 4 | 0.013 |
| base_c | 5 | 0.666 | 0.519 | 0.147 | 24.0 | 4.91 | 0.88 | 4 | 0.15 |
| refine_c | 5 | 0.608 | 0.544 | 0.332 | 20.0 | 4.99 | 0.96 | 4 | 0.20 |
| split_c t1 / t3 (stack+rare) ✓ | 6 | 0.587 / 0.571 | | 0.346 / 0.353 | | | 1.00 | 5 | 0.14 / 0.16 |
| split_c t0 / t2 (pure) ✗ | 6 | 0.598 / 0.600 | | 0.260 / 0.247 | | | 0.95 | 4 | 0.19 / 0.18 |
| split_c t4 (pure tone) ✗ | 6 | 0.574 | | 0.335 | | | 0.96 | 4 | 0.21 |
| merge_c 1←3 (3 owns rare) | 4 | 0.627 | 0.548 | 0.330 | 18.0 | 3.77 | 0.95 | 4 | 0.20 |
| prune_c 3 | 4 | 0.631 | 0.513 | 0.338 | 22.3 | 3.90 | 0.97 | 4 | 0.15 |
| add 1 atom, seeds 0–4 | 5 | 0.607–0.614 | 0.52–0.53 | 0.33–0.35 | 22–25 | 4.4–4.8 | 1.00 | 5 (5/5 seeds) | 0.15–0.18 |
| add, limited, n_min 5, 4 passes | 23 | 0.607 | 0.810 | 0.072 | 166 | 14.9 | 0.97 | 5 | 0.46 |
| k=1 / 3 / 5 PCs (_c) | 5 / 4 / 4 | 0.663 / 0.532 / 0.495 | | | | | 0.91 / 0.56 / 0.64 | 5 / 4 / 4 | 0.10 / 0.02 / 0.02 |

Every `split` run passed the CLI's own test (relative SSE reduction ≥ 0.1, measured 0.13–0.43). The new mutual
runner-up pair between the two halves appears exactly for the spurious splits (t0, t2, t4) and not for the correct
ones (t1, t3). Conclusions are written up as F1–F7 in the plan.
