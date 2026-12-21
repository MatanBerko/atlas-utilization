#!/bin/bash
# Ariel bb+ll, 21 Dec 2026: BumpNet (network 152430741, run full_20261214, best_model.ckpt) on the 8 lepton+b-jet
# histograms, data only and data + one LQ pseudo-experiment (M-500, M-700), CPU. Inputs copied to node-local disk,
# SHA-256 checked before/after; BumpNet code md5 recorded and re-checked. Writes only $W/bumpnet_out.
#PBS -N bbll_bumpnet
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=4:mem=8gb,walltime=01:00:00,io=25
#PBS -j oe
#PBS -o /storage/agrp/berkom/ariel_bbll_20261221/logs/bumpnet/
set -eo pipefail
W=/storage/agrp/berkom/ariel_bbll_20261221
BN=/storage/agrp/berkom/bumpnet
RUN=$BN/work/full_20261214
CKPT=$RUN/run/BumpNetModel_152430741/best_model.ckpt
CFG=$RUN/ours/configs/cms_full_20261214.yaml
DATA13=/storage/agrp/berkom/atlas-utilization/work/tails_rebuild_20261212/data_build/fullrun_bumpnet_cropped.root
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at start: $NF"; test "$NF" -lt 135000
test ! -e $W/bumpnet_out
cd $W/scripts && sha256sum -c SHA256SUMS_bumpnet.txt
source $BN/ours/scripts/bn_env.sh
export MPLBACKEND=Agg OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1
S=$BN_SCR/bbll; mkdir -p $S/in
echo "372f325b6400eb8c3f4a1a7e8e8ccd7177b996296f80c39ce05da74f8ed2ec3a  $DATA13" | sha256sum -c
ALL="$DATA13 $(readlink -f $CKPT) $CFG $W/bumpnet_in/bumpnet_inputs.npz"
sha256sum $ALL > $S/sha_before.txt
cp $DATA13 $S/in/data13.root; cp -L $CKPT $S/in/best_model.ckpt; cp $CFG $S/in/run.yaml; cp $W/bumpnet_in/bumpnet_inputs.npz $S/in/
(cd $BN/BumpNet-main && md5sum ml_scripts/predict.py ml_scripts/dataset.py ml_scripts/models/Znet3.py utilities/data_loading.py) > $S/md5.txt
cp $W/scripts/bumpnet_bbll.py $S/
python -u $S/bumpnet_bbll.py --bumpnet $BN/BumpNet-main --config $S/in/run.yaml --ckpt $S/in/best_model.ckpt \
    --data13 $S/in/data13.root --inputs $S/in/bumpnet_inputs.npz --out $S/bumpnet_outputs.npz 2> >(grep -v "Loading histograms" >&2)
sha256sum $ALL | cmp - $S/sha_before.txt && echo "inputs unchanged (SHA-256)"
(cd $BN/BumpNet-main && md5sum ml_scripts/predict.py ml_scripts/dataset.py ml_scripts/models/Znet3.py utilities/data_loading.py) | cmp - $S/md5.txt && echo "BumpNet code unchanged (md5)"
mkdir $W/bumpnet_out; cp $S/bumpnet_outputs.npz $S/bumpnet_outputs.json $S/sha_before.txt $S/md5.txt $W/bumpnet_out/
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at end: $NF"
echo "Job ${PBS_JOBID:-} finished OK at $(date)"
