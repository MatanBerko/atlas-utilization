#!/bin/bash
# Ariel final states, 24 Dec 2026, item 4: m(mu, b, j, j) from the EXISTING per-file shards (no new production).
# Data: node-local copy of the rare4 shards + per-dataset indices of the 25 Oct runs (hash-verified, before/after);
# LQ: LQToBMu 42411/42425 shards (12 Dec runs) copied by extract_item4.py itself. Writes only $W/item4.
#PBS -N fs_item4
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=1:mem=16gb,walltime=03:00:00,io=25
#PBS -j oe
#PBS -o /storage/agrp/berkom/ariel_final_states_20261224/logs/
set -euo pipefail
W=/storage/agrp/berkom/ariel_final_states_20261224
A=/storage/agrp/berkom/atlas-utilization
RUNS=$A/work/fullrun_20261025/data/runs
LQRUNS=$A/work/lq_signals_20261212/runs
R75=$A/checkouts/fullrun_20261025/repo_75b399e
LQR=$A/checkouts/lq_signals_20261212/repo_f228095fc3e5aba7684e5a7fb231bc99fd6434fe
L=${TMPDIR:?}/fs_item4; mkdir -p $L/home $L/mpl $L/cache $L/tmp
trap 'rm -rf $L' EXIT
export HOME=$L/home MPLCONFIGDIR=$L/mpl XDG_CACHE_HOME=$L/cache TMPDIR=$L/tmp PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $A/envs/atlas-pipeline
echo "Job ${PBS_JOBID:-} on $(hostname) at $(date)"; df -h $L | tail -1
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at start: $NF"; test "$NF" -lt 135000
cd $W/scripts && sha256sum -c SHA256SUMS.txt
test ! -e $W/item4
test -z "$(git -C $R75 status --porcelain)"; test -z "$(git -C $LQR status --porcelain)"
mkdir -p $L/ev
sel() { (cd $RUNS && find . -maxdepth 1 -name '*_index.json'; cd $RUNS && find . -mindepth 3 -maxdepth 3 -name 'dataset_shard_rare4_*clusive.sqlite*') | LC_ALL=C sort; }
sel > $L/ev/selected.txt; echo "selected files: $(wc -l < $L/ev/selected.txt)"
(cd $RUNS && xargs -d '\n' sha256sum < $L/ev/selected.txt) > $L/ev/data_sha256_before.txt
hash_lq() { (cd $LQRUNS && find record42411 record42425 -type f | LC_ALL=C sort | xargs -d '\n' sha256sum); }
hash_lq > $L/ev/lq_sha256_before.txt
mkdir $L/runs; (cd $RUNS && xargs -d '\n' cp --parents -t $L/runs < $L/ev/selected.txt)
(cd $L/runs && xargs -d '\n' sha256sum < $L/ev/selected.txt) | cmp - $L/ev/data_sha256_before.txt && echo "node-local data copy verified"
/usr/bin/time -v python -u $W/scripts/extract_item4.py --repo75 $R75 --repolq $LQR --data-runs $L/runs \
    --lq-runs $LQRUNS --work $L/work --out $L/out
(cd $RUNS && xargs -d '\n' sha256sum < $L/ev/selected.txt) | cmp - $L/ev/data_sha256_before.txt && echo "data inputs unchanged (SHA-256)"
hash_lq | cmp - $L/ev/lq_sha256_before.txt && echo "LQ inputs unchanged (SHA-256)"
test -z "$(git -C $R75 status --porcelain)"; test -z "$(git -C $LQR status --porcelain)"
mkdir $W/item4; cp $L/out/* $W/item4/; cp $L/ev/lq_sha256_before.txt $W/item4/
sha256sum $L/ev/data_sha256_before.txt > $W/item4/data_selected_sha256_digest.txt; wc -l $L/ev/selected.txt >> $W/item4/data_selected_sha256_digest.txt
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at end: $NF"
echo "Job ${PBS_JOBID:-} finished OK at $(date)"
