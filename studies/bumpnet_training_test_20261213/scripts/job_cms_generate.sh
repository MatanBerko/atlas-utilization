#!/bin/bash
#PBS -m n
# CMS test (CPU): analytic function shapes + generation of ~1% of the standard training size
# (train 15,000 + validation 1,500) from smoothed CMS MC + functions. Measures CPU time, disk, files.
source /storage/agrp/berkom/bumpnet/ours/scripts/bn_env.sh
C=/storage/agrp/berkom/bumpnet/ours/configs/cms_generate.yaml
W=/storage/agrp/berkom/bumpnet/work/cms
cd /storage/agrp/berkom/bumpnet/BumpNet-main
run() { local name=$1; shift; echo "=== $name"; /usr/bin/time -v "$@" > $W/log_$name.txt 2> $W/log_${name}_err.txt; echo "    exit=$?";
        grep -E "Elapsed|User time|System time|Maximum resident" $W/log_${name}_err.txt | sed 's/^\s*/    /'; }
measure() { echo "    $1: $(find $1 -type f | wc -l) files, $(du -sb $1 | cut -f1) bytes"; }
run function python sample_generation/function.py --config $C
measure $W/functions
run gen_train python sample_generation/generate.py --config $C \
    --output_dir $W/generated/train/percent_with_signal_0.5 --number_of_samples 15000 --seed 101
measure $W/generated/train/percent_with_signal_0.5
run gen_val python sample_generation/generate.py --config $C \
    --output_dir $W/generated/val/percent_with_signal_0.5 --number_of_samples 1500 --seed 202
measure $W/generated/val/percent_with_signal_0.5
python - <<'PY'
import numpy as np, collections
for split in ['train', 'val']:
    d = f'/storage/agrp/berkom/bumpnet/work/cms/generated/{split}/percent_with_signal_0.5'
    names = np.load(f'{d}/names.npy', allow_pickle=True)
    flat = [str(n[0] if isinstance(n, (np.ndarray, list)) else n) for n in names]
    src = collections.Counter('MC' if 'mass_' in n else 'function' for n in flat)
    wz = np.load(f'{d}/wanted_z_and_mu.npy', allow_pickle=True)
    print(f'{split}: {len(flat)} histograms; shapes from {dict(src)}; MC fraction {src["MC"]/len(flat):.3f}')
PY
