"""Summarise the BumpNet smoothing of the CMS summed MC and draw example fits (our script; reads only).
Usage: python summarize_smoothing.py <smoothed_dir> <out_dir> [name ...]   (names: histograms to draw)"""
import sys, os, collections
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

sdir, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
L = lambda d, f: np.load(f'{d}/{f}.npy', allow_pickle=True)
flat = lambda arr: [str(n[0]) if isinstance(n, (list, np.ndarray)) else str(n) for n in arr]
acc = {k: L(sdir, k) for k in ['names', 'bin_content', 'bin_edges', 'bin_errors', 'background', 'true_z', 'fit']}
rej = {k: L(f'{sdir}/rejected', k) for k in ['names', 'bin_content', 'bin_edges', 'bin_errors', 'background', 'fit', 'fail_reason']}
an, rn = flat(acc['names']), flat(rej['names'])
print(f'accepted {len(an)}  rejected {len(rn)}  total {len(an) + len(rn)}')
print('fit types (accepted):', dict(collections.Counter(map(str, acc['fit']))))
print('rejection reasons:', dict(collections.Counter(map(str, rej['fail_reason']))))
nb = np.array([len(b) for b in acc['background']])
print(f'accepted: bins per histogram min/median/max {nb.min()}/{int(np.median(nb))}/{nb.max()}')
lo = np.array([e[0] for e in acc['bin_edges']]); hi = np.array([e[-1] for e in acc['bin_edges']])
print(f'accepted: mass range start {lo.min():.0f}-{lo.max():.0f} GeV, end {hi.min():.0f}-{hi.max():.0f} GeV')
neg = sum(int((np.asarray(c, float) < 0).any()) for c in acc['bin_content'])
print(f'accepted histograms that still contain a negative bin inside the kept range: {neg}')
# goodness of fit: Z_LR between raw MC and smooth curve; for a good fit ~ N(0,1)
zs = [np.asarray(z, float) for z in acc['true_z']]
rms = np.array([np.sqrt(np.mean(z[np.isfinite(z)] ** 2)) for z in zs])
zmax = np.array([np.nanmax(np.abs(z)) for z in zs])
print(f'RMS of Z_LR per accepted histogram: median {np.median(rms):.2f}, 90% {np.percentile(rms, 90):.2f}, max {rms.max():.2f}')
print(f'|Z_LR| max per histogram: median {np.median(zmax):.2f}; histograms with |Z|max>4: {(zmax > 4).sum()}, >5: {(zmax > 5).sum()}')
for i in np.argsort(rms)[::-1][:8]:
    print(f'   worst rms {rms[i]:.2f}  zmax {zmax[i]:.1f}  fit {acc["fit"][i]}  {an[i]}')
with open(f'{out}/accepted_names.txt', 'w') as f: f.write('\n'.join(an) + '\n')
with open(f'{out}/rejected_names_reasons.txt', 'w') as f:
    f.write('\n'.join(f'{n}\t{r}' for n, r in zip(rn, rej['fail_reason'])) + '\n')

def draw(name):
    if name in an: d, i, status = acc, an.index(name), 'accepted'
    else: d, i, status = rej, rn.index(name), f'rejected: {rej["fail_reason"][rn.index(name)]}'
    e = np.asarray(d['bin_edges'][i], float); c = np.asarray(d['bin_content'][i], float)
    x = 0.5 * (e[1:] + e[:-1]); bg = d['background'][i]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7, 6), sharex=True, gridspec_kw={'height_ratios': [3, 1]})
    a1.errorbar(x, c, yerr=np.asarray(d['bin_errors'][i], float), fmt='.', ms=3, color='k', label='CMS summed MC (raw, MC stat. error)')
    if bg is not None and len(np.atleast_1d(bg)) == len(c):
        bg = np.asarray(bg, float); a1.plot(x, bg, color='C1', lw=2, label=f'smoothed ({d["fit"][i]})')
        if status == 'accepted':
            a2.bar(x, np.asarray(acc['true_z'][i], float), width=e[1] - e[0], color='C0')
    a1.set_yscale('log'); a1.legend(); a1.set_ylabel('events / 10 GeV')
    a1.set_title(f'{name}\n{status}', fontsize=9)
    a2.set_ylabel(r'$Z_{LR}$'); a2.set_xlabel('mass [GeV]'); a2.axhline(0, color='grey', lw=0.5); a2.set_ylim(-5, 5)
    fig.tight_layout(); fig.savefig(f'{out}/smooth_{name}.png', dpi=110); plt.close(fig)

for name in sys.argv[3:]: draw(name)
np.save(f'{out}/zlr_rms.npy', rms)
