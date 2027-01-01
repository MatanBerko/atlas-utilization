#!/bin/bash
#PBS -N bn_perf_res
#PBS -q N
#PBS -m n
#PBS -l select=1:ncpus=12:mem=160gb
#PBS -l io=25
#PBS -l walltime=02:00:00
#PBS -j oe
# After the 4 sets: BumpNet's standard plots for both networks, and our numbers and checks (analyse.py). The three parts run side by side.
set -u; source /storage/agrp/berkom/bumpnet/work/performance_20270101/ours/scripts/common.sh
PERF_W=${TMPDIR:?}/perf_res; mkdir -p $PERF_W; trap 'rm -rf "$PERF_W"' EXIT; mkdir -p $PERF_OUT/results
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1; common_env; cd $PERF_W
std() {  # BumpNet's own steps, as in training/scripts/standard_performance.sh
  local k=$1 R=$(run_of $1) D=$PERF_W/$1; mkdir -p $D
  python - $(cfg_of $k) $PERF_BN/configs/analysis.yaml $D/config.yaml <<'PY' || return 1
import sys, yaml
c, b = (yaml.safe_load(open(x)) for x in sys.argv[1:3])
for s in ('plot', 'validateMergingBN'):
    assert s not in c; c[s] = b[s]
c['plot']['atlas_label'] = None; assert c['evaluation_edge'] == [0.2, 1.0] and 'edge' not in c['plot']      # first 20% of bins left out; no ATLAS stamp on CMS plots
yaml.safe_dump(c, open(sys.argv[3], 'w'), sort_keys=False)
PY
  for s in sig nosig; do python $PERF_BN/ml_scripts/mergeBNoutput.py --config $D/config.yaml --output_dir $D/p_$s --input_dirs $PERF_OUT/predictions/${k}_$s || return 1; done
  python $PERF_BN/plotting/validate_merging_BN.py --config $D/config.yaml --output_dir $D/validateMerging/ --predictions_S $PERF_OUT/predictions/${k}_sig --predictions_merge_S $D/p_sig \
    --predictions_B $PERF_OUT/predictions/${k}_nosig --predictions_merge_B $D/p_nosig --input_dir_S $PERF_OUT/sets/${k}_sig --input_dir_B $PERF_OUT/sets/${k}_nosig || return 1
  python $PERF_BN/plotting/plot.py --config $D/config.yaml --bkg_input_dir $PERF_OUT/sets/${k}_nosig --bkg_prediction_dir $D/p_nosig --sig_input_dir $PERF_OUT/sets/${k}_sig --sig_prediction_dir $D/p_sig --output_dir $D/plots || return 1
  tar czf $PERF_OUT/results/standard_plots_$k.tar.gz -C $D plots validateMerging config.yaml
}
std data > $PERF_W/data.txt 2>&1 & a=$!; std mc > $PERF_W/mc.txt 2>&1 & b=$!
python -I $PERF_BASE/ours/scripts/analyse.py --sets $PERF_OUT --data $(run_of data) --mc $(run_of mc) --out $PERF_OUT/results > $PERF_W/an.txt 2>&1 & c=$!
wait $a; ra=$?; wait $b; rb=$?; wait $c; rc=$?
for x in data mc an; do echo "===== $x"; quiet < $PERF_W/$x.txt | tail -250; done
echo "exit codes: standard plots data $ra, mc $rb, analysis $rc; files after: $(nf); end $(date '+%F %T')"; [ $ra$rb$rc = 000 ]
