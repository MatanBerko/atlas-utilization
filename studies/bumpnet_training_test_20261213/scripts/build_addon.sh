#!/bin/bash
# Build the BumpNet add-on (python: comet_ml, rpy2 3.5.17 = last series for R 4.3; R: tmvtnorm, mvtnorm, TruncatedNormal, truncnorm)
# on top of LCG_110_cuda, in node-local /tmp, and pack it into ONE tar file on storage.
set -e
B=/tmp/berkom_bn_build; rm -rf $B; mkdir -p $B/home $B/pipcache $B/Rlib
export HOME=$B/home XDG_CACHE_HOME=$B/home/.cache PIP_CACHE_DIR=$B/pipcache PYTHONDONTWRITEBYTECODE=1
source /cvmfs/sft.cern.ch/lcg/views/LCG_110_cuda/x86_64-el9-gcc13-opt/setup.sh >/dev/null 2>&1
export R_HOME=/usr/wipp/conda/24.5.0/lib/R
export PATH=$PATH:/usr/wipp/conda/24.5.0/bin     # R + conda compilers, AFTER LCG python
echo "== R libraries"
time Rscript -e 'install.packages(c("tmvtnorm","mvtnorm","TruncatedNormal","truncnorm"), lib="'$B'/Rlib", repos="https://cloud.r-project.org", Ncpus=4, quiet=TRUE)' > $B/R_install.log 2>&1 || { tail -40 $B/R_install.log; exit 1; }
ls $B/Rlib
echo "== python venv"
python -m venv --system-site-packages $B/venv
$B/venv/bin/python -m pip install -q comet_ml "rpy2==3.5.17" > $B/pip.log 2>&1 || { tail -40 $B/pip.log; exit 1; }
SP=$(ls -d $B/venv/lib/python3.13/site-packages)
ls $SP | grep -v -E "^(_distutils_hack|distutils-precedence.pth|pip.*)$"
mkdir -p $B/addon; cp -a $SP $B/addon/site-packages; cp -a $B/Rlib $B/addon/Rlib
rm -rf $B/addon/site-packages/pip $B/addon/site-packages/pip-*
find $B/addon -name __pycache__ -prune -exec rm -rf {} +
echo "files in add-on: $(find $B/addon | wc -l)   size: $(du -sh $B/addon | cut -f1)"
mkdir -p /storage/agrp/berkom/bumpnet/env
tar czf /storage/agrp/berkom/bumpnet/env/bn_addon_LCG110cuda.tar.gz -C $B addon
ls -la /storage/agrp/berkom/bumpnet/env/
