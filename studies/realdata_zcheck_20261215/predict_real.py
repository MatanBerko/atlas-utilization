"""Run our trained BumpNet (network 152430741, best checkpoint) on REAL CMS histograms (15 Dec 2026).

BumpNet's code is imported read-only and not modified. This wrapper only does what BumpNet's predict.py does on a
ROOT file (ml_scripts/predict.py + ml_scripts/dataset.py, mode 'predict', no --nominal_dir = no smoothing), with two
differences, both selection only:
  1. Histograms are selected with ALL raw cuts of the run's config (incl. min_first_last_drop, the flatness test).
     predict.py's dataset passes only min_num_events / min_num_bins / skipped_bins / min_total_events to the loader.
     The flatness test only removes histograms; the kept bin window (start at bin 0, end after the last bin with
     > min_num_events) is the same either way. Checked below for every selected histogram.
  2. Names listed with --exclude are dropped (Matan's 5 first-positive exceptions).
Then:
  - the network is loaded exactly as in predict.py (Znet(), 'net.' prefix stripped, strict=False; the missing and
    unexpected keys are recorded and must be empty);
  - each histogram's bin contents (float32, shape (1, n)) go through net(x) in eval mode with no gradient. The
    model's own forward() does the preprocessing: Anscombe transform (buffer restored from the checkpoint) and the
    min/max normalisation stored in the checkpoint.
  - Batches in predict.py hold histograms of equal length. The net has no batch-coupled layer (no batch norm, eval
    mode), so one histogram at a time gives the same result; the job cross-checks this against predict.py itself.
MC (summed SM MC, used as given: expected yields, MC=False = BumpNet's heavy-weight spike fix NOT applied, no random
fluctuation):
  - 'same window' (main comparison): the MC histogram of the same name, cut to exactly the data histogram's bins;
  - 'own window' (extra): the MC histogram through the same raw cuts on its own (only if it passes them).

    python predict_real.py --bumpnet DIR --config RUN_CONFIG.yaml --ckpt CKPT --data DATA.root --mc MC.root \
        --exclude NAME [NAME ...] --out OUT.npz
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
ap.add_argument('--data', required=True)
ap.add_argument('--mc', required=True)
ap.add_argument('--exclude', nargs='*', default=[])
ap.add_argument('--out', required=True)
a = ap.parse_args()

sys.path.insert(0, a.bumpnet)
sys.path.insert(0, f'{a.bumpnet}/ml_scripts')
from utilities.data_loading import load_ATLAS  # noqa: E402
from models.Znet3 import Znet  # noqa: E402

raw_cuts = yaml.safe_load(open(a.config))['raw_cuts']
pred_cuts = {k: raw_cuts[k] for k in ('min_num_events', 'min_num_bins', 'skipped_bins', 'min_total_events')}
log = {'raw_cuts': raw_cuts, 'predictpy_loader_cuts': pred_cuts, 'ckpt': a.ckpt, 'data': a.data, 'mc': a.mc}

# ---- network, exactly as predict.py loads it
net = Znet()
ck = torch.load(a.ckpt, map_location=torch.device('cpu'))
sd = {k.replace('net.', ''): v for k, v in ck['state_dict'].items()}
res = net.load_state_dict(sd, strict=False)
log['missing_keys'], log['unexpected_keys'] = list(res.missing_keys), list(res.unexpected_keys)
assert not res.missing_keys and not res.unexpected_keys, res
net.eval()
log['anscombe'] = float(net.anscombe)
log['scale'] = {k: float(getattr(net, k)) for k in ('min_x', 'max_x', 'min_z', 'max_z', 'min_b', 'max_b')}
log['epoch'] = ck.get('epoch')


def run(c):
    with torch.no_grad():
        z, b = net(torch.from_numpy(np.asarray(c, dtype=np.float32)).unsqueeze(0))
    return z[0].numpy(), b[0].numpy()


# ---- data
d = load_ATLAS(a.data, cuts=raw_cuts, MC=False)
dp = load_ATLAS(a.data, cuts=pred_cuts, MC=False)            # predict.py's own loader call
dp_idx = {n: i for i, n in enumerate(dp['names'])}
names = [str(n) for n in d['names']]
log['n_data_pass_raw_cuts'] = len(names)
log['excluded_requested'] = a.exclude
log['excluded_present_after_cuts'] = [n for n in a.exclude if n in names]
keep = [i for i, n in enumerate(names) if n not in a.exclude]
for i in keep:                                             # same window as predict.py's loader
    j = dp_idx[names[i]]
    assert np.array_equal(d['bin_edges'][i], dp['bin_edges'][j]) and np.array_equal(d['bin_content'][i], dp['bin_content'][j])
log['window_equal_to_predictpy_loader'] = len(keep)

# ---- MC, as given
mfull = load_ATLAS(a.mc, MC=False)
mf = {str(n): i for i, n in enumerate(mfull['names'])}
mcut = load_ATLAS(a.mc, cuts=raw_cuts, MC=False)
mc_own = {str(n): i for i, n in enumerate(mcut['names'])}

out = {k: [] for k in ('names', 'edges', 'data', 'data_err', 'z_data', 'b_data', 'mc', 'mc_err', 'z_mc', 'b_mc',
                       'mc_own_pass', 'mc_own_edges', 'mc_own', 'z_mc_own')}
for i in keep:
    n, e, c = names[i], np.asarray(d['bin_edges'][i], float), np.asarray(d['bin_content'][i], float)
    z, b = run(c)
    out['names'].append(n); out['edges'].append(e); out['data'].append(c)
    out['data_err'].append(np.asarray(d['bin_errors'][i], float)); out['z_data'].append(z); out['b_data'].append(b)
    k = mf[n]
    me = np.asarray(mfull['bin_edges'][k], float)
    s = int(np.where(np.isclose(me, e[0]))[0][0])
    assert np.allclose(me[s:s + len(e)], e), n
    mc_c = np.asarray(mfull['bin_content'][k], float)[s:s + len(c)]
    mc_er = np.asarray(mfull['bin_errors'][k], float)[s:s + len(c)]
    zm, bm = run(mc_c)
    out['mc'].append(mc_c); out['mc_err'].append(mc_er); out['z_mc'].append(zm); out['b_mc'].append(bm)
    if n in mc_own:
        j = mc_own[n]
        out['mc_own_pass'].append(True); out['mc_own_edges'].append(np.asarray(mcut['bin_edges'][j], float))
        out['mc_own'].append(np.asarray(mcut['bin_content'][j], float)); out['z_mc_own'].append(run(mcut['bin_content'][j])[0])
    else:
        out['mc_own_pass'].append(False); out['mc_own_edges'].append(None); out['mc_own'].append(None); out['z_mc_own'].append(None)

log['n_predicted'] = len(out['names'])
log['n_mc_own_window_pass'] = int(sum(out['mc_own_pass']))
np.savez(a.out, log=json.dumps(log), **{k: np.array(v, dtype=object) for k, v in out.items()})
print(json.dumps({k: v for k, v in log.items() if k not in ('raw_cuts',)}, indent=1))
