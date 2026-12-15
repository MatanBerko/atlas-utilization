"""Step 1-3 of the LQ injection test: S+B processing, true significance, 5-sigma scaling and pseudo-experiments.

Writes (all into --work, a few files only):
  inputs.npz            per (sample, strength, histogram) row: names, windows, expected b and s in the window, true Z
  pe_input/bin_content.npy   ALL pseudo-experiments (S+B and B-only, both strengths), int64, BumpNet predict format
  pe_index.npz          for every pseudo-experiment: row, kind (0 = S+B, 1 = B-only), pe number
  build_summary.json    checks, scale factors, widths, top-10 lists, signal fractions cut
  hist_table.csv        one line per (sample, strength, histogram)
"""
import argparse
import csv
import json
import os
import time

import numpy as np

import lq_common as C

ap = argparse.ArgumentParser()
ap.add_argument('--inputs', required=True, help='folder holding CMS_delivary_14_Dec/ and CMS_delivary_13_Dec/')
ap.add_argument('--lists', required=True, help='full-run lists folder (train_pool_names.txt, heldout_names.txt, accepted_rejected_fullrun.txt)')
ap.add_argument('--work', required=True)
a = ap.parse_args()
os.makedirs(a.work, exist_ok=True)
t0 = time.time()
apply_cuts = C.bumpnet_cuts()
summary = {'raw_cuts': C.RAW_CUTS, 'first_bins_excluded': 'bins [floor(0.1 n), n) used for every maximum',
           'pe_seeds': f'numpy default_rng(SeedSequence({C.PE_ENTROPY}, spawn_key=(sample_index, strength_index, kind, row_in_set))), '
                       f'kind 0 = S+B, 1 = B-only; {C.N_PE} pseudo-experiments each, drawn as rng.poisson(mean, size=({C.N_PE}, n))'}

bkg = C.read_hists(f'{a.inputs}/CMS_delivary_14_Dec/MC_nopeakcut/{C.BKG_FILE}')
edges = next(iter(bkg.values()))[1]
assert len(edges) == 1001 and edges[0] == 0 and np.allclose(np.diff(edges), C.BIN_W)
centers = 0.5 * (edges[:-1] + edges[1:])


def strip(n):
    return n[4:] if n.startswith('ROI_') else n


def read_names(p):
    out = set()
    for line in open(p):
        t = line.strip().split()
        if t and not t[0].startswith('#'):
            out.add(strip(t[0]))
    return out


train_pool = read_names(f'{a.lists}/train_pool_names.txt')
heldout = read_names(f'{a.lists}/heldout_names.txt')


def shape_status(name):
    n = strip(name)
    return 'train' if n in train_pool else ('heldout' if n in heldout else 'not_a_training_shape')


summary['lists'] = {'train_pool': len(train_pool), 'heldout': len(heldout)}

# ---------- check 0: B-only processing reproduces the 13 Dec BumpNet/ cropped MC exactly ----------
crop13 = C.read_hists(f'{a.inputs}/CMS_delivary_13_Dec/BumpNet/{C.CROPPED13_FILE}')
n_same, bad = 0, []
for name, (v, e) in bkg.items():
    s0, e0 = C.peak_and_crop(v)
    cv, ce = crop13[name]
    if len(cv) == e0 - s0 and ce[0] == edges[s0] and ce[-1] == edges[e0] and np.array_equal(cv, v[s0:e0]):
        n_same += 1
    else:
        bad.append(name)
summary['check0_reproduce_13Dec_cropped_MC'] = {'names_bkg': len(bkg), 'names_13Dec': len(crop13),
                                                'identical_window_and_contents': n_same, 'different': bad[:20]}
print(f'check 0: {n_same}/{len(bkg)} background histograms reproduce the 13 Dec cropped MC exactly')


# ---------- per sample ----------
def evaluate(b_all, s_all, names, k):
    """Process every name at signal scale k. Returns list of row dicts (passing and failing)."""
    rows = []
    for name in names:
        b, s = b_all[name], s_all[name] * k
        sb = b + s
        p = C.process(sb, name, apply_cuts)
        r = {'name': name, **p}
        stot = s.sum()
        r['s_total'] = stot
        r['s_frac_peakcut'] = s[:p['peak_start']].sum() / stot if stot > 0 else np.nan
        if p['pass']:
            st, en = p['start'], p['end']
            bw, sw = b[st:en], s[st:en]
            z = C.zbin(sw, bw)
            r['zmax'], j = C.max_in_used(z)
            r['zpos'] = j                              # bin index inside the window
            zz = np.where(np.isfinite(z), z, -np.inf)
            r['zmax_all'] = float(zz.max())
            r['zpos_all'] = int(np.argmax(zz))
            r['s_frac_after_end'] = s[en:].sum() / stot if stot > 0 else np.nan
            r['s_frac_in_excluded10'] = sw[:C.first_used(en - st)].sum() / stot if stot > 0 else np.nan
            r['s_window'] = sw.sum()
            r['b_window'] = bw.sum()
            r['n_b_nonpos'] = int((bw <= 0).sum())
            r['b_win'] = bw
            r['s_win'] = sw
        rows.append(r)
    return rows


def best_z(rows):
    zs = [r['zmax'] for r in rows if r['pass']]
    return max(zs) if zs else 0.0


all_rows = []          # rows that pass, in set order
table = []
pe_bc, pe_row, pe_kind, pe_num = [], [], [], []
summary['samples'] = {}
for si, (key, mass, prod, fname) in enumerate(C.SAMPLES):
    sig = C.read_hists(f'{a.inputs}/CMS_delivary_14_Dec/LQ_signals/{fname}')
    names = sorted(set(sig) & set(bkg))
    assert all(np.array_equal(sig[n][1], edges) for n in names)
    b_all = {n: bkg[n][0] for n in names}
    s_all = {n: sig[n][0] for n in names}
    info = {'mass_gev': mass, 'production': prod, 'names_in_signal': len(sig), 'names_in_both': len(names)}
    # 5-sigma scale: bisection in log k so that the best histogram's true max Z (used range) = 5
    f = lambda k: best_z(evaluate(b_all, s_all, names, k))
    lo, hi = 1e-4, 1e4
    flo, fhi = f(lo), f(hi)
    assert flo < 5 < fhi, (key, flo, fhi)
    for _ in range(60):
        mid = np.sqrt(lo * hi)
        if f(mid) < 5:
            lo = mid
        else:
            hi = mid
    k5 = hi
    info['z5_scale_factor'] = k5
    info['z5_check_best_true_maxZ'] = f(k5)
    info['nominal_best_true_maxZ'] = f(1.0)
    for ki, (strength, k) in enumerate([('nominal', 1.0), ('z5', k5)]):
        rows = evaluate(b_all, s_all, names, k)
        passing = [r for r in rows if r['pass']]
        top = sorted(passing, key=lambda r: -r['zmax'])[:10]
        top_names = [r['name'] for r in top]
        sinfo = {'scale': k, 'n_pass': len(passing), 'n_fail': len(rows) - len(passing),
                 'fail_reasons': {x: sum(1 for r in rows if r['reason'] == x) for x in set(r['reason'] for r in rows if not r['pass'])},
                 'top10': [{'name': r['name'], 'true_maxZ': r['zmax'], 'true_pos_gev': float(centers[r['start'] + r['zpos']]),
                            'true_maxZ_all_bins': r['zmax_all'], 'window_gev': [float(edges[r['start']]), float(edges[r['end']])],
                            'n_bins': r['end'] - r['start'], 's_window': r['s_window'], 'b_window': r['b_window'],
                            's_frac_peakcut': r['s_frac_peakcut'], 's_frac_after_end': r['s_frac_after_end'],
                            's_frac_in_excluded10': r['s_frac_in_excluded10'], 'shape': shape_status(r['name']),
                            **C.widths_in_bins(s_all[r['name']])} for r in top]}
        # signal fractions cut by the peak removal (signal-weighted over all names; and over the m0b0 = mu+b histograms)
        stot = sum(r['s_total'] for r in rows)
        sinfo['s_frac_peakcut_all_names'] = sum(r['s_total'] * r['s_frac_peakcut'] for r in rows if r['s_total'] > 0) / stot
        mb = [r for r in rows if 'mass_m0b0_' in r['name']]
        mtot = sum(r['s_total'] for r in mb)
        sinfo['s_frac_peakcut_m0b0'] = sum(r['s_total'] * r['s_frac_peakcut'] for r in mb if r['s_total'] > 0) / mtot if mtot else None
        sinfo['n_m0b0_names'] = len(mb)
        sinfo['n_m0b0_pass'] = sum(r['pass'] for r in mb)
        # does the S+B peak start differ from the B-only peak start?
        sinfo['n_start_moved_by_signal'] = sum(1 for r in rows if r['peak_start'] != C.rightmost_highest(b_all[r['name']]))
        sinfo['n_true_max_in_excluded10'] = sum(1 for r in passing if r['zmax_all'] > r['zmax'] + 1e-9)
        info[strength] = sinfo
        for ri, r in enumerate(rows):
            line = {'sample': key, 'strength': strength, 'name': r['name'], 'shape': shape_status(r['name']),
                    'pass': int(r['pass']), 'reason': r['reason'], 'in_top10': int(r['name'] in top_names),
                    'peak_start_gev': edges[r['peak_start']], 's_total': r['s_total'], 's_frac_peakcut': r['s_frac_peakcut']}
            if r['pass']:
                line.update({'start_gev': edges[r['start']], 'end_gev': edges[r['end']], 'n_bins': r['end'] - r['start'],
                             'true_maxZ': r['zmax'], 'true_pos_gev': centers[r['start'] + r['zpos']],
                             'true_maxZ_all_bins': r['zmax_all'], 's_window': r['s_window'], 'b_window': r['b_window'],
                             's_frac_after_end': r['s_frac_after_end'], 'n_b_nonpos': r['n_b_nonpos']})
            table.append(line)
        for j, r in enumerate(passing):
            row = len(all_rows)
            all_rows.append({'sample': si, 'strength': ki, 'name': r['name'], 'start': r['start'], 'end': r['end'],
                             'b': r['b_win'], 's': r['s_win'], 'zmax': r['zmax'], 'zpos': r['zpos'],
                             'top10': int(r['name'] in top_names), 'rank': top_names.index(r['name']) if r['name'] in top_names else -1})
            for kind, mean in ((0, np.clip(r['b_win'] + r['s_win'], 0, None)), (1, np.clip(r['b_win'], 0, None))):
                rng = np.random.default_rng(np.random.SeedSequence(C.PE_ENTROPY, spawn_key=(si, ki, kind, j)))
                toys = rng.poisson(mean, size=(C.N_PE, len(mean))).astype(np.int64)
                for p in range(C.N_PE):
                    pe_bc.append(toys[p])
                    pe_row.append(row)
                    pe_kind.append(kind)
                    pe_num.append(p)
    summary['samples'][key] = info
    print(f'{key}: k5 = {k5:.4g}, nominal best true max Z = {info["nominal_best_true_maxZ"]:.2f}, '
          f'pass {info["nominal"]["n_pass"]}/{len(names)} (nominal) {info["z5"]["n_pass"]} (z5), {time.time() - t0:.0f} s')

# ---------- write ----------
obj = lambda xs: np.array(xs + [None], dtype=object)[:-1]
np.savez(f'{a.work}/inputs.npz',
         sample=np.array([r['sample'] for r in all_rows]), strength=np.array([r['strength'] for r in all_rows]),
         name=np.array([r['name'] for r in all_rows]), start=np.array([r['start'] for r in all_rows]),
         end=np.array([r['end'] for r in all_rows]), b=obj([r['b'] for r in all_rows]), s=obj([r['s'] for r in all_rows]),
         true_zmax=np.array([r['zmax'] for r in all_rows]), true_zpos=np.array([r['zpos'] for r in all_rows]),
         top10=np.array([r['top10'] for r in all_rows]), rank=np.array([r['rank'] for r in all_rows]),
         edges=edges, sample_keys=np.array([s[0] for s in C.SAMPLES]), sample_mass=np.array([s[1] for s in C.SAMPLES]),
         scale=np.array([[1.0, summary['samples'][s[0]]['z5_scale_factor']] for s in C.SAMPLES]))
os.makedirs(f'{a.work}/pe_input', exist_ok=True)
np.save(f'{a.work}/pe_input/bin_content.npy', obj(pe_bc), allow_pickle=True)
np.savez(f'{a.work}/pe_index.npz', row=np.array(pe_row), kind=np.array(pe_kind), pe=np.array(pe_num))
summary['n_rows'] = len(all_rows)
summary['n_pseudo_experiments'] = len(pe_bc)
summary['n_bins_pe_total'] = int(sum(len(x) for x in pe_bc))
with open(f'{a.work}/build_summary.json', 'w') as fh:
    json.dump(summary, fh, indent=1, default=float)
cols = ['sample', 'strength', 'name', 'shape', 'pass', 'reason', 'in_top10', 'peak_start_gev', 'start_gev', 'end_gev', 'n_bins',
        'true_maxZ', 'true_pos_gev', 'true_maxZ_all_bins', 's_total', 's_window', 'b_window', 's_frac_peakcut',
        's_frac_after_end', 'n_b_nonpos']
with open(f'{a.work}/hist_table.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=cols)
    w.writeheader()
    for r in table:
        w.writerow({c: (f'{r[c]:.6g}' if isinstance(r.get(c), float) else r.get(c, '')) for c in cols})
print(f'rows {len(all_rows)}, pseudo-experiments {len(pe_bc)}, done in {time.time() - t0:.0f} s')
