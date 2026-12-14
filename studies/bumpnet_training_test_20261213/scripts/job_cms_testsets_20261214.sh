#!/bin/bash
#PBS -m n
# Task B, 14 Dec (CPU, queue N): two small TEST sets for the indicative evaluation of the 14 Dec GPU test.
# Same smoothed CMS MC + analytic function shapes and the SAME generation settings as the 13 Dec 1% sample:
# configs/cms_generate.yaml is used unchanged (Gaussian 1-bin signals, Z in [3, 10], 66% MC / 34% functions).
# Only changed on the command line: output folder, seed (new: 303 / 404; 13 Dec used 101 / 202) and the
# fraction with signal (1.0 for the signal set, 0.0 for the background-only set).
# Inputs (13 Dec smoothed/ and functions/) are only read. Outputs go to a NEW folder work/cms_20261214/testsets.
# Requested 1,500 each; generate.py makes round(N / shapes) copies of each of the 424 shapes, so 1,500 -> 4 copies
# -> 1,696 histograms (the same rounding gave 1,696 for the 13 Dec validation set).
source /storage/agrp/berkom/bumpnet/ours/scripts/bn_env.sh
C=/storage/agrp/berkom/bumpnet/ours/configs/cms_generate.yaml
W=/storage/agrp/berkom/bumpnet/work/cms_20261214/testsets
mkdir -p $W/logs
cd /storage/agrp/berkom/bumpnet/BumpNet-main
for spec in "1.0 303" "0.0 404"; do
    set -- $spec
    out=$W/percent_with_signal_$1
    echo "=== generate test set, percent_with_signal $1, seed $2 -> $out"
    /usr/bin/time -v python sample_generation/generate.py --config $C --output_dir $out \
        --number_of_samples 1500 --seed $2 --percent_with_signal $1 > $W/logs/gen_$1.txt 2> $W/logs/gen_$1_err.txt
    echo "    exit=$?"
    grep -E "Elapsed|User time|System time|Maximum resident" $W/logs/gen_$1_err.txt | sed 's/^\s*/    /'
    echo "    $(find $out -type f | wc -l) files, $(du -sb $out | cut -f1) bytes"
done
python - <<'PY'
import numpy as np, collections
for p in ['1.0', '0.0']:
    d = f'/storage/agrp/berkom/bumpnet/work/cms_20261214/testsets/percent_with_signal_{p}'
    names = np.load(f'{d}/names.npy', allow_pickle=True)
    flat = [str(n[0] if isinstance(n, (np.ndarray, list)) else n) for n in names]
    src = collections.Counter('MC' if 'mass_' in n else 'function' for n in flat)
    wz = np.load(f'{d}/wanted_z_and_mu.npy', allow_pickle=True)
    mu = np.array([float(x[1]) for x in wz])
    tz = np.load(f'{d}/true_z.npy', allow_pickle=True)
    tmax = np.array([np.max(np.asarray(t, float)[int(0.1 * len(t)):]) for t in tz])
    print(f'test {p}: {len(flat)} histograms; MC fraction {src["MC"]/len(flat):.3f}; with signal (mu>0) '
          f'{(mu > 0).mean():.3f}; true max Z (first 10% of bins ignored): median {np.median(tmax):.2f}, '
          f'fraction > 5: {(tmax > 5).mean():.3f}; bins per histogram {min(map(len, tz))}-{max(map(len, tz))}')
PY
echo "job end $(date '+%F %T')"
