#!/bin/bash
# Rehearsal only: the small 14 Dec network stands in for the new one: its checkpoint and its predictions on the four
# small test sets are put where job 3 would leave them. Args: <mini dir> <checkpoint> <BumpNet dir>
set -e
M=$1; CKPT=$2; BN=$3; S=152430741; F=/storage/agrp/berkom/bumpnet/work/full_20261214/run
export MPLCONFIGDIR=$HOME/.mpl PYTHONDONTWRITEBYTECODE=1
source /usr/wipp/conda/24.5.0u/etc/profile.d/conda.sh; conda activate common
mkdir -p $M/run/BumpNetModel_$S/BumpNet/version_0; cp -L $CKPT $M/run/BumpNetModel_$S/best_model.ckpt
cp $F/BumpNetModel_$S/BumpNet/version_0/metrics.csv $M/run/BumpNetModel_$S/BumpNet/version_0/
IN=""; OUT=""
for s in trainshapes heldout; do for p in 1.0 0.0; do
  IN="$IN $M/run/merged/test/$s/percent_with_signal_$p"; OUT="$OUT $M/run/prediction_$S/test/$s/percent_with_signal_$p"
done; done
cd $BN/ml_scripts && python predict.py --config $M/mini.yaml --input_dirs $IN --output_dirs $OUT --checkpoint_path $M/run/BumpNetModel_$S/best_model.ckpt 2>&1 | grep -v "it/s\]" | tail -5
