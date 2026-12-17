#!/bin/bash
# Stage-1 test: the per-file driver on a few MC files, from the pinned test checkout.
# MAPPING line: "<array_index> <record_id> <file_index> <mode>", mode = sv (--scale-weights) or plain.
# The driver writes into node-local $TMPDIR; only the two files the builder reads
# (rare4 inclusive shard + job_metadata.json) are copied to /storage (lean layout).
#PBS -N sv_test_drv
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
set -euo pipefail
W=/storage/agrp/berkom/atlas-utilization/work/scale_variations_20261217
# Everything temporary is node-local: the code checkout (cloned from the bundle; a checkout on
# /storage would add ~2,400 files), HOME, caches and the driver's own output.
T=${TMPDIR:-/var/tmp}/sv_${PBS_JOBID}
R=$T/repo
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export HOME=$T/home XDG_CACHE_HOME=$T/home/.cache MPLCONFIGDIR=$T/home/.mpl
mkdir -p "$HOME"
git clone -q "$W/sv.bundle" "$R" -b feature/cms-scale-variations-20261217
git -C "$R" checkout -q "$COMMIT"
LINE=$(sed -n "${PBS_ARRAY_INDEX}p" "$MAPPING_FILE")
read -r IDX RID FI MODE <<< "$LINE"
test "$IDX" = "$PBS_ARRAY_INDEX"
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh
conda activate /storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline
cd "$R"
echo "commit=$(git rev-parse HEAD) dirty=$(git status --porcelain | wc -l) host=$(hostname) record=$RID file=$FI mode=$MODE"
LOCAL=$T/out
mkdir -p "$LOCAL"
EXTRA=""; [[ "$MODE" == sv ]] && EXTRA="--scale-weights"
/usr/bin/time -v python -u studies/cms_datasets/cluster/run_dataset_on_file.py \
    --is-mc --dataset-label MC --record-id "$RID" --file-index "$FI" \
    --output-dir "$LOCAL" --population matched4 $EXTRA
DEST=$OUT_BASE/runs_$MODE/record$RID/job_$FI
mkdir -p "$DEST"
cp "$LOCAL"/dataset_shard_rare4_inclusive.sqlite* "$LOCAL/job_metadata.json" "$DEST/"
ls -la "$LOCAL" "$DEST"
rm -rf "$T"
