"""Before the network: expected significance of every histogram at each LQ mass, and the 10 highest.  python choose_top10.py OUTDIR NCPU"""
import csv, sys
from multiprocessing import Pool
import numpy as np
import dlib as D
out, ncpu = sys.argv[1], int(sys.argv[2])
S, st = D.smooth(); rows, jobs = [], []
for s, m in D.SAMPLES.items():
    if m is None: continue
    sig = D.lq(m); missing = sorted(set(sig) - set(S)); print(m, 'LQ histograms', len(sig), 'with a smooth curve', len(sig) - len(missing), 'without:', missing)
    for n in sorted(set(sig) & set(S)):
        e, b = S[n]; v, var = sig[n]; w = D.window(v, e); i = int(round(e[0] / 10)); t = v.sum()
        rows.append(dict(lq_mass=m, histogram=n, shape=st[n], window_from=int(e[0]), window_to=int(e[-1]), n_bins=len(b), lq_total=t, lq_in_window=w.sum(),
                         lq_below=v[:i].sum(), lq_above=v[i + len(b):].sum(), fraction_outside=1 - w.sum() / t, lq_in_used_bins=w[D.used0(len(b)):].sum(),
                         lq_mc_events_effective=t * t / var.sum(), background_in_window=b.sum()))
        jobs.append((b + w, b, e))
with Pool(ncpu) as p: zs = p.map(D.zlr, jobs, chunksize=4)
bad = 0
for r, z, (_, b, e) in zip(rows, zs, jobs):
    bad += int(np.isnan(z).sum()); r['expected_Z'], k = D.zmax(np.nan_to_num(z)); r['expected_peak_bin'] = k; r['expected_peak_GeV'] = int(e[k] + 5)
print('bins with a rounding nan, set to 0:', bad)
for m in (500, 700, 1000):
    for i, r in enumerate(sorted((r for r in rows if r['lq_mass'] == m), key=lambda r: (-r['expected_Z'], r['histogram'])), 1): r['rank'] = i
rows.sort(key=lambda r: (r['lq_mass'], r['rank']))
def write(f, rr):
    with open(f, 'w', newline='') as fh:
        w = csv.DictWriter(fh, ['lq_mass', 'rank'] + [k for k in rows[0] if k not in ('lq_mass', 'rank')]); w.writeheader()
        w.writerows({k: (f'{v:.6g}' if isinstance(v, float) else v) for k, v in r.items()} for r in rr)
write(f'{out}/expected_significance.csv', rows); write(f'{out}/top10.csv', [r for r in rows if r['rank'] <= 10])
for r in rows:
    if r['rank'] <= 10: print(r['lq_mass'], r['rank'], r['histogram'][5:-11], f"Z={r['expected_Z']:.2f} at {r['expected_peak_GeV']} outside {r['fraction_outside']:.0%}", r['shape'])
