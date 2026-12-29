#!/bin/bash
#PBS -N bn_std_perf
#PBS -q N
#PBS -m n
# 29 DEC 2026, TRAINING ON SMOOTHED DATA: copy of the 14 Dec script of the same name. Differences: folder; called by
# job4_results.sh (not a job of its own), which gives RUN_DIR and OUT_DIR.
# The text below is the 14 Dec description.
#PBS -l select=1:ncpus=8:mem=120gb
#PBS -l io=25
#PBS -l walltime=12:00:00
#PBS -j oe
#PBS -o /storage/agrp/berkom/bumpnet/work/data_training_20261229/standard_performance_20261217/
# BumpNet's OWN standard performance step for the full run of 14 Dec 2026 (network seed 152430741, best_model.ckpt,
# epoch 498). It runs, unchanged and in the same order, the commands of the rules that BumpNet's
# snakemake/workflow/analysis.smk asks for in its `rule all` after training, which our full-run job 3 did not request:
#   mergeBN_generated -> validate_mergeBN_generated -> plot_generated   (for each test source: trainshapes, heldout)
#   predict_raw -> mergeBN_raw -> plot_raw                              (mode accepted, sys NOSYS)
# The command lines are those of our workflow copy workflow/analysis_wipp_full.smk (= BumpNet's, with BumpNet/ ->
# absolute code path and the config file of this run). Only the output root differs: the job writes into node-local
# scratch ($TMPDIR) instead of run/, so nothing in run/ is touched, and at the end ONE tar.gz of the plots, the BumpNet
# config copies and the summary log goes into this job's single new folder (file-count rule).
# Config: OUR run config cms_data_20261229.yaml lacks BumpNet's `plot` and `validateMergingBN` sections (we never ran
# these steps). make_config (below) writes a copy with those two sections taken WORD FOR WORD from BumpNet's
# configs/analysis.yaml, the file the normal workflow uses, with one change Matan chose on 17 Dec: plot.atlas_label
# set to null (BumpNet's default prints "ATLAS Simulation Internal, 13 TeV, 140 fb-1", wrong for CMS samples).
# Environment: shared conda env `common` (PyTorch 2.6), as BumpNet's own node scripts; no GPU needed (predict.py runs
# the network on the CPU). No writes to $HOME; no BumpNet file is modified (PYTHONDONTWRITEBYTECODE=1).
set -u
T=/storage/agrp/berkom/bumpnet/work/data_training_20261229
R=${RUN_DIR:-$T/run}                                   # read-only inputs
OUT=${OUT_DIR:?}       # the single new folder
B=/storage/agrp/berkom/bumpnet/BumpNet-main
SEED=152430741
CKPT=$R/BumpNetModel_$SEED/best_model.ckpt
FILE_STOP=${FILE_STOP:-135000}
JID=${PBS_JOBID:-local}; JID=${JID%%.*}
echo "start $(date '+%F %T') host $(hostname) job ${PBS_JOBID:-none}"

nfiles() { lfs quota -u berkom /storage | tail -1 | awk '{print $6}'; }
n0=$(nfiles); echo "files before: $n0 (stop line for starting: $FILE_STOP)"
if [ -z "$n0" ] || [ "$n0" -gt "$FILE_STOP" ]; then echo "STOP: file count too high or unknown"; exit 3; fi

W=${TMPDIR:?no TMPDIR}/std_perf_$JID; mkdir -p $W/home
trap 'rm -rf "$W"' EXIT
export HOME=$W/home XDG_CACHE_HOME=$W/home/.cache XDG_CONFIG_HOME=$W/home/.config MPLCONFIGDIR=$W/home/.mpl
export TORCH_HOME=$W/torch PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MPLBACKEND=Agg
set +u
source /usr/wipp/conda/24.5.0u/etc/profile.d/conda.sh
conda activate common
set -u
export LD_LIBRARY_PATH=${LD_LIBRARY_PATH:-}:/usr/local/conda/24.5.0u/envs/common/lib
echo "python $(python --version 2>&1), torch $(python -c 'import torch; print(torch.__version__)' 2>/dev/null)"
cd $W

# ---- run config: ours + BumpNet's plot / validateMergingBN sections ----
CFG=$W/bn_config_standard_performance.yaml
python - "$T/ours/configs/cms_data_20261229.yaml" "$B/configs/analysis.yaml" "$CFG" <<'PY'
import sys, copy, hashlib, yaml
ours_p, bn_p, dst = sys.argv[1:]
ours = yaml.safe_load(open(ours_p)); bn = yaml.safe_load(open(bn_p))
for k in ('plot', 'validateMergingBN'):
    assert k not in ours, k
    ours[k] = copy.deepcopy(bn[k])
ours['plot']['atlas_label'] = None
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
with open(dst, 'w') as f:
    f.write(f'# RUN COPY of {ours_p} (md5 {md5(ours_p)}) for the standard performance step, 17 Dec 2026.\n'
            f'# Added: sections plot and validateMergingBN copied from {bn_p} (md5 {md5(bn_p)});\n'
            f'# one change: plot.atlas_label null (Matan, 17 Dec). Nothing else differs.\n')
    yaml.safe_dump(ours, f, sort_keys=False)
print('config written', dst)
PY

declare -A RC
run() {  # run <label> <command...>: prints the exact command, its time and exit code; keeps going on failure
    local lab=$1; shift
    echo; echo "===== $lab  $(date '+%F %T')"; echo "+ $*"
    local t=$(date +%s)
    "$@" 2>&1 | tr '\r' '\n' | grep -v -E '[0-9]+/[0-9]+ \[[0-9:]+<'
    RC[$lab]=${PIPESTATUS[0]}
    echo "----- $lab exit ${RC[$lab]} after $(( $(date +%s) - t )) s"
}

# ---- generated test sets (rules mergeBN_generated, validate_mergeBN_generated, plot_generated) ----
for S in trainshapes heldout; do
  for P in 1.0 0.0; do
    run mergeBN_generated_${S}_$P python3 $B/ml_scripts/mergeBNoutput.py --config $CFG \
        --output_dir $W/prediction/test/$S/percent_with_signal_$P --input_dirs $R/prediction_$SEED/test/$S/percent_with_signal_$P
  done
  run validate_mergeBN_generated_$S python3 $B/plotting/validate_merging_BN.py --config $CFG --output_dir $W/validateMerging/generated/$S/ \
      --predictions_S $R/prediction_$SEED/test/$S/percent_with_signal_1.0 --predictions_merge_S $W/prediction/test/$S/percent_with_signal_1.0 \
      --predictions_B $R/prediction_$SEED/test/$S/percent_with_signal_0.0 --predictions_merge_B $W/prediction/test/$S/percent_with_signal_0.0 \
      --input_dir_S $R/merged/test/$S/percent_with_signal_1.0 --input_dir_B $R/merged/test/$S/percent_with_signal_0.0
  run plot_generated_$S python3 $B/plotting/plot.py --config $CFG \
      --bkg_input_dir $R/merged/test/$S/percent_with_signal_0.0 --bkg_prediction_dir $W/prediction/test/$S/percent_with_signal_0.0 \
      --sig_input_dir $R/merged/test/$S/percent_with_signal_1.0 --sig_prediction_dir $W/prediction/test/$S/percent_with_signal_1.0 \
      --output_dir $W/plots/BumpNet/generated/$S/
done

# ---- smoothed CMS MC, accepted, NOSYS (rules predict_raw, mergeBN_raw, plot_raw) ----
run predict_raw_accepted_NOSYS python3 $B/ml_scripts/predict.py --config $CFG --input_dirs $R/smoothed/NOSYS \
    --output_dirs $W/prediction_$SEED/accepted/NOSYS --checkpoint_path $CKPT
run mergeBN_raw_accepted_NOSYS python3 $B/ml_scripts/mergeBNoutput.py --config $CFG \
    --output_dir $W/prediction/accepted/NOSYS --input_dirs $W/prediction_$SEED/accepted/NOSYS
run plot_raw_accepted_NOSYS python3 $B/plotting/plot.py --config $CFG --bkg_input_dir $R/smoothed/NOSYS \
    --bkg_prediction_dir $W/prediction/accepted/NOSYS --output_dir $W/plots/BumpNet/accepted/NOSYS

echo; echo "===== summary of exit codes"
for k in "${!RC[@]}"; do echo "$k ${RC[$k]}"; done | sort | tee $W/exit_codes.txt
echo "files written:"; (cd $W && find plots validateMerging -type f | sort | awk -F/ '{d=$1"/"$2"/"$3"/"$4; c[d]++} END{for(d in c) print "  ", c[d], d}')

# ---- save: ONE tar.gz with plots, validation plots, BumpNet's config copies, the run config, exit codes ----
tar czf $OUT/standard_performance_plots_$JID.tar.gz -C $W plots validateMerging bn_config_standard_performance.yaml exit_codes.txt \
    $(cd $W && find prediction prediction_$SEED -name config.yaml 2>/dev/null)
ls -la $OUT
echo "files after: $(nfiles)"
echo "end $(date '+%F %T')"
bad=0; for k in "${!RC[@]}"; do [ "${RC[$k]}" = 0 ] || bad=1; done
exit $bad
