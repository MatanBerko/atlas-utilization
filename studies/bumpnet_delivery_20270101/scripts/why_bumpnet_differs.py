"""Part 5, diagnosis only, nothing is tuned: why is our BumpNet Z lower than Z_LR (and than Maryna's single PE)?
Same histogram and half-luminosity background. (1) the 100 PEs with both of our networks; (2) Gaussian bumps of 1 to 8 bins (sigma) at the same place with the
same template Z_LR, 100 PEs each, at half and full luminosity.  python why_bumpnet_differs.py NPZ NCPU OUT.csv"""
import csv, sys
from multiprocessing import Pool
import numpy as np
import dlib as D
A = np.load(sys.argv[1], allow_pickle=True); t = int(np.nonzero(A['sample'] == D.S_HALF)[0][0]); b, g, e = (np.asarray(A[k][t], float) for k in ('background', 'signal', 'edges')); h = int(A['hist'][t])
c = D.zmax(A['zlr_template'][t])[1]; Z0 = float(A['zlr_template'][t][c]); cent = (e[:-1] + e[1:]) / 2
def strength(a):
    bb, s = a; lo, hi = 0., 1e4
    for _ in range(40):
        m = (lo + hi) / 2; lo, hi = (m, hi) if z1(bb, bb + m * s, c) < Z0 else (lo, m)
    return hi
def z1(bb, d, j):   # own likelihood ratio at one bin, positive side, by bisection
    s = np.exp(-.5 * ((cent - cent[j]) / 10) ** 2); s /= s.sum(); f = lambda m: np.sum(d * s / (bb + m * s)) - 1
    if f(0) <= 0: return 0.
    lo, hi = 0., d.sum() + 1
    for _ in range(60): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) > 0 else (lo, m)
    return float(np.sqrt(2 * np.sum(d * np.log1p(lo * s / bb) - lo * s)))
cases = [('LQ 700, half lumi (the 100 PEs of part 5)', b, g, None)]
for lum, f in (('half', 1.), ('full', 2.)):
    for w in (1, 2, 3, 4, 6, 8): s = np.exp(-.5 * ((cent - cent[c]) / (10 * w)) ** 2); s /= s.sum(); cases.append((f'Gaussian bump, sigma {w} bins, {lum} lumi', b * f, strength((b * f, s)) * s, (20 + w + (100 if f == 2 else 0), h)))
import torch
sys.path[:0] = [D.BN, f'{D.BN}/ml_scripts']
from models.Znet3 import Znet
def net(p):
    n = Znet(); sd = {k.replace('net.', ''): v for k, v in torch.load(p, map_location='cpu')['state_dict'].items()}; r = n.load_state_dict(sd, strict=False); assert not r.missing_keys and not r.unexpected_keys; return n.eval()
nets = {'MC': net(f'{D.MC_RUN}/BumpNetModel_152430741/best_model.ckpt'), 'DATA': net(f'{D.W0}/data_training_20261229/run/BumpNetModel_152430741/best_model.ckpt')}
rows = []; pes = [i for i, (q, _) in enumerate(A['index']) if q == t]
with Pool(int(sys.argv[2])) as pool:
    for lab, bb, s, key in cases:
        d = np.array([A['counts'][i] for i in pes]) if key is None else np.random.default_rng(np.random.SeedSequence(D.SEED, spawn_key=key)).poisson(bb + s, size=(100, len(bb)))
        zl = np.array([D.zmax(z, c)[0] for z in pool.map(D.zlr, [(x, bb, e) for x in d], chunksize=8)]); r = dict(case=lab, signal_events=f'{s.sum():.1f}', template_Z_LR=f'{z1(bb, bb + s, c):.2f}', median_Z_LR=f'{np.median(zl):.2f}')
        for k, n in nets.items():
            with torch.no_grad(): z = n(torch.from_numpy(d.astype(np.float32)))[0].numpy()
            v = np.array([D.zmax(x, c)[0] for x in z]); p = np.percentile(v, [16, 50, 84]); r.update({f'median_BumpNet_{k}': f'{p[1]:.2f}', f'range_BumpNet_{k}': f'{p[0]:.2f} to {p[2]:.2f}', f'PEs_with_Z_6_or_more_{k}': int((v >= 6).sum())})
            if key is None: q = (zl > 6.5) & (zl < 7.5); print(k, 'PEs with Z_LR 6.5-7.5:', q.sum(), 'BumpNet mean', v[q].mean().round(2), 'max', v[q].max().round(2), '; check against the job:', np.abs(z[0] - A['z_bumpnet'][pes[0]]).max() if k == 'MC' else '')
        rows.append(r); print(r, flush=True)
half = np.nonzero(g >= g.max() / 2)[0]; print('LQ peak: full width at half maximum', half[-1] - half[0] + 1, 'bins (outermost), best bin', cent[c])
for f in (1.05, 1.1, 1.15, 1.3, 4 / b[c]): print(f'background x {f:.2f} (b at peak {b[c] * f:.2f}): template Z_LR {z1(b * f, b * f + g, c):.2f}')
with open(sys.argv[3], 'w', newline='') as fh: w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
