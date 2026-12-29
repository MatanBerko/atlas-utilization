"""Follow-up numbers for REPORT.md. python followup.py RESULTS_DIR SMOOTHED_14DEC_ARRAYS_DIR"""
import csv, json, sys
import numpy as np
res, d = sys.argv[1:]
R = [r for r in csv.DictReader(open(f'{res}/kept_fraction_per_histogram.csv'))]
F = lambda r, k: float(r[k])
print('smoothing noise / signal: median %.4f, max %.4f' % tuple(f([F(r, 'noise') for r in R if r['noise'] != 'nan']) for f in (np.median, np.max)))
for v in ('Z3w1', 'Z5w1', 'Z3w3', 'Z5w3'):
    q = [r for r in R if r['version'] == v and r['kept'] != 'nan']
    k = np.array([F(r, 'kept') for r in q]); b = np.array([F(r, 'B_window') / (5 if v[-1] == '1' else 13) for r in q]); s = [F(r, 'S_window') for r in q]
    for t, m in (('background < 10 per bin', b < 10), ('10-100', (b >= 10) & (b < 100)), ('>= 100', b >= 100)):
        print(v, t, 'n', m.sum(), 'median kept %.2f (range %.2f..%.2f)' % (np.median(k[m]), k[m].min(), k[m].max()) if m.any() else '')
    print(v, 'kept > 0.5:', int((k > .5).sum()), 'of', len(k), '| signal events in window %d-%d, median %d' % (min(s), max(s), np.median(s)), '| Z with matching width: median %.1f' % np.median([F(r, 'Z_matched') for r in q]))
print('problems', sorted({(r['histogram'], r['problem'], r['version']) for r in R if r['problem']}))
a = {k: np.load(f'{d}/{k}.npy', allow_pickle=True) for k in ('names', 'background', 'bin_edges')}
ix = {str(np.ravel(n)[0]): i for i, n in enumerate(a['names'])}
L = [x for x in json.load(open(f'{res}/step0.json'))['mc']['leftover_after_list_mean_gt1'] if x['used_in_training']]
rat, cv = [], []
for x in L:
    i = ix[x['hist']]; e = np.asarray(a['bin_edges'][i], float); B = np.asarray(a['background'][i], float); j = int(np.searchsorted(e, x['mass']) - 1)
    rat.append(B[j] / x['content']); cv.append(B[j] / x['mean'])
print(len(L), 'leftover MC spikes in training ranges,', len({x['hist'] for x in L}), 'histograms; curve/spike: median %.2f max %.2f; curve/mean of neighbours: median %.2f, 16-84%% %.2f-%.2f' % (np.median(rat), max(rat), np.median(cv), *np.percentile(cv, [16, 84])))
z = json.load(open(f'{res}/numbers.json'))['step2']
print('step 2: Z against curve %.1f-%.1f, median %.2f; 26 Dec median %.2f; >=3: %d' % (min(x['Z_data_vs_curve'] for x in z), max(x['Z_data_vs_curve'] for x in z), np.median([x['Z_data_vs_curve'] for x in z]), np.median([x['Z_26Dec'] for x in z]), sum(x['Z_data_vs_curve'] >= 3 for x in z)))
