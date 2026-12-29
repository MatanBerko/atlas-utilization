"""Old (MC-trained) against new (data-trained) network on the same data histograms. Definitions: ../README.md, section 3.
  python compare_networks.py reproduce REFERENCE.npz REPEATED.npz                    exit 1 if they do not agree
  python compare_networks.py compare OLD.npz NEW.npz TRAIN_POOL.txt HELDOUT.txt OUTDIR
Both npz files come from predict_data_only.py. Writes summary.txt, numbers.json, bumps.csv, excesses_17.csv, new_excesses.csv.
"""
import csv, json, os, sys
import numpy as np

CUT, ZMIN, NEAR, NBOOT, SEED, MIN_BUMPS = 0.2, 2.0, 2, 10000, 2026, 20
CONTROL = -0.05     # trained minus held out for a network that never saw data (rehearsal, 29 Dec; README section 3)


def load(p):
    d = np.load(p, allow_pickle=True)
    return {str(n): (np.asarray(e, float), np.asarray(c, float), np.asarray(z, float))
            for n, e, c, z in zip(d['names'], d['edges'], d['data'], d['z_data'])}


def same_input(a, b):
    assert set(a) == set(b), 'different histograms'
    for n in a:
        assert np.array_equal(a[n][0], b[n][0]) and np.array_equal(a[n][1], b[n][1]), f'{n}: different input'


def maxima(z):
    """Bins outside the first 20% that are higher than the bin before and not lower than the bin after."""
    s = int(CUT * len(z))
    left = np.r_[-np.inf, z[:-1]]; right = np.r_[z[1:], -np.inf]
    return [i for i in range(s, len(z)) if z[i] > left[i] and z[i] >= right[i]]


def near(z, i):
    s = int(CUT * len(z)); lo, hi = max(s, i - NEAR), min(len(z), i + NEAR + 1)
    j = lo + int(np.argmax(z[lo:hi])); return float(z[j]), j


if sys.argv[1] == 'reproduce':
    a, b = load(sys.argv[2]), load(sys.argv[3]); same_input(a, b)
    d = max(float(np.max(np.abs(a[n][2] - b[n][2]))) for n in a)
    exact = sum(np.array_equal(a[n][2], b[n][2]) for n in a)
    print(f'26 Dec predictions: {len(a)} histograms, same input; largest difference in Z {d:.1e}; {exact} bit-identical -> '
          f'{"REPRODUCED" if d < 1e-3 and len(a) == 289 else "NOT REPRODUCED"}')
    sys.exit(not (d < 1e-3 and len(a) == 289))

old, new = load(sys.argv[2]), load(sys.argv[3]); same_input(old, new)
pool, held = ({l.strip() for l in open(p) if l.strip()} for p in sys.argv[4:6]); out = sys.argv[6]
assert not pool & held and pool | held <= set(old), 'the lists do not fit the histograms'
group = {n: 'trained' if n in pool else 'held out' if n in held else 'not smoothed' for n in old}
state = {n: n.split('_cat_')[1] for n in old}
mid = lambda n, i: float(old[n][0][i:i + 2].mean())
os.makedirs(out, exist_ok=True); text = []


def say(*x):
    text.append(' '.join(map(str, x))); print(text[-1])


def table(name, rows):
    with open(f'{out}/{name}', 'w', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]) if rows else ['none']); w.writeheader(); w.writerows(rows)


bumps = []
for n in sorted(old):
    zo, zn = old[n][2], new[n][2]
    for i in maxima(zo):
        if zo[i] >= ZMIN:
            zz, j = near(zn, i)
            bumps.append(dict(histogram=n, group=group[n], final_state=state[n], bin=i, mass_GeV=mid(n, i), old_Z=round(float(zo[i]), 4),
                              new_Z=round(float(zn[i]), 4), new_Z_near=round(zz, 4), change=float(zn[i] - zo[i]), change_near=float(zz - zo[i])))
table('bumps.csv', bumps)

rng = np.random.default_rng(SEED)
G = {g: [b for b in bumps if b['group'] == g] for g in ('trained', 'held out', 'not smoothed')}
states = sorted({b['final_state'] for b in bumps}); num = {}
W = np.array([np.bincount(rng.integers(0, len(states), len(states)), minlength=len(states)) for _ in range(NBOOT)])   # resample final states
hists = sorted({b['histogram'] for b in bumps}); hs = np.array([states.index(state[h]) for h in hists])
V = np.array([np.bincount(rng.integers(0, len(hists), len(hists)), minlength=len(hists)) for _ in range(NBOOT)])       # resample histograms


def boot(rows, key, by):
    """Median of every resampled set (weighted median: each bump counts as often as its final state / histogram is drawn)."""
    x = np.array([r[key] for r in rows]); o = np.argsort(x)
    k = np.array([states.index(r['final_state']) if by is W else hists.index(r['histogram']) for r in rows])[o]
    c = np.cumsum(by[:, k], axis=1); t = c[:, -1:]
    med = lambda q: x[o][np.argmax(c >= q, axis=1)]
    r = 0.5 * (med(np.maximum(1, np.floor((t + 1) / 2))) + med(np.maximum(1, np.floor((t + 2) / 2))))
    r[t[:, 0] == 0] = np.nan
    return r


half = lambda r: float((np.nanpercentile(r, 84) - np.nanpercentile(r, 16)) / 2)
say(f'Bumps: local maxima with old Z >= {ZMIN} outside the first {CUT:.0%} of bins. Median change with 68% error (final states resampled; in brackets: histograms resampled)')
for key, lab in (('change', 'new Z - old Z, same bin'), ('change_near', f'highest new Z within +-{NEAR} bins - old Z')):
    num[key] = {}; B = {}
    for g in ('trained', 'held out'):
        x = np.array([r[key] for r in G[g]]); B[g] = boot(G[g], key, W); v = boot(G[g], key, V)
        num[key][g] = dict(n_bumps=len(x), n_histograms=len({r['histogram'] for r in G[g]}), median=float(np.median(x)), error=half(B[g]),
                           error_histograms=half(v), p16=float(np.percentile(x, 16)), p84=float(np.percentile(x, 84)), mean_old_Z=float(np.mean([r['old_Z'] for r in G[g]])))
        q = num[key][g]
        say(f"  {lab}, {g:<8}: {q['median']:+.3f} +- {q['error']:.3f} ({q['error_histograms']:.3f}); {q['n_bumps']} bumps in {q['n_histograms']} histograms; 16-84% {q['p16']:+.2f} to {q['p84']:+.2f}; mean old Z {q['mean_old_Z']:.2f}")
    d = B['trained'] - B['held out']; D = num[key]['trained']['median'] - num[key]['held out']['median']
    lo, hi = np.nanpercentile(d, [2.5, 97.5]); few = min(num[key][g]['n_bumps'] for g in ('trained', 'held out')) < MIN_BUMPS
    verdict = ('too few bumps to conclude' if few else 'trained ones drop more, beyond the control: sign of absorption' if hi < CONTROL
               else 'trained ones drop more, but not clearly more than for the control network: no conclusion' if hi < 0
               else 'trained ones drop LESS' if lo > 0 else 'no difference seen; the numbers do not allow a conclusion below the size of this interval')
    num[key]['difference'] = dict(value=D, error=half(d), interval95=[float(lo), float(hi)], verdict=verdict)
    say(f'  trained minus held out: {D:+.3f} +- {half(d):.3f}, 95% interval {lo:+.3f} to {hi:+.3f} -> {verdict}')
say(f"  (not used: {len(G['not smoothed'])} bumps in histograms whose data could not be smoothed)")

rows17, rown = [], []
for n in sorted(old, key=lambda n: -old[n][2][int(CUT * len(old[n][2])):].max()):
    zo, zn = old[n][2], new[n][2]; s = int(CUT * len(zo)); i = s + int(np.argmax(zo[s:])); k = s + int(np.argmax(zn[s:]))
    if zo[i] >= 3:
        zz, j = near(zn, i)
        rows17.append(dict(rank=len(rows17) + 1, histogram=n, group=group[n], mass_GeV=mid(n, i), old_Z=round(float(zo[i]), 2), new_Z=round(float(zn[i]), 2),
                           new_Z_near=round(zz, 2), new_max_Z=round(float(zn[k]), 2), new_max_mass_GeV=mid(n, k)))
for n in sorted(new):
    zo, zn = old[n][2], new[n][2]
    old3 = [i for i in maxima(zo) if zo[i] >= 3]
    for i in maxima(zn):
        if zn[i] >= 3:
            rown.append(dict(histogram=n, group=group[n], mass_GeV=mid(n, i), new_Z=round(float(zn[i]), 2), old_Z=round(float(zo[i]), 2), old_Z_near=round(near(zo, i)[0], 2),
                             already_3_sigma_with_old_network='yes' if any(abs(i - j) <= NEAR for j in old3) else 'no'))
rown.sort(key=lambda r: -r['new_Z'])
table('excesses_17.csv', rows17); table('new_excesses.csv', rown)
say(f'\nExcesses of 26 Dec (max Z >= 3): {len(rows17)}')
for r in rows17: say('  ' + '  '.join(f'{k}={v}' for k, v in r.items()))
say(f"\nPlaces with new Z >= 3: {len(rown)}, of which not 3 sigma with the old network: {sum(r['already_3_sigma_with_old_network'] == 'no' for r in rown)}")
for r in rown: say('  ' + '  '.join(f'{k}={v}' for k, v in r.items()))
mx = {w: np.array([d[n][2][int(CUT * len(d[n][2])):].max() for n in sorted(old)]) for w, d in (('old', old), ('new', new))}
num['histograms_with_max_Z_above'] = {w: {str(t): int((v >= t).sum()) for t in (3, 4, 5)} for w, v in mx.items()}
num['n_histograms'] = {g: sum(v == g for v in group.values()) for g in G}
say('\nHistograms by group:', num['n_histograms'], '| with max Z above 3/4/5:', num['histograms_with_max_Z_above'])
json.dump(num, open(f'{out}/numbers.json', 'w'), indent=1); open(f'{out}/summary.txt', 'w').write('\n'.join(text) + '\n')
assert len(rows17) == 17 and rows17[0]['old_Z'] == 4.04, 'the 17 excesses of 26 Dec are not reproduced'
