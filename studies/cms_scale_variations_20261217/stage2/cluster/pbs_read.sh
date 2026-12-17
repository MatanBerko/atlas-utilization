#!/bin/bash
# Stage 2, step 1 of 4: the one-pass re-read of the MC files with --scale-weights (array job).
# Subjob J reads the files listed for J in $RUN/read_mapping.txt ("<J> <record> <file_index> <seconds>").
# Per file: the driver writes into node-local disk; then EXACTLY two files are kept (the rare4 inclusive
# shard and job_metadata.json) plus the driver log, and they are APPENDED at once to this subjob's single
# tar on /storage ($RUN/read/read_JJJ.tar). So every finished file is saved before the next one starts, and
# a later failure cannot lose it. Nothing on /storage is ever deleted or overwritten by this job.
# Env: COMMIT (code), RUN (run folder on /storage), S2 (stage-2 folder with scripts/ and the bundle).
#PBS -N sv2_read
#PBS -q N
#PBS -m n
#PBS -j oe
#PBS -S /bin/bash
set -uo pipefail
RUN=${RUN:?}; S2=${S2:?}; COMMIT=${COMMIT:?}; J=${PBS_ARRAY_INDEX:?}
STATUS=$RUN/STATUS.txt
TARF=$RUN/read/read_$(printf %03d "$J").tar
T=${TMPDIR:?}/sv2r_${PBS_JOBID//[^A-Za-z0-9]/_}
case "$T" in /storage/*|"") echo "STOP: scratch $T is not node-local"; exit 2;; esac
mkdir -p "$T/home" "$T/out" "$T/stage"
export HOME=$T/home XDG_CACHE_HOME=$T/home/.cache MPLCONFIGDIR=$T/home/.mpl PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
note() { echo "$(date -u +%FT%TZ) $*" | tee -a "$STATUS"; }
if [ -e "$TARF" ]; then note "read $J: STOP, $TARF already exists (never overwritten)"; exit 2; fi
git clone -q "$S2/scripts/sv2.bundle" "$T/repo" -b feature/cms-scale-variations-20261217 || exit 2
git -C "$T/repo" checkout -q "$COMMIT" || exit 2
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh
conda activate /storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline
cd "$T/repo"
echo "job $PBS_JOBID subjob $J host $(hostname) commit $(git rev-parse HEAD) dirty $(git status --porcelain | wc -l)"
df -h "$T" | tail -1
n=0; ok=0; failed=""
while read -r JJ RID FI SEC; do
  [ "$JJ" = "$J" ] || continue
  n=$((n+1))
  OUT=$T/out/r${RID}_f${FI}
  DEST_REL=runs/record$RID/job_$FI
  good=0
  for attempt in 1 2 3; do
    rm -rf -- "$OUT"; mkdir -p "$OUT"
    t0=$SECONDS
    /usr/bin/time -v python -u studies/cms_datasets/cluster/run_dataset_on_file.py \
        --is-mc --dataset-label MC --record-id "$RID" --file-index "$FI" \
        --output-dir "$OUT" --population matched4 --scale-weights > "$T/out/log_${RID}_${FI}.txt" 2>&1
    rc=$?
    if [ $rc -eq 0 ] && [ -s "$OUT/dataset_shard_rare4_inclusive.sqlite" ] && [ -s "$OUT/job_metadata.json" ] \
       && grep -q '"mc_scale_weights"' "$OUT/job_metadata.json"; then good=1; break; fi
    echo "record $RID file $FI attempt $attempt failed (rc=$rc)"; tail -5 "$T/out/log_${RID}_${FI}.txt"
    sleep $((60*attempt))
  done
  if [ $good -eq 1 ]; then
    for side in -wal -shm; do
      if [ -s "$OUT/dataset_shard_rare4_inclusive.sqlite$side" ]; then
        echo "STOP: non-empty $side next to record $RID file $FI shard"; good=0; fi
    done
  fi
  if [ $good -eq 1 ]; then
    mkdir -p "$T/stage/$DEST_REL"
    cp "$OUT/dataset_shard_rare4_inclusive.sqlite" "$OUT/job_metadata.json" "$T/stage/$DEST_REL/"
    cp "$T/out/log_${RID}_${FI}.txt" "$T/stage/$DEST_REL/driver_log.txt"
    if tar -rf "$TARF" -C "$T/stage" "$DEST_REL/dataset_shard_rare4_inclusive.sqlite" \
         "$DEST_REL/job_metadata.json" "$DEST_REL/driver_log.txt"; then
      ok=$((ok+1)); echo "saved record $RID file $FI in $((SECONDS-t0)) s (original ${SEC} s)"
    else
      failed="$failed $RID/$FI(tar)"; echo "STOP: append to $TARF failed"; break
    fi
    rm -rf -- "$T/stage/runs"
  else
    failed="$failed $RID/$FI"
  fi
  rm -rf -- "$OUT"
done < "$RUN/read_mapping.txt"
note "read $J: $ok of $n files saved, failed:${failed:- none}, ${SECONDS} s on $(hostname)"
rm -rf -- "$T"
[ "$n" -gt 0 ] && [ "$ok" -eq "$n" ]
