"""Results of the A->mumu injection.   python analyze_hh.py RUN_DIR STEP1_JSON OUT_DIR
Definitions (per histogram; P = highest bin of the simulated signal in it; scan = bins [floor(0.2 n), n) of the window):
  found20 / found50   highest Z within P +-2 / +-5 bins (+-20 / +-50 GeV), inside the scan, is > 5
  z_near              that highest Z (+-20 GeV);  range68 = 16-84% of the pseudo-experiments
  distance            |bin of the highest Z of the whole scan - P|, in GeV; distance_near = same with the +-50 GeV maximum
  elsewhere           runs of neighbouring bins with Z > 5 that do not touch P +-20 GeV (also counted for +-50 GeV)
  other histograms    all other scanned histograms with max Z > 5, split by position within +-50 GeV of M_A or not
N50 / N90             first upward crossing, linear interpolation between scanned N; range = 68% of 2000 bootstraps of the PEs
"""
import collections
import csv
import json
import os
import sys

import numpy as np

run, st1, out = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
NS = [0, 5, 10, 20, 30, 50, 75, 100, 150, 200, 300]
LUMI_PB = 16393.0
os.makedirs(out, exist_ok=True)
first = lambda n: int(np.floor(0.2 * n))  # noqa: E731
q = lambda x, p: float(np.quantile(x, p)) if len(x) else float('nan')  # noqa: E731


def crossing(fr, level):
    for a in range(1, len(NS)):
        if fr[a] >= level > fr[a - 1]:
            return NS[a - 1] + (level - fr[a - 1]) / (fr[a] - fr[a - 1]) * (NS[a] - NS[a - 1])
    return float('nan')


rows, summary, keep, otherh = [], {}, {}, collections.defaultdict(collections.Counter)
F = {}
for M in (500, 800):
    for N in NS:
        d = dict(np.load(f'{run}/MA{M}_N{N}.npz', allow_pickle=True))
        names = [str(x) for x in d['names']]
        info = json.loads(str(d['info']))
        npe = info['npe']
        res = {}
        for tag in ('0jet', '1jet'):
            i = names.index(st1[str(M)][tag]['hist'])
            P = int(st1[str(M)][tag]['peak_bin_gev'] // 10)
            z20, z50, pos, posn, els20, els50 = [], [], [], [], [], []
            assert d['passed'][:, i].all()
            for p in range(npe):
                s, z = int(d['start'][p, i]), d['z'][p, i]
                e0 = first(len(z))
                b = s + np.arange(len(z))
                sc = np.arange(len(z)) >= e0
                w2, w5 = sc & (abs(b - P) <= 2), sc & (abs(b - P) <= 5)
                assert w5.sum() == 11, (M, N, tag, p, w5.sum())
                z20.append(z[w2].max()); z50.append(z[w5].max())
                pos.append((b[sc][z[sc].argmax()] - P) * 10); posn.append((b[w5][z[w5].argmax()] - P) * 10)
                hot = np.flatnonzero(sc & (z > 5))
                runs = np.split(b[hot], np.flatnonzero(np.diff(hot) > 1) + 1) if len(hot) else []
                els20.append(sum(not (abs(r - P) <= 2).any() for r in runs))
                els50.append(sum(not (abs(r - P) <= 5).any() for r in runs))
            res[tag] = {k: np.array(v) for k, v in dict(z20=z20, z50=z50, pos=pos, posn=posn, e20=els20, e50=els50).items()}
            keep[(M, N, tag)] = res[tag]
            F[(M, N, tag, 20)] = res[tag]['z20'] > 5
            F[(M, N, tag, 50)] = res[tag]['z50'] > 5
        i0, i1 = (names.index(st1[str(M)][t]['hist']) for t in ('0jet', '1jet'))
        flag = (d['maxz'] > 5) & d['passed']
        cen = d['pos'] * 10 + 5.0
        near = abs(cen - M) <= 50
        oth = flag.copy(); oth[:, [i0, i1]] = False
        for p, i in zip(*np.nonzero(oth)):
            otherh[(M, N)][(names[i], bool(near[p, i]))] += 1
        both = F[(M, N, '0jet', 20)] & F[(M, N, '1jet', 20)] & (abs(res['0jet']['posn'] - res['1jet']['posn'] + 10 * (
            int(st1[str(M)]['0jet']['peak_bin_gev'] // 10) - int(st1[str(M)]['1jet']['peak_bin_gev'] // 10))) <= 20)
        for tag in ('0jet', '1jet'):
            r = res[tag]
            i = i0 if tag == '0jet' else i1
            rows.append({'mass_GeV': M, 'histogram': '2 muons + ' + ('0 jets' if tag == '0jet' else '1 jet'),
                         'N_expected_main_histogram': N, 'N_expected_this_histogram': round(float(d['expected'][i].sum()), 1),
                         'pseudo_experiments': npe, 'expected_peak_GeV': st1[str(M)][tag]['peak_bin_gev'],
                         'found_within_20GeV_percent': 100 * F[(M, N, tag, 20)].mean(),
                         'found_within_50GeV_percent': 100 * F[(M, N, tag, 50)].mean(),
                         'median_Z_within_20GeV': round(q(r['z20'], .5), 2), 'Z_16pct': round(q(r['z20'], .16), 2),
                         'Z_84pct': round(q(r['z20'], .84), 2), 'median_Z_within_50GeV': round(q(r['z50'], .5), 2),
                         'median_distance_highest_Z_GeV': q(abs(r['pos']), .5),
                         'median_distance_highest_Z_within_50GeV_GeV': q(abs(r['posn']), .5),
                         'peaks_above_5_elsewhere_same_histogram_per_try': r['e20'].mean(),
                         'of_these_more_than_50GeV_away_per_try': r['e50'].mean(),
                         'other_histograms_above_5_near_mass_per_try': round(float((oth & near).sum(1).mean()), 2),
                         'other_histograms_above_5_elsewhere_per_try': round(float((oth & ~near).sum(1).mean()), 2),
                         'both_histograms_found_same_mass_percent': 100 * both.mean()})
        summary.setdefault('runs', []).append({k: info[k] for k in ('mass', 'n_expected_main', 'scale_k', 'rows_predicted',
                                               'batch_vs_single_max_dz', 'peak_start_moved', 'cpu_seconds', 'n_signal_hists')}
                                              | ({'CONTROL': info['CONTROL']} if N == 0 else {}))
rng = np.random.default_rng(20261228)
for M in (500, 800):
    for tag in ('0jet', '1jet'):
        for tol in (20, 50):
            A = np.array([F[(M, N, tag, tol)] for N in NS])
            boot = np.array([A[np.arange(len(NS))[:, None], rng.integers(0, A.shape[1], A.shape)].mean(1) for _ in range(2000)])
            r = {}
            for lv in (.5, .9):
                b = np.array([crossing(x, lv) for x in boot]); n = crossing(A.mean(1), lv)
                r[f'N{int(lv * 100)}'] = n
                r[f'N{int(lv * 100)}_range68'] = [float(x) for x in np.nanquantile(b, [.16, .84])] if np.isfinite(b).any() else None
                r[f'N{int(lv * 100)}_bootstraps_not_reached'] = int(np.isnan(b).sum())
            if tag == '0jet':
                eff = st1[str(M)]['0jet']['efficiency']
                r |= {'efficiency_main_histogram': eff, 'A_produced_for_N50': r['N50'] / eff,
                      'xsec_x_BR_pb_for_N50': r['N50'] / eff / LUMI_PB, 'xsec_x_BR_pb_for_N90': r['N90'] / eff / LUMI_PB}
            summary[f'M{M}_{tag}_within{tol}'] = r
summary['other_histograms'] = {f'{M}_{N}': [[*k, c] for k, c in v.most_common(12)] for (M, N), v in otherh.items()}
with open(f'{out}/results.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
json.dump(summary, open(f'{out}/summary.json', 'w'), indent=1, default=float)
np.savez(f'{out}/per_try.npz', **{f'M{M}_N{N}_{t}_{k}': v for (M, N, t), r in keep.items() for k, v in r.items()})
for r in rows:
    print(r['mass_GeV'], r['histogram'][10:], *[round(v, 2) if isinstance(v, float) else v for k, v in list(r.items())[2:]])
print(json.dumps({k: v for k, v in summary.items() if k.startswith('M')}, indent=0))
for k, v in summary['other_histograms'].items():
    print(k, v[:6])
