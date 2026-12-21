#!/bin/bash
# Ariel bb+ll, 21 Dec 2026: submit (on wipp-home)
#   prod  : 9 LQToBEle files, the UNCHANGED production script pbs_mc_pilot.sh at the background pin 6de9d3e
#           (exactly as the 12 Dec LQToBMu production);
#   sums  : the 12 Dec event-sums audit on the same 9 files;
#   build : afterok prod+sums: lq_build.py for 42267/42281 + per-event signal extraction (4 LQ samples);
#   datamc: data + MC per-event extraction (no dependency).
set -euo pipefail
export PATH=/opt/pbs/bin:$PATH
W=/storage/agrp/berkom/ariel_bbll_20261221
A=/storage/agrp/berkom/atlas-utilization
PIN=6de9d3e605900a628bae372bdba4ea3308e9750f
PIN_REPO=$A/checkouts/mcexp_20261103/repo_$PIN
LQR=$A/checkouts/lq_signals_20261212/repo_f228095fc3e5aba7684e5a7fb231bc99fd6434fe
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files before submit: $NF"
test "$NF" -lt 135000
test "$(git -C $PIN_REPO rev-parse HEAD)" = "$PIN"; test -z "$(git -C $PIN_REPO status --porcelain)"
test -z "$(git -C $LQR status --porcelain)"
test ! -e $W/runs && test ! -e $W/jobids.txt
cd $W/scripts && sha256sum -c SHA256SUMS_scripts.txt
mkdir -p $W/logs/prod $W/logs/sums $W/logs/build $W/logs/datamc
python3 - $W/scripts/samples_bele.json > $W/mapping.txt <<'PY'
import json, sys
i = 0
for rid, v in json.load(open(sys.argv[1]))["records"].items():
    for f in range(v["n_files_portal"]):
        i += 1
        print(i, rid, f)
PY
N=$(wc -l < $W/mapping.txt); test "$N" = 9; cat $W/mapping.txt
PROD=$(qsub -N bbll_prod -J 1-$N -l walltime=04:00:00,mem=6gb,io=25 -o $W/logs/prod/ -e $W/logs/prod/ \
    -v WORK_DIR=$W,REPO_DIR=$PIN_REPO,MAPPING_FILE=$W/mapping.txt,PYTHONDONTWRITEBYTECODE=1 \
    $PIN_REPO/studies/cms_mc_weights_v3/cluster/pbs_mc_pilot.sh)
SUMS=$(qsub -J 1-$N -l walltime=04:00:00,mem=6gb,io=25 -o $W/logs/sums/ -e $W/logs/sums/ \
    -v WORK_DIR=$W,REPO_DIR=$LQR,MAPPING_FILE=$W/mapping.txt $W/scripts/pbs_event_sums_bbll.sh)
BUILD=$(qsub -W depend=afterany:$PROD:$SUMS -o $W/logs/build/build.out -e $W/logs/build/build.err \
    $W/scripts/pbs_build_signal.sh)
DM=$(qsub -o $W/logs/datamc/datamc.out -e $W/logs/datamc/datamc.err $W/scripts/pbs_data_mc.sh)
printf "prod %s\nsums %s\nbuild %s\ndatamc %s\n" "$PROD" "$SUMS" "$BUILD" "$DM" | tee $W/jobids.txt
