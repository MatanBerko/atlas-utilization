#!/bin/bash
#PBS -m n
# 29 DEC 2026, TRAINING ON SMOOTHED DATA: copy of the 14 Dec script of the same name. Differences: folder, input = the DATA
# histograms (stage 1 input), guard.sh, a check that the settings equal 14 Dec, file limit 134,900.
# The text below is the 14 Dec description.
# FULL RUN 14 Dec 2026, CPU part (queue N). Snakemake runs INSIDE this job (tested layout of the 14 Dec Snakemake test;
# a PBS job cannot submit jobs on WIPP) with our workflow copy workflow/analysis_wipp_full.smk and the one config file
# configs/cms_data_20261229.yaml. Copy of studies/snakemake_test_20261214/scripts/job_smk_phase1_cpu.sh, adapted:
#   MODE=prep  (submitted by hand BEFORE the launch): smoothing (seeded driver) + hold-out split only, so the accepted
#              shapes and the hold-out lists exist and can be committed before anything else runs.
#   MODE=full  (JOB 1 of the launch): the whole CPU chain: smoothing and hold-out (already done by prep, so Snakemake
#              finds them up to date and skips them), functions, generation of training / validation / 4 test sets,
#              merging; THEN scripts/provenance_and_prune.py: records the combination partners of every merged
#              histogram, verifies every merged set against its pieces (value for value) and only then deletes the
#              per-piece generation folders (allowed by Matan for verified merges; saves ~900 files).
#   Exit code non-zero if Snakemake or the verification fails -> job 2 (afterok) and job 3 never start.
# Changes against the 14 Dec job script: paths (new folder full_20261214), targets, MODE, the prune step, the
# start-of-job file guard (FILE_LIMIT 134,700 = STOP line 136,000 minus ~1,300 for this job's peak), and the
# Snakemake output is filtered (generation progress bars) into logs/phase1_<MODE>_snakemake_<job>.log.
# Environment: smk_env.sh cpu (LCG_110_cuda + BumpNet add-on + Snakemake), nothing written to $HOME.
set -u
T=/storage/agrp/berkom/bumpnet/work/data_training_20261229; O=$T/ours; D=$T/run
CFG=${SMK_CONFIG:-$O/configs/cms_data_20261229.yaml}
MODE=${MODE:-full}
FILE_LIMIT=${FILE_LIMIT:-134900}
NCORES=${NCPUS:-40}
JID=${PBS_JOBID:-local}; JID=${JID%%.*}
echo "phase 1 ($MODE) start $(date '+%F %T') host $(hostname) job ${PBS_JOBID:-none} cores $NCORES"

source $O/scripts/guard.sh $FILE_LIMIT

t0=$(date +%s)
set +u   # the LCG and conda setup scripts read unset variables
source $O/scripts/smk_env.sh cpu
set -u
echo "environment ready after $(( $(date +%s) - t0 )) s"

# the workflow reads its input as <directory>/rebinned/NOSYS/rebinned.root: a link to the 13 Dec delivery's summed,
# cropped CMS MC (copy in input/, SHA-256 identical to CMS_delivary_13_Dec/BumpNet/; opened read-only)
IN=$GD
python $O/scripts/compare_config.py /storage/agrp/berkom/bumpnet/work/full_20261214/ours/configs/cms_full_20261214.yaml $O/configs/cms_data_20261229.yaml || exit 9
mkdir -p $D/rebinned/NOSYS
[ -e $D/rebinned/NOSYS/rebinned.root ] || ln -s $IN $D/rebinned/NOSYS/rebinned.root
ls -l $D/rebinned/NOSYS/rebinned.root

if [ "$MODE" = prep ]; then
  TARGETS="$D/holdout/train_pool/NOSYS $D/holdout/heldout/NOSYS"
else
  TARGETS="$D/merged/train/percent_with_signal_1.0 $D/merged/val/percent_with_signal_1.0"
  for s in trainshapes heldout; do for p in 1.0 0.0; do TARGETS="$TARGETS $D/merged/test/$s/percent_with_signal_$p"; done; done
fi

# keep non-progress lines and the 0%/100% progress lines only (tqdm uses \r), each with a time stamp
stamp() { gawk 'BEGIN{RS="[\r\n]"} { if ($0 ~ /[0-9]+\/[0-9]+ \[/ && $0 !~ / 0%\|/ && $0 !~ /100%\|/) next; print strftime("%F %T"), $0; fflush() }'; }
SLOG=$T/logs/phase1_${MODE}_snakemake_$JID.log
echo "Snakemake output (filtered): $SLOG"
cd $T     # Snakemake's working directory: its bookkeeping goes to $T/.snakemake
/usr/bin/time -v -o $T/logs/phase1_${MODE}_time_$JID.txt \
  python -m snakemake -s $O/workflow/analysis_wipp_full.smk --configfile $CFG \
    --cores $NCORES --set-threads smooth=$NCORES generate=$NCORES generate_test=$NCORES \
    --rerun-incomplete --printshellcmds $TARGETS ${SMK_EXTRA:-} 2>&1 | stamp > $SLOG   # extra options AFTER the targets
rc=${PIPESTATUS[0]}
echo "snakemake exit code: $rc"; tail -5 $SLOG
grep -E "Elapsed|User time|System time|Maximum resident" $T/logs/phase1_${MODE}_time_$JID.txt

if [ "$MODE" = full ] && [ $rc -eq 0 ]; then
  echo "===== provenance, verification of the merged sets, pruning of per-piece folders $(date '+%F %T')"
  echo "files before pruning: $(lfs quota -u berkom /storage | tail -1 | awk '{print $6}')"
  python $O/scripts/provenance_and_prune.py --run_dir $D --prune
  rc=$?
  echo "provenance/prune exit code: $rc"
fi
if [ "$MODE" = prep ] && [ $rc -eq 0 ]; then
  for s in train_pool heldout; do echo "$s: $(wc -l < $D/holdout/$s/NOSYS/names.txt) shapes"; done
fi
echo "files in /storage/agrp/berkom now: $(lfs quota -u berkom /storage | tail -1 | awk '{print $6}')"
echo "phase 1 ($MODE) end $(date '+%F %T')"
exit $rc
