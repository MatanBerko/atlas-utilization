"""Snakemake front end for our robust smoothing driver (used by rule smooth in workflow/analysis_wipp.smk).

Accepts the same command-line options as BumpNet's sample_generation/smooth.py (--config, --input_path, --output_dir,
--nominal_dir, --split_even_odd), so the workflow rule keeps its shape, and runs OUR 13 Dec driver smooth_robust.py
UNCHANGED (it calls BumpNet's own smooth_histogram() for each histogram and records a histogram whose fit raises an
exception as rejected, instead of stopping the whole run; see studies/bumpnet_training_test_20261213/REPORT.md, 4a).

smooth_robust.py reads its paths from the config file only, so this wrapper writes a copy of the config with the
command-line paths filled in (as smooth.py does in memory) into node-local scratch, and runs the driver on that copy
(as a separate process; its exit code is passed on).
Usage: python smooth_snakemake.py --bumpnet <BumpNet-main> --config <cfg.yaml> --input_path <root> --output_dir <dir>
       [--nominal_dir [<dir>]] [--split_even_odd even|odd]
"""
import argparse, os, subprocess, sys, tempfile
import yaml

DRIVER = '/storage/agrp/berkom/bumpnet/ours/scripts/smooth_robust.py'   # 13 Dec driver, read-only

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
print(f'smooth_snakemake: driver {a.driver}\n  input  {cfg["smooth"]["input_path"]}\n  output {cfg["smooth"]["output_dir"]}', flush=True)
try:
    rc = subprocess.run([sys.executable, a.driver, os.path.abspath(a.bumpnet), run_cfg]).returncode
finally:
    os.remove(run_cfg)
sys.exit(rc)
