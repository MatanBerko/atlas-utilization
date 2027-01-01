#!/bin/bash
#PBS -N bn_perf_extra
#PBS -q N
#PBS -m n
#PBS -l select=1:ncpus=16:mem=100gb
#PBS -l io=25
#PBS -l walltime=01:00:00
#PBS -j oe
# Added after the rehearsal: MC network on the new DATA set with signal (prediction only, no training), then extra_checks.py
set -u; source /storage/agrp/berkom/bumpnet/work/performance_20270101/ours/scripts/common.sh
PERF_W=${TMPDIR:?}/perf_x; mkdir -p $PERF_W; trap 'rm -rf "$PERF_W"' EXIT; export OMP_NUM_THREADS=12 MKL_NUM_THREADS=12; common_env; cd $PERF_W
python $PERF_BN/ml_scripts/predict.py --config $(cfg_of mc) --input_dirs $PERF_OUT/sets/data_sig --output_dirs $PERF_W/cross --checkpoint_path $(run_of mc)/BumpNetModel_152430741/best_model.ckpt > $PERF_W/p.txt 2>&1 || { tail $PERF_W/p.txt; exit 1; }
OMP_NUM_THREADS=1 python -I $PERF_BASE/ours/scripts/extra_checks.py --sets $PERF_OUT --data $(run_of data) --mc $(run_of mc) --cross $PERF_W/cross --out $PERF_OUT/results
rc=$?; echo "exit $rc; files after: $(nf); end $(date '+%F %T')"; exit $rc
