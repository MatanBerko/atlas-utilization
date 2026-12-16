"""Excess list for Ariel (16 Dec 2026): every local maximum of BumpNet's predicted Z >= 2 on the real CMS 2016 data.

Reads ONLY the stored predictions of the 15 Dec real-data scan (job 5808427, search_predictions.npz, SHA-256
1306fa73...) and, for the raw-histogram copies and a bin-by-bin cross-check, the two delivered BumpNet input files of
the 13 Dec delivery (read-only). No network is run.

Definitions (Matan, 16 Dec 2026):
  - window: the 15 Dec scan window of each histogram (common start of data and MC, then BumpNet's raw cuts), n bins of
    10 GeV; bin centre = position;
  - first 20% excluded: bins [0, floor(0.2 n)) (the group's current rule; the 15 Dec report used 10%);
  - local maximum: a scan bin j with Z_j >= 2 and Z_j >= Z of its scan-bin neighbours (j-1, j+1 when they are scan
    bins); then, in decreasing Z, a local maximum is kept only if no kept maximum of the same histogram lies within
    2 bins (so kept maxima are >= 3 bins apart);
  - also_in_MC: BumpNet's Z on the MC expectation >= 2 in at least one of bins j-1, j, j+1;
  - data/MC +-2 bins: sum of data over bins j-2..j+2 (inside the window) / sum of MC over the same bins;
  - same-mass partners: other listed excesses whose position is within +-2 bins (+-20 GeV) and whose mass is built
    from the same object types, with e = mu (lepton) and j = b (jet), as in the paper's GAA (arXiv:2501.05603 §4.2).
    Partners in the SAME category are different mass combinations of the same events (correlated); partners in a
    different category share no events (our categories fix the exact object counts).

    python make_excess_list.py PREDICTIONS.npz DATA_cropped.root MC_cropped.root OUTDIR
"""
import csv
import hashlib
import json
import math
import os
import re
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import uproot  # noqa: E402

NPZ, DATA_ROOT, MC_ROOT, OUT = sys.argv[1:5]
ZMIN, EXCL, MINSEP, TOL = 2.0, 0.2, 3, 2
BLUE, ORANGE, INK, INK2, GRID = '#257de0', '#f47230', '#191919', '#666666', '#d9d9d9'


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


P = np.load(NPZ, allow_pickle=True)
names = [str(n) if str(n).startswith('ROI_') else 'ROI_' + str(n) for n in P['names']]  # ROOT key names (BumpNet's loader drops 'ROI_')
edges = [np.asarray(e, float) for e in P['edges']]
data = [np.asarray(x, float) for x in P['data']]
mc = [np.asarray(x, float) for x in P['mc']]
mc_err = [np.asarray(x, float) for x in P['mc_err']]
z_data = [np.asarray(x, float) for x in P['z_data']]
z_mc = [np.asarray(x, float) for x in P['z_mc']]
N = len(names)

SYM = {'e': 'e', 'm': 'mu', 'j': 'j', 'b': 'b'}


def parse(name):
    m = re.fullmatch(r'(?:ROI_)?mass_([a-z0-9]+)_cat_(\d+)ex_(\d+)mx_(\d+)jx_(\d+)bx_width_10\.0', name)
    objs = m.group(1)
    ne, nm, nj, nbj = (int(m.group(k)) for k in range(2, 6))
    toks = re.findall(r'([embj])(\d)', objs)
    in_mass = ' + '.join(f'{SYM[t]}{int(i) + 1}' for t, i in toks)
    typ = ''.join(sorted({'e': 'l', 'm': 'l', 'j': 'j', 'b': 'j'}[t] for t, _ in toks))
    plain = f'{ne}e {nm}mu {nj}j {nbj}b'
    compact = ' '.join(['e'] * ne + ['mu'] * nm + ['j'] * nj + ['b'] * nbj)
    cat = f'{ne}ex_{nm}mx_{nj}jx_{nbj}bx'
    return objs, cat, plain, compact, in_mass, typ


rows = []
for i, n in enumerate(names):
    nb = len(data[i])
    e0 = int(math.floor(EXCL * nb))
    z = z_data[i]
    cand = []
    for j in range(e0, nb):
        if z[j] < ZMIN:
            continue
        if j - 1 >= e0 and z[j - 1] > z[j]:
            continue
        if j + 1 < nb and z[j + 1] > z[j]:
            continue
        cand.append(j)
    kept = []
    for j in sorted(cand, key=lambda t: -z[t]):
        if all(abs(j - k) >= MINSEP for k in kept):
            kept.append(j)
    objs, cat, plain, compact, in_mass, typ = parse(n)
    for j in kept:
        lo, hi = max(0, j - 2), min(nb, j + 3)
        d2, m2 = data[i][lo:hi].sum(), mc[i][lo:hi].sum()
        zm1 = z_mc[i][max(0, j - 1):min(nb, j + 2)]
        rows.append({
            'histogram': n, 'mass_objects_code': objs, 'category_code': cat,
            'final_state': plain, 'final_state_compact': compact, 'objects_in_mass': in_mass,
            'object_types_gaa': typ,
            'position_gev': round(float((edges[i][j] + edges[i][j + 1]) / 2), 3),
            'bin_low_gev': round(float(edges[i][j]), 3), 'bin_high_gev': round(float(edges[i][j + 1]), 3),
            'local_z': round(float(z[j]), 3),
            'relative_position': round(j / nb, 3),
            'bin_index_in_window': j, 'n_bins_window': nb, 'first_scanned_bin_index': e0,
            'window_low_gev': round(float(edges[i][0]), 3), 'window_high_gev': round(float(edges[i][-1]), 3),
            'at_scan_start': bool(j == e0),
            'data_count_bin': int(round(data[i][j])), 'mc_expected_bin': round(float(mc[i][j]), 3),
            'mc_stat_err_bin': round(float(mc_err[i][j]), 3),
            'mc_z_same_bin': round(float(z_mc[i][j]), 3), 'mc_z_max_pm1bin': round(float(zm1.max()), 3),
            'also_in_MC': bool(zm1.max() >= ZMIN),
            'data_pm2bins': int(round(d2)), 'mc_pm2bins': round(float(m2), 3),
            'data_over_mc_pm2bins': round(float(d2 / m2), 3) if m2 > 0 else None,
            'mc_relerr_pm2bins': round(float(np.sqrt((mc_err[i][lo:hi] ** 2).sum()) / m2), 3) if m2 > 0 else None,
            '_i': i, '_j': j})

rows.sort(key=lambda r: (-r['local_z'], r['histogram'], r['position_gev']))
for k, r in enumerate(rows, 1):
    r['excess_id'] = f'X{k:03d}'
for r in rows:
    par = [s for s in rows if s is not r and s['object_types_gaa'] == r['object_types_gaa']
           and abs(s['position_gev'] - r['position_gev']) <= TOL * 10 + 1e-6]
    r['same_mass_same_type_ids'] = ';'.join(s['excess_id'] for s in par)
    r['n_same_mass_same_type'] = len(par)
    r['n_same_mass_same_type_other_category'] = len({s['category_code'] for s in par
                                                     if s['category_code'] != r['category_code']})

COLS = ['excess_id', 'histogram', 'final_state', 'final_state_compact', 'objects_in_mass', 'object_types_gaa',
        'position_gev', 'bin_low_gev', 'bin_high_gev', 'local_z', 'relative_position', 'also_in_MC',
        'mc_z_same_bin', 'mc_z_max_pm1bin', 'data_over_mc_pm2bins', 'mc_relerr_pm2bins', 'data_pm2bins',
        'mc_pm2bins', 'data_count_bin', 'mc_expected_bin', 'mc_stat_err_bin', 'same_mass_same_type_ids',
        'n_same_mass_same_type', 'n_same_mass_same_type_other_category', 'at_scan_start', 'bin_index_in_window',
        'first_scanned_bin_index', 'n_bins_window', 'window_low_gev', 'window_high_gev', 'mass_objects_code',
        'category_code']
os.makedirs(f'{OUT}/histograms', exist_ok=True)
os.makedirs(f'{OUT}/plots', exist_ok=True)
with open(f'{OUT}/excesses.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    for r in rows:
        w.writerow({c: r[c] for c in COLS})

# ---- per-histogram CSVs, cross-check against the ROOT files, exact ROOT copies, plots
fd, fm = uproot.open(DATA_ROOT), uproot.open(MC_ROOT)
hist_idx = sorted({r['_i'] for r in rows})
exc_by_hist = {i: [r for r in rows if r['_i'] == i] for i in hist_idx}
check = {'n_histograms': len(hist_idx), 'max_abs_diff_data': 0.0, 'max_abs_diff_mc': 0.0, 'max_abs_diff_mc_err': 0.0,
         'edges_equal': True}
hist_meta = {}
copy_path = f'{OUT}/histograms/excess_histograms_exact_copies.root'
fout = uproot.recreate(copy_path)
for i in hist_idx:
    n = names[i]
    e, nb = edges[i], len(data[i])
    e0 = int(math.floor(EXCL * nb))
    hd, hm = fd[n], fm[n]
    de, dv = hd.axis().edges(), hd.values()
    me, mv, mvar = hm.axis().edges(), hm.values(), hm.variances()
    sd = int(np.where(np.isclose(de, e[0]))[0][0])
    sm = int(np.where(np.isclose(me, e[0]))[0][0])
    ok = np.allclose(de[sd:sd + nb + 1], e) and np.allclose(me[sm:sm + nb + 1], e)
    check['edges_equal'] &= bool(ok)
    check['max_abs_diff_data'] = max(check['max_abs_diff_data'], float(np.abs(dv[sd:sd + nb] - data[i]).max()))
    check['max_abs_diff_mc'] = max(check['max_abs_diff_mc'], float(np.abs(mv[sm:sm + nb] - mc[i]).max()))
    check['max_abs_diff_mc_err'] = max(check['max_abs_diff_mc_err'],
                                       float(np.abs(np.sqrt(mvar[sm:sm + nb]) - mc_err[i]).max()))
    fout[f'data/{n}'] = hd
    fout[f'mc/{n}'] = hm
    exc_j = {r['_j']: r['excess_id'] for r in exc_by_hist[i]}
    fn = f'{n}.csv'
    with open(f'{OUT}/histograms/{fn}', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['bin_low_gev', 'bin_high_gev', 'data_count', 'mc_expected', 'mc_stat_err', 'z_bumpnet_data',
                    'z_bumpnet_mc', 'excluded_first20pct', 'listed_excess_id'])
        for j in range(nb):
            w.writerow([f'{e[j]:.1f}', f'{e[j + 1]:.1f}', int(round(data[i][j])), f'{mc[i][j]:.6g}',
                        f'{mc_err[i][j]:.6g}', f'{z_data[i][j]:.4f}', f'{z_mc[i][j]:.4f}', int(j < e0),
                        exc_j.get(j, '')])
    hist_meta[n] = {'csv': f'histograms/{fn}', 'plot': f'plots/{n}.png', 'window_gev': [float(e[0]), float(e[-1])],
                    'n_bins_window': nb, 'n_bins_excluded': e0,
                    'excess_ids': [r['excess_id'] for r in exc_by_hist[i]],
                    'data_delivered_range_gev': [float(de[0]), float(de[-1])],
                    'mc_delivered_range_gev': [float(me[0]), float(me[-1])]}

    # plot
    c = (e[:-1] + e[1:]) / 2
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 6.2), sharex=True, gridspec_kw={'height_ratios': [3, 2]})
    for a in (a1, a2):
        a.axvspan(e[0], e[e0], color=GRID, alpha=0.6, lw=0)
        a.grid(color=GRID, lw=0.5)
        for s in ('top', 'right'):
            a.spines[s].set_visible(False)
    a1.fill_between(e, np.r_[mc[i] - mc_err[i], 0], np.r_[mc[i] + mc_err[i], 0], step='post', color=ORANGE,
                    alpha=0.25, lw=0)
    a1.step(e, np.r_[mc[i], mc[i][-1]], where='post', color=ORANGE, lw=1.5, label='MC expectation (± MC stat.)')
    a1.errorbar(c, data[i], yerr=np.sqrt(np.clip(data[i], 0, None)), fmt='o', ms=2.5, color=BLUE, lw=0.8,
                label='data')
    a1.set_yscale('log')
    a1.set_ylabel('events / 10 GeV', color=INK)
    a2.plot(c, z_data[i], color=BLUE, lw=1.5, label='BumpNet Z on data')
    a2.plot(c, z_mc[i], color=ORANGE, lw=1.2, ls='--', label='BumpNet Z on MC')
    a2.axhline(2, color=INK2, lw=0.8, ls=':')
    for r in exc_by_hist[i]:
        for a in (a1, a2):
            a.axvline(r['position_gev'], color=INK2, lw=0.6, alpha=0.6)
        a2.annotate(f"{r['excess_id']}  Z={r['local_z']:.2f}", (r['position_gev'], r['local_z']),
                    xytext=(4, 4), textcoords='offset points', fontsize=7, color=INK)
    a2.set_ylabel('predicted local Z', color=INK)
    a2.set_xlabel('invariant mass [GeV]', color=INK)
    a1.legend(fontsize=8, frameon=False)
    a2.legend(fontsize=8, frameon=False, loc='upper right')
    objs, cat, plain, compact, in_mass, typ = parse(n)
    a1.set_title(f'{plain}:  m({in_mass})    grey band = first 20% (not scanned)', fontsize=10, color=INK)
    fig.tight_layout()
    fig.savefig(f'{OUT}/plots/{n}.png', dpi=110)
    plt.close(fig)
fout.close()

for r in rows:
    r.pop('_i'), r.pop('_j')
src = {'predictions_npz': {'file': os.path.basename(NPZ), 'sha256': sha256(NPZ)},
       'data_root': {'file': os.path.basename(DATA_ROOT), 'sha256': sha256(DATA_ROOT)},
       'mc_root': {'file': os.path.basename(MC_ROOT), 'sha256': sha256(MC_ROOT)},
       'exact_copies_root': {'file': 'histograms/excess_histograms_exact_copies.root', 'sha256': sha256(copy_path)}}
summary = {'n_histograms_scanned': N, 'n_excesses': len(rows), 'n_histograms_with_excess': len(hist_idx),
           'n_also_in_MC': sum(r['also_in_MC'] for r in rows),
           'n_with_cross_category_partner': sum(r['n_same_mass_same_type_other_category'] > 0 for r in rows),
           'n_at_scan_start': sum(r['at_scan_start'] for r in rows),
           'z_bins': {f'{a}-{b}': sum(a <= r['local_z'] < b for r in rows) for a, b in ((2, 3), (3, 4), (4, 5), (5, 99))},
           'cross_check_vs_root': check}
json.dump({'definitions': __doc__, 'summary': summary, 'sources': src, 'excesses': rows, 'histograms': hist_meta},
          open(f'{OUT}/excesses.json', 'w'), indent=1)
print(json.dumps({'summary': summary, 'sources': src}, indent=1))
