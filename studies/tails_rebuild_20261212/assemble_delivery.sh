#!/bin/bash
# Tails rebuild (12 Dec 2026): assemble the Mac delivery folder from the verified copies of the cluster outputs.
# COPIES only (cp -p, then cmp). Refuses an existing target. README.txt and SHA256SUMS.txt are added afterwards.
#   bash assemble_delivery.sh <copied cluster outputs: data_build/ mc_build/ post/> <bumpnet_out/> <TARGET>
set -euo pipefail
S=$1; BN=$2; D=$3
REPO=$(cd "$(dirname "$0")/../.." && pwd)
NAMES=$REPO/studies/nominal6_additions_20261127/build_20261129/per_sample_names_20261129.txt
TAG=tailskept2026-12-12
DATA=CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_${TAG}_data_bumpnet
MC=CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_${TAG}_mc.root
test ! -e "$D"
mkdir -p "$D/data" "$D/MC/per_sample" "$D/BumpNet"
c() { test ! -e "$2"; cp -p "$1" "$2"; cmp "$1" "$2"; }
c "$S/data_build/fullrun_bumpnet.root" "$D/data/${DATA}_uncropped.root"
c "$S/data_build/fullrun_bumpnet_cropped.root" "$D/data/${DATA}_cropped.root"
c "$S/mc_build/fullrun_summedSM_mc.root" "$D/MC/$MC"
c "$S/post/start_masses_tails.csv" "$D/MC/$MC.start_masses.csv"
n=0
while read -r rid name; do
  c "$S/mc_build/fullrun_record${rid}_mc.root" "$D/MC/per_sample/${name%_mc.root}_${TAG}_mc.root"
  n=$((n+1))
done < "$NAMES"
test "$n" = 77; test "$(ls "$D/MC/per_sample" | wc -l | tr -d ' ')" = 77
c "$S/data_build/fullrun_bumpnet_cropped.root" "$D/BumpNet/${DATA}_cropped.root"
for f in "$BN"/*.root "$BN"/*.csv; do c "$f" "$D/BumpNet/$(basename "$f")"; done
echo "assembled $D: $(find "$D" -type f | wc -l | tr -d ' ') files"
