#!/bin/bash
#PBS -N bn_full_eval
#PBS -q N
#PBS -m n
#PBS -l select=1:ncpus=4:mem=48gb
#PBS -l io=25
#PBS -l walltime=03:00:00
#PBS -j oe
#PBS -o /storage/agrp/berkom/bumpnet/work/full_20261214/eval_20261215/logs/
# Evaluation of the full-run network 152430741 (job 3 = 5797328) on its four test sets: evaluate_bumpnet.py exactly as in
# REPORT.md section 6, the paper-style figures (make_paper_figures.py) and the training curve (plot_training_curve.py).
# Reads the run read-only; writes only to eval_20261215/ (new). CPU only, shared 'common' env, clean environment.
W=/storage/agrp/berkom/bumpnet/work/full_20261214; P=$W/run; N=$P/prediction_152430741/test; E=$W/eval_20261215; O=$E/scripts
FILE_LIMIT=135500
nfiles=$(lfs quota -u berkom /storage | awk 'NR==3{print $6}')
echo "$(date) files in /storage for berkom: $nfiles (limit for this job $FILE_LIMIT)"
[ "$nfiles" -lt "$FILE_LIMIT" ] || { echo "STOP: file count too high"; exit 1; }
exec env -i HOME=/nonexistent PATH=/usr/bin:/bin E=$E O=$O P=$P N=$N bash --noprofile --norc -c '
export MPLCONFIGDIR=${TMPDIR:-/tmp}/mpl_$$ PYTHONDONTWRITEBYTECODE=1; mkdir -p $MPLCONFIGDIR
source /usr/wipp/conda/24.5.0u/etc/profile.d/conda.sh; conda activate common
set -o pipefail; rc=0
f() { grep -v -i -e "numpy version" -e "from scipy"; }
python $O/plot_training_curve.py --csv $P/BumpNetModel_152430741/BumpNet/version_0/metrics.csv --out $E/training 2>&1 | f || rc=1
python $O/evaluate_bumpnet.py --out $E/evaluate --label "full run 14 Dec, network 152430741" \
  --set trainshapes_sig:$P/merged/test/trainshapes/percent_with_signal_1.0:$N/trainshapes/percent_with_signal_1.0:sig:train:$P/provenance/test_trainshapes_sig.npz \
  --set trainshapes_bkg:$P/merged/test/trainshapes/percent_with_signal_0.0:$N/trainshapes/percent_with_signal_0.0:bkg:train:$P/provenance/test_trainshapes_nosig.npz \
  --set heldout_sig:$P/merged/test/heldout/percent_with_signal_1.0:$N/heldout/percent_with_signal_1.0:sig:heldout:$P/provenance/test_heldout_sig.npz \
  --set heldout_bkg:$P/merged/test/heldout/percent_with_signal_0.0:$N/heldout/percent_with_signal_0.0:bkg:heldout:$P/provenance/test_heldout_nosig.npz 2>&1 | f || rc=1
python $O/make_paper_figures.py --run $P --pred $N --out $E/figures 2>&1 | f || rc=1
rm -rf $MPLCONFIGDIR; echo "$(date) done, rc=$rc"; exit $rc'
