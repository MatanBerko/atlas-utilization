#!/bin/bash
#PBS -m n
# 29 DEC 2026, TRAINING ON SMOOTHED DATA: copy of the 14 Dec script of the same name. Differences: folder, guard.sh.
# The text below is the 14 Dec description.
# FULL RUN 14 Dec 2026: DRY RUN (snakemake -n: shows what would run and why, runs nothing) over the whole chain:
# job-1 targets (6 merged sets) and job-3 targets (4 predictions of the one network). Queue N, 1 core, minutes.
# Copy of studies/snakemake_test_20261214/scripts/job_smk_check.sh with the new paths and targets.
set -u
T=/storage/agrp/berkom/bumpnet/work/data_training_20261229; O=$T/ours; D=$T/run
CFG=${SMK_CONFIG:-$O/configs/cms_data_20261229.yaml}
echo "dry run start $(date '+%F %T') host $(hostname) job ${PBS_JOBID:-none}; SMK_EXTRA='${SMK_EXTRA:-}'"
source $O/scripts/guard.sh 135000
set +u; source $O/scripts/smk_env.sh cpu; set -u
TARGETS="$D/merged/train/percent_with_signal_1.0 $D/merged/val/percent_with_signal_1.0"
for s in trainshapes heldout; do for p in 1.0 0.0; do
  TARGETS="$TARGETS $D/merged/test/$s/percent_with_signal_$p $D/prediction_152430741/test/$s/percent_with_signal_$p"; done; done
cd $T
python -m snakemake -s $O/workflow/analysis_wipp_full.smk --configfile $CFG --cores 40 -n --printshellcmds \
    $TARGETS ${SMK_EXTRA:-} 2>&1
echo "dry run exit code: $?"
echo "dry run end $(date '+%F %T')"
