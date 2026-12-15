"""Diagnosis of the B-only false alarms of the LQ injection test (reads the job outputs, writes one JSON + one PNG).

For every B-only pseudo-experiment set (one histogram, one sample/strength window):
  alarm rate (predicted max Z > 5), the share of its alarms at its most frequent position ("fixed" alarm = a feature
  of the expected background, not of the Poisson fluctuation), relative position of the alarms in the histogram,
  and properties of the expected background: bins <= 0, and the largest bin-to-bin "spike" ratio b_i / median(b_{i+-3}).
Also: BumpNet's own Z_LR on the top-10 B-only pseudo-experiments (true background known) above 5.
"""
import argparse
import json

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

import lq_common as C  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--build', required=True)
ap.add_argument('--pred', required=True)
ap.add_argument('--zlr', required=True)
ap.add_argument('--out', required=True)
a = ap.parse_args()
d = np.load(f'{a.build}/inputs.npz', allow_pickle=True)
ix = np.load(f'{a.build}/pe_index.npz')
pz = np.load(f'{a.pred}/pred_z.npy', allow_pickle=True)
zl = np.load(f'{a.zlr}/zlr.npz')
row, kind = ix['row'], ix['kind']
pm = np.empty(len(pz))
pp = np.empty(len(pz), int)
for k in range(len(pz)):
    pm[k], pp[k] = C.max_in_used(np.asarray(pz[k], float).ravel())

per = []
groups = {}
for k in np.nonzero(kind == 1)[0]:
    groups.setdefault(int(row[k]), []).append(k)
for r in range(len(d['b'])):
    ks = np.array(groups[r])
    b = d['b'][r]
    n = len(b)
    al = pm[ks] > 5
    pos = pp[ks][al]
    mode_share = float(np.bincount(pos).max() / len(pos)) if len(pos) else np.nan
    med3 = np.array([np.median(np.clip(np.r_[b[max(0, i - 3):i], b[i + 1:i + 4]], 0, None)) for i in range(n)])
    spike = np.where(med3 > 0, np.clip(b, 0, None) / np.where(med3 > 0, med3, 1), np.where(b > 0, np.inf, 0))
    e0 = C.first_used(n)
    per.append({'row': r, 'sample': int(d['sample'][r]), 'strength': int(d['strength'][r]), 'name': str(d['name'][r]),
                'alarm_rate': float(al.mean()), 'mode_share': mode_share,
                'rel_pos_median': float(np.median(pos / n)) if len(pos) else np.nan,
                'n_b_nonpos': int((b <= 0).sum()), 'max_spike_used': float(np.max(spike[e0:])),
                'min_b_used': float(b[e0:].min()), 'n_bins': n})

# one entry per histogram name (nominal strength of the M500 sample: the B-only background is the same for all; the
# window differs slightly between samples)
nom = [p for p in per if p['strength'] == 0]
rates = np.array([p['alarm_rate'] for p in nom])
out = {'label': 'VERIFIED BY RUNNING', 'n_sets': len(nom),
       'mean_alarm_rate_per_histogram': float(rates.mean()),
       'share_of_histograms_with_alarm_rate_gt_50pct': float((rates > 0.5).mean()),
       'share_of_histograms_with_alarm_rate_lt_5pct': float((rates < 0.05).mean())}
fixed = [p for p in nom if p['alarm_rate'] > 0.2]
out['of_histograms_with_rate_gt_20pct'] = {
    'n': len(fixed),
    'median_mode_share': float(np.nanmedian([p['mode_share'] for p in fixed])),
    'share_mode_share_gt_50pct': float(np.mean([p['mode_share'] > 0.5 for p in fixed])),
    'median_rel_pos': float(np.nanmedian([p['rel_pos_median'] for p in fixed])),
    'share_with_b_nonpos_bins': float(np.mean([p['n_b_nonpos'] > 0 for p in fixed])),
    'median_max_spike': float(np.median([p['max_spike_used'] for p in fixed]))}
clean = [p for p in nom if p['alarm_rate'] < 0.05]
out['of_histograms_with_rate_lt_5pct'] = {
    'n': len(clean),
    'share_with_b_nonpos_bins': float(np.mean([p['n_b_nonpos'] > 0 for p in clean])) if clean else None,
    'median_max_spike': float(np.median([p['max_spike_used'] for p in clean])) if clean else None}
# correlation: alarm rate vs background irregularity
nb = np.array([p['n_b_nonpos'] for p in nom])
sp = np.array([p['max_spike_used'] for p in nom])
for lab, m in (('no_b_nonpos_and_spike_lt_3', (nb == 0) & (sp < 3)), ('b_nonpos_or_spike_ge_3', ~((nb == 0) & (sp < 3)))):
    out[f'alarm_rate_{lab}'] = {'n_sets': int(m.sum()), 'mean_alarm_rate': float(rates[m].mean()) if m.any() else None}
# Z_LR on top-10 B-only pseudo-experiments
sel = zl['pe_sel']
bo = kind[sel] == 1
out['top10_bonly_ZLR_gt5_rate'] = float((zl['pe_max'][bo] > 5).mean())
out['top10_bonly_pred_gt5_rate'] = float((pm[sel][bo] > 5).mean())
json.dump({'summary': out, 'per_set': per}, open(f'{a.out}/bonly_diagnosis.json', 'w'), indent=1, default=float)
print(json.dumps(out, indent=1))

fig, ax = plt.subplots(1, 2, figsize=(11, 4))
ax[0].hist(rates, bins=20, range=(0, 1))
ax[0].set_xlabel('B-only false-alarm rate per histogram (pred. max Z > 5)')
ax[0].set_ylabel('histogram windows (all 7 samples, nominal)')
ax[1].scatter(np.clip(sp, 0, 50), rates, s=6, c=(nb > 0), cmap='coolwarm')
ax[1].set_xscale('symlog', linthresh=1)
ax[1].set_xlabel('largest spike in expected background, b_i / median(b_i±3) (clipped at 50)')
ax[1].set_ylabel('false-alarm rate')
ax[1].set_title('red: window has bins with expected b <= 0', fontsize=9)
fig.tight_layout()
fig.savefig(f'{a.out}/figures/bonly_diagnosis.png', dpi=80)
