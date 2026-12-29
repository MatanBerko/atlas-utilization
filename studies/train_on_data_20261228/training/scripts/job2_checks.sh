#!/bin/bash
#PBS -m n
# 29 DEC 2026, TRAINING ON SMOOTHED DATA: copy of the 14 Dec script of the same name. Differences: folder, guard.sh, comparison with stage 1.
# The text below is the 14 Dec description.
# FULL RUN 14 Dec 2026, JOB 2 (queue N, CPU, afterok on job 1): checks of the generated data before training.
# Runs scripts/check_full_run.py; its exit code is this job's exit code, so if ANY check fails, job 3 (training,
# afterok on this job) never starts. Results: run/checks/checks_result.txt (readable) and checks_result.json.
set -u
T=/storage/agrp/berkom/bumpnet/work/data_training_20261229; O=$T/ours; D=$T/run
JID=${PBS_JOBID:-local}; JID=${JID%%.*}
echo "checks start $(date '+%F %T') host $(hostname) job ${PBS_JOBID:-none}"
source $O/scripts/guard.sh 135000
set +u; source /storage/agrp/berkom/bumpnet/ours/scripts/bn_env.sh; set -u
/usr/bin/time -v -o $T/logs/checks_time_$JID.txt python $O/scripts/check_full_run.py --run_dir $D --lists_dir $O/lists --stage1 /storage/agrp/berkom/bumpnet/work/data_smoothing_20261228/run_5961254/data_smoothed.npz ${CHECK_EXTRA:-}
rc=$?
echo "check_full_run.py exit code: $rc ($([ $rc -eq 0 ] && echo 'all checks passed' || echo 'CHECK FAILED: training will not start'))"
grep -E "Elapsed|Maximum resident" $T/logs/checks_time_$JID.txt
echo "checks end $(date '+%F %T')"
exit $rc
