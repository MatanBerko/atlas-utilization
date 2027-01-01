"""Independent checks from the saved arrays and the delivered CSV files (own code, no BumpNet).  python check_numbers.py RESULTS_DIR DELIVERIES_ROOT NORMALISATION_TABLE.csv"""
import csv, math, re, sys
import numpy as np
R, O, NT = sys.argv[1:]; M = np.load(f'{R}/mc_lq_scan.npz', allow_pickle=True); F = lambda x: np.asarray(x, float)
MAIN, ARI = f'{O}/BumpNet_CMS2016_delivery_2027-01-01', f'{O}/BumpNet_CMS2016_for_Ariel_2027-01-01'; rd = lambda p: list(csv.DictReader(open(p)))
def z_own(d, b):
    """likelihood-ratio Z of a 1-bin Gaussian at every bin; maximum found by bisection of the derivative; only where there is an excess (else nan)"""
    n = len(b); x = np.arange(n); s = np.exp(-.5 * (x[None] - x[:, None]) ** 2); s /= s.sum(1, keepdims=True); f = lambda m: (d * s / (b + m[:, None] * s)).sum(1) - 1
    up = f(np.zeros(n)) > 0; lo, hi = np.zeros(n), np.full(n, d.sum() + 1.)
    for _ in range(70): m = (lo + hi) / 2; g = f(m) > 0; lo, hi = np.where(g, m, lo), np.where(g, hi, m)
    q = 2 * ((d * np.log1p(lo[:, None] * s / b)).sum(1) - lo); return np.where(up, np.sqrt(np.clip(q, 0, None)), np.nan)
B, G, IX, C = M['background'], M['signal'], M['index'], M['counts']; w = [0, 0, 0.]
for t in range(len(B)):
    if G[t].any(): z = z_own(F(B[t]) + F(G[t]), F(B[t])); k = np.isfinite(z); w[0] += 1; w[1] += k.sum(); w[2] = max(w[2], np.abs(z - F(M['zlr_template'][t]))[k & (z > .1)].max(initial=0))
print(f'Z_LR, own calculation against BumpNet code: {w[0]} unfluctuated templates, {w[1]} bins with an excess, largest difference {w[2]:.2g} (Z above 0.1)')
w = [0, 0, 0.]; sel = [i for i, (t, k) in enumerate(IX) if k == 0]
for i in sel: z = z_own(F(C[i]), F(B[IX[i][0]])); k = np.isfinite(z) & (z > .1); w[0] += 1; w[1] += k.sum(); w[2] = max(w[2], np.abs(z - F(M['zlr_pe'][i]))[k].max(initial=0))
print(f'   and {w[0]} pseudo-experiments, {w[1]} bins, largest difference {w[2]:.2g}')
# draws: totals of the pseudo-experiments against their templates
p = np.array([(F(C[i]).sum() - (F(B[t]) + F(G[t])).sum()) / math.sqrt((F(B[t]) + F(G[t])).sum()) for i, (t, _) in enumerate(IX)]); print(f'pseudo-experiment totals: mean pull {p.mean():+.3f}, width {p.std():.3f} (expected 0 and 1)')
t0 = {(int(s), int(h)): t for t, (s, h) in enumerate(zip(M['sample'], M['hist']))}; byt = {}
for i, (t, k) in enumerate(IX): byt.setdefault(t, {})[k] = i
print('draws shared between samples of the same histogram:', sum(np.array_equal(C[byt[t][0]], C[byt[t0[0, h]][0]]) for (s, h), t in t0.items() if s in (1, 2, 3)), 'of', sum(s in (1, 2, 3) for s, _ in t0), 'equal (equality is possible only by chance)')
# cross section: events selected = sigma x L x efficiency; sigma and L typed here from the publication table, not from the files
SIG, L = {500: .51467, 700: .064736, 1000: .005441}, 16.393; N = {r['sample']: r for r in rd(NT)}; es = rd(f'{sys.path[0]}/../tables/expected_significance.csv')
for m in SIG:
    r = N[f'LQToBMu_M-{m}_pair']; exp = SIG[m] * 1000 * L * float(r['sum_w_selected']) / float(r['sum_genWeight']); cat = {}
    for q in es:
        if int(q['lq_mass']) == m: k = re.search(r'_cat_(.*)_width', q['histogram']).group(1); cat[k] = max(cat.get(k, 0), float(q['lq_total']))
    print(f'LQ {m}: sigma x L = {SIG[m] * 1000 * L:.1f} events; after the selection {exp:.1f} expected, table {float(r["expected_yield_selected_with_applied_scale"]):.1f}; in the final states with a smooth curve {sum(cat.values()):.1f} ({sum(cat.values()) / exp:.1%})')
    print('    templates used: LQ in window + outside = total for', sum(abs(float(q['lq_in_window']) + float(q['lq_below']) + float(q['lq_above']) - float(q['lq_total'])) < 1e-3 * float(q['lq_total']) + 1e-9 for q in es if int(q['lq_mass']) == m), 'histograms')
# the delivered CSV files against each other and the arrays
for part in ('1_data', '2_MC', *(f'3_LQ_on_MC/{m}_GeV' for m in SIG)):
    ix = {r['histogram_name']: r for r in rd(f'{MAIN}/{part}/INDEX.csv')}; best = {}
    for r in rd(f'{MAIN}/{part}/Z_values_per_bin.csv'):
        if r['excluded'] == 'no' and float(r['bumpnet_Z']) > best.get(r['histogram'], (-99,))[0]: best[r['histogram']] = (float(r['bumpnet_Z']), int(r['bin_low_GeV']) + 5)
    assert set(ix) == set(best) and all(abs(best[n][0] - float(r['max_Z'])) < 6e-4 and best[n][1] == int(r['position_GeV']) for n, r in ix.items())
    print(part, len(ix), 'histograms, max Z >= 3/4/5:', [sum(v[0] >= t for v in best.values()) for t in (3, 4, 5)], 'INDEX = per-bin file')
# detection table = Ariel's results where both exist
det = {(r['LQ_mass'], r['histogram_name']): r for r in rd(f'{MAIN}/3_LQ_on_MC/detection_rate.csv')}; both = [(r, det[r['LQ_mass_GeV'], r['histogram_name']]) for r in rd(f'{ARI}/results.csv') if (r['LQ_mass_GeV'], r['histogram_name']) in det]
assert all(a['N_of_100_with_Z_5_or_more'] == b['found_of_100_with_LQ'] and a['median_Z'] == b['median_Z'] for a, b in both); print("detection table and Ariel's results agree for", len(both), 'common entries')
d1 = {r['histogram_name']: r for r in rd(f'{MAIN}/1_data/INDEX.csv')}; x = [r for r in rd(f'{ARI}/results.csv') if r['sample'] == 'data']; assert all(abs(float(r['Z']) - float(d1[r['histogram_name']]['max_Z'])) < 6e-3 for r in x); print("Ariel's data rows equal part 1:", len(x))
