#!/bin/bash
# Stage 2 chain launcher (run on the login node). Submits, with dependencies, all at once:
#   read array (N jobs) -> gate (afterany on the array; fails unless every file is saved)
#   -> 5 builds: nominal + 4 variations (afterok on the gate) -> post: checks + packing (afterok on all builds)
# HARD FILE GUARD: refuses to submit if (current file count + the files this run can create) > LIMIT.
#   bash launch_chain.sh MODE(smoke|full) COMMIT
set -euo pipefail
export PATH=/opt/pbs/bin:$PATH
MODE=$1; COMMIT=$2; LIMIT=135900
S2=/storage/agrp/berkom/atlas-utilization/work/scale_variations_20261217/stage2
RUN=$S2/$MODE
MAP=$S2/scripts/read_mapping_$MODE.txt
test -f "$MAP"; test -f "$S2/scripts/sv2.bundle"; test ! -e "$RUN"
N=$(awk '{print $1}' "$MAP" | sort -un | wc -l)
NF=$(wc -l < "$MAP")
# files this run can create: 6 folders, STATUS, jobids, mapping copy, N tars + N logs, gate json + log,
# 5 build tars + 5 logs, 3 post tars + 1 log
PLANNED=$((6 + 3 + 2*N + 2 + 10 + 4))
NOW=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}')
echo "file count now $NOW; this run creates at most $PLANNED -> $((NOW+PLANNED)) (limit $LIMIT)"
if [ $((NOW + PLANNED)) -gt $LIMIT ]; then echo "STOP: would pass $LIMIT files; nothing submitted"; exit 3; fi
mkdir -p "$RUN/read" "$RUN/logs" "$RUN/builds" "$RUN/delivery" "$RUN/checks"
cp "$MAP" "$RUN/read_mapping.txt"
ST=$RUN/STATUS.txt
echo "$(date -u +%FT%TZ) chain $MODE submitted: $NF files in $N read jobs, commit $COMMIT, file count $NOW" > "$ST"
V="RUN=$RUN,S2=$S2,COMMIT=$COMMIT,MODE=$MODE"
WT_READ=10:00:00; WT_BUILD=12:00:00; MEM_BUILD=64gb
[ "$MODE" = smoke ] && { WT_READ=02:00:00; WT_BUILD=02:00:00; MEM_BUILD=16gb; }
R=$(qsub -J 1-$N -N sv2r_$MODE -l ncpus=1,mem=8gb,walltime=$WT_READ,io=25 -v "$V" \
      -o "$RUN/logs/read_^array_index^.log" "$S2/scripts/pbs_read.sh")
G=$(qsub -W depend=afterany:$R -N sv2g_$MODE -l ncpus=1,mem=4gb,walltime=02:00:00,io=25 -v "$V" \
      -o "$RUN/logs/gate.log" "$S2/scripts/pbs_gate.sh")
BS=""
for VAR in nominal GEN_muR_20_muF_10 GEN_muR_05_muF_10 GEN_muR_10_muF_20 GEN_muR_10_muF_05; do
  B=$(qsub -W depend=afterok:$G -N sv2b_${VAR:0:12} -l ncpus=2,mem=$MEM_BUILD,walltime=$WT_BUILD,io=25 \
        -v "$V,VAR=$VAR" -o "$RUN/logs/build_$VAR.log" "$S2/scripts/pbs_build.sh")
  BS="$BS:$B"; echo "build $VAR $B" >> "$RUN/jobids.txt"
done
P=$(qsub -W depend=afterok$BS -N sv2p_$MODE -l ncpus=1,mem=32gb,walltime=08:00:00,io=25 -v "$V" \
      -o "$RUN/logs/post.log" "$S2/scripts/pbs_post.sh")
{ echo "read $R"; echo "gate $G"; echo "post $P"; } >> "$RUN/jobids.txt"
echo "$(date -u +%FT%TZ) jobs: read $R, gate $G, builds${BS//:/ }, post $P" >> "$ST"
cat "$RUN/jobids.txt"
qstat -u berkom | tail -12
