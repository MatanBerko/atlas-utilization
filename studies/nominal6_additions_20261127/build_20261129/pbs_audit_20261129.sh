#!/bin/bash
# Nominal-6 build 29 Nov 2026, step 3. Report only, reads only.
#  (a) production audit of the 82 new subjobs: audit_production.py from the pin 6de9d3e (as on 9/14 Nov),
#      --expected-sw-failures "" -> nominal6_runs_20261128/evidence/production_audit.json (new);
#  (b) unchanged_check.py (sparse report checkout at 3cdeb3d): the 1,289 earlier subjobs and the 13 reused 25 Oct
#      records vs the audits written then -> full/evidence/unchanged_check_20261129.json (new).
#PBS -N n6_audit
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l mem=2gb,walltime=02:00:00,io=1
set -euo pipefail
B=/storage/agrp/berkom/atlas-utilization; W=$B/work/mcexp_20261103; N=$W/nominal6_runs_20261128; O=$B/work/fullrun_20261025/mc
export OMP_NUM_THREADS=1 HOME=$W/full/.jobhome MPLCONFIGDIR=$W/full/.mplconfig XDG_CACHE_HOME=$W/full/.cache PYTHONDONTWRITEBYTECODE=1
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $B/envs/atlas-pipeline
echo "Job $PBS_JOBID on $(hostname) at $(date)"
cd $B/checkouts/mcexp_20261103/repo_6de9d3e605900a628bae372bdba4ea3308e9750f
test "$(git rev-parse HEAD)" = 6de9d3e605900a628bae372bdba4ea3308e9750f; test -z "$(git status --porcelain)"
mkdir $N/evidence
python -u studies/cms_mc_weights_v3/fullrun/audit_production.py --work $N --out $N/evidence/production_audit.json --expected-sw-failures ""
R=$B/checkouts/mcexp_20261103/report_3cdeb3da2697b314f63c7140ff776fae1e77ae08
test "$(git -C $R rev-parse HEAD)" = 3cdeb3da2697b314f63c7140ff776fae1e77ae08
python -u $R/studies/nominal6_additions_20261127/build_20261129/unchanged_check.py \
    --set mcexp_full:$W/full:$W/full/evidence/production_audit.json --set fullrun_20261025:$O:$O/evidence/production_audit.json \
    --out $W/full/evidence/unchanged_check_20261129.json
echo "Job $PBS_JOBID finished at $(date)"
