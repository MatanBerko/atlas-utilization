"""Figure 3 (replaces the one of the job, whose third line, BumpNet's saved background output, is not a usable background).
Usage: python draw_worst.py worst.npz all_outliers.csv OUT.png"""
import csv, sys
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
w = np.load(sys.argv[1]); R = [x for x in csv.DictReader(open(sys.argv[2])) if x['network'] == 'new'][:6]
BLUE, ORANGE, GREY, INK = '#2a78d6', '#eb6834', '#8a8a86', '#191919'
fig = plt.figure(figsize=(17, 17)); gs = fig.add_gridspec(2, 3, hspace=.24, wspace=.24, top=.915, bottom=.04, left=.06, right=.985)
fig.suptitle('The 6 worst outliers of the network trained on data: a signal where the background drops to about 1 event\nTop panel: whole histogram. The other three: its last 20 bins', x=.06, ha='left', fontsize=14)
for j, x in enumerate(R):
    assert int(w['index'][j]) == int(x['index']); d, b, s, z, q = (w[f'{k}{j}'] for k in ('data', 'b', 'sig', 'z', 'q')); n = len(b); u = np.arange(n)
    c = int(.2 * n); assert abs(z[c:].max() - float(x['true_Z'])) < 1e-3 and abs(q[c:].max() - float(x['bumpnet_Z'])) < 1e-3
    g = gs[j // 3, j % 3].subgridspec(4, 1, height_ratios=[1.3, 1.7, .9, 1.4], hspace=.28); A = [fig.add_subplot(g[i]) for i in range(4)]; l = slice(n - 20, n)
    for a, k in ((A[0], slice(0, n)), (A[1], l)):
        a.step(u[k], np.maximum(d[k], .3), where='mid', color=INK, lw=1.2, label='histogram (background + signal)'); a.step(u[k], b[k], where='mid', color=BLUE, lw=1.6, label='true background'); a.set_yscale('log'); a.set_ylabel('events')
    A[1].legend(fontsize=9, frameon=False, loc='lower left'); A[2].step(u[l], s[l] * w['mu'][j], where='mid', color=GREY, lw=1.6); A[2].set_ylabel('injected\nsignal'); A[2].set_ylim(bottom=0)
    A[3].plot(u[l], z[l], color=BLUE, lw=1.8, marker='o', ms=3, label='true Z'); A[3].plot(u[l], q[l], color=ORANGE, lw=1.8, ls='--', marker='o', ms=3, label='BumpNet Z'); A[3].axhline(0, color=GREY, lw=.6); A[3].legend(fontsize=9, frameon=False, loc='upper left'); A[3].set_ylabel('Z'); A[3].set_xlabel('bin number')
    kind = f"Combination: {x['host_form']} + {x['partner_form']}" if x['partner'] else f"Function: {x['host_form']}"
    A[0].set_title(f"{kind}\nZmax true {float(x['true_Z']):.1f}, BumpNet {float(x['bumpnet_Z']):.1f}; last two bins {b[-2]:.0f} → {b[-1]:.1f}", fontsize=10, loc='left')
    for a in A:
        a.spines[['top', 'right']].set_visible(False); a.xaxis.set_major_locator(MaxNLocator(6, integer=True))
fig.savefig(sys.argv[3], dpi=110)
