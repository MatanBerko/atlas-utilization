"""Cross-check of predict_real.py against BumpNet's own, unmodified ml_scripts/predict.py (15 Dec 2026).

predict.py was run (by the job, into node-local scratch) on the same data and MC files with the same checkpoint and
the run's raw_cuts/predict settings. Its loader applies no flatness test, so it predicts more histograms; only the
names that predict_real.py predicted are compared, the rest are dropped unread. Compared:
  - data: predict.py's pred_z/pred_b vs predict_real.py's z_data/b_data (same window by construction);
  - MC:   predict.py's pred_z vs predict_real.py's 'own window' MC prediction (where the MC passes all raw cuts).
Writes a JSON with the max absolute differences; exits 1 if any window differs or a Z difference exceeds 1e-4
(the b output is reported only: the run trained it with weight 0).

    python crosscheck_predictpy.py OURS.npz PREDICTPY_DATA_DIR PREDICTPY_MC_DIR OUT.json
"""
import json
import sys

import numpy as np

ours = np.load(sys.argv[1], allow_pickle=True)
res, ok = {}, True
for label, pdir, zkey, bkey, pass_key in (('data', sys.argv[2], 'z_data', 'b_data', None),
                                          ('mc_own_window', sys.argv[3], 'z_mc_own', None, 'mc_own_pass')):
    pn = [str(n) for n in np.load(f'{pdir}/names.npy', allow_pickle=True)]
    pz = np.load(f'{pdir}/pred_z.npy', allow_pickle=True)
    pb = np.load(f'{pdir}/pred_b.npy', allow_pickle=True)
    idx = {n: i for i, n in enumerate(pn)}
    dz, db, n_cmp, missing, len_mismatch = 0.0, 0.0, 0, [], []
    for k, n in enumerate(ours['names']):
        if pass_key is not None and not ours[pass_key][k]:
            continue
        if n not in idx:
            missing.append(n); continue
        a, p = np.asarray(ours[zkey][k], float), np.asarray(pz[idx[n]], float)
        if a.shape != p.shape:
            len_mismatch.append(n); continue
        dz = max(dz, float(np.max(np.abs(a - p))))
        if bkey:
            db = max(db, float(np.max(np.abs(np.asarray(ours[bkey][k], float) - np.asarray(pb[idx[n]], float)))))
        n_cmp += 1
    res[label] = {'n_predictpy': len(pn), 'n_compared': n_cmp, 'missing_in_predictpy': missing,
                  'length_mismatch': len_mismatch, 'max_abs_diff_z': dz, 'max_abs_diff_b': db if bkey else None}
    ok &= not missing and not len_mismatch and dz <= 1e-4   # b (background output, untrained: b_loss_wt 0) informational
res['PASS'] = bool(ok)
json.dump(res, open(sys.argv[4], 'w'), indent=1)
print(json.dumps(res, indent=1))
sys.exit(0 if ok else 1)
