"""29 Dec 2026: copy of the 14 Dec script; only change: option --excl (default 0.1 = 14 Dec behaviour). The category printed
as "MC" means "histogram shape, not a function": for the data-trained network these are smoothed DATA shapes.

Evaluate a trained BumpNet network from its predictions on test sets, with the measures of arXiv:2501.05603 sec. 3.1.

Input: test sets (BumpNet generate/merge format: true_z.npy, signal_shape.npy, wanted_z_and_mu.npy, names.npy) and the
network's predictions on them (predict.py: pred_z.npy, same order). Each test set is given as
    --set NAME:TEST_DIR:PRED_DIR:KIND:SHAPES[:PROVENANCE_NPZ]
  KIND   = sig (every histogram has an injected signal) or bkg (no signal)
  SHAPES = label of the background shapes, e.g. train or heldout (results are split by it)
  PROVENANCE_NPZ (optional) = <run>/provenance/<set>.npz written by provenance_and_prune.py; gives each histogram's
           source shape and combination partner. Without it, the category comes from the name (CMS MC names start
           with "mass_", everything else is an analytic function) and no histogram counts as a combination.
Measures (bins of the first 10% of each histogram are excluded: bins [floor(0.1 n), n) are used, as in the paper):
  - Delta Zmax = predicted max Z - true max Z (true Z = Z_LR of the pseudo-data against the true background), signal
    sets: mean, median, std, 68% width (half of the 16-84% interval), 16/84% and 2.5/97.5% points;
  - signal position: bin of the predicted max Z minus the injected signal's bin (argmax of signal_shape), signal sets,
    for signals injected outside the excluded first 10%: median, 68% half-width, fraction within 0 / +-1 / +-2 bins;
    also relative to the bin of the true max Z;
  - false-alarm rate: no-signal histograms with predicted max Z > 5 (and, for reference, true max Z > 5);
  - ROC curve and AUC from the predicted max Z, signal set vs no-signal set of the same SHAPES (and per category);
    also, for reference, from the true max Z (what a perfect Z_LR estimate would give).
  All of it split by SHAPES (train / heldout) and by background category: MC, function, combination (any partner).
Outputs: <out>/evaluation.json, <out>/evaluation.txt (readable table), <out>/roc.png.
Usage: python evaluate_bumpnet.py --set ... --set ... --out DIR [--label "INDICATIVE ONLY ..."]
"""
import argparse, json, os
import numpy as np
from scipy.stats import rankdata

ap = argparse.ArgumentParser()
ap.add_argument('--set', action='append', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--label', default='')
ap.add_argument('--threshold', type=float, default=5.0)
ap.add_argument('--excl', type=float, default=0.1)
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
EXCL = a.excl


def load_set(spec):
    parts = spec.split(':')
    name, tdir, pdir, kind, shapes = parts[:5]
    prov = parts[5] if len(parts) > 5 else None
    tz = np.load(f'{tdir}/true_z.npy', allow_pickle=True)
    pz = np.load(f'{pdir}/pred_z.npy', allow_pickle=True)
    names = np.load(f'{tdir}/names.npy', allow_pickle=True).reshape(-1)
    sig = np.load(f'{tdir}/signal_shape.npy', allow_pickle=True)
    wzm = np.load(f'{tdir}/wanted_z_and_mu.npy', allow_pickle=True)
    n = len(tz)
    assert len(pz) == n == len(names), (name, len(pz), n, len(names))
    rows = {k: np.empty(n) for k in ['t_max', 'p_max', 't_arg', 'p_arg', 'inj', 'start', 'nb']}
    for i in range(n):
        t = np.asarray(tz[i], float).ravel(); p = np.asarray(pz[i], float).ravel()
        assert len(t) == len(p), f'{name}: histogram {i} has {len(t)} true and {len(p)} predicted bins'
        s0 = int(EXCL * len(t))
        rows['t_max'][i], rows['p_max'][i] = t[s0:].max(), p[s0:].max()
        rows['t_arg'][i], rows['p_arg'][i] = s0 + t[s0:].argmax(), s0 + p[s0:].argmax()
        rows['inj'][i] = np.argmax(np.asarray(sig[i], float).ravel())
        rows['start'][i], rows['nb'][i] = s0, len(t)
    mu = np.array([float(np.ravel(x)[1]) for x in wzm])
    if prov:
        pv = np.load(prov, allow_pickle=True); table = [str(x) for x in pv['name_table']]
        assert len(pv['host_idx']) == n, f'{name}: provenance has {len(pv["host_idx"])} entries, set has {n}'
        host = [table[i] for i in pv['host_idx']]; comb = pv['partner_idx'] >= 0
    else:
        host = [str(x) for x in names]; comb = np.zeros(n, bool)
    cat = np.array(['combination' if c else ('MC' if h.startswith('mass_') else 'function') for h, c in zip(host, comb)])
    if kind == 'sig':
        assert (mu > 0).all(), f'{name}: KIND sig but {(mu <= 0).sum()} histograms without signal'
    else:
        assert (mu == 0).all(), f'{name}: KIND bkg but {(mu > 0).sum()} histograms with signal'
    return {'name': name, 'kind': kind, 'shapes': shapes, 'n': n, 'cat': cat, 'provenance': bool(prov), **rows}


def pct(x, q):
    return float(np.percentile(x, q)) if len(x) else float('nan')


def signal_measures(s, m):
    d = s['p_max'][m] - s['t_max'][m]
    out = {'n': int(m.sum())}
    if not m.sum():
        return out
    out['delta_zmax'] = {'mean': float(d.mean()), 'median': float(np.median(d)), 'std': float(d.std()),
                         'width68_half': (pct(d, 84) - pct(d, 16)) / 2, 'p16_p84': [pct(d, 16), pct(d, 84)],
                         'p2.5_p97.5': [pct(d, 2.5), pct(d, 97.5)]}
    out['true_max_z_median'], out['pred_max_z_median'] = float(np.median(s['t_max'][m])), float(np.median(s['p_max'][m]))
    ok = m & (s['inj'] >= s['start'])
    dp = s['p_arg'][ok] - s['inj'][ok]; dt = s['p_arg'][ok] - s['t_arg'][ok]
    out['position'] = {'n_used (signal outside the excluded first 10%)': int(ok.sum()),
                       'pred_minus_injected_bins': {'median': pct(dp, 50), 'width68_half': (pct(dp, 84) - pct(dp, 16)) / 2,
                                                    'frac_exact': float((dp == 0).mean()) if len(dp) else None,
                                                    'frac_within_1': float((abs(dp) <= 1).mean()) if len(dp) else None,
                                                    'frac_within_2': float((abs(dp) <= 2).mean()) if len(dp) else None},
                       'pred_minus_true_maxz_bin': {'median': pct(dt, 50), 'width68_half': (pct(dt, 84) - pct(dt, 16)) / 2,
                                                    'frac_within_1': float((abs(dt) <= 1).mean()) if len(dt) else None}}
    return out


def bkg_measures(b, m):
    out = {'n': int(m.sum())}
    if m.sum():
        out['false_alarm_rate_pred_maxz_gt'] = float((b['p_max'][m] > a.threshold).mean())
        out['n_false_alarms'] = int((b['p_max'][m] > a.threshold).sum())
        out['true_maxz_gt_rate'] = float((b['t_max'][m] > a.threshold).mean())
        out['pred_max_z_median'], out['true_max_z_median'] = float(np.median(b['p_max'][m])), float(np.median(b['t_max'][m]))
    return out


def roc(pos, neg):
    """ROC from scores: positives = signal histograms, negatives = no-signal. AUC = P(score_pos > score_neg) + 0.5 P(=)."""
    if not len(pos) or not len(neg):
        return None
    allv = np.concatenate([pos, neg])
    ranks = rankdata(allv, method='average')                     # ties get their average rank (Mann-Whitney U)
    auc = (ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))
    thr = np.unique(np.quantile(allv, np.linspace(0, 1, 201)))[::-1]
    tpr = [(pos >= t).mean() for t in thr]; fpr = [(neg >= t).mean() for t in thr]
    return {'auc': float(auc), 'n_sig': int(len(pos)), 'n_bkg': int(len(neg)),
            'curve': {'threshold': thr.tolist(), 'tpr': tpr, 'fpr': fpr}}


sets = [load_set(s) for s in a.set]
res = {'label': a.label, 'first_bins_excluded': f'first {EXCL:.0%} of bins: bins [floor({EXCL:g} n), n) used',
       'false_alarm_threshold': a.threshold, 'sets': {}, 'roc': {}}
lines = [a.label, '']
for s in sets:
    cats = ['all'] + sorted(set(s['cat']))
    r = {'kind': s['kind'], 'shapes': s['shapes'], 'n': s['n'], 'category_from_provenance': s['provenance'],
         'category_counts': {c: int((s['cat'] == c).sum()) for c in sorted(set(s['cat']))}}
    for c in cats:
        m = np.ones(s['n'], bool) if c == 'all' else s['cat'] == c
        r[c] = signal_measures(s, m) if s['kind'] == 'sig' else bkg_measures(s, m)
    res['sets'][s['name']] = r
    lines.append(f"== {s['name']} ({'with signal' if s['kind'] == 'sig' else 'no signal'}, {s['shapes']} shapes, n = {s['n']:,})")
    for c in cats:
        x = r[c]
        if s['kind'] == 'sig' and 'delta_zmax' in x:
            dz, po = x['delta_zmax'], x['position']['pred_minus_injected_bins']
            lines.append(f"   {c:<12} n={x['n']:>8,}  dZmax mean {dz['mean']:+.3f} median {dz['median']:+.3f} 68%-width {dz['width68_half']:.3f} "
                         f"std {dz['std']:.3f} | position: median {po['median']:+.1f} bins, 68% {po['width68_half']:.1f}, within +-1 bin {po['frac_within_1']:.1%}")
        elif s['kind'] == 'bkg' and 'false_alarm_rate_pred_maxz_gt' in x:
            lines.append(f"   {c:<12} n={x['n']:>8,}  false alarms (pred max Z > {a.threshold:g}): {x['false_alarm_rate_pred_maxz_gt']:.4%} "
                         f"({x['n_false_alarms']}); true max Z > {a.threshold:g}: {x['true_maxz_gt_rate']:.4%}")
for shapes in sorted({s['shapes'] for s in sets}):
    sg = [s for s in sets if s['shapes'] == shapes and s['kind'] == 'sig']
    bg = [s for s in sets if s['shapes'] == shapes and s['kind'] == 'bkg']
    if not sg or not bg:
        continue
    sg, bg = sg[0], bg[0]
    for c in ['all'] + sorted(set(sg['cat']) & set(bg['cat'])):
        ms = np.ones(sg['n'], bool) if c == 'all' else sg['cat'] == c
        mb = np.ones(bg['n'], bool) if c == 'all' else bg['cat'] == c
        r_p, r_t = roc(sg['p_max'][ms], bg['p_max'][mb]), roc(sg['t_max'][ms], bg['t_max'][mb])
        res['roc'][f'{shapes}/{c}'] = {'from_predicted_maxz': r_p, 'from_true_maxz_reference': r_t}
        lines.append(f"ROC {shapes:<8}/{c:<12}: AUC from predicted max Z {r_p['auc']:.4f} (true max Z, reference: {r_t['auc']:.4f}); "
                     f"{r_p['n_sig']:,} signal vs {r_p['n_bkg']:,} no-signal histograms")
json.dump(res, open(f'{a.out}/evaluation.json', 'w'), indent=1)
open(f'{a.out}/evaluation.txt', 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
try:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6, 5))
    for k, v in res['roc'].items():
        if k.endswith('/all'):
            ax.plot(v['from_predicted_maxz']['curve']['fpr'], v['from_predicted_maxz']['curve']['tpr'],
                    label=f"{k.split('/')[0]} shapes, predicted max Z (AUC {v['from_predicted_maxz']['auc']:.3f})")
            ax.plot(v['from_true_maxz_reference']['curve']['fpr'], v['from_true_maxz_reference']['curve']['tpr'], ls='--',
                    label=f"{k.split('/')[0]} shapes, true max Z (AUC {v['from_true_maxz_reference']['auc']:.3f})")
    ax.plot([0, 1], [0, 1], color='grey', lw=0.5)
    ax.set_xlabel('false positive rate (no-signal histograms above threshold)'); ax.set_ylabel('true positive rate (signal histograms)')
    ax.set_title(a.label[:70], fontsize=8); ax.legend(fontsize=7); fig.tight_layout(); fig.savefig(f'{a.out}/roc.png', dpi=120)
except Exception as e:
    print('ROC plot not written:', e)
