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
R=$W/repo
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export HOME=$W/.jobhome XDG_CACHE_HOME=$W/.jobhome/.cache MPLCONFIGDIR=$W/.jobhome/.mpl
mkdir -p "$HOME"
LINE=$(sed -n "${PBS_ARRAY_INDEX}p" "$MAPPING_FILE")
read -r IDX RID FI MODE <<< "$LINE"
test "$IDX" = "$PBS_ARRAY_INDEX"
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh
conda activate /storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline
cd "$R"
echo "commit=$(git rev-parse HEAD) dirty=$(git status --porcelain | wc -l) host=$(hostname) record=$RID file=$FI mode=$MODE"
LOCAL=${TMPDIR:-/var/tmp}/sv_${PBS_JOBID}/out
mkdir -p "$LOCAL"
EXTRA=""; [[ "$MODE" == sv ]] && EXTRA="--scale-weights"
/usr/bin/time -v python -u studies/cms_datasets/cluster/run_dataset_on_file.py \
    --is-mc --dataset-label MC --record-id "$RID" --file-index "$FI" \
    --output-dir "$LOCAL" --population matched4 $EXTRA
DEST=$OUT_BASE/runs_$MODE/record$RID/job_$FI
mkdir -p "$DEST"
cp "$LOCAL"/dataset_shard_rare4_inclusive.sqlite* "$LOCAL/job_metadata.json" "$DEST/"
ls -la "$LOCAL" "$DEST"
rm -rf "${TMPDIR:-/var/tmp}/sv_${PBS_JOBID}"
