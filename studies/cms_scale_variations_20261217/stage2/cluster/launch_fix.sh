#!/bin/bash
# ST s-channel (64635) fix, 18 Dec 2026 (run on the login node). Re-runs ONLY the builds, from the existing read tars
# of the full run (read only), then post with the fix checks and the byte-preserving compose:
#   5 builds (nominal + 4 variations, the variations with --scale-weight-correction 64635=FACTOR), 128 GB each
#   -> post (afterok on all builds): checks a-e as before + compose_fix.py against the previous delivery.
# HARD FILE GUARD: refuses to submit if (current file count + the files this run can create) > LIMIT.
#   bash launch_fix.sh COMMIT FACTOR
set -euo pipefail
export PATH=/opt/pbs/bin:$PATH
COMMIT=$1; FACTOR=$2; LIMIT=135900
S2=/storage/agrp/berkom/atlas-utilization/work/scale_variations_20261217/stage2
FULL=$S2/full
RUN=$S2/fix64635
SF=$S2/scripts_fix
test -f "$SF/sv2fix.bundle"; test ! -e "$RUN"
test "$(ls "$FULL"/read/read_*.tar | wc -l)" -eq 96
test -f "$FULL/delivery/CMS_syst_scale_with_peakremoval.tar"; test -f "$FULL/delivery/CMS_syst_scale_no_peakremoval.tar"
# files this run can create: 5 folders (run, logs, builds, delivery, checks), STATUS, jobids,
# 5 build tars + 5 logs, 2 delivery tars + 1 checks tar + 1 log
PLANNED=$((5 + 2 + 10 + 4))
NOW=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}')
echo "file count now $NOW; this run creates at most $PLANNED -> $((NOW+PLANNED)) (limit $LIMIT)"
if [ $((NOW + PLANNED)) -gt $LIMIT ]; then echo "STOP: would pass $LIMIT files; nothing submitted"; exit 3; fi
mkdir -p "$RUN/logs" "$RUN/builds" "$RUN/delivery" "$RUN/checks"
ST=$RUN/STATUS.txt
echo "$(date -u +%FT%TZ) fix64635 submitted: builds only from $FULL/read, commit $COMMIT, factor $FACTOR, file count $NOW" > "$ST"
V="RUN=$RUN,S2=$S2,COMMIT=$COMMIT,MODE=full,BUNDLE=$SF/sv2fix.bundle,READ_DIR=$FULL/read,CORR=64635=$FACTOR"
BS=""
for VAR in nominal GEN_muR_20_muF_10 GEN_muR_05_muF_10 GEN_muR_10_muF_20 GEN_muR_10_muF_05; do
  B=$(qsub -N sv2f_${VAR:0:12} -l ncpus=2,mem=128gb,walltime=12:00:00,io=25 \
        -v "$V,VAR=$VAR" -o "$RUN/logs/build_$VAR.log" "$SF/pbs_build.sh")
  BS="$BS:$B"; echo "build $VAR $B" >> "$RUN/jobids.txt"
done
P=$(qsub -W depend=afterok$BS -N sv2fp -l ncpus=1,mem=32gb,walltime=08:00:00,io=25 \
      -v "RUN=$RUN,S2=$S2,COMMIT=$COMMIT,MODE=full,BUNDLE=$SF/sv2fix.bundle,PREV=$FULL/delivery,FACTOR=$FACTOR" \
      -o "$RUN/logs/post.log" "$SF/pbs_post.sh")
echo "post $P" >> "$RUN/jobids.txt"
echo "$(date -u +%FT%TZ) jobs: builds${BS//:/ }, post $P" >> "$ST"
cat "$RUN/jobids.txt"
qstat -u berkom | tail -8
