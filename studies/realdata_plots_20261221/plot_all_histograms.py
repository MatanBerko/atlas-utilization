"""One-page-per-histogram PDF of the 15 Dec 2026 real-data BumpNet scan (plotting only, no new BumpNet run).

Input: the scan's saved output search_predictions.npz (job 5808427, SHA-256 1306fa73...), and the scan's own
per-histogram table ../realdata_search_20261215/results/per_histogram.csv for the max-Z cross-check.

Per page (one per scanned histogram, 286):
  top (log y): data (black, sqrt(N) error bars) and the summed SM MC used in the scan (blue), the scan's window/binning;
  bottom: BumpNet's predicted local significance Z per bin (orange), dotted line at 5;
  grey shading = the first 10% of bins, which the scan did not use; dashed line = 20% of the histogram;
  corner: max Z over the scanned bins and its position (same definition as analyze_search.py).
Order: by final state (electrons, muons, jets, b-jets), then by mass combination. Cover + table of contents first.

    python plot_all_histograms.py search_predictions.npz per_histogram.csv OUT.pdf
"""
import csv
import datetime
import math
import re
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
import numpy as np  # noqa: E402

NPZ, CSV, OUT = sys.argv[1:4]
EXCL, MARK20, THR = 0.1, 0.2, 5.0
INK, INK2, BLUE, ORANGE, GREY = '#191919', '#666666', '#257de0', '#f47230', '#c8c8c8'
matplotlib.rcParams.update({'pdf.fonttype': 42, 'font.size': 10, 'axes.edgecolor': INK2,
                            'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2})
A4 = (8.27, 11.69)
LAND = (11.69, 8.27)

P = np.load(NPZ, allow_pickle=True)
names = [str(n) for n in P['names']]
N = len(names)
edges = [np.asarray(e, float) for e in P['edges']]
data = [np.asarray(x, float) for x in P['data']]
mc = [np.asarray(x, float) for x in P['mc']]
z_data = [np.asarray(x, float) for x in P['z_data']]

OBJ_WORD = {'e': 'electron', 'm': 'muon', 'j': 'jet', 'b': 'b-jet'}


def parse(name):
    m = re.fullmatch(r'(?:ROI_)?mass_([a-z0-9]+)_cat_(\d+)ex_(\d+)mx_(\d+)jx_(\d+)bx_width_10\.0', name)
    objs = m.group(1)
    counts = tuple(int(m.group(k)) for k in range(2, 6))
    parts = [(c, int(d)) for c, d in re.findall(r'([a-z])(\d+)', objs)]
    return objs, counts, parts


def plural(n, word):
    return f'{n} {word}' + ('' if n == 1 else 's')


def final_state(counts):
    words = [plural(n, w) for n, w in zip(counts, ['electron', 'muon', 'jet', 'b-jet']) if n > 0]
    return ' + '.join(words) if words else 'no objects'


def mass_words(parts):
    labels = [f'{OBJ_WORD[c]} {d + 1}' for c, d in parts]
    if len(labels) == 1:
        return f'mass of {labels[0]}'
    return 'mass of ' + ', '.join(labels[:-1]) + ' and ' + labels[-1]


TYPE_RANK = {'e': 0, 'm': 1, 'j': 2, 'b': 3}
info = []
for i, n in enumerate(names):
    objs, counts, parts = parse(n)
    nb = len(data[i])
    e0 = int(math.floor(EXCL * nb))
    zz = z_data[i][e0:]
    k = e0 + int(np.argmax(zz))
    cent = (edges[i][:-1] + edges[i][1:]) / 2
    info.append(dict(i=i, name=n, objs=objs, counts=counts, parts=parts, nb=nb, e0=e0,
                     maxz=float(z_data[i][k]), pos=float(cent[k]),
                     fs=final_state(counts), mw=mass_words(parts),
                     sortkey=(counts, len(parts), [(TYPE_RANK[c], d) for c, d in parts])))
info.sort(key=lambda r: r['sortkey'])

# ---- cross-check against the scan's saved table (exact to the table's 3 decimals)
saved = {r['name']: r for r in csv.DictReader(open(CSV))}
mism = []
if set(saved) != set(names):
    mism.append(f'name sets differ: {len(set(saved) ^ set(names))} names')
for r in info:
    s = saved.get(r['name'])
    if s is None:
        continue
    if round(r['maxz'], 3) != float(s['data_maxZ']) or r['pos'] != float(s['data_pos_GeV']):
        mism.append(f"{r['name']}: plotted {r['maxz']:.3f} @ {r['pos']} vs saved {s['data_maxZ']} @ {s['data_pos_GeV']}")
print(f'histograms: {N}; saved table rows: {len(saved)}; max-Z/position mismatches: {len(mism)}')
for m in mism:
    print('  MISMATCH', m)

# ---- page layout: cover (1), TOC, then one page per histogram
TOC_ROWS = 48
n_toc = math.ceil(N / TOC_ROWS)
first_hist_page = 2 + n_toc
for p, r in enumerate(info):
    r['page'] = first_hist_page + p
overall = max(info, key=lambda r: r['maxz'])
second = sorted(info, key=lambda r: -r['maxz'])[1]
n_above3 = sum(r['maxz'] > 3 for r in info)
n_flag = sum(r['maxz'] > THR for r in info)


def footer(fig, page):
    fig.text(0.5, 0.015, f'BumpNet scan of CMS 2016 open data (15 Dec 2026)  ·  page {page}',
             ha='center', fontsize=8, color=INK2)


def cover(pdf):
    fig = plt.figure(figsize=A4)
    fig.text(0.08, 0.92, 'BumpNet scan of the CMS 2016 open data', fontsize=20, weight='bold', color=INK)
    fig.text(0.08, 0.895, f'All {N} scanned histograms, one per page  ·  made {datetime.date.today():%d %b %Y}',
             fontsize=11, color=INK2)
    body = [
        ('What is shown',
         f'Each page is one mass histogram from the scan of 15 Dec 2026: events with a fixed number of electrons, '
         f'muons, jets and b-jets (jets and b-jets are counted separately), and the invariant mass of some of those '
         f'objects, in 10 GeV bins. Pages are ordered by final state, then by mass combination; the table of '
         f'contents starts on page 2.'),
        ('The data (black points)',
         'CMS 2016 proton-proton collisions, runs G and H, 16.4 fb⁻¹, from CERN Open Data (13 Dec 2026 delivery). '
         'Error bars are √N.'),
        ('The background (blue line)',
         'The expected Standard Model background used in the scan: the sum of 77 simulated SM samples, scaled to the '
         'same luminosity and not fitted to the data. It was used to make the background-only pseudo-experiments. '
         'BumpNet itself reads only the shape of the data histogram. In several electron histograms the data are '
         '1.5–2.7× the simulation (probably fake electrons from multijet events, which the simulation lacks); '
         'BumpNet reacts to local bumps, not to an overall offset.'),
        ("BumpNet's Z (orange, lower panel)",
         'For each bin, the neural network BumpNet (arXiv:2501.05603) estimates how many standard deviations a bump '
         'at that mass stands above a smooth background. It is a LOCAL significance: it does not account for '
         f'having looked at many bins in {N} histograms. The scan counts a histogram as flagged if Z > 5 '
         '(dotted line).'),
        ('The grey band and the dashed line',
         'The scan did not use the first 10% of each histogram (grey, "not used"), where BumpNet is known to give '
         'false alarms at the start of a falling spectrum. The dashed line marks 20% of the histogram, a stricter '
         'edge for reference only. The max Z quoted on each page is over the scanned bins (after the 10%).'),
        ('Result',
         f'No histogram reached Z = 5, so nothing was flagged and no excess passed the global analysis (the paper\'s '
         f'Global Analysis Algorithm, which requires a matching excess in at least two histograms). The largest local '
         f'value is {overall["maxz"]:.2f} ({overall["fs"]}, {overall["mw"]}, at {overall["pos"]:.0f} GeV), in the '
         f'first scanned bin at the turnover of the spectrum, where the simulation shows the same response. The next '
         f'largest is {second["maxz"]:.2f} ({second["fs"]}, {second["mw"]}, at {second["pos"]:.0f} GeV). '
         f'{n_above3} of {N} histograms exceed Z = 3.'),
        ('Caveats',
         'One network, no ensemble. BumpNet underestimates wide bumps. The Z boson and low-mass resonances are '
         'removed from these histograms. This is a first look, not a publishable result.'),
    ]
    y = 0.86
    import textwrap
    for head, text in body:
        fig.text(0.08, y, head, fontsize=12, weight='bold', color=INK)
        y -= 0.022
        lines = textwrap.wrap(text, 100)
        fig.text(0.08, y, '\n'.join(lines), fontsize=9.5, color=INK, va='top', linespacing=1.35)
        y -= 0.0165 * len(lines) + 0.028
    fig.text(0.08, 0.04, f'Source: scan job 5808427 (network full_20261214, epoch 498), saved file '
             f'search_predictions.npz. Plotting only; no new BumpNet run.', fontsize=8, color=INK2)
    footer(fig, 1)
    pdf.savefig(fig)
    plt.close(fig)


def toc(pdf):
    for t in range(n_toc):
        fig = plt.figure(figsize=A4)
        fig.text(0.06, 0.95, 'Contents' + (' (continued)' if t else ''), fontsize=16, weight='bold', color=INK)
        y0 = 0.915
        fig.text(0.06, y0, 'final state', fontsize=8.5, weight='bold', color=INK2)
        fig.text(0.36, y0, 'mass of', fontsize=8.5, weight='bold', color=INK2)
        fig.text(0.80, y0, 'max Z', fontsize=8.5, weight='bold', color=INK2, ha='right')
        fig.text(0.93, y0, 'page', fontsize=8.5, weight='bold', color=INK2, ha='right')
        rows = info[t * TOC_ROWS:(t + 1) * TOC_ROWS]
        prev = info[t * TOC_ROWS - 1]['fs'] if t else None
        for j, r in enumerate(rows):
            y = y0 - 0.018 * (j + 1)
            fs = r['fs'] if r['fs'] != prev else ''
            prev = r['fs']
            if fs and j:
                fig.add_artist(Line2D([0.06, 0.93], [y + 0.0125, y + 0.0125], color=GREY, lw=0.5))
            fig.text(0.06, y, fs, fontsize=8.5, color=INK)
            fig.text(0.36, y, r['mw'].replace('mass of ', ''), fontsize=8.5, color=INK)
            fig.text(0.80, y, f"{r['maxz']:.2f}", fontsize=8.5, color=INK, ha='right',
                     weight='bold' if r['maxz'] > 3 else 'normal')
            fig.text(0.93, y, str(r['page']), fontsize=8.5, color=INK, ha='right')
        if t == 0:
            fig.text(0.06, 0.035, 'max Z in bold where above 3.', fontsize=8, color=INK2)
        footer(fig, 2 + t)
        pdf.savefig(fig)
        plt.close(fig)


def hist_page(pdf, r):
    i = r['i']
    e = edges[i]
    d, b, z = data[i], mc[i], z_data[i]
    cent = (e[:-1] + e[1:]) / 2
    x10, x20 = e[r['e0']], e[int(math.floor(MARK20 * r['nb']))]
    fig, (ax, az) = plt.subplots(2, 1, figsize=LAND, sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1], hspace=0.05))
    fig.subplots_adjust(left=0.08, right=0.97, top=0.86, bottom=0.09)
    fig.text(0.08, 0.95, r['fs'], fontsize=16, weight='bold', color=INK)
    fig.text(0.08, 0.912, r['mw'][0].upper() + r['mw'][1:] + '  ·  CMS 2016 data, 16.4 fb⁻¹', fontsize=12, color=INK)
    fig.text(0.08, 0.885, r['name'], fontsize=7.5, color=INK2, family='monospace')
    for a in (ax, az):
        a.axvspan(e[0], x10, color=GREY, alpha=0.55, lw=0, zorder=0)
        a.axvline(x20, color=INK2, ls='--', lw=1, zorder=1)
        a.grid(axis='y', color='#ececec', lw=0.6, zorder=0)
    pos = d > 0
    ax.errorbar(cent[pos], d[pos], yerr=np.sqrt(d[pos]), fmt='o', ms=2.2, color=INK, ecolor=INK, elinewidth=0.7,
                capsize=0, zorder=3)
    bb = np.where(b > 0, b, np.nan)
    ax.stairs(bb, e, color=BLUE, lw=1.3, zorder=2)
    ax.set_yscale('log')
    lo = np.nanmin(np.r_[d[pos], bb[np.isfinite(bb)]]) if pos.any() else 0.5
    ax.set_ylim(max(0.3, 0.5 * lo), 3 * np.nanmax(np.r_[d, bb[np.isfinite(bb)]]))
    ax.set_ylabel('events / 10 GeV')
    ax.text(x10 - 0.004 * (e[-1] - e[0]), ax.get_ylim()[0] * 1.6, 'not used', rotation=90, ha='right', va='bottom',
            fontsize=8.5, color=INK2)
    handles = [Line2D([], [], marker='o', ls='none', color=INK, ms=4, label='data (±√N)'),
               Line2D([], [], color=BLUE, lw=1.5, label='expected SM background (simulation)'),
               Patch(color=GREY, alpha=0.55, label='first 10%: not used in the scan'),
               Line2D([], [], color=INK2, ls='--', lw=1, label='20% of the histogram (reference)')]
    ax.legend(handles=handles, loc='upper right', fontsize=8.5, frameon=False)
    az.stairs(z, e, color=ORANGE, lw=1.3, zorder=3)
    az.axhline(THR, color=INK, ls=':', lw=1.2, zorder=2)
    az.axhline(0, color=INK2, lw=0.6, zorder=1)
    zlo, zhi = min(-1.0, np.min(z) - 0.3), max(6.0, np.max(z) + 0.6)
    az.set_ylim(zlo, zhi)
    az.text(e[-1], THR, '5σ ', ha='right', va='bottom', fontsize=8.5, color=INK)
    az.set_ylabel("BumpNet's local Z")
    az.set_xlabel('mass [GeV]')
    az.set_xlim(e[0], e[-1])
    az.plot([r['pos']], [r['maxz']], 'o', ms=5, mfc='none', mec=ORANGE, mew=1.3, zorder=4)
    fig.text(0.97, 0.95, f"max Z = {r['maxz']:.2f}", ha='right', fontsize=14, weight='bold',
             color=ORANGE if r['maxz'] < THR else '#c0392b')
    fig.text(0.97, 0.915, f"at {r['pos']:.0f} GeV (scanned bins)", ha='right', fontsize=10, color=INK)
    fig.text(0.97, 0.89, f"window {e[0]:.0f}–{e[-1]:.0f} GeV, {r['nb']} bins", ha='right', fontsize=8.5,
             color=INK2)
    footer(fig, r['page'])
    pdf.savefig(fig)
    plt.close(fig)


with PdfPages(OUT) as pdf:
    cover(pdf)
    toc(pdf)
    for r in info:
        hist_page(pdf, r)
    md = pdf.infodict()
    md['Title'] = 'BumpNet scan of CMS 2016 open data: all scanned histograms'
    md['Subject'] = 'Scan job 5808427 (15 Dec 2026), plotting only'

n_pages = 1 + n_toc + N
print(f'pages: {n_pages} = 1 cover + {n_toc} contents + {N} histograms; flagged (Z>5): {n_flag}; '
      f'largest {overall["maxz"]:.3f} ({overall["name"]}); second {second["maxz"]:.3f} ({second["name"]})')
