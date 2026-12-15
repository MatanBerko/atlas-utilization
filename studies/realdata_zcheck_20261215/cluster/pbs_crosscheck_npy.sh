#!/bin/bash
# Real-data Z check 15 Dec 2026, JOB 2 -- cross-check v2: BumpNet's unmodified ml_scripts/predict.py (.npy input) on
# exactly the bin arrays predict_real.py used (run_5804367/predictions.npz, read only), in the environment the run used
# for its own test-set predictions (the run's smk_env.sh 'gpu' = conda 'common' + add-on; CPU only here). See crosscheck_npy.py.
# Writes only $W/crosscheck_<jobid> (new). Nothing to $HOME (smk_env.sh points HOME to node-local scratch).
#PBS -N zcheck_xchk
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=4:mem=16gb,walltime=01:00:00,io=25
set -eo pipefail
W=/storage/agrp/berkom/realdata_zcheck_20261215
BN=/storage/agrp/berkom/bumpnet
CKPT=$BN/work/full_20261214/run/BumpNetModel_152430741/best_model.ckpt
CFG=$BN/work/full_20261214/ours/configs/cms_full_20261214.yaml
OURS=$W/run_5804367/predictions.npz
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at start: $NF"
test "$NF" -lt 135900 || { echo "STOP: file count $NF too close to 136,000"; exit 3; }
O=$W/crosscheck_${PBS_JOBID%%.*}; test ! -e $O
cd $W/scripts && sha256sum -c SHA256SUMS_scripts_v2.txt
source $BN/work/full_20261214/ours/scripts/smk_env.sh gpu   # the run's job-3 environment; sets SMK_SCR (node-local), HOME there
export OMP_NUM_THREADS=4
S=$SMK_SCR/zx; mkdir -p $S
echo "python $(python --version 2>&1), torch $(python -c 'import torch; print(torch.__version__)')"
sha256sum "$OURS" "$(readlink -f $CKPT)" "$CFG" > $S/sha_before.txt
cp "$OURS" $S/ours.npz; cp -L "$CKPT" $S/best_model.ckpt; cp "$CFG" $S/run_config.yaml
python $W/scripts/crosscheck_npy.py export $S/ours.npz $S/x
python - $S <<'PY'
import sys, yaml
S = sys.argv[1]
run = yaml.safe_load(open(f'{S}/run_config.yaml'))
cfg = {'raw_cuts': run['raw_cuts'],
       'predict': {**run['predict'], 'checkpoint_path': f'{S}/best_model.ckpt', 'input_dirs': [], 'output_dirs': []}}
yaml.safe_dump(cfg, open(f'{S}/predict_config.yaml', 'w'), sort_keys=False)
PY
for k in data mc; do
  python $BN/BumpNet-main/ml_scripts/predict.py --config $S/predict_config.yaml \
    --input_dirs $S/x/$k --output_dirs $S/x/pred_$k --checkpoint_path $S/best_model.ckpt 2> >(grep -v -E "it/s|s/it" >&2)
done
mkdir $O
cp $S/predict_config.yaml $O/predictpy_config_used.yaml
python $W/scripts/crosscheck_npy.py compare $S/ours.npz $S/x $O/crosscheck_npy.json
sha256sum "$OURS" "$(readlink -f $CKPT)" "$CFG" > $S/sha_after.txt
cmp $S/sha_before.txt $S/sha_after.txt && echo "inputs unchanged (SHA-256)"
cp $S/sha_before.txt $O/input_sha256.txt
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at end: $NF"
echo "Job ${PBS_JOBID:-} finished OK at $(date)"
