#!/bin/bash
# LQ injection into REAL CMS 2016 data, 16 Dec 2026 -- network 152430741 (run full_20261214, best_model.ckpt), CPU.
#  1. control_data.py : data alone (peak-off, Z-cut-on) + peak removal + crop == 13 Dec BumpNet data, bin for bin (STOP if not)
#  2. inject_data.py  : 7 LQ samples x {nominal, z5} x 100 Poisson signal draws added to the data; peak removal, crop,
#                       raw cuts on the sum; prediction (validated wrapper call, batched); compact scans
#  3. mc_scan.py      : compact scan of the stored 15 Dec MC-based pseudo-experiments (read only, no new prediction)
# Inputs read only: copied to node-local scratch, SHA-256 checked before and after. Writes only $W/run_<jobid> and $W/logs.
# Nothing to $HOME (bn_env.sh points HOME to node-local scratch). BumpNet's code is not modified (md5 recorded).
#PBS -N lq_inject_data
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=16:mem=64gb,walltime=12:00:00,io=25
#PBS -j oe
#PBS -o /storage/agrp/berkom/lq_injection_data_20261216/logs/
set -eo pipefail
W=/storage/agrp/berkom/lq_injection_data_20261216
BN=/storage/agrp/berkom/bumpnet
RUN=$BN/work/full_20261214
LQ=/storage/agrp/berkom/lq_injection_20261215
DATA=/storage/agrp/berkom/cms_nocuts_20261215/data_builds/zcut_on_peak_off/fullrun_bumpnet.root
DATA13=/storage/agrp/berkom/atlas-utilization/work/tails_rebuild_20261212/data_build/fullrun_bumpnet_cropped.root
SIG=$LQ/inputs/CMS_delivary_14_Dec/LQ_signals
CKPT=$RUN/run/BumpNetModel_152430741/best_model.ckpt
CFG=$RUN/ours/configs/cms_full_20261214.yaml
SCR_SET=$W/scripts_v2

NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at start: $NF"
test "$NF" -lt 135800 || { echo "STOP: file count $NF too close to 136,000"; exit 3; }
O=$W/run_${PBS_JOBID%%.*}; test ! -e $O
cd $SCR_SET && sha256sum -c SHA256SUMS_scripts.txt
source $BN/ours/scripts/bn_env.sh
export MPLBACKEND=Agg OMP_NUM_THREADS=16 MKL_NUM_THREADS=16
S=$BN_SCR/lqd; mkdir -p $S/in/sig
# expected SHA-256: data from cms_nocuts_20261215 evidence/sha256_outputs_data.txt; 13 Dec data and signals from the deliveries
cat > $S/expected.txt <<EOT
a0c9476faae3788e38728cfbee38886c6cd9cd4c4841945463ec7f74bca47f57  $DATA
372f325b6400eb8c3f4a1a7e8e8ccd7177b996296f80c39ce05da74f8ed2ec3a  $DATA13
0bf5fd5a2a1c433bb105dd378454872eee7b35cc065ab8f24b0bd80dba997a64  $SIG/CMS_2016GH_LQToBMu_M-1000_pair_signal_nopeakcut_normalised_2026-12-13.root
b2129a4910b64c7b4990801b5c74ef008fa4166fec283eb5ba95f8f1fd697ad4  $SIG/CMS_2016GH_LQToBMu_M-1300_pair_signal_nopeakcut_normalised_2026-12-13.root
7447d8bbe80d7937005cf582ace3c066798afa994b81c455e9235f825f261261  $SIG/CMS_2016GH_LQToBMu_M-1500_pair_signal_nopeakcut_normalised_2026-12-13.root
dbf5700a05070a5544165039d76afa2f422623e2839a178af966e63eb57ead0e  $SIG/CMS_2016GH_LQToBMu_M-1600_single_signal_nopeakcut_normalised_2026-12-13.root
5698bdd430808ca7103941eee69c40f99dfc0d42fd37d71249f522581165e4e3  $SIG/CMS_2016GH_LQToBMu_M-2000_single_signal_nopeakcut_normalised_2026-12-13.root
5366ebb9e9dca95bb8f667462e5f54c31cd2add2cd3756fdc6d03e39c2984f9e  $SIG/CMS_2016GH_LQToBMu_M-500_pair_signal_nopeakcut_normalised_2026-12-13.root
964be066994dd66357b4f1273594a597af0c2725757538309ac07aab62f59a7c  $SIG/CMS_2016GH_LQToBMu_M-700_pair_signal_nopeakcut_normalised_2026-12-13.root
EOT
sha256sum -c $S/expected.txt
ALL="$DATA $DATA13 $SIG/*.root $(readlink -f $CKPT) $CFG $LQ/work/build_job/inputs.npz $LQ/work/build_job/pe_index.npz $LQ/work/pred/pred_z.npy"
sha256sum $ALL > $S/sha_before.txt
cp $DATA $S/in/data_peakoff.root; cp $DATA13 $S/in/data13_cropped.root; cp $SIG/*.root $S/in/sig/
cp -L $CKPT $S/in/best_model.ckpt; cp $CFG $S/in/run_config.yaml
mkdir -p $S/mc/build_job $S/mc/pred
cp $LQ/work/build_job/inputs.npz $LQ/work/build_job/pe_index.npz $S/mc/build_job/; cp $LQ/work/pred/pred_z.npy $S/mc/pred/
(cd $S/in && sha256sum data_peakoff.root data13_cropped.root) | awk '{print $1}' > $S/c1.txt
head -2 $S/sha_before.txt | awk '{print $1}' | cmp - $S/c1.txt
(cd $BN/BumpNet-main && md5sum ml_scripts/predict.py ml_scripts/dataset.py ml_scripts/models/Znet3.py utilities/data_loading.py) > $S/bumpnet_md5.txt
mkdir $O
cp $S/sha_before.txt $O/input_sha256_before.txt; cp $S/bumpnet_md5.txt $O/
cp -r $SCR_SET $S/code; cd $S/code
export BUMPNET_CODE=$BN/BumpNet-main

echo "== 1 control"
python -u control_data.py $S/in/data_peakoff.root $S/in/data13_cropped.root $O/control_data.json || { echo "STOP: control failed"; exit 4; }
echo "== 2 inject_data"
python -u inject_data.py --bumpnet $BN/BumpNet-main --config $S/in/run_config.yaml --ckpt $S/in/best_model.ckpt \
  --data $S/in/data_peakoff.root --data13 $S/in/data13_cropped.root --sigdir $S/in/sig --out $O --npe 100 \
  2> >(grep -v "Loading histograms" >&2)
echo "== 3 mc_scan"
python -u mc_scan.py $S/mc $O/mc_scan_20261215.npz

sha256sum $ALL > $S/sha_after.txt
cmp $S/sha_before.txt $S/sha_after.txt && echo "inputs unchanged (SHA-256)"
cp $S/sha_after.txt $O/input_sha256_after.txt
(cd $BN/BumpNet-main && md5sum ml_scripts/predict.py ml_scripts/dataset.py ml_scripts/models/Znet3.py utilities/data_loading.py) | cmp - $S/bumpnet_md5.txt && echo "BumpNet code unchanged (md5)"
(cd $O && sha256sum *.npz *.json > sha256_outputs.txt)
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at end: $NF"
echo "Job ${PBS_JOBID:-} finished OK at $(date)"
