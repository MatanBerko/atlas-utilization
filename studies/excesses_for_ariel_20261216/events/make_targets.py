"""Target windows for the event-level extraction (16 Dec 2026): for every listed excess, the excess bin +- 1 bin
(three 10 GeV bins), with the observed data count per bin from the delivered histograms (the number the extraction
must reproduce exactly).

    python make_targets.py results/excesses.csv results/histograms OUT/targets.json
"""
import csv
import json
import sys

EXC, HDIR, OUT = sys.argv[1:4]
targets = {}
for r in csv.DictReader(open(EXC)):
    h = r['histogram']
    rows = list(csv.DictReader(open(f'{HDIR}/{h}.csv')))
    j = int(r['bin_index_in_window'])
    t = targets.setdefault(h, {'bins': {}, 'excesses': []})
    t['excesses'].append({'excess_id': r['excess_id'], 'bin_low_gev': float(r['bin_low_gev'])})
    for k in (j - 1, j, j + 1):
        if 0 <= k < len(rows):
            lo = float(rows[k]['bin_low_gev'])
            b = t['bins'].setdefault(f'{lo:.1f}', {'bin_low_gev': lo, 'bin_high_gev': float(rows[k]['bin_high_gev']),
                                                   'data_count': int(rows[k]['data_count']), 'excess_ids': []})
            b['excess_ids'].append(r['excess_id'])
n_bins = sum(len(t['bins']) for t in targets.values())
n_ev = sum(b['data_count'] for t in targets.values() for b in t['bins'].values())
json.dump({'n_histograms': len(targets), 'n_bins': n_bins, 'expected_entries': n_ev, 'targets': targets},
          open(OUT, 'w'), indent=1)
print(len(targets), 'histograms', n_bins, 'bins', n_ev, 'expected (event, histogram) entries',
      'min bin low', min(b['bin_low_gev'] for t in targets.values() for b in t['bins'].values()))
