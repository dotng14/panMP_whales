# Dictionary **dict2022** (canonical forever copy)

Refined from **dict2023** on 2022 SOCAL_H_73_HE hours with minute-energy
`average_ratio` mean > **0.2** (2h train + 2h test).

| | |
| --- | --- |
| **Canonical path** | `analysis/dictionaries/dict2022/` |
| **Warm-start** | `analysis/dictionaries/dict2023/` |
| **Source run** | `agents/dictionary_improvement_agent/results/dict2022_refine/` |
| **Atoms** | `dictionary/atoms/template_*.npy`, `mean_*.npy` |

## Metrics (eval re-mark)

| Split | Coverage | Median diversity gap |
| --- | ---: | ---: |
| train | **0.577** | **0.168** |
| test | **0.494** | **0.122** |

- **22** learned atoms (+ per-width background null family)
- Learned ids: `43, 45, 46, 47, 48, 49, 50, 51, 52, 53, 57, 98, 94, 87, 102, 90, 97, 91, 157, 148, 212, 264`
- Knobs: `gap=0.05`, `tau_bg=-0.12`, `k=1`, `n_min=3`, `tau=0.7`

See [`BLOCKS.json`](BLOCKS.json) for the four selected hours.
