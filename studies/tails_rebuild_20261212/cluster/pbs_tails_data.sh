#!/bin/bash
# Tails rebuild 12 Dec 2026 -- DATA. The 25 Oct five-dataset build (code pin 75b399e, clean checkout) re-run on the
# SAME 541 per-file shards with exclude_outliers = false (tails_build_data.py). Scratch copies on node-local disk.
# Writes only the NEW folder $T/data_build (refused if it exists). Nothing is written to $HOME.
#PBS -N tails_data
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=1:mem=32gb,walltime=08:00:00,io=25
set -euo pipefail
B=/storage/agrp/berkom/atlas-utilization; T=$B/work/tails_rebuild_20261212
L=${TMPDIR:?}/tails_data; mkdir -p $L/home $L/mpl $L/cache $L/tmp
export HOME=$L/home MPLCONFIGDIR=$L/mpl XDG_CACHE_HOME=$L/cache TMPDIR=$L/tmp PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $B/envs/atlas-pipeline
echo "Job $PBS_JOBID on $(hostname) at $(date)"; df -h $L | tail -1
cd $T/scripts && sha256sum -c SHA256SUMS_scripts.txt
/usr/bin/time -v python -u $T/scripts/tails_build_data.py --repo $B/checkouts/fullrun_20261025/repo_75b399e \
    --runs-dir $B/work/fullrun_20261025/data/runs --out-dir $T/data_build --out-prefix fullrun
test -z "$(git -C $B/checkouts/fullrun_20261025/repo_75b399e status --porcelain)"
rm -rf $L
echo "Job $PBS_JOBID finished at $(date)"
