#!/bin/bash
# LQ signals, 12 Dec 2026: build the 14 ROOT files (lq_build.py, 7 samples x
# standard/nopeakcut), the cross-check against the unchanged background
# builder, and the production-vs-audit shard comparison. Reads $WORK_DIR/runs/
# and $WORK_DIR/audit/ only; writes build/, build_mainonly/, xcheck/, scratch/.
#PBS -N lq_build
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
set -euo pipefail
WORK_DIR="${WORK_DIR:?}"; REPO_DIR="${REPO_DIR:?}"; DATE="${DATE:?}"
PIN=6de9d3e605900a628bae372bdba4ea3308e9750f
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export MPLCONFIGDIR="$WORK_DIR/.mplconfig" XDG_CACHE_HOME="$WORK_DIR/.cache" HOME="$WORK_DIR/.jobhome"
export TMPDIR="$WORK_DIR/tmp_build"
mkdir -p "$MPLCONFIGDIR" "$XDG_CACHE_HOME" "$HOME" "$TMPDIR"
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh
conda activate /storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline
cd "$REPO_DIR"
echo "Job $PBS_JOBID on $(hostname) at $(date); commit=$(git rev-parse HEAD)"
test -z "$(git status --porcelain)"
# The chain code must be the production pin's, byte for byte.
git diff --quiet "$PIN" HEAD -- services domain utils studies/cms_mc_weights_v3/deliver \
    studies/cms_datasets studies/m0m1j0_cms studies/cms_coverage
for d in build build_mainonly xcheck scratch; do test ! -e "$WORK_DIR/$d"; done
S=studies/lq_signals_20261212
python - "$S/samples.json" > "$TMPDIR/samples.tsv" <<'PY'
import json, sys
for rid, v in json.load(open(sys.argv[1]))["records"].items():
    print(rid, v["sample"], v["out_stem"], v["title"], sep="\t")
PY
while IFS=$'\t' read -r RID SAMPLE STEM TITLE; do
    python -u "$S/lq_build.py" --runs-dir "$WORK_DIR/runs" --record "$RID" --sample "$SAMPLE" \
        --title "$TITLE" --out-dir "$WORK_DIR/build" --out-stem "$STEM" --date "$DATE" \
        --scratch-dir "$WORK_DIR/scratch" --min-events-per-fs 1 \
        --diagnostic-main-only "$WORK_DIR/build_mainonly"
done < "$TMPDIR/samples.tsv"
mkdir -p "$WORK_DIR/xcheck"
python -u "$S/cross_check_background.py" make-registry --samples-json "$S/samples.json" \
    --out "$WORK_DIR/xcheck/registry_CROSSCHECK_ONLY.json"
python -u studies/cms_mc_weights_v3/deliver/build_mc_delivery.py --runs-dir "$WORK_DIR/runs" \
    --out-dir "$WORK_DIR/xcheck/bg" --out-prefix lqxcheck \
    --registry "$WORK_DIR/xcheck/registry_CROSSCHECK_ONLY.json" --peak-scope per-sample \
    --output-mode per-sample --min-events-per-fs 1 --scratch-dir "$WORK_DIR/xcheck/scratch"
python -u "$S/cross_check_background.py" compare --samples-json "$S/samples.json" \
    --out "$WORK_DIR/xcheck/compare.json" --bg-dir "$WORK_DIR/xcheck/bg" \
    --main-only-dir "$WORK_DIR/build_mainonly"
python -u "$S/compare_shards.py" "$WORK_DIR/runs" "$WORK_DIR/audit" "$WORK_DIR/xcheck/shards_identical.json"
rmdir "$WORK_DIR/scratch" 2>/dev/null || true
rm -rf "$TMPDIR"
echo "finished at $(date)"
