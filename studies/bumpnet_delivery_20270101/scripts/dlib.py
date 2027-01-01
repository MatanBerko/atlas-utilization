"""Shared by all steps: templates, seeds, windows, Z_LR (see ../DEFINITIONS.md)."""
import contextlib, io, os, re, sys, warnings
import numpy as np
sys.dont_write_bytecode = True
W0 = '/storage/agrp/berkom/bumpnet/work'; BN = '/storage/agrp/berkom/bumpnet/BumpNet-main'
MC_RUN = f'{W0}/full_20261214/run'
LQ_DIR = '/storage/agrp/berkom/lq_injection_20261215/inputs/CMS_delivary_14_Dec/LQ_signals'
LQ_FILE = 'CMS_2016GH_LQToBMu_M-{}_pair_signal_nopeakcut_normalised_2026-12-13.root'
SEED, N_PE, EXCL = 20270101, 100, 0.2
SAMPLES = {0: None, 1: 500, 2: 700, 3: 1000}; S_HALF = 9
CHECK = 'mass_m1b0_cat_0ex_2mx_1jx_1bx_width_10.0'
ARIEL = {'ee_bb': ('2ex_0mx_0jx_2bx', ['e0b0', 'e1b1', 'e0b1', 'e1b0']),
         'emu_bb': ('1ex_1mx_0jx_2bx', ['e0b0', 'e0b1', 'm0b0', 'm0b1']),
         'mumu_bb': ('0ex_2mx_0jx_2bx', ['m0b0', 'm1b1', 'm0b1', 'm1b0', 'm0m1', 'b0b1', 'm0m1b0b1']),
         'mumu_bj': ('0ex_2mx_1jx_1bx', ['m0b0', 'm1b0', 'm0j0', 'm1j0']),
         'mumu_jj': ('0ex_2mx_2jx_0bx', ['m0j0', 'm0j1', 'm1j0', 'm1j1']),
         'mumu_b': ('0ex_2mx_0jx_1bx', ['m0b0', 'm1b0'])}
ARIEL_NAMES = [f'mass_{m}_cat_{c}_width_10.0' for c, ms in ARIEL.values() for m in ms]
strip = lambda n: n[4:] if n.startswith('ROI_') else n
used0 = lambda n: int(np.floor(EXCL * n))


def obj(xs):
    r = np.empty(len(xs), dtype=object); r[:] = list(xs); return r


def smooth():
    """{name: (edges, smooth background)} of the accepted shapes, sorted by name, and {name: 'training'|'held out'}"""
    L = lambda p: np.load(f'{MC_RUN}/{p}', allow_pickle=True).ravel()
    d = {str(n): (np.asarray(e, float), np.asarray(b, float)) for n, e, b in
         zip(L('smoothed/NOSYS/names.npy'), L('smoothed/NOSYS/bin_edges.npy'), L('smoothed/NOSYS/background.npy'))}
    d = dict(sorted(d.items())); st = {}
    for k, lab in (('train_pool', 'training'), ('heldout', 'held out')):
        for n in L(f'holdout/{k}/NOSYS/names.npy'):
            assert str(n) in d and str(n) not in st; st[str(n)] = lab
    assert len(d) == len(st) == 282 and list(st.values()).count('training') == 212
    assert all(np.all(np.diff(e) == 10) and len(e) == len(b) + 1 and b.min() > 0 for e, b in d.values())
    return d, st


def lq(mass):
    """{name: (content, variance)} on the 0-10 TeV grid of 10 GeV bins"""
    import uproot
    out = {}
    with uproot.open(f'{LQ_DIR}/{LQ_FILE.format(mass)}') as f:
        for k in f.keys(cycle=False):
            h = f[k]; e = h.axis().edges(); assert len(e) == 1001 and e[0] == 0 and np.allclose(np.diff(e), 10) and strip(k) not in out
            out[strip(k)] = (np.asarray(h.values(), float), np.asarray(h.variances(), float))
    assert all((v >= 0).all() for v, _ in out.values())
    return out


def window(v, e):
    i = int(round(e[0] / 10)); return v[i:i + len(e) - 1]


def draws(s, h, mean, n=N_PE):
    return np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=(s, h))).poisson(mean, size=(N_PE, len(mean)))[:n]


def zlr(args):
    """BumpNet's per-bin likelihood-ratio Z; the loop of Workspace.z_scan, but a bin with exactly no excess gives 0 instead of dropping the whole histogram."""
    data, b, e = args
    warnings.filterwarnings('ignore')
    for p in (BN, f'{BN}/sample_generation'):
        if p not in sys.path: sys.path.insert(0, p)
    from workspace import Workspace
    import signals
    w = Workspace({'bkg_hist': np.asarray(b, float), 'bin_edges': np.asarray(e, float), 'hypo_sig': {'function': 'gaussian', 'width': 1.0}, 'hypo_sig_func': signals.gaussian})
    w.data = np.asarray(data, float); z = np.zeros(len(b))
    with contextlib.redirect_stdout(io.StringIO()):
        for j, x in enumerate(w.bin_centers):
            w.M_hypo, w.W_hypo = x, w.bin_widths[j] * w.W_hypo_bins; w.update(); z[j] = w.hypo_test()['z0']
    return z       # nan (rounding at zero excess) is kept here and counted by the callers


def zmax(z, c=None, half=2):
    """(Z, bin) of the maximum in the used bins, or within +-half bins of bin c"""
    a = used0(len(z)); b = len(z)
    if c is not None: a, b = max(a, c - half), min(b, c + half + 1)
    k = a + int(np.nanargmax(z[a:b])); return float(z[k]), k
