#!/bin/bash
# Part of job_rehearsal_mini.sh, run in a CLEAN environment (env -i): prediction of the 4 rehearsal test sets with the
# 14 Dec small network on the CPU in the shared 'common' env (as BumpNet's predict.py runs in our GPU jobs), then
# evaluate_bumpnet.py with the provenance files. Args: <mini dir> <results dir> <checkpoint> <ours dir> <BumpNet dir>
M=$1; R=$2; CKPT=$3; O=$4; BN=$5
export MPLCONFIGDIR=$HOME/.mpl PYTHONDONTWRITEBYTECODE=1
source /usr/wipp/conda/24.5.0u/etc/profile.d/conda.sh; conda activate common
IN=""; OUT=""; SETS=""
for s in trainshapes heldout; do for p in 1.0 0.0; do
   k=$([ $p = 1.0 ] && echo sig || echo bkg); sh=$([ $s = trainshapes ] && echo train || echo heldout)
   pv=$M/run/provenance/test_${s}_$([ $p = 1.0 ] && echo sig || echo nosig).npz
   IN="$IN $M/run/merged/test/$s/percent_with_signal_$p"; OUT="$OUT $M/pred/$s/percent_with_signal_$p"
   SETS="$SETS --set ${s}_$k:$M/run/merged/test/$s/percent_with_signal_$p:$M/pred/$s/percent_with_signal_$p:$k:$sh:$pv"
done; done
cd $BN/ml_scripts && python predict.py --config $M/mini.yaml --input_dirs $IN --output_dirs $OUT --checkpoint_path $CKPT 2>&1 | grep -v "it/s\]" | tail -5
python $O/scripts/evaluate_bumpnet.py $SETS --out $R/eval \
  --label "REHEARSAL ONLY: 14 Dec small network on 2%-size rehearsal test sets (Z 1-10, combinations); not a performance result" 2>&1 | grep -v -i "numpy version\|from scipy"
