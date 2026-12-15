"""Cross-check v2 (15 Dec 2026): predict_real.py vs BumpNet's own, unmodified ml_scripts/predict.py, through
predict.py's .npy input format, in the environment the run itself used for its test-set predictions (conda
'common', torch 2.6; job 3 = 5797328). That environment has no ROOT, so the ROOT reading is not repeated here:
predict_real.py already checked that its 148 data windows equal those of predict.py's own ROOT loader
(window_equal_to_predictpy_loader = 148).

Why v2: v1 (crosscheck_predictpy.py, job 5804367) ran predict.py in the LCG_110 environment (torch 2.11), where
BumpNet's DdpSampler fails at construction (torch's Sampler.__init__ no longer takes an argument). Our wrapper
does not use DdpSampler, so its predictions were made; only the cross-check could not run there.

  export  OURS.npz DIR   -> DIR/data/bin_content.npy and DIR/mc/bin_content.npy (object arrays, same order as OURS)
  compare OURS.npz DIR OUT.json  (after predict.py wrote DIR/pred_data and DIR/pred_mc)
For the .npy format predict.py keeps the input order (z_pred[idx]) and writes no names; order is checked by length.
"""
import json
import sys
from pathlib import Path

import numpy as np

mode, ours = sys.argv[1], np.load(sys.argv[2], allow_pickle=True)
D = Path(sys.argv[3])
pairs = (('data', 'data', 'z_data', 'b_data'), ('mc', 'mc', 'z_mc', 'b_mc'))
if mode == 'export':
    for sub, key, _, _ in pairs:
        (D / sub).mkdir(parents=True)
        arr = np.empty(len(ours[key]), dtype=object)
        for i, c in enumerate(ours[key]):
            arr[i] = np.asarray(c, dtype=float)
        np.save(D / sub / 'bin_content.npy', arr)
    print('exported', len(ours['names']), 'data and MC histograms')
    sys.exit(0)

res, ok = {}, True
for sub, key, zk, bk in pairs:
    pz = np.load(D / f'pred_{sub}' / 'pred_z.npy', allow_pickle=True)
    pb = np.load(D / f'pred_{sub}' / 'pred_b.npy', allow_pickle=True)
    n = len(ours[zk]); dz, rb, bad = 0.0, 0.0, []
    for i in range(n):
        a, p = np.asarray(ours[zk][i], float), np.asarray(pz[i], float)
        if a.shape != p.shape:
            bad.append(str(ours['names'][i])); continue
        dz = max(dz, float(np.max(np.abs(a - p))))
        ab, pbb = np.asarray(ours[bk][i], float), np.asarray(pb[i], float)
        rb = max(rb, float(np.max(np.abs(ab - pbb) / np.maximum(np.abs(pbb), 1.0))))
    res[sub] = {'n_ours': n, 'n_predictpy': int(len(pz)), 'length_mismatch': bad,
                'max_abs_diff_z': dz, 'max_rel_diff_b': rb}
    ok &= len(pz) == n and not bad and dz <= 1e-3
res['tolerance_z'] = 1e-3
res['PASS'] = bool(ok)
json.dump(res, open(sys.argv[4], 'w'), indent=1)
print(json.dumps(res, indent=1))
sys.exit(0 if ok else 1)
