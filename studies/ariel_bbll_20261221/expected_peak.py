#!/usr/bin/env python
"""Window B for the 100-draw study (22 Dec 2026): each histogram's expected signal peak, computed exactly as the
16 Dec 'best-histogram' definition (../lq_injection_data_20261216/scripts/inject_data.py, expected() with k = 1,
bfloor = 0; helpers zbin / max_in_used from its lq_common.py):
  window on data + expected signal with the same processing as bumpnet_bbll.py (rightmost highest bin on, crop,
  BumpNet's apply_histogram_cuts with the run's raw cuts); per bin Z = sqrt(2[(s+b) ln(1+s/b) - s]) with
  s = expected signal, b = observed data count (bins with b = 0 skipped); expected peak = bin centre of the maximum
  over bins [floor(0.1 n), n). Window B = expected peak +-20 GeV (+-2 bins); window A = nominal LQ mass +-20 GeV.
BumpNet's code is imported read only (apply_histogram_cuts only; no network).

    python expected_peak.py --bumpnet DIR --config RUN.yaml --inputs expected_inputs.npz --out expected_peak.json
"""
import argparse
import json
import sys

import numpy as np
import yaml

ap = argparse.ArgumentParser()
ap.add_argument('--bumpnet', required=True)
ap.add_argument('--config', required=True)
ap.add_argument('--inputs', required=True)
ap.add_argument('--out', required=True)
a = ap.parse_args()
sys.dont_write_bytecode = True
sys.path.insert(0, a.bumpnet)
sys.path.insert(0, f'{a.bumpnet}/ml_scripts')
from utilities.data_loading import apply_histogram_cuts  # noqa: E402

RAW_CUTS = {'min_num_bins': 25, 'min_total_events': 100, 'min_num_events': 1.0, 'min_first_last_drop': 10,
            'skipped_bins': 0.0}
EXCL = 0.1
raw_cuts = yaml.safe_load(open(a.config))['raw_cuts']
assert all(raw_cuts[k] == RAW_CUTS[k] for k in ('min_num_bins', 'min_total_events', 'min_num_events',
                                                 'min_first_last_drop')), raw_cuts
FS = {'ee_bb': ('e', '2ex_0mx_0jx_2bx'), 'mumu_bb': ('m', '0ex_2mx_0jx_2bx')}
HISTS = ('l0b0', 'l1b1', 'l0b1', 'l1b0')
edges = np.linspace(0, 10000, 1001)
cent = 0.5 * (edges[:-1] + edges[1:])


def process(v, name):            # = bumpnet_bbll.process
    m = np.max(v)
    start = int(np.nonzero(v == m)[0][-1])
    nz = np.nonzero(v[start:] != 0)[0]
    end = start + int(nz[-1]) + 1
    win, reason = apply_histogram_cuts(RAW_CUTS, name, v[start:end].copy())
    if win is None:
        return None, reason
    s0, last = win
    return (start + int(s0), start + int(last)), ''


def zbin(s, b):                  # = lq_common.zbin
    s, b = np.asarray(s, float), np.asarray(b, float)
    z = np.full(len(s), np.nan)
    ok = b > 0
    sp = np.clip(s[ok], 0, None)
    z[ok] = np.sqrt(np.clip(2 * ((sp + b[ok]) * np.log1p(sp / b[ok]) - sp), 0, None))
    return z


def max_in_used(z):              # = lq_common.max_in_used
    n = len(z)
    e0 = int(np.floor(EXCL * n))
    zz = np.where(np.isfinite(z[e0:]), z[e0:], -np.inf)
    j = int(np.argmax(zz))
    return float(zz[j]), e0 + j


inp = np.load(a.inputs)
res = {'definition': __doc__, 'cases': {}}
for fs, (lep, cat) in FS.items():
    for mass in (500, 700):
        for c in HISTS:
            name = f"ROI_mass_{c.replace('l', lep)}_cat_{cat}_width_10.0"
            d = inp[f'{fs}|{c}|data']
            s = inp[f'{fs}|M{mass}|{c}|signal']
            w, why = process(d + s, name)
            assert w is not None, (fs, mass, c, why)
            st, en = w
            mz, j = max_in_used(zbin(s[st:en], d[st:en]))
            pk = float(cent[st + j])
            res['cases'][f'{fs}|M{mass}|{c}'] = {
                'name': name, 'window_gev': [float(edges[st]), float(edges[en])],
                'expected_peak_gev': pk, 'expected_maxZ_asimov_ESTIMATE': mz,
                'window_B_gev': [pk - 20, pk + 20], 'window_A_gev': [mass - 20.0, mass + 20.0],
                'signal_highest_bin_gev': float(cent[int(np.argmax(s))]),
                'expected_signal_total': float(s.sum())}
            print(fs, mass, c, json.dumps(res['cases'][f'{fs}|M{mass}|{c}']), flush=True)
open(a.out, 'w').write(json.dumps(res, indent=1))
