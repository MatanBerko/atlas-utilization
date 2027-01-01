"""Z_LR per bin of every template with signal and of every pseudo-experiment; collects everything in one file.  python scan_zlr.py WORKDIR NCPU OUT.npz"""
import sys
from multiprocessing import Pool
import numpy as np
import dlib as D
w, ncpu, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
T = np.load(f'{w}/templates.npz', allow_pickle=True); bc = np.load(f'{w}/pe/bin_content.npy', allow_pickle=True); pz = np.load(f'{w}/pred/pred_z.npy', allow_pickle=True)
B, G, E, ix = T['background'], T['signal'], T['edges'], T['index']
assert len(pz) == len(bc) == len(ix) and all(len(p) == len(c) and np.isfinite(np.asarray(p, float)).all() for p, c in zip(pz, bc))
with Pool(ncpu) as p:
    zt = p.map(D.zlr, [(b + g, b, e) for b, g, e in zip(B, G, E) if g.any()], chunksize=8); it = iter(zt)
    zt = [next(it) if g.any() else np.zeros(len(g)) for g in G]
    zp = p.map(D.zlr, [(bc[i], B[t], E[t]) for i, (t, _) in enumerate(ix)], chunksize=32)
print('nan bins: templates', sum(int(np.isnan(z).sum()) for z in zt), 'pseudo-experiments', sum(int(np.isnan(z).sum()) for z in zp), 'of', sum(map(len, zp)))
# the same template with the true LQ shape as hypothesis (part 5 and for information): one number per template
def true_shape(b, g): return float(np.sqrt(2 * np.sum((b + g) * np.log1p(g / b) - g)))
np.savez_compressed(out, **{k: T[k] for k in T.files}, counts=D.obj(list(bc)), z_bumpnet=D.obj([np.asarray(z, np.float32) for z in pz]), zlr_pe=D.obj(zp), zlr_template=D.obj(zt),
                    z_true_shape=[true_shape(b, g) for b, g in zip(B, G)])
