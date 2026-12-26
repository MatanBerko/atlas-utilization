"""Plots and delivery folder of the data-only BumpNet run (26 Dec 2026). Adapted from
../realdata_plots_20261221/plot_all_histograms.py. Reads only the run's output; no simulation anywhere.

    python make_delivery.py NEW.npz NOT_SCANNED_RAW.csv OUTDIR [--only NAME ...]

OUTDIR must not exist. --only draws just the named histograms into OUTDIR (layout test), nothing else.
Max Z: over bins floor(0.2 n)..n-1. Circled: the maximum and every other local maximum with Z >= 3, by the definition
of studies/excesses_for_ariel_20261216/make_excess_list.py (at least as high as its scanned neighbours; in decreasing
Z, kept only if >= 3 bins from every kept one).
"""
import csv
import json
import math
import os
import re
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
import numpy as np  # noqa: E402

NPZ, FAILED, OUT = sys.argv[1:4]
ONLY = sys.argv[5:] if len(sys.argv) > 4 and sys.argv[4] == '--only' else None
EXCL, THR, ZMARK, MINSEP = 0.2, 5.0, 3.0, 3
INK, INK2, ORANGE, GREY = '#191919', '#666666', '#f47230', '#d9d9d9'
OBJ_WORD = {'e': 'electron', 'm': 'muon', 'j': 'jet', 'b': 'b-jet'}
SHORT = {'e': 'e', 'm': 'mu', 'j': 'j', 'b': 'b'}
TYPE_RANK = {'e': 0, 'm': 1, 'j': 2, 'b': 3}
REASON = {'less_than_100_events': 'fewer than 100 events',
          'less_than_25_bins_after_event_cut': 'fewer than 25 bins up to the last bin with more than 1 event',
          'flat_first_last_drop_less_than_10': 'too flat: the first bin is less than 10 events above the last bin'}


def words(name):
    m = re.fullmatch(r'(?:ROI_)?mass_([a-z0-9]+)_cat_(\d+)ex_(\d+)mx_(\d+)jx_(\d+)bx_width_10\.0', name)
    counts = tuple(int(m.group(k)) for k in range(2, 6))
    parts = [(c, int(d)) for c, d in re.findall(r'([a-z])(\d+)', m.group(1))]
    fs = ' + '.join(f'{n} {w}' + ('' if n == 1 else 's') for n, w in zip(counts, OBJ_WORD.values()) if n)
    lab = [f'{OBJ_WORD[c]} {d + 1}' for c, d in parts]
    mw = 'mass of ' + (', '.join(lab[:-1]) + ' and ' + lab[-1] if len(lab) > 1 else lab[0])
    folder = '{}e_{}mu_{}j_{}b'.format(*counts)
    file = f'{folder}__mass_' + '_'.join(f'{SHORT[c]}{d + 1}' for c, d in parts) + '.png'
    return dict(name=name, counts=counts, fs=fs, mw=mw, folder=folder, file=file,
                sortkey=(counts, len(parts), [(TYPE_RANK[c], d) for c, d in parts]))


def local_maxima(z, e0, zmin):
    n = len(z)
    cand = [j for j in range(e0, n) if z[j] >= zmin and not (j - 1 >= e0 and z[j - 1] > z[j])
            and not (j + 1 < n and z[j + 1] > z[j])]
    kept = []
    for j in sorted(cand, key=lambda t: -z[t]):
        if all(abs(j - k) >= MINSEP for k in kept):
            kept.append(j)
    return kept


def load():
    P = np.load(NPZ, allow_pickle=True)
    info = []
    for n, e, d, z in zip(P['names'], P['edges'], P['data'], P['z_data']):
        r = words(str(n))
        e, d, z = (np.asarray(x, float) for x in (e, d, z))
        e0 = math.floor(EXCL * len(d))
        k = e0 + int(np.argmax(z[e0:]))
        cent = (e[:-1] + e[1:]) / 2
        r.update(e=e, d=d, z=z, e0=e0, k=k, cent=cent, nb=len(d), maxz=float(z[k]), pos=float(cent[k]),
                 marks=sorted({k, *local_maxima(z, e0, ZMARK)}))
        info.append(r)
    info.sort(key=lambda r: r['sortkey'])
    return info, json.loads(str(P['log']))


def draw(r, path):
    e, d, z, cent, e0 = r['e'], r['d'], r['z'], r['cent'], r['e0']
    fig, (ax, az) = plt.subplots(2, 1, figsize=(12.8, 8.0), sharex=True,
                                 gridspec_kw=dict(height_ratios=[2.2, 1], hspace=0.05))
    fig.subplots_adjust(left=0.075, right=0.97, top=0.87, bottom=0.085)
    fig.text(0.075, 0.94, r['fs'], fontsize=18, weight='bold', color=INK)
    fig.text(0.075, 0.895, r['mw'][0].upper() + r['mw'][1:] + '  ·  CMS 2016 data, 16.4 fb⁻¹', fontsize=13, color=INK)
    fig.text(0.97, 0.94, f"max Z = {r['maxz']:.2f}", ha='right', fontsize=18, weight='bold', color=ORANGE)
    fig.text(0.97, 0.895, f"at {r['pos']:.0f} GeV", ha='right', fontsize=13, color=INK)
    for a in (ax, az):
        a.axvspan(e[0], e[e0], color=GREY, alpha=0.7, lw=0, zorder=0)
        a.grid(axis='y', color='#ececec', lw=0.6, zorder=0)
        a.tick_params(labelsize=11)
    pos = d > 0
    ax.errorbar(cent[pos], d[pos], yerr=np.sqrt(d[pos]), fmt='o', ms=2.6, color=INK, ecolor=INK, elinewidth=0.8,
                capsize=0, zorder=3)
    ax.set_yscale('log')
    ax.set_ylim(0.5, 4 * d.max())
    ax.set_ylabel('events / 10 GeV', fontsize=12)
    ax.legend(handles=[Line2D([], [], marker='o', ls='none', color=INK, ms=4, label='data (error bars: √N)'),
                       Patch(color=GREY, alpha=0.7, label='first 20%: not scanned')],
              loc='upper right', fontsize=11, frameon=False)
    az.stairs(z[e0:], e[e0:], color=ORANGE, lw=1.4, zorder=3, baseline=None)
    az.axhline(THR, color=INK, ls=':', lw=1.3, zorder=2)
    az.axhline(0, color=INK2, lw=0.6, zorder=1)
    az.set_ylim(min(-1.0, z[e0:].min() - 0.4), max(6.2, z[e0:].max() + 0.8))
    az.text(e[-1] - 0.004 * (e[-1] - e[0]), THR + 0.08, '5σ', ha='right', va='bottom', fontsize=11, color=INK)
    az.plot(cent[r['marks']], z[r['marks']], 'o', ms=10, mfc='none', mec=INK, mew=1.4, zorder=4, clip_on=False)
    az.set_ylabel("BumpNet's local Z", fontsize=12)
    az.set_xlabel('mass [GeV]', fontsize=12)
    az.set_xlim(e[0], e[-1])
    fig.align_ylabels((ax, az))
    fig.savefig(path, dpi=125, facecolor='white')
    plt.close(fig)
    return path


def _draw(a):
    return draw(*a)


def main():
    info, log = load()
    if ONLY:
        os.makedirs(OUT)
        for r in info:
            if r['name'] in ONLY:
                print(draw(r, f"{OUT}/{r['file']}"), [(float(r['cent'][j]), round(float(r['z'][j]), 2)) for j in r['marks']])
        return
    N = len(info)
    os.makedirs(OUT)                                   # refuses an existing folder
    for r in info:
        os.makedirs(f"{OUT}/all_histograms/{r['folder']}", exist_ok=True)
        r['path'] = f"all_histograms/{r['folder']}/{r['file']}"
    assert len({r['path'] for r in info}) == N
    with ProcessPoolExecutor(max_workers=min(6, max(1, (os.cpu_count() or 2) - 2))) as ex:
        list(ex.map(_draw, [(r, f"{OUT}/{r['path']}") for r in info], chunksize=8))

    # ---- INDEX
    byz = sorted(info, key=lambda r: (-r['maxz'], r['sortkey']))
    for i, r in enumerate(byz, 1):
        r['rank'] = i
    cols = ['rank', 'final_state', 'mass', 'max_Z', 'position_GeV', 'scanned_from_GeV', 'scanned_to_GeV',
            'window_from_GeV', 'window_to_GeV', 'n_bins', 'n_bins_scanned', 'n_events', 'histogram_name', 'file']

    def row(r, path):
        e = r['e']
        return [r['rank'], r['fs'], r['mw'], f"{r['maxz']:.3f}", f"{r['pos']:.0f}", f"{e[r['e0']]:.0f}", f'{e[-1]:.0f}',
                f'{e[0]:.0f}', f'{e[-1]:.0f}', r['nb'], r['nb'] - r['e0'], int(round(r['d'].sum())), r['name'], path]

    with open(f'{OUT}/INDEX.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(row(r, r['path']) for r in byz)
    with open(f'{OUT}/INDEX.md', 'w') as f:
        f.write(f'# All {N} scanned histograms, highest BumpNet Z first\n\nMax Z is local and taken after the first '
                '20% of the bins. Position = bin centre. Masses in GeV. Click a file name to open the plot.\n\n'
                '| # | max Z | at | final state | mass | scanned range | window | bins | events | plot | internal name |\n'
                '|---|---|---|---|---|---|---|---|---|---|---|\n')
        for r in byz:
            v = row(r, r['path'])
            f.write(f"| {v[0]} | {r['maxz']:.2f} | {v[4]} | {v[1]} | {v[2][8:]} | {v[5]}–{v[6]} | {v[7]}–{v[8]} | "
                    f"{v[9]} | {v[11]} | [{r['file']}]({v[13]}) | `{v[12]}` |\n")

    # ---- highest_local_excesses
    os.makedirs(f'{OUT}/highest_local_excesses')
    top = [r for r in byz if r['maxz'] >= ZMARK]
    with open(f'{OUT}/highest_local_excesses/INDEX.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(cols + ['original_file'])
        for r in top:
            r['top'] = f"{r['rank']:02d}_Z{r['maxz']:.2f}_{r['file']}"
            shutil.copyfile(f"{OUT}/{r['path']}", f"{OUT}/highest_local_excesses/{r['top']}")
            w.writerow(row(r, r['top']) + [r['path']])

    # ---- data
    os.makedirs(f'{OUT}/data')
    with open(f'{OUT}/data/bumpnet_values_per_bin.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['histogram', 'bin_low_GeV', 'bin_high_GeV', 'data_count', 'bumpnet_Z', 'excluded'])
        for r in info:
            for j in range(r['nb']):
                w.writerow([r['name'], f"{r['e'][j]:.0f}", f"{r['e'][j + 1]:.0f}", int(round(r['d'][j])),
                            f"{r['z'][j]:.4f}", 'yes' if j < r['e0'] else 'no'])
    failed = list(csv.DictReader(open(FAILED)))
    with open(f'{OUT}/data/not_scanned.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['histogram', 'final_state', 'mass', 'reason', 'bumpnet_reason', 'n_events', 'n_bins_in_file',
                    'n_bins_to_last_bin_above_1_event'])
        for x in sorted(failed, key=lambda x: words(x['histogram'])['sortkey']):
            q = words(x['histogram'])
            w.writerow([x['histogram'], q['fs'], q['mw'], REASON[x['bumpnet_reason']], x['bumpnet_reason'],
                        x['n_events_in_file'], x['n_bins_in_file'], x['n_bins_to_last_bin_above_1_event']])
    for t in (3, 4, 5):
        print(f'max Z >= {t}:', sum(r['maxz'] >= t for r in info))
    for r in top:
        print(f"{r['rank']:2d} Z={r['maxz']:.3f} at {r['pos']:.0f} | {r['fs']} | {r['mw']} | circles {len(r['marks'])}")
    print('plots:', N, '| failed:', len(failed), log['failures_by_reason'])


if __name__ == '__main__':
    main()
