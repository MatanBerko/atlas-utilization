"""Compact scan of the 15 Dec MC-based LQ injection (read only): for every stored pseudo-experiment, the max predicted
Z over bins [floor(0.1 n), n) of its window and the position of that maximum. No prediction is redone: the stored
BumpNet predictions (work/pred/pred_z.npy, BumpNet's predict.py, job 5804375) are read as they are.

Inputs (lq_injection_20261215/work): build_job/inputs.npz (rows: sample, strength, name, window), build_job/pe_index.npz
(row, kind 0 = S+B / 1 = B-only, pe), pred/pred_z.npy (one Z array per pseudo-experiment, same order).

    python mc_scan.py WORK_DIR OUT.npz
"""
import json
import math
import sys

import numpy as np

W, OUT = sys.argv[1], sys.argv[2]
X = np.load(f'{W}/build_job/inputs.npz', allow_pickle=True)
I = np.load(f'{W}/build_job/pe_index.npz')
Z = np.load(f'{W}/pred/pred_z.npy', allow_pickle=True)
row, kind, pe = I['row'], I['kind'], I['pe']
assert len(Z) == len(row)
n = X['end'] - X['start']
maxz = np.empty(len(row), np.float32)
pos = np.empty(len(row), np.int16)
for t in range(len(row)):
    z = np.asarray(Z[t], float)
    L = n[row[t]]
    assert len(z) == L, (t, len(z), L)
    e0 = int(math.floor(0.1 * L))
    j = int(np.argmax(z[e0:]))
    maxz[t], pos[t] = z[e0 + j], e0 + j
np.savez(OUT, row=row, kind=kind, pe=pe, maxz=maxz, pos=pos, sample=X['sample'], strength=X['strength'],
         name=X['name'], start=X['start'], end=X['end'], true_zmax=X['true_zmax'], true_zpos=X['true_zpos'],
         rank=X['rank'], edges=X['edges'], sample_keys=X['sample_keys'], sample_mass=X['sample_mass'], scale=X['scale'])
print(json.dumps({'n_pe_rows': int(len(row)), 'n_hist_rows': int(len(n)), 'n_flagged': int((maxz > 5).sum())}))
