#!/bin/bash
#PBS -m n
# Is BumpNet's prediction exactly repeatable? (Found in robustness check R2, 14 Dec: the redone prediction of the
# functions-only background test set was not bit-identical, although model and input were.) Runs predict.py twice on
# the same node, into node-local scratch, and compares both runs with each other and with the stored workflow output.
# Environment: smk_env.sh gpu (common env); prediction runs on the CPU. Writes nothing to /storage except its PBS log.
set -u
T=/storage/agrp/berkom/bumpnet/work/snakemake_test_20261214; O=$T/ours; R=$T/run
BN=/storage/agrp/berkom/bumpnet/BumpNet-main
set +u; source $O/scripts/smk_env.sh gpu; set -u
IN=$R/merged/test/functions/percent_with_signal_0.0; CK=$R/BumpNetModel_152430741/best_model.ckpt
for k in 1 2; do
  python $BN/ml_scripts/predict.py --config $O/configs/cms_snakemake_1pct.yaml --input_dirs $IN \
      --output_dirs $SMK_SCR/pred$k --checkpoint_path $CK > $SMK_SCR/pred$k.log 2>&1; echo "predict run $k exit=$?"
done
python - "$SMK_SCR" "$R/prediction_152430741/test/functions/percent_with_signal_0.0" "$IN" <<'PY'
import sys, numpy as np
s, stored, test = sys.argv[1:]
def load(d): return [np.asarray(x, float).ravel() for x in np.load(f'{d}/pred_z.npy', allow_pickle=True)]
a, b, c = load(f'{s}/pred1'), load(f'{s}/pred2'), load(stored)
def cmp(x, y):
    d = np.concatenate([np.abs(p - q) for p, q in zip(x, y)])
    return f'bit-identical: {all(np.array_equal(p, q) for p, q in zip(x, y))}; max |difference| {d.max():.2e}; mean {d.mean():.2e}'
print('pred_z, run 1 vs run 2 (same node):', cmp(a, b))
print('pred_z, run 1 vs stored workflow output:', cmp(a, c))
tz = np.load(f'{test}/true_z.npy', allow_pickle=True)
mz = lambda arr: np.array([np.max(np.asarray(t, float).ravel()[int(0.1 * len(np.ravel(t))):]) for t in arr])
for lab, x in [('run 1', a), ('run 2', b), ('stored', c)]:
    m = mz(x); print(f'  {lab}: histograms with predicted max Z > 5: {(m > 5).sum()} of {len(m)}; median predicted max Z {np.median(m):.4f}')
PY
