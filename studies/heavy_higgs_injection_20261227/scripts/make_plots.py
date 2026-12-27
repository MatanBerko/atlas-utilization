"""The four plots of the heavy-Higgs injection test.   python make_plots.py RUN_DIR BUILD_DIR STEP1_JSON RESULTS_DIR PLOT_DIR"""
import csv
import glob
import json
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import uproot  # noqa: E402

run, build, st1, resd, out = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3])), sys.argv[4], sys.argv[5]
os.makedirs(out, exist_ok=True)
COL, INK, MUTE = {500: '#257de0', 800: '#f47230'}, '#191919', '#666666'
MK = {500: 'o', 800: 's'}
plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': MUTE,
                     'axes.labelcolor': INK, 'text.color': INK, 'xtick.color': MUTE, 'ytick.color': MUTE,
                     'axes.titlesize': 12.5, 'axes.titlelocation': 'left', 'grid.color': '#e6e6e6', 'legend.frameon': False})
R = [r for r in csv.DictReader(open(f'{resd}/results.csv')) if r['histogram'] == '2 muons + 0 jets']
S = json.load(open(f'{resd}/summary.json'))
g = lambda M, c: np.array([float(r[c]) for r in R if int(r['mass_GeV']) == M])  # noqa: E731
NS = g(500, 'N_expected_main_histogram')
SRC = 'Real CMS 2016 data (16.4 fb$^{-1}$) + simulated A → μμ, events with 2 muons and no jets, 100 tries per point'

# ---- 1
fig, ax = plt.subplots(figsize=(8.6, 5.2))
for lv in (50, 90):
    ax.axhline(lv, color=MUTE, lw=1, ls=(0, (4, 3)))
    ax.text(301, lv + 1.2, f'{lv}%', color=MUTE, ha='right', va='bottom')
for M in (500, 800):
    y = g(M, 'found_within_20GeV_percent')
    e = 100 * np.sqrt(np.clip(y / 100 * (1 - y / 100), 0, None) / 100)
    n50 = S[f'M{M}_0jet_within20']['N50']
    lab = f'{M} GeV particle' + (f' (half found at about {n50:.0f} events)' if np.isfinite(n50) else ' (half not reached)')
    ax.errorbar(NS, y, e, color=COL[M], marker=MK[M], ms=7, lw=2, elinewidth=1, label=lab)
ax.set(xlabel='Number of signal events added (expected number N)', ylabel='Tries in which BumpNet finds the particle (%)',
       xlim=(-5, 306), ylim=(-3, 104), title='How many events does BumpNet need to find the new particle?')
ax.grid(axis='y'); ax.set_axisbelow(True); ax.legend(loc='lower right')
fig.text(0.01, 0.005, SRC + '. Found = Z above 5 within ±20 GeV.', fontsize=8, color=MUTE)
fig.tight_layout(rect=(0, .025, 1, 1)); fig.savefig(f'{out}/1_fraction_found.png', dpi=170); plt.close(fig)

# ---- 2: BumpNet's median Z, its 68% range and the 5 sigma line, nothing else
fig, axs = plt.subplots(1, 2, figsize=(10.4, 4.8), sharey=True)
for ax, M in zip(axs, (500, 800)):
    ax.fill_between(NS, g(M, 'Z_16pct'), g(M, 'Z_84pct'), color=COL[M], alpha=.25, lw=0, label='68% of the tries')
    ax.plot(NS, g(M, 'median_Z_within_20GeV'), color=COL[M], marker=MK[M], ms=6, lw=2, label='Median of 100 tries')
    ax.axhline(5, color=INK, lw=1.2, ls=(0, (4, 3)), label='5σ')
    ax.set(xlabel='Number of signal events added (expected number N)', title=f'{M} GeV particle', xlim=(-5, 306))
    ax.grid(axis='y'); ax.set_axisbelow(True); ax.legend(loc='upper left')
axs[0].set_ylabel("BumpNet's significance Z near the particle")
fig.suptitle("BumpNet's signal strength grows with the number of events", x=0.01, ha='left', fontsize=13)
fig.text(0.01, 0.005, SRC + '. Highest Z within ±20 GeV of the peak.', fontsize=8, color=MUTE)
fig.tight_layout(rect=(0, .025, 1, .98)); fig.savefig(f'{out}/2_median_Z.png', dpi=170); plt.close(fig)

# ---- 3
ex = {}
for M in (500, 800):
    y = g(M, 'found_within_20GeV_percent')
    n50 = S[f'M{M}_0jet_within20']['N50']
    N = int(NS[np.argmin(abs(NS - n50))]) if np.isfinite(n50) else int(NS[np.argmin(abs(y - 50))])
    d = dict(np.load(f'{run}/MA{M}_N{N}.npz', allow_pickle=True))
    h = st1[str(M)]['0jet']['hist']
    i = list(d['names']).index(h)
    P = int(st1[str(M)]['0jet']['peak_bin_gev'] // 10)
    toy = d['toys'][list(d['toy_names']).index(h)]
    z20 = []
    for p in range(len(toy)):
        b = int(d['start'][p, i]) + np.arange(len(d['z'][p, i]))
        z20.append(d['z'][p, i][(abs(b - P) <= 2)].max())
    z20 = np.array(z20)
    p = int(np.argmin(abs(z20 - np.median(z20))))
    data = uproot.open(sys.argv[6])[h].values()
    s, z = int(d['start'][p, i]), d['z'][p, i]
    e = s + len(z)
    x = np.arange(s, e + 1) * 10.0
    cut = (s + int(0.2 * len(z))) * 10
    ex[M] = {'N': N, 'try': p, 'Z_near': float(z20[p]), 'median': float(np.median(z20)), 'signal_events_drawn': int(toy[p].sum()),
             'window_GeV': [s * 10, e * 10], 'scan_from_GeV': cut}
    fig, (a, b) = plt.subplots(2, 1, figsize=(9.4, 6.8), sharex=True, gridspec_kw={'height_ratios': [2.2, 1], 'hspace': .08})
    tot = data + toy[p]
    a.stairs(np.where(tot[s:e] > 0, tot[s:e], np.nan), x, color=COL[M], lw=2, label=f'Real data + simulated signal ({toy[p].sum()} events added in this try)')
    c = x[:-1] + 5
    a.errorbar(c, np.where(data[s:e] > 0, data[s:e], np.nan), np.sqrt(data[s:e]), fmt='o', ms=3.2, lw=.8, color=INK, label='Real data alone')
    a.set_yscale('log'); a.set_ylim(.6, None); a.set_ylabel('Events per 10 GeV')
    a.set_title(f'{M} GeV particle: a typical try with N = {N} expected signal events')
    b.stairs(z, x, color=COL[M], lw=1.8, baseline=None)
    b.axhline(5, color=INK, lw=1, ls=(0, (4, 3))); b.text(x[-1], 5.1, '5σ', ha='right', va='bottom', color=INK)
    b.axhline(0, color='#cccccc', lw=.8)
    b.set(xlabel='Mass of the two muons, m(μ1, μ2) [GeV]', ylabel="BumpNet's Z", xlim=(x[0], x[-1]))
    b.set_ylim(min(-2.5, z.min() - .3), max(7.2, z.max() + 1.5))
    for q_ in (a, b):
        q_.axvspan(x[0], cut, color='#bdbdbd', alpha=.35, lw=0, label='First 20% of bins, not searched' if q_ is a else None)
        q_.axvline(M, color=MUTE, lw=1.3, ls=':', label=f'Expected mass, {M} GeV' if q_ is a else None)
    b.annotate(f'Z = {z20[p]:.1f}', (M + 22, max(z20[p], 5) + .3), color=INK)
    a.legend(loc='upper right', frameon=True, facecolor='white', edgecolor='none', framealpha=1)
    fig.text(0.01, 0.005, f'Events with 2 muons and no jets. Try {p} of 100: the one closest to the median Z ({np.median(z20):.1f}).', fontsize=8, color=MUTE)
    fig.subplots_adjust(left=.085, right=.98, top=.94, bottom=.1); fig.savefig(f'{out}/3_example_{M}GeV.png', dpi=170); plt.close(fig)
json.dump(ex, open(f'{resd}/examples.json', 'w'), indent=1)
print(json.dumps(ex, indent=1))

# ---- 4
fig, axs = plt.subplots(1, 2, figsize=(10.4, 4.6), sharey=True)
for ax, M in zip(axs, (500, 800)):
    f = uproot.open(glob.glob(f'{build}/*MA-{M}_*nopeakcut*.root')[0])
    r = st1[str(M)]['0jet']
    v = f[r['hist']].values(); v = 100 * v / v.sum()
    lo, hi = r['narrowest68_from_to']
    ax.axvspan(lo, hi, color=COL[M], alpha=.16, lw=0, label=f'68% of events: {hi - lo:.0f} GeV wide ({(hi - lo) / 10:.1f} bins)')
    ax.stairs(v, np.arange(1001) * 10., color=COL[M], lw=2, label='Simulated signal')
    ax.axvline(M, color=MUTE, lw=1.3, ls=':', label=f'Generated mass, {M} GeV')
    ax.set(xlim=(M - 170, M + 170), title=f'{M} GeV particle', xlabel='Mass of the two muons, m(μ1, μ2) [GeV]')
    ax.set_ylim(0, 40); ax.legend(loc='upper left', fontsize=9.5, frameon=True, facecolor='white', edgecolor='none', framealpha=1); ax.grid(axis='y'); ax.set_axisbelow(True)
axs[0].set_ylabel('Share of the signal events per 10 GeV (%)')
fig.suptitle('The signal alone: a narrow peak in the two-muon mass', x=0.01, ha='left', fontsize=13)
fig.text(0.01, 0.005, 'Simulated A → μμ, events with 2 muons and no jets (%d and %d simulated events).' % tuple(st1[str(M)]['0jet']['n_simulated'] for M in (500, 800)), fontsize=8, color=MUTE)
fig.tight_layout(rect=(0, .025, 1, .98)); fig.savefig(f'{out}/4_signal_peaks.png', dpi=170); plt.close(fig)
