#!/bin/bash
#PBS -m n
# FULL RUN 14 Dec 2026, JOB 3 (queue gpu, submitted from wipp-ml2, afterok on job 2 = the checks): Snakemake runs
# INSIDE this job: training of ONE network (full-run training settings: BumpNet analysis.yaml train block, up to 500
# epochs, early stopping patience 50) on the merged training/validation sets, then prediction on the 4 test sets.
# Copy of studies/snakemake_test_20261214/scripts/job_smk_phase2_gpu.sh, adapted: paths (full_20261214), config,
# targets (the per-network predictions on test sets trainshapes/heldout x with/without signal; no prediction on the
# smoothed MC, no ensemble merge: one network), file guard 135,300, and the Snakemake output is filtered (training
# progress bars: 54 MB at 1% size on 14 Dec) into logs/phase2_snakemake_<job>.log.
# The GPU: BumpNet's train.py sets CUDA_VISIBLE_DEVICES from train.cuda_visible_devices ('0' by default), which could be
# another job's GPU. This job writes a RUN COPY of the config with the GPU that PBS assigned (CUDA_VISIBLE_DEVICES of the
# job) and gives it to the workflow as bn_config (kept in logs/). Snakemake does not treat this as a change.
# Resume: if this job dies (walltime, node), launching job 3 again resumes training from last.ckpt (BumpNet train.py).
set -u
T=/storage/agrp/berkom/bumpnet/work/full_20261214; O=$T/ours; D=$T/run
CFG=${SMK_CONFIG:-$O/configs/cms_full_20261214.yaml}
FILE_LIMIT=${FILE_LIMIT:-135300}
NCORES=${NCPUS:-8}
JID=${PBS_JOBID:-local}; JID=${JID%%.*}
echo "phase 2 start $(date '+%F %T') host $(hostname) job ${PBS_JOBID:-none} cores $NCORES"

n=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}')
echo "files in /storage/agrp/berkom (lfs quota): $n (limit for starting: $FILE_LIMIT)"
if [ -z "$n" ] || [ "$n" -gt "$FILE_LIMIT" ]; then echo "STOP: file count too high or unknown"; exit 3; fi
if ! grep -q "ALL PASSED" $D/checks/checks_result.txt 2>/dev/null; then echo "STOP: run/checks/checks_result.txt does not say ALL PASSED"; exit 4; fi

t0=$(date +%s)
set +u   # the conda setup scripts read unset variables
source $O/scripts/smk_env.sh gpu
set -u
echo "environment ready after $(( $(date +%s) - t0 )) s"
echo "CUDA_VISIBLE_DEVICES from PBS: '${CUDA_VISIBLE_DEVICES:-}'"
nvidia-smi -L 2>/dev/null || echo "(no GPU visible)"
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then echo "STOP: PBS assigned no GPU"; exit 5; fi

RUNCFG=$T/logs/bn_config_phase2_$JID.yaml
python - "$CFG" "$RUNCFG" <<'PY'
import os, sys, yaml
src, dst = sys.argv[1:]
c = yaml.safe_load(open(src))
gpu = os.environ['CUDA_VISIBLE_DEVICES']
c['train']['cuda_visible_devices'] = gpu
c['bn_config'] = dst
with open(dst, 'w') as f:
    f.write(f'# RUN COPY of {src}, written by job_full_phase2_gpu.sh: only train.cuda_visible_devices (= {gpu}, from PBS)\n'
            f'# and bn_config differ.\n')
    yaml.safe_dump(c, f, sort_keys=False)
print('run config', dst, 'cuda_visible_devices', gpu)
PY

BNSEED=152430741   # the workflow's network seed (random.Random(78782), unchanged from BumpNet's analysis.smk)
TARGETS=""
for s in trainshapes heldout; do for p in 1.0 0.0; do TARGETS="$TARGETS $D/prediction_$BNSEED/test/$s/percent_with_signal_$p"; done; done

stamp() { gawk 'BEGIN{RS="[\r\n]"} { if ($0 ~ /[0-9]+\/[0-9]+ \[/ && $0 !~ / 0%\|/ && $0 !~ /100%\|/) next; print strftime("%F %T"), $0; fflush() }'; }
SLOG=$T/logs/phase2_snakemake_$JID.log
echo "Snakemake output (filtered): $SLOG"
cd $T
/usr/bin/time -v -o $T/logs/phase2_time_$JID.txt \
  python -m snakemake -s $O/workflow/analysis_wipp_full.smk --configfile $CFG --config bn_config=$RUNCFG \
    --cores $NCORES --rerun-incomplete --keep-going --printshellcmds $TARGETS ${SMK_EXTRA:-} 2>&1 | stamp > $SLOG
rc=${PIPESTATUS[0]}
echo "snakemake exit code: $rc"; tail -5 $SLOG
grep -E "Elapsed|User time|System time|Maximum resident" $T/logs/phase2_time_$JID.txt
/opt/pbs/bin/qstat -f ${PBS_JOBID:-x} 2>/dev/null | grep -E "resources_used|exec_host"
echo "files in /storage/agrp/berkom now: $(lfs quota -u berkom /storage | tail -1 | awk '{print $6}')"
echo "phase 2 end $(date '+%F %T')"
exit $rc
