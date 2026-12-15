"""Check that our prediction call reproduces the full run's stored predictions.

prepare: copy the first N histograms of the held-out with-signal test set (bin_content.npy) into --dir/input
compare: compare --dir/pred/pred_z.npy with the stored prediction_152430741 pred_z.npy for those N histograms
"""
import argparse
import json
import os

import numpy as np

RUN = '/storage/agrp/berkom/bumpnet/work/full_20261214/run'
SET = 'test/heldout/percent_with_signal_1.0'
ap = argparse.ArgumentParser()
ap.add_argument('mode', choices=['prepare', 'compare'])
ap.add_argument('--dir', required=True)
ap.add_argument('--n', type=int, default=3000)
a = ap.parse_args()

if a.mode == 'prepare':
    bc = np.load(f'{RUN}/merged/{SET}/bin_content.npy', allow_pickle=True)[:a.n]
    os.makedirs(f'{a.dir}/input', exist_ok=True)
    np.save(f'{a.dir}/input/bin_content.npy', bc, allow_pickle=True)
    print('prepared', len(bc))
else:
    new = np.load(f'{a.dir}/pred/pred_z.npy', allow_pickle=True)
    old = np.load(f'{RUN}/prediction_152430741/{SET}/pred_z.npy', allow_pickle=True)[:a.n]
    diffs = [float(np.max(np.abs(np.ravel(x) - np.ravel(y)))) for x, y in zip(new, old)]
    res = {'n': len(diffs), 'max_abs_diff': max(diffs), 'n_identical': int(sum(d == 0 for d in diffs)),
           'n_within_1e-4': int(sum(d < 1e-4 for d in diffs)),
           'n_within_1e-3': int(sum(d < 1e-3 for d in diffs))}
    print(json.dumps(res))
    json.dump(res, open(f'{a.dir}/check_pred_path.json', 'w'))
    # float32 on a different CPU / thread count: not bit-identical; 1e-3 in Z (values 1-10) cannot change a Z > 5 decision
    if res['n_within_1e-3'] != res['n']:
        raise SystemExit('PREDICTION PATH CHECK FAILED')
