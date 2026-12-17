#!/bin/bash
# Step 1 inspection job: reads one file per MC sample over XRootD (read-only), writes JSON only.
#PBS -N sv_inspect
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
set -euo pipefail
W=/storage/agrp/berkom/atlas-utilization/work/scale_variations_20261217
F=/storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full
export OMP_NUM_THREADS=1 HOME=$W/.jobhome XDG_CACHE_HOME=$W/.jobhome/.cache MPLCONFIGDIR=$W/.jobhome/.mpl
mkdir -p "$HOME"
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh
conda activate /storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline
cd "$W/inspect"
python -u -I "$W/scripts/inspect_weights.py" --build-report $F/build_20261129/fullrun_build_report.json \
    --registry $F/registry/cms_mc_normalisation_v6.json --out-dir "$W/inspect/records" --closure
