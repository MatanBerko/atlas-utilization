"""Where the outliers of dZmax = Zmax(BumpNet) - Zmax(true) come from. Definitions: README.md. Inputs read-only.
Usage: python find_outliers.py --new RUN --old RUN --cfg CONFIG --out DIR     (RUN = .../run of a training)
Reading code and definitions as in ../../bumpnet_full_run_20261214/functions_vs_mc/make_functions_vs_mc.py.
"""
import argparse, csv, json, os
from concurrent.futures import ProcessPoolExecutor
import numpy as np, yaml
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm, LinearSegmentedColormap

ap = argparse.ArgumentParser()
for k in ('new', 'old', 'cfg', 'out'):
    ap.add_argument('--' + k, required=True)
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
CUT, NLAST, CLIFF, LAST = 0.2, 5, 2.0, 0.95
BLUE, ORANGE, GREY, INK = '#2a78d6', '#eb6834', '#8a8a86', '#191919'
FORMS = sorted(yaml.safe_load(open(a.cfg))['function']['background_functions'], key=len, reverse=True)
RUN = {'new': a.new, 'old': a.old}
TYPES = ['function', 'combination, host function', 'combination, host data + function', 'data + data', 'data shape', 'held-out data shape']


def form_of(name):
    for f in FORMS:
        if name.startswith(f + '_'):
            return f
    return 'data'


def steep(b):
    b = np.asarray(b, float).ravel()[-NLAST:]
    return float(np.max(b[:-1] / np.maximum(b[1:], 1e-12)))


def read(key):
    net, shapes = key; run = RUN[net]
    t, p = f'{run}/merged/test/{shapes}/percent_with_signal_1.0', f'{run}/prediction_152430741/test/{shapes}/percent_with_signal_1.0'
    L = lambda f: np.load(f, allow_pickle=True)
    tz, pz, bk, sg, pb, bc = L(f'{t}/true_z.npy'), L(f'{p}/pred_z.npy'), L(f'{t}/background.npy'), L(f'{t}/signal_shape.npy'), L(f'{p}/pred_b.npy'), L(f'{t}/bin_content.npy')
    wm = L(f'{t}/wanted_z_and_mu.npy'); pv = L(f'{run}/provenance/test_{shapes}_sig.npz'); T = [str(x) for x in pv['name_table']]
    names = L(f'{t}/names.npy').reshape(len(tz), -1)[:, 0]
    n = len(tz); assert len(pz) == len(bk) == len(sg) == len(pb) == len(bc) == len(names) == len(pv['host_idx']) == n
    R = {k: np.empty(n) for k in ('nb', 'tmax', 'pmax', 'tbin', 'pbin', 'steep', 'inj')}; typ = np.empty(n, object); keep = {}
    for i in range(n):
        z, q, b = (np.asarray(x[i], float).ravel() for x in (tz, pz, bk)); m = len(z); s = int(CUT * m); assert len(q) == len(b) == m
        h, r = T[pv['host_idx'][i]], (T[pv['partner_idx'][i]] if pv['partner_idx'][i] >= 0 else '')
        assert str(names[i]).startswith(h + '_'), (names[i], h)
        fh, fr = form_of(h), form_of(r) if r else ''
        typ[i] = ('held-out data shape' if shapes == 'heldout' else 'data shape' if fh == 'data' else 'function') if not r else \
            'combination, host function' if fh != 'data' else 'combination, host data + function' if fr != 'data' else 'data + data'
        R['nb'][i], R['tmax'][i], R['pmax'][i] = m, z[s:].max(), q[s:].max()
        R['tbin'][i], R['pbin'][i] = s + z[s:].argmax(), s + q[s:].argmax(); R['steep'][i] = steep(b)
        sig = np.asarray(sg[i], float).ravel(); R['inj'][i] = sig.argmax()
        if abs(R['pmax'][i] - R['tmax'][i]) > 3:
            keep[i] = dict(host=h, partner=r, w=float(pv['weight'][i]), host_form=fh, partner_form=fr, z=z, q=q, b=b, data=np.asarray(bc[i], float).ravel(),
                           sig=sig, mu=float(np.ravel(wm[i])[1]), zinj=float(np.ravel(wm[i])[0]), pb=np.asarray(pb[i], float).ravel())
    host = np.array([form_of(T[j]) for j in pv['host_idx']])
    R.update(type=typ, form=host, keep=keep, d=R['pmax'] - R['tmax'], pos=R['tbin'] / R['nb'])
    return R


def save(name, rows):
    with open(f'{a.out}/{name}', 'w', newline='') as f:
        w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)


def main():
    keys = [(n, s) for n in ('new', 'old') for s in ('trainshapes', 'heldout')]
    with ProcessPoolExecutor(4) as ex:
        D = dict(zip(keys, ex.map(read, keys)))
    num = {'definitions': __doc__}
    for k, r in D.items():
        num['_'.join(k)] = dict(n=len(r['d']), mean=float(r['d'].mean()), std=float(r['d'].std()), min=float(r['d'].min()), max=float(r['d'].max()),
                                outside_plus_minus_5=int((abs(r['d']) > 5).sum()))
        print(k, {x: round(y, 4) for x, y in num['_'.join(k)].items()}, flush=True)
    m = num['new_trainshapes']; assert abs(m['mean'] + .074) < 5e-4 and abs(m['std'] - .483) < 1e-3, 'step 1 not reproduced'

    # the table
    rows, C = [], {}
    for net in ('new', 'old'):
        J = {f: np.concatenate([D[net, s][f] for s in ('trainshapes', 'heldout')]) for f in ('d', 'pos', 'nb', 'tbin', 'pbin', 'steep', 'type', 'form', 'tmax', 'pmax')}
        C[net] = J; last = J['pos'] >= LAST; comb = np.isin(J['type'], TYPES[1:3])
        J['cliff'] = J['steep'] > CLIFF
        sel = [('type', 'ALL', J['d'] == J['d'])] + [('type', t, J['type'] == t) for t in TYPES] + [('type', 'combination with a function (sum of the two)', comb)]
        for f in sorted(FORMS):
            sel += [('form, pure function', f, (J['type'] == 'function') & (J['form'] == f)), ('form, combination host', f, (J['type'] == TYPES[1]) & (J['form'] == f))]
        sel += [('background', 'cliff at the end', J['cliff']), ('background', 'no cliff at the end', ~J['cliff'])]
        for kind, lab, m in sorted(sel, key=lambda x: ['type', 'background', 'form, pure function', 'form, combination host'].index(x[0])):
            r = dict(network=net, split_by=kind, group=lab, histograms=int(m.sum()))
            for reg, q in (('last5pct', last), ('elsewhere', ~last)):
                g = m & q; r[f'n_{reg}'] = int(g.sum())
                for c in (3, 4):
                    k = int((abs(J['d'][g]) > c).sum()); r[f'out{c}_{reg}'] = k; r[f'out{c}_{reg}_pct'] = round(100 * k / g.sum(), 4) if g.any() else ''
            r['out3_all'] = r['out3_last5pct'] + r['out3_elsewhere']; r['out4_all'] = r['out4_last5pct'] + r['out4_elsewhere']; rows.append(r)
    save('table_outliers.csv', rows)
    for r in rows:
        print(f"{r['network']} {r['split_by'][:24]:24s} {r['group'][:44]:44s} n={r['histograms']:6d} | last 5%: n={r['n_last5pct']:5d} >3 {r['out3_last5pct']:4d} ({r['out3_last5pct_pct']}%) >4 {r['out4_last5pct']:4d}"
              f" | elsewhere: n={r['n_elsewhere']:6d} >3 {r['out3_elsewhere']:3d} ({r['out3_elsewhere_pct']}%) >4 {r['out4_elsewhere']:3d}")

    # every outlier
    lst = []
    for (net, sh), r in D.items():
        for i, k in r['keep'].items():
            t, p, n = int(r['tbin'][i]), int(r['pbin'][i]), int(r['nb'][i]); b = k['b']
            end = max(t, p) >= n - NLAST if r['d'][i] > 0 else t >= n - NLAST; cl = r['steep'][i] > CLIFF
            lst.append(dict(network=net, test_set=sh, index=i, type=r['type'][i], host=k['host'], partner=k['partner'], host_weight=round(k['w'], 3), host_form=k['host_form'], partner_form=k['partner_form'],
                bins=n, true_bin=t, position=round(r['pos'][i], 4), bumpnet_bin=p, injected_bin=int(r['inj'][i]), injected_Z=round(k['zinj'], 2), true_Z=round(r['tmax'][i], 3), bumpnet_Z=round(r['pmax'][i], 3),
                difference=round(r['d'][i], 3), bumpnet_Z_at_true_bin=round(float(k['q'][t]), 2), background_at_true_bin=round(float(b[t]), 3), bumpnet_background_at_true_bin=round(float(k['pb'][t]), 3),
                data_at_true_bin=float(k['data'][t]), ratio_into_true_bin=round(float(b[t - 1] / b[t]), 2), true_background_last5=' '.join(f'{x:.4g}' for x in b[-5:]), steepness_last5=round(r['steep'][i], 3),
                cliff=bool(cl), explained=bool(cl and end)))
    lst.sort(key=lambda x: (x['network'], -abs(x['difference']))); save('all_outliers.csv', lst)
    for net in ('new', 'old'):
        L = [x for x in lst if x['network'] == net]; E = [x for x in L if x['explained']]
        num[f'{net}_explained'] = dict(outliers=len(L), explained=len(E), negative=sum(x['difference'] < 0 for x in L), above4=sum(abs(x['difference']) > 4 for x in L), above4_explained=sum(abs(x['difference']) > 4 for x in E))
        print(net, num[f'{net}_explained'])
        if E:
            q = lambda f: [round(float(v), 2) for v in np.percentile([x[f] for x in E], [0, 16, 50, 84, 100])]
            print('  explained: 0/16/50/84/100% of', {f: q(f) for f in ('steepness_last5', 'background_at_true_bin', 'bumpnet_background_at_true_bin', 'ratio_into_true_bin', 'true_Z', 'bumpnet_Z')})
            print('  true peak: bins from the end', dict(sorted({j: sum(x['bins'] - 1 - x['true_bin'] == j for x in E) for j in range(8)}.items())))
        print('  NOT explained:')
        for x in L:
            if not x['explained']:
                print('   ', {k: v for k, v in x.items() if k not in ('network', 'explained')})
        J = C[net]; e5 = J['tbin'] >= J['nb'] - NLAST
        for lab, m in (('cliff', J['cliff']), ('no cliff', ~J['cliff'])):
            print(f'  true peak in the last 5 bins, {lab}: {int((m & e5).sum())} histograms, outliers >3: {int((abs(J["d"][m & e5]) > 3).sum())}; mean {J["d"][m & e5].mean():+.3f} std {J["d"][m & e5].std():.3f}')
        for jx in range(5):
            m = J['cliff'] & (J['tbin'] == J['nb'] - 1 - jx); print(f'    cliff, true peak {jx} bins from the end: {int(m.sum())}, outliers {int((abs(J["d"][m]) > 3).sum())}')

    # steepness of the smooth input curves (step 6)
    cur = np.load(f'{a.new}/smoothed/NOSYS/background.npy', allow_pickle=True); cs = np.array([steep(x) for x in cur]); assert len(cs) == 283
    fn = np.array([steep(x) for x in np.load(f'{a.new}/functions/background.npy', allow_pickle=True)])
    ou = np.array([x['steepness_last5'] for x in lst if x['network'] == 'new' and x['explained']])
    num['steepness'] = {k: dict(n=len(v), **{f'p{q}': float(np.percentile(v, q)) for q in (0, 50, 99, 100)}) for k, v in (('data curves', cs), ('functions', fn), ('outliers explained', ou)) if len(v)}
    print(json.dumps(num['steepness'])); json.dump(num, open(f'{a.out}/numbers.json', 'w'), indent=1, default=int)

    # figures
    cmap = LinearSegmentedColormap.from_list('b', ['#6da7ec', '#2a78d6', '#0d366b'])
    lo = np.floor(min(min(D[k]['d'].min() for k in keys), -5)); hi = np.ceil(max(max(D[k]['d'].max() for k in keys), 5))
    # step 1: BumpNet's own axes (100 x 100, +-5) and the full range
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.8), layout='constrained')
    for x, s, t in zip(ax, ('trainshapes', 'heldout'), ('Training shapes', 'Held-out shapes')):
        r = D['new', s]; h = x.hist2d(r['pos'], r['d'], bins=100, range=[[0, 1], [-5, 5]], cmap='Spectral_r', vmin=1e-8, cmin=1, alpha=.7); fig.colorbar(h[3], ax=x, label='Histograms')
        x.axhline(0, color='k', ls='--', lw=1); x.set_title(f"{t}: mean {r['d'].mean():.3f}, spread {r['d'].std():.2f}\n{int((r['d'] < -5).sum())} more lie below −5".replace('-', '−'), loc='left', fontsize=10)
        x.set_xlabel('Bin of true Zmax / number of bins'); x.set_ylabel('Zmax(BumpNet) − Zmax(true)')
    fig.savefig(f'{a.out}/1_reproduced_plot.png', dpi=140); plt.close(fig)

    def panels(J, name, title):
        G = [('Functions', J['type'] == TYPES[0]), ('Combinations with a function', np.isin(J['type'], TYPES[1:3])), ('Data + data combinations', J['type'] == TYPES[3]), ('Data shapes', J['type'] == TYPES[4]), ('Held-out shapes', J['type'] == TYPES[5])]
        fig, ax = plt.subplots(1, 5, figsize=(19, 4.8), sharex=True, sharey=True, layout='constrained')
        for x, (t, m) in zip(ax, G):
            h = x.hist2d(J['pos'][m], J['d'][m], bins=[np.linspace(.15, 1, 86), np.arange(lo, hi + .01, .1)], cmap=cmap, norm=LogNorm(1, 1000))
            assert int(h[0].sum()) == int(m.sum()); x.axhline(0, color=INK, lw=.8, ls='--')
            for y in (-3, 3):
                x.axhline(y, color=GREY, lw=.8, ls=':')
            k = int((abs(J['d'][m]) > 3).sum()); x.set_title(f'{t}\n{k} outliers in {int(m.sum()):,}', loc='left', fontsize=11); x.spines[['top', 'right']].set_visible(False)
            x.set_xlabel('Bin of true Zmax / number of bins')
        ax[0].set_ylabel('Zmax(BumpNet) − Zmax(true)'); fig.colorbar(h[3], ax=ax, label='Histograms (log scale)', pad=.01); fig.suptitle(title, x=.01, ha='left', fontsize=13)
        fig.savefig(f'{a.out}/{name}', dpi=130); plt.close(fig)
    panels(C['new'], '2_by_type_new_network.png', 'Network trained on data: outliers by background type (dotted lines: ±3)')
    panels(C['old'], '4_by_type_old_network.png', 'Network of 14 Dec, trained on simulation, its own test sets ("data" here means simulation)')

    # step 4: the six worst
    W = [x for x in lst if x['network'] == 'new'][:6]
    fig = plt.figure(figsize=(17, 17)); gs = fig.add_gridspec(2, 3, hspace=.2, wspace=.24, top=.93, bottom=.04, left=.06, right=.985)
    fig.suptitle('The 6 worst outliers of the network trained on data. Top panel: whole histogram. The other three: its last 20 bins', x=.06, ha='left', fontsize=14)
    for j, x in enumerate(W):
        k = D['new', x['test_set']]['keep'][x['index']]; n = x['bins']; u = np.arange(n); s = slice(n - 20, n)
        g = gs[j // 3, j % 3].subgridspec(4, 1, height_ratios=[1.3, 1.7, .9, 1.4], hspace=.28); A = [fig.add_subplot(g[q]) for q in range(4)]
        for q, sl in ((0, slice(0, n)), (1, s)):
            A[q].step(u[sl], np.maximum(k['data'][sl], .3), where='mid', color=INK, lw=1, label='histogram'); A[q].step(u[sl], k['b'][sl], where='mid', color=BLUE, lw=1.6, label='true background'); A[q].set_yscale('log'); A[q].set_ylabel('events')
        A[1].step(u[s], np.maximum(k['pb'][s], .3), where='mid', color=ORANGE, lw=1.4, ls='--', label="BumpNet's background"); A[1].legend(fontsize=8, frameon=False, loc='lower left')
        A[2].step(u[s], (k['sig'] * k['mu'])[s], where='mid', color=GREY, lw=1.5); A[2].set_ylabel('injected\nsignal'); A[2].set_ylim(bottom=0)
        A[3].plot(u[s], k['z'][s], color=BLUE, lw=1.8, marker='o', ms=3, label='true Z'); A[3].plot(u[s], k['q'][s], color=ORANGE, lw=1.8, ls='--', marker='o', ms=3, label='BumpNet Z'); A[3].axhline(0, color=GREY, lw=.6); A[3].legend(fontsize=8, frameon=False, loc='upper left')
        A[3].set_ylabel('Z'); A[3].set_xlabel('bin number'); part = f' + {x["partner"]}' if x['partner'] else ''
        A[0].set_title(f"{x['type']}: {x['host']}{part}\nZmax true {x['true_Z']:.1f}, BumpNet {x['bumpnet_Z']:.1f}; last two bins {k['b'][-2]:.4g} → {k['b'][-1]:.3g} events", fontsize=9.5, loc='left')
        for x_ in A:
            x_.spines[['top', 'right']].set_visible(False)
    fig.savefig(f'{a.out}/3_six_worst_outliers.png', dpi=110); plt.close(fig)

    # step 6
    fig, x = plt.subplots(figsize=(8.5, 4.4), layout='constrained'); be = np.logspace(0, np.log10(max(fn.max(), ou.max() if len(ou) else 1) * 1.1), 60)
    for v, c, t in ((cs, BLUE, f'283 smoothed data curves (at most {cs.max():.2f})'), (ou, ORANGE, f'{len(ou)} outliers at a cliff (at least {ou.min():.1f})' if len(ou) else 'no outliers')):
        x.hist(v, bins=be, weights=np.full(len(v), 100 / max(len(v), 1)), color=c, alpha=.85, label=t)
    x.set_xscale('log'); x.set_xlabel('Steepness: largest ratio of neighbouring bins in the last 5 bins'); x.set_ylabel('Share of the group (%)'); x.legend(frameon=False); x.spines[['top', 'right']].set_visible(False)
    x.set_title('The real data have no cliffs like those of the outliers', loc='left'); fig.savefig(f'{a.out}/5_steepness_data_vs_outliers.png', dpi=140); plt.close(fig)
    print('ALL DONE', sorted(os.listdir(a.out)))


if __name__ == '__main__':
    main()
