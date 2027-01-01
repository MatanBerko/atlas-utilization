"""ADDED AFTER THE REHEARSAL (not fixed beforehand, see README 'Added later'). Why is the wave larger for held-out shapes? Read-only inputs.
Usage: extra_checks.py --sets DIR --data RUN --mc RUN --cross PRED_DIR --out DIR     (PRED_DIR: MC network on the DATA set with signal)"""
import argparse, hashlib, json, random, re
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
ap = argparse.ArgumentParser()
for k in ('sets', 'data', 'mc', 'cross', 'out'):
    ap.add_argument('--' + k, required=True)
a = ap.parse_args(); L = lambda f: np.load(f, allow_pickle=True); A = lambda x: np.asarray(x, float).ravel(); strip = lambda x: re.sub(r'_\d+$', '', str(x))
short = lambda x: x.replace('mass_', '').replace('_width_10.0', '').replace('_cat_', ' / ')
COLS = np.linspace(0, 1, 101); WIDE = np.linspace(.2, 1, 21); num = {}; BLUE, ORANGE, GREY = '#2a78d6', '#eb6834', '#8a8a86'
H = f'{a.data}/merged/test/heldout/percent_with_signal_'; S = a.sets
JOBS = {'old held-out, DATA network': (H + '1.0', f'{a.data}/prediction_152430741/test/heldout/percent_with_signal_1.0'), 'new, DATA network': (f'{S}/sets/data_sig', f'{S}/predictions/data_sig'),
        'new DATA set, MC network': (f'{S}/sets/data_sig', a.cross), 'new MC set, MC network': (f'{S}/sets/mc_sig', f'{S}/predictions/mc_sig'),
        'old no signal': (H + '0.0', None), 'new data no signal': (f'{S}/sets/data_nosig', None), 'new MC no signal': (f'{S}/sets/mc_nosig', None)}


def load(k):
    t, p = JOBS[k]; nm = L(f'{t}/names.npy').reshape(-1); bc = L(f'{t}/bin_content.npy'); R = dict(dig=[hashlib.sha1(A(c).tobytes()).hexdigest() for c in bc], host=np.array([strip(x) for x in nm]), names=nm, zw=np.array([A(w)[0] for w in L(f'{t}/wanted_z_and_mu.npy')]))
    if p:
        z, q = L(f'{t}/true_z.npy'), L(f'{p}/pred_z.npy'); n = np.array([len(x) for x in z]); s = (.2 * n).astype(int); b = np.array([j + A(x)[j:].argmax() for x, j in zip(z, s)])
        R.update(n=n, b=b, x=b / n, d=np.array([A(y)[j:].max() - A(x)[j:].max() for x, y, j in zip(z, q, s)]))
    return k, R


def wave(x, d):   # as in analyse.py
    w = np.clip(np.digitize(x, WIDE) - 1, 0, 19); o = x >= .2; w, d = w[o], d[o]; n = np.bincount(w, minlength=20); m = np.bincount(w, d, 20) / n; v = np.bincount(w, d * d, 20) / n - m * m
    return float(np.sqrt(max(0, m.var() - (v / n).mean()))), float(np.sqrt(v).std()), m, np.sqrt(v / n)


def stripes(x, lo=22, hi=98):   # without the columns next to the two ends of the range
    c = np.histogram(x, COLS)[0][lo:hi].astype(float); return float(np.sqrt(max(0, c.var() / c.mean() ** 2 - 1 / c.mean())))


def main():
    with ProcessPoolExecutor(4) as ex:
        D = dict(ex.map(load, JOBS))
    # a. repeated histograms, by pair of sets
    K = [k for k in D if k != 'new DATA set, MC network']
    for p, q in combinations(K, 2):
        c = set(D[p]['dig']) & set(D[q]['dig'])
        if c:
            ip = {h: i for i, h in enumerate(D[p]['dig'])}; iq = {h: i for i, h in enumerate(D[q]['dig'])}; same = sum(ip[h] == iq[h] for h in c)
            print(f'a. repeated: {p} / {q}: {len(c)}, at the same place in both: {same}; wanted Z {min(D[p]["zw"][ip[h]] for h in c):.2f}-{max(D[p]["zw"][ip[h]] for h in c):.2f}; shapes', len({D[p]["host"][ip[h]] for h in c})); num[f'repeated {p} / {q}'] = [len(c), same]
    G = {n: {q: sorted({str(x) for x in L(f'{r}/holdout/{p}/NOSYS/names.npy').reshape(-1)}) for q, p in (('tr', 'train_pool'), ('ho', 'heldout'))} for n, r in (('data', a.data), ('mc', a.mc))}
    O = D['old held-out, DATA network']; u = np.random.default_rng(20270106).uniform(size=len(O['b'])); num['b. stripes 0.22-0.98'] = dict(panel=stripes(O['x']), even=stripes((O['b'] + u) / O['n'])); print('b. stripes 0.22-0.98', num['b. stripes 0.22-0.98'])
    # c. held out against 200 draws of training shapes, for three cases
    r1 = random.Random(20270102); dr = {'data': [r1.sample(G['data']['tr'], 71) for _ in range(200)]}; r2 = random.Random(20270108); dr['mc'] = [r2.sample(G['mc']['tr'], len(G['mc']['ho'])) for _ in range(200)]; C = {}
    for k, g in (('new, DATA network', 'data'), ('new DATA set, MC network', 'data'), ('new MC set, MC network', 'mc')):
        N = D[k]; I = {h: np.where(N['host'] == h)[0] for h in G[g]['tr'] + G[g]['ho']}; J = lambda hs: np.concatenate([I[h] for h in hs]); f = lambda hs: wave(N['x'][J(hs)], N['d'][J(hs)]); h = f(G[g]['ho']); R = [f(x) for x in dr[g]]; w = np.array([x[0] for x in R]); v = np.array([x[1] for x in R])
        sm = {q: np.array([N['d'][I[x]].mean() for x in G[g][q]]) for q in ('tr', 'ho')}; sp = {q: np.array([N['d'][I[x]].std() for x in G[g][q]]) for q in ('tr', 'ho')}
        C[k] = (h, np.array([x[2] for x in R]), f(G[g]['tr'])); num['c. ' + k] = dict(wave_held_out=h[0], draws_median=float(np.median(w)), draws_central95=[float(x) for x in np.percentile(w, [2.5, 97.5])], share_as_high=float((w >= h[0]).mean()), width_held_out=h[1], width_median=float(np.median(v)), width_share_as_high=float((v >= h[1]).mean()),
            scatter_of_shape_means=dict(held_out=float(sm['ho'].std()), training=float(sm['tr'].std())), mean_spread_per_shape=dict(held_out=float(sp['ho'].mean()), training=float(sp['tr'].mean()))); print('c.', k, json.dumps(num['c. ' + k]))
    # d. training shapes with the same numbers of bins as the held-out ones
    N = D['new, DATA network']; nb = {h: int(N['n'][N['host'] == h][0]) for h in G['data']['tr'] + G['data']['ho']}; r3 = random.Random(20270109); W = []; I = {h: np.where(N['host'] == h)[0] for h in nb}
    for _ in range(200):
        left = set(G['data']['tr']); g = []; ho = G['data']['ho'][:]; r3.shuffle(ho)
        for h in ho:
            c = sorted(sorted(left), key=lambda t: abs(nb[t] - nb[h]))[:5]; t = r3.choice(c); left.discard(t); g.append(t)
        i = np.concatenate([I[h] for h in g]); W.append(wave(N['x'][i], N['d'][i])[0])
    h0 = num['c. new, DATA network']['wave_held_out']; num['d. draws with the same bin numbers'] = dict(median=float(np.median(W)), central95=[float(x) for x in np.percentile(W, [2.5, 97.5])], share_as_high=float((np.array(W) >= h0).mean())); print('d.', num['d. draws with the same bin numbers'])
    for lab, sel in (('at most 60 bins', lambda n: n <= 60), ('61-150 bins', lambda n: 60 < n <= 150), ('over 150 bins', lambda n: n > 150)):
        o = {}
        for q in ('ho', 'tr'):
            hs = [h for h in G['data'][q] if sel(nb[h])]; i = np.concatenate([I[h] for h in hs]); w = wave(N['x'][i], N['d'][i]); o[q] = dict(shapes=len(hs), wave=round(w[0], 4), mean_by_position=[round(float(x), 3) for x in w[2][::2]])
        num['d. ' + lab] = o; print('d.', lab, o)
    # e. smoothing: data against curve inside the used range only; panel without every curve flagged by chi2
    sm = f'{a.data}/smoothed/NOSYS'; rng = np.random.default_rng(20270110); P = {}
    for h, b, c in zip(L(f'{sm}/names.npy').reshape(-1), L(f'{sm}/background.npy'), L(f'{sm}/bin_content.npy')):
        b, c = A(b), A(c); s = int(.2 * len(b)); f = lambda b, c: float((((rng.poisson(b, (4000, len(b))) - b) ** 2 / b).sum(1) >= ((c - b) ** 2 / b).sum()).mean()); pu = (c - b) / np.sqrt(b); P[str(h)] = (f(b, c), f(b[s:], c[s:]), int(np.abs(pu).argmax()), float(np.abs(pu).max()), len(b))
    for q in ('ho', 'tr'):
        x = [P[h] for h in G['data'][q]]; num[f'e. {q}'] = dict(shapes=len(x), p_below_0p001_whole=sum(y[0] < .001 for y in x), p_below_0p001_used_range=sum(y[1] < .001 for y in x), of_flagged_largest_pull_in_first_20pct=sum(y[0] < .001 and y[2] < .2 * y[4] for y in x)); print('e.', q, num[f'e. {q}'])
    fl = [h for h in G['data']['ho'] if P[h][0] < .001]; k = ~np.isin(O['host'], fl); num['e. wave without flagged curves'] = [wave(O['x'], O['d'])[0], wave(O['x'][k], O['d'][k])[0]]; print('e. wave all / without the flagged curves', num['e. wave without flagged curves'], 'flagged', [(short(h), P[h]) for h in fl])
    # f. step near 0.8: mean in 2% columns
    for k, hs in (('old held-out, DATA network', G['data']['ho']), ('new, DATA network', G['data']['tr'])):
        i = np.isin(D[k]['host'], hs); c = np.floor(D[k]['x'][i] * 50 + 1e-9).astype(int); num['f. ' + k] = [[round(j / 50, 2), round(float(D[k]['d'][i][c == j].mean()), 3)] for j in range(10, 50)]; print('f.', k, num['f. ' + k])
    i = {h: O['host'] == h for h in G['data']['ho']}; st = sorted(((float(O['d'][m & (O['x'] >= .8) & (O['x'] < .9)].mean() - O['d'][m & (O['x'] >= .7) & (O['x'] < .8)].mean()), short(h), nb[h]) for h, m in i.items())); num['f. step 0.7-0.8 to 0.8-0.9 per shape'] = st; print('f. step per shape: median', np.median([x[0] for x in st]), 'down in', sum(x[0] < 0 for x in st), 'of 71;', st[:6], st[-4:])
    # figure
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6), sharey=True, layout='constrained'); x = (WIDE[:-1] + WIDE[1:]) / 2
    for b, (k, (h, R, t)), tt in zip(ax, C.items(), ('DATA network on data shapes:\norange = never seen, blue = used in training', 'MC network on the same data shapes:\nit has seen none of them', 'MC network on MC shapes:\norange = never seen, blue = used in training')):
        b.fill_between(x, *np.percentile(R, [2.5, 97.5], axis=0), color=BLUE, alpha=.2, lw=0, label='95% of 200 random groups of the other shapes'); b.plot(x, t[2], color=BLUE, lw=1.6, label='the other 212 shapes'); b.errorbar(x, h[2], h[3], color=ORANGE, lw=1.8, marker='o', ms=3, label='held-out shapes'); b.axhline(0, color=GREY, lw=.8)
        b.set_title(tt, loc='left', fontsize=10); b.set_xlabel('Bin of true Zmax / number of bins'); b.spines[['top', 'right']].set_visible(False)
    ax[0].set_ylabel('Mean of Zmax(BumpNet) − Zmax(true)'); ax[0].legend(frameon=False, fontsize=8); fig.savefig(f'{a.out}/5_wave_seen_and_unseen.png', dpi=130); json.dump(num, open(f'{a.out}/numbers_extra.json', 'w'), indent=1); print('ALL DONE')


if __name__ == '__main__':
    main()
