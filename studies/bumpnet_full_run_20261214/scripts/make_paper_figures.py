"""Figures of arXiv:2501.05603 (BumpNet paper) section 3.1, remade for OUR network on OUR four test sets.

Reads (read-only) the test sets (generate/merge format), the network's predictions (predict.py: pred_z.npy) and the
provenance files of job 1 (category per histogram: MC / function / combination). Writes only to --out.

Same definitions as evaluate_bumpnet.py and the paper (sec. 3.1):
  Z_LR      = true_z.npy (per-bin likelihood-ratio significance against the true background, the training target)
  Z_pred    = pred_z.npy (BumpNet's per-bin output)
  Z_max     = max over the bins [floor(0.1 n), n) (first 10% of bins excluded), unless a panel says "all bins"
  dZmax     = Z_max^pred - Z_max^LR
  rel. pos. = (bin of Z_max^LR) / n
  position  = bin of Z_max^pred - injected bin (argmax of signal_shape), injected bin outside the first 10%
  injected signal events = signal_shape * mu (mu = wanted_z_and_mu[:,1]), as BumpNet's plotting/performance_util.py
Groups: function, MC, combination (training-shape test sets) and held-out MC (held-out test sets).

Figures: figA_examples.png (paper Fig. 4), figB_dzmax_vs_relpos.png (Fig. 5), figC_dzmax_vs_zlr.png (Fig. 6),
figD_position.png (Fig. 7), figE_maxz_roc.png (Fig. 9), figF_by_group.png (our split). Plus summary_numbers.json
(every number shown) and per_histogram_summary.npz (one row per histogram; stays on the cluster).
Usage: python make_paper_figures.py --run RUN_DIR --pred PRED_DIR --out OUT_DIR
"""
import argparse, json, os
import numpy as np
from scipy.stats import rankdata
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

ap = argparse.ArgumentParser()
ap.add_argument('--run', required=True)
ap.add_argument('--pred', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--threshold', type=float, default=5.0)
ap.add_argument('--seed', type=int, default=7, help='choice of the 6 example histograms')
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
EXCL = 0.1
BLUE, ORANGE, AQUA, YELLOW, GREY, INK = '#257de0', '#f47230', '#00b894', '#f2a600', '#666666', '#191919'
GROUP_COL = {'function': BLUE, 'MC': ORANGE, 'combination': AQUA, 'held-out MC': YELLOW}
plt.rcParams.update({'font.size': 9, 'axes.edgecolor': GREY, 'axes.labelcolor': INK, 'xtick.color': GREY,
                     'ytick.color': GREY, 'axes.grid': False, 'legend.frameon': False, 'figure.dpi': 110})
SETS = {  # name: (test dir, pred dir, kind, shapes, provenance)
    'trainshapes_sig': ('test/trainshapes/percent_with_signal_1.0', 'trainshapes/percent_with_signal_1.0', 'sig', 'train', 'test_trainshapes_sig'),
    'trainshapes_bkg': ('test/trainshapes/percent_with_signal_0.0', 'trainshapes/percent_with_signal_0.0', 'bkg', 'train', 'test_trainshapes_nosig'),
    'heldout_sig': ('test/heldout/percent_with_signal_1.0', 'heldout/percent_with_signal_1.0', 'sig', 'heldout', 'test_heldout_sig'),
    'heldout_bkg': ('test/heldout/percent_with_signal_0.0', 'heldout/percent_with_signal_0.0', 'bkg', 'heldout', 'test_heldout_nosig'),
}


def summarise(name):
    tdir, pdir, kind, shapes, prov = SETS[name]
    tdir, pdir = f'{a.run}/merged/{tdir}', f'{a.pred}/{pdir}'
    tz = np.load(f'{tdir}/true_z.npy', allow_pickle=True); pz = np.load(f'{pdir}/pred_z.npy', allow_pickle=True)
    sig = np.load(f'{tdir}/signal_shape.npy', allow_pickle=True)
    names = np.load(f'{tdir}/names.npy', allow_pickle=True).reshape(len(tz), -1)[:, 0]
    if os.path.exists(f'{pdir}/names.npy'):   # predict.py also stores the names: check the order is the same
        pn = np.load(f'{pdir}/names.npy', allow_pickle=True).reshape(len(pz), -1)[:, 0]
        assert len(pn) == len(names) and all(str(x) == str(y) for x, y in zip(pn, names)), f'{name}: name order differs'
    wzm = np.array([np.ravel(x)[:2].astype(float) for x in np.load(f'{tdir}/wanted_z_and_mu.npy', allow_pickle=True)])
    n = len(tz); assert len(pz) == n
    r = {k: np.empty(n) for k in ['nb', 's0', 't_all', 'p_all', 'ta_all', 'pa_all', 't_ex', 'p_ex', 'ta_ex', 'pa_ex', 'inj']}
    for i in range(n):
        t = np.asarray(tz[i], float).ravel(); p = np.asarray(pz[i], float).ravel(); s0 = int(EXCL * len(t))
        assert len(t) == len(p)
        r['nb'][i], r['s0'][i] = len(t), s0
        r['t_all'][i], r['p_all'][i], r['ta_all'][i], r['pa_all'][i] = t.max(), p.max(), t.argmax(), p.argmax()
        r['t_ex'][i], r['p_ex'][i] = t[s0:].max(), p[s0:].max()
        r['ta_ex'][i], r['pa_ex'][i] = s0 + t[s0:].argmax(), s0 + p[s0:].argmax()
        r['inj'][i] = np.argmax(np.asarray(sig[i], float).ravel())
    pv = np.load(f'{a.run}/provenance/{prov}.npz', allow_pickle=True); table = [str(x) for x in pv['name_table']]
    assert len(pv['host_idx']) == n
    host = np.array([table[i] for i in pv['host_idx']]); partner = np.array([table[i] if i >= 0 else '' for i in pv['partner_idx']])
    cat = np.array(['combination' if q else ('MC' if h.startswith('mass_') else 'function') for h, q in zip(host, partner)])
    group = np.where(cat == 'MC', 'held-out MC', cat) if shapes == 'heldout' else cat
    r.update(name=name, kind=kind, shapes=shapes, n=n, z_wanted=wzm[:, 0], mu=wzm[:, 1], cat=cat, group=group,
             host=host, partner=partner, weight=np.asarray(pv['weight'], float), names=names.astype(str))
    print(f'{name}: {n:,} histograms, groups', {g: int((group == g).sum()) for g in sorted(set(group))}, flush=True)
    return r


S = {k: summarise(k) for k in SETS}
np.savez_compressed(f'{a.out}/per_histogram_summary.npz', **{f'{k}__{f}': v for k, s in S.items() for f, v in s.items()
                                                            if isinstance(v, np.ndarray)})


def cat_sets(kind, field, groups=None):
    out = [s[field][(np.isin(s['group'], groups) if groups else np.ones(s['n'], bool))] for s in S.values() if s['kind'] == kind]
    return np.concatenate(out)


def auc(pos, neg):
    r = rankdata(np.concatenate([pos, neg])); return float((r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def roc_curve(pos, neg):
    thr = np.unique(np.quantile(np.concatenate([pos, neg]), np.linspace(0, 1, 401)))[::-1]
    return np.array([(neg >= t).mean() for t in thr]), np.array([(pos >= t).mean() for t in thr])


def profile(x, y, edges):
    idx = np.digitize(x, edges) - 1; c, m, sd, n = [], [], [], []
    for b in range(len(edges) - 1):
        yy = y[idx == b]
        if len(yy) >= 20:
            c.append((edges[b] + edges[b + 1]) / 2); m.append(yy.mean()); sd.append(yy.std()); n.append(len(yy))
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


GROUPS = ['function', 'MC', 'combination', 'held-out MC']
NUM = {'groups': {}, 'all_signal': {}, 'definitions': __doc__}

# ---------------- numbers per group (and for all signal / all no-signal histograms) ----------------
for g in GROUPS + ['all training shapes', 'all']:
    sel = None if g == 'all' else (['function', 'MC', 'combination'] if g == 'all training shapes' else [g])
    tS, pS = cat_sets('sig', 't_ex', sel), cat_sets('sig', 'p_ex', sel)
    tB, pB = cat_sets('bkg', 't_ex', sel), cat_sets('bkg', 'p_ex', sel)
    inj, s0, pa, ta = (cat_sets('sig', f, sel) for f in ['inj', 's0', 'pa_ex', 'ta_ex'])
    d = pS - tS; ok = inj >= s0; dp = (pa - inj)[ok]; ok2 = ok & (tS >= 2); dp2 = (pa - inj)[ok2]
    NUM['groups'][g] = {
        'n_signal': int(len(tS)), 'n_nosignal': int(len(tB)),
        'dzmax_mean': float(d.mean()), 'dzmax_median': float(np.median(d)), 'dzmax_std': float(d.std()),
        'dzmax_width68_half': float((np.percentile(d, 84) - np.percentile(d, 16)) / 2),
        'dzmax_std_zlr_ge_2': float(d[tS >= 2].std()), 'dzmax_mean_zlr_ge_2': float(d[tS >= 2].mean()),
        'false_alarm_rate': float((pB > a.threshold).mean()), 'n_false_alarms': int((pB > a.threshold).sum()),
        'true_maxz_gt5_rate_nosignal': float((tB > a.threshold).mean()),
        'auc_bumpnet': auc(pS, pB), 'auc_likelihood_ratio': auc(tS, tB),
        'pos_n': int(ok.sum()), 'pos_median': float(np.median(dp)), 'pos_width68_half': float((np.percentile(dp, 84) - np.percentile(dp, 16)) / 2),
        'pos_within_0': float((dp == 0).mean()), 'pos_within_1': float((abs(dp) <= 1).mean()), 'pos_within_2': float((abs(dp) <= 2).mean()),
        'pos_within_1_zlr_ge_2': float((abs(dp2) <= 1).mean()), 'pos_n_zlr_ge_2': int(ok2.sum()),
        'pos_within_1_of_zlr_max_bin': float((abs(pa - ta) <= 1).mean()),
    }
for k in ['all_bins', 'excl']:
    t, p = cat_sets('sig', 't_all' if k == 'all_bins' else 't_ex'), cat_sets('sig', 'p_all' if k == 'all_bins' else 'p_ex')
    NUM['all_signal'][f'dzmax_std_{k}'] = float((p - t).std()); NUM['all_signal'][f'dzmax_mean_{k}'] = float((p - t).mean())
# dZmax by Z_LR range and by relative position (for the text)
tS, pS = cat_sets('sig', 't_ex'), cat_sets('sig', 'p_ex'); d = pS - tS
NUM['dzmax_by_zlr'] = {f'{lo}-{hi}': {'n': int(((tS >= lo) & (tS < hi)).sum()), 'mean': float(d[(tS >= lo) & (tS < hi)].mean()),
                                      'std': float(d[(tS >= lo) & (tS < hi)].std())} for lo, hi in [(0, 2), (2, 4), (4, 6), (6, 8), (8, 10), (10, 99)]}
rel = cat_sets('sig', 'ta_ex') / cat_sets('sig', 'nb'); rel_all = cat_sets('sig', 'ta_all') / cat_sets('sig', 'nb')
d_all = cat_sets('sig', 'p_all') - cat_sets('sig', 't_all')
NUM['dzmax_by_relpos'] = {lab: {f'{lo:.1f}-{hi:.1f}': {'n': int(((r_ >= lo) & (r_ < hi)).sum()), 'mean': float(dd[(r_ >= lo) & (r_ < hi)].mean()),
                                                        'std': float(dd[(r_ >= lo) & (r_ < hi)].std())}
                                for lo, hi in [(0, .1), (.1, .2), (.2, .4), (.4, .6), (.6, .8), (.8, .9), (.9, 1.01)] if ((r_ >= lo) & (r_ < hi)).sum()}
                          for lab, r_, dd in [('all_bins', rel_all, d_all), ('first_10pct_excluded', rel, d)]}
json.dump(NUM, open(f'{a.out}/summary_numbers.json', 'w'), indent=1)
print(json.dumps({g: {k: round(v, 4) if isinstance(v, float) else v for k, v in x.items()} for g, x in NUM['groups'].items()}, indent=1))

# ---------------- Fig. A (paper Fig. 4): 6 example histograms ----------------
rng = np.random.default_rng(a.seed)
picks = []
for setname, grp, k in [('trainshapes_sig', 'MC', 2), ('trainshapes_sig', 'combination', 1), ('trainshapes_sig', 'function', 1), ('heldout_sig', 'held-out MC', 2)]:
    s = S[setname]; cand = np.where((s['group'] == grp) & (s['inj'] >= s['s0']) & (s['t_ex'] >= 2.5) & (s['t_ex'] <= 8))[0]
    picks += [(setname, int(i)) for i in rng.choice(cand, k, replace=False)]
fig = plt.figure(figsize=(15, 12.5)); outer = fig.add_gridspec(2, 3, hspace=0.32, wspace=0.28)
ex_info = []
for j, (setname, i) in enumerate(picks):
    s = S[setname]; tdir = f"{a.run}/merged/{SETS[setname][0]}"; pdir = f"{a.pred}/{SETS[setname][1]}"
    get = lambda f, d=tdir: np.asarray(np.load(f'{d}/{f}.npy', allow_pickle=True, mmap_mode=None)[i], float).ravel()
    bc, bk, ed, sg, zl, zp = get('bin_content'), get('background'), get('bin_edges'), get('signal_shape'), get('true_z'), get('pred_z', pdir)
    sg = sg * s['mu'][i]; x = 0.5 * (ed[:-1] + ed[1:]); s0 = int(s['s0'][i])
    inner = outer[j // 3, j % 3].subgridspec(3, 1, height_ratios=[2, 1, 1.3], hspace=0)
    a0, a1, a2 = (fig.add_subplot(inner[q]) for q in range(3))
    a0.step(x, bc, where='mid', color=INK, lw=1, label='pseudo-data'); a0.plot(x, bk, color=GREY, lw=1, ls='--', label='true background')
    a0.set_yscale('log'); a0.set_ylabel('events / bin')
    a1.step(x, sg, where='mid', color=ORANGE, lw=1.2); a1.set_ylabel('injected\nsignal', fontsize=8)
    a2.plot(x, zl, color=BLUE, lw=1.5, label='true $Z_{LR}$'); a2.plot(x, zp, color=ORANGE, lw=1.5, ls='--', label='BumpNet $Z_{pred}$')
    a2.axhline(0, color=GREY, lw=0.5); a2.set_ylabel('Z / bin'); a2.set_xlabel('mass [GeV]')
    for ax in (a0, a1, a2):
        ax.axvspan(ed[0], ed[s0], color=GREY, alpha=0.12, lw=0); ax.set_xlim(ed[0], ed[-1])
    for ax in (a0, a1):
        ax.tick_params(labelbottom=False)
    lab = {'MC': 'training MC shape', 'combination': 'combination (training shapes)', 'function': 'analytic function', 'held-out MC': 'HELD-OUT MC shape'}[s['group'][i]]
    hn = s['host'][i].replace('mass_', ''); title = f"{lab}\n{hn[:46]}" + (f"\n+ {s['partner'][i].replace('mass_', '')[:40]} (w={s['weight'][i]:.2f})" if s['partner'][i] else '')
    a0.set_title(title, fontsize=7.5, color=INK, loc='left')
    a2.text(0.02, 0.92, f"$Z^{{LR}}_{{max}}$={s['t_ex'][i]:.2f}  $Z^{{pred}}_{{max}}$={s['p_ex'][i]:.2f}", transform=a2.transAxes, fontsize=7.5, va='top')
    if j == 0:
        a0.legend(fontsize=7, loc='upper right'); a2.legend(fontsize=7, loc='upper right')
    ex_info.append({'set': setname, 'index': i, 'group': s['group'][i], 'host': s['host'][i], 'partner': s['partner'][i],
                    'zlr_max': s['t_ex'][i], 'zpred_max': s['p_ex'][i], 'injected_bin': int(s['inj'][i]), 'pred_bin': int(s['pa_ex'][i]), 'n_bins': int(s['nb'][i])})
fig.suptitle('Our network: example test histograms (grey band = first 10% of bins, excluded from Z_max)', fontsize=10, color=INK)
fig.savefig(f'{a.out}/figA_examples.png', dpi=90, bbox_inches='tight'); plt.close(fig)
json.dump(ex_info, open(f'{a.out}/figA_examples.json', 'w'), indent=1)

# ---------------- Fig. B (paper Fig. 5): dZmax vs relative position of Z_max^LR ----------------
fig, axs = plt.subplots(1, 2, figsize=(12, 4.6))
ye = np.linspace(-4, 4, 81); xe = np.linspace(0, 1, 51)
h2d(axs[0], rel_all, np.clip(d_all, -3.99, 3.99), xe, ye, np.linspace(0, 1, 21))
h2d(axs[1], rel, np.clip(d, -3.99, 3.99), xe, ye, np.linspace(0.1, 1, 19))
axs[0].set_title(f"(a) all bins included: std {NUM['all_signal']['dzmax_std_all_bins']:.2f}", fontsize=9)
axs[1].set_title(f"(b) first 10% of bins excluded: std {NUM['all_signal']['dzmax_std_excl']:.2f}", fontsize=9)
for ax in axs:
    ax.set_xlabel('relative position of $Z^{LR}_{max}$ in the histogram'); ax.set_ylabel(r'$\Delta Z_{max} = Z^{pred}_{max} - Z^{LR}_{max}$')
axs[1].legend(fontsize=8, loc='lower right')
fig.suptitle(f'Our network, all {len(d):,} signal test histograms (training + held-out shapes)', fontsize=10)
fig.tight_layout(); fig.savefig(f'{a.out}/figB_dzmax_vs_relpos.png', dpi=100); plt.close(fig)

# ---------------- Fig. C (paper Fig. 6): dZmax vs Z_max^LR ----------------
fig, axs = plt.subplots(1, 4, figsize=(19, 4.4))
xe = np.linspace(0, 12, 61)
for ax, g in zip(axs, GROUPS):
    t, p = cat_sets('sig', 't_ex', [g]), cat_sets('sig', 'p_ex', [g])
    h2d(ax, np.clip(t, 0, 11.99), np.clip(p - t, -3.99, 3.99), xe, ye, np.arange(0, 12.5, 0.5))
    x = NUM['groups'][g]; ax.set_title(f"{g} backgrounds (n={x['n_signal']:,})\nmean {x['dzmax_mean']:+.2f}, std {x['dzmax_std']:.2f}", fontsize=9)
    ax.set_xlabel('$Z^{LR}_{max}$'); ax.set_ylabel(r'$\Delta Z_{max}$')
axs[0].legend(fontsize=8, loc='lower left')
fig.suptitle('Our network: ΔZmax vs true maximum significance (first 10% of bins excluded). Paper Fig. 6: (a) functions, (b) Dark Machines', fontsize=10)
fig.tight_layout(); fig.savefig(f'{a.out}/figC_dzmax_vs_zlr.png', dpi=95); plt.close(fig)

# ---------------- Fig. D (paper Fig. 7): predicted - true position vs true position ----------------
inj, s0, pa = cat_sets('sig', 'inj'), cat_sets('sig', 's0'), cat_sets('sig', 'pa_ex'); ok = inj >= s0
fig, axs = plt.subplots(1, 2, figsize=(12, 4.6))
nbmax = int(cat_sets('sig', 'nb').max())
xe = np.arange(-0.5, nbmax + 0.5, max(1, nbmax // 60)); ye2 = np.arange(-40.5, 41.5, 1)
for ax, m, ttl in [(axs[0], ok, '(a) all signals'), (axs[1], ok & (tS >= 2), r'(b) $Z^{LR}_{max} \geq 2$')]:
    dp = (pa - inj)[m]; h2d(ax, inj[m], np.clip(dp, -40, 40), xe, ye2)
    ax.set_title(f"{ttl}: {m.sum():,} histograms, {(abs(dp) <= 1).mean():.1%} within ±1 bin", fontsize=9)
    ax.set_xlabel('true (injected) signal position [bin]'); ax.set_ylabel('predicted − true position [bins]')
fig.suptitle('Our network, all signal test histograms; injected bin outside the first 10% (overflow clipped at ±40)', fontsize=10)
fig.tight_layout(); fig.savefig(f'{a.out}/figD_position.png', dpi=100); plt.close(fig)

# ---------------- Fig. E (paper Fig. 9): max-Z distributions and ROC ----------------
fig, axs = plt.subplots(2, 4, figsize=(19, 8.5))
be = np.linspace(0, 14, 71)
for c, g in enumerate(GROUPS):
    tS_, pS_, tB_, pB_ = cat_sets('sig', 't_ex', [g]), cat_sets('sig', 'p_ex', [g]), cat_sets('bkg', 't_ex', [g]), cat_sets('bkg', 'p_ex', [g])
    ax = axs[0, c]
    for v, col, ls, lab in [(tS_, ORANGE, '-', 'signal, true $Z_{LR}$'), (pS_, ORANGE, ':', 'signal, BumpNet'),
                            (tB_, BLUE, '-', 'no signal, true $Z_{LR}$'), (pB_, BLUE, ':', 'no signal, BumpNet')]:
        ax.hist(np.clip(v, 0, 13.99), bins=be, histtype='step', color=col, ls=ls, lw=1.6, density=True, label=lab)
    ax.set_yscale('log'); ax.set_xlabel('maximum significance per histogram'); ax.set_ylabel('fraction of histograms (normalised)')
    ax.axvline(a.threshold, color=GREY, lw=0.6); ax.set_title(f'{g} backgrounds ({len(tS_):,} signal / {len(tB_):,} no-signal)', fontsize=9)
    ax = axs[1, c]; x = NUM['groups'][g]
    f1, t1 = roc_curve(pS_, pB_); f2, t2 = roc_curve(tS_, tB_)
    ax.plot(f1, t1, color=ORANGE, lw=2, label=f"BumpNet, AUC {x['auc_bumpnet']:.3f}")
    ax.plot(f2, t2, color=BLUE, lw=2, ls='--', label=f"ideal likelihood ratio, AUC {x['auc_likelihood_ratio']:.3f}")
    ax.plot([0, 1], [0, 1], color=GREY, lw=0.5); ax.set_xlabel('false positive rate'); ax.set_ylabel('true positive rate'); ax.legend(fontsize=8, loc='lower right')
axs[0, 0].legend(fontsize=7.5, loc='upper right')
fig.suptitle('Our network: maximum significance (top) and ROC curves (bottom); first 10% of bins excluded. Paper Fig. 9: functions and Dark Machines', fontsize=10)
fig.tight_layout(); fig.savefig(f'{a.out}/figE_maxz_roc.png', dpi=90); plt.close(fig)

# ---------------- Fig. F: key numbers by group ----------------
metrics = [('dzmax_mean', 'ΔZmax mean', None), ('dzmax_std', 'ΔZmax std', 0.53), ('dzmax_width68_half', 'ΔZmax 68% half-width', None),
           ('false_alarm_rate', f'false alarms (pred. max Z > {a.threshold:g}) [%]', 0.048), ('auc_bumpnet', 'AUC BumpNet (dashed: LR)', None),
           ('pos_within_1', 'position within ±1 bin [%]', None)]
fig, axs = plt.subplots(1, 6, figsize=(19, 3.8))
for ax, (k, ttl, _) in zip(axs, metrics):
    vals = [NUM['groups'][g][k] * (100 if k in ('false_alarm_rate', 'pos_within_1') else 1) for g in GROUPS]
    ax.bar(range(4), vals, color=[GROUP_COL[g] for g in GROUPS], width=0.7, edgecolor='white', linewidth=2)
    if k == 'auc_bumpnet':
        for q, g in enumerate(GROUPS):
            ax.hlines(NUM['groups'][g]['auc_likelihood_ratio'], q - 0.35, q + 0.35, color=INK, ls='--', lw=1.2)
        ax.set_ylim(0.5, 1)
    for q, v in enumerate(vals):
        ax.text(q, v, f'{v:.3f}' if abs(v) < 10 else f'{v:.1f}', ha='center', va='bottom' if v >= 0 else 'top', fontsize=7.5, color=INK)
    ax.set_xticks(range(4)); ax.set_xticklabels([g.replace(' ', '\n') for g in GROUPS], fontsize=8); ax.set_title(ttl, fontsize=9)
    ax.axhline(0, color=GREY, lw=0.6)
    for sp in ('top', 'right'):
        ax.spines[sp].set_visible(False)
fig.suptitle('Our network: key numbers by background group (first three: test sets from training shapes; last: held-out MC shapes)', fontsize=10)
fig.tight_layout(); fig.savefig(f'{a.out}/figF_by_group.png', dpi=100); plt.close(fig)
print('figures written to', a.out)
