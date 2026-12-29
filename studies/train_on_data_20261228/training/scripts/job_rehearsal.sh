#!/bin/bash
#PBS -m n
# 29 DEC 2026, TRAINING ON SMOOTHED DATA: copy of the 14 Dec script of the same name. Differences: folder, data input, guard.sh, and
# job 4 (job4_results.sh) is rehearsed as well.
# The text below is the 14 Dec description.
# REHEARSAL of jobs 1 and 2 at 2% size, BEFORE the real launch (14 Dec 2026). Queue N, 16 cores. Everything is written
# to node-local scratch ($TMPDIR, deleted at job end); only a few result files are copied to results/mini_rehearsal/.
# What it exercises, with the real workflow copy, scripts and the run's real smoothed shapes (copied, read-only):
#   the new rule holdout (must give the committed lists), rule function on the training pool, generation with shape
#   combination for training / validation / "trainshapes" test sets and nominal held-out test sets, merging;
#   provenance_and_prune.py (verification + pruning); check_full_run.py (sizes with --train_size 30000, 10% tolerance
#   for the rounding of small pieces); a Snakemake dry run of the job-3 targets AFTER pruning (must plan training +
#   4 predictions only, no regeneration); prediction of the 4 mini test sets with the 14 Dec small network
#   (CPU, shared 'common' env) and evaluate_bumpnet.py with the provenance (MC / function / combination categories).
set -u
T=/storage/agrp/berkom/bumpnet/work/data_training_20261229; O=$T/ours; D=$T/run
BN=/storage/agrp/berkom/bumpnet/BumpNet-main
CKPT=/storage/agrp/berkom/bumpnet/work/cms_20261214/gpu_train/model/BumpNetModel/best_model.ckpt
JID=${PBS_JOBID:-local}; JID=${JID%%.*}
NCORES=${NCPUS:-16}
R=$T/results/mini_rehearsal; mkdir -p $R
source $O/scripts/guard.sh 135000
echo "rehearsal start $(date '+%F %T') host $(hostname) job $JID"
set +u; source $O/scripts/smk_env.sh cpu; set -u
M=$SMK_SCR/mini; mkdir -p $M/run/rebinned/NOSYS $M/run/smoothed
ln -s $GD $M/run/rebinned/NOSYS/rebinned.root
sleep 2; cp -r $D/smoothed/NOSYS $M/run/smoothed/NOSYS
python - "$O/configs/cms_data_20261229.yaml" "$M/mini.yaml" "$M/run" "$NCORES" <<'PY'
import sys, yaml
src, dst, run, nc = sys.argv[1:]
c = yaml.safe_load(open(src))
c.update({'directory': run, 'bn_config': dst, 'n_parallel': 10, 'train_size': 30000})
c['generate']['pool'] = int(nc)
c['predict']['num_workers'] = 2
yaml.safe_dump(c, open(dst, 'w'), sort_keys=False)
PY
TARGETS="$M/run/merged/train/percent_with_signal_1.0 $M/run/merged/val/percent_with_signal_1.0"
for s in trainshapes heldout; do for p in 1.0 0.0; do TARGETS="$TARGETS $M/run/merged/test/$s/percent_with_signal_$p"; done; done
cd $M
python -m snakemake -s $O/workflow/analysis_wipp_full.smk --configfile $M/mini.yaml --cores $NCORES \
   --set-threads smooth=$NCORES generate=$NCORES generate_test=$NCORES --rerun-incomplete --printshellcmds $TARGETS 2>&1 \
   | gawk 'BEGIN{RS="[\r\n]"} { if ($0 ~ /[0-9]+\/[0-9]+ \[/ && $0 !~ /100%\|/) next; print }' > $M/smk.log
rc=${PIPESTATUS[0]}; echo "snakemake exit code $rc"; grep -E "steps \(|Error|error|Shape combination|^rule |Repeated each" $M/smk.log | head -80
cp $M/smk.log $R/snakemake_mini.log
for s in train_pool heldout; do cmp $M/run/holdout/$s/NOSYS/names.txt $O/lists/${s}_names.txt && echo "hold-out list $s: identical to the committed list"; done
python $O/scripts/provenance_and_prune.py --run_dir $M/run --prune; echo "provenance/prune exit code $?"
cp $M/run/provenance/provenance_summary.json $R/
ls $M/run/generated/*/ $M/run/generated/test/*/ 2>&1 | head
python $O/scripts/check_full_run.py --run_dir $M/run --lists_dir $O/lists --stage1 /storage/agrp/berkom/bumpnet/work/data_smoothing_20261228/run_5961254/data_smoothed.npz --train_size 30000 --size_tol 0.10; echo "checks exit code $?"
cp $M/run/checks/checks_result.txt $M/run/checks/checks_result.json $R/
echo "===== dry run of the job-3 targets after pruning"
PT=""; for s in trainshapes heldout; do for p in 1.0 0.0; do PT="$PT $M/run/prediction_152430741/test/$s/percent_with_signal_$p"; done; done
python -m snakemake -s $O/workflow/analysis_wipp_full.smk --configfile $M/mini.yaml --cores 8 -n $PT 2>&1 | tee $R/dryrun_job3_after_prune.log | grep -E "^rule |Job stats|^[a-z_]+ +[0-9]+$|total|Nothing"
echo "===== prediction with the 14 Dec small network (CPU, common env) and evaluation"
env -i HOME=$SMK_SCR/home TMPDIR=${TMPDIR:-/tmp} PATH=/usr/bin:/bin bash $O/scripts/rehearsal_predict.sh $M $CKPT $BN
echo "===== job 4 itself, on the small samples, with the small network standing in for the new one"
env -i TMPDIR=${TMPDIR:-/tmp} HOME=/nonexistent PATH=/usr/bin:/bin PBS_JOBID=${JID}_r RUN_DIR=$M/run OUT_DIR=$M/final LABEL="REHEARSAL ONLY, small 14 Dec network" bash $O/scripts/job4_results.sh > $R/job4.log 2>&1; echo "job 4 exit code $?"; tail -40 $R/job4.log
cp $M/final/comparison/summary.txt $R/job4_summary.txt; ls -R $M/final | head -60
echo "rehearsal end $(date '+%F %T')"
