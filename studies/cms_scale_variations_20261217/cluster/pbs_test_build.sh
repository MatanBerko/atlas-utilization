#!/bin/bash
# Stage-1 test builds: nominal from the ORIGINAL shards of the test files, nominal from the NEW
# shards, and the four variations x {rate+shape, shape-only} from the new shards. Settings = the
# 13 Dec 2026 tails-kept BumpNet MC: peak weighted, combined scope, raw >=100 rule, upstream40,
# tail kept, and the cut positions of the 13 Dec build (tails_mc_report.json). Then the checks.
#PBS -N sv_test_bld
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
set -euo pipefail
W=/storage/agrp/berkom/atlas-utilization/work/scale_variations_20261217
A=/storage/agrp/berkom/atlas-utilization/work
T=${TMPDIR:-/var/tmp}/svb_${PBS_JOBID}
R=$T/repo
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export HOME=$T/home XDG_CACHE_HOME=$T/home/.cache MPLCONFIGDIR=$T/home/.mpl
mkdir -p "$HOME"
git clone -q "$W/sv.bundle" "$R" -b feature/cms-scale-variations-20261217
git -C "$R" checkout -q "$COMMIT"
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh
conda activate /storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline
cd "$R"; echo "commit=$(git rev-parse HEAD) host=$(hostname)"
REG=$A/mcexp_20261103/full/registry/cms_mc_normalisation_v6.json
CUTS=$A/tails_rebuild_20261212/mc_build/tails_mc_report.json

# original shards of the test files: copied (never opened in place), hashed before and after
src_of() { case $1 in 67801|35631) echo $A/fullrun_20261025/mc/runs;; *) echo $A/mcexp_20261103/full/runs;; esac; }
: > $W/test/sha256_old_inputs_before.txt
while read -r RID FI; do
  S=$(src_of $RID)/record$RID/job_$FI; D=$T/old_runs/record$RID/job_$FI; mkdir -p $D
  sha256sum $S/dataset_shard_rare4_inclusive.sqlite $S/job_metadata.json >> $W/test/sha256_old_inputs_before.txt
  cp $S/dataset_shard_rare4_inclusive.sqlite $S/job_metadata.json $D/
done < $W/test/test_files.txt
mkdir -p $T/new_runs && cp -r $W/test/runs_sv/. $T/new_runs/

COMMON="--registry $REG --out-prefix test --peak-on weighted --peak-scope combined --min-events-basis raw
        --output-mode both --multiplicity-rule upstream40 --keep-tail --cuts-from-report $CUTS --smoke-test"
build() { local name=$1 runs=$2; shift 2
  echo "=== build $name"; /usr/bin/time -v python -u studies/cms_mc_weights_v3/deliver/build_mc_delivery.py \
    --runs-dir $runs --out-dir $W/test/builds/$name --scratch-dir $T/scratch_$name $COMMON "$@" \
    > $W/test/builds/log_$name.txt 2>&1 || echo "BUILD FAILED: $name"; tail -3 $W/test/builds/log_$name.txt; }
mkdir -p $W/test/builds
build nominal_old $T/old_runs
build nominal_new $T/new_runs
for V in GEN_muR_20_muF_10 GEN_muR_05_muF_10 GEN_muR_10_muF_20 GEN_muR_10_muF_05; do
  build ${V}_rs $T/new_runs --weight-variation $V --variation-normalisation rate+shape
  build ${V}_so $T/new_runs --weight-variation $V --variation-normalisation shape-only
done

python -u studies/cms_scale_variations_20261217/test/compare_test.py --test-dir $W/test \
    --old-runs $T/old_runs --no-weight-records 74292 --out $W/test/compare.json

: > $W/test/sha256_old_inputs_after.txt
while read -r RID FI; do S=$(src_of $RID)/record$RID/job_$FI
  sha256sum $S/dataset_shard_rare4_inclusive.sqlite $S/job_metadata.json >> $W/test/sha256_old_inputs_after.txt
done < $W/test/test_files.txt
cmp $W/test/sha256_old_inputs_before.txt $W/test/sha256_old_inputs_after.txt && echo "old inputs unchanged"
rm -rf "$T"
