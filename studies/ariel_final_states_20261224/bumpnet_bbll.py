#!/usr/bin/env python
"""BumpNet on Ariel's ee+bb / mumu+bb lepton+b-jet histograms (21 Dec 2026), CPU.

Network: run full_20261214, network 152430741, best_model.ckpt; loaded and called exactly as in
../lq_injection_data_20261216/scripts/inject_data.py (the validated 16 Dec wrapper). BumpNet's code is imported
read only and unchanged.

Per histogram (full 0-10 TeV grid of 10 GeV bins, whole-number counts: data, or data + one LQ pseudo-experiment),
the 16 Dec processing (lq_common.process, copied here unchanged in effect):
  1. standard peak removal: keep bins from the RIGHTMOST HIGHEST bin on;
  2. 13 Dec cropping: first..last bin != 0;
  3. BumpNet's own apply_histogram_cuts with the run's raw cuts (asserted equal to the run config);
then the network gives a significance Z per bin of that window; max Z over bins [floor(0.1 n), n) and its position.
Control: for the data-only histograms the window and contents must equal BumpNet's load_ATLAS(cuts=raw_cuts) of the
13 Dec delivered data file (as the 16 Dec control).

    python bumpnet_bbll.py --bumpnet DIR --config RUN.yaml --ckpt CKPT --data13 DATA13_CROPPED.root \
        --inputs bumpnet_inputs.npz --out bumpnet_outputs.npz
inputs npz: keys '<version>@<final state>|<histogram name>' -> float array (1000,), whole numbers.
"""
import argparse
import json
import sys

import numpy as np
import torch
import yaml

ap = argparse.ArgumentParser()
ap.add_argument('--bumpnet', required=True)
ap.add_argument('--config', required=True)
ap.add_argument('--ckpt', required=True)
ap.add_argument('--data13', required=True)
ap.add_argument('--inputs', required=True)
ap.add_argument('--out', required=True)
a = ap.parse_args()
sys.dont_write_bytecode = True
sys.path.insert(0, a.bumpnet)
sys.path.insert(0, f'{a.bumpnet}/ml_scripts')
from utilities.data_loading import load_ATLAS, apply_histogram_cuts  # noqa: E402
from models.Znet3 import Znet  # noqa: E402

RAW_CUTS = {'min_num_bins': 25, 'min_total_events': 100, 'min_num_events': 1.0, 'min_first_last_drop': 10,
            'skipped_bins': 0.0}
EXCL = 0.1
raw_cuts = yaml.safe_load(open(a.config))['raw_cuts']
assert all(raw_cuts[k] == RAW_CUTS[k] for k in ('min_num_bins', 'min_total_events', 'min_num_events',
                                                 'min_first_last_drop')), raw_cuts

net = Znet()
ck = torch.load(a.ckpt, map_location=torch.device('cpu'))
sd = {k.replace('net.', ''): v for k, v in ck['state_dict'].items()}
res = net.load_state_dict(sd, strict=False)
assert not res.missing_keys and not res.unexpected_keys, res
net.eval()
log = {'ckpt': a.ckpt, 'epoch': ck.get('epoch'), 'anscombe': float(net.anscombe), 'torch': torch.__version__,
       'raw_cuts': raw_cuts, 'histograms': {}}


def run(c):
    with torch.no_grad():
        z, b = net(torch.from_numpy(np.asarray(c, dtype=np.float32)).unsqueeze(0))
    return z[0].numpy(), b[0].numpy()


def process(v, name):
    m = np.max(v)
    start = int(np.nonzero(v == m)[0][-1])
    nz = np.nonzero(v[start:] != 0)[0]
    end = start + int(nz[-1]) + 1
    win, reason = apply_histogram_cuts(RAW_CUTS, name, v[start:end].copy())
    if win is None:
        return None, reason
    s0, last = win
    return (start + int(s0), start + int(last)), ''


edges = np.linspace(0, 10000, 1001)
cent = 0.5 * (edges[:-1] + edges[1:])
inp = np.load(a.inputs)
d13 = load_ATLAS(a.data13, cuts=raw_cuts, MC=False)
ref = {str(n): (np.asarray(e, float), np.asarray(c, float)) for n, e, c in
       zip(d13['names'], d13['bin_edges'], d13['bin_content'])}
out = {}
n_control = 0
for key in sorted(inp.files):
    version, name = key.split('|', 1)
    v = np.asarray(inp[key], dtype=float)
    assert len(v) == 1000 and np.all(v >= 0) and np.all(v == np.round(v)), key
    w, why = process(v, name)
    if w is None:
        log['histograms'][key] = {'pass': False, 'reason': why}
        continue
    s, e = w
    c = v[s:e]
    if version.split('@')[0] == 'data_only':        # 16 Dec control: same window and contents as BumpNet's loader
        r = ref.get(name, ref.get(name[4:]))
        assert r is not None, f'{name} not in the 13 Dec data file'
        assert np.allclose(r[0], edges[s:e + 1]) and np.array_equal(r[1], c), f'control failed for {name}'
        n_control += 1
    z, b = run(c)
    n = len(z)
    e0 = int(np.floor(EXCL * n))
    j = e0 + int(np.argmax(z[e0:]))
    out[f'{key}|z'] = z.astype(np.float64)
    out[f'{key}|b'] = b.astype(np.float64)
    out[f'{key}|window'] = np.array([s, e])
    log['histograms'][key] = {'pass': True, 'window_gev': [float(edges[s]), float(edges[e])], 'n_bins': n,
                              'first_bin_used_gev': float(edges[s + e0]), 'max_z': float(z[j]),
                              'max_z_bin_centre_gev': float(cent[s + j])}
    print(key, json.dumps(log['histograms'][key]), flush=True)
log['n_control_data_only_equal_13dec_loader'] = n_control
np.savez_compressed(a.out, **out)
open(a.out.replace('.npz', '.json'), 'w').write(json.dumps(log, indent=1))
print('done; control histograms equal:', n_control)
