"""Per-epoch training and validation loss of a BumpNet training, from Lightning's CSVLogger file metrics.csv.

Columns used: epoch, train/loss_epoch (Lightning's epoch mean of the training loss), val/loss (Lightning's epoch
mean of the validation loss: the value ModelCheckpoint and EarlyStopping monitor in train.py), lr. val/avg_loss (BumpNet's
own unweighted mean of the per-batch losses) is reported in the json for reference only. Writes training_curve.png and training_curve.json to --out.
Usage: python plot_training_curve.py --csv .../BumpNet/version_0/metrics.csv --out DIR
"""
import argparse, csv, json, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser(); ap.add_argument('--csv', required=True); ap.add_argument('--out', required=True)
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
tr, va, lr, va2 = {}, {}, {}, {}
for row in csv.DictReader(open(a.csv)):
    e = int(row['epoch']) if row['epoch'] else None
    if e is None:
        continue
    if row.get('train/loss_epoch'):
        tr[e] = float(row['train/loss_epoch'])
    if row.get('val/loss'):
        va[e] = float(row['val/loss'])
    if row.get('val/avg_loss'):
        va2[e] = float(row['val/avg_loss'])
    if row.get('lr'):
        lr[e] = float(row['lr'])
best = min(va, key=va.get)
res = {'epochs_with_train_loss': len(tr), 'epochs_with_val_loss': len(va), 'last_epoch': max(va),
       'best_epoch': best, 'best_val_loss': va[best], 'train_loss_at_best': tr.get(best),
       'val_loss_first_epoch': va[min(va)], 'train_loss_first_epoch': tr[min(tr)],
       'val_loss_last_epoch': va[max(va)], 'train_loss_last_epoch': tr[max(tr)],
       'val_loss_at': {str(e): va[e] for e in (0, 9, 49, 99, 199, 299, 399, 499) if e in va},
       'train_loss_at': {str(e): tr[e] for e in (0, 9, 49, 99, 199, 299, 399, 499) if e in tr},
       'epochs_since_best_at_end': max(va) - best,
       'reference_val_avg_loss_best': {'epoch': min(va2, key=va2.get), 'value': min(va2.values())}}
json.dump(res, open(f'{a.out}/training_curve.json', 'w'), indent=1); print(json.dumps(res, indent=1))
fig, (ax, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True, gridspec_kw={'height_ratios': [3, 1], 'hspace': 0.05})
ax.plot(sorted(tr), [tr[e] for e in sorted(tr)], color='#257de0', lw=1.5, label='training loss (epoch mean)')
ax.plot(sorted(va), [va[e] for e in sorted(va)], color='#f47230', lw=1.5, label='validation loss (monitored by early stopping)')
ax.scatter([best], [va[best]], color='#191919', s=25, zorder=5, label=f'best validation loss {va[best]:.4f} (epoch {best})')
ax.set_yscale('log'); ax.set_ylabel("loss (BumpNet's Z loss)"); ax.legend(fontsize=8)
ax.set_title('Training of network 152430741 on 1.5 M CMS histograms (1 GPU)', fontsize=10)
ax2.plot(sorted(lr), [lr[e] for e in sorted(lr)], color='#666666', lw=1.2); ax2.set_ylabel('learning rate'); ax2.set_xlabel('epoch')
for x in (ax, ax2):
    for sp in ('top', 'right'):
        x.spines[sp].set_visible(False)
fig.tight_layout(); fig.savefig(f'{a.out}/training_curve.png', dpi=110)
