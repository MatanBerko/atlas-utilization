"""Numbers (part A) and checks of the held-out panel (part B). Definitions: README.md. All inputs read-only.
Usage: analyse.py --sets DIR --data RUN --mc RUN --out DIR"""
import argparse, csv, hashlib, json, random, re
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.stats import kstest, poisson, chi2 as chi2d, rankdata, spearmanr
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser()
for k in ('sets', 'data', 'mc', 'out'):
    ap.add_argument('--' + k, required=True)
a = ap.parse_args(); RUN = {'data': a.data, 'mc': a.mc}; E1 = 'mass_e1b1_cat_2ex_0mx_0jx_2bx_width_10.0'
BLUE, ORANGE, GREY, INK = '#2a78d6', '#eb6834', '#8a8a86', '#191919'
L = lambda f: np.load(f, allow_pickle=True)
strip = lambda x: re.sub(r'_\d+$', '', str(x))
short = lambda x: x.replace('mass_', '').replace('_width_10.0', '').replace('_cat_', ' / ')
A = lambda x: np.asarray(x, float).ravel()
COLS = np.linspace(0, 1, 101); WIDE = np.linspace(.2, 1, 21)
OLDH = lambda s: (f'{a.data}/merged/test/heldout/percent_with_signal_{s}', f'{a.data}/prediction_152430741/test/heldout/percent_with_signal_{s}')
PATH = {k: (f'{a.sets}/sets/{k}', f'{a.sets}/predictions/{k}') for k in ('data_sig', 'data_nosig', 'mc_sig', 'mc_nosig')}
PATH.update(old_sig=OLDH('1.0'), old_nosig=OLDH('0.0'))
num = {'definitions': 'README.md'}


def ks(u, lo=0., w=1.):
    r = kstest(u, 'uniform', args=(lo, w)); return dict(n=len(u), D=round(float(r.statistic), 6), p=float(r.pvalue))


def load(k):
    t, p = PATH[k]; tz, pz, bk, sg, bc, wm = L(f'{t}/true_z.npy'), L(f'{p}/pred_z.npy'), L(f'{t}/background.npy'), L(f'{t}/signal_shape.npy'), L(f'{t}/bin_content.npy'), L(f'{t}/wanted_z_and_mu.npy')
    names = L(f'{t}/names.npy').reshape(-1); N = len(names); assert len(pz) == len(tz) == N
    R = {x: np.empty(N) for x in ('n', 's', 'tm', 'pm', 'tb', 'pb', 'inj', 'zw', 'off', 'zi')}; rng = np.random.default_rng(20270104)
    host = np.array([strip(x) for x in names]); copy = np.array([int(str(x).rsplit('_', 1)[1]) for x in names]); dig = []; pit = []; pull = []
    for i in range(N):
        z, q, b, s, c = A(tz[i]), A(pz[i]), A(bk[i]), A(sg[i]), A(bc[i]); n = len(z); st = int(.2 * n); w, mu = A(wm[i]); assert len(q) == len(b) == len(c) == n
        j = int(s.argmax()); R['n'][i], R['s'][i], R['inj'][i], R['zw'][i], R['zi'][i] = n, st, j, w, z[j]
        R['tm'][i], R['pm'][i], R['tb'][i], R['pb'][i] = z[st:].max(), q[st:].max(), st + z[st:].argmax(), st + q[st:].argmax()
        R['off'][i] = .5 * np.log(s[j + 1] / s[j - 1]) if 0 < j < n - 1 else np.nan
        assert (mu == 0) if 'nosig' in k else (mu > 0)
        dig.append(hashlib.sha1(c.tobytes()).hexdigest()); lam = b + mu * s
        pit.append(poisson.cdf(c - 1, lam) + rng.uniform(size=n) * poisson.pmf(c, lam)); pull.append(((c - lam) / np.sqrt(lam)).astype('f4'))
    u = np.concatenate(pit); pl = np.concatenate(pull); pc = np.arange(N) // (N // 5); chk = {}
    chk['histograms'] = N; chk['repeated histograms inside the set'] = N - len(set(dig))
    chk['fluctuations, all bins (KS)'] = ks(u); chk['fluctuations: mean and spread of the pulls'] = [round(float(pl.mean()), 5), round(float(pl.std()), 5)]
    chk['fluctuations, per piece p'] = [round(ks(np.concatenate([pit[i] for i in np.where(pc == j)[0]]))['p'], 4) for j in range(5)]
    chk['signal strength Z 1-10 (KS)'] = ks(R['zw'], 1, 9); chk['signal position (KS)'] = ks((R['inj'] + rng.uniform(size=N)) / R['n'])
    chk['position inside the bin (KS)'] = ks(R['off'][np.isfinite(R['off'])], -.5)
    if 'nosig' not in k:
        x = R['zi'] - R['zw']; chk['true Z at the injected bin minus wanted Z: mean, spread'] = [round(float(x.mean()), 4), round(float(x.std()), 4)]
    # correlation of fluctuations: same shape and copy number in two pieces; neighbouring copies within a piece
    m = N // 5; f = lambda I, J: round(float(np.corrcoef(np.concatenate([pull[i] for i in I]), np.concatenate([pull[j] for j in J]))[0, 1]), 5)
    assert all(host[i] == host[i + m] for i in range(0, m, 97))
    chk['correlation between pieces'] = [f(range(m), range(j * m, (j + 1) * m)) for j in range(1, 5)]
    I = [i for i in range(m - 1) if host[i] == host[i + 1]]; chk['correlation of neighbouring copies'] = f(I, [i + 1 for i in I]); chk['correlation: one over root of the bins of a piece'] = round(1 / np.sqrt(sum(len(pull[i]) for i in range(m))), 5)
    R.update(host=host, copy=copy, piece=pc, d=R['pm'] - R['tm'], x=R['tb'] / R['n'], dig=dig, pull=pull if k.startswith(('old', 'data')) else None)
    return k, R, chk


def auc(p, n):
    r = rankdata(np.concatenate([p, n])); return float((r[:len(p)].sum() - len(p) * (len(p) + 1) / 2) / (len(p) * len(n)))


def perf(S, B, shapes):
    ms, mb = np.isin(S['host'], shapes), np.isin(B['host'], shapes); d = S['d'][ms]; x = S['x'][ms]; pm, tm = B['pm'][mb], B['tm'][mb]
    r = dict(shapes=len(shapes), with_signal=int(ms.sum()), no_signal=int(mb.sum()), mean=d.mean(), spread=d.std(), width68=np.subtract(*np.percentile(d, [84, 16])) / 2, lowest=d.min(), highest=d.max(),
             auc=auc(S['pm'][ms], pm), auc_ideal=auc(S['tm'][ms], tm), false_alarms=int((pm > 5).sum()), false_alarms_pct=100 * (pm > 5).mean(), ideal_above5=int((tm > 5).sum()),
             out3=int((abs(d) > 3).sum()), out4=int((abs(d) > 4).sum()), last5pct_n=int((x >= .95).sum()), out3_last5pct=int((abs(d[x >= .95]) > 3).sum()), nosig_out3=int((abs(pm - tm) > 3).sum()))
    # errors: draw the shapes again
    sh = sorted(shapes); si = {h: np.where(S['host'] == h)[0] for h in sh}; bi = {h: np.where(B['host'] == h)[0] for h in sh}; rng = np.random.default_rng(20270105)
    ed = np.linspace(-2, 20, 2201); H = lambda v: np.histogram(np.clip(v, -1.99, 19.99), ed)[0]
    hs = np.array([H(S['pm'][si[h]]) for h in sh]); hb = np.array([H(B['pm'][bi[h]]) for h in sh]); s1 = np.array([S['d'][si[h]].sum() for h in sh]); s2 = np.array([(S['d'][si[h]] ** 2).sum() for h in sh]); nn = np.array([len(si[h]) for h in sh]); T = []
    for _ in range(200):
        g = rng.integers(len(sh), size=len(sh)); p, n = hs[g].sum(0), hb[g].sum(0); cb = np.cumsum(n) - n / 2; m = s1[g].sum() / nn[g].sum(); T.append((m, np.sqrt(s2[g].sum() / nn[g].sum() - m * m), (p * cb).sum() / p.sum() / n.sum()))
    r.update(zip(('mean_err', 'spread_err', 'auc_err'), np.std(T, 0))); return {k: (round(float(v), 5) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()}


def measures(x, d):
    c, _ = np.histogram(x, COLS); c = c[20:99].astype(float); S = np.sqrt(max(0, c.var() / c.mean() ** 2 - 1 / c.mean()))
    w = np.clip(np.digitize(x, WIDE) - 1, 0, 19); ok = x >= .2; x1, d1, w1 = x[ok], d[ok], w[ok]; n = np.bincount(w1, minlength=20); m = np.bincount(w1, d1, 20) / n; v = np.bincount(w1, d1 ** 2, 20) / n - m * m
    se2 = v / n; W = np.sqrt(max(0, m.var() - se2.mean())); V = np.sqrt(v).std()
    f = np.clip((x1 * 100 + 1e-9).astype(int), 20, 99) - 20; hi = np.full(80, -99.); lo = np.full(80, 99.); np.maximum.at(hi, f, d1); np.minimum.at(lo, f, d1); R = (np.abs(np.diff(hi[:79])).mean() + np.abs(np.diff(lo[:79])).mean()) / 2
    return dict(stripes=float(S), wave=float(W), width_wave=float(V), outline=float(R)), c, m, np.sqrt(se2), np.sqrt(v)


MEAS = ('stripes', 'wave', 'width_wave', 'outline')


def save(name, rows):
    with open(f'{a.out}/{name}', 'w', newline='') as f:
        w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)


def panel(ax, x, d, title, vmax=None):   # BumpNet's own axes, cells and colours
    h = ax.hist2d(x, d, bins=(100, 100), range=[[0, 1], [-5, 5]], cmap='Spectral_r', vmin=1e-8, cmin=1, alpha=.7, vmax=vmax); ax.axhline(0, color='k', ls='--', lw=.8)
    ax.set_title(title, loc='left', fontsize=10); ax.set_xlabel('Bin of true Zmax / number of bins'); ax.set_ylabel('Zmax(BumpNet) − Zmax(true)'); plt.colorbar(h[3], ax=ax, label='Histograms', pad=.02); ax.set_xlim(0, 1); ax.set_ylim(-4, 4)


def main():
    with ProcessPoolExecutor(6) as ex:
        res = list(ex.map(load, PATH))
    D = {k: r for k, r, _ in res}; num['checks_sets'] = {k: c for k, _, c in res}
    for k, _, c in res:
        print('CHECK 1', k); [print('   ', x, y) for x, y in c.items()]
    alld = [(x, k) for k in D for x in D[k]['dig']]; num['repeated_between_sets'] = len(alld) - len({x for x, _ in alld}) - sum(c['repeated histograms inside the set'] for _, _, c in res); print('repeated between the six sets:', num['repeated_between_sets'])
    for lab, s, b in (('old held-out, same seeds', 'old_sig', 'old_nosig'), ('new, different seeds', 'data_sig', 'data_nosig')):
        n = min(len(D[s]['pull']), len(D[b]['pull'])); r = float(np.corrcoef(np.concatenate(D[s]['pull'][:n]), np.concatenate(D[b]['pull'][:n]))[0, 1]); num['correlation_sig_nosig ' + lab] = r; print('correlation with / without signal:', lab, round(r, 4))

    # ---- part A
    rows, per = [], []; grp = {}; outl = []
    for net in ('data', 'mc'):
        S, B = D[f'{net}_sig'], D[f'{net}_nosig']; g = {q: sorted({str(x) for x in L(f'{RUN[net]}/{p}/NOSYS/names.npy').reshape(-1)}) for q, p in (('all', 'smoothed'), ('used in training', 'holdout/train_pool'), ('held out', 'holdout/heldout'))}
        assert set(g['used in training']) | set(g['held out']) == set(g['all']) and not set(g['used in training']) & set(g['held out']); grp[net] = g
        for q, sh in g.items():
            rows.append(dict(network=net, group=q, **perf(S, B, sh))); print('A', rows[-1])
        for h in g['all']:
            m, mb = S['host'] == h, B['host'] == h; d = S['d'][m]
            per.append(dict(network=net, group='held out' if h in g['held out'] else 'used in training', shape=h, bins=int(S['n'][m][0]), histograms=int(m.sum()), mean=round(d.mean(), 4), spread=round(d.std(), 4), rms=round(np.sqrt((d ** 2).mean()), 4), out3=int((abs(d) > 3).sum()), false_alarms=int((B['pm'][mb] > 5).sum())))
        for lab, Q in (('with signal', S), ('no signal', B)):
            for i in np.where(abs(Q['d']) > 3)[0]:
                outl.append(dict(network=net, set=lab, shape=Q['host'][i], group='held out' if Q['host'][i] in g['held out'] else 'used in training', bins=int(Q['n'][i]), true_bin=int(Q['tb'][i]), position=round(Q['x'][i], 3), true_Z=round(Q['tm'][i], 2), bumpnet_Z=round(Q['pm'][i], 2), difference=round(Q['d'][i], 2)))
    save('table_performance.csv', rows); save('per_shape.csv', per); print('OUTLIERS > 3:', len(outl)); [print('  ', o) for o in outl]
    if outl:
        save('outliers.csv', outl)
    num['performance'] = rows

    # ---- part B
    O, N = D['old_sig'], D['data_sig']; HO, TR = grp['data']['held out'], grp['data']['used in training']; nh = np.isin(N['host'], HO); K = int(nh.sum() / 71); assert len(HO) == 71 and set(O['host']) == set(HO)
    thin = O['copy'] + 1000 * O['piece']; q5 = K // 5; th = np.isin(O['copy'], np.arange(1, q5 + 1)); assert th.sum() == nh.sum()      # the same number per shape as in the new set
    sel = {'old, all': (O['x'], O['d']), 'old, thinned': (O['x'][th], O['d'][th]), 'new': (N['x'][nh], N['d'][nh])}
    M = {k: measures(*v) for k, v in sel.items()}; num['measures'] = {k: v[0] for k, v in M.items()}; num['per_shape_new'] = K
    print('B measures', json.dumps(num['measures'], indent=1))
    # 1/2: same stripes and waves?
    co, cn = M['old, all'][1], M['new'][1]; t = co + cn; e = cn.sum() / t.sum(); X = float((((cn - t * e) ** 2) / (t * e * (1 - e))).sum()); nd = len(t) - 1
    X2 = float((((M['old, all'][2] - M['new'][2]) ** 2) / (M['old, all'][3] ** 2 + M['new'][3] ** 2)).sum())
    num['old_vs_new'] = dict(stripes_chi2=X, stripes_ndf=nd, stripes_p=float(chi2d.sf(X, nd)), stripes_r=float(np.corrcoef(co, cn)[0, 1]), wave_chi2=X2, wave_ndf=20, wave_p=float(chi2d.sf(X2, 20)), wave_r=float(np.corrcoef(M['old, all'][2], M['new'][2])[0, 1]), width_r=float(np.corrcoef(M['old, all'][4], M['new'][4])[0, 1]))
    # geometry
    nb = {h: int(N['n'][N['host'] == h][0]) for h in HO}; G = np.zeros(100)
    for h in HO:
        n = nb[h]; s = int(.2 * n); G += np.histogram(np.arange(s, n) / n, COLS)[0] / (n - s)
    G = G[20:99]; u = np.random.default_rng(20270106).uniform(size=len(O['tb'])); even = (O['tb'] + u) / O['n']; Me = measures(even, O['d'])
    num['geometry'] = dict(r_with_old=float(np.corrcoef(G, co)[0, 1]), expected_stripes=float(G.std() / G.mean()), stripes_even_positions=Me[0]['stripes'], left_over=Me[0]['stripes'] / M['old, all'][0]['stripes'], other_measures_even=Me[0])
    print('B old vs new', json.dumps(num['old_vs_new'])); print('B geometry', json.dumps(num['geometry']))

    # curves (check 5), all 283
    sm = f'{a.data}/smoothed/NOSYS'; cn_ = [str(x) for x in L(f'{sm}/names.npy').reshape(-1)]; cb, cd, ce = L(f'{sm}/background.npy'), L(f'{sm}/bin_content.npy'), L(f'{sm}/bin_edges.npy'); rng = np.random.default_rng(20270107); cur = {}
    for h, b, c, ed in zip(cn_, cb, cd, ce):
        b, c = A(b), A(c); lb = np.log(b); sl = -np.diff(lb); tv = np.abs(np.diff(sl)).sum(); im = int(b.argmax()); X = float(((c - b) ** 2 / b).sum()); toy = ((rng.poisson(b, (2000, len(b))) - b) ** 2 / b).sum(1); pu = (c - b) / np.sqrt(b)
        cur[h] = dict(bins=len(b), events=float(c.sum()), rise_after_max=float(max(0, np.diff(b[im:]).max() if im < len(b) - 1 else 0)), max_bin=im, waviness=float(tv - abs(sl[-1] - sl[0])), steepest=float(sl.max()), chi2_per_bin=X / len(b), p_chi2=float((toy >= X).mean()), pull_correlation=float(np.corrcoef(pu[:-1], pu[1:])[0, 1]), largest_pull=float(np.abs(pu).max()), b=b, c=c, mass=(A(ed)[:-1] + A(ed)[1:]) / 2)
    w99 = float(np.percentile([cur[h]['waviness'] for h in TR], 99)); num['waviness_99pct_training'] = w99
    for h in cur:
        cur[h]['flag'] = ' '.join(t for t, v in (('rise', cur[h]['rise_after_max'] > 0), ('chi2', cur[h]['p_chi2'] < .001), ('wavy', cur[h]['waviness'] > w99)) if v)
    for lab, hs in (('held out', HO), ('used in training', TR)):
        z = num['curves ' + lab] = {**{f: [round(float(v), 4) for v in np.percentile([cur[h][f] for h in hs], [0, 50, 84, 97.5, 100])] for f in ('waviness', 'steepest', 'chi2_per_bin', 'p_chi2', 'pull_correlation', 'largest_pull', 'max_bin')}, 'rise': sum(cur[h]['rise_after_max'] > 0 for h in hs), 'p_chi2 < 0.001': sum(cur[h]['p_chi2'] < .001 for h in hs), 'wavy': sum(cur[h]['waviness'] > w99 for h in hs)}; print('B5 curves', lab, z)
    print('B5 flagged:', [(short(h), h in HO, cur[h]['flag'], round(cur[h]['waviness'], 3), cur[h]['p_chi2']) for h in cur if cur[h]['flag']])

    # 3: shapes
    full = {k: M[k][0] for k in ('old, all', 'new')}; T = []; big = abs(O['d']) > 1.5
    for h in HO:
        m, m2 = O['host'] == h, N['host'] == h; d, d2 = O['d'][m], N['d'][m2]; lo = measures(O['x'][~m], O['d'][~m])[0]
        T.append(dict(shape=h, bins=nb[h], events=round(cur[h]['events']), old_histograms=int(m.sum()), old_mean=round(d.mean(), 4), old_spread=round(d.std(), 4), old_rms=round(float(np.sqrt((d ** 2).mean())), 4), new_mean=round(d2.mean(), 4), new_spread=round(d2.std(), 4), new_rms=round(float(np.sqrt((d2 ** 2).mean())), 4),
                      share_of_entries_beyond_1p5_pct=round(100 * (big & m).sum() / big.sum(), 2), **{f'{k}_change_when_left_out_pct': round(100 * (lo[k] / full['old, all'][k] - 1), 2) for k in MEAS}, steepest=round(cur[h]['steepest'], 4), waviness=round(cur[h]['waviness'], 4), chi2_per_bin=round(cur[h]['chi2_per_bin'], 3), p_chi2=cur[h]['p_chi2'], curve_flag=cur[h]['flag']))
    T.sort(key=lambda r: -r['old_rms']); [r.update(rank=i + 1) for i, r in enumerate(T)]; save('heldout_71_shapes.csv', T); W5 = [r['shape'] for r in T[:5]]
    print('B3 the 12 worst:'); [print('  ', {k: v for k, v in r.items()}) for r in T[:12]]
    for k in MEAS:
        z = sorted(T, key=lambda r: r[f'{k}_change_when_left_out_pct'])[:4]; print('  largest drop of', k, [(short(r['shape']), r['bins'], r[f'{k}_change_when_left_out_pct']) for r in z])
    num['old_new_shape_mean_r'] = float(np.corrcoef([r['old_mean'] for r in T], [r['new_mean'] for r in T])[0, 1]); num['old_new_shape_spread_r'] = float(np.corrcoef([r['old_spread'] for r in T], [r['new_spread'] for r in T])[0, 1])
    num['what_goes_with_rms (Spearman, held out)'] = {f: [round(float(v), 4) for v in spearmanr([cur[r['shape']][f] for r in T], [r['old_rms'] for r in T])] for f in ('bins', 'events', 'steepest', 'waviness', 'chi2_per_bin')}
    pd_ = [r for r in per if r['network'] == 'data']; num['what_goes_with_rms (Spearman, all 283)'] = {f: [round(float(v), 4) for v in spearmanr([cur[r['shape']][f] for r in pd_], [r['rms'] for r in pd_])] for f in ('bins', 'events', 'steepest', 'waviness', 'chi2_per_bin')}
    print({k: v for k, v in num.items() if 'what_goes' in k or 'old_new_shape' in k})
    WO = {}
    for lab, hs in (('without e1b1', [E1]), ('without the 5 worst', W5)):
        for s, (x, d, h) in (('old, all', (O['x'], O['d'], O['host'])), ('new', (N['x'][nh], N['d'][nh], N['host'][nh]))):
            k = ~np.isin(h, hs); WO[lab, s] = measures(x[k], d[k])[0]; num[f'measures {s} {lab}'] = WO[lab, s]; print('B3', s, lab, WO[lab, s], 'mean', round(d[k].mean(), 4), 'spread', round(d[k].std(), 4))

    # 4: 71 random training shapes, new set
    r1 = random.Random(20270102); draws = [sorted(r1.sample(TR, 71)) for _ in range(200)]; idx = {h: np.where(N['host'] == h)[0] for h in TR}; R = []
    for g in draws:
        i = np.concatenate([idx[h] for h in g]); R.append(measures(N['x'][i], N['d'][i])[0])
    num['random_71'] = {}
    for k in MEAS:
        v = np.array([r[k] for r in R]); h = full['new'][k]; md = float(np.median(v)); w1, w5 = WO['without e1b1', 'new'][k], WO['without the 5 worst', 'new'][k]
        num['random_71'][k] = dict(median=md, central95=[float(x) for x in np.percentile(v, [2.5, 97.5])], first_three=[float(x) for x in v[:3]], held_out=h, share_of_draws_at_least_as_high=float((v >= h).mean()), without_e1b1=w1, excess_removed_by_e1b1=float((h - w1) / (h - md)) if h != md else None, excess_removed_by_5=float((h - w5) / (h - md)) if h != md else None); print('B4', k, json.dumps(num['random_71'][k]))
    alltr = np.isin(N['host'], TR); num['measures all 212 training'] = measures(N['x'][alltr], N['d'][alltr])[0]; print('B4 all 212', num['measures all 212 training'])
    json.dump(dict(draws=draws[:3], worst5=W5), open(f'{a.out}/selections.json', 'w'), indent=1)

    # ---- figures
    f = lambda k: f"stripes {100 * k['stripes']:.1f}%, wave {k['wave']:.3f}, outline {k['outline']:.2f}"
    cx = np.arange(20, 99) / 100 + .005; wx = (WIDE[:-1] + WIDE[1:]) / 2
    fig, ax = plt.subplots(2, 3, figsize=(16, 8.6), layout='constrained'); v = max(np.histogram2d(*sel[k], bins=(COLS, np.linspace(-5, 5, 101)))[0].max() for k in ('old, thinned', 'new'))
    panel(ax[0, 0], *sel['old, all'], f"Old set, all {len(O['d']):,} histograms\n{f(M['old, all'][0])}"); panel(ax[0, 1], *sel['old, thinned'], f"Old set, {int(th.sum()):,} of them\n{f(M['old, thinned'][0])}", v); panel(ax[0, 2], *sel['new'], f"New seeds, {int(nh.sum()):,} histograms\n{f(M['new'][0])}", v)
    b = ax[1, 0]; b.plot(cx, co / co.mean(), color=BLUE, lw=1.6, label='old seeds'); b.plot(cx, cn / cn.mean(), color=ORANGE, lw=1.2, label='new seeds'); b.plot(cx, G / G.mean(), color=INK, lw=1, ls=':', label='expected from the bin numbers alone'); b.set_title('Stripes: histograms per column, relative to the average', loc='left', fontsize=10); b.set_ylabel('Relative number')
    b = ax[1, 1]
    for k, c, l in (('old, all', BLUE, 'old seeds'), ('new', ORANGE, 'new seeds')):
        b.errorbar(wx, M[k][2], M[k][3], color=c, lw=1.6, marker='o', ms=3, label=l)
    b.axhline(0, color=GREY, lw=.8); b.set_title('Wave: mean difference along the range', loc='left', fontsize=10); b.set_ylabel('Mean difference')
    b = ax[1, 2]
    for k, c, l in (('old, all', BLUE, 'old seeds'), ('new', ORANGE, 'new seeds')):
        b.plot(wx, M[k][4], color=c, lw=1.6, marker='o', ms=3, label=l)
    b.set_ylim(0); b.set_title('Width: spread of the difference along the range', loc='left', fontsize=10); b.set_ylabel('Spread')
    for b in ax[1]:
        b.legend(frameon=False, fontsize=9); b.set_xlabel('Bin of true Zmax / number of bins'); b.spines[['top', 'right']].set_visible(False)
    fig.suptitle('Held-out shapes, network trained on data: old seeds against new seeds', x=.01, ha='left', fontsize=13); fig.savefig(f'{a.out}/1_old_and_new_seeds.png', dpi=130); plt.close(fig)

    fig, ax = plt.subplots(1, 4, figsize=(21, 4.8), layout='constrained'); panel(ax[0], *sel['old, all'], f"All 71 shapes\n{f(M['old, all'][0])}"); panel(ax[3], even, O['d'], f"All 71, positions spread evenly in their bin\n{f(Me[0])}")
    for b, lab, hs in ((ax[1], 'Without e1b1 / 2ex_0mx_0jx_2bx', [E1]), (ax[2], 'Without the 5 worst shapes', W5)):
        k = ~np.isin(O['host'], hs); panel(b, O['x'][k], O['d'][k], f"{lab}\n{f(measures(O['x'][k], O['d'][k])[0])}")
    fig.suptitle('Held-out shapes, old set: what makes the edges, the waves and the stripes', x=.01, ha='left', fontsize=13); fig.savefig(f'{a.out}/2_without_shapes.png', dpi=130); plt.close(fig)

    fig = plt.figure(figsize=(21, 8.2), layout='constrained'); gs = fig.add_gridspec(2, 4, height_ratios=[1.5, 1]); P = [('71 held-out shapes', *sel['new'])] + [(f'71 random training shapes, draw {j + 1}', *(N[q][np.isin(N['host'], draws[j])] for q in 'xd')) for j in range(3)]
    v = max(np.histogram2d(x, d, bins=(COLS, np.linspace(-5, 5, 101)))[0].max() for _, x, d in P)
    for j, (t, x, d) in enumerate(P):
        panel(fig.add_subplot(gs[0, j]), x, d, f'{t}\n{f(measures(x, d)[0])}', v)
    for j, (k, t) in enumerate(zip(MEAS, ('Stripes', 'Wave of the mean', 'Wave of the width', 'Ragged outline'))):
        b = fig.add_subplot(gs[1, j]); b.hist([r[k] for r in R], 25, color='#9fb8d6', label='200 draws of 71 training shapes'); b.axvline(full['new'][k], color=ORANGE, lw=2.2, label='held-out shapes'); b.axvline(WO['without e1b1', 'new'][k], color=ORANGE, lw=1.5, ls=':', label='held-out without e1b1'); b.set_title(t, loc='left', fontsize=10); b.set_ylabel('Draws'); b.set_xlabel('Size of the effect'); b.spines[['top', 'right']].set_visible(False)
        if not j:
            b.legend(frameon=False, fontsize=8)
    fig.suptitle('Same panel for any 71 shapes, new set, equal numbers of histograms', x=.01, ha='left', fontsize=13); fig.savefig(f'{a.out}/3_random_training_shapes.png', dpi=120); plt.close(fig)

    fig = plt.figure(figsize=(20, 9), layout='constrained'); gs = fig.add_gridspec(4, 4, width_ratios=[1.25, 1, 1, 1]); b = fig.add_subplot(gs[:, 0])
    for h in HO:
        y = cur[h]['b']; b.plot((np.arange(len(y)) + .5) / len(y), y, color=ORANGE if h in W5 else GREY, lw=1.6 if h in W5 else .7, alpha=1 if h in W5 else .7, zorder=3 if h in W5 else 2)
    b.set_yscale('log'); b.set_xlabel('Bin / number of bins'); b.set_ylabel('Events per bin'); b.set_title('All 71 held-out curves (orange: the 5 worst)', loc='left', fontsize=10); b.spines[['top', 'right']].set_visible(False)
    for j, h in enumerate(W5):
        r, c = divmod(j, 3); b = fig.add_subplot(gs[2 * r, c + 1]); z = cur[h]; b.step(z['mass'], np.where(z['c'] > 0, z['c'], np.nan), where='mid', color=INK, lw=.8, label='data'); b.plot(z['mass'], z['b'], color=ORANGE, lw=1.6, label='smooth curve'); b.axvline(z['mass'][int(.2 * z['bins'])], color=GREY, ls=':', lw=1); b.set_yscale('log'); b.set_ylabel('Events')
        t = next(q for q in T if q['shape'] == h); b.set_title(f"{j + 1}. {short(h)}\n{z['bins']} bins; difference: mean {t['old_mean']:+.2f}, spread {t['old_spread']:.2f}", loc='left', fontsize=9.5); b2 = fig.add_subplot(gs[2 * r + 1, c + 1], sharex=b); b2.step(z['mass'], (z['c'] - z['b']) / np.sqrt(z['b']), where='mid', color=BLUE, lw=.8); b2.axhline(0, color=GREY, lw=.7); b2.set_ylim(-4.5, 4.5); b2.set_ylabel('(data − curve)\n/ √curve'); b2.set_xlabel('Mass (GeV)')
        for y in (b, b2):
            y.spines[['top', 'right']].set_visible(False)
        if not j:
            b.legend(frameon=False, fontsize=8)
    fig.suptitle('The smooth curves themselves (dotted line: start of the used range)', x=.01, ha='left', fontsize=13); fig.savefig(f'{a.out}/4_curves.png', dpi=120); plt.close(fig)
    # all 71 one by one, for the look by eye (stays on the cluster)
    fig, ax = plt.subplots(9, 8, figsize=(28, 27), layout='constrained')
    for b, r in zip(ax.flat, T):
        z = cur[r['shape']]; b.step(z['mass'], np.where(z['c'] > 0, z['c'], np.nan), where='mid', color=INK, lw=.6); b.plot(z['mass'], z['b'], color=ORANGE, lw=1.4); b.set_yscale('log'); b.set_title(f"{r['rank']}. {short(r['shape'])} {z['flag']}", fontsize=8)
    for b in ax.flat[len(T):]:
        b.axis('off')
    fig.savefig(f'{a.out}/all_71_curves_with_data.png', dpi=85); plt.close(fig)
    json.dump(num, open(f'{a.out}/numbers.json', 'w'), indent=1, default=float); print('ALL DONE')


if __name__ == '__main__':
    main()
