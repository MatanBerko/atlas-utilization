#!/bin/bash
#PBS -m n
# Mini-example CPU steps: smooth, function, generate (train / val / test with signal / test without signal)
source /storage/agrp/berkom/bumpnet/ours/scripts/bn_env.sh
C=/storage/agrp/berkom/bumpnet/ours/configs/ci_ours.yaml
W=/storage/agrp/berkom/bumpnet/work/ci
cd /storage/agrp/berkom/bumpnet/BumpNet-main
t0=$(date +%s)
step() { local s=$(date +%s); echo "=== $1"; shift; "$@" > "$W/log_${STEP}.txt" 2>&1; local rc=$?; echo "    exit=$rc  wall=$(( $(date +%s)-s ))s"; tail -3 "$W/log_${STEP}.txt"; }
mkdir -p $W
STEP=smooth   step smooth   python sample_generation/smooth.py   --config $C
STEP=function step function python sample_generation/function.py --config $C
for d in "train 1.0" "val 1.0" "test 1.0" "test 0.0"; do set -- $d
  STEP=gen_$1_$2 step "generate $1 $2" python sample_generation/generate.py --config $C \
       --input_paths $W/function_bkg --output_dir $W/generated/$1/percent_with_signal_$2 --percent_with_signal $2
done
echo "total wall $(( $(date +%s)-t0 ))s"
