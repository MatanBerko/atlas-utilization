"""Inject A -> mu mu into the real CMS 2016 data for ONE mass and ONE signal size N, and run BumpNet (27 Dec 2026).
Adapted from ../../lq_injection_data_20261216/scripts/inject_data.py; same data, processing, cuts and network call.

  signal     nopeakcut signal histograms (lq_build.py) x k, with k = N / (sum of the main histogram): N is the expected
             number of signal events in mass_m0m1_cat_0ex_2mx_0jx_0bx on the full 0-10 TeV grid. Same k everywhere.
  draw       Poisson(k * s) per bin, data unchanged. Seed of each draw:
             default_rng(SeedSequence(20261227, spawn_key=(M_A in GeV, N, hist index in the sorted 313 data names, pe)))
  process    lq_common.process on the SUM (peak removal, crop, BumpNet raw cuts); own window per pseudo-experiment
  scan       bins [floor(0.2 n), n)
  no signal  histograms whose draw is 0 everywhere are the data alone (values of data_alone.py). For N = 0 this shortcut
             is OFF and all 313 data histograms go through the full chain: that is the control.
Output: one npz with, per (pe, histogram): pass, start, end, max Z and position in the scan, and every Z array.
"""
import argparse
import json
import time

import numpy as np
import torch

ap = argparse.ArgumentParser()
for k in ('bumpnet', 'ckpt', 'data', 'signal', 'alone', 'out'):
    ap.add_argument(f'--{k}', required=True)
ap.add_argument('--mass', type=int, required=True)
ap.add_argument('--n', type=int, required=True)
ap.add_argument('--npe', type=int, default=100)
a = ap.parse_args()
torch.set_num_threads(1)
import hh_net as H  # noqa: E402
import lq_common as C  # noqa: E402
run, meta = H.load_net(a.bumpnet, a.ckpt)
from utilities.data_loading import apply_histogram_cuts  # noqa: E402

ENTROPY = 20261227
MAIN = 'mass_m0m1_cat_0ex_2mx_0jx_0bx'
t0, c0 = time.time(), time.process_time()
D, S = H.read(a.data), H.read(a.signal)
names = sorted(D)
NH = len(names)
grid = np.arange(1001) * 10.0
assert all(np.allclose(e, grid) for _, e in list(D.values()) + list(S.values()))
data = np.array([D[n][0] for n in names])
assert np.all(data >= 0) and np.all(data == np.round(data))
main = [n for n in names if MAIN + '_' in n or n.endswith(MAIN)]
assert len(main) == 1 and main[0] in S, main
missing = {n: float(S[n][0].sum()) for n in S if n not in D}
nneg = int(sum((v < 0).sum() for v, _ in S.values()))
s = np.array([np.clip(S[n][0], 0, None) if n in S else np.zeros(1000) for n in names])
has = np.array([n in S for n in names]) & (s.sum(1) > 0)
k = a.n / s[names.index(main[0])].sum()
A = np.load(a.alone, allow_pickle=True)
assert list(A['names']) == names
control = a.n == 0
shape = (a.npe, NH)
PASS, START, END = np.zeros(shape, bool), np.full(shape, -1, np.int16), np.full(shape, -1, np.int16)
MAXZ, POS, NSIG = np.full(shape, np.nan, np.float32), np.full(shape, -1, np.int16), np.zeros(shape, np.int32)
MOVED = np.zeros(shape, bool)
ZF = np.empty(shape, dtype=object)
TOY = {}
nrows, dmax = 0, 0.0


def put(p, i, st, en, z):
    PASS[p, i], START[p, i], END[p, i], ZF[p, i] = True, st, en, z
    e0 = C.first_used(len(z))
    j = e0 + int(np.argmax(z[e0:]))
    MAXZ[p, i], POS[p, i] = z[j], st + j          # POS = bin index on the full 10 GeV grid


for i in range(NH):
    if not has[i] and not control:
        for p in range(a.npe):
            if A['passed'][i]:
                put(p, i, A['start'][i], A['end'][i], A['z'][i])
        continue
    toys = np.array([np.random.default_rng(np.random.SeedSequence(ENTROPY, spawn_key=(a.mass, a.n, i, p)))
                     .poisson(k * s[i]) for p in range(a.npe)])
    NSIG[:, i] = toys.sum(1)
    if names[i] in (main[0], main[0].replace('_0jx_', '_1jx_')):
        TOY[names[i]] = toys.astype(np.int32)
    groups = {}
    for p in range(a.npe):
        if not control and NSIG[p, i] == 0:
            if A['passed'][i]:
                put(p, i, A['start'][i], A['end'][i], A['z'][i])
            continue
        v = data[i] + toys[p]
        w = C.process(v, names[i], apply_histogram_cuts)
        MOVED[p, i] = w['peak_start'] != C.rightmost_highest(data[i])
        if w['pass']:
            st, en = w['start'], w['end']
            groups.setdefault(en - st, {}).setdefault((st, v[st:en].tobytes()), []).append(p)
    for g in groups.values():
        X = np.array([np.frombuffer(b) for _, b in g], dtype=np.float32)
        Z = run(X)[0].astype(np.float32)
        nrows += len(X)
        if i % 25 == 0 or i == names.index(main[0]):
            dmax = max(dmax, float(np.abs(run(X[-1:])[0][0] - Z[-1]).max()))     # batched vs one at a time
        for (st, b), z, ps in zip(g, Z, g.values()):
            for p in ps:
                put(p, i, st, st + len(z), z)
assert dmax < 1e-3, dmax
info = {'mass': a.mass, 'n_expected_main': a.n, 'scale_k': k, 'npe': a.npe, 'entropy': ENTROPY, 'main': main[0],
        'n_signal_hists': int(has.sum()), 'signal_names_not_in_data': missing, 'negative_signal_bins_set_to_0': nneg,
        'rows_predicted': nrows, 'batch_vs_single_max_dz': dmax, 'peak_start_moved': int(MOVED.sum()),
        'expected_total_signal_entries_all_hists': float(k * s.sum()), 'excluded_fraction': C.EXCL,
        'seconds': round(time.time() - t0, 1), 'cpu_seconds': round(time.process_time() - c0, 1), **meta}
if control:
    dz, same = 0.0, 0
    for i in range(NH):
        assert PASS[:, i].all() == PASS[:, i].any() == A['passed'][i], names[i]
        if A['passed'][i]:
            assert (START[:, i] == A['start'][i]).all() and (END[:, i] == A['end'][i]).all(), names[i]
            dz = max(dz, max(float(np.abs(ZF[p, i] - A['z'][i]).max()) for p in range(a.npe)))
            same += 1
    info['CONTROL'] = {'histograms': same, 'max_abs_dz_vs_direct': dz, 'PASS': dz < 1e-3}
    assert dz < 1e-3, dz
np.savez_compressed(a.out, names=np.array(names), has_signal=has, expected=(k * s).astype(np.float32), passed=PASS, start=START,
                    end=END, maxz=MAXZ, pos=POS, nsig=NSIG, z=ZF, toy_names=np.array(list(TOY)),
                    toys=np.array(list(TOY.values())), info=json.dumps(info, default=float))
print(json.dumps(info, default=float), flush=True)
