#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
n="${1:-2}"
pids=()
for ((i=0;i<n;i++)); do
 rm -f "Strict_Quality_Shard_${i}.json"
 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 blender -b --factory-startup -t 1 --python-exit-code 1 --python strict_compare.py -- "$i" "$n" > "strict_${i}.log" 2>&1 &
 pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid"; done
python merge_strict.py "$n"
