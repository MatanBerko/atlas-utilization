"""One-page-per-histogram PDF of the 15 Dec 2026 real-data BumpNet scan (plotting only, no new BumpNet run).

Input: the scan's saved output search_predictions.npz (job 5808427, SHA-256 1306fa73...), and the scan's own
per-histogram table ../realdata_search_20261215/results/per_histogram.csv for the max-Z cross-check.

Per page (one per scanned histogram, 286):
  top (log y): data (black, sqrt(N) error bars) and the summed SM MC used in the scan (blue), the scan's window/binning;
  bottom: BumpNet's predicted local significance Z per bin (orange), dotted line at 5;
  grey shading = the first 10% of bins, which the scan did not use; dashed line = 20% of the histogram;
  corner: max Z over the scanned bins and its position (same definition as analyze_search.py).
Order: by final state (electrons, muons, jets, b-jets), then by mass combination. Cover + table of contents first.

    python plot_all_histograms.py search_predictions.npz per_histogram.csv OUT.pdf [PNG_DIR]

OUT.pdf '-' skips the PDF. With PNG_DIR (must not exist yet): one 1600x1000 PNG per histogram with the same content,
in one subfolder per final state ('2e_0mu_1j_1b' = 2 electrons, 0 muons, 1 jet, 1 b-jet), file
'<subfolder>__mass_e2_b1.png' (object and its rank, 1 = leading; e, mu, j, b), plus INDEX.csv, INDEX.md (sorted by
max Z, highest first) and README.md (the cover's explanation). INDEX.csv is read back and checked against the scan's
per_histogram.csv.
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
PNG_DIR = sys.argv[4] if len(sys.argv) > 4 else None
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


def cover_body(what=None):
    """the cover's explanation, as (heading, text); `what` replaces the first section (used by the PNG README)."""
    return [
        ('What is shown', what or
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


def cover(pdf):
    fig = plt.figure(figsize=A4)
    fig.text(0.08, 0.92, 'BumpNet scan of the CMS 2016 open data', fontsize=20, weight='bold', color=INK)
    fig.text(0.08, 0.895, f'All {N} scanned histograms, one per page  ·  made {datetime.date.today():%d %b %Y}',
             fontsize=11, color=INK2)
    body = cover_body()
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


def hist_fig(r, figsize=LAND, foot=None):
    i = r['i']
    e = edges[i]
    d, b, z = data[i], mc[i], z_data[i]
    cent = (e[:-1] + e[1:]) / 2
    x10, x20 = e[r['e0']], e[int(math.floor(MARK20 * r['nb']))]
    fig, (ax, az) = plt.subplots(2, 1, figsize=figsize, sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1], hspace=0.05))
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
    if foot is None:
        footer(fig, r['page'])
    else:
        fig.text(0.5, 0.015, foot, ha='center', fontsize=8, color=INK2)
    return fig


def hist_page(pdf, r):
    fig = hist_fig(r)
    pdf.savefig(fig)
    plt.close(fig)


if OUT != '-':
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

# ---- PNG folder: one PNG per histogram, INDEX.csv/.md, README.md
SHORT = {'e': 'e', 'm': 'mu', 'j': 'j', 'b': 'b'}
SAFE = re.compile(r'[A-Za-z0-9_-]+')


def png_names(r):
    ne, nm, nj, nbj = r['counts']
    folder = f'{ne}e_{nm}mu_{nj}j_{nbj}b'
    mass = '_'.join(f'{SHORT[c]}{d + 1}' for c, d in r['parts'])
    return folder, f'{folder}__mass_{mass}.png'


def md_escape(t):
    return t.replace('|', '\\|')


if PNG_DIR:
    import os
    os.makedirs(PNG_DIR)  # refuses an existing folder: never overwrite
    for r in info:
        r['folder'], r['file'] = png_names(r)
        assert SAFE.fullmatch(r['folder']) and SAFE.fullmatch(r['file'][:-4]), r['file']
    assert len({(r['folder'], r['file']) for r in info}) == N and len({r['file'] for r in info}) == N
    for r in info:
        os.makedirs(f"{PNG_DIR}/{r['folder']}", exist_ok=True)
        fig = hist_fig(r, figsize=(12.8, 8.0), foot=f"BumpNet scan of CMS 2016 open data (15 Dec 2026)  ·  "
                                                      f"{r['folder']}/{r['file']}")
        fig.savefig(f"{PNG_DIR}/{r['folder']}/{r['file']}", dpi=125, facecolor='white')
        plt.close(fig)
    by_z = sorted(info, key=lambda r: (-r['maxz'], r['sortkey']))
    cols = ['rank_by_maxZ', 'subfolder', 'file', 'final_state', 'mass', 'histogram_name', 'max_Z', 'max_Z_position_GeV']
    with open(f'{PNG_DIR}/INDEX.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(cols)
        for k, r in enumerate(by_z, 1):
            w.writerow([k, r['folder'], r['file'], r['fs'], r['mw'], r['name'], f"{r['maxz']:.3f}", f"{r['pos']:.0f}"])
    with open(f'{PNG_DIR}/INDEX.md', 'w') as f:
        f.write(f'# Index of the {N} histograms, by max BumpNet Z (highest first)\n\n'
                'Max Z is over the scanned bins (after the first 10%); position = bin centre. '
                'Click a file name to open the plot.\n\n')
        f.write('| # | max Z | at (GeV) | final state | mass | file | internal name |\n|---|---|---|---|---|---|---|\n')
        for k, r in enumerate(by_z, 1):
            f.write(f"| {k} | {r['maxz']:.2f} | {r['pos']:.0f} | {r['fs']} | {md_escape(r['mw'])} | "
                    f"[{r['file']}]({r['folder']}/{r['file']}) | `{r['name']}` |\n")
    what = (f'Each PNG is one mass histogram from the scan of 15 Dec 2026: events with a fixed number of electrons, '
            f'muons, jets and b-jets (jets and b-jets are counted separately), and the invariant mass of some of those '
            f'objects, in 10 GeV bins. The same {N} plots are in the PDF '
            f'BumpNet_CMS2016_realdata_all_histograms_2026-12-21.pdf (one per page, with a cover and contents).')
    with open(f'{PNG_DIR}/README.md', 'w') as f:
        f.write(f'# BumpNet scan of the CMS 2016 open data: all {N} scanned histograms as PNG\n\n')
        for head, text in cover_body(what):
            f.write(f'## {head}\n\n{text}\n\n')
        f.write(
            '## How the folders and files are organised\n\n'
            f'- **{N} PNG files**, 1600 × 1000 pixels, one per histogram, the same content as the PDF pages.\n'
            f'- **One subfolder per final state ({len({r["folder"] for r in info})} subfolders)**, named by the number of '
            'electrons, muons, jets and b-jets, always in that order: `2e_0mu_1j_1b` = 2 electrons, 0 muons, 1 jet, '
            '1 b-jet.\n'
            '- **File name** = subfolder name + `__mass_` + the objects in the mass, each with its rank '
            '(1 = highest momentum): `2e_0mu_1j_1b__mass_e2_b1.png` is the mass of electron 2 and b-jet 1 in that '
            'final state. Letters: `e` electron, `mu` muon, `j` jet, `b` b-jet.\n'
            '- **INDEX.csv** and **INDEX.md**: one row per histogram, sorted by max BumpNet Z (highest first), with '
            'the subfolder, file name, final state and mass in words, internal histogram name, max Z and its mass '
            'position.\n'
            '- Each plot shows the internal histogram name in small text under the title.\n\n'
            'Source: scan job 5808427 (network full_20261214, epoch 498), saved file search_predictions.npz. '
            'Plotting only; no new BumpNet run. Made with `studies/realdata_plots_20261221/plot_all_histograms.py`.\n')
    # check: PNG count, and INDEX.csv read back against the scan's saved table
    pngs = [os.path.join(dp, f) for dp, _, fs in os.walk(PNG_DIR) for f in fs if f.endswith('.png')]
    rows = list(csv.DictReader(open(f'{PNG_DIR}/INDEX.csv')))
    bad = [x['histogram_name'] for x in rows
           if float(x['max_Z']) != float(saved[x['histogram_name']]['data_maxZ'])
           or float(x['max_Z_position_GeV']) != float(saved[x['histogram_name']]['data_pos_GeV'])]
    missing = [x['file'] for x in rows if not os.path.isfile(f"{PNG_DIR}/{x['subfolder']}/{x['file']}")]
    print(f'PNG files: {len(pngs)}; INDEX rows: {len(rows)}; distinct histograms in INDEX: '
          f'{len({x["histogram_name"] for x in rows})}; INDEX vs saved max Z/position mismatches: {len(bad)}; '
          f'INDEX files missing: {len(missing)}; subfolders: {len({r["folder"] for r in info})}')
    for b in bad:
        print('  MISMATCH', b)
