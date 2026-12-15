#!/bin/bash
#PBS -N lq_injection
#PBS -q N
#PBS -m n
#PBS -l select=1:ncpus=16:mem=64gb
#PBS -l io=25
#PBS -l walltime=06:00:00
#PBS -j oe
#PBS -o /storage/agrp/berkom/lq_injection_20261215/logs/
# LQ injection test (15 Dec 2026) with the full-run network 152430741 (best_model.ckpt), CPU only.
#  1. build_inputs.py   : S+B processing, true Z, 5-sigma scale, seeded pseudo-experiments (-> work/build_job)
#                         + determinism check against the login-node test build (work/build)
#  2. check_pred_path.py: our predict.py call reproduces the stored full-run predictions (3,000 held-out histograms)
#  3. BumpNet predict.py (unchanged) on all pseudo-experiments, same call as the workflow's predict rules
#  4. zlr_reference.py  : BumpNet's own Z_LR (Workspace.z_scan) on expected S+B and top-10 pseudo-experiments
#  5. analyze_injection.py: numbers and figures -> results/
# Reads the full run and BumpNet read-only; writes only below /storage/agrp/berkom/lq_injection_20261215; nothing in $HOME.
R=/storage/agrp/berkom/lq_injection_20261215
W=/storage/agrp/berkom/bumpnet/work/full_20261214
FILE_LIMIT=135500
nfiles=$(lfs quota -u berkom /storage | awk 'NR==3{print $6}')
echo "$(date) host $(hostname) job ${PBS_JOBID:-none}; files in /storage for berkom: $nfiles (limit for this job $FILE_LIMIT)"
[ -n "$nfiles" ] && [ "$nfiles" -lt "$FILE_LIMIT" ] || { echo "STOP: file count too high or unknown"; exit 1; }
SCR=${TMPDIR:-/tmp}/lq_${PBS_JOBID:-$$}; mkdir -p $SCR/home
exec env -i HOME=$SCR/home PATH=/usr/bin:/bin R=$R W=$W SCR=$SCR NCPUS=${NCPUS:-16} bash --noprofile --norc -c '
export MPLCONFIGDIR=$SCR/mpl TORCH_HOME=$SCR/torch XDG_CACHE_HOME=$SCR/cache PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export OMP_NUM_THREADS=$NCPUS MKL_NUM_THREADS=$NCPUS
source /usr/wipp/conda/24.5.0u/etc/profile.d/conda.sh; conda activate common
export BUMPNET_CODE=/storage/agrp/berkom/bumpnet/BumpNet-main
BN=$BUMPNET_CODE; CFG=$W/ours/configs/cms_full_20261214.yaml; CKPT=$W/run/BumpNetModel_152430741/best_model.ckpt
S=$R/scripts; J=$R/work; set -o pipefail
f() { grep -v -i -e "numpy version" -e "from scipy" -e "import scipy$"; }
step() { echo; echo "===== $(date +%T) $*"; }
cd $S
step 1 build; python build_inputs.py --inputs $R/inputs --lists $W/ours/lists --work $J/build_job 2>&1 | f || exit 11
for x in inputs.npz pe_index.npz pe_input/bin_content.npy hist_table.csv; do
  a=$(sha256sum < $J/build/$x); b=$(sha256sum < $J/build_job/$x); [ "$a" = "$b" ] && echo "determinism $x: identical" || echo "determinism $x: DIFFERENT"; done
step 2 prediction-path check
python check_pred_path.py prepare --dir $J/check_pred 2>&1 | f || exit 12
python $BN/ml_scripts/predict.py --config $CFG --input_dirs $J/check_pred/input --output_dirs $J/check_pred/pred --checkpoint_path $CKPT 2>&1 | grep -v "it/s\]" | f | tail -4
python check_pred_path.py compare --dir $J/check_pred 2>&1 | f || exit 13
step 3 predict all pseudo-experiments
/usr/bin/time -v -o $J/time_predict.txt python $BN/ml_scripts/predict.py --config $CFG --input_dirs $J/build_job/pe_input --output_dirs $J/pred --checkpoint_path $CKPT 2>&1 | grep -v "it/s\]" | f | tail -5 || exit 14
grep -E "Elapsed|Maximum resident" $J/time_predict.txt
step 4 Z_LR reference; python zlr_reference.py --build $J/build_job --out $J/zlr --ncpu $NCPUS 2>&1 | f || exit 15
step 5 analysis; python analyze_injection.py --build $J/build_job --pred $J/pred --zlr $J/zlr --out $R/results 2>&1 | f || exit 16
rm -rf $SCR; step done'
