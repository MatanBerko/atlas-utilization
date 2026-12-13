# Source this inside a PBS job (bash). Sets up the BumpNet runtime without writing to $HOME
# and without adding files to /storage:
#   - LCG_110_cuda from CVMFS (ROOT 6.40, PyTorch 2.11/CUDA 12.5, pytorch_lightning, numpy, scipy, ...)
#   - our add-on (comet_ml, rpy2 + R libraries tmvtnorm, mvtnorm, TruncatedNormal, truncnorm),
#     stored as ONE tar file and unpacked into node-local scratch for the job
#   - R 4.3.1 from the shared /usr/wipp/conda/24.5.0 (as submission/run_on_node_pbs.sh uses)
BN_ROOT=/storage/agrp/berkom/bumpnet
BN_ADDON=$BN_ROOT/env/bn_addon_LCG110cuda.tar.gz
BN_SCR=${TMPDIR:-/tmp}/bn_${PBS_JOBID:-$$}
mkdir -p "$BN_SCR/home"
trap 'rm -rf "$BN_SCR"' EXIT
export HOME="$BN_SCR/home" XDG_CACHE_HOME="$BN_SCR/home/.cache" XDG_CONFIG_HOME="$BN_SCR/home/.config"
export MPLCONFIGDIR="$BN_SCR/home/.mpl" PIP_CACHE_DIR="$BN_SCR/pip" TORCH_HOME="$BN_SCR/torch"
export PYTHONDONTWRITEBYTECODE=1
source /cvmfs/sft.cern.ch/lcg/views/LCG_110_cuda/x86_64-el9-gcc13-opt/setup.sh >/dev/null 2>&1
tar xzf "$BN_ADDON" -C "$BN_SCR"
export PYTHONPATH="$BN_SCR/addon/site-packages:$PYTHONPATH"
export R_HOME=/usr/wipp/conda/24.5.0/lib/R
export R_LIBS="$BN_SCR/addon/Rlib"
export PATH="$PATH:/usr/wipp/conda/24.5.0/bin"
echo "bn_env: host=$(hostname) scratch=$BN_SCR python=$(python --version 2>&1)"
