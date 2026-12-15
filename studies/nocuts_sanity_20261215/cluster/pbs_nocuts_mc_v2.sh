#!/bin/bash
# Nocuts sanity 15 Dec 2026, JOB 2 -- MC + checks. Reads the 29 Nov kept scratch (copied record by record to
# node-local disk, never opened in place) and node-local COPIES of the 13 Dec MC and the 14 Dec nopeakcut MC.
# nocuts_build_mc.py builds three settings from one read: zcut_off_peak_off (target), zcut_on_peak_on (control vs
# 13 Dec, a STOP condition), zcut_on_peak_off (control vs 14 Dec, a STOP condition). Then checks 1-4
# (checks_nocuts.py), check 5 (physics_sanity.py), the common-start table (start_masses.py, 070a569) and the BumpNet
# folder (make_bumpnet_nocuts.py). Inputs hashed before and after.
# Writes only (refused if they exist): $W/mc (target MC), $W/checks, $W/physics, $W/start_masses, $W/bumpnet,
# $W/sha256_*_mc_*.txt; the two control MC settings are copied to $W/mc_controls_debug ONLY if checks 1-4 fail
# (v2, 15 Dec: was "if anything fails"; the BumpNet step is expected to fail check d, see REPORT).
#PBS -N nocuts_mc
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=1:mem=64gb,walltime=20:00:00,io=25
set -euo pipefail
A=/storage/agrp/berkom/atlas-utilization; W=/storage/agrp/berkom/cms_nocuts_20261215
T=$A/work/tails_rebuild_20261212; NP=$A/work/mc_nopeakcut_20261214/build/peak_off; F=$A/work/mcexp_20261103/full
R6=$A/checkouts/mcexp_20261103/repo_6de9d3e605900a628bae372bdba4ea3308e9750f
R070=$A/checkouts/mcexp_20261103/report_070a56996671f00ee483b7f42f910410a8094b73
CHECKS=${CHECKS:-checks_nocuts.py}; PHYS=${PHYS:-physics_sanity.py}; BNW=${BNW:-make_bumpnet_nocuts.py}
L=${TMPDIR:?}/nocuts_mc; mkdir -p $L/home $L/mpl $L/cache $L/tmp
trap 'rm -rf $L' EXIT
export HOME=$L/home MPLCONFIGDIR=$L/mpl XDG_CACHE_HOME=$L/cache TMPDIR=$L/tmp PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $A/envs/atlas-pipeline
echo "Job ${PBS_JOBID:-} on $(hostname) at $(date); CHECKS=$CHECKS PHYS=$PHYS BNW=$BNW"; df -h $L | tail -1
for d in mc checks physics start_masses bumpnet mc_controls_debug sha256_inputs_mc_before.txt; do test ! -e $W/$d; done
test -d $W/data_builds/zcut_off_peak_off
cd $W/scripts && sha256sum -c SHA256SUMS_scripts_v2.txt
hash_dir() { (cd "$1" && find . -type f | LC_ALL=C sort | xargs -d '\n' sha256sum); }
hash_inputs() { for d in $F/scratch_20261129 $T/data_build $T/mc_build $NP $W/data_builds; do echo "## $d"; hash_dir $d; done
                echo "## report"; sha256sum $F/build_20261129/fullrun_build_report.json; }
hash_inputs > $W/sha256_inputs_mc_before.txt
echo "hashed $(grep -vc '^##' $W/sha256_inputs_mc_before.txt) input files at $(date)"
sec() { awk -v h="## $1" '$0==h{f=1;next} /^## /{f=0} f' $W/sha256_inputs_mc_before.txt; }
mkdir -p $L/ref_data $L/ref_mc $L/ref_np $L/out
cp -p $T/data_build/* $L/ref_data/; cp -p $T/mc_build/*.root $L/ref_mc/; cp -p $NP/*.root $L/ref_np/
cp -a $W/data_builds $L/out/data; cp -p $F/build_20261129/fullrun_build_report.json $L/
diff <(sec $T/data_build) <(hash_dir $L/ref_data)
diff <(sec $T/mc_build | grep '\.root$') <(hash_dir $L/ref_mc)
diff <(sec $NP) <(hash_dir $L/ref_np)
diff <(sec $W/data_builds) <(hash_dir $L/out/data)
echo "node-local copies verified"

/usr/bin/time -v python -u $W/scripts/nocuts_build_mc.py --repo $R6 --old-build $F/build_20261129 \
    --scratch $F/scratch_20261129 --local $L/copies --ref-dir $L/ref_mc --ref-nopeak-dir $L/ref_np \
    --out-dir $L/out/mc --out-prefix fullrun --z-cut off --peak-removal off --also on:on on:off
test -z "$(git -C $R6 status --porcelain)"
mkdir $W/mc && cp -p $L/out/mc/zcut_off_peak_off/*.root $L/out/mc/nocuts_mc_report.json $W/mc/
(cd $W/mc && sha256sum *.root) > $W/sha256_outputs_mc.txt
echo "target MC copied: $(ls $W/mc/*.root | wc -l) ROOT files at $(date)"

rc=0
python -u $W/scripts/$CHECKS --ref-data $L/ref_data --ref-mc $L/ref_mc --ref-nopeak $L/ref_np \
    --data $L/out/data --mc $L/out/mc --out $L/out/checks || rc=1
echo "checks rc=$rc at $(date)"
python -u $W/scripts/$PHYS --data $L/out/data/zcut_off_peak_off/fullrun_bumpnet.root \
    --mc-dir $L/out/mc/zcut_off_peak_off --build-report $L/fullrun_build_report.json --out $L/out/physics \
    --compare-mc $L/ref_mc/fullrun_summedSM_mc.root || rc=$((rc|2))
mkdir $L/out/start_masses
(cd $R070 && python -u studies/mc_expansion_20261103/delivery/start_masses.py \
    --data-root $L/out/data/zcut_off_peak_off/fullrun_bumpnet.root \
    --mc-root $L/out/mc/zcut_off_peak_off/fullrun_summedSM_mc.root \
    --out-csv $L/out/start_masses/start_masses_nocuts.csv --out-json $L/out/start_masses/start_masses_nocuts.json) \
    || rc=$((rc|4))
test -z "$(git -C $R070 status --porcelain)"
python -u $W/scripts/$BNW --data-cropped $L/out/data/zcut_off_peak_off/fullrun_bumpnet_cropped.root \
    --data-uncropped $L/out/data/zcut_off_peak_off/fullrun_bumpnet.root \
    --mc $L/out/mc/zcut_off_peak_off/fullrun_summedSM_mc.root --table $L/out/start_masses/start_masses_nocuts.csv \
    --out-dir $L/out/bumpnet \
    --old-table $W/scripts/CMS_Run2016GH_data-prod2026-10-25_MC-build2026-11-29_common_start_masses.csv || rc=$((rc|8))
for d in checks physics start_masses bumpnet; do test -d $L/out/$d && cp -a $L/out/$d $W/$d || true; done
if [ $((rc & 1)) -ne 0 ]; then mkdir $W/mc_controls_debug && cp -a $L/out/mc/zcut_on_peak_on $L/out/mc/zcut_on_peak_off $W/mc_controls_debug/; fi

hash_inputs > $W/sha256_inputs_mc_after.txt
if cmp $W/sha256_inputs_mc_before.txt $W/sha256_inputs_mc_after.txt; then echo "INPUTS UNCHANGED"; else echo "INPUTS CHANGED"; rc=$((rc|16)); fi
echo "Job ${PBS_JOBID:-} finished at $(date), rc=$rc"
exit $rc
