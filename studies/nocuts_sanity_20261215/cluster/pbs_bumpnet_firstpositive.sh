#!/bin/bash
# Nocuts sanity 15 Dec 2026, JOB 4 -- the BumpNet folder with Matan's first-positive common-start rule
# (crop_bumpnet_firstpositive.py) from the both-off data and summed MC. Inputs copied node-local and hashed before
# and after. Writes only $W/bumpnet_firstpositive and $W/sha256_*_fp_*.txt (refused if they exist). Not $HOME.
#PBS -N nocuts_bnfp
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=1:mem=8gb,walltime=01:00:00,io=25
set -euo pipefail
A=/storage/agrp/berkom/atlas-utilization; W=/storage/agrp/berkom/cms_nocuts_20261215
R75=$A/checkouts/fullrun_20261025/repo_75b399e
DIN=$W/data_builds/zcut_off_peak_off/fullrun_bumpnet.root; MIN=$W/mc/fullrun_summedSM_mc.root
L=${TMPDIR:?}/nocuts_bnfp; mkdir -p $L/home $L/cache $L/tmp
trap 'rm -rf $L' EXIT
export HOME=$L/home XDG_CACHE_HOME=$L/cache TMPDIR=$L/tmp PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg OMP_NUM_THREADS=1
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $A/envs/atlas-pipeline
echo "Job ${PBS_JOBID:-} on $(hostname) at $(date)"
test ! -e $W/bumpnet_firstpositive; test ! -e $W/sha256_inputs_fp_before.txt
cd $W/scripts && sha256sum -c SHA256SUMS_scripts_v3.txt
sha256sum $DIN $MIN > $W/sha256_inputs_fp_before.txt
cp -p $DIN $L/data.root; cp -p $MIN $L/mc.root
diff <(awk '{print $1}' $W/sha256_inputs_fp_before.txt) <(sha256sum $L/data.root $L/mc.root | awk '{print $1}')
rc=0
python -u $W/scripts/crop_bumpnet_firstpositive.py --data-repo $R75 --data-uncropped $L/data.root --mc $L/mc.root \
    --out-dir $W/bumpnet_firstpositive || rc=$?
test -z "$(git -C $R75 status --porcelain)"
sha256sum $DIN $MIN > $W/sha256_inputs_fp_after.txt
if cmp $W/sha256_inputs_fp_before.txt $W/sha256_inputs_fp_after.txt; then echo "INPUTS UNCHANGED"; else echo "INPUTS CHANGED"; rc=16; fi
echo "Job ${PBS_JOBID:-} finished at $(date), rc=$rc"; exit $rc
