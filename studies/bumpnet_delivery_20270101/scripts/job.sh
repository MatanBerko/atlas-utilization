#!/bin/bash
#PBS -N bn_deliv
#PBS -q N
#PBS -m n
#PBS -l select=1:ncpus=16:mem=48gb
#PBS -l io=25
#PBS -l walltime=02:00:00
#PBS -j oe
# CPU only. Data with the DATA network, pseudo-experiments with the MC network, then Z_LR. Works in node-local scratch; writes only results/.
set -u; umask 022
DLV_W0=/storage/agrp/berkom/bumpnet/work; DLV_BN=/storage/agrp/berkom/bumpnet/BumpNet-main; DLV=$DLV_W0/delivery_20270101; DLV_S=$DLV/ours/scripts
DLV_D=$DLV_W0/data_training_20261229; DLV_M=$DLV_W0/full_20261214; CPU=${NCPUS:-16}
DATA=/storage/agrp/berkom/atlas-utilization/work/tails_rebuild_20261212/data_build/fullrun_bumpnet_cropped.root
nf() { lfs quota -u berkom /storage | tail -1 | awk '{print $6}'; }
n=$(nf); echo "start $(date '+%F %T') host $(hostname) job ${PBS_JOBID:-none}; files before: $n"
[ -n "$n" ] && [ "$n" -le 135800 ] || { echo "STOP: file count"; exit 3; }
(cd $DLV/ours && sha256sum --quiet -c SHA256SUMS.txt) || { echo "STOP: not the committed scripts"; exit 4; }
code() { (cd $DLV_BN && find . -name '*.py' -type f | LC_ALL=C sort | xargs md5sum | md5sum | cut -c1-32); }
[ "$(code)" = d9ba0ed5afa7129e1eba201c57cfcf07 ] || { echo "STOP: BumpNet's code changed"; exit 6; }
cat > ${TMPDIR:?}/sums <<X
7ec0ab537b2c249153b52eae279e15553ef6a6f23cf1996fe83772a2bab201f2  $DLV_D/run/BumpNetModel_152430741/best_model.ckpt
35bf0175a38d78941a5752509a4c75a91067c9ec0a63ab4ceb457cd4c7d1e5b2  $DLV_M/run/BumpNetModel_152430741/best_model.ckpt
372f325b6400eb8c3f4a1a7e8e8ccd7177b996296f80c39ce05da74f8ed2ec3a  $DATA
X
echo "networks (DATA, then MC) and data file:"; cat $TMPDIR/sums; sha256sum -c $TMPDIR/sums || { echo "STOP: unexpected input"; exit 7; }
W=$TMPDIR/dlv; mkdir -p $W/home; trap 'rm -rf "$W"' EXIT; cd $W
export HOME=$W/home XDG_CACHE_HOME=$W/home/.cache XDG_CONFIG_HOME=$W/home/.config MPLCONFIGDIR=$W/home/.mpl PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONNOUSERSITE=1 MPLBACKEND=Agg
quiet() { tr '\r' '\n' | grep -v -E '[0-9]+/[0-9]+ \[[0-9:]+<|it/s\]$|^$'; }
echo "== part 1 (ROOT environment, as in the scan of 30 Dec)"
( set +u; source /storage/agrp/berkom/bumpnet/ours/scripts/bn_env.sh; set -u; set -o pipefail; cd $W; export OMP_NUM_THREADS=$CPU
python $DLV_S/predict_data_only.py --bumpnet $DLV_BN --config $DLV_D/ours/configs/cms_data_20261229.yaml --ckpt $DLV_D/run/BumpNetModel_152430741/best_model.ckpt --data $DATA --out $W/data_scan.npz --failed $W/not_scanned.csv 2>&1 | quiet | grep -v blacklist || exit 10
python $DLV_S/check_data_scan.py $W/data_scan.npz $DLV_D/results/final_5962367/scan/new.npz || exit 11
) || exit $?
set +u; source /usr/wipp/conda/24.5.0u/etc/profile.d/conda.sh; conda activate common; set -u
export LD_LIBRARY_PATH=${LD_LIBRARY_PATH:-}:/usr/local/conda/24.5.0u/envs/common/lib
CFG=$DLV_M/ours/configs/cms_full_20261214.yaml; CK=$DLV_M/run/BumpNetModel_152430741/best_model.ckpt
export OMP_NUM_THREADS=$CPU MKL_NUM_THREADS=$CPU OPENBLAS_NUM_THREADS=$CPU
set -o pipefail
echo "== pseudo-experiments"; python $DLV_S/make_pes.py $W || exit 12
python $DLV_BN/ml_scripts/predict.py --config $CFG --input_dirs $W/pe --output_dirs $W/pred --checkpoint_path $CK 2>&1 | quiet | tail -5 || exit 13
echo "== control: 2000 saved test histograms of the MC network through the same call"
python - $DLV_M/run $W/ctl <<'PY' || exit 14
import os, sys, numpy as np
os.makedirs(sys.argv[2]); np.save(f'{sys.argv[2]}/bin_content.npy', np.load(f'{sys.argv[1]}/merged/test/heldout/percent_with_signal_1.0/bin_content.npy', allow_pickle=True)[::75][:2000])
PY
python $DLV_BN/ml_scripts/predict.py --config $CFG --input_dirs $W/ctl --output_dirs $W/ctlp --checkpoint_path $CK > $W/ctl.txt 2>&1 || { tail $W/ctl.txt; exit 15; }
python - $DLV_M/run $W/ctlp <<'PY' || exit 16
import sys, numpy as np
L = lambda f: np.load(f, allow_pickle=True)
a, b = L(f'{sys.argv[2]}/pred_z.npy'), L(f'{sys.argv[1]}/prediction_152430741/test/heldout/percent_with_signal_1.0/pred_z.npy')[::75][:2000]
m = max(float(np.abs(np.asarray(x, float) - np.asarray(y, float)).max()) for x, y in zip(a, b)); print(f'largest change against the saved prediction {m:.2g}'); assert len(a) == 2000 and m < 1e-2
PY
echo "== Z_LR $(date +%T)"; export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python $DLV_S/scan_zlr.py $W $CPU $W/mc_lq_scan.npz || exit 17
(cd $W && sha256sum data_scan.npz not_scanned.csv mc_lq_scan.npz > SHA256SUMS.txt); O=$DLV/results/job_${PBS_JOBID%%.*}; mkdir $O && cp $W/{data_scan.npz,not_scanned.csv,mc_lq_scan.npz,SHA256SUMS.txt} $O/ && (cd $O && sha256sum --quiet -c SHA256SUMS.txt) || exit 18
[ "$(code)" = d9ba0ed5afa7129e1eba201c57cfcf07 ] && sha256sum --quiet -c $TMPDIR/sums && echo "inputs and BumpNet unchanged" || exit 19
echo "done $(date '+%F %T'), $SECONDS s; files after: $(nf)"
