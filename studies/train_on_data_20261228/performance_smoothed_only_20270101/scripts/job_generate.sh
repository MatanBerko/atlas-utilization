#!/bin/bash
#PBS -N bn_perf_gen
#PBS -q N
#PBS -m n
#PBS -l select=1:ncpus=20:mem=60gb
#PBS -l io=25
#PBS -l walltime=02:00:00
#PBS -j oe
# One test set: generate 5 pieces, merge, verify, predict.  qsub -v SET=data_sig[,OUT=..,N=..,SEEDS=..]
# The pieces stay in the job's own scratch space, so /storage only gets the merged, verified set.
set -u; source /storage/agrp/berkom/bumpnet/work/performance_20270101/ours/scripts/common.sh
N=${N:-30000}; SEEDS=${SEEDS:-seeds.txt}; PERF_R=$(run_of $SET); CPU=${NCPUS:-20}
case $SET in *_nosig) PWS=0.0;; *_sig) PWS=1.0;; *) exit 2;; esac
PERF_W=${TMPDIR:?}/perf_$SET; mkdir -p $PERF_W/pieces; trap 'rm -rf "$PERF_W"' EXIT
mkdir -p $PERF_OUT/sets $PERF_OUT/predictions; [ ! -e $PERF_OUT/sets/$SET ] || { echo "STOP: $PERF_OUT/sets/$SET exists"; exit 5; }
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
( set +u; source /storage/agrp/berkom/bumpnet/ours/scripts/bn_env.sh; set -u; export PYTHONUNBUFFERED=1; cd $PERF_W
  python - $(cfg_of $SET) $PERF_W/config.yaml $CPU <<'PY' || exit 1
import sys, yaml
c = yaml.safe_load(open(sys.argv[1])); g = c['generate']
assert not g['shape_combination']['enabled'] and not g['amplitude_augmentation']['enabled'] and not c['merge']['shuffle']
assert g['z_range'] == [1, 10] and g['edge'] == [0, 1] and g['injected_signal'] == g['hypothesis_signal'] == dict(function='gaussian', width=1.0) and c['evaluation_edge'] == [0.2, 1.0]
g['pool'] = int(sys.argv[3]); yaml.safe_dump(c, open(sys.argv[2], 'w'), sort_keys=False)      # only the number of processes differs from the run's config
PY
  D=""
  for s in $(awk -v k=$SET '$1==k{print $2}' $PERF_BASE/ours/lists/$SEEDS); do
    echo "== piece seed $s $(date +%T)"; D="$D $PERF_W/pieces/seed_$s"
    python $PERF_BN/sample_generation/generate.py --config $PERF_W/config.yaml --input_paths $PERF_R/smoothed/NOSYS --output_dir $PERF_W/pieces/seed_$s \
      --percent_with_signal $PWS --number_of_samples $N --seed $s > $PERF_W/gen.txt 2>&1 || { tail -30 $PERF_W/gen.txt; exit 1; }
    quiet < $PERF_W/gen.txt | grep -E "Loaded total|Repeated|skipped|finished"
    [ ! -e $PERF_W/pieces/seed_$s/shape_partner.npy ] || { echo "combination found"; exit 1; }
  done
  python $PERF_BN/sample_generation/merge.py --config $PERF_W/config.yaml --input_paths $D --output_dir $PERF_W/merged | tail -1 || exit 1
  python $PERF_BASE/ours/scripts/verify_merged.py $PERF_W/merged $PERF_R/smoothed/NOSYS $D || exit 1
) || { echo "STOP: generation failed"; exit 10; }
cp -r $PERF_W/merged $PERF_OUT/sets/$SET && (cd $PERF_W/merged && sha256sum *) | (cd $PERF_OUT/sets/$SET && sha256sum --quiet -c -) || { echo "STOP: copy differs"; exit 11; }
echo "copied to $PERF_OUT/sets/$SET, checksums equal $(date +%T)"
export OMP_NUM_THREADS=$((CPU-4)) MKL_NUM_THREADS=$((CPU-4)); common_env; cd $PERF_W
python $PERF_BN/ml_scripts/predict.py --config $PERF_W/config.yaml --input_dirs $PERF_W/merged --output_dirs $PERF_OUT/predictions/$SET --checkpoint_path $PERF_R/BumpNetModel_152430741/best_model.ckpt 2>&1 | quiet | grep -v '^$'
rc=${PIPESTATUS[0]}
# control: 2000 histograms of the old held-out set through the same steps must give the saved prediction
python - $PERF_R $PERF_W/ctl <<'PY'
import os, sys, numpy as np
o = sys.argv[2]; os.makedirs(o)
for k in ('bin_content', 'bin_edges', 'names', 'background', 'true_z', 'signal_shape', 'wanted_z_and_mu'):
    np.save(f'{o}/{k}.npy', np.load(f'{sys.argv[1]}/merged/test/heldout/percent_with_signal_1.0/{k}.npy', allow_pickle=True)[::75][:2000])
PY
python $PERF_BN/ml_scripts/predict.py --config $PERF_W/config.yaml --input_dirs $PERF_W/ctl --output_dirs $PERF_W/ctlp --checkpoint_path $PERF_R/BumpNetModel_152430741/best_model.ckpt > $PERF_W/ctl.txt 2>&1 || { tail $PERF_W/ctl.txt; rc=1; }
python - $PERF_R $PERF_W/ctlp $PERF_OUT/predictions/$SET $PERF_OUT/sets/$SET <<'PY' || rc=1
import sys, numpy as np
L = lambda f: np.load(f, allow_pickle=True); R, c, p, s = sys.argv[1:]
a, b = L(f'{c}/pred_z.npy'), L(f'{R}/prediction_152430741/test/heldout/percent_with_signal_1.0/pred_z.npy')[::75][:2000]
m = max(float(np.abs(np.asarray(x, float) - np.asarray(y, float)).max()) for x, y in zip(a, b)); print(f'control: largest change against the saved old prediction {m:.2g}'); assert m < 1e-2
q, t = L(f'{p}/pred_z.npy'), L(f'{s}/true_z.npy'); assert len(q) == len(t) and all(len(x) == len(y) and np.isfinite(np.asarray(x, float)).all() for x, y in zip(q, t)); print('predictions:', len(q), 'all finite, lengths equal')
PY
echo "exit $rc; files after: $(nf); end $(date '+%F %T')"; exit $rc
