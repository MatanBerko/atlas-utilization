#!/usr/bin/env python3
"""Window table of the 286 histograms BumpNet scanned on 15 Dec 2026 (job 5808427), from its stored predictions.

For each histogram: object combination, category counts (e, mu, light jets, b-jets), window start/end, number of
bins, and scan_from = the lower edge of the first bin after the excluded first 20% (ceil(0.2 * n_bins) bins).
Usage: python make_hist_windows.py search_predictions.npz hist286.json hist286_windows.csv   (needs numpy)
"""
import csv
import json
import re
import sys

import numpy as np


def main(npz, out_json, out_csv):
    z = np.load(npz, allow_pickle=True)
    rows = []
    for name, e in zip(z['names'], z['edges']):
        e = np.asarray(e)
        nb = len(e) - 1
        m = re.match(r'mass_([a-z0-9]+)_cat_(\d+)ex_(\d+)mx_(\d+)jx_(\d+)bx', str(name))
        rows.append({'name': str(name), 'im': m.group(1), 'ne': int(m.group(2)), 'nm': int(m.group(3)),
                     'nj': int(m.group(4)), 'nb': int(m.group(5)), 'lo': float(e[0]), 'hi': float(e[-1]),
                     'nbins': nb, 'scan_from': float(e[int(np.ceil(0.2 * nb))])})
    json.dump(rows, open(out_json, 'w'))
    with open(out_csv, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['histogram', 'objects_in_mass', 'n_e', 'n_mu', 'n_lightjets', 'n_bjets',
                                          'window_low_gev', 'window_high_gev', 'n_bins', 'scanned_from_gev'])
        w.writeheader()
        for r in sorted(rows, key=lambda r: (r['im'], r['ne'], r['nm'], r['nj'], r['nb'])):
            w.writerow({'histogram': 'ROI_' + r['name'], 'objects_in_mass': r['im'], 'n_e': r['ne'], 'n_mu': r['nm'],
                        'n_lightjets': r['nj'], 'n_bjets': r['nb'], 'window_low_gev': r['lo'],
                        'window_high_gev': r['hi'], 'n_bins': r['nbins'], 'scanned_from_gev': r['scan_from']})
    print(len(rows), 'histograms')


if __name__ == '__main__':
    main(*sys.argv[1:4])
