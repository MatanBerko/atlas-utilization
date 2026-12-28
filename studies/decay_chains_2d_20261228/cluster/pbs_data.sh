#!/bin/bash
# Decay chains 28 Dec 2026: per-event masses, data (extract.py). Inputs read only, copied to node-local disk first and
# checked unchanged (size + time stamp of every file) at the end. Writes only $W/data. Nothing to $HOME.
#PBS -N dc_data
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
cd $W/scripts && sha256sum -c SHA256SUMS; test ! -e $W/data
IN=$A/work/fullrun_20261025/data/runs
test "$(git -C $R75 rev-parse HEAD)" = 75b399e2dfdacc50affd4e2c78bc865b12f000cc; test -z "$(git -C $R75 status --porcelain)"
cd $IN; ls *_index.json > $L/list; find DoubleMuon -name dataset_shard_rare4_inclusive.sqlite >> $L/list
find SingleMuon DoubleEG MuonEG SingleElectron -name dataset_shard_rare4_exclusive.sqlite >> $L/list; wc -l < $L/list
state() { xargs stat -c '%n %s %Y' < $L/list; }
state > $L/before
xargs -P 8 -n 20 cp --parents -t $L/in < $L/list
xargs -P 4 -n 40 sha256sum < $L/list | sort -k2 > $L/sha_src
(cd $L/in && xargs -P 4 -n 40 sha256sum < $L/list | sort -k2) | cmp - $L/sha_src; echo "copies identical $(date)"
/usr/bin/time -v python -u $W/scripts/extract.py data --input $L/in --repo $R75 --out $L/data_events
state | cmp - $L/before && echo "INPUTS UNCHANGED"
test -z "$(git -C $R75 status --porcelain)"
mkdir $W/data; cp $L/data_events.* $W/data/; echo "finished $(date)"
