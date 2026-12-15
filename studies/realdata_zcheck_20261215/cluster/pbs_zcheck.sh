#!/bin/bash
# Real-data Z check 15 Dec 2026 -- our trained BumpNet (run full_20261214, network 152430741, best_model.ckpt =
# epoch 498) on the no-cuts CMS data and summed MC of bumpnet_firstpositive/ (CPU, queue N).
#  1. predict_real.py (our wrapper; BumpNet's loader + model, unmodified) -> run_<jobid>/predictions.npz
#  2. BumpNet's own ml_scripts/predict.py, unmodified, on the same files into node-local scratch, and
#     crosscheck_predictpy.py (our wrapper vs predict.py, selected names only) -> run_<jobid>/crosscheck_predictpy.json
# Inputs are read only: copied to node-local scratch, SHA-256 before and after. BumpNet code read only.
# Writes only $W/run_<jobid> and $W/logs (W is new). Nothing to $HOME (bn_env.sh points HOME to node-local scratch).
#PBS -N zcheck_bn
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=4:mem=16gb,walltime=02:00:00,io=25
set -eo pipefail
W=/storage/agrp/berkom/realdata_zcheck_20261215
BN=/storage/agrp/berkom/bumpnet
RUN=$BN/work/full_20261214
SRC=/storage/agrp/berkom/cms_nocuts_20261215/bumpnet_firstpositive
DATA=$SRC/CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_nocuts-firstpositive2026-12-15_data_bumpnet_cropped.root
MC=$SRC/CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_nocuts-firstpositive2026-12-15_mc_bumpnet_cropped.root
CKPT=$RUN/run/BumpNetModel_152430741/best_model.ckpt
CFG=$RUN/ours/configs/cms_full_20261214.yaml
EXCL="mass_e0j0j1_cat_1ex_1mx_2jx_0bx_width_10.0 mass_e0m0_cat_1ex_2mx_0jx_1bx_width_10.0 mass_m1b0_cat_0ex_3mx_0jx_1bx_width_10.0 mass_m0m1j0b0_cat_0ex_2mx_1jx_1bx_width_10.0 mass_m0m1m2j0_cat_0ex_3mx_1jx_0bx_width_10.0"

NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at start: $NF"
test "$NF" -lt 135900 || { echo "STOP: file count $NF too close to 136,000"; exit 3; }
O=$W/run_${PBS_JOBID%%.*}; test ! -e $O
cd $W/scripts && sha256sum -c SHA256SUMS_scripts.txt
source $BN/ours/scripts/bn_env.sh          # sets BN_SCR (node-local) and removes it at exit
export MPLBACKEND=Agg OMP_NUM_THREADS=4
S=$BN_SCR/zc; mkdir -p $S/in $S/pp
sha256sum "$DATA" "$MC" "$(readlink -f $CKPT)" "$CFG" > $S/sha_before.txt
cp "$DATA" $S/in/data.root; cp "$MC" $S/in/mc.root; cp -L "$CKPT" $S/in/best_model.ckpt; cp "$CFG" $S/in/run_config.yaml
(cd $S/in && sha256sum data.root mc.root best_model.ckpt run_config.yaml) | awk '{print $1}' > $S/sha_copy.txt
awk '{print $1}' $S/sha_before.txt | cmp - $S/sha_copy.txt
mkdir $O
cp $S/sha_before.txt $O/input_sha256.txt

echo "== 1. predict_real.py"
python -u $W/scripts/predict_real.py --bumpnet $BN/BumpNet-main --config $S/in/run_config.yaml \
  --ckpt $S/in/best_model.ckpt --data $S/in/data.root --mc $S/in/mc.root --exclude $EXCL \
  --out $O/predictions.npz 2> >(grep -v "Loading histograms" >&2)

echo "== 2. BumpNet's predict.py (unmodified), node-local output"
python - $S <<'PY'
import sys, yaml
S = sys.argv[1]
run = yaml.safe_load(open(f'{S}/in/run_config.yaml'))
cfg = {'raw_cuts': run['raw_cuts'],
       'predict': {**run['predict'], 'checkpoint_path': f'{S}/in/best_model.ckpt', 'input_dirs': [], 'output_dirs': []}}
yaml.safe_dump(cfg, open(f'{S}/pp/predict_config.yaml', 'w'), sort_keys=False)
print(cfg['predict'])
PY
cp $S/pp/predict_config.yaml $O/predictpy_config_used.yaml
for k in data mc; do
  python -u $BN/BumpNet-main/ml_scripts/predict.py --config $S/pp/predict_config.yaml \
    --input_dirs $S/in/$k.root --output_dirs $S/pp/$k --checkpoint_path $S/in/best_model.ckpt 2> >(grep -v -E "Loading histograms|it/s|s/it" >&2)
done
python -u $W/scripts/crosscheck_predictpy.py $O/predictions.npz $S/pp/data $S/pp/mc $O/crosscheck_predictpy.json

sha256sum "$DATA" "$MC" "$(readlink -f $CKPT)" "$CFG" > $S/sha_after.txt
cmp $S/sha_before.txt $S/sha_after.txt && echo "inputs unchanged (SHA-256)"
(cd $O && sha256sum predictions.npz crosscheck_predictpy.json > sha256_outputs.txt)
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at end: $NF"
echo "Job ${PBS_JOBID:-} finished OK at $(date)"
