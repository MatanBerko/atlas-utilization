# Source this inside a PBS job (bash):  source smk_env.sh cpu   or   source smk_env.sh gpu
# Sets up Snakemake + the BumpNet runtime without writing to $HOME and without adding files to /storage:
#   cpu: LCG_110_cuda + our BumpNet add-on (exactly the 13 Dec bn_env.sh, used read-only) + Snakemake for Python 3.13
#        -> smoothing (needs ROOT + R/rpy2), functions, generation, merging: the environment of the 13 Dec test
#   gpu: the shared 'common' conda env (PyTorch 2.6, as BumpNet's run_on_node_pbs.sh and our 14 Dec GPU job)
#        + Snakemake for Python 3.11 -> training, prediction, merging of predictions: the environment of the 14 Dec test
# The Snakemake add-on is ONE tar file on /storage, unpacked into the job's node-local scratch ($TMPDIR) and deleted
# when the job ends. For 'gpu' the add-on's own copies of pydantic, pydantic_core, typing_extensions, typing_inspection,
# wrapt and setuptools are NOT unpacked: 'common' has its own versions, and newer copies first on PYTHONPATH would
# also change what the BumpNet training imports (comet_ml uses wrapt). Snakemake runs fine with common's versions.
SMK_ADDON=/storage/agrp/berkom/bumpnet/work/snakemake_test_20261214/env/snakemake_addon_py313_py311.tar.gz
SMK_KIND=$1
case "$SMK_KIND" in
cpu)
    source /storage/agrp/berkom/bumpnet/ours/scripts/bn_env.sh       # sets BN_SCR, HOME etc., LCG, BumpNet add-on
    SMK_SCR=$BN_SCR
    tar xzf "$SMK_ADDON" -C "$SMK_SCR" addon/py313
    export PYTHONPATH="$SMK_SCR/addon/py313:$PYTHONPATH"
    ;;
gpu)
    SMK_SCR=${TMPDIR:-/tmp}/smk_${PBS_JOBID:-$$}; mkdir -p "$SMK_SCR/home"
    trap 'rm -rf "$SMK_SCR"' EXIT
    export HOME=$SMK_SCR/home XDG_CACHE_HOME=$SMK_SCR/home/.cache XDG_CONFIG_HOME=$SMK_SCR/home/.config
    export MPLCONFIGDIR=$SMK_SCR/home/.mpl TORCH_HOME=$SMK_SCR/torch PIP_CACHE_DIR=$SMK_SCR/pip PYTHONDONTWRITEBYTECODE=1
    source /usr/wipp/conda/24.5.0u/etc/profile.d/conda.sh
    conda activate common
    export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:/usr/local/conda/24.5.0u/envs/common/lib
    export R_HOME="/usr/wipp/conda/24.5.0/lib/R"
    tar xzf "$SMK_ADDON" -C "$SMK_SCR" addon/py311 \
        --exclude='addon/py311/pydantic*' --exclude='addon/py311/typing_extensions*' --exclude='addon/py311/typing_inspection*' \
        --exclude='addon/py311/wrapt*' --exclude='addon/py311/setuptools*' --exclude='addon/py311/pkg_resources' \
        --exclude='addon/py311/_distutils_hack' --exclude='addon/py311/distutils-precedence.pth'
    export PYTHONPATH="$SMK_SCR/addon/py311${PYTHONPATH:+:$PYTHONPATH}"
    ;;
*) echo "smk_env.sh: give cpu or gpu"; return 1 ;;
esac
export PYTHONUNBUFFERED=1
echo "smk_env ($SMK_KIND): host=$(hostname) scratch=$SMK_SCR python=$(python --version 2>&1) snakemake=$(python -m snakemake --version 2>&1 | tail -1)"
