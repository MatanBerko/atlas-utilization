#!/bin/bash
# LQ signals, 12 Dec 2026: submit production (unchanged pbs_mc_pilot.sh at the
# background pin 6de9d3e), the event-sums audit, and the build (afterok on both).
# Usage, on wipp-home:  bash submit_lq_20261212.sh <branch commit sha>
set -euo pipefail
SHA="${1:?branch commit sha}"
BASE=/storage/agrp/berkom/atlas-utilization
W=$BASE/work/lq_signals_20261212
PIN=6de9d3e605900a628bae372bdba4ea3308e9750f
PIN_REPO=$BASE/checkouts/mcexp_20261103/repo_$PIN
LQ_REPO=$BASE/checkouts/lq_signals_20261212/repo_$SHA
QSUB=/opt/pbs/bin/qsub

test "$(git -C "$PIN_REPO" rev-parse HEAD)" = "$PIN"
test -z "$(git -C "$PIN_REPO" status --porcelain)"
test "$(git -C "$LQ_REPO" rev-parse HEAD)" = "$SHA"
test -z "$(git -C "$LQ_REPO" status --porcelain)"
test ! -e "$W/runs" && test ! -e "$W/jobids.txt"
mkdir -p "$W/logs/prod" "$W/logs/sums" "$W/logs/build"

# One file per record (samples.json), file index 0.
python3 - "$LQ_REPO/studies/lq_signals_20261212/samples.json" > "$W/mapping.txt" <<'PY'
import json, sys
recs = json.load(open(sys.argv[1]))["records"]
for i, (rid, v) in enumerate(recs.items(), 1):
    assert v["n_files_portal"] == 1
    print(i, rid, 0)
PY
N=$(wc -l < "$W/mapping.txt")
test "$N" = 7

PROD=$($QSUB -N lq_prod -J 1-$N -l walltime=04:00:00,mem=6gb,io=25 \
    -o "$W/logs/prod/" -e "$W/logs/prod/" \
    -v WORK_DIR="$W",REPO_DIR="$PIN_REPO",MAPPING_FILE="$W/mapping.txt" \
    "$PIN_REPO/studies/cms_mc_weights_v3/cluster/pbs_mc_pilot.sh")
SUMS=$($QSUB -J 1-$N -l walltime=04:00:00,mem=6gb,io=25 \
    -o "$W/logs/sums/" -e "$W/logs/sums/" \
    -v WORK_DIR="$W",REPO_DIR="$LQ_REPO",MAPPING_FILE="$W/mapping.txt" \
    "$LQ_REPO/studies/lq_signals_20261212/cluster/pbs_event_sums.sh")
BUILD=$($QSUB -W depend=afterok:$PROD:$SUMS -l walltime=04:00:00,mem=8gb,io=25 \
    -o "$W/logs/build/build.out" -e "$W/logs/build/build.err" \
    -v WORK_DIR="$W",REPO_DIR="$LQ_REPO",DATE=2026-12-12 \
    "$LQ_REPO/studies/lq_signals_20261212/cluster/pbs_build.sh")
printf "prod %s\nsums %s\nbuild %s\n" "$PROD" "$SUMS" "$BUILD" | tee "$W/jobids.txt"
