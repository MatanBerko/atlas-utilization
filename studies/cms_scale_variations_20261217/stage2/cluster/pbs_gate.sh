#!/bin/bash
# Stage 2, step 2 of 4: completeness gate after the read array (submitted with afterany on the array).
# Exits 1 unless all files are saved; the builds depend on it with afterok.
#PBS -N sv2_gate
#PBS -q N
#PBS -m n
#PBS -j oe
#PBS -S /bin/bash
set -uo pipefail
RUN=${RUN:?}; S2=${S2:?}; COMMIT=${COMMIT:?}
T=${TMPDIR:?}/sv2g_${PBS_JOBID//[^A-Za-z0-9]/_}; mkdir -p "$T/home"
export HOME=$T/home PYTHONDONTWRITEBYTECODE=1
git clone -q "$S2/scripts/sv2.bundle" "$T/repo" -b feature/cms-scale-variations-20261217 && git -C "$T/repo" checkout -q "$COMMIT" || exit 2
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh
conda activate /storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline
python -u "$T/repo/studies/cms_scale_variations_20261217/stage2/gate_check.py" "$RUN"; rc=$?
if [ $rc -eq 0 ]; then r="PASS"; else r="FAIL (see gate.json; builds will not start)"; fi
echo "$(date -u +%FT%TZ) gate: $r" >> "$RUN/STATUS.txt"
rm -rf -- "$T"
exit $rc
