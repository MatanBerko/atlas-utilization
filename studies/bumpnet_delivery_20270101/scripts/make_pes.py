"""All pseudo-experiments for the MC network, in BumpNet's input format.  python make_pes.py WORKDIR"""
import csv, os, sys
import numpy as np
import dlib as D
w = sys.argv[1]; S, st = D.smooth(); names = list(S); here = os.path.dirname(os.path.abspath(__file__))
top = {}
for r in csv.DictReader(open(f'{here}/../tables/top10.csv')): top.setdefault(int(r['lq_mass']), set()).add(r['histogram'])
assert all(len(v) == 10 for v in top.values()) and set(D.ARIEL_NAMES) <= set(S)
T = []      # templates: sample, histogram, smooth background, signal
for s, m in D.SAMPLES.items():
    sig = None if m is None else D.lq(m)
    for h, n in enumerate(names):
        if sig is None: T.append((s, h, np.zeros(len(S[n][1]))))
        elif n in sig: T.append((s, h, D.window(sig[n][0], S[n][0])))
h = names.index(D.CHECK); T.append((D.S_HALF, h, 0.5 * D.window(D.lq(700)[D.CHECK][0], S[D.CHECK][0])))
bc, ix = [], []
for t, (s, h, sg) in enumerate(T):
    n, b = names[h], S[names[h]][1] * (0.5 if s == D.S_HALF else 1.0)
    many = s == D.S_HALF or n in D.ARIEL_NAMES and s != 3 or (n in set.union(*top.values()) if s == 0 else n in top.get(D.SAMPLES.get(s), ()))
    for k, x in enumerate(D.draws(s, h, b + sg, D.N_PE if many else 1)): bc.append(x.astype(np.int64)); ix.append((t, k))
os.makedirs(f'{w}/pe'); np.save(f'{w}/pe/bin_content.npy', D.obj(bc), allow_pickle=True)
np.savez(f'{w}/templates.npz', sample=[t[0] for t in T], hist=[t[1] for t in T], names=np.array(names), status=np.array([st[n] for n in names]), index=np.array(ix),
         background=D.obj([S[names[t[1]]][1] * (0.5 if t[0] == D.S_HALF else 1.0) for t in T]), signal=D.obj([t[2] for t in T]), edges=D.obj([S[names[t[1]]][0] for t in T]))
print('templates', len(T), 'by sample', {s: sum(t[0] == s for t in T) for s in (*D.SAMPLES, D.S_HALF)}, 'pseudo-experiments', len(bc))
