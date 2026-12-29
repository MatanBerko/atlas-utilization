#!/bin/bash
# Submit the FOUR chained jobs. Run ON wipp-ml2 (only from there may a job go to queue gpu). Returns at once.
set -eu
export PATH=/opt/pbs/bin:$PATH
T=/storage/agrp/berkom/bumpnet/work/data_training_20261229; O=$T/ours
case "$(hostname)" in wipp-ml2*) ;; *) echo "STOP: run this on wipp-ml2"; exit 1;; esac
test ! -e $T/logs/job_ids.txt || { echo "STOP: already launched"; cat $T/logs/job_ids.txt; exit 1; }
sub() { qsub -l io=25 -m n -j oe "$@"; }
J1=$(sub -v MODE=full -q N -N dt_1_samples -l select=1:ncpus=40:mem=96gb -l walltime=12:00:00 -o $T/logs/job1.log $O/scripts/job1_cpu.sh)
J2=$(sub -q N -N dt_2_checks -l select=1:ncpus=4:mem=64gb -l walltime=04:00:00 -o $T/logs/job2.log -W depend=afterok:$J1 $O/scripts/job2_checks.sh)
J3=$(sub -q gpu -N dt_3_training -l select=1:ncpus=8:ngpus=1:mem=64gb -l walltime=30:00:00 -o $T/logs/job3.log -W depend=afterok:$J2 $O/scripts/job3_gpu.sh)
J4=$(sub -q N -N dt_4_results -l select=1:ncpus=8:mem=120gb -l walltime=04:00:00 -o $T/logs/job4.log -W depend=afterok:$J3 $O/scripts/job4_results.sh)
echo "$(date '+%F %T') job1 $J1  job2 $J2  job3 $J3  job4 $J4" | tee $T/logs/job_ids.txt
