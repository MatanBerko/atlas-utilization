#!/bin/bash
# Nominal-6 MC build, 29 Nov 2026. Exactly the 14 Nov command (full/build_jobs/pbs_build_20261109.sh) except:
# --registry = registry v6 (full/registry/cms_mc_normalisation_v6.json, sha256 ba67941a...04e63ee = git blob of
# studies/cms_mc_weights_v3/cms_mc_normalisation_v6.json at the hand-check commit 871b2a5), an ADDITIONAL
# --extra-runs-dir nominal6_runs_20261128/runs (the 25 Oct one is kept), output build_20261129/, scratch
# scratch_20261129/ (and the job's own tmp folder name). Code = pin 6de9d3e605900a628bae372bdba4ea3308e9750f.
#PBS -N n6_build
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
set -euo pipefail
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export MPLCONFIGDIR=/storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/.mplconfig XDG_CACHE_HOME=/storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/.cache HOME=/storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/.jobhome TMPDIR=/storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/tmp_build_20261129
mkdir -p $MPLCONFIGDIR $XDG_CACHE_HOME $HOME $TMPDIR
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate /storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline
cd /storage/agrp/berkom/atlas-utilization/checkouts/mcexp_20261103/repo_6de9d3e605900a628bae372bdba4ea3308e9750f
echo "Job $PBS_JOBID on $(hostname) at $(date)"; echo "commit=$(git rev-parse HEAD)"
test "$(git rev-parse HEAD)" = 6de9d3e605900a628bae372bdba4ea3308e9750f; test -z "$(git status --porcelain)"
sha256sum /storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/registry/cms_mc_normalisation_v6.json
echo "ba67941a73709a845ff898591c7dd2aab11a9f21d545b73f79f7a7b4d04e63ee  /storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/registry/cms_mc_normalisation_v6.json" | sha256sum -c
test ! -e /storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/build_20261129
test ! -e /storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/scratch_20261129
/usr/bin/time -v python -u studies/cms_mc_weights_v3/deliver/build_mc_delivery.py \
    --runs-dir /storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/runs \
    --out-dir /storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/build_20261129 --out-prefix fullrun \
    --scratch-dir /storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/scratch_20261129 --keep-scratch \
    --registry /storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/registry/cms_mc_normalisation_v6.json \
    --extra-runs-dir /storage/agrp/berkom/atlas-utilization/work/fullrun_20261025/mc/runs \
    --extra-runs-dir /storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/nominal6_runs_20261128/runs
rm -rf $TMPDIR
echo "Job $PBS_JOBID finished at $(date)"
