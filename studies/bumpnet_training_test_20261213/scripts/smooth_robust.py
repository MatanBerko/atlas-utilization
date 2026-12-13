"""Our driver around BumpNet's smoothing (BumpNet code itself is NOT modified).

Same steps as BumpNet sample_generation/smooth.py:smooth() -- load_ATLAS(MC=True), one Smoother per
histogram, the framework's own smooth_histogram(), the same accepted/rejected .npy outputs -- with one
difference: an exception inside one histogram's fit (seen on CMS MC: numpy LinAlgError 'not positive
definite, even with jitter' in the GPR fallback) no longer kills the whole run. That histogram is stored
as rejected with fail_reason 'exception: <type>: <message>'. Also records the CPU time per histogram.
Usage: python smooth_robust.py <BumpNet-main dir> <config.yaml>"""
import sys, os, time, subprocess, traceback
from collections import defaultdict
from multiprocessing import Pool
import numpy as np, yaml

bn = os.path.abspath(sys.argv[1])
sys.path[:0] = [bn, os.path.join(bn, 'sample_generation')]
os.chdir(bn)
import smooth as bn_smooth                      # BumpNet's module, used unchanged
from utilities.data_loading import load_ATLAS
from smooth_utils.smoother import Smoother

def safe_smooth(parameters):
    t0 = time.process_time()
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
    with open(sys.argv[2]) as f: cfg = yaml.safe_load(f)
    config = {**cfg['smooth'], **cfg['raw_cuts']}
    out_dir = config['output_dir']
    data = load_ATLAS(config['input_path'], nominal_smooth_dir=config.get('nominal_dir'), split=config.get('split_even_odd'), MC=True)
    params = [(Smoother(config, config['smooth_method'], verbose=config['verbose']), data['bin_edges'][i], data['bin_content'][i],
               data['bin_errors'][i], data['names'][i], data['nominal_mass_range'][i]) for i in range(len(data['names']))]
    n_cpus = int(subprocess.run(['nproc'], capture_output=True).stdout)
    t0 = time.time(); results = []
    with Pool(n_cpus) as pool:
        for k, r in enumerate(pool.imap_unordered(safe_smooth, params), 1):
            results.append(r)
            if k % 25 == 0 or k == len(params): print(f'  {k}/{len(params)} done after {time.time() - t0:.0f} s', flush=True)
    smoothed, rejected = defaultdict(list), defaultdict(list)
    order = {n: i for i, n in enumerate(data['names'])}
    results.sort(key=lambda r: order[r['names'][0][0]])          # keep the input order, as BumpNet's imap does
    cpu = {}
    for r in results:
        cpu[r['names'][0][0]] = r.pop('cpu_seconds')
        dst = rejected if r['fail_reason'][0] is not None else smoothed
        for key, val in r.items():
            if dst is smoothed and key == 'fail_reason': continue
            dst[key].extend(val)
    os.makedirs(f'{out_dir}/rejected', exist_ok=True)
    for key, val in smoothed.items(): np.save(f'{out_dir}/{key}.npy', np.array(val, dtype=object))
    for key, val in rejected.items(): np.save(f'{out_dir}/rejected/{key}.npy', np.array(val, dtype=object))
    with open(f'{out_dir}/cpu_seconds_per_histogram.txt', 'w') as f:
        f.write(''.join(f'{v:.1f}\t{k}\n' for k, v in sorted(cpu.items(), key=lambda x: -x[1])))
    with open(f'{out_dir}/config.yaml', 'w') as f: yaml.safe_dump(config, f, default_flow_style=False, sort_keys=False)
    c = np.array(list(cpu.values()))
    print(f'> accepted {len(smoothed["names"])}, rejected {len(rejected["names"])}; wall {time.time() - t0:.0f} s; '
          f'CPU per histogram: median {np.median(c):.1f} s, mean {c.mean():.1f} s, max {c.max():.0f} s, total {c.sum() / 3600:.2f} h')
    # the framework's own plots (one PNG per histogram); report but do not fail if they break
    try:
        from smooth_utils.plotting import plot_fits_distribution, plot_examples
        sm = {k: list(v) for k, v in smoothed.items()}; rj = {k: list(v) for k, v in rejected.items()}
        plot_fits_distribution(sm['fit'], out_dir)
        plot_examples(config, data, sm, rj, out_dir)
        print('> framework plots written')
    except Exception:
        print('> framework plotting FAILED:'); traceback.print_exc(limit=3, file=sys.stdout)
