"""Step 1 numbers per mass: selected events, negative weights, final-state shares, peak position and width.
    python step1_signal.py RAWDIR OUT.json     (RAWDIR holds build/ and event_sums/)"""
import glob
import json
import re
import sys

import numpy as np
import uproot

R, out = sys.argv[1], {}
RID = {500: 43165, 800: 43225}
H0, H1 = 'mass_m0m1_cat_0ex_2mx_0jx_0bx', 'mass_m0m1_cat_0ex_2mx_1jx_0bx'


def one(d, H):
    k = [x for x in d if re.search(H + r'(_|$)', x)]
    assert len(k) == 1, k
    return d[k[0]]


def width68(v):
    """narrowest range holding 68% of the weight, and the central 16-84% range; positions interpolated inside bins"""
    c = np.r_[0, np.cumsum(v) / v.sum()]
    e = np.arange(len(v) + 1) * 10.0
    keep = np.r_[True, np.diff(c) > 0]
    q = lambda p: np.interp(p, c[keep], e[keep])  # noqa: E731
    lo = np.linspace(0, 0.32, 3201)
    w = q(lo + 0.68) - q(lo)
    j = int(np.argmin(w))
    return {'narrowest68_gev': float(w[j]), 'narrowest68_from_to': [float(q(lo[j])), float(q(lo[j] + 0.68))],
            'central68_gev': float(q(.84) - q(.16)), 'central68_from_to': [float(q(.16)), float(q(.84))]}


for M, rid in RID.items():
    rep = json.load(open(glob.glob(f'{R}/build/*MA-{M}_*report.json')[0]))
    ev = [json.load(open(p)) for p in sorted(glob.glob(f'{R}/event_sums/record{rid}_*.json'))]
    ntot = sum(e['all_events']['n_events'] for e in ev)
    sw = sum(e['all_events']['sum_genweight'] for e in ev)
    r = {'n_generated': ntot, 'sum_genweight': sw,
         'n_negative_genweight': sum(e['all_events']['n_genweight_negative'] for e in ev),
         'n_selected': sum(e['selected_five_flag_union']['n_events'] for e in ev),
         'selected_sumw_fraction': sum(e['selected_five_flag_union']['sum_genweight_x_l1prefire'] for e in ev) / sw,
         'population': rep['final_state_population_before_prune']}
    f = uproot.open(glob.glob(f'{R}/build/*MA-{M}_*nopeakcut*.root')[0])
    diag = rep['versions']['nopeakcut']['per_histogram']
    for tag, H in (('0jet', H0), ('1jet', H1)):
        n = [k for k in f.keys(cycle=False) if re.search(H + r'(_|$)', k)]
        assert len(n) == 1, n
        v = f[n[0]].values()
        j = int(np.argmax(v))
        half = np.nonzero(v >= v[j] / 2)[0]
        r[tag] = {'hist': n[0], 'n_simulated': one(diag, H)['n_raw_entries'], 'sum_w': float(v.sum()),
                  'efficiency': float(v.sum() / sw), 'n_negative_bins': int((v < 0).sum()), 'peak_bin_gev': j * 10 + 5.0,
                  'fwhm_bins': int(half[-1] - half[0] + 1), **width68(np.clip(v, 0, None)),
                  'share_within_20gev': float(v[j - 2:j + 3].sum() / v.sum()),
                  'share_within_50gev': float(v[j - 5:j + 6].sum() / v.sum()),
                  'counts_around_peak_as_percent': {str(b * 10 + 5): round(100 * float(v[b] / v.sum()), 2)
                                                    for b in range(j - 6, j + 7)}}
    r['CHECKPOINT'] = {'at_least_1000_simulated': r['0jet']['n_simulated'] >= 1000,
                       'peak_within_30gev': abs(r['0jet']['peak_bin_gev'] - M) <= 30}
    out[M] = r
json.dump(out, open(sys.argv[2], 'w'), indent=1)
print(json.dumps(out, indent=1))
