#!/bin/bash
# Stage 2, step 3 of 4: one build job per variation (VAR = nominal or GEN_...), after the gate (afterok).
# Unpacks the read tars into node-local disk, runs the builder twice (peak removal on = the 13 Dec BumpNet MC
# settings; off = the 14 Dec nopeakcut MC), lays the files out like the nominal deliveries
# (assemble_variation.py), and writes ONE tar to /storage: $RUN/builds/build_$VAR.tar.
# Every input on /storage is only read (tar -x reads; reference files are copied first).
#PBS -N sv2_build
#PBS -q N
#PBS -m n
#PBS -j oe
#PBS -S /bin/bash
set -euo pipefail
RUN=${RUN:?}; S2=${S2:?}; COMMIT=${COMMIT:?}; VAR=${VAR:?}; MODE=${MODE:?}
# optional (18 Dec ST s-channel fix): READ_DIR = the read tars to use (default $RUN/read, read only);
# CORR = RID=FACTOR passed as --scale-weight-correction to the 4 variation builds (never to the nominal)
READ_DIR=${READ_DIR:-$RUN/read}; CORR=${CORR:-}
A=/storage/agrp/berkom/atlas-utilization/work
OUTTAR=$RUN/builds/build_$VAR.tar
T=${TMPDIR:?}/sv2b_${VAR}_${PBS_JOBID//[^A-Za-z0-9]/_}
case "$T" in /storage/*) echo "STOP: scratch $T is not node-local"; exit 2;; esac
note() { echo "$(date -u +%FT%TZ) $*" >> "$RUN/STATUS.txt"; echo "$*"; }
trap 'rc=$?; [ $rc -ne 0 ] && note "build $VAR: FAILED (exit $rc) on $(hostname)"; rm -rf -- "$T"' EXIT
test ! -e "$OUTTAR" || { echo "STOP: $OUTTAR exists (never overwritten)"; exit 2; }
mkdir -p "$T/home" "$T/in"
export HOME=$T/home XDG_CACHE_HOME=$T/home/.cache MPLCONFIGDIR=$T/home/.mpl PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg
git clone -q "${BUNDLE:-$S2/scripts/sv2.bundle}" "$T/repo" -b feature/cms-scale-variations-20261217
git -C "$T/repo" checkout -q "$COMMIT"
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh
conda activate /storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline
cd "$T/repo"
note "build $VAR: started on $(hostname), commit $(git rev-parse --short HEAD)"
df -h "$T" | tail -1

# read-only inputs, copied to node-local disk
REG=$A/mcexp_20261103/full/registry/cms_mc_normalisation_v6.json
CUTS=$A/tails_rebuild_20261212/mc_build/tails_mc_report.json
cp "$REG" "$CUTS" "$A/tails_rebuild_20261212/data_build/fullrun_bumpnet.root" \
   "$A/tails_rebuild_20261212/data_build/fullrun_bumpnet_cropped.root" \
   "$S2/ref/CMS_Run2016GH_data-prod2026-10-25_MC-build2026-11-29_tailskept2026-12-12_common_start_masses.csv" "$T/in/"
for t in "$READ_DIR"/read_*.tar; do tar -xf "$t" -C "$T"; done
echo "unpacked $(find "$T/runs" -name job_metadata.json | wc -l) files, $(du -sh "$T/runs" | cut -f1)"; df -h "$T" | tail -1

EXTRA=()
[ "$VAR" != nominal ] && EXTRA+=(--weight-variation "$VAR" --variation-normalisation rate+shape)
[ "$VAR" != nominal ] && [ -n "$CORR" ] && EXTRA+=(--scale-weight-correction "$CORR")
[ "$MODE" = smoke ] && EXTRA+=(--smoke-test)
mkdir -p "$T/logs"
for PR in on off; do
  /usr/bin/time -v python -u studies/cms_mc_weights_v3/deliver/build_mc_delivery.py \
    --runs-dir "$T/runs" --out-dir "$T/build/peak_$PR" --scratch-dir "$T/scratch_$PR" \
    --registry "$T/in/$(basename "$REG")" --out-prefix fullrun --peak-on weighted --peak-scope combined \
    --min-events-basis raw --min-events-per-fs 100 --output-mode both --multiplicity-rule upstream40 \
    --keep-tail --cuts-from-report "$T/in/$(basename "$CUTS")" --peak-removal "$PR" "${EXTRA[@]}" \
    > "$T/logs/build_peak_${PR}.txt" 2>&1 || { tail -40 "$T/logs/build_peak_${PR}.txt"; exit 3; }
  grep -E "WARNING|Elapsed|Maximum resident" "$T/logs/build_peak_${PR}.txt" | tail -6
  note "build $VAR: peak removal $PR done"
done
SMOKE=(); [ "$MODE" = smoke ] && SMOKE=(--smoke)
python -u studies/cms_scale_variations_20261217/stage2/assemble_variation.py --var "$VAR" \
  --build-on "$T/build/peak_on" --build-off "$T/build/peak_off" \
  --data-uncropped "$T/in/fullrun_bumpnet.root" --data-cropped "$T/in/fullrun_bumpnet_cropped.root" \
  --old-table "$T/in/CMS_Run2016GH_data-prod2026-10-25_MC-build2026-11-29_tailskept2026-12-12_common_start_masses.csv" \
  --out "$T/deliv" "${SMOKE[@]}" > "$T/logs/assemble.txt" 2>&1 || { tail -40 "$T/logs/assemble.txt"; exit 4; }
cp "$T/build/peak_on/fullrun_build_report.json" "$T/deliv/side/$VAR/build_report_peak_on.json"
cp "$T/build/peak_off/fullrun_build_report.json" "$T/deliv/side/$VAR/build_report_peak_off.json"
cp "$T"/logs/*.txt "$T/deliv/side/$VAR/"
tar -cf "$OUTTAR.part" -C "$T/deliv" .
tar -tf "$OUTTAR.part" > /dev/null
mv "$OUTTAR.part" "$OUTTAR"
note "build $VAR: done, $(tar -tf "$OUTTAR" | grep -c '\.root$') ROOT files, ${SECONDS} s"
