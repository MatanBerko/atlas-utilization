#!/bin/bash
#PBS -m n
# FULL RUN 14 Dec 2026, JOB 2 (queue N, CPU, afterok on job 1): checks of the generated data before training.
# Runs scripts/check_full_run.py; its exit code is this job's exit code, so if ANY check fails, job 3 (training,
# afterok on this job) never starts. Results: run/checks/checks_result.txt (readable) and checks_result.json.
set -u
T=/storage/agrp/berkom/bumpnet/work/full_20261214; O=$T/ours; D=$T/run
JID=${PBS_JOBID:-local}; JID=${JID%%.*}
echo "checks start $(date '+%F %T') host $(hostname) job ${PBS_JOBID:-none}"
echo "files in /storage/agrp/berkom (lfs quota): $(lfs quota -u berkom /storage | tail -1 | awk '{print $6}')"
set +u; source /storage/agrp/berkom/bumpnet/ours/scripts/bn_env.sh; set -u
/usr/bin/time -v -o $T/logs/checks_time_$JID.txt python $O/scripts/check_full_run.py --run_dir $D --lists_dir $O/lists ${CHECK_EXTRA:-}
rc=$?
echo "check_full_run.py exit code: $rc ($([ $rc -eq 0 ] && echo 'all checks passed' || echo 'CHECK FAILED: training will not start'))"
grep -E "Elapsed|Maximum resident" $T/logs/checks_time_$JID.txt
echo "checks end $(date '+%F %T')"
exit $rc
