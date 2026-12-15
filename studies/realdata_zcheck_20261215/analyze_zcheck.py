"""Tables and plots for the real-data Z check (15 Dec 2026), from predict_real.py's predictions.npz. Read only.

Definitions (as in the paper, arXiv:2501.05603 §3.1, and our evaluate_bumpnet.py):
  - first 10% excluded = bins [0, floor(0.1 n)) of each histogram's window; the scan uses bins [floor(0.1 n), n);
  - Z bin = the bin containing 91 GeV (90-100 GeV with 10 GeV bins);
  - 'Z-containing' = the mass combination (objects before '_cat_') has >= 2 electrons or >= 2 muons;
  - flag = predicted max Z > 5 with the first 10% excluded.
MC is compared in the SAME bins as the data (predict_real.py's 'same window').

    python analyze_zcheck.py predictions.npz bumpnet_loader.json OUTDIR
"""
import csv
import json
import math
import re
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

P = np.load(sys.argv[1], allow_pickle=True)
loader = json.load(open(sys.argv[2]))['files']
mc_pass_loadercheck = set(loader['nocuts_firstpositive_mc']['passing_names'])   # MC=True (spike fix), 15 Dec check
OUT = sys.argv[3]
ZM, THR, EXCL = 91.0, 5.0, 0.1
BLUE, ORANGE, INK, INK2 = '#257de0', '#f47230', '#191919', '#666666'


def objs(n):
    return re.findall(r'[emjb]\d', n.split('_cat_')[0][len('mass_'):])


def sf(n):
    o = objs(n)
    return sum(x[0] == 'e' for x in o) >= 2 or sum(x[0] == 'm' for x in o) >= 2


def short(n):
    return n.replace('mass_', '').replace('_width_10.0', '').replace('_cat_', ' cat ')


def rmax(z, s0):
    i = s0 + int(np.argmax(z[s0:]))
    return float(z[i]), i


rows = []
for k, n in enumerate(P['names']):
    e, zd, zm = P['edges'][k], np.asarray(P['z_data'][k], float), np.asarray(P['z_mc'][k], float)
    nb = len(zd); s0 = int(math.floor(EXCL * nb)); c = 0.5 * (e[:-1] + e[1:])
    iz = int(np.searchsorted(e, ZM, side='right') - 1)
    zin = 0 <= iz < nb
    r = {'name': str(n), 'short': short(str(n)), 'sf_pair': sf(str(n)), 'start_gev': float(e[0]), 'end_gev': float(e[-1]),
         'n_bins': nb, 'n_excluded': s0, 'excluded_up_to_gev': float(e[s0]),
         'z_bin_in_window': zin, 'z_bin_index': iz if zin else None, 'z_bin_in_first10pct': bool(zin and iz < s0),
         'mc_pass_own_raw_cuts_asgiven': bool(P['mc_own_pass'][k]), 'mc_pass_loadercheck_15dec': str(n) in mc_pass_loadercheck,
         'data_sum': float(np.sum(P['data'][k])), 'mc_sum': float(np.sum(P['mc'][k]))}
    for lab, z in (('data', zd), ('mc', zm)):
        r[f'{lab}_z_at_zbin'] = float(z[iz]) if zin else None
        v, i = rmax(z, 0); r[f'{lab}_maxz_all'] = v; r[f'{lab}_pos_all_gev'] = float(c[i]); r[f'{lab}_pos_all_idx'] = i
        v, i = rmax(z, s0); r[f'{lab}_maxz_excl'] = v; r[f'{lab}_pos_excl_gev'] = float(c[i]); r[f'{lab}_pos_excl_idx'] = i
        r[f'{lab}_pos_excl_rel'] = i / nb
    r['mc_z_at_data_excl_pos'] = float(zm[r['data_pos_excl_idx']])
    r['data_z_at_mc_excl_pos'] = float(zd[r['mc_pos_excl_idx']])
    rows.append(r)

json.dump({'n': len(rows), 'rows': rows}, open(f'{OUT}/zcheck_results.json', 'w'), indent=1)
with open(f'{OUT}/zcheck_results.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def fmt(x, d=2):
    return '–' if x is None else f'{x:.{d}f}'


def gev(x):
    return f'{x:.0f}'


L = []
zr = [r for r in rows if r['sf_pair']]
L.append(f'## (a) Z-containing histograms: {len(zr)} of {len(rows)}\n')
L.append('| histogram | MC passes cuts | window (GeV), bins | first 10% = bins below (GeV) | Z bin in first 10%? | '
         'Z at 90-100: data / MC | max Z all bins: data @GeV / MC @GeV | max Z, first 10% excl.: data @GeV / MC @GeV |')
L.append('|---|---|---|---|---|---|---|---|')
for r in sorted(zr, key=lambda r: (not r['mc_pass_loadercheck_15dec'], r['name'])):
    L.append(f"| {r['short']} | {'yes' if r['mc_pass_loadercheck_15dec'] else 'no'} | {gev(r['start_gev'])}-{gev(r['end_gev'])}, {r['n_bins']} | "
             f"{gev(r['excluded_up_to_gev'])} ({r['n_excluded']} bins) | "
             f"{'not in window' if not r['z_bin_in_window'] else ('**yes**' if r['z_bin_in_first10pct'] else 'no')} | "
             f"{fmt(r['data_z_at_zbin'])} / {fmt(r['mc_z_at_zbin'])} | "
             f"{fmt(r['data_maxz_all'])} @{gev(r['data_pos_all_gev'])} / {fmt(r['mc_maxz_all'])} @{gev(r['mc_pos_all_gev'])} | "
             f"{fmt(r['data_maxz_excl'])} @{gev(r['data_pos_excl_gev'])} / {fmt(r['mc_maxz_excl'])} @{gev(r['mc_pos_excl_gev'])} |")
oth = [r for r in rows if not r['sf_pair']]
fl = sorted([r for r in oth if r['data_maxz_excl'] > THR], key=lambda r: -r['data_maxz_excl'])
L.append(f"\n## (c) NOT A SEARCH RESULT: other histograms with data max Z > 5 (first 10% excluded): {len(fl)} of {len(oth)}\n")
L.append('| histogram | window (GeV) | flag position (GeV) | relative position | data Z | MC Z at the same bin | MC max Z (excl.) @GeV |')
L.append('|---|---|---|---|---|---|---|')
for r in fl:
    L.append(f"| {r['short']} | {gev(r['start_gev'])}-{gev(r['end_gev'])} | {gev(r['data_pos_excl_gev'])} | {r['data_pos_excl_rel']:.2f} | "
             f"{fmt(r['data_maxz_excl'])} | {fmt(r['mc_z_at_data_excl_pos'])} | {fmt(r['mc_maxz_excl'])} @{gev(r['mc_pos_excl_gev'])} |")
summ = {
    'n_hist': len(rows), 'n_sf': len(zr), 'n_other': len(oth),
    'data_flag_all': sum(r['data_maxz_excl'] > THR for r in rows), 'mc_flag_all': sum(r['mc_maxz_excl'] > THR for r in rows),
    'data_flag_other': len(fl), 'mc_flag_other': sum(r['mc_maxz_excl'] > THR for r in oth),
    'data_flag_other_rel_lt_0.2': sum(r['data_pos_excl_rel'] < 0.2 for r in fl),
    'data_flag_other_mc_also_gt5_same_bin': sum(r['mc_z_at_data_excl_pos'] > THR for r in fl),
    'data_flag_sf': sum(r['data_maxz_excl'] > THR for r in zr), 'mc_flag_sf': sum(r['mc_maxz_excl'] > THR for r in zr),
    'zbin_in_first10_sf': sum(r['z_bin_in_first10pct'] for r in zr), 'zbin_in_window_sf': sum(r['z_bin_in_window'] for r in zr),
    'data_zbin_gt5_sf': sum((r['data_z_at_zbin'] or 0) > THR for r in zr), 'mc_zbin_gt5_sf': sum((r['mc_z_at_zbin'] or 0) > THR for r in zr),
    'data_maxall_at_zbin_sf': sum(r['z_bin_in_window'] and r['data_pos_all_idx'] == r['z_bin_index'] for r in zr),
    'mc_maxall_at_zbin_sf': sum(r['z_bin_in_window'] and r['mc_pos_all_idx'] == r['z_bin_index'] for r in zr),
}
L.append('\n## Summary counts\n\n```\n' + json.dumps(summ, indent=1) + '\n```')
open(f'{OUT}/zcheck_tables.md', 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))

# ---- plots
PLOTS = ['mass_m0m1_cat_0ex_2mx_0jx_0bx_width_10.0', 'mass_e0e1_cat_2ex_0mx_0jx_0bx_width_10.0',
         'mass_m0m1_cat_0ex_2mx_0jx_1bx_width_10.0', 'mass_m0m1_cat_0ex_2mx_1jx_0bx_width_10.0',
         'mass_e0e1_cat_2ex_0mx_1jx_0bx_width_10.0', 'mass_m0m1_cat_0ex_3mx_0jx_0bx_width_10.0']
idx = {str(n): k for k, n in enumerate(P['names'])}
for n in PLOTS:
    k = idx[n]; r = rows[k]
    e = P['edges'][k]; c = 0.5 * (e[:-1] + e[1:])
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 6.4), sharex=True, gridspec_kw={'height_ratios': [3, 2], 'hspace': 0.06})
    for ax in (a1, a2):
        ax.axvspan(e[0], e[r['n_excluded']], color='#bbbbbb', alpha=0.35, lw=0)
        ax.axvline(91.2, color=INK2, ls=':', lw=1)
        ax.set_xscale('log'); ax.grid(alpha=0.25, lw=0.5)
        for s in ('top', 'right'):
            ax.spines[s].set_visible(False)
    mc = np.asarray(P['mc'][k], float)
    a1.step(e, np.r_[mc, mc[-1]], where='post', color=ORANGE, lw=2, label='MC (summed SM, expected)')
    a1.errorbar(c, P['data'][k], yerr=P['data_err'][k], fmt='o', ms=3, color=BLUE, lw=1, label='data (CMS 2016 G+H)')
    a1.set_yscale('log'); a1.set_ylabel('events / 10 GeV', color=INK)
    a1.legend(frameon=False, fontsize=9, loc='upper right')
    a1.set_title(short(n) + '\nshaded: first 10% of bins (not used in the paper\'s scan); dotted: 91.2 GeV', fontsize=10, color=INK)
    a2.step(c, P['z_data'][k], where='mid', color=BLUE, lw=2, label='BumpNet on data')
    a2.step(c, P['z_mc'][k], where='mid', color=ORANGE, lw=2, label='BumpNet on MC')
    a2.axhline(5, color=INK2, ls='--', lw=1)
    a2.set_ylabel('predicted Z per bin', color=INK); a2.set_xlabel('mass (GeV)', color=INK)
    a2.legend(frameon=False, fontsize=9, loc='upper right')
    fig.savefig(f"{OUT}/zcheck_{short(n).replace(' cat ', '_cat_')}.png", dpi=110, bbox_inches='tight'); plt.close(fig)
print(json.dumps(summ, indent=1))
