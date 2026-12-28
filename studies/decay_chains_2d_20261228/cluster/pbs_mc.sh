#!/bin/bash
# Decay chains 28 Dec 2026: per-event masses, mc (extract.py). Inputs read only, copied to node-local disk first and
# checked unchanged (size + time stamp of every file) at the end. Writes only $W/mc. Nothing to $HOME.
#PBS -N dc_mc
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=4:mem=24gb,walltime=02:00:00,io=25
#PBS -o /storage/agrp/berkom/decay_chains_2d_20261228/logs/
#PBS -e /storage/agrp/berkom/decay_chains_2d_20261228/logs/
set -euo pipefail
W=/storage/agrp/berkom/decay_chains_2d_20261228
A=/storage/agrp/berkom/atlas-utilization
R75=$A/checkouts/fullrun_20261025/repo_75b399e
L=${TMPDIR:?}/dc; mkdir -p $L/home $L/tmp $L/in; trap 'rm -rf "$L"' EXIT
export HOME=$L/home MPLCONFIGDIR=$L/tmp XDG_CACHE_HOME=$L/tmp TMPDIR=$L/tmp PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $A/envs/atlas-pipeline
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "Job $PBS_JOBID $(hostname) $(date), files $NF"
test $((NF + 20)) -le 135900
cd $W/scripts && sha256sum -c SHA256SUMS; test ! -e $W/mc
IN=$A/work/mcexp_20261103/full/scratch_20261129
state() { (cd $IN && find . -type f -printf '%p %s %T@\n' | LC_ALL=C sort); }
state > $L/before
/usr/bin/time -v python -u $W/scripts/extract.py mc --input $IN --local $L/in --out $L/mc_events
state | cmp - $L/before && echo "INPUTS UNCHANGED"
mkdir $W/mc; cp $L/mc_events.* $W/mc/; echo "finished $(date)"
