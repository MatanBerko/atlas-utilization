#!/bin/bash
# Ariel bb+ll, 21 Dec 2026: after production + event sums of LQToBEle (42267 x8 files, 42281 x1):
#  1. completeness: 9 production job dirs with job_metadata.json, 9 event-sums jsons;
#  2. lq_build.py (12 Dec, unchanged, from the 12 Dec LQ checkout) for the two LQToBEle records -> build/
#     (standard + nopeakcut, as on 12 Dec; min_events_per_fs 1);
#  3. extract_signal.py: per-event masses of the 4 LQ samples (2 LQToBEle from runs/, 2 LQToBMu from the 12 Dec
#     runs, read only via copies) -> signal/.
# Scratch on node-local disk. Writes only $W/build, $W/signal, $W/logs.
#PBS -N bbll_build
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=1:mem=8gb,walltime=02:00:00,io=25
set -euo pipefail
W=/storage/agrp/berkom/ariel_bbll_20261221
A=/storage/agrp/berkom/atlas-utilization
LQR=$A/checkouts/lq_signals_20261212/repo_f228095fc3e5aba7684e5a7fb231bc99fd6434fe
RUNS12=$A/work/lq_signals_20261212/runs
PIN=6de9d3e605900a628bae372bdba4ea3308e9750f
L=${TMPDIR:?}/bbll_build; mkdir -p $L/home $L/mpl $L/cache $L/tmp
trap 'rm -rf $L' EXIT
export HOME=$L/home MPLCONFIGDIR=$L/mpl XDG_CACHE_HOME=$L/cache TMPDIR=$L/tmp PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $A/envs/atlas-pipeline
echo "Job ${PBS_JOBID:-} on $(hostname) at $(date)"
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at start: $NF"; test "$NF" -lt 135000
cd $W/scripts && sha256sum -c SHA256SUMS_scripts.txt
test ! -e $W/build; test ! -e $W/signal
for i in 0 1 2 3 4 5 6 7; do test -s $W/runs/record42267/job_$i/job_metadata.json; test -s $W/event_sums/record42267_file$i.json; done
test -s $W/runs/record42281/job_0/job_metadata.json; test -s $W/event_sums/record42281_file0.json
cd $LQR; test -z "$(git status --porcelain)"
git diff --quiet $PIN HEAD -- services domain utils studies/cms_mc_weights_v3/deliver studies/cms_datasets studies/m0m1j0_cms studies/cms_coverage
python - $W/scripts/samples_bele.json > $L/samples.tsv <<'PY'
import json, sys
for rid, v in json.load(open(sys.argv[1]))["records"].items():
    print(rid, v["sample"], v["out_stem"], v["title"], sep="\t")
PY
while IFS=$'\t' read -r RID SAMPLE STEM TITLE; do
  /usr/bin/time -v python -u studies/lq_signals_20261212/lq_build.py --runs-dir $W/runs --record $RID --sample $SAMPLE \
      --title "$TITLE" --out-dir $W/build --out-stem $STEM --date 2026-12-21 --scratch-dir $L/scratch --min-events-per-fs 1
done < $L/samples.tsv
cd $W/scripts
/usr/bin/time -v python -u extract_signal.py --repo $LQR --runs $W/runs --runs $RUNS12 --work $L/sig --out-dir $W/signal
test -z "$(git -C $LQR status --porcelain)"
ls -la $W/build $W/signal
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at end: $NF"
echo "finished at $(date)"
