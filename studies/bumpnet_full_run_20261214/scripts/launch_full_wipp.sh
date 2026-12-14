#!/bin/bash
# FULL RUN 14 Dec 2026: submit the THREE chained jobs. Run this ON wipp-ml2 (the only machine that may submit to queue
# gpu; it can also submit to queue N). It submits and returns at once; nothing keeps running on wipp-ml2.
#   job 1: queue N, 40 cores, 96 GB, 12 h  -> job_full_phase1_cpu.sh MODE=full (smoothing + hold-out [already done,
#          skipped], functions, generation, merge, provenance + verification + pruning of per-piece folders)
#   job 2: queue N, 4 cores, 64 GB, 4 h, afterok job 1 -> job_full_checks.sh (exits with an error if any check fails)
#   job 3: queue gpu, 1 GPU, 8 cores, 64 GB, 72 h, io=25, afterok job 2 -> job_full_phase2_gpu.sh (training of one
#          network on the GPU PBS assigns, then prediction on the 4 test sets)
# Copy of studies/snakemake_test_20261214/scripts/launch_wipp.sh, adapted to three jobs. Usage on wipp-ml2:
#   bash /storage/agrp/berkom/bumpnet/work/full_20261214/ours/scripts/launch_full_wipp.sh
set -eu
export PATH=/opt/pbs/bin:$PATH
T=/storage/agrp/berkom/bumpnet/work/full_20261214; O=$T/ours
case "$(hostname)" in wipp-ml2*) ;; *) echo "STOP: run this on wipp-ml2 (queue gpu accepts jobs only from there)"; exit 1;; esac
mkdir -p $T/logs
TS=$(date +%Y%m%d_%H%M%S)
J1=$(qsub -v MODE=full -q N -N bn_full_j1_cpu -l select=1:ncpus=40:mem=96gb -l walltime=12:00:00 -l io=25 -m n -j oe \
        -o $T/logs/j1_cpu_$TS.log $O/scripts/job_full_phase1_cpu.sh)
J2=$(qsub -q N -N bn_full_j2_checks -l select=1:ncpus=4:mem=64gb -l walltime=04:00:00 -l io=25 -m n -j oe \
        -o $T/logs/j2_checks_$TS.log -W depend=afterok:$J1 $O/scripts/job_full_checks.sh)
J3=$(qsub -q gpu -N bn_full_j3_gpu -l select=1:ncpus=8:ngpus=1:mem=64gb -l walltime=72:00:00 -l io=25 -m n -j oe \
        -o $T/logs/j3_gpu_$TS.log -W depend=afterok:$J2 $O/scripts/job_full_phase2_gpu.sh)
echo "submitted $TS: job 1 = $J1 (queue N), job 2 = $J2 (queue N, after job 1 succeeds), job 3 = $J3 (queue gpu, after job 2 succeeds)" \
    | tee $T/logs/job_ids_$TS.txt
echo "PBS logs (written when each job ends): $T/logs/j1_cpu_$TS.log, j2_checks_$TS.log, j3_gpu_$TS.log"
