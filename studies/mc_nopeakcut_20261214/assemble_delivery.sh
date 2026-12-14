#!/bin/bash
# MC nopeakcut (14 Dec 2026): assemble the Mac delivery folder from verified local copies of the cluster outputs.
# COPIES only (cp -p, then cmp). Refuses an existing target. READMEs and SHA256SUMS.txt are added afterwards.
#   bash assemble_delivery.sh <copied cluster build/peak_off/> <TARGET = ~/Desktop/CMS_delivary_14_Dec>
# Names = the 13 Dec names (CMS_delivary_13_Dec/MC) with _nopeakcut2026-12-14 before _mc.root.
set -euo pipefail
S=$1; D=$2
REPO=$(cd "$(dirname "$0")/../.." && pwd)
NAMES=$REPO/studies/nominal6_additions_20261127/build_20261129/per_sample_names_20261129.txt
TAG=tailskept2026-12-12_nopeakcut2026-12-14
MC=CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_${TAG}_mc.root
test ! -e "$D"
mkdir -p "$D/MC_nopeakcut/per_sample"
c() { test ! -e "$2"; cp -p "$1" "$2"; cmp "$1" "$2"; }
c "$S/fullrun_summedSM_mc.root" "$D/MC_nopeakcut/$MC"
n=0
while read -r rid name; do
  c "$S/fullrun_record${rid}_mc.root" "$D/MC_nopeakcut/per_sample/${name%_mc.root}_${TAG}_mc.root"
  n=$((n+1))
done < "$NAMES"
test "$n" = 77; test "$(ls "$D/MC_nopeakcut/per_sample" | wc -l | tr -d ' ')" = 77
echo "assembled $D: $(find "$D" -type f | wc -l | tr -d ' ') files"
