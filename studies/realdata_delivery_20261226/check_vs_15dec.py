"""STEP 3 checks of the data-only run against the 15 Dec scan (job 5808427). Exits non-zero if one fails.

    python check_vs_15dec.py NEW.npz NOT_SCANNED_RAW.csv OLD_search_predictions.npz OUT_TABLE.csv
"""
import csv
import hashlib
import json
import math
import sys

import numpy as np

NEW, FAILED, OLD, OUT = sys.argv[1:5]
OLD_SHA = '1306fa73a540f386d3a003496fa75f100696d1b097b3f9362f50260ba9096eb2'
EXPECTED_NEW = {'mass_e0e1e2_cat_3ex_0mx_0jx_1bx_width_10.0', 'mass_e0m0b0_cat_2ex_1mx_0jx_1bx_width_10.0',
                'mass_e0m1_cat_1ex_2mx_0jx_1bx_width_10.0'}
ok_all = True


def check(what, ok):
    global ok_all
    ok_all &= bool(ok)
    print(('PASS  ' if ok else 'FAIL  ') + what)


check('15 Dec file SHA-256', hashlib.sha256(open(OLD, 'rb').read()).hexdigest() == OLD_SHA)


def load(p):
    f = np.load(p, allow_pickle=True)
    r = {str(n): (np.asarray(e, float), np.asarray(d, float), np.asarray(z, float))
         for n, e, d, z in zip(f['names'], f['edges'], f['data'], f['z_data'])}
    return r, json.loads(str(f['log'])), f


new, nlog, nf = load(NEW)
old, _, of = load(OLD)
shift = {str(n): int(s) for n, s in zip(of['names'], of['start_shift_bins'])}
failed = list(csv.DictReader(open(FAILED)))
check(f"histograms in file = 313 (is {nlog['n_histograms_in_file']})", nlog['n_histograms_in_file'] == 313)
check(f'scanned = 289 (is {len(new)})', len(new) == 289)
check(f'failed list + scanned = 313, no overlap ({len(failed)} failed)',
      len(failed) + len(new) == 313 and not {r["histogram"] for r in failed} & set(new))
check(f'scanned = the {len(old)} of 15 Dec + the 3 expected ones',
      set(new) - set(old) == EXPECTED_NEW and not set(old) - set(new) and len(old) == 286)
check('network epoch 498, no simulation', nlog['epoch'] == 498 and nlog['simulation_used'] is False)

same = [n for n in old if shift[n] == 0]
moved = [n for n in old if shift[n] > 0]
check(f'185 starts unmoved, 101 moved (are {len(same)}, {len(moved)})', (len(same), len(moved)) == (185, 101))
bad = [n for n in same if not (np.array_equal(new[n][0], old[n][0]) and np.array_equal(new[n][1], old[n][1]))]
check(f'unmoved: identical edges and counts ({len(bad)} differ)', not bad)
dz = max(float(np.abs(new[n][2] - old[n][2]).max()) for n in same if n not in bad)
check(f'unmoved: max |dZ| over all bins = {dz:.2e} < 1e-3', dz < 1e-3)
bad = []
for n in moved:
    k = len(new[n][1]) - len(old[n][1])
    if not (1 <= k <= 5 and k == shift[n] and np.array_equal(new[n][0][k:], old[n][0])
            and np.array_equal(new[n][1][k:], old[n][1])):
        bad.append((n, k))
check(f'moved: only difference in the inputs is 1-5 extra bins on the left ({len(bad)} violate)', not bad)
for b in bad:
    print('      ', b)


def maxz(h):
    e, _, z = h
    e0 = math.floor(0.2 * len(z))
    k = e0 + int(np.argmax(z[e0:]))
    return float(z[k]), float((e[k] + e[k + 1]) / 2), float(e[e0])


rows = []
for n in moved:
    zo, po, so = maxz(old[n])
    zn, pn, sn = maxz(new[n])
    k = shift[n]
    both = max(math.floor(0.2 * len(new[n][2])), k + math.floor(0.2 * len(old[n][2])))
    rows.append([n, k, int(new[n][1][:k].sum()), round(zo, 3), po, round(zn, 3), pn, round(zn - zo, 3), pn != po,
                 so, sn, round(float(np.abs(new[n][2][both:] - old[n][2][both - k:]).max()), 3)])
rows.sort(key=lambda r: -abs(r[7]))
with open(OUT, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['histogram', 'extra_bins_left', 'events_in_extra_bins', 'old_maxZ', 'old_position_GeV', 'new_maxZ',
                'new_position_GeV', 'change_maxZ', 'position_changed', 'old_scan_start_GeV', 'new_scan_start_GeV',
                'largest_abs_dZ_in_common_scanned_bins'])
    w.writerows(rows)
print(f'\nmoved histograms: {len(rows)}; |change of max Z| largest {abs(rows[0][7]):.3f}, median '
      f'{np.median([abs(r[7]) for r in rows]):.3f}, > 0.1 in {sum(abs(r[7]) > 0.1 for r in rows)}, > 0.5 in '
      f'{sum(abs(r[7]) > 0.5 for r in rows)}; position changed in {sum(r[8] for r in rows)}')
for r in rows[:8]:
    print('  ', r)
for t in (3, 4, 5):
    o = {n for n in old if maxz(old[n])[0] >= t}
    q = {n for n in new if maxz(new[n])[0] >= t}
    print(f'max Z >= {t} (20% excluded): old {len(o)}, new {len(q)}; gained {sorted(q - o)}; lost {sorted(o - q)}')
print('the 3 new:', {n: maxz(new[n])[:2] for n in sorted(EXPECTED_NEW)})
print('\nALL CHECKS PASSED' if ok_all else '\nA CHECK FAILED')
sys.exit(not ok_all)
