"""Step 3: the 200 pseudo-experiments + 40 seed controls. All definitions: ../README.md.
python make_toys.py BUMPNET DATA_SMOOTHED.npz OUT.root OUT_TRUTH.npz"""
import os, sys
from multiprocessing import Pool
import numpy as np
from scipy.optimize import brentq
bn, inp, out_root, out_npz = sys.argv[1:]
sys.path[:0] = [bn, bn + '/sample_generation']
import signals
from workspace import Workspace
SEED = 20261228
VERSIONS = [(3, 1), (5, 1), (3, 3), (5, 3)]


def zmax(B, edges, s, mu, pos, hyp):
    """maximum of BumpNet's Z over the scan of the unfluctuated B + mu s, bins within 8 of the signal"""
    w = Workspace({'bkg_hist': B, 'bin_edges': edges, 'hypo_sig': {'width': float(hyp)}, 'hypo_sig_func': signals.gaussian})
    w.data = B + mu * s
    zs = []
    for j in range(max(0, int(pos) - 8), min(len(B), int(pos) + 9)):
        w.M_hypo, w.W_hypo = w.bin_centers[j], w.bin_widths[j] * hyp
        w.update(); zs.append(w.hypo_test()['z0'])
    return max(zs)


def one(a):
    k, name, B, edges, pos, seed = a
    rng = np.random.default_rng(seed)
    b = rng.poisson(B).astype(float)
    ctr = edges[0] + (pos + 0.5) * 10
    r = dict(name=name, B=B, edges=edges, b=b, pos_bin=pos, centre=ctr)
    W = Workspace({'bkg_hist': B, 'bin_edges': edges})
    for Z, w in VERSIONS:
        s = W.asimov(signals.gaussian, (ctr, w * 10.0, {}))
        hi = 5.0
        while zmax(B, edges, s, hi, pos, 1) < Z:
            hi *= 2
        mu = brentq(lambda m: zmax(B, edges, s, m, pos, 1) - Z, hi / 100, hi, xtol=1e-3, rtol=1e-6)
        r[f'S_Z{Z}w{w}'] = mu * s
        r[f's_Z{Z}w{w}'] = rng.poisson(mu * s).astype(float)
        r[f'z1_Z{Z}w{w}'] = zmax(B, edges, s, mu, pos, 1)
        r[f'zmatched_Z{Z}w{w}'] = zmax(B, edges, s, mu, pos, w)
    return r


if __name__ == '__main__':
    d = np.load(inp, allow_pickle=True)
    ok = [i for i in range(len(d['names'])) if d['accepted'][i]]
    ok.sort(key=lambda i: (float(np.sum(d['background'][i])), str(d['names'][i])))
    rng = np.random.default_rng(SEED)
    pick = [int(rng.choice(g)) for g in np.array_split(ok, 40)]
    tasks = []
    for k, i in enumerate(pick):
        B, e = np.asarray(d['background'][i], float), np.asarray(d['bin_edges'][i], float)
        assert np.allclose(np.diff(e), 10)
        n = len(B)
        pos = int(rng.integers(int(np.ceil(0.2 * n)), n - 6)) + rng.uniform(-0.5, 0.5)
        tasks.append((k, str(d['names'][i]), B, e, pos, [SEED, k]))
    with Pool(int(os.environ.get('NCPUS', 8))) as p:
        toys = p.map(one, tasks, chunksize=1)
    import ROOT
    f = ROOT.TFile(out_root, 'RECREATE')
    for k, t in enumerate(toys):
        t['group'] = k
        vs = {'b': t['b'], 'ctrl': t['b'], **{f'Z{Z}w{w}': t['b'] + t[f's_Z{Z}w{w}'] for Z, w in VERSIONS}}
        for v, c in vs.items():
            h = ROOT.TH1D(f"ROI_{t['name']}@@{v}", '', len(c), np.asarray(t['edges'], dtype='d'))
            h.Sumw2(False)
            for j, x in enumerate(c):
                h.SetBinContent(j + 1, x)
            assert h.GetSumw2N() == 0
            h.Write()
        print(k, t['name'], 'events %.0f' % t['B'].sum(), 'bins', len(t['B']), 'position %.1f' % t['pos_bin'])
    f.Close()
    keys = sorted(toys[0])
    o = {}
    for q in keys:
        a = np.empty(len(toys), object); a[:] = [t[q] for t in toys]; o[q] = a
    np.savez_compressed(out_npz, **o)
