#!/bin/bash
# Data-only BumpNet run, 26 Dec 2026: network 152430741 (run full_20261214, best_model.ckpt = epoch 498) on the
# delivered CMS 2016 G+H data histograms, each from its own start. No simulation. CPU, queue N.
# Inputs read only: copied to node-local scratch, SHA-256 checked before and after; BumpNet code checked by md5.
# Writes only $W/run_<jobid> and $W/logs. Nothing to $HOME (bn_env.sh points HOME to node-local scratch).
#PBS -N rddeliv
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=4:mem=16gb,walltime=02:00:00,io=25
#PBS -o /storage/agrp/berkom/realdata_delivery_20261226/logs/
#PBS -e /storage/agrp/berkom/realdata_delivery_20261226/logs/
set -eo pipefail
T0=$SECONDS
W=/storage/agrp/berkom/realdata_delivery_20261226
BN=/storage/agrp/berkom/bumpnet
RUN=$BN/work/full_20261214
DATA=/storage/agrp/berkom/atlas-utilization/work/tails_rebuild_20261212/data_build/fullrun_bumpnet_cropped.root
CKPT=$RUN/run/BumpNetModel_152430741/best_model.ckpt
CFG=$RUN/ours/configs/cms_full_20261214.yaml

NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at start: $NF"
test $((NF + 10)) -le 135900 || { echo "STOP: file count $NF + 10 new files > 135,900"; exit 3; }
O=$W/run_${PBS_JOBID%%.*}; test ! -e $O
cd $W/scripts && sha256sum -c SHA256SUMS_scripts.txt
source $BN/ours/scripts/bn_env.sh          # sets BN_SCR (node-local) and removes it at exit
export MPLBACKEND=Agg OMP_NUM_THREADS=4
S=$BN_SCR/rd; mkdir -p $S/in
cat > $S/expected_sha.txt <<X
372f325b6400eb8c3f4a1a7e8e8ccd7177b996296f80c39ce05da74f8ed2ec3a  $DATA
35bf0175a38d78941a5752509a4c75a91067c9ec0a63ab4ceb457cd4c7d1e5b2  $CKPT
8fa1d37872339133c405888989b9cf8b04246ac387fbddf8d5c5ddaf83ee9718  $CFG
X
cat > $S/expected_md5.txt <<X
5334ec766262a30874f4299f5caed591  ml_scripts/predict.py
7560538ef2b23604ac815c67573e65fc  ml_scripts/dataset.py
6dd6563ff2ff88462b277ee8ed291077  ml_scripts/models/Znet3.py
801048629f11b29b0df17d27bb7d4274  utilities/data_loading.py
X
echo "== inputs before"; sha256sum -c $S/expected_sha.txt
echo "== BumpNet code before"; (cd $BN/BumpNet-main && md5sum -c $S/expected_md5.txt)
cp "$DATA" $S/in/data.root; cp -L "$CKPT" $S/in/best_model.ckpt; cp "$CFG" $S/in/run_config.yaml
(cd $S/in && sha256sum data.root best_model.ckpt run_config.yaml) | awk '{print $1}' > $S/sha_copy.txt
awk '{print $1}' $S/expected_sha.txt | cmp - $S/sha_copy.txt && echo "node-local copies identical"
mkdir $O

echo "== predict_data_only.py"
python -u $W/scripts/predict_data_only.py --bumpnet $BN/BumpNet-main --config $S/in/run_config.yaml \
  --ckpt $S/in/best_model.ckpt --data $S/in/data.root --out $O/data_only_predictions.npz \
  --failed $O/not_scanned_raw.csv 2> >(grep -v "Loading histograms" >&2)

echo "== inputs after"; sha256sum -c $S/expected_sha.txt
echo "== BumpNet code after"; (cd $BN/BumpNet-main && md5sum -c $S/expected_md5.txt)
cp $S/expected_sha.txt $O/input_sha256.txt; cp $S/expected_md5.txt $O/bumpnet_md5.txt
(cd $O && sha256sum data_only_predictions.npz not_scanned_raw.csv > sha256_outputs.txt && cat sha256_outputs.txt)
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at end: $NF"
echo "Job ${PBS_JOBID:-} finished OK at $(date), $((SECONDS - T0)) s"
