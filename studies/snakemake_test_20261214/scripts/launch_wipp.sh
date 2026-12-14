#!/bin/bash
# Launch the BumpNet Snakemake workflow on WIPP. Run this ON wipp-ml2 (the only machine that may submit to queue gpu;
# it can also submit to queue N). It submits two jobs and returns at once; nothing keeps running on wipp-ml2:
#   phase 1: queue N,   16 cores, 32 GB  -> job_smk_phase1_cpu.sh (Snakemake runs the CPU steps inside the job)
#   phase 2: queue gpu, 1 GPU, 8 cores, 40 GB, starts only if phase 1 succeeded (-W depend=afterok)
#            -> job_smk_phase2_gpu.sh (Snakemake runs training + prediction inside the job)
# Usage on wipp-ml2:  bash launch_wipp.sh [phase-1 walltime] [phase-2 walltime] [phase-2 memory]
# Optional: P1_EXTRA="<Snakemake options>" passes options to phase 1 only, e.g. P1_EXTRA="-R <output folder>" forces
# that step and every later CPU step; phase 2 then redoes what depends on them (no comma in the value: qsub -v splits on ,).
set -eu
export PATH=/opt/pbs/bin:$PATH
T=/storage/agrp/berkom/bumpnet/work/snakemake_test_20261214; O=$T/ours
W1=${1:-03:00:00}; W2=${2:-02:00:00}; M2=${3:-40gb}
case "$(hostname)" in wipp-ml2*) ;; *) echo "STOP: run this on wipp-ml2 (queue gpu accepts jobs only from there)"; exit 1;; esac
mkdir -p $T/logs
TS=$(date +%Y%m%d_%H%M%S)
V1=(); [ -n "${P1_EXTRA:-}" ] && V1=(-v "SMK_EXTRA=$P1_EXTRA")
P1=$(qsub "${V1[@]}" -q N -N smk_p1_cpu -l select=1:ncpus=16:mem=32gb -l walltime=$W1 -l io=25 -m n -j oe \
        -o $T/logs/smk_p1_cpu_$TS.log $O/scripts/job_smk_phase1_cpu.sh)
P2=$(qsub -q gpu -N smk_p2_gpu -l select=1:ncpus=8:ngpus=1:mem=$M2 -l walltime=$W2 -l io=25 -m n -j oe \
        -o $T/logs/smk_p2_gpu_$TS.log -W depend=afterok:$P1 $O/scripts/job_smk_phase2_gpu.sh)
echo "submitted $TS: phase 1 = $P1 (queue N), phase 2 = $P2 (queue gpu, after phase 1 succeeds)"
echo "logs: $T/logs/smk_p1_cpu_$TS.log and $T/logs/smk_p2_gpu_$TS.log (written when each job ends)"
