#!/bin/bash
#PBS -m n
# Snakemake on WIPP: CHECK job (queue N, 1 core, minutes). Runs a DRY RUN (snakemake -n: shows what would be run and
# why, runs nothing) over the WHOLE chain (phase 1 + phase 2 targets), then Snakemake's per-file summary.
# Used before the real run (is the workflow valid?) and after it (is everything up to date? what would a change redo?).
# Extra Snakemake options via SMK_EXTRA, e.g. qsub -v SMK_EXTRA="-R <one output>" shows what forcing one step would redo.
set -u
T=/storage/agrp/berkom/bumpnet/work/snakemake_test_20261214; O=$T/ours; D=$T/run
CFG=${SMK_CONFIG:-$O/configs/cms_snakemake_1pct.yaml}
echo "check start $(date '+%F %T') host $(hostname) job ${PBS_JOBID:-none}; SMK_EXTRA='${SMK_EXTRA:-}'"
echo "files in /storage/agrp/berkom (lfs quota): $(lfs quota -u berkom /storage | tail -1 | awk '{print $6}')"
t0=$(date +%s)
set +u   # the LCG and conda setup scripts read unset variables
source $O/scripts/smk_env.sh cpu
set -u
echo "environment ready after $(( $(date +%s) - t0 )) s"
TARGETS="$D/prediction/accepted/NOSYS"
for s in mc functions; do for p in 1.0 0.0; do TARGETS="$TARGETS $D/prediction/test/$s/percent_with_signal_$p"; done; done
cd $T
echo "===== dry run"
python -m snakemake -s $O/workflow/analysis_wipp.smk --configfile $CFG --cores 16 -n \
    $TARGETS ${SMK_EXTRA:-} 2>&1   # extra options AFTER the targets: -R takes several values and would swallow them
echo "dry run exit code: $?"
if [ "${SMK_SUMMARY:-1}" = 1 ] && [ -d $T/.snakemake ]; then
    echo "===== summary (status per output)"
    python -m snakemake -s $O/workflow/analysis_wipp.smk --configfile $CFG --cores 1 --summary $TARGETS 2>&1
fi
echo "check end $(date '+%F %T')"
