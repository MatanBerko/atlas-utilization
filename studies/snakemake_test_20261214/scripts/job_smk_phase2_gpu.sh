#!/bin/bash
#PBS -m n
# Snakemake on WIPP, PHASE 2 (GPU job, queue gpu, submitted from wipp-ml2): Snakemake runs INSIDE this job and executes
# the rest of BumpNet's workflow on this job's GPU and cores: training of the network(s), prediction on the 4 test sets
# and on the smoothed MC, and the ensemble merging of the predictions (mergeBNoutput; trivial with one network).
# Normally submitted together with phase 1, with "-W depend=afterok:<phase 1 job>", so it starts when phase 1 succeeded.
# If phase 1 outputs were missing, Snakemake would run those CPU steps here too (slower, and in the wrong environment
# for smoothing), so always run phase 1 first.
# Environment: smk_env.sh gpu (shared 'common' env + Snakemake), nothing written to $HOME.
# The GPU: BumpNet's train.py sets CUDA_VISIBLE_DEVICES from the config value train.cuda_visible_devices ('0' by
# default), which could address another job's GPU. So this job writes a RUN COPY of the config with the GPU PBS
# assigned and gives it to the workflow as bn_config (kept in logs/ for the record). Snakemake does not treat this as a
# change of the earlier steps (it compares the rules' command templates, not the filled-in paths).
set -u
T=/storage/agrp/berkom/bumpnet/work/snakemake_test_20261214; O=$T/ours; D=$T/run
CFG=${SMK_CONFIG:-$O/configs/cms_snakemake_1pct.yaml}
FILE_LIMIT=${FILE_LIMIT:-135700}
NCORES=${NCPUS:-8}
JID=${PBS_JOBID:-local}; JID=${JID%%.*}
echo "phase 2 start $(date '+%F %T') host $(hostname) job ${PBS_JOBID:-none} cores $NCORES"

n=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}')
echo "files in /storage/agrp/berkom (lfs quota): $n (limit for starting: $FILE_LIMIT)"
if [ -z "$n" ] || [ "$n" -gt "$FILE_LIMIT" ]; then echo "STOP: file count too high or unknown"; exit 3; fi

t0=$(date +%s)
set +u   # the LCG and conda setup scripts read unset variables
source $O/scripts/smk_env.sh gpu
set -u
echo "environment ready after $(( $(date +%s) - t0 )) s"
echo "CUDA_VISIBLE_DEVICES from PBS: '${CUDA_VISIBLE_DEVICES:-}'"
nvidia-smi -L 2>/dev/null || echo "(no GPU visible)"

RUNCFG=$T/logs/bn_config_phase2_$JID.yaml
python - "$CFG" "$RUNCFG" <<'PY'
import os, sys, yaml
src, dst = sys.argv[1:]
text = open(src).read()
c = yaml.safe_load(text)
gpu = os.environ.get('CUDA_VISIBLE_DEVICES') or '0'
c['train']['cuda_visible_devices'] = gpu
c['bn_config'] = dst
with open(dst, 'w') as f:
    f.write(f'# RUN COPY of {src}, written by job_smk_phase2_gpu.sh: only train.cuda_visible_devices (= {gpu}, from PBS)\n'
            f'# and bn_config differ.\n')
    yaml.safe_dump(c, f, sort_keys=False)
print('run config', dst, 'cuda_visible_devices', gpu)
PY

TARGETS="$D/prediction/accepted/NOSYS"
for s in mc functions; do for p in 1.0 0.0; do TARGETS="$TARGETS $D/prediction/test/$s/percent_with_signal_$p"; done; done

cd $T
/usr/bin/time -v -o $T/logs/phase2_time_$JID.txt \
  python -m snakemake -s $O/workflow/analysis_wipp.smk --configfile $CFG --config bn_config=$RUNCFG \
    --cores $NCORES --rerun-incomplete --keep-going --printshellcmds $TARGETS ${SMK_EXTRA:-}   # extra options AFTER the targets: -R takes several values and would swallow them
rc=$?
echo "snakemake exit code: $rc"
grep -E "Elapsed|User time|System time|Maximum resident" $T/logs/phase2_time_$JID.txt
/opt/pbs/bin/qstat -f ${PBS_JOBID:-x} 2>/dev/null | grep -E "resources_used|exec_host"
echo "files in /storage/agrp/berkom now: $(lfs quota -u berkom /storage | tail -1 | awk '{print $6}')"
echo "phase 2 end $(date '+%F %T')"
exit $rc
