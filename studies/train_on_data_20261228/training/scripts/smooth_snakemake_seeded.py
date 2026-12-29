"""29 Dec 2026, training on data: copy of the 14 Dec file; differences: the path of the driver (the stage 1 copy, same seeds for
real histograms) and one thread per fit (OMP_NUM_THREADS=1 etc., as in stage 1; the 14 Dec run did not set it).

Snakemake front end for our SEEDED robust smoothing driver (used by rule smooth in workflow/analysis_wipp_full.smk).

Copy of studies/snakemake_test_20261214/scripts/smooth_snakemake.py (14 Dec) with exactly two changes:
  - the driver is smooth_robust_seeded.py (R seeded per histogram from its name; see that file), not smooth_robust.py;
  - it passes --no-plots: BumpNet's per-histogram plots fail for ROOT input anyway (13 Dec report 4a), and we keep the
    file count down.
Accepts the same command-line options as BumpNet's sample_generation/smooth.py (--config, --input_path, --output_dir,
--nominal_dir, --split_even_odd), writes a copy of the config with these paths filled in to node-local scratch, and runs
the driver on it as a separate process (its exit code is passed on).
"""
import argparse, os, subprocess, sys, tempfile
import yaml

DRIVER = '/storage/agrp/berkom/bumpnet/work/data_training_20261229/ours/scripts/smooth_robust_seeded.py'

p = argparse.ArgumentParser()
p.add_argument('--bumpnet', required=True)
p.add_argument('--config', required=True)
p.add_argument('--input_path')
p.add_argument('--output_dir')
p.add_argument('--nominal_dir', nargs='?', default=None, const=None)   # as in smooth.py: may be given empty
p.add_argument('--split_even_odd', default=None)
p.add_argument('--driver', default=DRIVER)
a = p.parse_args()

with open(a.config) as f:
    cfg = yaml.safe_load(f)
if a.input_path is not None: cfg['smooth']['input_path'] = os.path.abspath(a.input_path)
if a.output_dir is not None: cfg['smooth']['output_dir'] = os.path.abspath(a.output_dir)
if a.nominal_dir: cfg['smooth']['nominal_dir'] = a.nominal_dir
if a.split_even_odd is not None: cfg['smooth']['split_even_odd'] = a.split_even_odd

scratch = os.environ.get('TMPDIR') or tempfile.gettempdir()
run_cfg = os.path.join(scratch, f'smooth_run_config_{os.getpid()}.yaml')
with open(run_cfg, 'w') as f:
    yaml.safe_dump(cfg, f, sort_keys=False)
print(f'smooth_snakemake_seeded: driver {a.driver}\n  input  {cfg["smooth"]["input_path"]}\n  output {cfg["smooth"]["output_dir"]}', flush=True)
try:
    rc = subprocess.run([sys.executable, a.driver, os.path.abspath(a.bumpnet), run_cfg, '--no-plots'],
                        env={**os.environ, 'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1', 'MKL_NUM_THREADS': '1'}).returncode
finally:
    os.remove(run_cfg)
sys.exit(rc)
