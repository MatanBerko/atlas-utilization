"""Steps 1-3: numbers and plots from the packed job output (definitions: ../README.md). Runs on the Mac in under a minute.
python analyse.py RUN_DIR EXCESSES.csv MC_LIST.txt DELIVERY_NOT_SCANNED.csv OUT_DIR"""
import csv, json, sys
from collections import Counter
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
run, exc, mclist, notsc, out = sys.argv[1:]
INK, GREY, BLUE, RED = '#222222', '#8a8a8a', '#2a6fdb', '#c8452f'
plt.rcParams.update({'font.size': 8, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': '#666666'})
R = {}


def load(f):
    d = np.load(f, allow_pickle=True)
    return {str(n): {k: d[k][i] for k in d.files} for i, n in enumerate(d['names'])}


def neighbours_mean(c, i):
    n = [j for j in range(max(0, i - 3), min(len(c), i + 4)) if j != i and c[j] > 0]
    return np.mean(c[n]) if len(n) >= 2 else np.inf


# ---------------- step 1
data = load(f'{run}/data_smoothed.npz')
acc = {n: d for n, d in data.items() if d['accepted']}
mc = {l.split('\t')[2].strip(): (l.split('\t')[0], l.split('\t')[1]) for l in open(mclist) if not l.startswith('#')}
mca = {n for n, v in mc.items() if v[0] == 'accepted'}
ns = {r['histogram_name'] if 'histogram_name' in r else r['histogram'] for r in csv.DictReader(open(notsc))}
strict = {n for n, d in acc.items() if (np.diff(d['background']) < 0).all()}
R['step1'] = dict(histograms=len(data), accepted=len(acc), rejected=len(data) - len(acc),
                  reasons=dict(Counter(d['fail_reason'] for d in data.values() if not d['accepted'])),
                  fits=dict(Counter(d['fit'].split(' ')[0] for d in acc.values())), strictly_falling=len(strict), not_strict=sorted(set(acc) - strict),
                  bins=[int(f([len(d['background']) for d in acc.values()])) for f in (min, np.median, max)],
                  accepted_in_both=len(set(acc) & mca), only_data=sorted(set(acc) - mca), only_mc=sorted(mca - set(acc)),
                  scanned_but_rejected=sorted(n for n in data if n not in ns and n not in acc), not_scanned_but_accepted=sorted(ns & set(acc)))
with open(f'{out}/accepted_rejected_data.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['histogram', 'status', 'fit', 'reason', 'bins_kept', 'from_GeV', 'to_GeV', 'strictly_falling', 'accepted_in_14Dec_MC'])
    for n, d in data.items():
        a = d['accepted']; e = d['bin_edges']
        w.writerow([n, 'accepted' if a else 'rejected', d['fit'] or '', d['fail_reason'], len(d['background']) if a else '', *(('%g' % e[0], '%g' % e[-1]) if a else ('', '')), n in strict if a else '', n in mca])

# ---------------- step 2
rows, X = [], list(csv.DictReader(open(exc)))
fig = plt.figure(figsize=(20, 21)); axs = np.empty((6, 6), object)
for q, g in enumerate(fig.add_gridspec(3, 1, hspace=.27)):
    sub = g.subgridspec(2, 6, height_ratios=[2.4, 1], hspace=.1, wspace=.3)
    for u in range(12):
        axs[2 * q + u // 6, u % 6] = fig.add_subplot(sub[u // 6, u % 6])
for p, x in enumerate(X):
    n, m, z = x['histogram_name'], float(x['position_GeV']), float(x['max_Z'])
    d = data[n]
    a, b = axs[2 * (p // 6), p % 6], axs[2 * (p // 6) + 1, p % 6]
    a.set_title(f"{x['rank']}. {x['final_state']}\n{x['mass']}\nBumpNet Z = {z:.2f} at {m:.0f} GeV", fontsize=7.5, loc='left')
    if not d['accepted']:
        a.text(.1, .5, 'no smooth curve: ' + d['fail_reason'], transform=a.transAxes); b.axis('off'); continue
    e, c, B = d['bin_edges'], d['bin_content'], d['background']; cen = (e[1:] + e[:-1]) / 2
    pull = (c - B) / np.sqrt(B); i = int(np.argmin(abs(cen - m))); near = slice(max(0, i - 2), i + 3)
    inside = e[0] <= m < e[-1]
    zr = float(np.nanmax(d['true_z'][near])) if inside else np.nan
    rows.append(dict(rank=int(x['rank']), histogram=n, mass=m, Z_26Dec=z, inside=bool(inside), fit=d['fit'], data=float(c[i]), curve=float(B[i]),
                     pull_at_bin=float(pull[i]), Z_data_vs_curve=zr))
    lo, hi = max(0, i - 30), min(len(c), i + 31)          # +-300 GeV around the excess
    s = slice(lo, hi)
    a.errorbar(cen[s], c[s], np.sqrt(c[s]), fmt='o', ms=2.2, lw=.7, color=INK, label='data')
    a.plot(cen[s], B[s], color=BLUE, lw=1.6, label='smooth curve')
    a.set_yscale('log'); a.set_ylim(max(.5, .5 * B[s].min()), 1.8 * max(c[s].max(), B[s].max()))
    b.bar(cen[s], pull[s], 10, color=GREY); b.axhline(0, color=INK, lw=.6); b.set_ylim(-5, 8)
    for ax in (a, b):
        ax.axvspan(m - 25, m + 25, color=RED, alpha=.18, lw=0); ax.set_xlim(e[lo], e[hi])
    a.tick_params(labelbottom=False)
    b.set_xlabel('mass [GeV]')
    b.text(.98, .97, f'Z of data against curve: {zr:.1f}', transform=b.transAxes, ha='right', va='top', fontsize=7.5)
    if p % 6 == 0:
        a.set_ylabel('events / 10 GeV'); b.set_ylabel('(data - curve)\n/ sqrt(curve)')
for q in range(len(X), 18):
    axs[2 * (q // 6), q % 6].axis('off'); axs[2 * (q // 6) + 1, q % 6].axis('off')
h, l = axs[0, 0].get_legend_handles_labels(); h.append(plt.Rectangle((0, 0), 1, 1, color=RED, alpha=.18)); l.append('excess of the 26 Dec delivery')
axs[4, 5].legend(h, l, loc='center', fontsize=10, frameon=False)
fig.suptitle('The 17 excesses of the 26 Dec delivery against the smooth curves of the same data (300 GeV on each side shown)', fontsize=13, y=.93)
fig.savefig(f'{out}/excesses_17.png', dpi=110, bbox_inches='tight'); plt.close(fig)
R['step2'] = rows

# ---------------- step 3
T = np.load(f'{run}/toys_truth.npz', allow_pickle=True); toys = load(f'{run}/toys_smoothed.npz')
V = ['Z3w1', 'Z5w1', 'Z3w3', 'Z5w3']
rec = []
for t in range(len(T['name'])):
    n, e, c0 = str(T['name'][t]), T['edges'][t], float(T['centre'][t]); cen = (e[1:] + e[:-1]) / 2
    base, ctrl = toys[f'{n}@@b'], toys[f'{n}@@ctrl']
    for v in V:
        w = int(v[-1]); win = np.where(abs(cen - c0) <= 20 * w)[0]; d = toys[f'{n}@@{v}']
        S = float(T[f's_{v}'][t][win].sum())
        r = dict(histogram=n, group=int(T['group'][t]), version=v, events=float(T['B'][t].sum()), centre=c0, B_window=float(T['B'][t][win].sum()), S_window=S,
                 S_total=float(T[f'S_{v}'][t].sum()), Z_1bin=float(T[f'z1_{v}'][t]), Z_matched=float(T[f'zmatched_{v}'][t]), fit_b=base['fit'], fit_s=d['fit'], problem='', kept=np.nan, noise=np.nan, noisy=True)
        rng = lambda q: q['accepted'] and abs(q['bin_edges'][0] - e[0]) < 1e-6 and len(q['background']) > win[-1]
        if not d['accepted']: r['problem'] = 'fit with signal failed: ' + d['fail_reason']
        elif not base['accepted']: r['problem'] = 'fit without signal failed: ' + base['fail_reason']
        elif not (rng(d) and rng(base)): r['problem'] = 'window not inside both curves'
        elif S == 0: r['problem'] = 'no signal event in window'
        else:
            k = lambda q: float(q['background'][win].sum())
            r['kept'] = (k(d) - k(base)) / S
            r['noise'] = abs(k(ctrl) - k(base)) / S if rng(ctrl) else np.nan
            r['noisy'] = not (r['noise'] <= .25 and S >= 5)
        rec.append(r)
with open(f'{out}/kept_fraction_per_histogram.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, rec[0].keys()); w.writeheader(); w.writerows(rec)


def summary(rs):
    k = np.array([r['kept'] for r in rs if np.isfinite(r['kept'])]); q = np.array([r['kept'] for r in rs if np.isfinite(r['kept']) and not r['noisy']])
    def s(a):
        if not len(a): return dict(n=0, too_noisy=True)
        g = np.random.default_rng(20261228); bs = np.median(g.choice(a, (2000, len(a))), axis=1); hw = float(np.diff(np.percentile(bs, [16, 84]))[0] / 2)
        return dict(n=len(a), median=float(np.median(a)), p16=float(np.percentile(a, 16)), p84=float(np.percentile(a, 84)), median_error=hw, too_noisy=bool(len(a) < 20 or hw > .15))
    return dict(all=s(k), without_noisy=s(q), problems=dict(Counter(r['problem'] for r in rs if r['problem'])))


R['step3'] = {v: {g: summary([r for r in rec if r['version'] == v and f(r)]) for g, f in
                  (('all', lambda r: True), ('low', lambda r: r['group'] < 20), ('high', lambda r: r['group'] >= 20))} for v in V}
R['step3']['toys_failed'] = {v: dict(Counter(d['fail_reason'] for n, d in toys.items() if n.endswith('@@' + v) and not d['accepted'])) for v in ['b', 'ctrl'] + V}
R['step3']['fit_changed'] = {v: sum(r['fit_b'] != r['fit_s'] for r in rec if r['version'] == v and not r['problem']) for v in V}
R['step3']['toys_spike'] = json.load(open(f'{run}/toys_spike.json'))


def rule_as_described(rows_):
    """bins with content > 5 x the mean of the code's neighbours; counted only"""
    return sum(int(c[i] > 5 * neighbours_mean(c, i)) for c in rows_ for i in np.where(c > 0)[0])


sig_hit = Counter()
for t in range(len(T['name'])):
    for v in V:
        c = T['b'][t] + T[f's_{v}'][t]; cen = (T['edges'][t][1:] + T['edges'][t][:-1]) / 2
        sig_hit[v] += any(c[i] > 5 * neighbours_mean(c, i) for i in np.where(abs(cen - T['centre'][t]) <= 20 * int(v[-1]))[0] if c[i] > 0)
R['step3']['described_rule_would_hit_signal'] = dict(sig_hit)
json.dump(R, open(f'{out}/numbers.json', 'w'), indent=1, default=str)

fig, axs = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True, gridspec_kw=dict(wspace=.06))
for ax, w in zip(axs, (1, 3)):
    for v, col, mk in ((f'Z3w{w}', BLUE, 'o'), (f'Z5w{w}', RED, 's')):
        g = [r for r in rec if r['version'] == v and np.isfinite(r['kept'])]
        for noisy in (False, True):
            h = [r for r in g if r['noisy'] == noisy]
            ax.scatter([r['events'] for r in h], [r['kept'] for r in h], s=24, marker=mk, facecolors='none' if noisy else col, edgecolors=col, lw=1,
                       label=None if noisy else f'Z = {v[1]}')
        ax.axhline(np.median([r['kept'] for r in g]), color=col, lw=1, ls='--')
    ax.axhline(0, color=INK, lw=.7); ax.axhline(1, color=INK, lw=.7, ls=':'); ax.set_xscale('log'); ax.set_ylim(-.1, 1.7)
    ax.set_title(f'signal sigma = {w} bin{"s" if w > 1 else ""} ({10 * w} GeV)', loc='left'); ax.set_xlabel('events in the histogram'); ax.legend(frameon=False, loc='upper right')
axs[0].set_ylabel('fraction of the bump kept by the smooth curve')
fig.text(.125, -.04, 'Dashed: medians. 0 = bump removed by the smoothing, 1 = bump fully kept. Open symbols (none) would be too noisy by the definition in README.md.', fontsize=8)
fig.savefig(f'{out}/kept_fraction.png', dpi=130, bbox_inches='tight')
print(json.dumps(R, indent=1, default=str))
