"""[FAST: batched pseudo-experiments] First real-data BumpNet scan of the CMS 2016 G+H STANDARD histograms (15 Dec 2026): predictions only.

Network: run full_20261214, network 152430741, best_model.ckpt (epoch 498). BumpNet's code is imported read-only.
The loading and the network call are those of the validated wrapper ../realdata_zcheck_20261215/predict_real.py
(checked against BumpNet's own predict.py to 3e-4); the job also runs predict_real.py itself on the same files and
compares (search_crosscheck.py).

Window (Matan's decision, 15 Dec: "common start"): in the 13 Dec folder data and MC were each cropped at their own
highest peak, so their first edges differ in 165 of 313 histograms. Each histogram starts at the LATER of the two
first edges (as the delivery's common_start_masses.csv), then BumpNet's own apply_histogram_cuts (all raw cuts of the
run's config: min_num_bins 25, min_total_events 100, min_num_events 1.0, min_first_last_drop 10) is applied to the
DATA from that start: window = common start .. last data bin with > 1 event. The MC is put on exactly those bins
(beyond the MC's last filled bin its content is 0, padded as 0). Data, MC and pseudo-experiments share the window.
Check: for histograms whose start does not move, window and contents equal BumpNet's load_ATLAS(cuts=raw_cuts).

  (a) data: the data histogram;
  (b) MC:   the summed MC expectation of the same name, cut to the data's window, used as given (MC=False, no
            spike fix, no fluctuation);
  (c) PE:   100 Poisson pseudo-experiments of (b) (B-only). Poisson mean = max(MC, 0) bin by bin (negative-weight bins
            set to 0). Seed of pseudo-experiment p, histogram i (i = index in the sorted list of selected names):
            numpy default_rng(SeedSequence(20261215, spawn_key=(p, i))).

Output: one npz with names, edges, data, mc, mc_err, z_data, z_mc, b_data, b_mc, pe_counts (P x N object), z_pe
(P x N object, float32), and a JSON log.

    python search_predict.py --bumpnet DIR --config RUN_CONFIG.yaml --ckpt CKPT --data DATA.root --mc MC.root \
        --npe 100 --out OUT.npz
"""
import argparse
import json
import sys
import time

import numpy as np
import torch
import yaml

ap = argparse.ArgumentParser()
ap.add_argument('--bumpnet', required=True)
ap.add_argument('--config', required=True)
ap.add_argument('--ckpt', required=True)
ap.add_argument('--data', required=True)
ap.add_argument('--mc', required=True)
ap.add_argument('--npe', type=int, default=100)
ap.add_argument('--seed', type=int, default=20261215)
ap.add_argument('--out', required=True)
a = ap.parse_args()

sys.path.insert(0, a.bumpnet)
sys.path.insert(0, f'{a.bumpnet}/ml_scripts')
from utilities.data_loading import load_ATLAS, apply_histogram_cuts  # noqa: E402
from models.Znet3 import Znet  # noqa: E402

raw_cuts = yaml.safe_load(open(a.config))['raw_cuts']
log = {'raw_cuts': raw_cuts, 'ckpt': a.ckpt, 'data': a.data, 'mc': a.mc, 'npe': a.npe, 'seed': a.seed,
       'seed_rule': 'default_rng(SeedSequence(seed, spawn_key=(pe, hist_index)))', 'torch': torch.__version__}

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


# ---- data and MC, whole cropped files (BumpNet's loader), then common start + BumpNet's raw cuts on the data
dall = load_ATLAS(a.data, MC=False)
dcut = load_ATLAS(a.data, cuts=raw_cuts, MC=False)          # as delivered, for the count and the check
dcut_i = {str(n): i for i, n in enumerate(dcut['names'])}
mfull = load_ATLAS(a.mc, MC=False)
mf = {str(n): i for i, n in enumerate(mfull['names'])}
mcut = load_ATLAS(a.mc, cuts=raw_cuts, MC=False)
mc_own = set(str(n) for n in mcut['names'])
log['n_data_histograms_in_file'] = len(dall['names'])
log['n_data_pass_raw_cuts_as_delivered'] = len(dcut['names'])
log['n_mc_pass_raw_cuts_own'] = len(mcut['names'])

out = {k: [] for k in ('names', 'edges', 'data', 'z_data', 'b_data', 'mc', 'mc_err', 'z_mc', 'b_mc', 'mc_own_pass',
                       'start_shift_bins', 'mc_padded_end_bins')}
fail = {}
n_check = 0
for i in sorted(range(len(dall['names'])), key=lambda i: str(dall['names'][i])):
    n = str(dall['names'][i])
    de, dc = np.asarray(dall['bin_edges'][i], float), np.asarray(dall['bin_content'][i], float)
    k = mf[n]
    me, mcc = np.asarray(mfull['bin_edges'][k], float), np.asarray(mfull['bin_content'][k], float)
    mer = np.asarray(mfull['bin_errors'][k], float)
    start = max(de[0], me[0])
    sd = int(np.where(np.isclose(de, start))[0][0])
    rng_, why = apply_histogram_cuts(raw_cuts, n, dc[sd:])
    if rng_ is None:
        fail[why] = fail.get(why, 0) + 1
        continue
    s0, s1 = sd + rng_[0], sd + rng_[1]
    e, c = de[s0:s1 + 1], dc[s0:s1]
    sm = int(np.where(np.isclose(me, e[0]))[0][0])
    nm = min(len(c), len(mcc) - sm)
    assert np.allclose(me[sm:sm + nm + 1], e[:nm + 1]), n
    mc_c = np.zeros(len(c)); mc_er = np.zeros(len(c))
    mc_c[:nm] = mcc[sm:sm + nm]; mc_er[:nm] = mer[sm:sm + nm]
    if sd == 0 and n in dcut_i:                                   # start unchanged: must equal load_ATLAS(cuts)
        j = dcut_i[n]
        assert np.array_equal(np.asarray(dcut['bin_edges'][j], float), e) and \
            np.array_equal(np.asarray(dcut['bin_content'][j], float), c), n
        n_check += 1
    z, b = run(c)
    zm, bm = run(mc_c)
    for key, v in (('names', n), ('edges', e), ('data', c), ('z_data', z), ('b_data', b), ('mc', mc_c),
                   ('mc_err', mc_er), ('z_mc', zm), ('b_mc', bm), ('mc_own_pass', n in mc_own),
                   ('start_shift_bins', sd), ('mc_padded_end_bins', len(c) - nm)):
        out[key].append(v)
names = out['names']
log['n_pass_raw_cuts_common_start'] = len(names)
log['raw_cut_failures_common_start'] = fail
log['n_start_moved'] = int(sum(x > 0 for x in out['start_shift_bins']))
log['n_mc_padded_end'] = int(sum(x > 0 for x in out['mc_padded_end_bins']))
log['n_checked_equal_to_load_ATLAS_cuts'] = n_check
log['as_delivered_pass_but_not_common_start'] = sorted(set(dcut_i) - set(names))
log['common_start_pass_but_not_as_delivered'] = sorted(set(names) - set(dcut_i))

# ---- (c) Poisson pseudo-experiments of the MC expectation. FAST version: per histogram, its P pseudo-experiments
# (same length) go through the network as ONE batch (the net has no batch-coupled layer; predict.py batches equal
# lengths the same way). Same seeds and draws as search_predict.py. Check: the first NCHK pseudo-experiments are also
# run one at a time; the job stops if any |dZ| > 1e-3.
NCHK = 3
t0 = time.time()
pe_counts = np.empty((a.npe, len(names)), dtype=object)
z_pe = np.empty((a.npe, len(names)), dtype=object)
chk = 0.0
for i, mc_c in enumerate(out['mc']):
    X = np.empty((a.npe, len(mc_c)), dtype=np.float32)
    for p in range(a.npe):
        rng = np.random.default_rng(np.random.SeedSequence(a.seed, spawn_key=(p, i)))
        X[p] = rng.poisson(np.clip(mc_c, 0, None))
    with torch.no_grad():
        Z = net(torch.from_numpy(X))[0].numpy()
    for p in range(a.npe):
        pe_counts[p, i] = X[p].astype(np.int32)
        z_pe[p, i] = Z[p].astype(np.float32)
    for p in range(NCHK):
        chk = max(chk, float(np.max(np.abs(run(X[p].astype(float))[0] - Z[p]))))
log['batch_vs_single_max_abs_dz_first3pe'] = chk
assert chk < 1e-3, chk
log['pe_seconds'] = round(time.time() - t0, 1)
log['n_mc_bins_negative'] = int(sum((m < 0).sum() for m in out['mc']))
log['n_predicted'] = len(names)

np.savez(a.out, log=json.dumps(log), pe_counts=pe_counts, z_pe=z_pe,
         **{k: np.array(v, dtype=object) for k, v in out.items()})
print(json.dumps({k: v for k, v in log.items() if k != 'raw_cuts'}, indent=1))
