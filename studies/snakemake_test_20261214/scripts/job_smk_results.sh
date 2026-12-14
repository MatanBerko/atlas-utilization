#!/bin/bash
#PBS -m n
# Snakemake test, RESULTS job (queue N, CPU only, minutes), after phases 1 and 2:
#   1. extra prediction (outside the workflow): the Snakemake-trained network on the two 14 Dec test sets (read-only),
#      so the indicative numbers can be compared with GPU_TIMING_20261214.md C6 on exactly the same histograms
#   2. check_results_smk.py: all comparisons with the 13-14 Dec script results -> results/check_results.json + loss plot
#   3. file counts per folder (Snakemake bookkeeping counted separately)
# Environment: smk_env.sh gpu (shared 'common' env, as the workflow's prediction step; prediction runs on the CPU).
set -u
T=/storage/agrp/berkom/bumpnet/work/snakemake_test_20261214; O=$T/ours; D=$T/run
BN=/storage/agrp/berkom/bumpnet/BumpNet-main; W14=/storage/agrp/berkom/bumpnet/work/cms_20261214
set +u; source $O/scripts/smk_env.sh gpu; set -u
mkdir -p $T/results
CK=$(ls -d $D/BumpNetModel_*/best_model.ckpt | head -1); XP=$T/extra_pred_on_20261214_testsets
echo "model: $CK"
if [ ! -d $XP ]; then
  /usr/bin/time -v -o $T/logs/extra_predict_time.txt python $BN/ml_scripts/predict.py --config $O/configs/cms_snakemake_1pct.yaml \
      --input_dirs $W14/testsets/percent_with_signal_1.0 $W14/testsets/percent_with_signal_0.0 \
      --output_dirs $XP/percent_with_signal_1.0 $XP/percent_with_signal_0.0 --checkpoint_path $CK > $T/logs/extra_predict.log 2>&1
  echo "extra prediction exit=$?"; grep -E "Elapsed" $T/logs/extra_predict_time.txt
fi
python $O/scripts/check_results_smk.py $D /storage/agrp/berkom/bumpnet/work/cms $W14 $XP $T/results/check_results.json
echo "===== files (entries = files + folders + links)"
for d in run run/smoothed run/functions run/generated run/merged run/BumpNetModel_* run/prediction_* run/prediction .snakemake logs env ours layout_test results extra_pred_on_20261214_testsets; do
  for x in $T/$d; do [ -e $x ] && echo "$(find $x | wc -l) entries, $(find $x -type f | wc -l) files, $(du -sb $x | cut -f1) bytes: ${x#$T/}"; done
done
echo "whole test folder: $(find $T | wc -l) entries, $(du -sb $T | cut -f1) bytes"
echo "files in /storage/agrp/berkom (lfs quota): $(lfs quota -u berkom /storage | tail -1 | awk '{print $6}')"
