#!/bin/bash
# Rule checks R1-R7 for the Nominal-6 build (29 Nov 2026): the 14 Nov wrapper (full/build_jobs/pbs_rules_2026-11-09)
# unchanged except --registry = v6 (explicit; the variable keeps its old name V5), the new sample 72648 added (its
# runs are in nominal6_runs_20261128/runs), and new folders/names *_20261129. Code = pin 6de9d3e605900a628bae372bdba4ea3308e9750f.
#PBS -N n6_rules
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
set -euo pipefail
OLD=/storage/agrp/berkom/atlas-utilization/work/fullrun_20261025/mc/runs; V5=/storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/registry/cms_mc_normalisation_v6.json; N6=/storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/nominal6_runs_20261128/runs
T=/storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/tmp_rules_20261129; mkdir -p $T; export OMP_NUM_THREADS=1 HOME=$T/home MPLCONFIGDIR=$T/mpl XDG_CACHE_HOME=$T/cache PYTHONDONTWRITEBYTECODE=1; mkdir -p $HOME
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate /storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline
cd /storage/agrp/berkom/atlas-utilization/checkouts/mcexp_20261103/repo_6de9d3e605900a628bae372bdba4ea3308e9750f; echo "commit=$(git rev-parse HEAD) $(date)"; sha256sum $V5
rc=0
for rid in 67801 69715 67841 64759 72648; do
  runs=/storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/runs; [ -d /storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/runs/record$rid ] || runs=$OLD; [ -d $N6/record$rid ] && runs=$N6
  for rule in upstream40 exact; do
    out=/storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/rulecheck_20261129/$rid/$rule; test ! -e $out
    extra=(); [ "$rule" = exact ] && extra=(--multiplicity-rule exact)
    /usr/bin/time -v python -u studies/cms_mc_weights_v3/deliver/build_mc_delivery.py --runs-dir $runs \
        --records $rid --output-mode per-sample --out-dir $out --out-prefix $rule \
        --scratch-dir $T/scratch --registry $V5 "${extra[@]}"
    rm -rf $T/scratch
  done
  python -u studies/fullrun_20261025/rule_check.py --kind mc \
      --exact-dir /storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/rulecheck_20261129/$rid/exact --up40-dir /storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/rulecheck_20261129/$rid/upstream40 \
      --exact-prefix exact --up40-prefix upstream40 --record $rid \
      --out /storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/evidence/rule_check_mc_${rid}_20261129.json || rc=1
done
rm -rf $T; echo "done rc=$rc $(date)"; exit $rc
