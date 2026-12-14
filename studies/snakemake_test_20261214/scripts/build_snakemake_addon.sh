#!/bin/bash
# Build the Snakemake add-on for the WIPP cluster: Snakemake + the "cluster-generic" executor plugin (submits each
# workflow step as a PBS job with our own qsub command), for BOTH Python environments the BumpNet chain uses:
#   py313/ : for LCG_110_cuda (Python 3.13)    -> CPU steps (smoothing, functions, generation, merging)
#   py311/ : for the shared 'common' env (3.11) -> GPU steps (training, prediction)
# Same recipe as the BumpNet add-on (build_addon.sh, 13 Dec): a venv with --system-site-packages, so pip installs
# ONLY what the environment lacks; the venv's site-packages are copied and packed into ONE tar file on /storage.
# Built in the login node's local /tmp (not $HOME, not /storage); the build folder is deleted at the end.
# Usage (login node, bash): bash build_snakemake_addon.sh <output tar.gz>
set -euo pipefail
OUT=$1
SMK_SPEC="snakemake>=9,<10"
PLUGIN_SPEC="snakemake-executor-plugin-cluster-generic"
B=/tmp/berkom_smk_build_$$; rm -rf "$B"; mkdir -p "$B/home" "$B/pip" "$B/addon"
trap 'rm -rf "$B"' EXIT
export HOME=$B/home XDG_CACHE_HOME=$B/home/.cache XDG_CONFIG_HOME=$B/home/.config PIP_CACHE_DIR=$B/pip PYTHONDONTWRITEBYTECODE=1

build() {  # $1 = tag (py313 / py311); python and site of the environment are already active
    local tag=$1 spec_smk=$2
    python -m venv --system-site-packages "$B/venv_$tag"
    "$B/venv_$tag/bin/python" -m pip install -q --disable-pip-version-check "$spec_smk" "$PLUGIN_SPEC" > "$B/pip_$tag.log" 2>&1 \
        || { tail -40 "$B/pip_$tag.log"; exit 1; }
    local sp; sp=$(ls -d "$B"/venv_$tag/lib/python3.*/site-packages)
    echo "== $tag: python $(python --version 2>&1 | cut -d' ' -f2); packages installed into the add-on:"
    ls "$sp" | grep -E "dist-info$" | grep -v -E "^pip-" | sed 's/.dist-info$//' | tr '\n' ' '; echo
    cp -a "$sp" "$B/addon/$tag"
    rm -rf "$B/addon/$tag"/pip "$B/addon/$tag"/pip-* "$B/addon/$tag"/_distutils_hack "$B/addon/$tag"/distutils-precedence.pth
    find "$B/addon/$tag" -name __pycache__ -prune -exec rm -rf {} +
    "$B/venv_$tag/bin/python" -c "import snakemake, snakemake_executor_plugin_cluster_generic as p; print('   check: snakemake', snakemake.__version__, '| plugin import OK')"
}

# --- 1. LCG_110_cuda (Python 3.13) ---
(
    set +u; source /cvmfs/sft.cern.ch/lcg/views/LCG_110_cuda/x86_64-el9-gcc13-opt/setup.sh >/dev/null 2>&1; set -u
    build py313 "$SMK_SPEC"
)
SMK_VER=$(ls "$B/addon/py313" | sed -n 's/^snakemake-\([0-9.]*\)\.dist-info$/\1/p')
echo "Snakemake version chosen by pip for py313: $SMK_VER (pinned for py311 too)"

# --- 2. shared 'common' env (Python 3.11), same Snakemake version ---
(
    set +u; source /usr/wipp/conda/24.5.0u/etc/profile.d/conda.sh; conda activate common; set -u
    build py311 "snakemake==$SMK_VER"
)
# pip also put NEWER copies of packages 'common' already has into py311 (pydantic, pydantic_core, typing_extensions,
# typing_inspection, wrapt) plus the venv's own setuptools. First on PYTHONPATH they would shadow common's versions for
# the BumpNet training too (comet_ml uses wrapt), so they are left out; Snakemake runs with common's versions (tested
# 14 Dec). NOTE: the add-on file of 14 Dec was packed before this step was added; smk_env.sh skips them when unpacking.
( cd "$B/addon/py311" && rm -rf pydantic pydantic-* pydantic_core pydantic_core-* typing_extensions.py typing_extensions-* \
      typing_inspection typing_inspection-* wrapt wrapt-* setuptools setuptools-* pkg_resources _distutils_hack \
      distutils-precedence.pth )

echo "files in add-on: $(find "$B/addon" | wc -l)   size: $(du -sh "$B/addon" | cut -f1)"
mkdir -p "$(dirname "$OUT")"
if [ -e "$OUT" ]; then echo "STOP: $OUT already exists (not overwriting)"; exit 1; fi
tar czf "$OUT" -C "$B" addon
ls -la "$OUT"
