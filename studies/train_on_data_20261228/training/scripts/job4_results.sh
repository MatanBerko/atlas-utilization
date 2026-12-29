#!/bin/bash
#PBS -m n
# JOB 4 (queue N, CPU, afterok on the training job): everything after the training.
#   A. evaluate_bumpnet.py on the four test sets, first 10% and first 20% of the bins excluded, for the new network and,
#      read-only and with the same script, for the 14 Dec network on its own test sets; training curve
#   B. BumpNet's own standard performance plots (standard_performance.sh)
#   C. the data scan: first the 26 Dec predictions are reproduced with the 14 Dec network and the 26 Dec script; only then
#      the new network runs on the same histograms; then compare_networks.py (definitions: README.md)
# Writes only one new folder. Any failure gives a non-zero exit code; the other parts still run.
# The rehearsal runs this same script with RUN_DIR, OUT_DIR and LABEL set.
set -u
T=/storage/agrp/berkom/bumpnet/work/data_training_20261229; O=$T/ours; B=/storage/agrp/berkom/bumpnet
JID=${PBS_JOBID:-local}; JID=${JID%%.*}
export RUN_DIR=${RUN_DIR:-$T/run}; OUT=${OUT_DIR:-$T/results/final_$JID}; LABEL=${LABEL:-trained on smoothed CMS 2016 data}
F=$B/work/full_20261214; S=152430741; REF=/storage/agrp/berkom/realdata_delivery_20261226/run_5929435/data_only_predictions.npz
echo "job 4 start $(date '+%F %T') host $(hostname) job $JID"
source $O/scripts/guard.sh 135000
test ! -e $OUT || { echo "STOP: $OUT exists"; exit 5; }
mkdir -p $OUT; bad=0
clean() { env -i TMPDIR=${TMPDIR:-/tmp} PATH=/usr/bin:/bin HOME=/nonexistent PBS_JOBID=${JID}_$1 O=$O OUT=$OUT RUN_DIR=$RUN_DIR LABEL="$LABEL" F=$F S=$S B=$B REF=$REF GD=$GD bash --noprofile --norc -c "$2"; }

echo "===== A. evaluation $(date +%T)"
clean eval '
export MPLCONFIGDIR=$TMPDIR/mpl_eval PYTHONDONTWRITEBYTECODE=1; mkdir -p $MPLCONFIGDIR
source /usr/wipp/conda/24.5.0u/etc/profile.d/conda.sh; conda activate common
ev() {   # ev <run folder> <cut> <output name> <label>
  P=$1; N=$P/prediction_$S/test; a=""
  for s in trainshapes heldout; do for p in 1.0 0.0; do
    k=$([ $p = 1.0 ] && echo sig || echo bkg); v=$([ $p = 1.0 ] && echo sig || echo nosig); h=$([ $s = trainshapes ] && echo train || echo heldout)
    a="$a --set ${s}_$k:$P/merged/test/$s/percent_with_signal_$p:$N/$s/percent_with_signal_$p:$k:$h:$P/provenance/test_${s}_$v.npz"
  done; done
  python $O/scripts/evaluate_bumpnet.py --excl $2 --out $OUT/evaluation/$3 --label "$4, first $2 of bins excluded" $a > $TMPDIR/$3.log 2>&1
}
rc=0; pids=""
ev $RUN_DIR 0.1 new_cut10 "$LABEL" & pids="$pids $!"
ev $RUN_DIR 0.2 new_cut20 "$LABEL" & pids="$pids $!"
ev $F/run 0.1 old_cut10 "trained on smoothed MC (14 Dec)" & pids="$pids $!"
ev $F/run 0.2 old_cut20 "trained on smoothed MC (14 Dec)" & pids="$pids $!"
for p in $pids; do wait $p || rc=1; done
for x in new_cut10 new_cut20 old_cut10 old_cut20; do echo "--- $x"; grep -v -i -e "numpy version" -e "from scipy" $TMPDIR/$x.log; done
python $O/scripts/plot_training_curve.py --csv $RUN_DIR/BumpNetModel_$S/BumpNet/version_0/metrics.csv --out $OUT/training || rc=1
exit $rc' || { bad=1; echo "PART A FAILED"; }
# the 14 Dec evaluation (cut 10%) must come out exactly as published on 15 Dec
if cmp <(tail -n +2 $OUT/evaluation/old_cut10/evaluation.txt) <(tail -n +2 $F/eval_20261215/evaluate/evaluation.txt); then
  echo "14 Dec network: the evaluation of 15 Dec is reproduced exactly"; else bad=1; echo "FAILED: 15 Dec evaluation not reproduced"; fi

echo "===== B. BumpNet's standard plots $(date +%T)"
OUT_DIR=$OUT bash $O/scripts/standard_performance.sh > $OUT/standard_performance.log 2>&1 || { bad=1; echo "PART B FAILED"; }
grep -A12 "summary of exit codes" $OUT/standard_performance.log

echo "===== C. data scan $(date +%T)"
clean scan '
set -eo pipefail; umask 022
source $B/ours/scripts/bn_env.sh
export MPLBACKEND=Agg OMP_NUM_THREADS=4
CFG=$F/ours/configs/cms_full_20261214.yaml; I=$BN_SCR/in; mkdir -p $I $OUT/scan $OUT/comparison
cp $GD $I/data.root; cp -L $F/run/BumpNetModel_$S/best_model.ckpt $I/old.ckpt; cp -L $RUN_DIR/BumpNetModel_$S/best_model.ckpt $I/new.ckpt
echo "35bf0175a38d78941a5752509a4c75a91067c9ec0a63ab4ceb457cd4c7d1e5b2  $I/old.ckpt" | sha256sum -c -
sha256sum $I/new.ckpt
scan() { python $O/scripts/predict_data_only.py --bumpnet $B/BumpNet-main --config $CFG --ckpt $I/$1.ckpt --data $I/data.root --out $OUT/scan/$1.npz --failed $I/failed_$1.csv 2> >(grep -v "Loading histograms" >&2); }
scan old
python $O/scripts/compare_networks.py reproduce $REF $OUT/scan/old.npz
scan new
python $O/scripts/compare_networks.py compare $REF $OUT/scan/new.npz $O/lists/train_pool_names.txt $O/lists/heldout_names.txt $OUT/comparison
' || { bad=1; echo "PART C FAILED"; }

(cd $OUT && find . -type f ! -name SHA256SUMS.txt -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS.txt)
echo "files now: $(nf)"; echo "job 4 end $(date '+%F %T'), $([ $bad = 0 ] && echo 'ALL PARTS OK' || echo 'SOMETHING FAILED')"
exit $bad
