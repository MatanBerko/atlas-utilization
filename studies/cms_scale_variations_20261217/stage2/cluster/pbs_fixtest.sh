#!/bin/bash
# ST s-channel fix, quick test (18 Dec 2026): on node-local disk only, build record 64635 alone (smoke) for one
# variation with and without --scale-weight-correction, and check new = FACTOR x old (values) and FACTOR^2 x old
# (variances) in every histogram; check the builder refuses the option without --weight-variation.
# Reads the full run's read tars (read only). Writes nothing on /storage except its PBS log.
#PBS -q N
#PBS -m n
#PBS -j oe
#PBS -S /bin/bash
set -euo pipefail
S2=${S2:?}; COMMIT=${COMMIT:?}; FACTOR=${FACTOR:?}; BUNDLE=${BUNDLE:?}
A=/storage/agrp/berkom/atlas-utilization/work
T=${TMPDIR:?}/sv2t_${PBS_JOBID//[^A-Za-z0-9]/_}
case "$T" in /storage/*) echo "STOP: scratch $T is not node-local"; exit 2;; esac
trap 'rm -rf -- "$T"' EXIT
mkdir -p "$T/home" "$T/in"
export HOME=$T/home XDG_CACHE_HOME=$T/home/.cache MPLCONFIGDIR=$T/home/.mpl PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
git clone -q "$BUNDLE" "$T/repo" -b feature/cms-scale-variations-20261217
git -C "$T/repo" checkout -q "$COMMIT"
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh
conda activate /storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline
cd "$T/repo"
REG=$A/mcexp_20261103/full/registry/cms_mc_normalisation_v6.json
CUTS=$A/tails_rebuild_20261212/mc_build/tails_mc_report.json
cp "$REG" "$CUTS" "$T/in/"
for t in "$S2"/full/read/read_*.tar; do
  tar -tf "$t" | grep -q '^runs/record64635/' && tar -xf "$t" -C "$T" --wildcards 'runs/record64635/*'
done
echo "unpacked $(find "$T/runs" -name job_metadata.json | wc -l) files of 64635"
B=studies/cms_mc_weights_v3/deliver/build_mc_delivery.py
COMMON=(--runs-dir "$T/runs" --registry "$T/in/$(basename "$REG")" --out-prefix t --peak-on weighted
        --peak-scope combined --min-events-basis raw --min-events-per-fs 100 --output-mode both
        --multiplicity-rule upstream40 --keep-tail --cuts-from-report "$T/in/$(basename "$CUTS")" --smoke-test)
V=GEN_muR_20_muF_10
python -u $B "${COMMON[@]}" --out-dir "$T/old" --scratch-dir "$T/s1" --weight-variation $V > "$T/old.log" 2>&1
python -u $B "${COMMON[@]}" --out-dir "$T/new" --scratch-dir "$T/s2" --weight-variation $V \
  --scale-weight-correction "64635=$FACTOR" > "$T/new.log" 2>&1
grep -E "correction|norm=" "$T/new.log" | head -3
set +e
python -u $B "${COMMON[@]}" --out-dir "$T/nom" --scratch-dir "$T/s3" --scale-weight-correction "64635=$FACTOR" \
  > "$T/nom.log" 2>&1; nrc=$?
set -e
echo "nominal with the option: exit $nrc (must be 2, refused): $(tail -1 "$T/nom.log")"
python - "$T/old/t_record64635_mc.root" "$T/new/t_record64635_mc.root" "$FACTOR" "$T/new/fullrun_build_report.json" "$T/new" <<'PY'
import sys, json, glob, numpy as np, uproot
old, new, f = uproot.open(sys.argv[1]), uproot.open(sys.argv[2]), float(sys.argv[3])
ko, kn = set(old.keys(cycle=False)), set(new.keys(cycle=False))
assert ko == kn and ko, (len(ko), len(kn))
worst = 0.0
for k in ko:
    a, b = old[k], new[k]
    assert np.array_equal(a.axis().edges(), b.axis().edges())
    va, vb = a.values(flow=True), b.values(flow=True)
    sa, sb = a.variances(flow=True), b.variances(flow=True)
    worst = max(worst, float(np.max(np.abs(vb - f * va) / np.maximum(np.abs(vb), 1e-300))),
                float(np.max(np.abs(sb - f * f * sa) / np.maximum(np.abs(sb), 1e-300))))
    assert a.member("fEntries") == b.member("fEntries")
tot_o = sum(old[k].values().sum() for k in ko); tot_n = sum(new[k].values().sum() for k in ko)
rep = json.load(open(glob.glob(sys.argv[5] + "/*build_report.json")[0]))
print(f"histograms {len(ko)}; worst relative deviation from factor scaling {worst:.2e}; total ratio new/old {tot_n/tot_o!r}")
print("report options:", rep["options"].get("scale_weight_corrections"), "applied:", rep.get("scale_weight_corrections_applied"),
      "sample plan factor:", rep["samples"]["64635"]["scale_variation"].get("correction_factor"))
assert worst < 1e-12
print("FIXTEST PASS")
PY
[ $nrc -eq 2 ] && echo "FIXTEST REFUSAL PASS"
