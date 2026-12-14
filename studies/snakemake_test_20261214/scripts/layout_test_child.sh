#!/bin/bash
#PBS -m n
# Layout tests (14 Dec): the child job of T1, and T2 = submitted from wipp-ml2 to queue N. Result: T2 works.
echo "child ran on $(hostname) at $(date '+%F %T'), submitted from ${PBS_O_HOST}, queue ${PBS_QUEUE}"
