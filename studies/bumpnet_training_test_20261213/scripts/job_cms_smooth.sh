#!/bin/bash
#PBS -m n
# CMS test: smoothing of the summed CMS MC with the framework's default settings (CPU), via our
# exception-tolerant driver smooth_robust.py around BumpNet's own smooth_histogram().
source /storage/agrp/berkom/bumpnet/ours/scripts/bn_env.sh
W=/storage/agrp/berkom/bumpnet/work/cms; mkdir -p $W
/usr/bin/time -v python /storage/agrp/berkom/bumpnet/ours/scripts/smooth_robust.py /storage/agrp/berkom/bumpnet/BumpNet-main \
    /storage/agrp/berkom/bumpnet/ours/configs/cms_smooth.yaml > $W/log_smooth.txt 2> $W/log_smooth_err.txt
echo "smooth exit=$?"
grep -E "Elapsed|User time|System time|Maximum resident" $W/log_smooth_err.txt
grep -E "^>|FAILED|Error" $W/log_smooth.txt
