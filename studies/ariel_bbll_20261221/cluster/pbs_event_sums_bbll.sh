#!/bin/bash
# Ariel bb+ll, 21 Dec 2026: event-sums audit of the LQToBEle files = the 12 Dec pbs_event_sums.sh, with ONE change:
# the output json is named per FILE (record<id>_file<i>.json), because 42267 has 8 files (the 12 Dec records had 1).
# lq_event_sums.py itself is the 12 Dec one, unchanged, from the 12 Dec LQ checkout (REPO_DIR).
#PBS -N bbll_sums
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
set -euo pipefail
WORK_DIR="${WORK_DIR:?}"; REPO_DIR="${REPO_DIR:?}"; MAPPING_FILE="${MAPPING_FILE:?}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
L="${TMPDIR:?}/bbll_sums"; mkdir -p "$L/home" "$L/mpl" "$L/cache"
export MPLCONFIGDIR="$L/mpl" XDG_CACHE_HOME="$L/cache" HOME="$L/home"
mkdir -p "$WORK_DIR/event_sums"
read -r MAP_INDEX RECORD_ID FILE_INDEX <<< "$(sed -n "${PBS_ARRAY_INDEX}p" "$MAPPING_FILE")"
test "$MAP_INDEX" = "$PBS_ARRAY_INDEX"
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh
conda activate /storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline
cd "$REPO_DIR"
echo "Job $PBS_JOBID record $RECORD_ID file $FILE_INDEX on $(hostname) at $(date); commit=$(git rev-parse HEAD)"
/usr/bin/time -v python -u studies/lq_signals_20261212/lq_event_sums.py \
    --record "$RECORD_ID" --file-index "$FILE_INDEX" \
    --audit-dir "$WORK_DIR/audit/record${RECORD_ID}/job_${FILE_INDEX}" \
    --out-json "$WORK_DIR/event_sums/record${RECORD_ID}_file${FILE_INDEX}.json"
test -z "$(git status --porcelain)"
rm -rf "$L"
echo "finished at $(date)"
