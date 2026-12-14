#!/bin/bash
# Smoke test of checks_nopeakcut.py only (14 Dec 2026): the 13 Dec MC files (node-local COPY) compared with
# themselves, start masses from the 13 Dec tails_mc_report.json. Expected: checks 1-4, 6 pass, all fractions 0.
#PBS -N npc_smoke
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=1:mem=8gb,walltime=01:00:00,io=1
set -euo pipefail
B=/storage/agrp/berkom/atlas-utilization; W=$B/work/mc_nopeakcut_20261214; REF=$B/work/tails_rebuild_20261212/mc_build
L=${TMPDIR:?}/npc_smoke; mkdir -p $L/home $L/mpl $L/cache $L/tmp $L/ref
export HOME=$L/home MPLCONFIGDIR=$L/mpl XDG_CACHE_HOME=$L/cache TMPDIR=$L/tmp PYTHONDONTWRITEBYTECODE=1
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $B/envs/atlas-pipeline
cp -p $REF/* $L/ref/
python -u $W/scripts/checks_nopeakcut.py --ref $L/ref --control $L/ref --nopeak $L/ref \
    --report $L/ref/tails_mc_report.json --out $L/out || echo "checks rc=$?"
mkdir $W/smoke_checks && cp $L/out/checks.json $L/out/plots.json $W/smoke_checks/
rm -rf $L
