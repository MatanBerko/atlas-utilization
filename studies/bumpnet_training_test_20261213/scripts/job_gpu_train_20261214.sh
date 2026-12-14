#!/bin/bash
#PBS -m n
# Task C, 14 Dec: ONE GPU job (queue gpu, 1 GPU, walltime <= 1 h), submitted from wipp-ml2.
#   1. train ONE BumpNet network on the 13 Dec 1% CMS sample (read-only) with the full-run training settings
#      (configs/cms_train_20261214.yaml); only the number of epochs is limited:
#        phase 1: 3 epochs -> measured time per epoch -> phase 2: resume from last.ckpt (BumpNet's own resume)
#        up to the largest number of epochs that keeps the job within ~40 min
#   2. bench_fullbatch.py: time per full-size batch with the 3 M batch structure + GPU memory + CPU memory per histogram
#   3. predict on the two 14 Dec test sets, and eval_indicative.py (INDICATIVE ONLY numbers)
# Measured along the way: data loading time, epoch end times (last.ckpt written every epoch), GPU memory
# (nvidia-smi every 2 s), CPU memory of all job processes (RSS and PSS every 5 s, /usr/bin/time -v, PBS resources_used).
# Same environment as scripts/job_ci_gpu.sh (shared 'common' env, PyTorch 2.6) with HOME and caches redirected to
# node-local scratch: nothing is written to $HOME. All outputs in the NEW folder work/cms_20261214/gpu_train.
JOB_T0=$(date +%s)
SCR=${TMPDIR:-/tmp}/bn_${PBS_JOBID:-$$}; mkdir -p $SCR/home
BG=""; trap 'kill $BG 2>/dev/null; rm -rf "$SCR"' EXIT
export HOME=$SCR/home XDG_CACHE_HOME=$SCR/home/.cache XDG_CONFIG_HOME=$SCR/home/.config MPLCONFIGDIR=$SCR/home/.mpl PYTHONDONTWRITEBYTECODE=1
export PYTHONUNBUFFERED=1 TORCH_HOME=$SCR/torch PIP_CACHE_DIR=$SCR/pip
source /usr/wipp/conda/24.5.0u/etc/profile.d/conda.sh
conda activate common
export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:/usr/local/conda/24.5.0u/envs/common/lib
export R_HOME="/usr/wipp/conda/24.5.0/lib/R"
B=/storage/agrp/berkom/bumpnet; BN=$B/BumpNet-main; O=$B/ours; W=$B/work/cms_20261214/gpu_train; L=$W/logs
if [ -e $W/model ]; then echo "STOP: $W/model already exists (this job only writes to a new folder)"; exit 1; fi
mkdir -p $L
cd $BN
echo "job start $(date '+%F %T')  host $(hostname)  jobid $PBS_JOBID  python $(which python)"
echo "CUDA_VISIBLE_DEVICES from PBS: '${CUDA_VISIBLE_DEVICES}'"
nvidia-smi -L
nvidia-smi --query-gpu=index,uuid,name,memory.total,driver_version --format=csv
python -c "import torch, pytorch_lightning as pl; print('torch', torch.__version__, 'pl', pl.__version__, 'cuda', torch.cuda.is_available(), torch.cuda.get_device_name(0))"

# ---- background samplers ----
nvidia-smi --query-gpu=timestamp,index,uuid,memory.used,memory.total,utilization.gpu --format=csv,noheader -l 2 > $L/nvsmi_gpu.csv 2>&1 & BG="$BG $!"
nvidia-smi --query-compute-apps=timestamp,gpu_uuid,pid,used_memory --format=csv,noheader -l 2 > $L/nvsmi_apps.csv 2>&1 & BG="$BG $!"
SID=$(ps -o sid= -p $$ | tr -d ' ')
( while true; do r=0; s=0
    for p in $(ps -o pid= -s $SID); do
      read a b < <(awk '/^Rss:/{r=$2} /^Pss:/{s=$2} END{print r+0, s+0}' /proc/$p/smaps_rollup 2>/dev/null) || continue
      r=$((r+a)); s=$((s+b)); done
    echo "$(date +%s) rss_kb=$r pss_kb=$s"; sleep 5; done ) > $L/mem_samples.txt 2>/dev/null & BG="$BG $!"
CK=$W/model/BumpNetModel/checkpoints/last.ckpt
( last=""; while true; do if [ -f $CK ]; then m=$(date -r $CK +%s.%N); [ "$m" != "$last" ] && { echo "$m"; last=$m; }; fi; sleep 1; done ) > $L/epoch_end_times.txt & BG="$BG $!"

# timestamp every output line (tqdm uses \r); keep non-progress lines and the 0%/100% progress lines only
stamp() { gawk 'BEGIN{RS="[\r\n]"} { if ($0 ~ /[0-9]+\/[0-9]+ \[/ && $0 !~ / 0%\|/ && $0 !~ /100%\|/) next; print strftime("%s"), $0; fflush() }'; }
mkcfg() {  # run copy of the config: num_epochs and the GPU PBS assigned
  python - "$1" "$2" <<'PY'
import sys, yaml, os
c = yaml.safe_load(open('/storage/agrp/berkom/bumpnet/ours/configs/cms_train_20261214.yaml'))
c['train']['num_epochs'] = int(sys.argv[1])
c['train']['cuda_visible_devices'] = os.environ.get('CUDA_VISIBLE_DEVICES') or '0'
yaml.safe_dump(c, open(sys.argv[2], 'w'), sort_keys=False)
print('run config', sys.argv[2], 'num_epochs', c['train']['num_epochs'], 'cuda_visible_devices', c['train']['cuda_visible_devices'])
PY
}
train_phase() {  # $1 = phase name, $2 = num_epochs
  mkcfg $2 $W/run_config_$1.yaml
  local s=$(date +%s)
  /usr/bin/time -v -o $L/time_$1.txt python ml_scripts/train.py --config $W/run_config_$1.yaml 2>&1 | stamp > $L/$1.log
  echo "$1: exit=${PIPESTATUS[0]} start=$s end=$(date +%s) wall=$(( $(date +%s)-s ))s"
  grep -E "Elapsed|Maximum resident" $L/time_$1.txt | sed 's/^\s*/    /'
}

# ---- 1. phase 1: 3 epochs ----
P1_START=$(date +%s)
train_phase train_phase1 3
mapfile -t E < $L/epoch_end_times.txt
echo "epoch end times so far: ${E[*]}"
if [ ${#E[@]} -lt 3 ]; then echo "STOP: fewer than 3 epoch ends recorded"; exit 1; fi
TEP=$(python -c "import sys; e=[float(x) for x in sys.argv[1:]]; print(round((e[2]-e[0])/2, 3))" ${E[0]} ${E[1]} ${E[2]})
LOAD=$(python -c "print(max(0, round(${E[0]} - $P1_START - $TEP)))")
echo "time per epoch from epochs 2-3: ${TEP}s; start-up + data loading before the first epoch ~${LOAD}s (first epoch end - job step start - one epoch)"

# ---- 2. full-batch benchmark ----
s=$(date +%s)
/usr/bin/time -v -o $L/time_bench.txt python $O/scripts/bench_fullbatch.py --config $O/configs/cms_train_20261214.yaml \
    --bumpnet $BN --out $W/bench_fullbatch.json > $L/bench.log 2>&1
echo "bench: exit=$? wall=$(( $(date +%s)-s ))s"

# ---- 3. phase 2: resume up to the largest number of epochs that ends the job within ~40 min ----
NOW=$(date +%s)
N=$(python -c "
tep=$TEP; elapsed=$NOW-$JOB_T0; load=$LOAD; reserve=300
n = 3 + int((40*60 - elapsed - load - reserve) // tep)
print(max(3, min(500, n)))")
echo "phase 2: num_epochs=$N (elapsed $((NOW-JOB_T0))s, ${TEP}s per epoch)"
if [ $N -gt 3 ]; then train_phase train_phase2 $N; fi
echo "epochs recorded: $(wc -l < $L/epoch_end_times.txt)"

# ---- 4. prediction on both test sets + indicative numbers ----
s=$(date +%s)
/usr/bin/time -v -o $L/time_predict.txt python ml_scripts/predict.py --config $W/run_config_train_phase1.yaml 2>&1 | stamp > $L/predict.log
echo "predict: exit=${PIPESTATUS[0]} wall=$(( $(date +%s)-s ))s"
T=$B/work/cms_20261214/testsets; P=$W/prediction
python $O/scripts/eval_indicative.py --sig_test $T/percent_with_signal_1.0 --sig_pred $P/percent_with_signal_1.0 \
    --bkg_test $T/percent_with_signal_0.0 --bkg_pred $P/percent_with_signal_0.0 --out $W/indicative.json

# ---- 5. summary ----
kill $BG 2>/dev/null; BG=""
echo "== peaks"
echo "GPU memory.used max (MiB) per GPU index: $(awk -F', ' '{gsub(/ MiB/,"",$4); if ($4+0>m[$2]) m[$2]=$4+0} END{for (i in m) printf "%s:%s ", i, m[i]}' $L/nvsmi_gpu.csv)"
echo "GPU per-process used_memory max (MiB): $(awk -F', ' '{gsub(/ MiB/,"",$4); if ($4+0>m) m=$4+0} END{print m}' $L/nvsmi_apps.csv)"
echo "job processes, max sum RSS / PSS (GB): $(awk '{split($2,a,"=");split($3,b,"="); if(a[2]>r)r=a[2]; if(b[2]>s)s=b[2]} END{printf "%.2f / %.2f", r/1048576, s/1048576}' $L/mem_samples.txt)"
echo "== outputs"
for d in model prediction; do echo "$d: $(find $W/$d | wc -l) entries, $(find $W/$d -type f | wc -l) files, $(du -sb $W/$d | cut -f1) bytes"; done
find $W/model -type f -o -type l | while read f; do echo "    $(stat -c %s "$f") $f"; done
echo "whole gpu_train folder: $(find $W | wc -l) entries, $(du -sb $W | cut -f1) bytes"
/opt/pbs/bin/qstat -f $PBS_JOBID 2>/dev/null | grep -E "resources_used|exec_host|Resource_List"
echo "job end $(date '+%F %T')  total $(( $(date +%s)-JOB_T0 ))s"
