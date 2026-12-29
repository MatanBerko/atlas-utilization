"""One npz from a smoothing output folder (accepted + rejected). python pack.py SMOOTH_DIR OUT.npz"""
import os, sys
import numpy as np
d, out = sys.argv[1:]
rows = []
for sub, acc in (('', True), ('rejected/', False)):
    if not os.path.exists(f'{d}/{sub}names.npy'):
        continue
    a = {k: np.load(f'{d}/{sub}{k}.npy', allow_pickle=True) for k in ('names', 'background', 'bin_content', 'bin_errors', 'bin_edges', 'true_z', 'fit')}
    why = None if acc else np.load(f'{d}/{sub}fail_reason.npy', allow_pickle=True)
    for i in range(len(a['names'])):
        r = {k: v[i] for k, v in a.items()}
        r['names'] = str(np.ravel(r['names'])[0]); r['accepted'] = acc; r['fail_reason'] = '' if acc else str(why[i])
        for k in ('background', 'bin_content', 'bin_errors', 'bin_edges', 'true_z'):
            r[k] = None if r[k] is None else np.asarray(r[k], float)
        rows.append(r)
rows.sort(key=lambda r: r['names'])
o = {}
for k in rows[0]:
    v = np.empty(len(rows), object); v[:] = [r[k] for r in rows]; o[k] = v
o['accepted'] = o['accepted'].astype(bool)
np.savez_compressed(out, **o)
print(out, len(rows), 'histograms,', int(o['accepted'].sum()), 'accepted')
