"""Figure for the report: old against new Z for the bumps fixed in README section 3. Usage: plot_old_vs_new.py bumps.csv OUT.png"""
import csv, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
r = list(csv.DictReader(open(sys.argv[1])))
fig, axs = plt.subplots(1, 2, figsize=(10, 5.2), sharex=True, sharey=True)
for ax, g, c in zip(axs, ('trained', 'held out'), ('#2a78d6', '#eb6834')):
    b = [x for x in r if x['group'] == g]
    ax.plot([1.2, 4.3], [1.2, 4.3], color='#8a8a86', lw=1, zorder=1); ax.text(4.12, 4.22, 'no change', ha='right', color='#52514e', fontsize=9)
    ax.axhline(3, color='#c9c8c2', lw=1, ls='--', zorder=0); ax.axvline(3, color='#c9c8c2', lw=1, ls='--', zorder=0)
    ax.scatter([float(x['old_Z']) for x in b], [float(x['new_Z']) for x in b], s=36, color=c, edgecolor='white', lw=.8, zorder=2)
    med = sorted(float(x['change']) for x in b); n = len(med); m = (med[(n - 1) // 2] + med[n // 2]) / 2
    name = 'Shape used in training' if g == 'trained' else 'Shape held out'
    ax.set_title(f'{name}: {n} bumps, median change {m:+.2f}'.replace('-', '\u2212'), fontsize=11, loc='left')
    ax.set_xlabel('Z, old network (trained on simulation)'); ax.spines[['top', 'right']].set_visible(False)
axs[0].set_ylabel('Z, new network (trained on data)'); axs[0].set_xlim(1.9, 4.3); axs[0].set_ylim(1.2, 4.4)
fig.suptitle('CMS 2016 data: the same bumps seen by the two networks', x=.01, ha='left', fontsize=13)
fig.tight_layout(); fig.savefig(sys.argv[2], dpi=150)
