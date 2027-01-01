"""Merged set against its pieces, value by value, and against the allowed shapes. Exit 1 on any problem.
Usage: verify_merged.py MERGED SMOOTHED PIECE [PIECE ...]      (pieces in the order given to merge.py)"""
import hashlib, re, sys
import numpy as np
M, S, P = sys.argv[1], sys.argv[2], sys.argv[3:]
K = ['bin_content', 'true_z', 'background', 'signal_shape', 'wanted_z_and_mu', 'bin_edges']
L = lambda d, k: np.load(f'{d}/{k}.npy', allow_pickle=True)


def dig(d):
    n = [str(x) for x in L(d, 'names').reshape(-1)]; A = {k: L(d, k) for k in K}; out = []
    for i, x in enumerate(n):
        h = hashlib.sha1(x.encode())
        for k in K:
            h.update(np.ascontiguousarray(np.asarray(A[k][i], float)).tobytes())
        out.append(h.digest())
    return n, out, A['background']


n, d, bk = dig(M); p = [x for q in P for x in dig(q)[1]]
assert d == p, 'merged set differs from its pieces'
sm = {str(x): np.asarray(b, float) for x, b in zip(L(S, 'names').reshape(-1), L(S, 'background'))}
host = [re.sub(r'_\d+$', '', x) for x in n]
assert set(host) == set(sm) and all(h.startswith('mass_') for h in sm), 'names are not exactly the smoothed shapes'
assert all(np.array_equal(np.asarray(b, float), sm[h]) for b, h in zip(bk, host)), 'a background is not exactly its smoothed shape (combination or scaling?)'
c = np.unique(host, return_counts=True)[1]
print(f'VERIFIED {len(n)} histograms = {len(P)} pieces, {len(sm)} shapes, {c.min()}-{c.max()} per shape; backgrounds bit-identical to the smoothed shapes; no function, no combination')
