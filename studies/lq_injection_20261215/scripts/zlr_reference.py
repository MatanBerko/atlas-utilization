"""BumpNet's own significance target Z_LR for the LQ injection test, computed with BumpNet's Workspace.z_scan
(imported unchanged): Gaussian hypothesis 1 bin wide at every bin centre, the true expected background known.
This is exactly the quantity the network was trained to predict (generate.py: true_z).

  (a) Asimov: data = expected S+B, for every row of inputs.npz -> max Z_LR and its position (bins [floor(0.1 n), n))
  (b) pseudo-experiments of the top-10 rows of each (sample, strength), S+B and B-only -> max Z_LR and position
Background bins <= 0 (negative-weight MC) are set to 1e-6 for the likelihood and to 0 in the Asimov data.
Output: --out/zlr.npz
"""
import argparse
import io
import os
import sys
import warnings
from contextlib import redirect_stdout
from multiprocessing import Pool

import numpy as np

import lq_common as C

warnings.filterwarnings('ignore')
from workspace import Workspace   # noqa: E402  (BumpNet, unchanged)
import signals                    # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--build', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--ncpu', type=int, default=int(os.environ.get('NCPUS', 4)))
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

d = np.load(f'{a.build}/inputs.npz', allow_pickle=True)
edges = d['edges']


def scan(args):
    b, data, e = args
    w = Workspace({'bkg_hist': np.clip(b, 1e-6, None), 'bin_edges': e, 'hypo_sig': {'function': 'gaussian', 'width': 1.0},
                   'hypo_sig_func': signals.gaussian})
    w.data = np.asarray(data, float)
    with redirect_stdout(io.StringIO()):
        z = w.z_scan()
    if isinstance(z, str):
        z = np.full(len(b), np.nan)
    return np.asarray(z, float)


def maxpos(z):
    zm, j = C.max_in_used(z)
    return zm, j


rows = np.arange(len(d['b']))
jobs = [(d['b'][i], np.clip(d['b'][i], 0, None) + d['s'][i], edges[d['start'][i]:d['end'][i] + 1]) for i in rows]
with Pool(a.ncpu) as pool:
    asimov = pool.map(scan, jobs, chunksize=4)
    a_max = np.array([maxpos(z)[0] for z in asimov])
    a_pos = np.array([maxpos(z)[1] for z in asimov])
    print(f'Asimov Z_LR done for {len(rows)} rows', flush=True)

    bc = np.load(f'{a.build}/pe_input/bin_content.npy', allow_pickle=True)
    ix = np.load(f'{a.build}/pe_index.npz')
    top_rows = set(np.nonzero(d['top10'] == 1)[0].tolist())
    sel = np.array([k for k in range(len(bc)) if int(ix['row'][k]) in top_rows])
    jobs = [(d['b'][ix['row'][k]], bc[k], edges[d['start'][ix['row'][k]]:d['end'][ix['row'][k]] + 1]) for k in sel]
    pe_z = pool.map(scan, jobs, chunksize=16)
    print(f'pseudo-experiment Z_LR done for {len(sel)} pseudo-experiments', flush=True)

pe_max = np.array([maxpos(z)[0] for z in pe_z])
pe_pos = np.array([maxpos(z)[1] for z in pe_z])
first = np.array([ix['pe'][k] == 0 for k in sel])        # full scans kept only for pseudo-experiment 0 (figures)
obj = lambda xs: np.array(list(xs) + [None], dtype=object)[:-1]
np.savez(f'{a.out}/zlr.npz', asimov_max=a_max, asimov_pos=a_pos, asimov_scan=obj(asimov),
         pe_sel=sel, pe_max=pe_max, pe_pos=pe_pos, pe0_sel=sel[first], pe0_scan=obj([pe_z[i] for i in np.nonzero(first)[0]]))
print('written', f'{a.out}/zlr.npz')
