"""Independent final check of the delivery (does not import make_delivery.py). Recomputes everything from the run's npz.

    python verify_delivery.py NEW.npz NOT_SCANNED_RAW.csv OUTDIR
"""
import csv
import glob
import hashlib
import os
import re
import sys

import numpy as np
from PIL import Image

NPZ, FAILED, OUT = sys.argv[1:4]
ok = True


def check(w, c):
    global ok
    ok &= bool(c)
    print(('PASS  ' if c else 'FAIL  ') + w)


P = np.load(NPZ, allow_pickle=True)
R = {str(n): (np.asarray(e, float), np.asarray(d, float), np.asarray(z, float))
     for n, e, d, z in zip(P['names'], P['edges'], P['data'], P['z_data'])}
ix = list(csv.DictReader(open(f'{OUT}/INDEX.csv')))
pngs = [os.path.relpath(p, OUT) for p in glob.glob(f'{OUT}/all_histograms/*/*.png')]
check(f'plots {len(pngs)} = scanned {len(R)} = INDEX rows {len(ix)}', len(pngs) == len(R) == len(ix))
check('INDEX names and files are exactly the scanned set and the plots',
      {r['histogram_name'] for r in ix} == set(R) and {r['file'] for r in ix} == set(pngs))
check('all plots 1600 x 1000', all(Image.open(f'{OUT}/{p}').size == (1600, 1000) for p in pngs))
W = dict(e='electron', m='muon', j='jet', b='b-jet')
S = dict(e='e', m='mu', j='j', b='b')
bad = []
for r in ix:
    n = r['histogram_name']
    e, d, z = R[n]
    nb = len(d)
    s = int(0.2 * nb + 1e-9)
    k = max(range(s, nb), key=lambda j: z[j])
    objs, *c = re.match(r'mass_(\w+)_cat_(\d)ex_(\d)mx_(\d)jx_(\d)bx', n).groups()
    p = re.findall(r'([emjb])(\d)', objs)
    fs = ' + '.join(f"{q} {w}{'s' if int(q) > 1 else ''}" for q, w in zip(c, W.values()) if q != '0')
    t = [f'{W[a]} {int(b) + 1}' for a, b in p]
    mass = 'mass of ' + (t[0] if len(t) == 1 else ', '.join(t[:-1]) + ' and ' + t[-1])
    fd = f'{c[0]}e_{c[1]}mu_{c[2]}j_{c[3]}b'
    want = dict(final_state=fs, mass=mass, max_Z=f'{z[k]:.3f}', position_GeV=f'{(e[k] + e[k + 1]) / 2:.0f}',
                scanned_from_GeV=f'{e[s]:.0f}', scanned_to_GeV=f'{e[-1]:.0f}', window_from_GeV=f'{e[0]:.0f}',
                window_to_GeV=f'{e[-1]:.0f}', n_bins=str(nb), n_bins_scanned=str(nb - s), n_events=f'{d.sum():.0f}',
                file=f"all_histograms/{fd}/{fd}__mass_{'_'.join(S[a] + str(int(b) + 1) for a, b in p)}.png")
    bad += [(n, q, r[q], v) for q, v in want.items() if r[q] != v]
check(f'every INDEX value recomputed from the run output ({len(bad)} differ)', not bad)
print(*bad[:10], sep='\n') if bad else None
zz = [float(r['max_Z']) for r in ix]
check('INDEX sorted, ranks 1..N', zz == sorted(zz, reverse=True) and [int(r['rank']) for r in ix] == list(range(1, len(ix) + 1)))
md = [ln.split(' | ') for ln in open(f'{OUT}/INDEX.md') if re.match(r'\| \d', ln)]
check('INDEX.md rows match INDEX.csv', len(md) == len(ix) and all(
    m[1] == f"{float(R[r['histogram_name']][2][int(0.2 * int(r['n_bins']) + 1e-9):].max()):.2f}" and m[2] == r['position_GeV']
    and r['file'] in m[9] and r['histogram_name'] in m[10] for m, r in zip(md, ix)))


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


D = f'{OUT}/highest_local_excesses'
hx = list(csv.DictReader(open(f'{D}/INDEX.csv')))
want = [r for r in ix if R[r['histogram_name']][2][int(0.2 * int(r['n_bins']) + 1e-9):].max() >= 3]
check(f'highest_local_excesses: {len(want)} plots with max Z >= 3, matching index',
      [h['histogram_name'] for h in hx] == [r['histogram_name'] for r in want]
      and set(os.listdir(D)) == {h['file'] for h in hx} | {'INDEX.csv'})
check('copies byte-identical to the originals', all(sha(f"{D}/{h['file']}") == sha(f"{OUT}/{h['original_file']}") for h in hx))
check('copy names carry rank and Z', all(h['file'].startswith(f"{int(h['rank']):02d}_Z{float(h['max_Z']):.2f}_") for h in hx))
seen, diff = {}, 0
for r in csv.DictReader(open(f'{OUT}/data/bumpnet_values_per_bin.csv')):
    n = r['histogram']
    j = seen[n] = seen.get(n, -1) + 1
    e, d, z = R[n]
    diff += not (float(r['bin_low_GeV']) == e[j] and float(r['bin_high_GeV']) == e[j + 1] and float(r['data_count']) == d[j]
                 and abs(float(r['bumpnet_Z']) - z[j]) < 5.1e-5 and (r['excluded'] == 'yes') == (j < int(0.2 * len(d) + 1e-9)))
check(f'per-bin table: {sum(v + 1 for v in seen.values())} rows, {diff} differ',
      diff == 0 and {n: v + 1 for n, v in seen.items()} == {n: len(v[1]) for n, v in R.items()})
fa = {r['histogram']: r['bumpnet_reason'] for r in csv.DictReader(open(FAILED))}
check(f'not_scanned.csv = the run\'s list ({len(fa)})',
      {r['histogram']: r['bumpnet_reason'] for r in csv.DictReader(open(f'{OUT}/data/not_scanned.csv'))} == fa)
print('ALL PASSED' if ok else 'FAILED')
sys.exit(not ok)
