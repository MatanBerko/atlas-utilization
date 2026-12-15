"""Analysis of the first real-data BumpNet scan (15 Dec 2026): per-histogram maxima, local excesses, the paper's
Global Analysis Algorithm (GAA, arXiv:2501.05603 §4.2), background expectation from the pseudo-experiments, the
smooth-MC restriction, tables and plots. Reads search_predict.py's npz only.

Definitions
  - window: the data histogram's bins (search_predict.py); n bins, 10 GeV each; position = bin centre (GeV);
  - first 10% excluded: bins [0, floor(0.1 n)); scan bins U = [floor(0.1 n), n);
  - max Z, its position: maximum of BumpNet's predicted Z over U;
  - local excess: each maximal run of consecutive bins in U with Z > 5, recorded at its highest bin;
  - flag: max Z > 5.
GAA (paper §4.2; our implementation choices marked *):
  1. seeds: flagged histograms, taken in decreasing max Z (*);
  2. family of a seed: the seed + every other flagged histogram, not yet in an earlier family (*), whose max-Z
     position is within +-2 bins (+-20 GeV) of the seed's;
  3. object type: in the mass name (e.g. 'e0m1b0'), e/m -> lepton 'l', j/b -> jet 'j'; the type combination is the
     sorted multiset ('e0b0' -> 'jl', 'm0m1' -> 'll'). Members whose combination differs from the family's majority are
     dropped; a tie is broken in favour of the seed's combination (*);
  4. correlation: our categories ('_cat_<N>ex_<N>mx_<N>jx_<N>bx') are exclusive in object counts, so histograms of
     different categories share no events; histograms of the SAME category (different mass combinations of the same
     events) are correlated. There are no inclusive selections in our names. Keep the highest max Z per category;
  5. a family survives with >= 2 histograms left.
Smooth-MC restriction (the LQ report's spike diagnostic, diagnose_bonly.py): with b = MC expectation in the window,
  spike_i = max(b_i,0) / median(max(b_{i-3..i+3 without i},0)) (inf if that median is 0 and b_i > 0);
  irregular bin: b_i <= 0 or spike_i >= 3.
  - bin level (used for the rerun): a scan bin is 'smooth' if no irregular bin lies within +-3 bins of it; maxima,
    excesses and the GAA are then taken over smooth scan bins only (data, MC and pseudo-experiments alike);
  - histogram level (LQ report's 'regular window'): no bin b <= 0 in the window and max spike over U < 3.

    python analyze_search.py search_predictions.npz OUTDIR
"""
import collections
import csv
import json
import math
import os
import re
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LogNorm  # noqa: E402
import numpy as np  # noqa: E402

P = np.load(sys.argv[1], allow_pickle=True)
OUT = sys.argv[2]
os.makedirs(f'{OUT}/results', exist_ok=True)
os.makedirs(f'{OUT}/plots', exist_ok=True)
THR, TOL_GEV, EXCL = 5.0, 20.0, 0.1
BLUE, ORANGE, INK, INK2, GRID = '#257de0', '#f47230', '#191919', '#666666', '#d9d9d9'
LOG = json.loads(str(P['log']))

names = [str(n) for n in P['names']]
N = len(names)
edges = [np.asarray(e, float) for e in P['edges']]
cent = [(e[:-1] + e[1:]) / 2 for e in edges]
nb = [len(c) for c in cent]
e0 = [int(math.floor(EXCL * n)) for n in nb]
data = [np.asarray(x, float) for x in P['data']]
mc = [np.asarray(x, float) for x in P['mc']]
mc_err = [np.asarray(x, float) for x in P['mc_err']]
z_data = [np.asarray(x, float) for x in P['z_data']]
z_mc = [np.asarray(x, float) for x in P['z_mc']]
b_data = [np.asarray(x, float) for x in P['b_data']]
z_pe = P['z_pe']
NPE = z_pe.shape[0]


def parse(name):
    m = re.fullmatch(r'(?:ROI_)?mass_([a-z0-9]+)_cat_(\w+?)_width_10\.0', name)
    objs, cat = m.group(1), m.group(2)
    letters = re.findall(r'[a-z]', objs)
    typ = ''.join(sorted({'e': 'l', 'm': 'l', 'j': 'j', 'b': 'j'}[c] for c in letters))
    return objs, cat, typ


OBJ, CAT, TYP = zip(*[parse(n) for n in names])


def short(i):
    return f'{OBJ[i]} {CAT[i]}'


# ---- smooth-MC masks
def irregular(b):
    n = len(b)
    bc = np.clip(b, 0, None)
    med3 = np.array([np.median(np.r_[bc[max(0, i - 3):i], bc[i + 1:i + 4]]) for i in range(n)])
    spike = np.where(med3 > 0, bc / np.where(med3 > 0, med3, 1), np.where(b > 0, np.inf, 0))
    return (b <= 0) | (spike >= 3), spike


SMOOTH, HIST_REGULAR, N_IRREG = [], [], []
for i in range(N):
    irr, spike = irregular(mc[i])
    near = np.convolve(irr.astype(int), np.ones(7, int), mode='same') > 0
    used = np.zeros(nb[i], bool)
    used[e0[i]:] = True
    SMOOTH.append(used & ~near)
    HIST_REGULAR.append(bool((mc[i] <= 0).sum() == 0 and np.max(spike[e0[i]:]) < 3))
    N_IRREG.append(int(irr[e0[i]:].sum()))


def scan(z, i, mask=None):
    """max Z, its bin, and the local excesses (> THR) over the scan bins (optionally restricted to mask)."""
    m = np.zeros(nb[i], bool)
    m[e0[i]:] = True
    if mask is not None:
        m &= mask
    if not m.any():
        return -np.inf, -1, []
    zz = np.where(m, z, -np.inf)
    k = int(np.argmax(zz))
    exc, run = [], []
    for j in range(nb[i] + 1):
        if j < nb[i] and m[j] and z[j] > THR:
            run.append(j)
        elif run:
            jj = max(run, key=lambda t: z[t])
            exc.append((jj, float(z[jj])))
            run = []
    return float(zz[k]), k, exc


def gaa(maxz, pos):
    """paper §4.2 GAA on one set of histograms (maxz, pos in GeV, per histogram index). Returns dict."""
    flagged = [i for i in range(N) if maxz[i] > THR]
    order = sorted(flagged, key=lambda i: -maxz[i])
    claimed, fams = set(), []
    for s in order:
        if s in claimed:
            continue
        mem = [s] + [j for j in order if j != s and j not in claimed and abs(pos[j] - pos[s]) <= TOL_GEV + 1e-6]
        claimed.update(mem)
        cnt = collections.Counter(TYP[j] for j in mem)
        top = max(cnt.values())
        maj = TYP[s] if cnt[TYP[s]] == top else sorted(t for t, c in cnt.items() if c == top)[0]
        tie = sum(1 for c in cnt.values() if c == top) > 1
        typed = [j for j in mem if TYP[j] == maj]
        best = {}
        for j in typed:
            if CAT[j] not in best or maxz[j] > maxz[best[CAT[j]]]:
                best[CAT[j]] = j
        kept = sorted(best.values(), key=lambda j: -maxz[j])
        fams.append({'seed': s, 'pos': float(pos[s]), 'members_before': mem, 'majority_type': maj, 'type_tie': tie,
                     'after_type': typed, 'kept': kept, 'survives': len(kept) >= 2})
    surv = [f for f in fams if f['survives']]
    return {'n_flagged': len(flagged), 'n_candidate_families': len(fams),
            'n_candidate_families_ge2': sum(len(f['members_before']) >= 2 for f in fams),
            'n_families_after': len(surv), 'n_hist_after': sum(len(f['kept']) for f in surv),
            'families': fams, 'flagged': flagged}


def scan_set(zlist, mask=False):
    mz, pk, ex = [], [], []
    for i in range(N):
        a, k, e = scan(zlist[i], i, SMOOTH[i] if mask else None)
        mz.append(a); pk.append(k); ex.append(e)
    pos = [cent[i][pk[i]] if pk[i] >= 0 else np.nan for i in range(N)]
    return np.array(mz), np.array(pk), np.array(pos), ex


res = {'label': 'VERIFIED BY RUNNING', 'job_log': {k: v for k, v in LOG.items() if k != 'raw_cuts'},
       'raw_cuts': LOG['raw_cuts'], 'n_scanned': N, 'n_pe': NPE,
       'n_hist_regular_LQdef': int(sum(HIST_REGULAR)),
       'smooth_scan_bin_fraction': float(sum(s.sum() for s in SMOOTH) / sum(nb[i] - e0[i] for i in range(N)))}
S = {}
for var, mask in (('all', False), ('smooth', True)):
    d = scan_set(z_data, mask)
    m = scan_set(z_mc, mask)
    S[var] = {'data': d, 'mc': m, 'gaa_data': gaa(d[0], d[2]), 'gaa_mc': gaa(m[0], m[2])}
    pes, pe_g = [], []
    for p in range(NPE):
        zp = [np.asarray(z_pe[p, i], float) for i in range(N)]
        s = scan_set(zp, mask)
        pes.append(s)
        pe_g.append(gaa(s[0], s[2]))
    S[var]['pe'] = pes
    S[var]['gaa_pe'] = pe_g

    def stat(key):
        v = np.array([g[key] for g in pe_g], float)
        return {'mean': float(v.mean()), 'std': float(v.std(ddof=1)), 'min': int(v.min()), 'max': int(v.max()),
                'median': float(np.median(v))}

    nexc = lambda ex: int(sum(len(e) for e in ex))  # noqa: E731
    res[var] = {
        'data': {k: S[var]['gaa_data'][k] for k in ('n_flagged', 'n_candidate_families', 'n_candidate_families_ge2',
                                                     'n_families_after', 'n_hist_after')} | {'n_local_excesses': nexc(d[3])},
        'mc': {k: S[var]['gaa_mc'][k] for k in ('n_flagged', 'n_candidate_families', 'n_candidate_families_ge2',
                                                 'n_families_after', 'n_hist_after')} | {'n_local_excesses': nexc(m[3])},
        'pe': {k: stat(k) for k in ('n_flagged', 'n_candidate_families', 'n_candidate_families_ge2',
                                     'n_families_after', 'n_hist_after')},
        'pe_frac_with_ge1_family_after': float(np.mean([g['n_families_after'] >= 1 for g in pe_g])),
        'pe_frac_flagged_ge_data': float(np.mean([g['n_flagged'] >= S[var]['gaa_data']['n_flagged'] for g in pe_g])),
        'pe_frac_families_ge_data': float(np.mean([g['n_families_after'] >= S[var]['gaa_data']['n_families_after']
                                                   for g in pe_g])),
    }
    res[var]['pe']['n_local_excesses'] = {'mean': float(np.mean([nexc(s[3]) for s in pes])),
                                          'std': float(np.std([nexc(s[3]) for s in pes], ddof=1))}

# per-histogram PE flag rates (all scan bins): anywhere, and within +-2 bins of the data's max-Z bin
pe_mz = np.array([S['all']['pe'][p][0] for p in range(NPE)])     # (P, N)
pe_pk = np.array([S['all']['pe'][p][1] for p in range(NPE)])
d_mz, d_pk, d_pos, d_ex = S['all']['data']
m_mz, m_pk, m_pos, m_ex = S['all']['mc']
pe_rate = (pe_mz > THR).mean(0)
pe_rate_here = ((pe_mz > THR) & (np.abs(pe_pk - d_pk[None, :]) <= 2)).mean(0)


def hist_row(i):
    k = d_pk[i]
    lo, hi = max(0, k - 2), min(nb[i], k + 3)
    return {'name': names[i], 'objects': OBJ[i], 'category': CAT[i], 'type': TYP[i],
            'window_GeV': [float(edges[i][0]), float(edges[i][-1])], 'n_bins': nb[i], 'first_scan_bin': e0[i],
            'data_maxZ': round(float(d_mz[i]), 3), 'data_pos_GeV': float(d_pos[i]), 'data_bin': int(k),
            'rel_pos': round(float(k / nb[i]), 3), 'bins_after_cut': int(k - e0[i]),
            'data_excesses': [(float(cent[i][j]), round(z, 2)) for j, z in d_ex[i]],
            'mc_Z_same_bin': round(float(z_mc[i][k]), 3),
            'mc_maxZ_pm2': round(float(np.max(z_mc[i][max(e0[i], k - 2):k + 3])), 3),
            'mc_maxZ': round(float(m_mz[i]), 3), 'mc_pos_GeV': float(m_pos[i]),
            'data_over_mc_pm2bins': round(float(data[i][lo:hi].sum() / mc[i][lo:hi].sum()), 3)
            if mc[i][lo:hi].sum() > 0 else None,
            'data_pm2bins': float(data[i][lo:hi].sum()), 'mc_pm2bins': round(float(mc[i][lo:hi].sum()), 2),
            'mc_relerr_pm2bins': round(float(np.sqrt((mc_err[i][lo:hi] ** 2).sum()) / mc[i][lo:hi].sum()), 3)
            if mc[i][lo:hi].sum() > 0 else None,
            'pe_flag_rate': float(pe_rate[i]), 'pe_flag_rate_within_pm2bins': float(pe_rate_here[i]),
            'smooth_at_maxZ_bin': bool(SMOOTH[i][k]), 'hist_regular_LQdef': HIST_REGULAR[i],
            'n_irregular_scan_bins': N_IRREG[i], 'mc_passes_raw_cuts_own': bool(P['mc_own_pass'][i])}


rows = [hist_row(i) for i in range(N)]
with open(f'{OUT}/results/per_histogram.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    for r in rows:
        w.writerow({k: (json.dumps(v) if isinstance(v, (list, tuple)) else v) for k, v in r.items()})


def fam_json(g):
    return [{'seed': names[f['seed']], 'pos_GeV': f['pos'], 'majority_type': f['majority_type'], 'type_tie': f['type_tie'],
             'members_before': [names[j] for j in f['members_before']], 'after_type': [names[j] for j in f['after_type']],
             'kept': [names[j] for j in f['kept']], 'survives': f['survives']} for f in g['families']]


res['data_families_all'] = fam_json(S['all']['gaa_data'])
res['mc_families_all'] = fam_json(S['all']['gaa_mc'])
res['data_families_smooth'] = fam_json(S['smooth']['gaa_data'])
res['mc_families_smooth'] = fam_json(S['smooth']['gaa_mc'])
res['pe_counts_per_pe'] = {var: [{k: g[k] for k in ('n_flagged', 'n_families_after', 'n_hist_after')}
                                 for g in S[var]['gaa_pe']] for var in ('all', 'smooth')}
# where PE families sit (all bins)
pe_fam_pos = [f['pos'] for g in S['all']['gaa_pe'] for f in g['families'] if f['survives']]
pe_fam_rel = [d_pk_rel for g, p in zip(S['all']['gaa_pe'], range(NPE)) for f in g['families'] if f['survives']
              for d_pk_rel in [float(S['all']['pe'][p][1][f['seed']] / nb[f['seed']])]]
res['pe_families_all_positions'] = {'n': len(pe_fam_pos), 'pos_GeV_quantiles_10_50_90':
                                    [float(np.percentile(pe_fam_pos, q)) for q in (10, 50, 90)] if pe_fam_pos else None,
                                    'seed_rel_pos_quantiles_10_50_90':
                                    [float(np.percentile(pe_fam_rel, q)) for q in (10, 50, 90)] if pe_fam_rel else None}
# relative-position profile of flags
for who, (mz, pk) in (('data', (d_mz, d_pk)), ('mc', (m_mz, m_pk))):
    fl = [i for i in range(N) if mz[i] > THR]
    res[f'{who}_flag_relpos'] = {'n': len(fl), 'rel_pos_lt_0p2': sum(pk[i] / nb[i] < 0.2 for i in fl),
                                 'within_2_bins_of_cut': sum(pk[i] - e0[i] <= 2 for i in fl)}
pe_rel = (pe_pk / np.array(nb)[None, :])[pe_mz > THR]
res['pe_flag_relpos'] = {'mean_per_pe': float((pe_mz > THR).sum() / NPE),
                         'share_rel_pos_lt_0p2': float((pe_rel < 0.2).mean()),
                         'share_within_2_bins_of_cut': float(((pe_pk - np.array(e0)[None, :]) <= 2)[pe_mz > THR].mean())}

# ---- tables (markdown)
L = []
L.append('## Counts (all scan bins / smooth-MC scan bins only)\n')
L.append('| | data | MC as is | pseudo-exp. mean ± sd [min-max] | data | MC as is | pseudo-exp. mean ± sd [min-max] |')
L.append('|---|---|---|---|---|---|---|')
for key, lab in (('n_flagged', 'flagged histograms (max Z > 5), before GAA'),
                 ('n_candidate_families', 'candidate families (seed groups, any size)'),
                 ('n_candidate_families_ge2', 'candidate families with >= 2 members (before type/correlation)'),
                 ('n_families_after', 'families surviving the GAA'),
                 ('n_hist_after', 'histograms in surviving families')):
    cells = []
    for var in ('all', 'smooth'):
        pe = res[var]['pe'][key]
        cells += [str(res[var]['data'][key]), str(res[var]['mc'][key]),
                  f"{pe['mean']:.2f} ± {pe['std']:.2f} [{pe['min']}-{pe['max']}]"]
    L.append(f'| {lab} | ' + ' | '.join(cells) + ' |')
cells = []
for var in ('all', 'smooth'):
    pe = res[var]['pe']['n_local_excesses']
    cells += [str(res[var]['data']['n_local_excesses']), str(res[var]['mc']['n_local_excesses']),
              f"{pe['mean']:.2f} ± {pe['std']:.2f}"]
L.append('| local excesses above 5 (all histograms) | ' + ' | '.join(cells) + ' |')
L.append('')
for var in ('all', 'smooth'):
    L.append(f"- {var}: share of pseudo-experiments with >= as many flags as the data: "
             f"{res[var]['pe_frac_flagged_ge_data']:.2f}; with >= as many surviving families: "
             f"{res[var]['pe_frac_families_ge_data']:.2f}; with >= 1 surviving family: "
             f"{res[var]['pe_frac_with_ge1_family_after']:.2f}")


def fam_table(g, title, zarr, posarr, pkarr):
    L.append(f'\n## {title}\n')
    for f in g['families']:
        if len(f['members_before']) < 2 and not f['survives']:
            continue
        L.append(f"- seed **{short(f['seed'])}** at {f['pos']:.0f} GeV (max Z {zarr[f['seed']]:.1f}); majority type "
                 f"`{f['majority_type']}`{' (tie, seed type)' if f['type_tie'] else ''}; "
                 f"{len(f['members_before'])} before -> {len(f['after_type'])} after type -> {len(f['kept'])} after "
                 f"correlation: **{'SURVIVES' if f['survives'] else 'dropped'}**")
        for j in f['members_before']:
            tag = 'kept' if j in f['kept'] else ('dropped: type' if j not in f['after_type'] else 'dropped: same category')
            L.append(f"  - {short(j)} [{TYP[j]}]: Z {zarr[j]:.1f} @ {posarr[j]:.0f} GeV, rel. pos. "
                     f"{pkarr[j] / nb[j]:.2f}, bins after cut {pkarr[j] - e0[j]} ({tag})")


fam_table(S['all']['gaa_data'], 'Data: GAA families with >= 2 candidates (all scan bins)', d_mz, d_pos, d_pk)
fam_table(S['all']['gaa_mc'], 'MC as is: GAA families with >= 2 candidates (all scan bins)', m_mz, m_pos, m_pk)
sd = S['smooth']['data']
fam_table(S['smooth']['gaa_data'], 'Data: GAA families with >= 2 candidates (smooth-MC scan bins only)', sd[0], sd[2], sd[1])

in_fam = {j for f in S['all']['gaa_data']['families'] if f['survives'] for j in f['kept']}
L.append('\n## Data flags not in a surviving family (all scan bins)\n')
L.append('| histogram | type | window (GeV) | position (GeV) | rel. pos. | bins after 10% cut | data Z | MC Z same bin | MC max Z ±2 bins | data/MC ±2 bins | MC rel. err ±2 bins | PE flag rate (anywhere / ±2 bins) | smooth MC there |')
L.append('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for i in sorted(S['all']['gaa_data']['flagged'], key=lambda i: -d_mz[i]):
    if i in in_fam:
        continue
    r = rows[i]
    L.append(f"| {short(i)} | {TYP[i]} | {r['window_GeV'][0]:.0f}-{r['window_GeV'][1]:.0f} | {r['data_pos_GeV']:.0f} | "
             f"{r['rel_pos']:.2f} | {r['bins_after_cut']} | {r['data_maxZ']:.1f} | {r['mc_Z_same_bin']:.1f} | "
             f"{r['mc_maxZ_pm2']:.1f} | {r['data_over_mc_pm2bins']} | {r['mc_relerr_pm2bins']} | "
             f"{r['pe_flag_rate']:.2f} / {r['pe_flag_rate_within_pm2bins']:.2f} | {'yes' if r['smooth_at_maxZ_bin'] else 'no'} |")
open(f'{OUT}/results/search_tables.md', 'w').write('\n'.join(L) + '\n')

# per-family member details for the report
res['data_family_details'] = []
for f in S['all']['gaa_data']['families']:
    if f['survives']:
        res['data_family_details'].append({'pos_GeV': f['pos'], 'members': [rows[j] for j in f['kept']]})
json.dump(res, open(f'{OUT}/results/search_results.json', 'w'), indent=1, default=float)

# ---- plots
# Fig. 19 style maps
MB = np.geomspace(50, 5000, 21)
ZB = np.array([5, 6, 7, 8, 9, 10, 12, 15, 20, 30, 50, 100, 300])


def hist2(posz):
    h = np.zeros((len(MB) - 1, len(ZB) - 1))
    for pos, z in posz:
        if z > THR:
            a = np.clip(np.searchsorted(MB, pos) - 1, 0, len(MB) - 2)
            b = np.clip(np.searchsorted(ZB, z, side='right') - 1, 0, len(ZB) - 2)
            h[a, b] += 1
    return h


def maps(var, fname):
    def before(mz, pos):
        return [(pos[i], mz[i]) for i in range(N)]

    def after(g, mz, pos):
        return [(pos[j], mz[j]) for f in g['families'] if f['survives'] for j in f['kept']]

    Sd, Sm = S[var]['data'], S[var]['mc']
    panels = [('data', hist2(before(Sd[0], Sd[2])), hist2(after(S[var]['gaa_data'], Sd[0], Sd[2]))),
              ('MC as is', hist2(before(Sm[0], Sm[2])), hist2(after(S[var]['gaa_mc'], Sm[0], Sm[2])))]
    hb = sum(hist2(before(s[0], s[2])) for s in S[var]['pe']) / NPE
    ha = sum(hist2(after(g, s[0], s[2])) for s, g in zip(S[var]['pe'], S[var]['gaa_pe'])) / NPE
    panels.append((f'pseudo-experiment average ({NPE})', hb, ha))
    fig, axs = plt.subplots(3, 2, figsize=(11, 11), sharex=True, sharey=True)
    vmax = max(p[1].max() for p in panels)
    for r, (lab, hb_, ha_) in enumerate(panels):
        for c, (h, when) in enumerate(((hb_, 'before GAA'), (ha_, 'after GAA'))):
            ax = axs[r, c]
            hm = np.ma.masked_where(h <= 0, h)
            im = ax.pcolormesh(MB, np.arange(len(ZB)), hm.T, cmap='Blues', norm=LogNorm(vmin=0.01, vmax=max(vmax, 1)),
                               edgecolors='white', linewidth=0.5)
            for a in range(h.shape[0]):
                for b in range(h.shape[1]):
                    if h[a, b] > 0:
                        v = h[a, b]
                        ax.text(math.sqrt(MB[a] * MB[a + 1]), b + 0.5, f'{v:.0f}' if v == int(v) else f'{v:.2f}',
                                ha='center', va='center', fontsize=6, color=INK if v < 0.3 * vmax else 'white')
            ax.set_xscale('log')
            ax.set_title(f'{lab}: {when} (total {h.sum():.4g})', fontsize=9, color=INK)
            ax.set_yticks(np.arange(len(ZB)))
            ax.set_yticklabels([str(z) for z in ZB], fontsize=7)
            if r == 2:
                ax.set_xlabel('mass position of the max predicted Z (GeV)')
            if c == 0:
                ax.set_ylabel('BumpNet max predicted Z')
    fig.colorbar(im, ax=axs, shrink=0.5, label='number of histograms')
    fig.suptitle(f'{N} histograms, first 10% of bins excluded' + ('; only smooth-MC bins' if var == 'smooth' else ''),
                 fontsize=10)
    fig.savefig(f'{OUT}/plots/{fname}', dpi=80)
    plt.close(fig)


maps('all', 'fig19_maps_all_bins.png')
maps('smooth', 'fig19_maps_smooth_bins.png')

# PE distributions of counts vs data
fig, axs = plt.subplots(1, 2, figsize=(10, 3.6))
for ax, key, lab in ((axs[0], 'n_flagged', 'flagged histograms (max Z > 5)'),
                     (axs[1], 'n_families_after', 'families surviving the GAA')):
    for var, col, ls in (('all', BLUE, '-'), ('smooth', ORANGE, '-')):
        v = [g[key] for g in S[var]['gaa_pe']]
        ax.hist(v, bins=np.arange(min(v) - 0.5, max(v) + 1.5), histtype='step', color=col, lw=2,
                label=f'pseudo-exp., {var} bins')
        ax.axvline(res[var]['data'][key], color=col, ls='--', lw=2, label=f'data, {var} bins')
    ax.set_xlabel(lab)
    ax.set_ylabel('pseudo-experiments')
    ax.legend(fontsize=7, frameon=False)
fig.tight_layout()
fig.savefig(f'{OUT}/plots/pe_counts_vs_data.png', dpi=80)
plt.close(fig)


# family plots (paper Fig. 18 style)
def fam_plot(fi, f):
    mem = f['kept']
    fig, axs = plt.subplots(3, len(mem), figsize=(4.2 * len(mem), 8), squeeze=False,
                            gridspec_kw={'height_ratios': [2.2, 1, 1.4]})
    for c, j in enumerate(mem):
        k = d_pk[j]
        lo, hi = max(0, k - 25), min(nb[j], k + 26)
        x = cent[j][lo:hi]
        a0, a1, a2 = axs[0, c], axs[1, c], axs[2, c]
        a0.errorbar(x, data[j][lo:hi], yerr=np.sqrt(data[j][lo:hi]), fmt='o', ms=3, color=INK, label='data')
        a0.step(x, mc[j][lo:hi], where='mid', color=ORANGE, lw=2, label='MC (summed SM)')
        a0.plot(x, b_data[j][lo:hi], color=BLUE, lw=1.5, ls='--', label='BumpNet background (on data)')
        a0.set_yscale('log')
        a0.set_title(f'{short(j)}\nmax Z {d_mz[j]:.1f} @ {d_pos[j]:.0f} GeV, rel. pos. {k / nb[j]:.2f}', fontsize=8)
        mcs = np.where(mc[j][lo:hi] > 0, mc[j][lo:hi], np.nan)
        a1.errorbar(x, data[j][lo:hi] / mcs, yerr=np.sqrt(data[j][lo:hi]) / mcs, fmt='o', ms=3, color=INK)
        a1.fill_between(x, 1 - mc_err[j][lo:hi] / mcs, 1 + mc_err[j][lo:hi] / mcs, step='mid', color=ORANGE, alpha=0.3,
                        lw=0, label='MC stat. error')
        a1.axhline(1, color=INK2, lw=0.8)
        a1.set_ylabel('data / MC')
        a1.set_ylim(0, 3)
        a2.plot(x, z_data[j][lo:hi], color=INK, lw=2, label='BumpNet Z on data')
        a2.plot(x, z_mc[j][lo:hi], color=ORANGE, lw=2, label='BumpNet Z on MC')
        a2.axhline(5, color=INK2, ls=':', lw=1)
        a2.set_ylabel('predicted Z')
        a2.set_xlabel('mass (GeV)')
        for ax in (a0, a1, a2):
            ax.axvspan(cent[j][0] - 5, cent[j][e0[j]] - 5, color=GRID, alpha=0.6, lw=0)
            ax.axvline(d_pos[j], color=BLUE, lw=0.8, alpha=0.5)
            ax.set_xlim(x[0] - 5, x[-1] + 5)
        if c == 0:
            a0.legend(fontsize=7, frameon=False)
            a1.legend(fontsize=7, frameon=False)
            a2.legend(fontsize=7, frameon=False)
    fig.suptitle(f'data family {fi + 1} at {f["pos"]:.0f} GeV (type {f["majority_type"]}); grey: excluded first 10%',
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(f'{OUT}/plots/family_{fi + 1}_{int(f["pos"])}GeV.png', dpi=75)
    plt.close(fig)


for fi, f in enumerate([f for f in S['all']['gaa_data']['families'] if f['survives']]):
    fam_plot(fi, f)

print(json.dumps({k: res[k] for k in ('n_scanned', 'n_hist_regular_LQdef', 'smooth_scan_bin_fraction', 'all', 'smooth',
                                      'data_flag_relpos', 'mc_flag_relpos', 'pe_flag_relpos',
                                      'pe_families_all_positions')}, indent=1, default=float))


# ---- extra diagnostics (added after the first run showed 0 data flags and ~110 flags per pseudo-experiment)
# 1. top-15 data histograms by max Z (nothing is flagged; this shows the largest data excesses)
top = sorted(range(N), key=lambda i: -d_mz[i])[:15]
T = ['\n## Top 15 data histograms by predicted max Z (first 10% excluded; none is above 5)\n',
     '| histogram | type | window (GeV) | position (GeV) | rel. pos. | data Z | MC Z same bin | data/MC ±2 bins | MC rel. err ±2 bins | PE flag rate (anywhere / ±2 bins) |',
     '|---|---|---|---|---|---|---|---|---|---|']
for i in top:
    r = rows[i]
    T.append(f"| {short(i)} | {TYP[i]} | {r['window_GeV'][0]:.0f}-{r['window_GeV'][1]:.0f} | {r['data_pos_GeV']:.0f} | "
             f"{r['rel_pos']:.2f} | {r['data_maxZ']:.2f} | {r['mc_Z_same_bin']:.2f} | {r['data_over_mc_pm2bins']} | "
             f"{r['mc_relerr_pm2bins']} | {r['pe_flag_rate']:.2f} / {r['pe_flag_rate_within_pm2bins']:.2f} |")
# 2. MC statistical noise relative to Poisson: effective weight w = err^2 / content (1 = unweighted Poisson-like)
weff = []
for i in range(N):
    sl = slice(e0[i], nb[i])
    ok = mc[i][sl] > 0
    weff.append(float(np.median(mc_err[i][sl][ok] ** 2 / mc[i][sl][ok])) if ok.any() else np.nan)
weff = np.array(weff)
# share of pseudo-experiment flags at a bin (+-2) where the MC itself (no fluctuation) already has predicted Z > 3
near_mc = []
for p in range(NPE):
    for i in np.nonzero(pe_mz[p] > THR)[0]:
        k = pe_pk[p, i]
        near_mc.append(bool(np.max(z_mc[i][max(e0[i], k - 2):k + 3]) > 3))
reg = np.array(HIST_REGULAR)
diag = {
    'top15_data_maxZ': [(names[i], round(float(d_mz[i]), 3), float(d_pos[i])) for i in top],
    'data_maxZ_quantiles_0_50_90_99_100': [float(np.percentile(d_mz, q)) for q in (0, 50, 90, 99, 100)],
    'data_maxZ_all_bins_incl_first10pct_max': float(max(np.max(z) for z in z_data)),
    'n_data_maxZ_gt_4': int((d_mz > 4).sum()), 'n_data_maxZ_gt_3': int((d_mz > 3).sum()),
    'mc_maxZ_quantiles_0_50_90_100': [float(np.percentile(m_mz, q)) for q in (0, 50, 90, 100)],
    'pe_maxZ_quantiles_0_50_90_100': [float(np.percentile(pe_mz, q)) for q in (0, 50, 90, 100)],
    'mc_effective_weight_median_over_histograms': float(np.nanmedian(weff)),
    'mc_effective_weight_quantiles_10_50_90': [float(np.nanpercentile(weff, q)) for q in (10, 50, 90)],
    'n_hist_weff_gt_2': int((weff > 2).sum()),
    'pe_flag_rate_by_weff': {lab: {'n_hist': int(m.sum()), 'pe_flag_rate': float(pe_rate[m].mean()) if m.any() else None}
                             for lab, m in (('weff_lt_1p5', weff < 1.5), ('weff_1p5_to_5', (weff >= 1.5) & (weff < 5)),
                                            ('weff_ge_5', weff >= 5))},
    'share_pe_flags_where_mc_itself_Z_gt3_pm2': float(np.mean(near_mc)),
    'regular_hist_LQdef': {'n': int(reg.sum()), 'pe_flag_rate': float(pe_rate[reg].mean()),
                           'data_flags': int((d_mz[reg] > THR).sum()), 'mc_flags': int((m_mz[reg] > THR).sum())},
    'expected_flags_at_eval_rate_0p12pct': round(0.0012 * N, 2),
}
res['diagnostics'] = diag
json.dump(res, open(f'{OUT}/results/search_results.json', 'w'), indent=1, default=float)
open(f'{OUT}/results/search_tables.md', 'a').write('\n'.join(T) + '\n')
print(json.dumps(diag, indent=1, default=float))

# 3. plots: max-Z distributions; PE flag rate vs MC effective weight; an illustration
fig, axs = plt.subplots(1, 2, figsize=(11, 3.8))
bins = np.arange(-1, 16.5, 0.5)
axs[0].hist(pe_mz.ravel(), bins=bins, weights=np.full(pe_mz.size, 1 / NPE), histtype='step', color=INK2, lw=2,
            label=f'pseudo-experiments (average of {NPE})')
axs[0].hist(m_mz, bins=bins, histtype='step', color=ORANGE, lw=2, label='MC as is')
axs[0].hist(d_mz, bins=bins, histtype='step', color=BLUE, lw=2, label='data')
axs[0].axvline(5, color=INK2, ls=':')
axs[0].set_xlabel('BumpNet max predicted Z per histogram (first 10% excluded)')
axs[0].set_ylabel('histograms')
axs[0].legend(fontsize=8, frameon=False)
axs[1].scatter(weff, pe_rate, s=10, color=BLUE)
axs[1].set_xscale('log')
axs[1].set_xlabel('MC effective weight per event, median over scan bins (err² / content)')
axs[1].set_ylabel('pseudo-experiment flag rate (max Z > 5)')
fig.tight_layout()
fig.savefig(f'{OUT}/plots/maxz_distributions_and_mc_weight.png', dpi=80)
plt.close(fig)

ix = [top[0], int(np.argmax(pe_rate))]
fig, axs = plt.subplots(2, 2, figsize=(11, 6.5), gridspec_kw={'height_ratios': [2, 1.3]})
for c, i in enumerate(ix):
    k = d_pk[i] if c == 0 else int(np.bincount(pe_pk[:, i][pe_mz[:, i] > THR]).argmax())
    lo, hi = max(0, k - 30), min(nb[i], k + 31)
    x = cent[i][lo:hi]
    pe0 = np.asarray(P['pe_counts'][0, i], float)
    axs[0, c].errorbar(x, data[i][lo:hi], yerr=np.sqrt(data[i][lo:hi]), fmt='o', ms=3, color=BLUE, label='data')
    axs[0, c].errorbar(x, mc[i][lo:hi], yerr=mc_err[i][lo:hi], fmt='s', ms=3, color=ORANGE, label='MC expectation ± MC stat.')
    axs[0, c].step(x, pe0[lo:hi], where='mid', color=INK2, lw=1, label='pseudo-experiment 0')
    axs[0, c].set_yscale('log')
    axs[0, c].set_title(f'{short(i)}\n' + ('highest data max Z' if c == 0 else 'highest pseudo-experiment flag rate')
                        + f' (data {d_mz[i]:.2f}; PE rate {pe_rate[i]:.2f}; MC eff. weight {weff[i]:.1f})', fontsize=8)
    axs[1, c].plot(x, z_data[i][lo:hi], color=BLUE, lw=2, label='Z on data')
    axs[1, c].plot(x, z_mc[i][lo:hi], color=ORANGE, lw=2, label='Z on MC as is')
    axs[1, c].plot(x, np.asarray(z_pe[0, i], float)[lo:hi], color=INK2, lw=1, label='Z on pseudo-exp. 0')
    axs[1, c].axhline(5, color=INK2, ls=':')
    axs[1, c].set_xlabel('mass (GeV)')
    axs[1, c].set_ylabel('predicted Z')
    for ax in axs[:, c]:
        if lo < e0[i]:
            ax.axvspan(cent[i][lo] - 5, cent[i][e0[i]] - 5, color=GRID, alpha=0.6, lw=0)
    axs[0, c].legend(fontsize=7, frameon=False)
    axs[1, c].legend(fontsize=7, frameon=False)
fig.tight_layout()
fig.savefig(f'{OUT}/plots/examples_top_data_and_top_pe.png', dpi=80)
plt.close(fig)
