#!/bin/bash
# 2D LQ maps, background (18 Dec 2026): read the 29 Nov MC scratch READ-ONLY (each record is copied to
# node-local $TMPDIR first; WAL-mode shards are never opened in place). Writes one npz + one json into
# $OUT_DIR. No writes to $HOME: HOME and caches point to node-local disk.
#PBS -N lq2d_bkg
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l io=25
#PBS -l walltime=08:00:00
#PBS -l mem=16gb
#PBS -l ncpus=1
set -euo pipefail
SCRIPTS="${SCRIPTS:?}"; OUT_DIR="${OUT_DIR:?}"; SCRATCH="${SCRATCH:?}"
LOCAL="${TMPDIR:?}/lq2d"
export HOME="$TMPDIR/home" XDG_CACHE_HOME="$TMPDIR/cache" MPLCONFIGDIR="$TMPDIR/mpl" PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p "$HOME" "$XDG_CACHE_HOME" "$MPLCONFIGDIR" "$LOCAL"
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh
conda activate /storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline
echo "Job $PBS_JOBID on $(hostname) at $(date); local=$LOCAL; df:"; df -h "$TMPDIR" | tail -1
sha256sum "$SCRIPTS"/*.py
python -B -u "$SCRIPTS/extract_background.py" --scratch "$SCRATCH" --local "$LOCAL" --out-dir "$OUT_DIR" \
    --bin-gev 50 --max-gev 2000
rm -rf "$LOCAL"
echo "finished at $(date)"
