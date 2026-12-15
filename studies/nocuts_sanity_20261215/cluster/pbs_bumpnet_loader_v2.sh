#!/bin/bash
# Nocuts sanity 15 Dec 2026, JOB 5 (v2: first-positive folder) -- BumpNet's own loader (load_ATLAS, apply_histogram_cuts) on the nocuts BumpNet
# files, and on the 13 Dec BumpNet files for comparison. BumpNet environment of the 13 Dec training test
# (LCG_110_cuda + our 1-file add-on unpacked into node-local scratch: bumpnet/ours/scripts/bn_env.sh, read only).
# BumpNet code read only (bumpnet/BumpNet-main). Writes only $W/checks_bumpnet_loader (new). Not $HOME.
#PBS -N nocuts_bnload2
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=1:mem=16gb,walltime=02:00:00,io=25
set -eo pipefail
W=/storage/agrp/berkom/cms_nocuts_20261215; BN=/storage/agrp/berkom/bumpnet
T=/storage/agrp/berkom/atlas-utilization/work/tails_rebuild_20261212
test ! -e $W/checks_bumpnet_loader
cd $W/scripts && sha256sum -c SHA256SUMS_scripts_v3.txt
source $BN/ours/scripts/bn_env.sh
export MPLBACKEND=Agg
mkdir $W/checks_bumpnet_loader
TAG=nocuts2026-12-15
python -u $W/scripts/bumpnet_loader_check.py $BN/BumpNet-main $W/checks_bumpnet_loader/bumpnet_loader.json \
  "nocuts_firstpositive_data=data:$(ls $W/bumpnet_firstpositive/*_nocuts-firstpositive2026-12-15_data_bumpnet_cropped.root)" \
  "nocuts_firstpositive_mc=mc:$(ls $W/bumpnet_firstpositive/*_nocuts-firstpositive2026-12-15_mc_bumpnet_cropped.root)" \
  "nocuts_firstnonzero_data=data:$(ls $W/bumpnet/*_${TAG}_data_bumpnet_cropped.root)" \
  "nocuts_firstnonzero_mc=mc:$(ls $W/bumpnet/*_${TAG}_mc_bumpnet_cropped.root)" \
  "dec13_data=data:$T/data_build/fullrun_bumpnet_cropped.root" \
  "dec13_mc=mc:$BN/input/CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_tailskept2026-12-12_mc_bumpnet_cropped.root" \
  2> >(grep -v "Loading histograms" >&2)
echo "Job ${PBS_JOBID:-} finished at $(date)"
