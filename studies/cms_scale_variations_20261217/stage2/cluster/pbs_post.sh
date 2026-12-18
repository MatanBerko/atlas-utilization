#!/bin/bash
# Stage 2, step 4 of 4: checks (a-f, plots) and the final packing, after all 5 builds (afterok).
# Unpacks the 5 build tars and the delivered nominal (copies) on node-local disk, runs checks_stage2.py, then
# packs ONE tar per version with the 4 variation folders and SHA256SUMS.txt, plus one tar of check results.
# Writes only: $RUN/delivery/*.tar, $RUN/checks/checks_results.tar, a line in $RUN/STATUS.txt.
#PBS -N sv2_post
#PBS -q N
#PBS -m n
#PBS -j oe
#PBS -S /bin/bash
set -euo pipefail
RUN=${RUN:?}; S2=${S2:?}; COMMIT=${COMMIT:?}; MODE=${MODE:?}
# optional (18 Dec ST s-channel fix): PREV = folder with the previous delivery tars (read only); FACTOR = the factor.
# Then compose_fix.py checks the fix and keeps the previous bytes of every file whose content did not change.
PREV=${PREV:-}; FACTOR=${FACTOR:-}
A=/storage/agrp/berkom/atlas-utilization/work
T=${TMPDIR:?}/sv2p_${PBS_JOBID//[^A-Za-z0-9]/_}
case "$T" in /storage/*) echo "STOP: scratch $T is not node-local"; exit 2;; esac
note() { echo "$(date -u +%FT%TZ) $*" >> "$RUN/STATUS.txt"; echo "$*"; }
trap 'rc=$?; [ $rc -ne 0 ] && note "post: FAILED (exit $rc) on $(hostname)"; rm -rf -- "$T"' EXIT
for f in "$RUN/delivery/CMS_syst_scale_with_peakremoval.tar" "$RUN/delivery/CMS_syst_scale_no_peakremoval.tar" \
         "$RUN/checks/checks_results.tar"; do test ! -e "$f" || { echo "STOP: $f exists"; exit 2; }; done
mkdir -p "$T/home" "$T/b"
export HOME=$T/home XDG_CACHE_HOME=$T/home/.cache MPLCONFIGDIR=$T/home/.mpl PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
git clone -q "${BUNDLE:-$S2/scripts/sv2.bundle}" "$T/repo" -b feature/cms-scale-variations-20261217
git -C "$T/repo" checkout -q "$COMMIT"
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh
conda activate /storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline
S=$T/repo/studies/cms_scale_variations_20261217/stage2
note "post: started on $(hostname)"
VARS="GEN_muR_20_muF_10 GEN_muR_05_muF_10 GEN_muR_10_muF_20 GEN_muR_10_muF_05"
for V in nominal $VARS; do mkdir -p "$T/b/$V"; tar -xf "$RUN/builds/build_$V.tar" -C "$T/b/$V"; done
if [ "$MODE" = full ]; then
  python -u "$S/make_reference_layout.py" --a "$A" --s2-ref "$S2/ref" --out-with "$T/ref_with" --out-without "$T/ref_without"
  RW=$T/ref_with; RN=$T/ref_without; SM=()
else
  RW=$T/b/nominal/with_peakremoval/nominal; RN=$T/b/nominal/no_peakremoval/nominal; SM=(--smoke)
fi
set +e
python -u "$S/checks_stage2.py" --builds "$T/b" --ref-with "$RW" --ref-without "$RN" --out "$T/checks" "${SM[@]}" \
  > "$T/checks_log.txt" 2>&1
crc=$?
set -e
mkdir -p "$T/checks"; cp "$T/checks_log.txt" "$T/checks/"; tail -60 "$T/checks_log.txt"
# delivery: one folder per version with the 4 variations, SHA256SUMS.txt of every file in it
for top in with_peakremoval no_peakremoval; do
  mkdir -p "$T/deliv/$top"
  for V in $VARS; do mv "$T/b/$V/$top/$V" "$T/deliv/$top/$V"; done
done
frc=0
if [ -n "$PREV" ]; then
  mkdir -p "$T/prev"
  for top in with_peakremoval no_peakremoval; do tar -xf "$PREV/CMS_syst_scale_$top.tar" -C "$T/prev"; done
  set +e
  python -u "$S/compose_fix.py" --new "$T/deliv" --prev "$T/prev" --ref-with "$RW" --ref-without "$RN" \
    --factor "$FACTOR" --out "$T/checks/fix" > "$T/checks/fix_log.txt" 2>&1
  frc=$?
  set -e
  tail -30 "$T/checks/fix_log.txt"
fi
for top in with_peakremoval no_peakremoval; do
  (cd "$T/deliv/$top" && find . -type f ! -name SHA256SUMS.txt | sort | xargs sha256sum > SHA256SUMS.txt \
     && sha256sum -c --quiet SHA256SUMS.txt)
  echo "$top: $(find "$T/deliv/$top" -type f | wc -l) files, $(du -sh "$T/deliv/$top" | cut -f1)"
done
for V in nominal $VARS; do mkdir -p "$T/checks/side/$V"; cp -r "$T/b/$V/side/$V/." "$T/checks/side/$V/"; done
rm -rf -- "$T/checks/side/"*/bumpnet/*.root
mkdir -p "$RUN/delivery" "$RUN/checks"
for top in with_peakremoval no_peakremoval; do
  tar -cf "$RUN/delivery/CMS_syst_scale_$top.tar.part" -C "$T/deliv" "$top"
  mv "$RUN/delivery/CMS_syst_scale_$top.tar.part" "$RUN/delivery/CMS_syst_scale_$top.tar"
done
tar -cf "$RUN/checks/checks_results.tar.part" -C "$T" checks
mv "$RUN/checks/checks_results.tar.part" "$RUN/checks/checks_results.tar"
if [ -n "$PREV" ]; then [ $frc -eq 0 ] && note "post: FIX CHECKS PASS" || note "post: FIX CHECK FAILED"; [ $frc -ne 0 ] && crc=$frc; fi
if [ $crc -eq 0 ]; then note "post: ALL CHECKS PASS; delivery packed (2 tars) - CHAIN DONE"
else note "post: SOME CHECK FAILED (see checks_results.tar); delivery packed anyway for inspection"; fi
exit $crc
