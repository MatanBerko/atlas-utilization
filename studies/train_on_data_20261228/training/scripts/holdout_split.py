"""Hold-out of a fraction of the accepted smoothed CMS MC shapes (arXiv:2501.05603 sec. 3.2.1), by COPYING.

Reads the smoothing output folder (BumpNet format: background.npy, bin_edges.npy, names.npy, bin_content.npy, ...,
one entry per accepted histogram) and writes two NEW folders in the same format:
  <train_pool_dir>: the (1 - fraction) of the shapes used for training/validation (and for the analytic functions'
                    dynamic range and the "training shapes" test sets)
  <heldout_dir>:    the held-out fraction, used ONLY for the held-out test sets
The input folder is only read; nothing is moved or deleted. Selection: rng = numpy.random.default_rng(seed);
p = rng.permutation(N); the first round(fraction * N) indices of p are held out. Both subsets keep the input order.
Each output folder also gets names.txt (one name per line) and holdout_info.yaml.
Usage: python holdout_split.py --input_dir D --train_pool_dir A --heldout_dir B --fraction 0.25 --seed 2026
"""
import argparse, glob, os
import numpy as np, yaml

ap = argparse.ArgumentParser()
ap.add_argument('--input_dir', required=True); ap.add_argument('--train_pool_dir', required=True)
ap.add_argument('--heldout_dir', required=True); ap.add_argument('--fraction', type=float, required=True)
ap.add_argument('--seed', type=int, required=True)
a = ap.parse_args()

names = np.load(f'{a.input_dir}/names.npy', allow_pickle=True)
N = len(names)
name_str = [str(np.ravel(x)[0]) for x in names]
assert len(set(name_str)) == N, 'duplicate names in the smoothing output'
rng = np.random.default_rng(a.seed)
perm = rng.permutation(N)
n_hold = int(round(a.fraction * N))
held = np.sort(perm[:n_hold]); train = np.sort(perm[n_hold:])

arrays = {}
for f in sorted(glob.glob(f'{a.input_dir}/*.npy')):
    x = np.load(f, allow_pickle=True)
    if len(x) != N:
        raise SystemExit(f'{f} has {len(x)} entries, expected {N}')
    arrays[os.path.basename(f)] = x

for out, idx, label in [(a.train_pool_dir, train, 'train_pool'), (a.heldout_dir, held, 'heldout')]:
    os.makedirs(out, exist_ok=True)
    if os.listdir(out):                              # a NEW (empty) folder only; never overwrite
        raise SystemExit(f'{out} is not empty')
    for fn, x in arrays.items():
        np.save(f'{out}/{fn}', x[idx])
    with open(f'{out}/names.txt', 'w') as f:
        f.write(''.join(name_str[i] + '\n' for i in idx))
    with open(f'{out}/holdout_info.yaml', 'w') as f:
        yaml.safe_dump({'subset': label, 'input_dir': os.path.abspath(a.input_dir), 'n_input': N, 'n_subset': int(len(idx)),
                        'fraction_held_out': a.fraction, 'seed': a.seed,
                        'method': 'numpy default_rng(seed).permutation(N); first round(fraction*N) held out; input order kept',
                        'files': sorted(arrays)}, f, sort_keys=False)
    print(f'{label}: {len(idx)} shapes -> {out}')
assert not set(train) & set(held) and len(train) + len(held) == N
print(f'hold-out done: {N} accepted shapes, {len(held)} held out ({len(held) / N:.1%}), {len(train)} for training')
