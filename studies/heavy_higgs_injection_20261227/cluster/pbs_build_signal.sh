#!/bin/bash
# Heavy Higgs, 27 Dec 2026: after production + event sums of the 3 A->mumu files, run lq_build.py (12 Dec, unchanged,
# from the 12 Dec LQ checkout) for records 43165 (2 files) and 43225 (1 file) -> build/ (standard + nopeakcut).
# Copy of ../../ariel_bbll_20261221/cluster/pbs_build_signal.sh with the records changed and without its per-event
# lepton+b-jet extraction. Scratch on node-local disk. Writes only $W/build and $W/logs.
#PBS -N hh_build
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=1:mem=8gb,walltime=02:00:00,io=25
set -euo pipefail
W=/storage/agrp/berkom/heavy_higgs_injection_20261227
A=/storage/agrp/berkom/atlas-utilization
LQR=$A/checkouts/lq_signals_20261212/repo_f228095fc3e5aba7684e5a7fb231bc99fd6434fe
PIN=6de9d3e605900a628bae372bdba4ea3308e9750f
L=${TMPDIR:?}/hh_build; mkdir -p $L/home $L/mpl $L/cache $L/tmp
trap 'rm -rf $L' EXIT
export HOME=$L/home MPLCONFIGDIR=$L/mpl XDG_CACHE_HOME=$L/cache TMPDIR=$L/tmp PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $A/envs/atlas-pipeline
echo "Job ${PBS_JOBID:-} on $(hostname) at $(date)"
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at start: $NF"; test $((NF + 20)) -le 135900
cd $W/scripts && sha256sum -c SHA256SUMS_step1.txt
test ! -e $W/build
for r in 43165:0 43165:1 43225:0; do
  test -s $W/runs/record${r%:*}/job_${r#*:}/job_metadata.json; test -s $W/event_sums/record${r%:*}_file${r#*:}.json
done
cd $LQR; test -z "$(git status --porcelain)"
git diff --quiet $PIN HEAD -- services domain utils studies/cms_mc_weights_v3/deliver studies/cms_datasets studies/m0m1j0_cms studies/cms_coverage
python - $W/scripts/samples_hh.json > $L/samples.tsv <<'PY'
import json, sys
for rid, v in json.load(open(sys.argv[1]))["records"].items():
    print(rid, v["sample"], v["out_stem"], v["title"], sep="\t")
PY
while IFS=$'\t' read -r RID SAMPLE STEM TITLE; do
  /usr/bin/time -v python -u studies/lq_signals_20261212/lq_build.py --runs-dir $W/runs --record $RID --sample $SAMPLE \
      --title "$TITLE" --out-dir $W/build --out-stem $STEM --date 2026-12-27 --scratch-dir $L/scratch --min-events-per-fs 1
done < $L/samples.tsv
test -z "$(git -C $LQR status --porcelain)"
(cd $W/build && sha256sum * > $L/s.txt && cp $L/s.txt SHA256SUMS_build.txt); ls -la $W/build
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at end: $NF"
echo "finished at $(date)"
