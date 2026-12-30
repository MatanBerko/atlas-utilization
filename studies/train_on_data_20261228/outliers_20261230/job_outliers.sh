#!/bin/bash
#PBS -N bn_outliers
#PBS -q N
#PBS -m n
#PBS -l select=1:ncpus=4:mem=60gb
#PBS -l io=25
#PBS -l walltime=01:00:00
#PBS -j oe
#PBS -o /storage/agrp/berkom/bumpnet/work/data_training_20261229/outliers_20261230/job.log
# CPU only; reads the saved test sets and predictions of the two networks; writes only into the folder of this script.
set -u; umask 022
B=/storage/agrp/berkom/bumpnet/work; OUT=$B/data_training_20261229/outliers_20261230
nf() { lfs quota -u berkom /storage | tail -1 | awk '{print $6}'; }
n=$(nf); echo "start $(date '+%F %T') host $(hostname) job ${PBS_JOBID:-none}; files before: $n"
if [ -z "$n" ] || [ "$n" -gt 135800 ]; then echo "STOP: file count too high or unknown"; exit 3; fi
(cd $OUT && sha256sum -c SHA256SUMS.txt) || { echo "STOP: not the committed scripts"; exit 4; }
W=${TMPDIR:?}/outl; mkdir -p $W; trap 'rm -rf "$W"' EXIT
export HOME=$W XDG_CACHE_HOME=$W/.cache MPLCONFIGDIR=$W/.mpl PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1 PYTHONNOUSERSITE=1
set +u; source /usr/wipp/conda/24.5.0u/etc/profile.d/conda.sh; conda activate common; set -u; cd $W
python -I $OUT/find_outliers.py --new $B/data_training_20261229/run --old $B/full_20261214/run --cfg $B/full_20261214/ours/configs/cms_full_20261214.yaml --out $OUT/results
rc=$?; echo "exit $rc; files after: $(nf); end $(date '+%F %T')"; exit $rc
