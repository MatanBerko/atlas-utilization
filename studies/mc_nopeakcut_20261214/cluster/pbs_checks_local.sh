#!/bin/bash
# MC nopeakcut 14 Dec 2026: checks 1-7 rerun on NODE-LOCAL copies (the first job 5794244's node, wn033, became
# extremely slow on /storage after its build finished). Read only: copies build/ and the 13 Dec mc_build to local
# disk (cmp-verified), runs checks_nopeakcut.py there, re-hashes every input and the outputs. Writes only
# $W/checks_local, $W/sha256_inputs_after_local.txt, $W/sha256_outputs_local.txt (refused if they exist).
#PBS -N npc_checks
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=1:mem=16gb,walltime=06:00:00,io=25
set -euo pipefail
B=/storage/agrp/berkom/atlas-utilization; W=$B/work/mc_nopeakcut_20261214; F=$B/work/mcexp_20261103/full
REF=$B/work/tails_rebuild_20261212/mc_build
L=${TMPDIR:?}/npc_checks; mkdir -p $L/home $L/mpl $L/cache $L/tmp $L/ref $L/build
export HOME=$L/home MPLCONFIGDIR=$L/mpl XDG_CACHE_HOME=$L/cache TMPDIR=$L/tmp PYTHONDONTWRITEBYTECODE=1
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $B/envs/atlas-pipeline
echo "Job $PBS_JOBID on $(hostname) at $(date)"
test ! -e $W/checks_local; test ! -e $W/sha256_inputs_after_local.txt; test ! -e $W/sha256_outputs_local.txt
cd $W/scripts && sha256sum -c SHA256SUMS_scripts.txt
cp -p $REF/*.root $L/ref/ && (cd $L/ref && for f in *.root; do cmp $f $REF/$f; done)
cp -rp $W/build/peak_on $W/build/peak_off $W/build/nopeakcut_mc_report.json $L/build/
(cd $L/build && for f in peak_on/* peak_off/* nopeakcut_mc_report.json; do cmp $f $W/build/$f; done)
echo "copied at $(date)"
rc=0
python -u $W/scripts/checks_nopeakcut.py --ref $L/ref --control $L/build/peak_on --nopeak $L/build/peak_off \
    --report $L/build/nopeakcut_mc_report.json --out $L/checks || rc=$?
cp -rp $L/checks $W/checks_local
echo "checks done at $(date), rc=$rc"
(cd / && find ${F#/}/scratch_20261129 -type f | sort | xargs -d '\n' sha256sum
 sha256sum ${F#/}/build_20261129/fullrun_build_report.json ${REF#/}/*) > $W/sha256_inputs_after_local.txt
if cmp $W/sha256_inputs_before.txt $W/sha256_inputs_after_local.txt; then echo "INPUTS UNCHANGED"; else echo "INPUTS CHANGED"; rc=3; fi
(cd $W/build && sha256sum peak_on/*.root peak_off/*.root) > $W/sha256_outputs_local.txt
rm -rf $L
echo "Job $PBS_JOBID finished at $(date), rc=$rc"
exit $rc
