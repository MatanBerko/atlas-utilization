"""Loss curves of the two 1% trainings: 14 Dec script (GPU_TIMING_20261214.md) and the 14 Dec Snakemake workflow.
Says for each run whether early stopping ended it or the 500-epoch limit. Usage: python plot_loss_smk.py <14 Dec metrics.csv>
<Snakemake metrics.csv> <out.png> [num_epochs limit, default 500]"""
import csv, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

LIMIT = int(sys.argv[4]) if len(sys.argv) > 4 else 500


def read(path):
    tr, va = {}, {}
    for r in csv.DictReader(open(path)):
        e = int(r['epoch'])
        if r.get('train/loss_epoch'): tr[e] = float(r['train/loss_epoch'])
        if r.get('val/loss'): va[e] = float(r['val/loss'])
    return tr, va


BLUE, ORANGE, INK, INK2, GRID = '#257de0', '#f47230', '#191919', '#666666', '#e6e6e6'
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=130)
for path, lab, col in [(sys.argv[1], '14 Dec script', BLUE), (sys.argv[2], 'Snakemake', ORANGE)]:
    tr, va = read(path)
    best, n = min(va, key=va.get), max(va) + 1
    end = f'ran to the {LIMIT}-epoch limit' if n >= LIMIT else f'early stop after epoch {n}'
    ax.plot([e + 1 for e in sorted(va)], [va[e] for e in sorted(va)], color=col, lw=2,
            label=f'{lab}: validation loss (best {va[best]:.3f} at epoch {best + 1}; {end})')
    ax.plot([e + 1 for e in sorted(tr)], [tr[e] for e in sorted(tr)], color=col, lw=1, ls='--', alpha=0.7,
            label=f'{lab}: training loss')
    print(lab, 'best epoch', best + 1, round(va[best], 4), 'epochs', n)
ax.set_yscale('log')
ax.set_xlabel('epoch', color=INK2)
ax.set_ylabel('loss (MSE of Z per bin)', color=INK2)
ax.set_title('BumpNet, one network, 1% CMS sample: 14 Dec script vs Snakemake workflow', color=INK, fontsize=11, loc='left')
ax.grid(True, color=GRID, lw=0.8)
for s in ('top', 'right'): ax.spines[s].set_visible(False)
for s in ('left', 'bottom'): ax.spines[s].set_color(GRID)
ax.tick_params(colors=INK2)
ax.legend(frameon=False, labelcolor=INK, fontsize=8)
fig.tight_layout()
fig.savefig(sys.argv[3])
