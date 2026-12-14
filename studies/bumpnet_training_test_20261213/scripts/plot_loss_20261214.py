"""Loss curve of the 14 Dec GPU test (one network, 13 Dec 1% CMS sample) from BumpNet's metrics.csv.
Usage: python plot_loss_20261214.py metrics.csv out.png"""
import csv, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

rows = list(csv.DictReader(open(sys.argv[1])))
tr, va = {}, {}
for r in rows:
    e = int(r['epoch'])
    if r.get('train/loss_epoch'):
        tr[e] = float(r['train/loss_epoch'])
    if r.get('val/loss'):
        va[e] = float(r['val/loss'])
best = min(va, key=va.get)

BLUE, ORANGE, INK, INK2, GRID = '#257de0', '#f47230', '#191919', '#666666', '#e6e6e6'
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=130)
ax.plot(sorted(tr), [tr[e] for e in sorted(tr)], color=BLUE, lw=2, label='training loss')
ax.plot(sorted(va), [va[e] for e in sorted(va)], color=ORANGE, lw=2, label='validation loss')
ax.scatter([best], [va[best]], s=40, color=ORANGE, edgecolor='white', linewidth=2, zorder=3)
ax.annotate(f'best: epoch {best + 1}, val. loss {va[best]:.3f}', (best, va[best]), xytext=(-10, 28),
            textcoords='offset points', ha='right', color=INK, fontsize=9,
            arrowprops=dict(arrowstyle='-', color=INK2, lw=0.8))
last = max(va)
ax.text(last, va[last] * 1.08, f'early stop after epoch {last + 1}', ha='right', color=INK2, fontsize=9)
ax.set_yscale('log')
ax.set_xlabel('epoch', color=INK2)
ax.set_ylabel('loss (MSE of Z per bin)', color=INK2)
ax.set_title('BumpNet, one network, 1% CMS sample (14,840 histograms), 14 Dec 2026', color=INK, fontsize=11, loc='left')
ax.grid(True, color=GRID, lw=0.8)
for s in ('top', 'right'):
    ax.spines[s].set_visible(False)
for s in ('left', 'bottom'):
    ax.spines[s].set_color(GRID)
ax.tick_params(colors=INK2)
ax.legend(frameon=False, labelcolor=INK)
fig.tight_layout()
fig.savefig(sys.argv[2])
print('best epoch', best + 1, va[best], 'last', last + 1)
