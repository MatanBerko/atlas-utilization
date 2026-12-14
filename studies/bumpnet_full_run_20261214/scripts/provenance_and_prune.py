"""Job 1, after Snakemake: record where every merged histogram came from, verify each merged set against its pieces,
and only then (with --prune) delete the per-piece generation folders.

Why: BumpNet's merge.py copies only background, names, wanted_z_and_mu, bin_edges, signal_shape, bin_content, true_z.
The record of shape combination (shape_partner.npy, shape_weight.npy, written per piece by generate.py) is NOT carried
into the merged set. So before any piece is deleted, this script writes it, in merged order, to
    <run>/provenance/<set>.npz     keys: name_table (str), host_idx (int32: index into name_table of the shape the
                                   histogram was made from, copy number removed), partner_idx (int32, -1 = not combined),
                                   weight (float32, w of the combination; 1 = not combined), piece_seed (int64), n_bins (int32)
and a summary <run>/provenance/provenance_summary.json.

Verification, per merged set (all must hold, or nothing is deleted and the exit code is 1):
  - the merged set's own config.yaml lists its input pieces (merge.py writes it); every piece folder exists;
  - the number of histograms equals the sum over the pieces;
  - for EVERY histogram, a SHA-1 digest of (name, bin_content, true_z, background, signal_shape, wanted_z_and_mu) in the
    merged set equals the digest of the corresponding piece histogram, in the same order (merge.py concatenates the
    pieces in this order; shuffle is false). This is "exactly the same histograms", value for value.
Deletion (--prune, only if ALL sets verified): each verified set's piece folders (below <run>/generated/ only).
Usage: python provenance_and_prune.py --run_dir <run> [--prune]
"""
import argparse, glob, hashlib, json, os, re, shutil, sys, time
import numpy as np, yaml

ap = argparse.ArgumentParser()
ap.add_argument('--run_dir', required=True); ap.add_argument('--prune', action='store_true')
a = ap.parse_args()
D = os.path.abspath(a.run_dir)
SETS = {'train': 'merged/train/percent_with_signal_1.0', 'val': 'merged/val/percent_with_signal_1.0',
        'test_trainshapes_sig': 'merged/test/trainshapes/percent_with_signal_1.0',
        'test_trainshapes_nosig': 'merged/test/trainshapes/percent_with_signal_0.0',
        'test_heldout_sig': 'merged/test/heldout/percent_with_signal_1.0',
        'test_heldout_nosig': 'merged/test/heldout/percent_with_signal_0.0'}
KEYS = ['bin_content', 'true_z', 'background', 'signal_shape', 'wanted_z_and_mu']
COPY_SUFFIX = re.compile(r'_\d+$')


def load(d, k):
    return np.load(f'{d}/{k}.npy', allow_pickle=True)


def digests(d):
    names = load(d, 'names').reshape(-1)
    arrs = {k: load(d, k) for k in KEYS}
    out = []
    for i in range(len(names)):
        h = hashlib.sha1(str(names[i]).encode())
        for k in KEYS:
            h.update(np.ascontiguousarray(np.asarray(arrs[k][i], dtype=float)).tobytes())
        out.append(h.digest())
    return names, out, arrs['background']


os.makedirs(f'{D}/provenance', exist_ok=True)
summary, ok_all, to_delete = {}, True, {}
for label, rel in SETS.items():
    t0 = time.time()
    md = f'{D}/{rel}'
    cfg = yaml.safe_load(open(f'{md}/config.yaml'))
    pieces = [os.path.abspath(p) for p in cfg['input_paths']]
    s = {'merged_dir': md, 'n_pieces': len(pieces), 'shuffle': cfg.get('shuffle')}
    problems = []
    if cfg.get('shuffle'):
        problems.append('merged set was shuffled: order check not possible')
    missing = [p for p in pieces if not os.path.isdir(p)]
    if missing:
        problems.append(f'{len(missing)} piece folders missing')
    names_table, name_index = [], {}

    def idx(n):
        if n not in name_index:
            name_index[n] = len(names_table); names_table.append(n)
        return name_index[n]

    host, partner, weight, seed, nbins, piece_dig = [], [], [], [], [], []
    if not problems:
        for p in pieces:
            pn, pd, pb = digests(p)
            piece_dig += pd
            sd = int(re.search(r'seed_(\d+)$', p.rstrip('/')).group(1))
            sp = load(p, 'shape_partner') if os.path.exists(f'{p}/shape_partner.npy') else np.full(len(pn), '', dtype=object)
            sw = load(p, 'shape_weight') if os.path.exists(f'{p}/shape_weight.npy') else np.ones(len(pn))
            if not (len(sp) == len(sw) == len(pn)):
                problems.append(f'{p}: shape_partner/weight length differs from names')
            for i in range(len(pn)):
                host.append(idx(COPY_SUFFIX.sub('', str(pn[i]))))
                partner.append(idx(str(sp[i])) if str(sp[i]) else -1)
                weight.append(float(sw[i])); seed.append(sd); nbins.append(len(pb[i]))
        mn, mdig, _ = digests(md)
        s['n_merged'], s['n_pieces_total'] = len(mn), len(piece_dig)
        if len(mn) != len(piece_dig):
            problems.append(f'count differs: merged {len(mn)} vs pieces {len(piece_dig)}')
        else:
            n_diff = sum(x != y for x, y in zip(mdig, piece_dig))
            s['n_histograms_differing'] = n_diff
            if n_diff:
                problems.append(f'{n_diff} histograms differ between merged set and pieces')
    s['problems'] = problems
    s['verified_identical'] = not problems
    if not problems:
        np.savez_compressed(f'{D}/provenance/{label}.npz', name_table=np.array(names_table), host_idx=np.array(host, np.int32),
                            partner_idx=np.array(partner, np.int32), weight=np.array(weight, np.float32),
                            piece_seed=np.array(seed, np.int64), n_bins=np.array(nbins, np.int32))
        s['n_combined'] = int(sum(x >= 0 for x in partner))
        to_delete[label] = pieces
    ok_all &= not problems
    s['seconds'] = round(time.time() - t0, 1)
    summary[label] = s
    print(f'{label}: {"VERIFIED identical" if not problems else "PROBLEM " + "; ".join(problems)} '
          f'({s.get("n_merged")} histograms, {len(pieces)} pieces, {s["seconds"]} s)', flush=True)

summary['all_verified'] = ok_all
summary['pruned'] = False
if a.prune and ok_all:
    gen = os.path.join(D, 'generated') + os.sep
    n_entries = 0
    for label, pieces in to_delete.items():
        for p in pieces:
            if not p.startswith(gen):
                sys.exit(f'refusing to delete {p}: not below {gen}')
            n_entries += 1 + sum(len(f) + len(dd) for _, dd, f in os.walk(p))   # the folder + everything inside
            shutil.rmtree(p)
    summary['pruned'] = True
    summary['pruned_entries'] = n_entries
    print(f'pruned the per-piece folders of all {len(to_delete)} sets: {n_entries} entries deleted')
elif a.prune:
    print('NOT pruning: at least one merged set could not be verified')
json.dump(summary, open(f'{D}/provenance/provenance_summary.json', 'w'), indent=1)
sys.exit(0 if ok_all else 1)
