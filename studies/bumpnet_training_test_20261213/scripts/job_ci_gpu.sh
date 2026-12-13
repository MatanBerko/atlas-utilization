#!/bin/bash
#PBS -m n
# Mini-example GPU step: train (1 epoch) + predict, ONE short job on queue gpu.
# Uses the group's shared 'common' environment exactly as submission/run_on_node_pbs.sh does
# (PyTorch 2.6: BumpNet passes 'verbose' to CosineAnnealingLR, which PyTorch 2.11 in LCG_110 rejects).
# HOME and caches are redirected to node-local scratch so nothing is written to $HOME.
SCR=${TMPDIR:-/tmp}/bn_${PBS_JOBID:-$$}; mkdir -p $SCR/home; trap 'rm -rf "$SCR"' EXIT
export HOME=$SCR/home XDG_CACHE_HOME=$SCR/home/.cache XDG_CONFIG_HOME=$SCR/home/.config MPLCONFIGDIR=$SCR/home/.mpl PYTHONDONTWRITEBYTECODE=1
source /usr/wipp/conda/24.5.0u/etc/profile.d/conda.sh
conda activate common
export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:/usr/local/conda/24.5.0u/envs/common/lib
export R_HOME="/usr/wipp/conda/24.5.0/lib/R"
C=/storage/agrp/berkom/bumpnet/ours/configs/ci_ours.yaml
cd /storage/agrp/berkom/bumpnet/BumpNet-main
echo "job start $(date '+%F %T')  host $(hostname)  python $(which python)"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
python -c "import torch; print('torch', torch.__version__, 'cuda available', torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')"
s=$(date +%s); python ml_scripts/train.py   --config $C; echo "train exit=$? wall=$(( $(date +%s)-s ))s"
s=$(date +%s); python ml_scripts/predict.py --config $C; echo "predict exit=$? wall=$(( $(date +%s)-s ))s"
echo "job end $(date '+%F %T')"
