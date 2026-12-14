#!/bin/bash
#PBS -m n
# R-seed repeatability check (14 Dec 2026), queue N, 10 cores. Smooths the same 10 CMS MC histograms (GPR fits;
# lists/rseed_test_10_histograms.txt) four times with our driver smooth_robust_seeded.py, all outputs in node-local
# scratch (deleted at job end; nothing on /storage except the result files below):
#   A: R seeded per histogram, 10 workers      B: R seeded per histogram, 3 workers (other worker assignment)
#   C: R NOT seeded (13 Dec behaviour), 10 w.  D: R NOT seeded, 10 workers
# Expected: A and B bit-identical; C and D differ (control: shows the comparison can see the R randomness).
# Results: $T/results/rseed_test_<job>.log is the PBS log; JSON files rseed_<pair>_<job>.json.
set -u
T=/storage/agrp/berkom/bumpnet/work/full_20261214; O=$T/ours
BN=/storage/agrp/berkom/bumpnet/BumpNet-main
IN=/storage/agrp/berkom/bumpnet/input/CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_tailskept2026-12-12_mc_bumpnet_cropped.root
JID=${PBS_JOBID:-local}; JID=${JID%%.*}
echo "rseed test start $(date '+%F %T') host $(hostname) job $JID"
set +u; source /storage/agrp/berkom/bumpnet/ours/scripts/bn_env.sh; set -u
mkdir -p $T/results
for run in A B C D; do
  python - "$O/configs/cms_full_20261214.yaml" "$BN_SCR/cfg_$run.yaml" "$IN" "$BN_SCR/run_$run" <<'PY'
import sys, yaml
src, dst, inp, out = sys.argv[1:]
c = yaml.safe_load(open(src)); c['smooth']['input_path'] = inp; c['smooth']['output_dir'] = out
yaml.safe_dump(c, open(dst, 'w'), sort_keys=False)
PY
  mkdir -p $BN_SCR/run_$run
done
L=$O/lists/rseed_test_10_histograms.txt
t0=$(date +%s)
python $O/scripts/smooth_robust_seeded.py $BN $BN_SCR/cfg_A.yaml --only $L --pool 10 --no-plots
python $O/scripts/smooth_robust_seeded.py $BN $BN_SCR/cfg_B.yaml --only $L --pool 3  --no-plots
python $O/scripts/smooth_robust_seeded.py $BN $BN_SCR/cfg_C.yaml --only $L --pool 10 --no-plots --no-r-seed
python $O/scripts/smooth_robust_seeded.py $BN $BN_SCR/cfg_D.yaml --only $L --pool 10 --no-plots --no-r-seed
echo "4 smoothing runs took $(( $(date +%s) - t0 )) s"
python $O/scripts/compare_smoothing_runs.py $BN_SCR/run_A $BN_SCR/run_B "seeded A (10 workers) vs seeded B (3 workers)" $T/results/rseed_AB_$JID.json
python $O/scripts/compare_smoothing_runs.py $BN_SCR/run_C $BN_SCR/run_D "unseeded C vs unseeded D (control)" $T/results/rseed_CD_$JID.json
python $O/scripts/compare_smoothing_runs.py $BN_SCR/run_A $BN_SCR/run_C "seeded A vs unseeded C (information)" $T/results/rseed_AC_$JID.json
cp $BN_SCR/run_A/rseed_per_histogram.txt $T/results/rseed_per_histogram_runA_$JID.txt
echo "rseed test end $(date '+%F %T')"
