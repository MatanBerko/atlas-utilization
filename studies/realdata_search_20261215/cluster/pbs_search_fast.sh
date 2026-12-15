#!/bin/bash
# Real-data BumpNet search 15 Dec 2026 -- network 152430741 (run full_20261214, best_model.ckpt = epoch 498) on the
# STANDARD 13 Dec BumpNet histograms (cropped data + cropped summed MC; peak removal and Z cut ON). CPU, queue N.
#  search_predict.py: common-start windows (Matan, 15 Dec), BumpNet raw cuts; (a) data, (b) MC as is, (c) 100 Poisson
#  B-only pseudo-experiments -> run_<jobid>/search_predictions.npz. The network call is that of the validated wrapper
#  predict_real.py; windows of unmoved-start histograms are asserted equal to BumpNet's load_ATLAS(cuts).
#  FAST version (scripts_v3): pseudo-experiments batched per histogram; submitted in parallel to 5804893 as insurance.
#  (First attempt 5804890 used scripts/ with the data's own window and failed: the MC starts later in 111 histograms.)
# Inputs read only: copied to node-local scratch, SHA-256 checked against the delivery's SHA256SUMS before and after.
# Writes only $W/run_<jobid> and $W/logs (W is new). Nothing to $HOME (bn_env.sh points HOME to node-local scratch).
#PBS -N rdsearch_fast
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=4:mem=16gb,walltime=12:00:00,io=25
set -eo pipefail
W=/storage/agrp/berkom/realdata_search_20261215
BN=/storage/agrp/berkom/bumpnet
RUN=$BN/work/full_20261214
DATA=/storage/agrp/berkom/atlas-utilization/work/tails_rebuild_20261212/data_build/fullrun_bumpnet_cropped.root
MC=$BN/input/CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_tailskept2026-12-12_mc_bumpnet_cropped.root
SHA_DATA=372f325b6400eb8c3f4a1a7e8e8ccd7177b996296f80c39ce05da74f8ed2ec3a   # delivery CMS_delivary_13_Dec SHA256SUMS.txt
SHA_MC=d6839fbe9aece00afb2c21fd15f8e797c6ccb4ce25fdba7d47be7c88746846d7
CKPT=$RUN/run/BumpNetModel_152430741/best_model.ckpt
CFG=$RUN/ours/configs/cms_full_20261214.yaml

NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at start: $NF"
test "$NF" -lt 135900 || { echo "STOP: file count $NF too close to 136,000"; exit 3; }
O=$W/run_${PBS_JOBID%%.*}; test ! -e $O
cd $W/scripts_v3 && sha256sum -c SHA256SUMS_scripts.txt
source $BN/ours/scripts/bn_env.sh          # sets BN_SCR (node-local) and removes it at exit
export MPLBACKEND=Agg OMP_NUM_THREADS=4
S=$BN_SCR/rs; mkdir -p $S/in
echo "$SHA_DATA  $DATA" > $S/expected.txt; echo "$SHA_MC  $MC" >> $S/expected.txt
sha256sum -c $S/expected.txt
sha256sum "$DATA" "$MC" "$(readlink -f $CKPT)" "$CFG" > $S/sha_before.txt
cp "$DATA" $S/in/data.root; cp "$MC" $S/in/mc.root; cp -L "$CKPT" $S/in/best_model.ckpt; cp "$CFG" $S/in/run_config.yaml
(cd $S/in && sha256sum data.root mc.root best_model.ckpt run_config.yaml) | awk '{print $1}' > $S/sha_copy.txt
awk '{print $1}' $S/sha_before.txt | cmp - $S/sha_copy.txt
(cd $BN/BumpNet-main && md5sum ml_scripts/predict.py ml_scripts/dataset.py ml_scripts/models/Znet3.py utilities/data_loading.py) > $S/bumpnet_md5.txt
mkdir $O
cp $S/sha_before.txt $O/input_sha256.txt; cp $S/bumpnet_md5.txt $O/

echo "== search_predict.py"
python -u $W/scripts_v3/search_predict_fast.py --bumpnet $BN/BumpNet-main --config $S/in/run_config.yaml \
  --ckpt $S/in/best_model.ckpt --data $S/in/data.root --mc $S/in/mc.root --npe 100 \
  --out $O/search_predictions.npz 2> >(grep -v "Loading histograms" >&2)

sha256sum "$DATA" "$MC" "$(readlink -f $CKPT)" "$CFG" > $S/sha_after.txt
cmp $S/sha_before.txt $S/sha_after.txt && echo "inputs unchanged (SHA-256)"
(cd $O && sha256sum search_predictions.npz > sha256_outputs.txt)
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at end: $NF"
echo "Job ${PBS_JOBID:-} finished OK at $(date)"
