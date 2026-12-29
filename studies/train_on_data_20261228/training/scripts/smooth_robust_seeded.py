"""Our driver around BumpNet's smoothing, with a fixed R random seed per histogram (BumpNet code itself is NOT modified).

Copy of studies/bumpnet_training_test_20261213/scripts/smooth_robust.py (13 Dec), with exactly these changes:
  1. REPEATABLE SMOOTHING. BumpNet's GPR fit draws samples in R (rtmvnorm, through rpy2) and never seeds R's random
     generator, so two runs give slightly different shapes (14 Dec: 281 vs 282 accepted). Before each histogram's fit
     this driver calls R's  set.seed(s)  with s derived from the histogram NAME only:
         s = int(sha256(name).hexdigest(), 16) % 2147483646 + 1          (R accepts 1 .. 2^31-1)
     So the result of a histogram does not depend on the run, the number of workers or which worker gets it.
     The seeds used are written to rseed_per_histogram.txt in the output folder.
  2. Options: --only <file> (smooth only the histograms named in the file, one per line; for the repeatability test),
     --no-r-seed (the 13 Dec behaviour, for a control run), --pool N (worker processes; default: nproc), --no-plots.
Everything else is unchanged: BumpNet's own smooth_histogram() per histogram; a histogram whose fit raises an exception
is stored as rejected with fail_reason 'exception: <type>: <message>' instead of stopping the run; same output files.
CHANGE of 29 Dec 2026 (studies/train_on_data_20261228), the only one: the R seed uses the part of the name before '@@'
(all versions of one pseudo-experiment share a seed; names containing '@@ctrl' use the full name). Names without '@@',
i.e. all real histograms, get exactly the 14 Dec seeds.
Usage: python smooth_robust_seeded.py <BumpNet-main dir> <config.yaml> [--only f] [--no-r-seed] [--pool N] [--no-plots]
"""
import sys, os, time, subprocess, traceback, hashlib, argparse
from collections import defaultdict
from multiprocessing import Pool
import numpy as np, yaml

ap = argparse.ArgumentParser()
ap.add_argument('bumpnet'); ap.add_argument('config')
ap.add_argument('--only', default=None); ap.add_argument('--no-r-seed', action='store_true')
ap.add_argument('--pool', type=int, default=None); ap.add_argument('--no-plots', action='store_true')
args = ap.parse_args()

bn = os.path.abspath(args.bumpnet)
cfg_path = os.path.abspath(args.config)
only_path = os.path.abspath(args.only) if args.only else None
sys.path[:0] = [bn, os.path.join(bn, 'sample_generation')]
os.chdir(bn)
import smooth as bn_smooth                      # BumpNet's module, used unchanged (it also starts R through rpy2)
from utilities.data_loading import load_ATLAS
from smooth_utils.smoother import Smoother
import rpy2.robjects as robjects

USE_R_SEED = not args.no_r_seed


def r_seed_for(name):
    name = str(name) if '@@ctrl' in str(name) else str(name).split('@@')[0]
    return int(hashlib.sha256(str(name).encode()).hexdigest(), 16) % 2147483646 + 1


def safe_smooth(parameters):
    t0 = time.process_time()
    name = parameters[4]
    if USE_R_SEED:
        robjects.r['set.seed'](r_seed_for(name))   # R generator of THIS worker process, right before this fit
    try:
        out = bn_smooth.smooth_histogram(parameters)
    except Exception as e:
        _, bin_edges, bin_content, bin_errors, name, _ = parameters
        out = {'background': [None], 'names': [[name]], 'bin_content': [bin_content], 'bin_errors': [bin_errors],
               'bin_edges': [bin_edges], 'true_z': [None], 'fit': [None],
               'fail_reason': [f'exception: {type(e).__name__}: {str(e)[:80]}']}
    out['cpu_seconds'] = time.process_time() - t0
    return out


if __name__ == '__main__':
    with open(cfg_path) as f: cfg = yaml.safe_load(f)
    config = {**cfg['smooth'], **cfg['raw_cuts']}
    out_dir = config['output_dir']
    data = load_ATLAS(config['input_path'], nominal_smooth_dir=config.get('nominal_dir'), split=config.get('split_even_odd'), MC=True)
    idx = list(range(len(data['names'])))
    if only_path:
        wanted = {l.strip() for l in open(only_path) if l.strip()}
        idx = [i for i in idx if str(data['names'][i]) in wanted]
        missing = wanted - {str(data['names'][i]) for i in idx}
        print(f'--only: {len(idx)} of {len(data["names"])} histograms selected; not found: {sorted(missing)}', flush=True)
    params = [(Smoother(config, config['smooth_method'], verbose=config['verbose']), data['bin_edges'][i], data['bin_content'][i],
               data['bin_errors'][i], data['names'][i], data['nominal_mass_range'][i]) for i in idx]
    n_cpus = args.pool or int(subprocess.run(['nproc'], capture_output=True).stdout)
    print(f'R seed per histogram: {"ON" if USE_R_SEED else "OFF (13 Dec behaviour)"}; workers: {n_cpus}', flush=True)
    t0 = time.time(); results = []
    with Pool(n_cpus) as pool:
        for k, r in enumerate(pool.imap_unordered(safe_smooth, params), 1):
            results.append(r)
            if k % 25 == 0 or k == len(params): print(f'  {k}/{len(params)} done after {time.time() - t0:.0f} s', flush=True)
    smoothed, rejected = defaultdict(list), defaultdict(list)
    order = {str(data['names'][i]): j for j, i in enumerate(idx)}
    results.sort(key=lambda r: order[str(r['names'][0][0])])          # keep the input order, as BumpNet's imap does
    cpu = {}
    for r in results:
        cpu[str(r['names'][0][0])] = r.pop('cpu_seconds')
        dst = rejected if r['fail_reason'][0] is not None else smoothed
        for key, val in r.items():
            if dst is smoothed and key == 'fail_reason': continue
            dst[key].extend(val)
    os.makedirs(f'{out_dir}/rejected', exist_ok=True)
    for key, val in smoothed.items(): np.save(f'{out_dir}/{key}.npy', np.array(val, dtype=object))
    for key, val in rejected.items(): np.save(f'{out_dir}/rejected/{key}.npy', np.array(val, dtype=object))
    with open(f'{out_dir}/cpu_seconds_per_histogram.txt', 'w') as f:
        f.write(''.join(f'{v:.1f}\t{k}\n' for k, v in sorted(cpu.items(), key=lambda x: -x[1])))
    with open(f'{out_dir}/rseed_per_histogram.txt', 'w') as f:
        f.write(f'# R set.seed() value used before each histogram\'s fit (r_seed_for(name)); R seeding {"ON" if USE_R_SEED else "OFF"}\n')
        f.write(''.join(f'{r_seed_for(n) if USE_R_SEED else "none"}\t{n}\n' for n in sorted(cpu)))
    with open(f'{out_dir}/config.yaml', 'w') as f: yaml.safe_dump(config, f, default_flow_style=False, sort_keys=False)
    c = np.array(list(cpu.values()))
    print(f'> accepted {len(smoothed["names"])}, rejected {len(rejected["names"])}; wall {time.time() - t0:.0f} s; '
          f'CPU per histogram: median {np.median(c):.1f} s, mean {c.mean():.1f} s, max {c.max():.0f} s, total {c.sum() / 3600:.2f} h')
    if args.no_plots:
        sys.exit(0)
    # the framework's own plots (one PNG per histogram); report but do not fail if they break (13 Dec: they fail for ROOT input)
    try:
        from smooth_utils.plotting import plot_fits_distribution, plot_examples
        sm = {k: list(v) for k, v in smoothed.items()}; rj = {k: list(v) for k, v in rejected.items()}
        plot_fits_distribution(sm['fit'], out_dir)
        plot_examples(config, data, sm, rj, out_dir)
        print('> framework plots written')
    except Exception:
        print('> framework plotting FAILED:'); traceback.print_exc(limit=3, file=sys.stdout)
