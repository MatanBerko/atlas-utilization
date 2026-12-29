"""Data-only BumpNet run on the CMS 2016 G+H histograms (26 Dec 2026). No simulation is read or used.

Adapted from ../realdata_search_20261215/search_predict_fast.py: the simulation, the common start and the
pseudo-experiments are removed; the network loading and the network call are unchanged. BumpNet's code is imported
read-only.

Histograms and windows are exactly what BumpNet's own load_ATLAS(data, cuts=raw_cuts, MC=False) returns, with the
raw_cuts of the run's config: start = first bin of the delivered histogram, end = after the last bin with > 1 event.
Histograms that fail are listed with the reason BumpNet's own apply_histogram_cuts gives.

Output: OUT.npz (names, edges, data, z_data, b_data, log) and FAILED.csv.

    python predict_data_only.py --bumpnet DIR --config RUN_CONFIG.yaml --ckpt CKPT --data DATA.root \
        --out OUT.npz --failed FAILED.csv
"""
import argparse
import csv
import json
import sys

import numpy as np
import torch
import yaml

ap = argparse.ArgumentParser()
for k in ('bumpnet', 'config', 'ckpt', 'data', 'out', 'failed'):
    ap.add_argument(f'--{k}', required=True)
a = ap.parse_args()

sys.path.insert(0, a.bumpnet)
sys.path.insert(0, f'{a.bumpnet}/ml_scripts')
from utilities.data_loading import load_ATLAS, apply_histogram_cuts  # noqa: E402
from models.Znet3 import Znet  # noqa: E402

raw_cuts = yaml.safe_load(open(a.config))['raw_cuts']
log = {'raw_cuts': raw_cuts, 'ckpt': a.ckpt, 'data': a.data, 'simulation_used': False, 'torch': torch.__version__}

# ---- network, exactly as predict.py / predict_real.py load it
net = Znet()
ck = torch.load(a.ckpt, map_location=torch.device('cpu'))
sd = {k.replace('net.', ''): v for k, v in ck['state_dict'].items()}
res = net.load_state_dict(sd, strict=False)
log['missing_keys'], log['unexpected_keys'] = list(res.missing_keys), list(res.unexpected_keys)
assert not res.missing_keys and not res.unexpected_keys, res
net.eval()
log['anscombe'] = float(net.anscombe)
log['epoch'] = ck.get('epoch')


def run(c):
    with torch.no_grad():
        z, b = net(torch.from_numpy(np.asarray(c, dtype=np.float32)).unsqueeze(0))
    return z[0].numpy(), b[0].numpy()


# ---- the data: BumpNet's own loader with its own cuts; the uncut load is only for the list of failures
dcut = load_ATLAS(a.data, cuts=raw_cuts, MC=False)
dall = load_ATLAS(a.data, MC=False)
passed = {str(n) for n in dcut['names']}
failed = []
for i in range(len(dall['names'])):
    n, c = str(dall['names'][i]), np.asarray(dall['bin_content'][i], float)
    rng_, why = apply_histogram_cuts(raw_cuts, n, c)
    assert (rng_ is not None) == (n in passed), n
    if rng_ is None:
        e = np.asarray(dall['bin_edges'][i], float)
        good = np.where(c > raw_cuts['min_num_events'])[0]
        failed.append([n, why, len(c), int(good[-1]) + 1 if len(good) else 0, int(round(c.sum())), e[0], e[-1]])
failed.sort()

out = {k: [] for k in ('names', 'edges', 'data', 'z_data', 'b_data')}
for i in sorted(range(len(dcut['names'])), key=lambda i: str(dcut['names'][i])):
    c = np.asarray(dcut['bin_content'][i], float)
    z, b = run(c)
    assert len(z) == len(b) == len(c) and np.isfinite(z).all(), dcut['names'][i]
    for key, v in (('names', str(dcut['names'][i])), ('edges', np.asarray(dcut['bin_edges'][i], float)), ('data', c),
                   ('z_data', z), ('b_data', b)):
        out[key].append(v)
reasons = [f[1] for f in failed]
log['n_histograms_in_file'] = len(dall['names'])
log['n_scanned'] = len(out['names'])
log['n_failed'] = len(failed)
log['failures_by_reason'] = {r: reasons.count(r) for r in sorted(set(reasons))}
assert log['n_scanned'] + log['n_failed'] == log['n_histograms_in_file']


def obj(v):
    """1-D object array, also when all lengths happen to be equal"""
    r = np.empty(len(v), dtype=object)
    r[:] = v
    return r


np.savez(a.out, log=json.dumps(log), **{k: obj(v) for k, v in out.items()})
with open(a.failed, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['histogram', 'bumpnet_reason', 'n_bins_in_file', 'n_bins_to_last_bin_above_1_event',
                'n_events_in_file', 'first_edge_GeV', 'last_edge_GeV'])
    w.writerows(failed)
print(json.dumps({k: v for k, v in log.items() if k != 'raw_cuts'}, indent=1))
print('raw_cuts:', {k: v for k, v in raw_cuts.items() if k != 'blacklist'})
