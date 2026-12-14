#!/bin/bash
#PBS -m n
# Snakemake on WIPP, PHASE 1 (CPU, queue N): Snakemake runs INSIDE this job and executes the CPU steps of BumpNet's
# workflow (our copy workflow/analysis_wipp.smk) on this job's cores: smoothing (our robust driver), analytic functions,
# generation of the training / validation / 4 test sets, merging. Stops at the merged sets; phase 2 (GPU job) continues.
# Why inside a job: a PBS job cannot submit other jobs on WIPP (qsub from a compute node: "cannot connect to server
# pbs", tested 14 Dec), and a controller left running on the login node or wipp-ml2 is not wanted.
# Environment: smk_env.sh cpu (LCG_110_cuda + BumpNet add-on + Snakemake), nothing written to $HOME.
# Rerunning this job is safe: Snakemake only redoes what is missing or out of date.
set -u
T=/storage/agrp/berkom/bumpnet/work/snakemake_test_20261214; O=$T/ours; D=$T/run
CFG=${SMK_CONFIG:-$O/configs/cms_snakemake_1pct.yaml}
FILE_LIMIT=${FILE_LIMIT:-135400}   # STOP line 136,000 minus room for this run's new files (phase 1 + 2: ~600)
NCORES=${NCPUS:-16}
echo "phase 1 start $(date '+%F %T') host $(hostname) job ${PBS_JOBID:-none} cores $NCORES"

n=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}')
echo "files in /storage/agrp/berkom (lfs quota): $n (limit for starting: $FILE_LIMIT)"
if [ -z "$n" ] || [ "$n" -gt "$FILE_LIMIT" ]; then echo "STOP: file count too high or unknown"; exit 3; fi

t0=$(date +%s)
set +u   # the LCG and conda setup scripts read unset variables
source $O/scripts/smk_env.sh cpu
set -u
echo "environment ready after $(( $(date +%s) - t0 )) s"

# the workflow reads its input as <directory>/rebinned/NOSYS/rebinned.root: a link to the 13 Dec CMS file (read-only)
IN=/storage/agrp/berkom/bumpnet/input/CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_tailskept2026-12-12_mc_bumpnet_cropped.root
mkdir -p $D/rebinned/NOSYS
[ -e $D/rebinned/NOSYS/rebinned.root ] || ln -s $IN $D/rebinned/NOSYS/rebinned.root
ls -l $D/rebinned/NOSYS/rebinned.root

TARGETS="$D/merged/train/percent_with_signal_0.5 $D/merged/val/percent_with_signal_0.5"
for s in mc functions; do for p in 1.0 0.0; do TARGETS="$TARGETS $D/merged/test/$s/percent_with_signal_$p"; done; done

cd $T     # Snakemake's working directory: its bookkeeping goes to $T/.snakemake
/usr/bin/time -v -o $T/logs/phase1_time_${PBS_JOBID:-local}.txt \
  python -m snakemake -s $O/workflow/analysis_wipp.smk --configfile $CFG \
    --cores $NCORES --set-threads smooth=$NCORES generate=8 generate_test=8 \
    --rerun-incomplete --printshellcmds $TARGETS ${SMK_EXTRA:-}   # extra options AFTER the targets: -R takes several values and would swallow them
rc=$?
echo "snakemake exit code: $rc"
grep -E "Elapsed|User time|System time|Maximum resident" $T/logs/phase1_time_${PBS_JOBID:-local}.txt
echo "files in /storage/agrp/berkom now: $(lfs quota -u berkom /storage | tail -1 | awk '{print $6}')"
echo "phase 1 end $(date '+%F %T')"
exit $rc
