#!/bin/bash
# Heavy Higgs step 1, 27 Dec 2026 (on wipp-home): the 21 Dec chain (../../ariel_bbll_20261221/cluster/submit_bbll.sh)
#   prod  : UNCHANGED pbs_mc_pilot.sh at the pin 6de9d3e; sums : 12 Dec event-sums audit; build : lq_build.py.
set -euo pipefail
export PATH=/opt/pbs/bin:$PATH
W=/storage/agrp/berkom/heavy_higgs_injection_20261227
A=/storage/agrp/berkom/atlas-utilization
PIN=6de9d3e605900a628bae372bdba4ea3308e9750f
PIN_REPO=$A/checkouts/mcexp_20261103/repo_$PIN
LQR=$A/checkouts/lq_signals_20261212/repo_f228095fc3e5aba7684e5a7fb231bc99fd6434fe
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files before submit: $NF"
test $((NF + 150)) -le 135900
test "$(git -C $PIN_REPO rev-parse HEAD)" = "$PIN"; test -z "$(git -C $PIN_REPO status --porcelain)"
test -z "$(git -C $LQR status --porcelain)"
test ! -e $W/runs && test ! -e $W/jobids_step1.txt
cd $W/scripts && sha256sum -c SHA256SUMS_step1.txt
mkdir -p $W/logs/prod $W/logs/sums $W/logs/build
printf '1 43165 0\n2 43165 1\n3 43225 0\n' > $W/mapping.txt
PROD=$(qsub -N hh_prod -J 1-3 -l walltime=04:00:00,mem=6gb,io=25 -o $W/logs/prod/ -e $W/logs/prod/ \
    -v WORK_DIR=$W,REPO_DIR=$PIN_REPO,MAPPING_FILE=$W/mapping.txt,PYTHONDONTWRITEBYTECODE=1 \
    $PIN_REPO/studies/cms_mc_weights_v3/cluster/pbs_mc_pilot.sh)
SUMS=$(qsub -J 1-3 -l walltime=04:00:00,mem=6gb,io=25 -o $W/logs/sums/ -e $W/logs/sums/ \
    -v WORK_DIR=$W,REPO_DIR=$LQR,MAPPING_FILE=$W/mapping.txt $W/scripts/pbs_event_sums_hh.sh)
BUILD=$(qsub -W depend=afterany:$PROD:$SUMS -o $W/logs/build/build.out -e $W/logs/build/build.err \
    $W/scripts/pbs_build_signal.sh)
printf "prod %s\nsums %s\nbuild %s\n" "$PROD" "$SUMS" "$BUILD" | tee $W/jobids_step1.txt
