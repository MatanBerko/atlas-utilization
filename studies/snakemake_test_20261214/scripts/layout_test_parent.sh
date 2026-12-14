#!/bin/bash
#PBS -m n
# Layout test T1 (14 Dec): can a PBS job submit another job? (qsub from a compute node). Result: no.
export PATH=/opt/pbs/bin:$PATH
T=/storage/agrp/berkom/bumpnet/work/snakemake_test_20261214/layout_test
echo "parent on $(hostname) at $(date '+%F %T')"
id=$(qsub -q N -N smk_t1_child -l select=1:ncpus=1:mem=1gb -l walltime=00:05:00 -l io=25 -m n -j oe -o $T/t1_child.log $T/child.sh 2>&1)
echo "qsub from compute node -> '$id' (rc=$?)"
for i in $(seq 1 40); do qstat -x "$id" 2>/dev/null | tail -1 | awk '{print $5}' | grep -q F && break; sleep 6; done
qstat -x "$id" 2>&1 | tail -1
