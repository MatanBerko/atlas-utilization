#!/bin/bash
# Nocuts sanity 15 Dec 2026, JOB 1 -- DATA. The 13 Dec data build (75b399e builder, tails kept) on a NODE-LOCAL COPY
# of the 25 Oct per-file outputs, in three settings (nocuts_build_data.py):
#   zcut_on_peak_on (= 13 Dec, control), zcut_on_peak_off, zcut_off_peak_off (the target).
# Then a SMOKE TEST of the downstream scripts (checks_nocuts.py, physics_sanity.py, start_masses.py +
# make_bumpnet_nocuts.py) with the 13 Dec / 14 Dec MC files standing in for the MC builds; the data parts of the
# checks are real. Every input is hashed before and after; the runs folder is copied (never opened in place).
# Writes only $W/data_builds, $W/checks_data_smoke and $W/sha256_*_data_*.txt (refused if they exist). Not $HOME.
#PBS -N nocuts_data
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=1:mem=32gb,walltime=04:00:00,io=25
set -euo pipefail
A=/storage/agrp/berkom/atlas-utilization; W=/storage/agrp/berkom/cms_nocuts_20261215
RUNS=$A/work/fullrun_20261025/data/runs; T=$A/work/tails_rebuild_20261212; NP=$A/work/mc_nopeakcut_20261214/build/peak_off
F=$A/work/mcexp_20261103/full
R75=$A/checkouts/fullrun_20261025/repo_75b399e; R070=$A/checkouts/mcexp_20261103/report_070a56996671f00ee483b7f42f910410a8094b73
L=${TMPDIR:?}/nocuts_data; mkdir -p $L/home $L/mpl $L/cache $L/tmp
trap 'rm -rf $L' EXIT
export HOME=$L/home MPLCONFIGDIR=$L/mpl XDG_CACHE_HOME=$L/cache TMPDIR=$L/tmp PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $A/envs/atlas-pipeline
echo "Job ${PBS_JOBID:-} on $(hostname) at $(date)"; df -h $L | tail -1
test ! -e $W/data_builds; test ! -e $W/checks_data_smoke; test ! -e $W/sha256_inputs_data_before.txt
cd $W/scripts && sha256sum -c SHA256SUMS_scripts.txt
hash_dir() { (cd "$1" && find . -type f | LC_ALL=C sort | xargs -d '\n' sha256sum); }
hash_inputs() { for d in $RUNS $T/data_build $T/mc_build $NP; do echo "## $d"; hash_dir $d; done
                echo "## report"; sha256sum $F/build_20261129/fullrun_build_report.json; }
hash_inputs > $W/sha256_inputs_data_before.txt
echo "hashed $(grep -vc '^##' $W/sha256_inputs_data_before.txt) input files at $(date)"

# ---- node-local copies, each verified against the originals' hashes
mkdir $L/runs $L/ref_data $L/ref_mc $L/ref_np
cp -a $RUNS/. $L/runs/; cp -p $T/data_build/* $L/ref_data/; cp -p $T/mc_build/*.root $L/ref_mc/; cp -p $NP/*.root $L/ref_np/
cp -p $F/build_20261129/fullrun_build_report.json $L/
sec() { awk -v h="## $1" '$0==h{f=1;next} /^## /{f=0} f' $W/sha256_inputs_data_before.txt; }
diff <(sec $RUNS) <(hash_dir $L/runs)
diff <(sec $T/data_build) <(hash_dir $L/ref_data)
diff <(sec $NP) <(hash_dir $L/ref_np)
diff <(sec $T/mc_build | grep '\.root$') <(hash_dir $L/ref_mc)
echo "node-local copies verified: $(find $L/runs -type f | wc -l) runs files"
df -h $L | tail -1

# ---- the three data builds
for zp in "on on" "on off" "off off"; do
  set -- $zp
  /usr/bin/time -v python -u $W/scripts/nocuts_build_data.py --repo $R75 --runs-dir $L/runs \
      --out-dir $L/out/data/zcut_$1_peak_$2 --out-prefix fullrun --z-cut $1 --peak-removal $2
done
test -z "$(git -C $R75 status --porcelain)"
mkdir -p $W/data_builds && cp -a $L/out/data/. $W/data_builds/
(cd $W/data_builds && sha256sum */*.root) > $W/sha256_outputs_data.txt; cat $W/sha256_outputs_data.txt

# ---- smoke test of the downstream scripts (MC = 13 Dec / 14 Dec files as stand-ins; data parts real)
src=0
mkdir $L/fake_mc
ln -s $L/ref_mc $L/fake_mc/zcut_on_peak_on; ln -s $L/ref_np $L/fake_mc/zcut_on_peak_off; ln -s $L/ref_np $L/fake_mc/zcut_off_peak_off
python -u $W/scripts/checks_nocuts.py --ref-data $L/ref_data --ref-mc $L/ref_mc --ref-nopeak $L/ref_np \
    --data $L/out/data --mc $L/fake_mc --out $W/checks_data_smoke || src=$?
echo "SMOKE checks rc=$src"
python -u $W/scripts/physics_sanity.py --data $L/out/data/zcut_off_peak_off/fullrun_bumpnet.root \
    --mc-dir $L/ref_np --build-report $L/fullrun_build_report.json --out $L/smoke_phys \
    --compare-mc $L/ref_mc/fullrun_summedSM_mc.root && echo "SMOKE physics OK" || echo "SMOKE physics FAILED rc=$?"
mkdir $L/smoke_sm
(cd $R070 && python -u studies/mc_expansion_20261103/delivery/start_masses.py \
    --data-root $L/out/data/zcut_off_peak_off/fullrun_bumpnet.root --mc-root $L/ref_np/fullrun_summedSM_mc.root \
    --out-csv $L/smoke_sm/sm.csv --out-json $L/smoke_sm/sm.json > $L/smoke_sm/log 2>&1) && echo "SMOKE start_masses OK" \
    || { echo "SMOKE start_masses FAILED"; tail -20 $L/smoke_sm/log; }
test -z "$(git -C $R070 status --porcelain)"
python -u $W/scripts/make_bumpnet_nocuts.py --data-cropped $L/out/data/zcut_off_peak_off/fullrun_bumpnet_cropped.root \
    --data-uncropped $L/out/data/zcut_off_peak_off/fullrun_bumpnet.root --mc $L/ref_np/fullrun_summedSM_mc.root \
    --table $L/smoke_sm/sm.csv --out-dir $L/smoke_bn \
    --old-table $W/scripts/CMS_Run2016GH_data-prod2026-10-25_MC-build2026-11-29_common_start_masses.csv \
    && echo "SMOKE bumpnet OK" || echo "SMOKE bumpnet rc=$? (expected to differ: MC stand-in has the Z cut)"
ls $L/smoke_phys $L/smoke_bn || true

hash_inputs > $W/sha256_inputs_data_after.txt
if cmp $W/sha256_inputs_data_before.txt $W/sha256_inputs_data_after.txt; then echo "INPUTS UNCHANGED"; else echo "INPUTS CHANGED"; exit 3; fi
echo "Job ${PBS_JOBID:-} finished at $(date)"
