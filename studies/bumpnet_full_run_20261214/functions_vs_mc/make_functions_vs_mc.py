"""Functions vs CMS MC: BumpNet performance of our network (full run 14 Dec 2026, network 152430741, best_model.ckpt,
epoch 498) split by background type, paper-style (arXiv:2501.05603 Figs. 4-7, 9), for the 10% and the 20% cut.

Reuses the definitions and code of ../scripts/make_paper_figures.py (15 Dec, commit dc44f97):
  Z_LR   = true_z.npy (the training target), Z_pred = pred_z.npy (predict.py output, saved 15 Dec; no new prediction)
  Z_max  = max over bins [floor(c*n), n) with c = 0.1 or 0.2 (first 10% / 20% of bins excluded); "all bins": c = 0
  dZmax  = Z_max^pred - Z_max^LR;  rel. pos. = bin of Z_max^LR / n  (as 15 Dec)
  position = bin of Z_max^pred - injected bin (argmax signal_shape), only signals injected outside the excluded bins
  false alarm = no-signal histogram with Z_max^pred > 5
  types: function, MC (training shapes), combination (training shapes), held-out MC; from the job-1 provenance files
  functional form: the function histogram's name = <form>_<p0>_<p1>[_<n>] (BumpNet function.py), form = the longest of
  the 11 configured background_functions that prefixes the name. Only pure functions (no combination partner).
All inputs are read-only. Writes PNGs and one JSON to --out.
Usage: python make_functions_vs_mc.py --run RUN_DIR --pred PRED_DIR --cfg RUN_CONFIG --out OUT_DIR
"""
import argparse, json, os
import numpy as np
import yaml
from scipy.stats import rankdata
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

ap = argparse.ArgumentParser()
ap.add_argument('--run', required=True)
ap.add_argument('--pred', required=True)
ap.add_argument('--cfg', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--threshold', type=float, default=5.0)
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
CUTS = [10, 20]
BLUE, ORANGE, AQUA, YELLOW, GREY, INK = '#257de0', '#f47230', '#00b894', '#f2a600', '#666666', '#191919'
TYPES = ['function', 'MC', 'held-out MC', 'combination']
LABEL = {'function': 'analytic functions', 'MC': 'training CMS MC', 'held-out MC': 'held-out CMS MC', 'combination': 'combinations'}
COL = {'function': BLUE, 'MC': ORANGE, 'combination': AQUA, 'held-out MC': YELLOW}
PAPER = {'functions': {'dzmax_mean': -0.089, 'dzmax_std': 0.53, 'fa': 0.048, 'auc_bn': 0.875, 'auc_lr': 0.898},
         'Dark Machines': {'dzmax_mean': -0.11, 'dzmax_std': 0.75, 'fa': 0.129, 'auc_bn': 0.872, 'auc_lr': 0.913}}
plt.rcParams.update({'font.size': 9, 'axes.edgecolor': GREY, 'axes.labelcolor': INK, 'xtick.color': GREY,
                     'ytick.color': GREY, 'legend.frameon': False, 'figure.dpi': 110})
FORMS = sorted(yaml.safe_load(open(a.cfg))['function']['background_functions'], key=len, reverse=True)
SETS = {  # name: (test dir, pred dir, kind, shapes, provenance)
    'trainshapes_sig': ('test/trainshapes/percent_with_signal_1.0', 'trainshapes/percent_with_signal_1.0', 'sig', 'train', 'test_trainshapes_sig'),
    'trainshapes_bkg': ('test/trainshapes/percent_with_signal_0.0', 'trainshapes/percent_with_signal_0.0', 'bkg', 'train', 'test_trainshapes_nosig'),
    'heldout_sig': ('test/heldout/percent_with_signal_1.0', 'heldout/percent_with_signal_1.0', 'sig', 'heldout', 'test_heldout_sig'),
    'heldout_bkg': ('test/heldout/percent_with_signal_0.0', 'heldout/percent_with_signal_0.0', 'bkg', 'heldout', 'test_heldout_nosig'),
}


def form_of(name):
    for f in FORMS:
        if name.startswith(f + '_'):
            return f
    raise ValueError(f'no functional form for {name}')


def summarise(name):
    tdir, pdir, kind, shapes, prov = SETS[name]
    tdir, pdir = f'{a.run}/merged/{tdir}', f'{a.pred}/{pdir}'
    tz = np.load(f'{tdir}/true_z.npy', allow_pickle=True); pz = np.load(f'{pdir}/pred_z.npy', allow_pickle=True)
    sig = np.load(f'{tdir}/signal_shape.npy', allow_pickle=True)
    names = np.load(f'{tdir}/names.npy', allow_pickle=True).reshape(len(tz), -1)[:, 0]
    if os.path.exists(f'{pdir}/names.npy'):
        pn = np.load(f'{pdir}/names.npy', allow_pickle=True).reshape(len(pz), -1)[:, 0]
        assert len(pn) == len(names) and all(str(x) == str(y) for x, y in zip(pn, names)), f'{name}: name order differs'
    wzm = np.array([np.ravel(x)[:2].astype(float) for x in np.load(f'{tdir}/wanted_z_and_mu.npy', allow_pickle=True)])
    n = len(tz); assert len(pz) == n
    keys = ['nb', 'inj', 't0', 'p0', 'ta0', 'pa0'] + [f'{k}{c}' for c in CUTS for k in ('s', 't', 'p', 'ta', 'pa')]
    r = {k: np.empty(n) for k in keys}
    for i in range(n):
        t = np.asarray(tz[i], float).ravel(); p = np.asarray(pz[i], float).ravel(); nb = len(t)
        assert len(p) == nb
        r['nb'][i] = nb; r['inj'][i] = np.argmax(np.asarray(sig[i], float).ravel())
        r['t0'][i], r['p0'][i], r['ta0'][i], r['pa0'][i] = t.max(), p.max(), t.argmax(), p.argmax()
        for c in CUTS:
            s0 = int(c / 100 * nb)
            r[f's{c}'][i] = s0
            r[f't{c}'][i], r[f'p{c}'][i] = t[s0:].max(), p[s0:].max()
            r[f'ta{c}'][i], r[f'pa{c}'][i] = s0 + t[s0:].argmax(), s0 + p[s0:].argmax()
    pv = np.load(f'{a.run}/provenance/{prov}.npz', allow_pickle=True); table = [str(x) for x in pv['name_table']]
    assert len(pv['host_idx']) == n
    host = np.array([table[i] for i in pv['host_idx']]); partner = np.array([table[i] if i >= 0 else '' for i in pv['partner_idx']])
    cat = np.array(['combination' if q else ('MC' if h.startswith('mass_') else 'function') for h, q in zip(host, partner)])
    group = np.where(cat == 'MC', 'held-out MC', cat) if shapes == 'heldout' else cat
    form = np.array([form_of(h) if g == 'function' else '' for h, g in zip(host, group)])
    r.update(name=name, kind=kind, n=n, z_wanted=wzm[:, 0], mu=wzm[:, 1], group=group, host=host, partner=partner,
             weight=np.asarray(pv['weight'], float), form=form, tdir=tdir, pdir=pdir)
    print(f'{name}: {n:,} histograms', {g: int((group == g).sum()) for g in sorted(set(group))}, flush=True)
    return r


S = {k: summarise(k) for k in SETS}


def get(kind, field, sel=None):
    """field of all histograms of this kind (sig/bkg); sel = function(set) -> boolean mask"""
    return np.concatenate([s[field][sel(s) if sel else np.ones(s['n'], bool)] for s in S.values() if s['kind'] == kind])


def by_type(g):
    return lambda s: s['group'] == g


def by_form(f):
    return lambda s: (s['group'] == 'function') & (s['form'] == f)


def auc(pos, neg):
    r = rankdata(np.concatenate([pos, neg])); return float((r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def roc_curve(pos, neg):
    thr = np.unique(np.quantile(np.concatenate([pos, neg]), np.linspace(0, 1, 401)))[::-1]
    return np.array([(neg >= t).mean() for t in thr]), np.array([(pos >= t).mean() for t in thr])


def profile(x, y, edges, nmin=20):
    idx = np.digitize(x, edges) - 1; c, m, sd = [], [], []
    for b in range(len(edges) - 1):
        yy = y[idx == b]
        if len(yy) >= nmin:
            c.append((edges[b] + edges[b + 1]) / 2); m.append(yy.mean()); sd.append(yy.std())
    return np.array(c), np.array(m), np.array(sd)


def h2d(ax, x, y, xe, ye, prof_edges=None, cbar=True):
    h = ax.hist2d(x, y, bins=[xe, ye], norm=LogNorm(), cmap='Blues', rasterized=True)
    if cbar:
        plt.colorbar(h[3], ax=ax, pad=0.01).set_label('histograms', color=GREY)
    if prof_edges is not None:
        c, m, sd = profile(x, y, prof_edges)
        ax.plot(c, m, color=ORANGE, lw=2, label='mean')
        ax.plot(c, m + sd, color=ORANGE, lw=1, ls='--', label='mean ± 1 std'); ax.plot(c, m - sd, color=ORANGE, lw=1, ls='--')
    ax.axhline(0, color=GREY, lw=0.6)


def stats(c, sel):
    """all numbers for one selection (type or form) at cut c (0 = all bins)"""
    tS, pS, tB, pB = get('sig', f't{c}', sel), get('sig', f'p{c}', sel), get('bkg', f't{c}', sel), get('bkg', f'p{c}', sel)
    d = pS - tS
    inj, pa = get('sig', 'inj', sel), get('sig', f'pa{c}', sel)
    ok = inj >= (get('sig', f's{c}', sel) if c else 0); dp = (pa - inj)[ok]; ok2 = ok & (tS >= 2)
    rel = get('sig', f'ta{c}', sel) / get('sig', 'nb', sel)
    out = {'n_signal': int(len(tS)), 'n_nosignal': int(len(tB)),
           'dzmax_mean': float(d.mean()), 'dzmax_std': float(d.std()),
           'dzmax_width68_half': float((np.percentile(d, 84) - np.percentile(d, 16)) / 2),
           'false_alarm_rate_pct': float(100 * (pB > a.threshold).mean()), 'n_false_alarms': int((pB > a.threshold).sum()),
           'lr_maxz_gt5_nosignal_pct': float(100 * (tB > a.threshold).mean()),
           'auc_bumpnet': auc(pS, pB), 'auc_likelihood_ratio': auc(tS, tB),
           'pos_n': int(ok.sum()), 'pos_within_1_pct': float(100 * (abs(dp) <= 1).mean()),
           'pos_within_1_zlr_ge_2_pct': float(100 * (abs((pa - inj)[ok2]) <= 1).mean()) if ok2.any() else None,
           'dzmax_by_zlr': {}, 'dzmax_by_relpos': {}}
    for lo, hi in [(0, 2), (2, 4), (4, 6), (6, 8), (8, 10), (10, 99)]:
        m = (tS >= lo) & (tS < hi)
        if m.sum() >= 20:
            out['dzmax_by_zlr'][f'{lo}-{hi}'] = {'n': int(m.sum()), 'mean': float(d[m].mean()), 'std': float(d[m].std())}
    for lo, hi in [(0, .1), (.1, .2), (.2, .3), (.3, .5), (.5, .7), (.7, .9), (.9, 1.01)]:
        m = (rel >= lo) & (rel < hi)
        if m.sum() >= 20:
            out['dzmax_by_relpos'][f'{lo:.1f}-{hi:.1f}'] = {'n': int(m.sum()), 'mean': float(d[m].mean()), 'std': float(d[m].std())}
    return out


NUM = {'definitions': __doc__, 'paper': PAPER, 'types': {}, 'forms': {}, 'shapes_worst': {}}
for c in [0] + CUTS:
    NUM['types'][str(c)] = {g: stats(c, by_type(g)) for g in TYPES}
    NUM['types'][str(c)]['all'] = stats(c, None)
for c in CUTS:
    forms = sorted(set(get('sig', 'form', by_type('function'))))
    NUM['forms'][str(c)] = {f: stats(c, by_form(f)) for f in forms}
    # per individual function shape (10 per form): std of dZmax and false alarms, the 10 worst by std
    hs, hb = get('sig', 'host', by_type('function')), get('bkg', 'host', by_type('function'))
    dS = get('sig', f'p{c}', by_type('function')) - get('sig', f't{c}', by_type('function'))
    pB = get('bkg', f'p{c}', by_type('function'))
    rows = []
    for h in sorted(set(hs)):
        m, mb = hs == h, hb == h
        rows.append({'shape': h, 'n_signal': int(m.sum()), 'dzmax_mean': float(dS[m].mean()), 'dzmax_std': float(dS[m].std()),
                     'n_nosignal': int(mb.sum()), 'n_false_alarms': int((pB[mb] > a.threshold).sum())})
    NUM['shapes_worst'][str(c)] = sorted(rows, key=lambda x: -x['dzmax_std'])[:15]
    NUM['shapes_most_false_alarms_' + str(c)] = sorted(rows, key=lambda x: -x['n_false_alarms'])[:10]

json.dump(NUM, open(f'{a.out}/numbers_functions_vs_mc.json', 'w'), indent=1)
for c in [0] + CUTS:
    print(f'--- cut {c}%')
    for g, x in NUM['types'][str(c)].items():
        print(f"{g:12s} n={x['n_signal']:7d} dZ {x['dzmax_mean']:+.3f}/{x['dzmax_std']:.3f}  FA {x['false_alarm_rate_pct']:.3f}% ({x['n_false_alarms']})"
              f"  AUC {x['auc_bumpnet']:.3f}/{x['auc_likelihood_ratio']:.3f}  pos±1 {x['pos_within_1_pct']:.1f}%")
for c in CUTS:
    print(f'--- forms, cut {c}%')
    for f, x in NUM['forms'][str(c)].items():
        print(f"{f:20s} n={x['n_signal']:6d} dZ {x['dzmax_mean']:+.3f}/{x['dzmax_std']:.3f}  FA {x['false_alarm_rate_pct']:.3f}% ({x['n_false_alarms']}/{x['n_nosignal']})"
              f"  AUC {x['auc_bumpnet']:.3f}/{x['auc_likelihood_ratio']:.3f}")


def finish(fig, fname, title):
    fig.suptitle(title, fontsize=10, color=INK); fig.tight_layout(); fig.savefig(f'{a.out}/{fname}', dpi=85); plt.close(fig)


ye = np.linspace(-4, 4, 81)
for c in CUTS:
    T = NUM['types'][str(c)]; T0 = NUM['types']['0']
    # (a) paper Fig. 5: dZmax vs relative position, all bins (top) and first c% excluded (bottom), per type
    fig, axs = plt.subplots(2, 4, figsize=(20, 8.6))
    for j, g in enumerate(TYPES):
        for row, cc in [(0, 0), (1, c)]:
            t, p = get('sig', f't{cc}', by_type(g)), get('sig', f'p{cc}', by_type(g)); rel = get('sig', f'ta{cc}', by_type(g)) / get('sig', 'nb', by_type(g))
            ax = axs[row, j]; h2d(ax, rel, np.clip(p - t, -3.99, 3.99), np.linspace(0, 1, 51), ye, np.linspace(cc / 100, 1, 19 if cc else 21))
            x = (T0 if cc == 0 else T)[g]
            ax.set_title(f"{LABEL[g]}, {'all bins' if cc == 0 else f'first {c}% excluded'}\nmean {x['dzmax_mean']:+.3f}, std {x['dzmax_std']:.3f} (n={x['n_signal']:,})", fontsize=9)
            ax.set_xlabel('relative position of $Z^{LR}_{max}$'); ax.set_ylabel(r'$\Delta Z_{max}$')
    axs[1, 0].legend(fontsize=8, loc='lower right')
    finish(fig, f'cut{c}_a_dzmax_vs_relpos.png', f'ΔZmax = Zmax(BumpNet) − Zmax(LR) vs relative position, per background type (paper Fig. 5). Top: all bins; bottom: first {c}% excluded')

    # (b) paper Fig. 6: dZmax vs Zmax(LR)
    fig, axs = plt.subplots(1, 4, figsize=(20, 4.4))
    for ax, g in zip(axs, TYPES):
        t, p = get('sig', f't{c}', by_type(g)), get('sig', f'p{c}', by_type(g))
        h2d(ax, np.clip(t, 0, 11.99), np.clip(p - t, -3.99, 3.99), np.linspace(0, 12, 61), ye, np.arange(0, 12.5, 0.5))
        x = T[g]; ax.set_title(f"{LABEL[g]} (n={x['n_signal']:,})\nmean {x['dzmax_mean']:+.3f}, std {x['dzmax_std']:.3f}", fontsize=9)
        ax.set_xlabel('$Z^{LR}_{max}$'); ax.set_ylabel(r'$\Delta Z_{max}$')
    axs[0].legend(fontsize=8, loc='lower left')
    finish(fig, f'cut{c}_b_dzmax_vs_zlr.png', f'ΔZmax vs true maximum significance Zmax(LR), per background type (paper Fig. 6); first {c}% of bins excluded')

    # (c) paper Fig. 7: predicted - true position, all signals (top) and Zmax(LR) >= 2 (bottom)
    fig, axs = plt.subplots(2, 4, figsize=(20, 8.6)); ye2 = np.arange(-40.5, 41.5, 1)
    for j, g in enumerate(TYPES):
        inj, s0, pa, t = get('sig', 'inj', by_type(g)), get('sig', f's{c}', by_type(g)), get('sig', f'pa{c}', by_type(g)), get('sig', f't{c}', by_type(g))
        nbmax = int(get('sig', 'nb', by_type(g)).max()); xe = np.arange(-0.5, nbmax + 0.5, max(1, nbmax // 60))
        for row, m, ttl in [(0, inj >= s0, 'all signals'), (1, (inj >= s0) & (t >= 2), r'$Z^{LR}_{max} \geq 2$')]:
            dp = (pa - inj)[m]; ax = axs[row, j]; h2d(ax, inj[m], np.clip(dp, -40, 40), xe, ye2)
            ax.set_title(f"{LABEL[g]}, {ttl}\n{m.sum():,} histograms, {(abs(dp) <= 1).mean():.1%} within ±1 bin", fontsize=9)
            ax.set_xlabel('injected signal position [bin]'); ax.set_ylabel('predicted − true position [bins]')
    finish(fig, f'cut{c}_c_position.png', f'Predicted − true bump position (paper Fig. 7); signals injected outside the first {c}% of bins (clipped at ±40)')

    # (d) paper Fig. 9: Zmax distributions and ROC
    fig, axs = plt.subplots(2, 4, figsize=(20, 8.6)); be = np.linspace(0, 14, 71)
    for j, g in enumerate(TYPES):
        tS, pS, tB, pB = (get(k, f'{f}{c}', by_type(g)) for k, f in [('sig', 't'), ('sig', 'p'), ('bkg', 't'), ('bkg', 'p')])
        ax = axs[0, j]
        for v, col, ls, lab in [(tS, ORANGE, '-', 'signal, true $Z_{LR}$'), (pS, ORANGE, ':', 'signal, BumpNet'),
                                (tB, BLUE, '-', 'no signal, true $Z_{LR}$'), (pB, BLUE, ':', 'no signal, BumpNet')]:
            ax.hist(np.clip(v, 0, 13.99), bins=be, histtype='step', color=col, ls=ls, lw=1.6, density=True, label=lab)
        x = T[g]; ax.set_yscale('log'); ax.axvline(a.threshold, color=GREY, lw=0.6)
        ax.set_title(f"{LABEL[g]}\nfalse alarms (no signal, BumpNet Zmax > 5): {x['false_alarm_rate_pct']:.3f}% ({x['n_false_alarms']}/{x['n_nosignal']:,})", fontsize=9)
        ax.set_xlabel('maximum significance per histogram'); ax.set_ylabel('fraction (normalised)')
        ax = axs[1, j]; f1, t1 = roc_curve(pS, pB); f2, t2 = roc_curve(tS, tB)
        ax.plot(f1, t1, color=ORANGE, lw=2, label=f"BumpNet, AUC {x['auc_bumpnet']:.3f}")
        ax.plot(f2, t2, color=BLUE, lw=2, ls='--', label=f"likelihood ratio, AUC {x['auc_likelihood_ratio']:.3f}")
        ax.plot([0, 1], [0, 1], color=GREY, lw=0.5); ax.set_xlabel('false positive rate'); ax.set_ylabel('true positive rate'); ax.legend(fontsize=8, loc='lower right')
    axs[0, 0].legend(fontsize=7.5, loc='upper right')
    finish(fig, f'cut{c}_d_maxz_roc.png', f'Maximum significance, signal vs no signal (top) and ROC curves (bottom), per background type (paper Fig. 9); first {c}% excluded')

    # (e) per functional form: table + bars
    F = NUM['forms'][str(c)]; forms = sorted(F, key=lambda f: -F[f]['dzmax_std'])
    fig = plt.figure(figsize=(20, 9.5)); gs = fig.add_gridspec(2, 4, height_ratios=[1, 1.05], hspace=0.45)
    ref = T['MC']
    for j, (k, ttl, scale, refv) in enumerate([('dzmax_mean', 'ΔZmax mean', 1, ref['dzmax_mean']), ('dzmax_std', 'ΔZmax std', 1, ref['dzmax_std']),
                                               ('false_alarm_rate_pct', 'false alarms, no signal, pred. Zmax > 5 [%]', 1, ref['false_alarm_rate_pct']),
                                               ('auc_bumpnet', 'AUC BumpNet (black dash: LR)', 1, None)]):
        ax = fig.add_subplot(gs[0, j]); vals = [F[f][k] for f in forms]
        ax.bar(range(len(forms)), vals, color=BLUE, width=0.7)
        if k == 'auc_bumpnet':
            for q, f in enumerate(forms):
                ax.hlines(F[f]['auc_likelihood_ratio'], q - 0.35, q + 0.35, color=INK, ls='--', lw=1.2)
            ax.set_ylim(0.5, 1)
        if refv is not None:
            ax.axhline(refv, color=ORANGE, lw=1.4, ls='--', label='training CMS MC')
            ax.legend(fontsize=8)
        ax.axhline(0, color=GREY, lw=0.5)
        ax.set_xticks(range(len(forms))); ax.set_xticklabels(forms, rotation=60, ha='right', fontsize=8); ax.set_title(ttl, fontsize=9)
        for sp in ('top', 'right'):
            ax.spines[sp].set_visible(False)
    ax = fig.add_subplot(gs[1, :]); ax.axis('off')
    head = ['functional form', 'signal hists', 'ΔZmax mean', 'ΔZmax std', 'no-signal hists', 'false alarms', 'false-alarm rate', 'AUC BumpNet', 'AUC LR', 'pos. ±1 bin']
    cells = [[f, f"{F[f]['n_signal']:,}", f"{F[f]['dzmax_mean']:+.3f}", f"{F[f]['dzmax_std']:.3f}", f"{F[f]['n_nosignal']:,}", str(F[f]['n_false_alarms']),
              f"{F[f]['false_alarm_rate_pct']:.3f}%", f"{F[f]['auc_bumpnet']:.3f}", f"{F[f]['auc_likelihood_ratio']:.3f}", f"{F[f]['pos_within_1_pct']:.1f}%"] for f in forms]
    for g in ['function', 'MC', 'held-out MC']:
        x = T[g]; cells.append([f'ALL {LABEL[g]}', f"{x['n_signal']:,}", f"{x['dzmax_mean']:+.3f}", f"{x['dzmax_std']:.3f}", f"{x['n_nosignal']:,}", str(x['n_false_alarms']),
                                f"{x['false_alarm_rate_pct']:.3f}%", f"{x['auc_bumpnet']:.3f}", f"{x['auc_likelihood_ratio']:.3f}", f"{x['pos_within_1_pct']:.1f}%"])
    tb = ax.table(cellText=cells, colLabels=head, loc='center', cellLoc='center'); tb.auto_set_font_size(False); tb.set_fontsize(8); tb.scale(1, 1.25)
    for (r_, c_), cell in tb.get_celld().items():
        cell.set_edgecolor('#dddddd')
        if r_ == 0 or r_ > len(forms):
            cell.set_text_props(weight='bold')
    fig.suptitle(f'Analytic functions split by functional form (paper eq. 2.1; sorted by ΔZmax std); first {c}% of bins excluded. '
                 f'About 10 shapes per form; false-alarm counts are small (few per form)', fontsize=10)
    fig.savefig(f'{a.out}/cut{c}_e_function_forms.png', dpi=85, bbox_inches='tight'); plt.close(fig)

    # (f) worst function cases, paper Fig. 4 style: 4 largest |dZmax| (signal) + 4 largest pred. Zmax without signal
    picks = []
    s = S['trainshapes_sig']; m = np.where(s['group'] == 'function')[0]; d = (s[f'p{c}'] - s[f't{c}'])[m]
    picks += [('trainshapes_sig', int(i), 'largest |ΔZmax|') for i in m[np.argsort(-abs(d))[:4]]]
    s = S['trainshapes_bkg']; m = np.where(s['group'] == 'function')[0]; p = s[f'p{c}'][m]
    picks += [('trainshapes_bkg', int(i), 'false alarm, no signal') for i in m[np.argsort(-p)[:4]]]
    fig = plt.figure(figsize=(20, 12)); outer = fig.add_gridspec(2, 4, hspace=0.35, wspace=0.3)
    cache = {}
    for j, (sn, i, why) in enumerate(picks):
        s = S[sn]
        def load(f, d=None):
            key = (sn, f)
            if key not in cache:
                cache[key] = np.load(f"{d or s['tdir']}/{f}.npy", allow_pickle=True)
            return np.asarray(cache[key][i], float).ravel()
        bc, bk, ed, sg, zl, zp = load('bin_content'), load('background'), load('bin_edges'), load('signal_shape'), load('true_z'), load('pred_z', s['pdir'])
        sg = sg * s['mu'][i] if s['kind'] == 'sig' else sg * 0; x = 0.5 * (ed[:-1] + ed[1:]); s0 = int(s[f's{c}'][i])
        inner = outer[j // 4, j % 4].subgridspec(3, 1, height_ratios=[2, 1, 1.3], hspace=0)
        a0, a1, a2 = (fig.add_subplot(inner[q]) for q in range(3))
        a0.step(x, bc, where='mid', color=INK, lw=1, label='observed (pseudo-data)'); a0.plot(x, bk, color=GREY, lw=1, ls='--', label='true background')
        a0.set_yscale('log'); a0.set_ylabel('events / bin')
        a1.step(x, sg, where='mid', color=ORANGE, lw=1.2); a1.set_ylabel('injected\nsignal', fontsize=8)
        a2.plot(x, zl, color=BLUE, lw=1.5, label='true $Z_{LR}$'); a2.plot(x, zp, color=ORANGE, lw=1.5, ls='--', label='BumpNet $Z_{pred}$')
        a2.axhline(0, color=GREY, lw=0.5); a2.set_ylabel('Z / bin'); a2.set_xlabel('x (generated axis)')
        for ax in (a0, a1, a2):
            ax.axvspan(ed[0], ed[s0], color=GREY, alpha=0.12, lw=0); ax.set_xlim(ed[0], ed[-1])
        for ax in (a0, a1):
            ax.tick_params(labelbottom=False)
        a0.set_title(f"{why}\n{s['host'][i]}  ({int(s['nb'][i])} bins)", fontsize=8, color=INK, loc='left')
        a2.text(0.02, 0.92, f"$Z^{{LR}}_{{max}}$={s[f't{c}'][i]:.2f}  $Z^{{pred}}_{{max}}$={s[f'p{c}'][i]:.2f}", transform=a2.transAxes, fontsize=8, va='top')
        if j == 0:
            a0.legend(fontsize=7, loc='upper right'); a2.legend(fontsize=7, loc='upper right')
    fig.suptitle(f'Analytic functions: worst cases (top: largest |ΔZmax| with signal; bottom: highest BumpNet Zmax without signal). '
                 f'Grey band = first {c}% of bins, excluded; style of paper Fig. 4', fontsize=10)
    fig.savefig(f'{a.out}/cut{c}_f_function_worst_examples.png', dpi=80, bbox_inches='tight'); plt.close(fig)
    del cache

    # (h) where: mean and std of dZmax vs relative position and vs Zmax(LR), one line per type
    fig, axs = plt.subplots(1, 4, figsize=(20, 4.4))
    for g in TYPES:
        t, p = get('sig', f't{c}', by_type(g)), get('sig', f'p{c}', by_type(g)); rel = get('sig', f'ta{c}', by_type(g)) / get('sig', 'nb', by_type(g))
        for k, (xv, edges) in enumerate([(rel, np.linspace(c / 100, 1, 17)), (t, np.arange(0, 12.5, 1))]):
            cc_, m_, sd_ = profile(xv, p - t, edges, nmin=50)
            axs[2 * k].plot(cc_, m_, color=COL[g], lw=2, marker='o', ms=3, label=LABEL[g])
            axs[2 * k + 1].plot(cc_, sd_, color=COL[g], lw=2, marker='o', ms=3, label=LABEL[g])
    for ax, ttl, xl in zip(axs, ['ΔZmax mean', 'ΔZmax std', 'ΔZmax mean', 'ΔZmax std'],
                           ['relative position of $Z^{LR}_{max}$'] * 2 + ['$Z^{LR}_{max}$'] * 2):
        ax.set_title(ttl + ' vs ' + xl.split(' of ')[0].replace('$Z^{LR}_{max}$', 'Zmax(LR)'), fontsize=9); ax.set_xlabel(xl); ax.axhline(0, color=GREY, lw=0.5)
        for sp in ('top', 'right'):
            ax.spines[sp].set_visible(False)
    axs[1].axhline(PAPER['functions']['dzmax_std'], color=BLUE, ls=':', lw=1, label='paper, functions (0.53)')
    axs[1].axhline(PAPER['Dark Machines']['dzmax_std'], color=GREY, ls=':', lw=1, label='paper, Dark Machines (0.75)')
    axs[1].legend(fontsize=8)
    finish(fig, f'cut{c}_g_where_profiles.png', f'Where are functions worse? Mean and spread of ΔZmax by position and by significance, per type; first {c}% excluded')
print('done; files:', sorted(os.listdir(a.out)))
