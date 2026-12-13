#!/bin/bash
# LQ signals, 12 Dec 2026: per-sample event counts and sums of weights
# (lq_event_sums.py), one array subjob per sample. Reads the NanoAOD file and
# re-runs the unchanged production driver into $WORK_DIR/audit/; never writes
# into $WORK_DIR/runs/. MAPPING_FILE lines: "<array_index> <record_id> <file_index>".
#PBS -N lq_sums
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
set -euo pipefail
WORK_DIR="${WORK_DIR:?}"; REPO_DIR="${REPO_DIR:?}"; MAPPING_FILE="${MAPPING_FILE:?}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export MPLCONFIGDIR="$WORK_DIR/.mplconfig" XDG_CACHE_HOME="$WORK_DIR/.cache" HOME="$WORK_DIR/.jobhome"
mkdir -p "$MPLCONFIGDIR" "$XDG_CACHE_HOME" "$HOME" "$WORK_DIR/event_sums"
read -r MAP_INDEX RECORD_ID FILE_INDEX <<< "$(sed -n "${PBS_ARRAY_INDEX}p" "$MAPPING_FILE")"
test "$MAP_INDEX" = "$PBS_ARRAY_INDEX"
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh
conda activate /storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline
cd "$REPO_DIR"
echo "Job $PBS_JOBID record $RECORD_ID on $(hostname) at $(date); commit=$(git rev-parse HEAD)"
/usr/bin/time -v python -u studies/lq_signals_20261212/lq_event_sums.py \
    --record "$RECORD_ID" --file-index "$FILE_INDEX" \
    --audit-dir "$WORK_DIR/audit/record${RECORD_ID}/job_${FILE_INDEX}" \
    --out-json "$WORK_DIR/event_sums/record${RECORD_ID}.json"
echo "finished at $(date)"
