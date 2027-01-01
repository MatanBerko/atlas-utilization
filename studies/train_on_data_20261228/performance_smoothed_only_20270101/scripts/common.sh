# Sourced by both jobs. Checks: file count, committed scripts, BumpNet code, both networks.
PERF_W0=/storage/agrp/berkom/bumpnet/work; PERF_BN=/storage/agrp/berkom/bumpnet/BumpNet-main; PERF_BASE=$PERF_W0/performance_20270101
PERF_OUT=${OUT:-$PERF_BASE}; umask 022
nf() { lfs quota -u berkom /storage | tail -1 | awk '{print $6}'; }
n=$(nf); echo "start $(date '+%F %T') host $(hostname) job ${PBS_JOBID:-none} out $PERF_OUT; files before: $n"
if [ -z "$n" ] || [ "$n" -gt 135700 ]; then echo "STOP: file count too high or unknown"; exit 3; fi
(cd $PERF_BASE/ours && sha256sum --quiet -c SHA256SUMS.txt) || { echo "STOP: not the committed scripts"; exit 4; }
c=$(cd $PERF_BN && find . -name '*.py' -type f | LC_ALL=C sort | xargs md5sum | md5sum | cut -c1-32)
[ "$c" = d9ba0ed5afa7129e1eba201c57cfcf07 ] || { echo "STOP: BumpNet's code changed ($c)"; exit 6; }
run_of() { case $1 in data*) echo $PERF_W0/data_training_20261229/run;; mc*) echo $PERF_W0/full_20261214/run;; esac; }
cfg_of() { case $1 in data*) echo $PERF_W0/data_training_20261229/ours/configs/cms_data_20261229.yaml;; mc*) echo $PERF_W0/full_20261214/ours/configs/cms_full_20261214.yaml;; esac; }
sha256sum -c - <<S || { echo "STOP: a network is not the expected one"; exit 7; }
7ec0ab537b2c249153b52eae279e15553ef6a6f23cf1996fe83772a2bab201f2  $(run_of data)/BumpNetModel_152430741/best_model.ckpt
35bf0175a38d78941a5752509a4c75a91067c9ec0a63ab4ceb457cd4c7d1e5b2  $(run_of mc)/BumpNetModel_152430741/best_model.ckpt
S
common_env() {   # conda 'common' (PyTorch 2.6), nothing written to $HOME
  export HOME=$PERF_W/home XDG_CACHE_HOME=$PERF_W/home/.cache XDG_CONFIG_HOME=$PERF_W/home/.config MPLCONFIGDIR=$PERF_W/home/.mpl TORCH_HOME=$PERF_W/torch
  export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MPLBACKEND=Agg PYTHONNOUSERSITE=1; mkdir -p $HOME
  set +u; source /usr/wipp/conda/24.5.0u/etc/profile.d/conda.sh; conda activate common; set -u
  export LD_LIBRARY_PATH=${LD_LIBRARY_PATH:-}:/usr/local/conda/24.5.0u/envs/common/lib
}
quiet() { tr '\r' '\n' | grep -v -E '[0-9]+/[0-9]+ \[[0-9:]+<|it/s\]$'; }
