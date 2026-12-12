#!/bin/bash
# Tails rebuild 12 Dec 2026 -- MC. Reads the 29 Nov build's kept scratch (full/scratch_20261129, copied record by
# record to node-local disk, never opened in place), refills with the 6de9d3e builder functions with
# exclude_outliers = false (tails_build_mc.py), and proves the main-only refill equals the 29 Nov files bit for bit.
# Writes only the NEW folder $T/mc_build (refused if it exists). Nothing is written to $HOME.
#PBS -N tails_mc
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=1:mem=64gb,walltime=08:00:00,io=25
set -euo pipefail
B=/storage/agrp/berkom/atlas-utilization; T=$B/work/tails_rebuild_20261212; F=$B/work/mcexp_20261103/full
L=${TMPDIR:?}/tails_mc; mkdir -p $L/home $L/mpl $L/cache $L/tmp $L/copies
export HOME=$L/home MPLCONFIGDIR=$L/mpl XDG_CACHE_HOME=$L/cache TMPDIR=$L/tmp PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $B/envs/atlas-pipeline
echo "Job $PBS_JOBID on $(hostname) at $(date)"; df -h $L | tail -1
cd $T/scripts && sha256sum -c SHA256SUMS_scripts.txt
/usr/bin/time -v python -u $T/scripts/tails_build_mc.py --repo $B/checkouts/mcexp_20261103/repo_6de9d3e605900a628bae372bdba4ea3308e9750f \
    --old-build $F/build_20261129 --scratch $F/scratch_20261129 --local $L/copies --out-dir $T/mc_build --out-prefix fullrun
test -z "$(git -C $B/checkouts/mcexp_20261103/repo_6de9d3e605900a628bae372bdba4ea3308e9750f status --porcelain)"
rm -rf $L
echo "Job $PBS_JOBID finished at $(date)"
