"""Z-check plots of 15 Dec 2026 remade with a LINEAR mass axis (event axis stays logarithmic). Read only.

Same input and same drawing as studies/realdata_zcheck_20261215/analyze_zcheck.py (branch feature/realdata-zcheck-20261215),
except: linear x axis, and the title says these are the no-cuts histograms (peak removal and Z cut off for this
check only; BumpNet prediction only, no smoothing). Input: predictions.npz of job 5804367
(/storage/agrp/berkom/realdata_zcheck_20261215/run_5804367/, SHA-256 e1ab358a...5911).

    python plot_zcheck_linear.py predictions.npz OUTDIR
"""
import math
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

P = np.load(sys.argv[1], allow_pickle=True)
OUT = sys.argv[2]
EXCL = 0.1
BLUE, ORANGE, INK, INK2 = '#257de0', '#f47230', '#191919', '#666666'
PLOTS = ['mass_m0m1_cat_0ex_2mx_0jx_0bx_width_10.0', 'mass_e0e1_cat_2ex_0mx_0jx_0bx_width_10.0',
         'mass_m0m1_cat_0ex_2mx_0jx_1bx_width_10.0', 'mass_m0m1_cat_0ex_2mx_1jx_0bx_width_10.0',
         'mass_e0e1_cat_2ex_0mx_1jx_0bx_width_10.0', 'mass_m0m1_cat_0ex_3mx_0jx_0bx_width_10.0']


def short(n):
    return n.replace('mass_', '').replace('_width_10.0', '').replace('_cat_', ' cat ')


idx = {str(n): k for k, n in enumerate(P['names'])}
for n in PLOTS:
    k = idx[n]
    e = np.asarray(P['edges'][k], float); c = 0.5 * (e[:-1] + e[1:])
    nb = len(c); s0 = int(math.floor(EXCL * nb))
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 6.8), sharex=True, gridspec_kw={'height_ratios': [3, 2], 'hspace': 0.06})
    for ax in (a1, a2):
        ax.axvspan(e[0], e[s0], color='#bbbbbb', alpha=0.35, lw=0)
        ax.axvline(91.2, color=INK2, ls=':', lw=1)
        ax.set_xlim(e[0], e[-1]); ax.grid(alpha=0.25, lw=0.5)   # linear mass axis
        for s in ('top', 'right'):
            ax.spines[s].set_visible(False)
    mc = np.asarray(P['mc'][k], float)
    a1.step(e, np.r_[mc, mc[-1]], where='post', color=ORANGE, lw=2, label='MC (summed SM, expected)')
    a1.errorbar(c, P['data'][k], yerr=P['data_err'][k], fmt='o', ms=3, color=BLUE, lw=1, label='data (CMS 2016 G+H)')
    a1.set_yscale('log'); a1.set_ylabel('events / 10 GeV', color=INK)
    a1.legend(frameon=False, fontsize=9, loc='upper right')
    a1.set_title(short(n) + '  (linear mass axis)\n'
                 'No-cuts histograms: peak removal and Z cut switched off for this check only;\n'
                 'BumpNet prediction only, no smoothing involved.\n'
                 'shaded: first 10% of bins (not used in the paper\'s scan); dotted: 91.2 GeV', fontsize=9.5, color=INK)
    a2.step(c, P['z_data'][k], where='mid', color=BLUE, lw=2, label='BumpNet on data')
    a2.step(c, P['z_mc'][k], where='mid', color=ORANGE, lw=2, label='BumpNet on MC')
    a2.axhline(5, color=INK2, ls='--', lw=1)
    a2.set_ylabel('predicted Z per bin', color=INK); a2.set_xlabel('mass (GeV)', color=INK)
    a2.legend(frameon=False, fontsize=9, loc='upper right')
    fn = f"{OUT}/zcheck_linear_{short(n).replace(' cat ', '_cat_')}.png"
    fig.savefig(fn, dpi=110, bbox_inches='tight'); plt.close(fig)
    print(fn, f'{e[0]:.0f}-{e[-1]:.0f} GeV, {nb} bins')
