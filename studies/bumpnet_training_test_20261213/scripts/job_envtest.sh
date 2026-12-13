#!/bin/bash
#PBS -m n
# CPU test: does the BumpNet environment import everything on a compute node?
source /storage/agrp/berkom/bumpnet/ours/scripts/bn_env.sh
echo "TMPDIR=$TMPDIR nproc=$(nproc)"
cd /storage/agrp/berkom/bumpnet/BumpNet-main
python - <<'PY'
import sys, os
sys.path[:0] = [os.getcwd(), 'sample_generation', 'ml_scripts']
import ROOT, torch, comet_ml, rpy2, numpy, scipy, pytorch_lightning
print('ROOT', ROOT.__version__, 'torch', torch.__version__, 'comet_ml', comet_ml.__version__, 'rpy2', __import__('importlib.metadata').metadata.version('rpy2'),
      'numpy', numpy.__version__, 'scipy', scipy.__version__, 'pl', pytorch_lightning.__version__)
from smooth_utils.smoother import Smoother      # loads R + tmvtnorm/mvtnorm/TruncatedNormal/truncnorm
import smooth, function, generate, lightning_ddp, train, predict
print('ALL BUMPNET MODULES IMPORTED OK')
PY
echo "home writes: $(find $HOME -type f | wc -l) files (in job scratch, deleted at exit)"
