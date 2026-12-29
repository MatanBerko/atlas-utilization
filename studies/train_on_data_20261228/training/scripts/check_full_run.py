"""29 Dec 2026, training on data: copy of the 14 Dec check_full_run.py, "CMS MC" -> "CMS data", plus check C0:
 the smoothed shapes equal the stage 1 result (283 accepted, same names, bin contents and edges identical, curves equal to
 1e-6), the contents are whole numbers (data, not weighted simulation) and there are 110 functions.

Job 2: checks of the generated data BEFORE training. Exit code 1 if ANY check fails, so the training job (afterok on
this job) never starts on bad data. Writes <run>/checks/checks_result.txt (readable) and checks_result.json.

Reads: the 6 merged sets, <run>/provenance/*.npz (job 1), <run>/holdout/{train_pool,heldout}/NOSYS, <run>/functions,
and the committed lists in <ours>/lists (heldout_names.txt, train_pool_names.txt, generation_seeds.txt).
Checks:
 C1 size of every set: within 1% (--size_tol) of the requested 1,500,000 / 150,000 (--train_size); all arrays of a set have the same length.
 C2 signal share: sets with signal: every histogram has an injected signal (mu > 0); sets without: none has.
 C3 background mix: categories pure CMS data / pure function / combination (data+data, function+function, data+function).
    Training, validation and the 2 "training shapes" test sets: data share of the source shapes 60-72% (2/3 aimed),
    combined fraction 30-55% (fraction 0.5 asked; some copies stay nominal when no partner passes), all 3 combination
    kinds present. Held-out sets: 100% CMS data, no combination.
 C4 hold-out: committed lists == the run's lists; disjoint; together = all accepted shapes; 25% held out. No held-out
    name appears as a source shape OR as a combination partner in training, validation or the training-shapes test
    sets; held-out sets use held-out shapes only. Content: every non-combined histogram's background is bit-identical
    to the pool shape of that name; every combined background has its source shape's length (the combination stops at
    B's length, so no step can appear).
 C5 bin counts: all >= 25 (min_num_bins); per set the range of lengths; training/validation lengths only those of
    the pool shapes.
 C6 seeds: the piece seeds recorded in the provenance == lists/generation_seeds.txt.
 C7 sanity: no NaN/inf in bin_content and true_z; bin_content >= 0 (Poisson counts).
Usage: python check_full_run.py --run_dir <run> --lists_dir <ours/lists>
"""
import argparse, json, os, sys, time
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('--run_dir', required=True); ap.add_argument('--lists_dir', required=True)
ap.add_argument('--train_size', type=int, default=1_500_000)   # validation and each test set: train_size / 10
ap.add_argument('--stage1', required=True)                     # data_smoothed.npz of stage 1
ap.add_argument('--size_tol', type=float, default=0.01)        # allowed relative deviation from the requested size
a = ap.parse_args()
TR, TE = a.train_size, a.train_size // 10
D = a.run_dir
SETS = {'train': ('merged/train/percent_with_signal_1.0', TR, True, 'trainshapes'),
        'val': ('merged/val/percent_with_signal_1.0', TE, True, 'trainshapes'),
        'test_trainshapes_sig': ('merged/test/trainshapes/percent_with_signal_1.0', TE, True, 'trainshapes'),
        'test_trainshapes_nosig': ('merged/test/trainshapes/percent_with_signal_0.0', TE, False, 'trainshapes'),
        'test_heldout_sig': ('merged/test/heldout/percent_with_signal_1.0', TE, True, 'heldout'),
        'test_heldout_nosig': ('merged/test/heldout/percent_with_signal_0.0', TE, False, 'heldout')}
results, lines = [], []


def check(cid, setname, ok, detail):
    results.append({'check': cid, 'set': setname, 'pass': bool(ok), 'detail': detail})
    line = f'[{"PASS" if ok else "FAIL"}] {cid} {setname}: {detail}'
    lines.append(line); print(line, flush=True)


def info(text):
    lines.append('       ' + text); print('       ' + text, flush=True)


def read_list(p):
    return [l.strip() for l in open(p) if l.strip() and not l.startswith('#')]


def npy_names(d):
    return [str(np.ravel(x)[0]) for x in np.load(f'{d}/names.npy', allow_pickle=True)]


t_start = time.time()
# ---------- hold-out lists (C4, part 1)
pool_dir, held_dir = f'{D}/holdout/train_pool/NOSYS', f'{D}/holdout/heldout/NOSYS'
pool_names, held_names = npy_names(pool_dir), npy_names(held_dir)
smoothed_names = npy_names(f'{D}/smoothed/NOSYS')
c_pool, c_held = read_list(f'{a.lists_dir}/train_pool_names.txt'), read_list(f'{a.lists_dir}/heldout_names.txt')
check('C4', 'lists', c_pool == pool_names and c_held == held_names,
      f'committed lists equal the run\'s hold-out folders ({len(c_pool)} training-pool, {len(c_held)} held-out names)')
check('C4', 'lists', not set(pool_names) & set(held_names) and sorted(pool_names + held_names) == sorted(smoothed_names),
      f'disjoint, and together exactly the {len(smoothed_names)} accepted shapes')
frac = len(held_names) / len(smoothed_names)
check('C4', 'lists', abs(len(held_names) - round(0.25 * len(smoothed_names))) == 0,
      f'{len(held_names)} of {len(smoothed_names)} held out = {frac:.1%} (round(25%))')
s1 = np.load(a.stage1, allow_pickle=True); s1 = {str(s1['names'][i]): i for i in np.where(s1['accepted'])[0]}, {k: s1[k] for k in ('background', 'bin_content', 'bin_edges')}
now = {k: np.load(f'{D}/smoothed/NOSYS/{k}.npy', allow_pickle=True) for k in s1[1]}
f = lambda x: np.asarray(x, float)
check('C0', 'smoothing', len(smoothed_names) == 283 and set(smoothed_names) == set(s1[0]), f'{len(smoothed_names)} accepted shapes (283), same names as stage 1')
pairs = [(i, s1[0][n]) for i, n in enumerate(smoothed_names) if n in s1[0]]
same = all(np.array_equal(f(now[k][i]), f(s1[1][k][j])) for i, j in pairs for k in ('bin_content', 'bin_edges'))
dev = [np.max(np.abs(f(now['background'][i]) / f(s1[1]['background'][j]) - 1)) if len(now['background'][i]) == len(s1[1]['background'][j]) else np.inf for i, j in pairs]
check('C0', 'smoothing', same and max(dev) < 1e-6, f'bin contents and edges identical to stage 1: {same}; largest relative difference of the curves {max(dev):.1e}; {sum(d == 0 for d in dev)} of {len(dev)} curves bit-identical')
whole = all(np.array_equal(f(c), np.round(f(c))) for c in now['bin_content'])
falling = sum(bool(np.all(np.diff(f(b)) < 0)) for b in now['background'])
check('C0', 'smoothing', whole and falling == len(smoothed_names), f'all bin contents are whole numbers: {whole}; strictly falling curves: {falling}')
func_names = npy_names(f'{D}/functions')
check('C0', 'functions', len(func_names) == 110, f'{len(func_names)} function shapes (110 on 14 Dec)')
check('C4', 'lists', not set(func_names) & set(held_names), f'{len(func_names)} function shapes, none named like a held-out shape')
pool_shapes = dict(zip(pool_names, np.load(f'{pool_dir}/background.npy', allow_pickle=True)))
pool_shapes.update(zip(func_names, np.load(f'{D}/functions/background.npy', allow_pickle=True)))
held_shapes = dict(zip(held_names, np.load(f'{held_dir}/background.npy', allow_pickle=True)))
pool_shapes = {k: np.asarray(v, float)[np.isfinite(np.asarray(v, float))] for k, v in pool_shapes.items()}
held_shapes = {k: np.asarray(v, float)[np.isfinite(np.asarray(v, float))] for k, v in held_shapes.items()}
held_set, pool_set, mc_pool = set(held_names), set(pool_names), set(pool_names)
info(f'input shapes for training: {len(pool_names)} CMS data + {len(func_names)} functions = {len(pool_names) + len(func_names)} '
     f'({len(pool_names) / (len(pool_names) + len(func_names)):.1%} data); held-out: {len(held_names)} CMS data')
info('Hold-out guarantee from the code (in addition to the data checks below): generate.py builds every histogram, and '
     'every combination partner, only from the shapes in the folders given as --input_paths (_combine_shapes picks '
     'partners among the loaded "shapes"); the workflow gives training/validation/"trainshapes" tests only '
     'holdout/train_pool/NOSYS + functions, and function.py takes its dynamic range from train_pool only.')

# ---------- seeds (C6)
seeds = {}
for l in read_list(f'{a.lists_dir}/generation_seeds.txt'):
    k, v = l.split('\t'); seeds.setdefault(k, []).append(int(v))

summary = {}
for label, (rel, requested, with_signal, shapes) in SETS.items():
    t0 = time.time()
    d = f'{D}/{rel}'
    arr = {k: np.load(f'{d}/{k}.npy', allow_pickle=True) for k in
           ['names', 'background', 'bin_content', 'true_z', 'wanted_z_and_mu', 'bin_edges', 'signal_shape']}
    arr['names'] = arr['names'].reshape(-1)
    n = len(arr['names'])
    lens = {k: len(v) for k, v in arr.items()}
    pv = np.load(f'{D}/provenance/{label}.npz', allow_pickle=True)
    table = [str(x) for x in pv['name_table']]
    host = [table[i] for i in pv['host_idx']]
    part = [table[i] if i >= 0 else '' for i in pv['partner_idx']]
    # C1
    check('C1', label, len(set(lens.values())) == 1 and len(host) == n and abs(n - requested) <= a.size_tol * requested,
          f'{n:,} histograms (requested {requested:,}, {100 * (n - requested) / requested:+.2f}%); all arrays and the provenance {len(host):,} long')
    # C2
    mu = np.array([float(np.ravel(x)[1]) for x in arr['wanted_z_and_mu']])
    share = float((mu > 0).mean())
    sig_sum = np.array([float(np.sum(np.asarray(s, float))) for s in arr['signal_shape']])
    check('C2', label, share == 1.0 if with_signal else share == 0.0,
          f'share with injected signal (mu > 0): {share:.4%} (expected {"100%" if with_signal else "0%"}); '
          f'median injected Z {np.median([float(np.ravel(x)[0]) for x in arr["wanted_z_and_mu"]]):.2f}; '
          f'signal-shape sum > 0 in {(sig_sum * (mu > 0) > 0).mean():.4%}')
    # C3
    is_mc = np.array([h.startswith('mass_') for h in host]); comb = np.array([p != '' for p in part])
    p_mc = np.array([p.startswith('mass_') for p in part])
    cat = {'pure CMS data': int((is_mc & ~comb).sum()), 'pure function': int((~is_mc & ~comb).sum()),
           'combination data+data': int((is_mc & comb & p_mc).sum()), 'combination function+function': int((~is_mc & comb & ~p_mc).sum()),
           'combination data+function': int((comb & (is_mc != p_mc)).sum())}
    fr = {k: v / n for k, v in cat.items()}
    mc_src, comb_fr = float(is_mc.mean()), float(comb.mean())
    info(f'{label} mix: ' + ', '.join(f'{k} {v:,} ({fr[k]:.1%})' for k, v in cat.items()) +
         f'; source shape data {mc_src:.1%}, combined {comb_fr:.1%}')
    if shapes == 'trainshapes':
        ok = 0.60 <= mc_src <= 0.72 and 0.30 <= comb_fr <= 0.55 and all(cat[k] > 0 for k in cat if k.startswith('combination'))
        check('C3', label, ok, f'source data share {mc_src:.1%} (60-72%), combined {comb_fr:.1%} (30-55%), all 3 combination kinds present')
    else:
        check('C3', label, mc_src == 1.0 and comb_fr == 0.0, f'held-out set: source data share {mc_src:.1%} (100%), combined {comb_fr:.1%} (0%)')
    # C4: names
    if shapes == 'trainshapes':
        bad_h = sum(h in held_set for h in host); bad_p = sum(p in held_set for p in part if p)
        unknown = sum(h not in pool_shapes for h in host) + sum(p not in pool_shapes for p in part if p)
        check('C4', label, bad_h == 0 and bad_p == 0 and unknown == 0,
              f'held-out names as source shape: {bad_h}, as combination partner: {bad_p}; names not in training pool or functions: {unknown}')
        ref = pool_shapes
    else:
        bad = sum(h not in held_set for h in host)
        check('C4', label, bad == 0 and not comb.any(), f'source shapes not held-out: {bad}; combined: {int(comb.sum())}')
        ref = held_shapes
    # C4: content
    n_nom_bad = n_comb_len_bad = n_comb_same = 0
    for i in range(n):
        b = np.asarray(arr['background'][i], float); src = ref.get(host[i])
        if src is None:
            n_nom_bad += 1; continue
        if not comb[i]:
            n_nom_bad += not np.array_equal(b, src)
        else:
            n_comb_len_bad += len(b) != len(src)
            n_comb_same += len(b) == len(src) and np.array_equal(b, src)
    check('C4', label, n_nom_bad == 0 and n_comb_len_bad == 0,
          f'non-combined backgrounds bit-identical to their source shape: {int((~comb).sum()) - n_nom_bad:,} of {int((~comb).sum()):,}; '
          f'combined backgrounds with the source shape\'s length: {int(comb.sum()) - n_comb_len_bad:,} of {int(comb.sum()):,} '
          f'(identical to the source shape itself, i.e. w = 1 in effect: {n_comb_same})')
    # C5
    nb = np.array([len(np.asarray(x)) for x in arr['bin_content']])
    nbg = np.array([len(np.asarray(x)) for x in arr['background']])
    allowed = {len(v) for v in ref.values()}
    check('C5', label, nb.min() >= 25 and np.array_equal(nb, nbg) and set(np.unique(nb)) <= allowed,
          f'bins per histogram {nb.min()}-{nb.max()} (median {int(np.median(nb))}); all >= 25; every length is one of the '
          f'{len(allowed)} input-shape lengths ({min(allowed)}-{max(allowed)})')
    # C6
    split = 'train' if label == 'train' else 'val' if label == 'val' else 'test'
    got = list(dict.fromkeys(int(s) for s in pv['piece_seed']))
    check('C6', label, got == seeds[split], f'{len(got)} piece seeds in merge order == lists/generation_seeds.txt [{split}]')
    # C7
    nan_bc = sum(not np.all(np.isfinite(np.asarray(x, float))) for x in arr['bin_content'])
    nan_tz = sum(not np.all(np.isfinite(np.asarray(x, float))) for x in arr['true_z'])
    neg = sum(np.any(np.asarray(x, float) < 0) for x in arr['bin_content'])
    check('C7', label, nan_bc == 0 and nan_tz == 0 and neg == 0,
          f'histograms with NaN/inf bin content: {nan_bc}, NaN/inf true Z: {nan_tz}, negative bin content: {neg}')
    tz = np.array([np.max(np.asarray(z, float)[int(0.1 * len(z)):]) for z in arr['true_z']])
    summary[label] = {'n': n, 'requested': requested, 'categories': cat, 'source_mc_share': mc_src, 'combined_share': comb_fr,
                      'nbins_min': int(nb.min()), 'nbins_max': int(nb.max()), 'nbins_median': float(np.median(nb)),
                      'true_max_z_median_excl_first10pct': float(np.median(tz)), 'true_max_z_gt5': float((tz > 5).mean()),
                      'seconds': round(time.time() - t0, 1)}
    info(f'{label}: true max Z (first 10% of bins ignored) median {np.median(tz):.2f}, > 5 in {(tz > 5).mean():.1%}; {time.time() - t0:.0f} s')
    del arr

n_fail = sum(not r['pass'] for r in results)
head = (f'CHECKS of the generated samples (training on data), {time.strftime("%Y-%m-%d %H:%M:%S")}: {len(results)} checks, {n_fail} FAILED -> '
        f'{"ALL PASSED: training may start" if n_fail == 0 else "FAILED: training must NOT start"} ({time.time() - t_start:.0f} s)')
os.makedirs(f'{D}/checks', exist_ok=True)
open(f'{D}/checks/checks_result.txt', 'w').write(head + '\n\n' + '\n'.join(lines) + '\n')
json.dump({'n_checks': len(results), 'n_failed': n_fail, 'results': results, 'summary': summary},
          open(f'{D}/checks/checks_result.json', 'w'), indent=1)
print(head)
sys.exit(1 if n_fail else 0)
