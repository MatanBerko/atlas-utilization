"""INDICATIVE ONLY numbers for the 14 Dec GPU test (tiny training sample, short training: not a performance result).

For each test histogram: max over bins of the predicted Z (BumpNet pred_z.npy) and of the true Z
(generate.py true_z.npy = Z_LR of the pseudo-data against the true background), ignoring the first 10%
of bins as in arXiv:2501.05603 sec. 3.1 (bins [floor(0.1 n), n) are used).
  signal set:      median and spread of (predicted max Z - true max Z)
  background set:  fraction of histograms with predicted max Z > 5 (and the same for the true max Z)
"""
import argparse, json
import numpy as np

p = argparse.ArgumentParser()
p.add_argument('--sig_test'); p.add_argument('--sig_pred')
p.add_argument('--bkg_test'); p.add_argument('--bkg_pred')
p.add_argument('--out', required=True)
a = p.parse_args()


def max_z(arrs):
    out = []
    for t in arrs:
        t = np.asarray(t, dtype=float).ravel()
        out.append(np.max(t[int(0.1 * len(t)):]))
    return np.array(out)


def load(test_dir, pred_dir):
    tz = np.load(f'{test_dir}/true_z.npy', allow_pickle=True)
    pz = np.load(f'{pred_dir}/pred_z.npy', allow_pickle=True)
    assert len(tz) == len(pz), (len(tz), len(pz))
    assert all(len(np.ravel(t)) == len(np.ravel(q)) for t, q in zip(tz, pz)), 'bin counts differ'
    return max_z(tz), max_z(pz)


res = {'label': 'INDICATIVE ONLY: 14,840 training histograms, short training; not a performance result',
       'first_bins_ignored': '10% (floor)'}
t, q = load(a.sig_test, a.sig_pred)
d = q - t
pc = np.percentile(d, [2.5, 16, 25, 50, 75, 84, 97.5])
res['signal'] = {'n': int(len(d)), 'true_max_z_median': float(np.median(t)), 'pred_max_z_median': float(np.median(q)),
                 'delta_median': float(pc[3]), 'delta_mean': float(d.mean()), 'delta_std': float(d.std()),
                 'delta_16_84': [float(pc[1]), float(pc[5])], 'delta_half_width_16_84': float((pc[5] - pc[1]) / 2),
                 'delta_iqr': [float(pc[2]), float(pc[4])], 'delta_2p5_97p5': [float(pc[0]), float(pc[6])],
                 'pred_max_z_gt5': float((q > 5).mean()), 'true_max_z_gt5': float((t > 5).mean())}
t, q = load(a.bkg_test, a.bkg_pred)
res['background'] = {'n': int(len(q)), 'pred_max_z_gt5': float((q > 5).mean()), 'true_max_z_gt5': float((t > 5).mean()),
                     'pred_max_z_median': float(np.median(q)), 'true_max_z_median': float(np.median(t)),
                     'n_pred_max_z_gt5': int((q > 5).sum())}
print(json.dumps(res, indent=1))
json.dump(res, open(a.out, 'w'), indent=1)
