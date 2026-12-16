"""LQ injection into REAL CMS 2016 G+H data (16 Dec 2026): build, predict, scan. Runs in one PBS job (CPU).

Background = the real data with peak removal OFF and Z cut ON (cms_nocuts_20261215/data_builds/zcut_on_peak_off,
0-10 TeV, 1000 x 10 GeV, integer counts). The data are NOT re-fluctuated.
Signals   = the 7 LQ samples of CMS_delivary_14_Dec/LQ_signals (nopeakcut, sigma x BR x L at 16.393 fb-1).

For each sample (si), strength (ki: 0 = nominal x1, 1 = z5) and pseudo-experiment p = 0..99, for every data
histogram name i (sorted list of the 313 data names) that has a signal histogram:
  1. injected signal = Poisson(k * expected signal) per bin on the full 0-10 TeV grid (whole numbers, as real data),
     seeds: numpy default_rng(SeedSequence(20261216, spawn_key=(si, ki, i))) drawing a (100, 1000) array, row p;
  2. sum = data + injected signal;
  3. lq_common.process(sum): standard peak removal (rightmost highest bin) + 13 Dec cropping (first..last bin != 0),
     then BumpNet's own apply_histogram_cuts (min_num_bins 25, min_total_events 100, min_num_events 1.0,
     min_first_last_drop 10), all on the SUM ("cut together"); each pseudo-experiment gets its own window;
  4. the network (run full_20261214, network 152430741, best_model.ckpt), loaded and called exactly as the validated
     wrapper (../realdata_search_20261215/search_predict_fast.py), batched per histogram (equal-length rows);
  5. scan: max predicted Z and its position over bins [floor(0.1 n), n) of the window.
Data histograms with no signal histogram, or whose drawn signal is 0 in every bin, are the data alone.
The data alone is processed the same way (its window is checked equal to BumpNet's load_ATLAS(cuts=raw_cuts) of the
13 Dec cropped data file).

Expected (Asimov) significance, an ESTIMATE used for the z5 scale: per bin Z = sqrt(2[(s+b) ln(1+s/b) - s]) with
s = k * expected signal and b = the observed data count in that bin (bins with b = 0 skipped), in the window found
on data + k * expected signal, maximised over [floor(0.1 n), n). z5 scale: bisection in log k (60 steps) so that the
best histogram's expected max Z = 5.

Outputs (in --out, few files):
  data_alone.npz          data-alone windows, Z, BumpNet background, scan
  scan_<sample>.npz       compact: pass/start/end/maxZ/max position per (strength, pe, histogram) + expected info
  zfull_<sample>.npz      every predicted Z array (float32), and the injected-signal draws in the window (int32)
  detail_<sample>.npz     for the 3 best (expected) histograms per strength, pe 0..4: counts, signal, Z, background
  build_log.json
"""
import argparse
import json
import sys
import time

import numpy as np
import torch
import uproot
import yaml

ap = argparse.ArgumentParser()
ap.add_argument('--bumpnet', required=True)
ap.add_argument('--config', required=True)
ap.add_argument('--ckpt', required=True)
ap.add_argument('--data', required=True, help='peak-off, Z-cut-on data, uncropped (0-10 TeV)')
ap.add_argument('--data13', required=True, help='13 Dec cropped BumpNet data (for the load_ATLAS window check)')
ap.add_argument('--sigdir', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--npe', type=int, default=100)
ap.add_argument('--samples', default='all')
a = ap.parse_args()

sys.dont_write_bytecode = True
sys.path.insert(0, a.bumpnet)
sys.path.insert(0, f'{a.bumpnet}/ml_scripts')
import lq_common as C  # noqa: E402
from utilities.data_loading import load_ATLAS, apply_histogram_cuts  # noqa: E402
from models.Znet3 import Znet  # noqa: E402

ENTROPY = 20261216
t00 = time.time()
raw_cuts = yaml.safe_load(open(a.config))['raw_cuts']
assert all(raw_cuts[k] == C.RAW_CUTS[k] for k in ('min_num_bins', 'min_total_events', 'min_num_events',
                                                   'min_first_last_drop')), raw_cuts
log = {'raw_cuts_run_config': raw_cuts, 'ckpt': a.ckpt, 'npe': a.npe, 'entropy': ENTROPY,
       'seed_rule': f'default_rng(SeedSequence({ENTROPY}, spawn_key=(sample_index, strength_index, hist_index))).'
                    f'poisson(k*s, size=(npe, 1000)), row = pe', 'torch': torch.__version__}

# ---- network, exactly as predict.py / predict_real.py / search_predict_fast.py load it
net = Znet()
ck = torch.load(a.ckpt, map_location=torch.device('cpu'))
sd = {k.replace('net.', ''): v for k, v in ck['state_dict'].items()}
res = net.load_state_dict(sd, strict=False)
assert not res.missing_keys and not res.unexpected_keys, res
net.eval()
log['anscombe'] = float(net.anscombe)
log['epoch'] = ck.get('epoch')


def run_batch(X):
    with torch.no_grad():
        z, b = net(torch.from_numpy(np.asarray(X, dtype=np.float32)))
    return z.numpy(), b.numpy()


def read(path):
    out = {}
    with uproot.open(path) as f:
        for k in f.keys(cycle=False):
            h = f[k]
            out[k] = (np.asarray(h.values(), dtype=float), np.asarray(h.axis().edges(), dtype=float))
    return out


D = read(a.data)
names = sorted(D)
NH = len(names)
edges = D[names[0]][1]
assert len(edges) == 1001 and edges[0] == 0 and np.allclose(np.diff(edges), 10)
assert all(np.array_equal(D[n][1], edges) for n in names)
cent = 0.5 * (edges[:-1] + edges[1:])
data = np.array([D[n][0] for n in names])          # (313, 1000)
assert np.all(data >= 0) and np.all(data == np.round(data))


def process(v, name):
    return C.process(v, name, apply_histogram_cuts)


def scan(z):
    n = len(z)
    e0 = C.first_used(n)
    j = int(np.argmax(z[e0:]))
    return float(z[e0 + j]), e0 + j


# ---- data alone
t0 = time.time()
dwin = [process(data[i], names[i]) for i in range(NH)]
dcut = load_ATLAS(a.data13, cuts=raw_cuts, MC=False)
dref = {str(n): (np.asarray(e, float), np.asarray(c, float)) for n, e, c in
        zip(dcut['names'], dcut['bin_edges'], dcut['bin_content'])}
chk_same, chk_bad = 0, []
for i, n in enumerate(names):
    w = dwin[i]
    key = n[4:] if n.startswith('ROI_') else n
    r = dref.get(n, dref.get(key))
    if w['pass'] != (r is not None):
        chk_bad.append((n, 'pass differs'))
        continue
    if r is None:
        continue
    if np.array_equal(r[0], edges[w['start']:w['end'] + 1]) and np.array_equal(r[1], data[i, w['start']:w['end']]):
        chk_same += 1
    else:
        chk_bad.append((n, 'window/contents differ'))
log['data_alone_check_vs_load_ATLAS_13Dec_cuts'] = {'n_load_ATLAS_pass': len(dref), 'identical': chk_same,
                                                    'bad': chk_bad[:20]}
assert not chk_bad and chk_same == len(dref), chk_bad[:5]
d_pass = np.array([w['pass'] for w in dwin])
d_start = np.array([w.get('start', -1) for w in dwin])
d_end = np.array([w.get('end', -1) for w in dwin])
d_z, d_b, d_maxz, d_pos = [None] * NH, [None] * NH, np.full(NH, np.nan), np.full(NH, -1)
for i in np.nonzero(d_pass)[0]:
    z, b = run_batch(data[i, d_start[i]:d_end[i]][None, :])
    d_z[i], d_b[i] = z[0].astype(np.float32), b[0].astype(np.float32)
    d_maxz[i], d_pos[i] = scan(z[0])
obj = lambda xs: np.array(list(xs) + [None], dtype=object)[:-1]  # noqa: E731
np.savez(f'{a.out}/data_alone.npz', names=np.array(names), edges=edges, data=data, passed=d_pass, start=d_start,
         end=d_end, z=obj(d_z), b=obj(d_b), maxz=d_maxz, pos=d_pos)
log['data_alone'] = {'n_hist': NH, 'n_pass': int(d_pass.sum()), 'n_flagged': int(np.nansum(d_maxz > 5)),
                     'max_maxz': float(np.nanmax(d_maxz)), 'seconds': round(time.time() - t0, 1)}
print('data alone:', log['data_alone'], flush=True)


def expected(s_exp, k, bfloor=0.0):
    """Asimov per-histogram info at scale k (ESTIMATE): window on data + k*s, Z with b = data (bins with 0 data
    events skipped). bfloor > 0 only for the recorded alternative scale (b = max(data, bfloor)); never used for PEs."""
    out = {}
    for i, n in enumerate(names):
        if s_exp[i] is None:
            continue
        s = k * s_exp[i]
        w = process(data[i] + s, n)
        r = {'pass': w['pass'], 's_total': float(s.sum())}
        if w['pass']:
            st, en = w['start'], w['end']
            z = C.zbin(s[st:en], np.maximum(data[i, st:en], bfloor))   # NaN where b = 0 (skipped)
            mz, j = C.max_in_used(z)
            r.update({'start': st, 'end': en, 'zmax': mz, 'zpos_bin': j, 'zpos_gev': float(cent[st + j]),
                      's_window': float(s[st:en].sum()), 'b_window': float(data[i, st:en].sum()),
                      'peak_start_moved_by_signal': int(w['peak_start'] != C.rightmost_highest(data[i])),
                      's_frac_before_window': float(s[:st].sum() / s.sum()) if s.sum() > 0 else np.nan,
                      's_frac_after_window': float(s[en:].sum() / s.sum()) if s.sum() > 0 else np.nan,
                      'z': z, 's_win': s[st:en]})
        out[i] = r
    return out


def best(ex):
    zs = [r['zmax'] for r in ex.values() if r['pass']]
    return max(zs) if zs else 0.0


samples = C.SAMPLES if a.samples == 'all' else [s for s in C.SAMPLES if s[0] in a.samples.split(',')]
log['samples'] = {}
for key, mass, prod, fname in samples:
    si = [s[0] for s in C.SAMPLES].index(key)
    t0 = time.time()
    S = read(f'{a.sigdir}/{fname}')
    assert all(np.array_equal(S[n][1], edges) for n in S)
    missing = sorted(set(S) - set(names))          # signal names with no data histogram: cannot be injected
    miss_sig = {n: float(np.clip(S[n][0], 0, None).sum()) for n in missing}
    assert all(v < 1e-3 for v in miss_sig.values()), miss_sig
    s_exp = [np.clip(S[n][0], 0, None) if n in S else None for n in names]
    info = {'mass_gev': mass, 'production': prod, 'n_signal_hists': len(S), 'n_data_hists': NH,
            'n_negative_signal_bins_set_to_0': int(sum((S[n][0] < 0).sum() for n in S)),
            'signal_names_not_in_data_and_their_signal': miss_sig}
    f = lambda k: best(expected(s_exp, k))  # noqa: E731
    lo, hi = 1e-4, 1e4
    assert f(lo) < 5 < f(hi), (key, f(lo), f(hi))
    for _ in range(60):
        mid = np.sqrt(lo * hi)
        if f(mid) < 5:
            lo = mid
        else:
            hi = mid
    k5 = hi
    info['z5_scale_factor'] = k5
    # recorded alternative only (no pseudo-experiments): the same scale with b floored at 1 event per bin
    fa = lambda k: best(expected(s_exp, k, 1.0))  # noqa: E731
    lo, hi = 1e-4, 1e4
    for _ in range(60):
        mid = np.sqrt(lo * hi)
        if fa(mid) < 5:
            lo = mid
        else:
            hi = mid
    info['alt_z5_scale_factor_b_floor_1_event'] = hi
    info['alt_nominal_best_expected_maxZ_b_floor_1_event'] = fa(1.0)
    info['nominal_best_expected_maxZ'] = f(1.0)
    info['z5_check_best_expected_maxZ'] = f(k5)
    scales = [1.0, k5]
    PASS = np.zeros((2, a.npe, NH), bool)
    START = np.full((2, a.npe, NH), -1, np.int16)
    END = np.full((2, a.npe, NH), -1, np.int16)
    MAXZ = np.full((2, a.npe, NH), np.nan, np.float32)
    POS = np.full((2, a.npe, NH), -1, np.int16)          # bin index inside the window
    NSIG = np.zeros((2, a.npe, NH), np.int32)            # injected signal events inside the window
    NSIG_ALL = np.zeros((2, a.npe, NH), np.int32)        # injected signal events, full grid
    ZF = np.empty((2, a.npe, NH), dtype=object)
    SIGW = np.empty((2, a.npe, NH), dtype=object)
    exp_out = []
    detail = {}
    exp_top3 = {}
    batch_check = 0.0
    n_dedup = 0
    for ki, k in enumerate(scales):
        ex = expected(s_exp, k)
        top = sorted([i for i, r in ex.items() if r['pass']], key=lambda i: -ex[i]['zmax'])
        top3 = top[:3]
        for i in top3:
            exp_top3[(ki, i)] = (ex[i]['start'], ex[i]['end'], ex[i]['s_win'], ex[i]['z'])
        for i in range(NH):
            r = ex.get(i)
            exp_out.append({'strength': ki, 'hist': i, 'has_signal': r is not None,
                            **({kk: vv for kk, vv in r.items() if kk not in ('z', 's_win')} if r else {}),
                            'rank': top.index(i) if i in top else -1,
                            **(C.widths_in_bins(s_exp[i]) if r else {})})
        for i in range(NH):
            if s_exp[i] is None:
                toys = np.zeros((a.npe, 1000), np.int64)
            else:
                rng = np.random.default_rng(np.random.SeedSequence(ENTROPY, spawn_key=(si, ki, i)))
                toys = rng.poisson(k * s_exp[i], size=(a.npe, 1000))
            NSIG_ALL[ki, :, i] = toys.sum(1)
            groups = {}
            for p in range(a.npe):
                if toys[p].sum() == 0:                      # identical to the data alone
                    PASS[ki, p, i] = d_pass[i]
                    if d_pass[i]:
                        START[ki, p, i], END[ki, p, i] = d_start[i], d_end[i]
                        MAXZ[ki, p, i], POS[ki, p, i] = d_maxz[i], d_pos[i]
                        ZF[ki, p, i] = d_z[i]
                        SIGW[ki, p, i] = np.zeros(d_end[i] - d_start[i], np.int32)
                    continue
                v = data[i] + toys[p]
                w = process(v, names[i])
                if not w['pass']:
                    continue
                PASS[ki, p, i] = True
                st, en = w['start'], w['end']
                START[ki, p, i], END[ki, p, i] = st, en
                SIGW[ki, p, i] = toys[p, st:en].astype(np.int32)
                NSIG[ki, p, i] = int(toys[p, st:en].sum())
                groups.setdefault(en - st, []).append((p, st, en))
            for L, items in groups.items():
                X = np.array([data[i, st:en] + toys[p, st:en] for p, st, en in items], dtype=np.float32)
                # de-duplicate identical rows (same window and same content)
                keyrows = {}
                uniq, inv = [], []
                for row, (p, st, en) in zip(X, items):
                    kk = (st, row.tobytes())
                    if kk not in keyrows:
                        keyrows[kk] = len(uniq)
                        uniq.append(row)
                    inv.append(keyrows[kk])
                n_dedup += len(items) - len(uniq)
                Z, B = run_batch(np.array(uniq))
                if batch_check == 0.0 or i % 50 == 0:       # batched vs one at a time
                    z1, _ = run_batch(np.array(uniq[:1]))
                    batch_check = max(batch_check, float(np.max(np.abs(z1[0] - Z[0]))) + 1e-12)
                for (p, st, en), u in zip(items, inv):
                    zz = Z[u].astype(np.float32)
                    ZF[ki, p, i] = zz
                    MAXZ[ki, p, i], POS[ki, p, i] = scan(zz)
                    if i in top3 and p < 5:
                        detail[(ki, p, i)] = (data[i, st:en].copy(), toys[p, st:en].copy(), zz, B[u].astype(np.float32))
            if i in top3:
                for p in range(min(5, a.npe)):
                    if (ki, p, i) not in detail and PASS[ki, p, i]:
                        st, en = START[ki, p, i], END[ki, p, i]
                        detail[(ki, p, i)] = (data[i, st:en].copy(), np.zeros(en - st), d_z[i], d_b[i])
        print(f'{key} strength {ki} (k = {k:.4g}) done, {time.time() - t0:.0f} s', flush=True)
    assert batch_check < 1e-3, batch_check
    info['batch_vs_single_max_abs_dz'] = batch_check
    info['n_rows_deduplicated'] = n_dedup
    info['seconds'] = round(time.time() - t0, 1)
    ecols = sorted({c for r in exp_out for c in r})
    np.savez(f'{a.out}/scan_{key}.npz', names=np.array(names), edges=edges, scales=np.array(scales), passed=PASS,
             start=START, end=END, maxz=MAXZ, pos=POS, nsig_window=NSIG, nsig_all=NSIG_ALL,
             expected=json.dumps(exp_out, default=float), expected_cols=np.array(ecols),
             info=json.dumps(info, default=float))
    np.savez(f'{a.out}/zfull_{key}.npz', z=ZF, sig_window=SIGW)
    dk = sorted(detail)
    np.savez(f'{a.out}/detail_{key}.npz', keys=np.array(dk), data=obj(detail[x][0] for x in dk),
             sig=obj(detail[x][1] for x in dk), z=obj(detail[x][2] for x in dk), b=obj(detail[x][3] for x in dk),
             start=np.array([START[x] for x in dk]), end=np.array([END[x] for x in dk]),
             exp_keys=np.array(sorted(exp_top3)), exp_start=np.array([exp_top3[x][0] for x in sorted(exp_top3)]),
             exp_end=np.array([exp_top3[x][1] for x in sorted(exp_top3)]),
             exp_s=obj(exp_top3[x][2] for x in sorted(exp_top3)), exp_z=obj(exp_top3[x][3] for x in sorted(exp_top3)))
    log['samples'][key] = info
    print(key, json.dumps(info, default=float), flush=True)

log['seconds_total'] = round(time.time() - t00, 1)
json.dump(log, open(f'{a.out}/build_log.json', 'w'), indent=1, default=float)
print('done', log['seconds_total'], 's')
