# Dictionary **dict2023** (canonical forever copy)

Formerly called **CPLUS5** / covsep **C+5**. Frozen limited-overlap dictionary trained on 2023 SOCAL_H_76 df20 (4×1h alt).

| | |
| --- | --- |
| **Canonical path** | `analysis/dictionaries/dict2023/` |
| **Alias** | `analysis/dictionaries/CPLUS5/` → symlink to `dict2023/` |
| **Atoms** | `dictionary/atoms/template_*.npy`, `mean_*.npy` |
| **Manifest** | [`MANIFEST.json`](MANIFEST.json) (SHA-256 over atom files) |
| **Source run** | `agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_cplus5/` |
| **Eval** | 4×1h alt df20 whitened (train/test/train/test before Lei2/Lei3) |

## Metrics (eval re-mark)

| Split | Coverage | Median diversity gap |
| --- | ---: | ---: |
| train | **0.672** | **0.114** |
| test | **0.680** | **0.101** |

- **17** learned atoms (+ per-width background null family)
- Learned ids: `41, 42, 43, 45–55, 153, 184, 457`
- Knobs: `gap=0.05`, `tau_bg=-0.12`, `k=1`, `n_min=3`, `tau=0.7` (warm-start from sweep C)

## How it was made

Warm-start from sweep C’s 15 atoms, then continue `learn_limited_overlap` with global diversity and `max_learned=45`. See [`COVSEP_KNOB_SWEEP_COMPARISON.md`](../agents/dictionary_improvement_agent/results/COVSEP_KNOB_SWEEP_COMPARISON.md).

## Load

```python
from pathlib import Path
import numpy as np, json
from analysis.dictionary_learning_limited_overlap.learn import Motif

root = Path("analysis/dictionaries/dict2023/dictionary")
rows = json.loads((root / "summary.json").read_text())["motifs"]
motifs = []
for row in rows:
    mid = int(row["motif_id"])
    data = np.load(root / "atoms" / f"template_{mid:03d}.npy")
    mean_p = root / "atoms" / f"mean_{mid:03d}.npy"
    mean = np.load(mean_p) if mean_p.exists() else None
    motifs.append(Motif(
        motif_id=mid, data=data, window_id="dict2023", t_start=0, mean=mean,
        frozen=bool(row.get("is_length_stats") or row.get("frozen")),
    ))
```
