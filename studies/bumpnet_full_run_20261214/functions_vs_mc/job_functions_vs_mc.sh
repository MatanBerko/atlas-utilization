#!/bin/bash
#PBS -N bn_func_vs_mc
#PBS -q N
#PBS -m n
#PBS -l select=1:ncpus=4:mem=120gb
#PBS -l io=25
#PBS -l walltime=04:00:00
#PBS -j oe
#PBS -o /storage/agrp/berkom/bumpnet/work/full_20261214/functions_vs_mc_20261217/
# Functions vs CMS MC (17 Dec 2026): CPU only. Reads, read-only, the 4 test sets (run/merged/test), the predictions
# saved by job 3 on 15 Dec (run/prediction_152430741/test, from best_model.ckpt) and the provenance files; writes PNGs
# and one JSON into this single new folder. No new prediction, no GPU. No writes to $HOME.
set -u
T=/storage/agrp/berkom/bumpnet/work/full_20261214; OUT=$T/functions_vs_mc_20261217
echo "start $(date '+%F %T') host $(hostname) job ${PBS_JOBID:-none}"
n=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files before: $n"
if [ -z "$n" ] || [ "$n" -gt 135800 ]; then echo "STOP: file count too high or unknown"; exit 3; fi
W=${TMPDIR:?}/fvm; mkdir -p $W; trap 'rm -rf "$W"' EXIT
export HOME=$W XDG_CACHE_HOME=$W/.cache MPLCONFIGDIR=$W/.mpl PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MPLBACKEND=Agg
set +u; source /usr/wipp/conda/24.5.0u/etc/profile.d/conda.sh; conda activate common; set -u
cd $W
/usr/bin/time -v -o $W/time.txt python -I $OUT/make_functions_vs_mc.py --run $T/run --pred $T/run/prediction_152430741/test \
    --cfg $T/ours/configs/cms_full_20261214.yaml --out $OUT 2>&1 | grep -v -E "NumPy version|from scipy"
rc=${PIPESTATUS[0]}
grep -E "Elapsed|Maximum resident" $W/time.txt
echo "exit $rc; files after: $(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); end $(date '+%F %T')"
exit $rc
