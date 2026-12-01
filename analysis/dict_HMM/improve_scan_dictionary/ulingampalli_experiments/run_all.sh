#!/usr/bin/env bash
# Reproduce the dictionary-improvement experiments on synthetic data (see README.md).
# Usage: bash run_all.sh [OUT_DIR]     (about 5 minutes on a laptop CPU)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
S="${1:-$REPO/../ulingampalli_dict_experiments}"
cd "$REPO"
export PYTHONPATH="$REPO"
mkdir -p "$S"
DL="python -m analysis.dict_learning"
score() { python "$HERE/score.py" "$1" "$S/$2" "$S/score_$2" --name "$2" | tee -a "$S/results.jsonl"; }
ops() { python "$HERE/ops.py" "$@"; }

# data: train / held-out test, raw and with the per-row median noise floor removed (_c)
python "$HERE/synth.py" "$S/train" --seed 1
python "$HERE/synth.py" "$S/test" --seed 2
python - "$S" <<'EOF'
import sys, shutil, numpy as np
from pathlib import Path
S = Path(sys.argv[1])
for src in ["train", "test"]:
    dst = S / f"{src}_c"; shutil.rmtree(dst, ignore_errors=True); shutil.copytree(S / src, dst)
    for p in (dst / "spectrogram_npy").glob("spwhiten_*.npy"):
        x = np.load(p); np.save(p, (x - np.median(x, axis=1, keepdims=True)).astype(np.float32))
EOF

# E1 raw data: baseline, split every atom, refine, merges
$DL randomized-build --gpl-dir "$S/train" --out "$S/base" --seed 0 --workers 1; score "$S/test" base
for t in 0 1 2 3 4; do
  $DL split --gpl-dir "$S/train" --dictionary "$S/base" --template $t --out "$S/split_t$t" --seed 0 || true
  score "$S/test" split_t$t
done
ops refine "$S/train" "$S/base" "$S/ref_base" --iters 2; score "$S/test" ref_base
ops merge "$S/train" "$S/split_t1" "$S/m_t1_dup" --keep 3 --drop 5; score "$S/test" m_t1_dup
ops prune "$S/train" "$S/split_t1" "$S/p_t1_5" --drop 5; score "$S/test" p_t1_5

# E2 floor-removed data: refine, split every atom of the refined dictionary, merge vs prune
$DL randomized-build --gpl-dir "$S/train_c" --out "$S/base_c" --seed 0 --workers 1; score "$S/test_c" base_c
ops refine "$S/train_c" "$S/base_c" "$S/ref_c" --iters 2; score "$S/test_c" ref_c
for t in 0 1 2 3 4; do
  $DL split --gpl-dir "$S/train_c" --dictionary "$S/ref_c" --template $t --out "$S/sc_t$t" --seed 0 || true
  score "$S/test_c" sc_t$t
done
ops merge "$S/train_c" "$S/ref_c" "$S/mc_1_3" --keep 1 --drop 3; score "$S/test_c" mc_1_3
ops prune "$S/train_c" "$S/ref_c" "$S/pc_3" --drop 3; score "$S/test_c" pc_3

# E3 add: from the dictionary without the rare type, one atom per proposal vs a whole pass
for seed in 0 1 2 3 4; do
  $DL randomized-build --gpl-dir "$S/train_c" --init-dictionary "$S/pc_3" --out "$S/add1_s$seed" --seed $seed \
    --workers 1 --m-per-outer 1 --max-outer 1 --n-min 10 --min-coverage 0.99 || true
  score "$S/test_c" add1_s$seed
done
$DL randomized-build --gpl-dir "$S/train_c" --init-dictionary "$S/pc_3" --out "$S/add_n5_limited" --seed 0 --workers 1 \
  --n-min 5 --overlap limited --min-coverage 0.9 --max-outer 4 || true
score "$S/test_c" add_n5_limited

# E4 rank-1 vs subspace atoms
for k in 1 3 5; do
  $DL randomized-build --gpl-dir "$S/train_c" --out "$S/k${k}_c" --seed 0 --workers 1 --n-components $k --refine-iters 2
  score "$S/test_c" k${k}_c
done
echo "results: $S/results.jsonl (residual energy fraction: $S/score_*/mp/summary.json energy_after/energy_before)"
