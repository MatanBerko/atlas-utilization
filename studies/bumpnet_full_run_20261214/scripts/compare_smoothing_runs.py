"""Compare two smoothing output folders BIT FOR BIT (R-seed repeatability check, 14 Dec 2026).

For every .npy file present in either folder (top level and rejected/): are the file bytes identical (sha256)?
For the accepted shapes (background.npy): per histogram, is the smoothed shape identical (same length, every value
equal), and if not, the largest relative difference. Prints and writes a JSON summary.
Usage: python compare_smoothing_runs.py <dirA> <dirB> <label> <out.json>
"""
import sys, os, glob, hashlib, json
import numpy as np

a, b, label, out = sys.argv[1:5]


def npys(d):
    return sorted(os.path.relpath(f, d) for f in glob.glob(f'{d}/*.npy') + glob.glob(f'{d}/rejected/*.npy'))


def sha(f):
    return hashlib.sha256(open(f, 'rb').read()).hexdigest()


files = sorted(set(npys(a)) | set(npys(b)))
res = {'label': label, 'dir_a': a, 'dir_b': b, 'files': {}}
for f in files:
    fa, fb = f'{a}/{f}', f'{b}/{f}'
    if not (os.path.exists(fa) and os.path.exists(fb)):
        res['files'][f] = 'missing in one run'
        continue
    res['files'][f] = {'sha256_a': sha(fa), 'sha256_b': sha(fb), 'identical_bytes': sha(fa) == sha(fb)}


def names(d):
    p = f'{d}/names.npy'
    return [str(np.ravel(x)[0]) for x in np.load(p, allow_pickle=True)] if os.path.exists(p) else []


na, nb = names(a), names(b)
res['accepted_a'], res['accepted_b'] = len(na), len(nb)
res['same_accepted_names'] = na == nb
per = {}
if os.path.exists(f'{a}/background.npy') and os.path.exists(f'{b}/background.npy'):
    ba = dict(zip(na, np.load(f'{a}/background.npy', allow_pickle=True)))
    bb = dict(zip(nb, np.load(f'{b}/background.npy', allow_pickle=True)))
    fa = dict(zip(na, np.load(f'{a}/fit.npy', allow_pickle=True)))
    for n in sorted(set(na) & set(nb)):
        x, y = np.asarray(ba[n], float), np.asarray(bb[n], float)
        if len(x) != len(y):
            per[n] = {'fit': str(fa[n]), 'identical': False, 'n_bins': [len(x), len(y)]}
        else:
            same = bool(np.array_equal(x, y))
            per[n] = {'fit': str(fa[n]), 'identical': same, 'n_bins': len(x),
                      'max_rel_diff': 0.0 if same else float(np.max(np.abs(x - y) / np.maximum(np.abs(x), 1e-300)))}
res['per_histogram'] = per
res['n_histograms_identical'] = sum(v['identical'] for v in per.values())
res['all_npy_files_bit_identical'] = all(isinstance(v, dict) and v['identical_bytes'] for v in res['files'].values())
print(f'{label}: accepted {len(na)} / {len(nb)}; shapes identical {res["n_histograms_identical"]} of {len(per)}; '
      f'all .npy files bit-identical: {res["all_npy_files_bit_identical"]}')
for n, v in per.items():
    print(f'   {"same" if v["identical"] else "DIFF"}  {v["fit"]:<10} {n}  {"" if v["identical"] else v}')
json.dump(res, open(out, 'w'), indent=1)
