"""Step 0: BumpNet's spike procedure on the 14 Dec MC input and on the data, with BumpNet's own load_ATLAS (read only).
python step0_spike.py BUMPNET MC.root DATA.root SMOOTHED_14DEC_DIR OUT.json"""
import json, sys
import numpy as np
bn, mc, data, sm, out = sys.argv[1:]
sys.path.insert(0, bn)
from utilities.data_loading import load_ATLAS, find_heavy_weight_bumps


def neighbours(c, i, w=3):
    return [j for j in range(max(0, i - w), min(len(c), i + w + 1)) if j != i and c[j] > 0]


def leftovers(c):
    """bins with content > 5 x the mean of the code's neighbours: (index, content, mean)"""
    r = []
    for i in np.where(c > 0)[0]:
        n = neighbours(c, i)
        if len(n) >= 2 and c[i] > 5 * np.mean(c[n]):
            r.append((int(i), float(c[i]), float(np.mean(c[n]))))
    return r


def why_kept(c, e, i):
    """which condition of the code's rule stops bin i (contents c BEFORE the procedure)"""
    n = neighbours(c, i)
    w = e ** 2 / np.where(c > 0, c, np.nan)
    if not w[i] > 5 * np.median(w[n]):
        return 'event weight not above 5 x the neighbours\' median weight'
    return 'heavy weight, but excess not above 3 sigma or not above the median content'


def load(path, flag):
    d = load_ATLAS(path, MC=flag)
    return {str(n): (np.asarray(d['bin_edges'][i], float), np.asarray(d['bin_content'][i], float), np.asarray(d['bin_errors'][i], float))
            for i, n in enumerate(d['names'])}


res = {}
sn = [str(np.ravel(n)[0]) for n in np.load(f'{sm}/names.npy', allow_pickle=True)]
sc = [np.asarray(c, float) for c in np.load(f'{sm}/bin_content.npy', allow_pickle=True)]
se = [np.asarray(c, float) for c in np.load(f'{sm}/bin_edges.npy', allow_pickle=True)]
used = {n: (e[0], e[-1]) for n, e in zip(sn, se)}
for tag, path in (('mc', mc), ('data', data)):
    off, on = load(path, False), load(path, True)
    assert list(off) == list(on)
    changes, left_off, left_on = [], [], []
    for n in off:
        ed, c0, e0 = off[n]; c1 = on[n][1]
        inside = lambda i: bool(tag == 'mc' and n in used and used[n][0] <= ed[i] < used[n][1])
        assert np.array_equal(find_heavy_weight_bumps(c0, e0)[0].astype(np.float32), c1.astype(np.float32)) or c0.sum() == 0, n
        for i in np.where(c0 != c1)[0]:
            changes.append(dict(hist=n, mass=float(ed[i] + ed[i + 1]) / 2, before=float(c0[i]), after=float(c1[i]), used_in_training=inside(i)))
        for lst, c in ((left_off, c0), (left_on, c1)):
            for i, v, m in leftovers(c):
                lst.append(dict(hist=n, mass=float(ed[i] + ed[i + 1]) / 2, content=v, mean=m, error=float(e0[i]), used_in_training=inside(i), why=why_kept(c0, e0, i)))
    cnt = lambda l, f=lambda x: True: sum(1 for x in l if f(x))
    U = lambda x: x['used_in_training']; H = lambda x: x['mean'] > 1
    rs = [np.nanmax(np.abs(e[c > 0] ** 2 / c[c > 0] - 1)) for _, c, e in off.values() if (c > 0).any()]
    res[tag] = dict(histograms=len(off), bins=sum(len(v[1]) for v in off.values()), max_abs_weight_minus_1=float(max(rs)),
                    changed_histograms=len({x['hist'] for x in changes}), changed_bins=len(changes),
                    changed_histograms_used=len({x['hist'] for x in changes if U(x)}), changed_bins_used=cnt(changes, U),
                    leftover_before=cnt(left_off), leftover_after=cnt(left_on), leftover_before_mean_gt1=cnt(left_off, H), leftover_after_mean_gt1=cnt(left_on, H),
                    leftover_before_used=cnt(left_off, U), leftover_after_used=cnt(left_on, U),
                    leftover_before_used_mean_gt1=cnt(left_off, lambda x: U(x) and H(x)), leftover_after_used_mean_gt1=cnt(left_on, lambda x: U(x) and H(x)),
                    largest=sorted(changes, key=lambda x: x['after'] - x['before'])[:10],
                    largest_used=sorted([x for x in changes if U(x)], key=lambda x: x['after'] - x['before'])[:10],
                    leftover_after_list_mean_gt1=[x for x in left_on if H(x)])
    if tag == 'data':
        res[tag]['changes'] = changes; res[tag]['leftover_list'] = left_off
    else:
        w = wo = 0
        for n, c, e in zip(sn, sc, se):
            s = slice(*(int(np.searchsorted(off[n][0], x)) for x in (e[0], e[-1])))
            w += np.array_equal(c, on[n][1][s]); wo += np.array_equal(c, off[n][1][s])
        res[tag].update(training_shapes=len(sn), saved_input_equals_with=int(w), saved_input_equals_without=int(wo))
json.dump(res, open(out, 'w'), indent=1)
for t in res:
    print(t, {k: v for k, v in res[t].items() if not isinstance(v, list)})
