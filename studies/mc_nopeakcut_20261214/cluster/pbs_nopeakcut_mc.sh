#!/bin/bash
# MC nopeakcut 14 Dec 2026. Reads the 29 Nov kept scratch (copied record by record to node-local disk, never opened
# in place) and a node-local COPY of the 13 Dec MC files, refills with the 6de9d3e builder functions twice
# (peak removal ON = control, OFF = nopeakcut; nopeakcut_build_mc.py), runs checks 1-7 (checks_nopeakcut.py), and
# hashes every input before and after. Writes only $W/build and $W/checks (refused if they exist) and $W/sha256_*.
# Nothing is written to $HOME.
#PBS -N mc_nopeakcut
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=1:mem=64gb,walltime=10:00:00,io=25
set -euo pipefail
B=/storage/agrp/berkom/atlas-utilization; W=$B/work/mc_nopeakcut_20261214; F=$B/work/mcexp_20261103/full
REF=$B/work/tails_rebuild_20261212/mc_build; REPO=$B/checkouts/mcexp_20261103/repo_6de9d3e605900a628bae372bdba4ea3308e9750f
L=${TMPDIR:?}/mc_nopeakcut; mkdir -p $L/home $L/mpl $L/cache $L/tmp $L/copies $L/ref
export HOME=$L/home MPLCONFIGDIR=$L/mpl XDG_CACHE_HOME=$L/cache TMPDIR=$L/tmp PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $B/envs/atlas-pipeline
echo "Job $PBS_JOBID on $(hostname) at $(date)"; df -h $L | tail -1
test ! -e $W/build; test ! -e $W/checks; test ! -e $W/sha256_inputs_before.txt
cd $W/scripts && sha256sum -c SHA256SUMS_scripts.txt
hash_inputs() { (cd / && find ${F#/}/scratch_20261129 -type f | sort | xargs -d '\n' sha256sum
                 sha256sum ${F#/}/build_20261129/fullrun_build_report.json ${REF#/}/*); }
hash_inputs > $W/sha256_inputs_before.txt
echo "hashed $(wc -l < $W/sha256_inputs_before.txt) input files at $(date)"
cp -p $REF/*.root $L/ref/ && (cd $L/ref && for f in *.root; do cmp $f $REF/$f; done)
/usr/bin/time -v python -u $W/scripts/nopeakcut_build_mc.py --repo $REPO --old-build $F/build_20261129 \
    --scratch $F/scratch_20261129 --local $L/copies --ref-dir $L/ref --out-dir $W/build --out-prefix fullrun \
    --peak-removal on off
rc=0
python -u $W/scripts/checks_nopeakcut.py --ref $L/ref --control $W/build/peak_on --nopeak $W/build/peak_off \
    --report $W/build/nopeakcut_mc_report.json --out $W/checks || rc=$?
hash_inputs > $W/sha256_inputs_after.txt
if cmp $W/sha256_inputs_before.txt $W/sha256_inputs_after.txt; then echo "INPUTS UNCHANGED"; else echo "INPUTS CHANGED"; rc=3; fi
(cd $W/build && sha256sum peak_on/*.root peak_off/*.root > $W/sha256_outputs.txt)
test -z "$(git -C $REPO status --porcelain)"
rm -rf $L
echo "Job $PBS_JOBID finished at $(date), checks rc=$rc"
exit $rc
