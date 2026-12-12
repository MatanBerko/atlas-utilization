#!/bin/bash
# Tails rebuild 12 Dec 2026 -- checks a-d (compare_old_new.py), the common-start table of the new pair with the
# 29 Nov script (start_masses.py, report checkout 070a569, unchanged), sha256 of every new file. Read only on the
# old outputs; writes only $T/checks and $T/post (new).
#PBS -N tails_checks
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=1:mem=16gb,walltime=04:00:00,io=25
set -euo pipefail
B=/storage/agrp/berkom/atlas-utilization; T=$B/work/tails_rebuild_20261212; F=$B/work/mcexp_20261103/full
OD=$B/work/fullrun_20261025/deliver/data/CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_data_bumpnet_uncropped.root
L=${TMPDIR:?}/tails_checks; mkdir -p $L/home $L/mpl $L/cache
export HOME=$L/home MPLCONFIGDIR=$L/mpl XDG_CACHE_HOME=$L/cache PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $B/envs/atlas-pipeline
echo "Job $PBS_JOBID on $(hostname) at $(date)"
cd $T/scripts && sha256sum -c SHA256SUMS_scripts.txt
mkdir $T/post
rc=0
python -u $T/scripts/compare_old_new.py --old-data $OD --new-data $T/data_build/fullrun_bumpnet.root \
    --old-mc-dir $F/build_20261129 --new-mc-dir $T/mc_build --out-json $T/post/checks_abcd.json --out-csv-dir $T/checks || rc=1
cd $B/checkouts/mcexp_20261103/report_070a56996671f00ee483b7f42f910410a8094b73; echo "commit=$(git rev-parse HEAD)"
python -u studies/mc_expansion_20261103/delivery/start_masses.py --data-root $T/data_build/fullrun_bumpnet.root \
    --mc-root $T/mc_build/fullrun_summedSM_mc.root --out-csv $T/post/start_masses_tails.csv \
    --out-json $T/post/start_masses_tails.json || rc=1
test -z "$(git status --porcelain)"
cd $T && sha256sum data_build/*.root mc_build/*.root > $T/post/sha256_new_outputs.txt
sha256sum $OD $F/build_20261129/*.root > $T/post/sha256_old_inputs_after.txt
rm -rf $L
echo "checks rc=$rc at $(date)"; exit $rc
