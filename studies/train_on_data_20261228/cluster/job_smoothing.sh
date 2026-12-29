#!/bin/bash
# Stage 1 of training on data (29 Dec 2026): step 0 check, smoothing of the data, pseudo-experiments and their smoothing.
# Everything is worked on in node-local scratch; only a few packed files are written to $W/run_<jobid>. Nothing to $HOME.
#PBS -N datasmooth
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=40:mem=96gb,walltime=02:00:00,io=25
#PBS -o /storage/agrp/berkom/bumpnet/work/data_smoothing_20261228/logs/
#PBS -e /storage/agrp/berkom/bumpnet/work/data_smoothing_20261228/logs/
set -eo pipefail
W=/storage/agrp/berkom/bumpnet/work/data_smoothing_20261228
B=/storage/agrp/berkom/bumpnet; BN=$B/BumpNet-main; F=$B/work/full_20261214
MC=$F/run/rebinned/NOSYS/rebinned.root; SM=$F/run/smoothed/NOSYS; CFG=$F/ours/configs/cms_full_20261214.yaml
DATA=/storage/agrp/berkom/atlas-utilization/work/tails_rebuild_20261212/data_build/fullrun_bumpnet_cropped.root
files() { lfs quota -u berkom /storage | tail -1 | awk '{print $6}'; }
NF=$(files); echo "files at start: $NF"; test $((NF + 20)) -le 135900 || { echo "STOP: file count"; exit 3; }
cd $W/scripts && sha256sum -c SHA256SUMS.txt
source $B/ours/scripts/bn_env.sh
export MPLBACKEND=Agg OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
S=$BN_SCR/w; mkdir -p $S; O=$W/run_${PBS_JOBID%%.*}; test ! -e $O; mkdir $O
cat > $S/in.sha <<X
372f325b6400eb8c3f4a1a7e8e8ccd7177b996296f80c39ce05da74f8ed2ec3a  $DATA
d6839fbe9aece00afb2c21fd15f8e797c6ccb4ce25fdba7d47be7c88746846d7  $MC
8fa1d37872339133c405888989b9cf8b04246ac387fbddf8d5c5ddaf83ee9718  $CFG
X
sha256sum -c $S/in.sha
code() { (cd $BN && find . -name '*.py' -type f | sort | xargs md5sum | md5sum); }
CODE0=$(code); echo "BumpNet code: $CODE0"
cp $DATA $S/data.root; cp -L $MC $S/mc.root
cfg() { python - $CFG $S/$1.yaml $S/$1.root $S/out_$1 <<'P'
import sys, yaml
c = yaml.safe_load(open(sys.argv[1])); c['smooth'].update(input_path=sys.argv[3], output_dir=sys.argv[4]); yaml.safe_dump(c, open(sys.argv[2], 'w'))
P
}
smooth() { python $W/scripts/smooth_robust_seeded.py $BN $S/$1.yaml --pool ${NCPUS:-40} --no-plots ${@:2} 2> >(tr '\r' '\n' | grep -v 'Loading histograms' >&2); python $W/scripts/pack.py $S/out_$1 $S/$1_smoothed.npz; }
t() { echo "== $1 at $SECONDS s"; }
for x in mc data toys; do cfg $x; done
t "step 0";   python $W/scripts/step0_spike.py $BN $S/mc.root $S/data.root $SM $O/step0.json 2> >(tr '\r' '\n' | grep -v 'Loading histograms' >&2)
t "repeat of 10 MC histograms"; smooth mc --only $W/scripts/repeat_10.txt; python $W/scripts/compare_repeat.py $S/mc_smoothed.npz $SM
t "data";     smooth data; cp $S/data_smoothed.npz $O/
t "make toys"; python $W/scripts/make_toys.py $BN $S/data_smoothed.npz $S/toys.root $S/toys_truth.npz; cp $S/toys_truth.npz $O/
t "spike procedure on the toys"
python - $BN $S/toys.root $O/toys_spike.json <<'P' 2>/dev/null
import sys, json, numpy as np
sys.path.insert(0, sys.argv[1])
from utilities.data_loading import load_ATLAS
a, b = load_ATLAS(sys.argv[2], MC=False), load_ATLAS(sys.argv[2], MC=True)
ch = [str(n) for n, x, y in zip(a['names'], a['bin_content'], b['bin_content']) if not np.array_equal(x, y)]
json.dump({'histograms': len(a['names']), 'changed': ch}, open(sys.argv[3], 'w')); print('toys:', len(a['names']), 'changed by the spike procedure:', len(ch))
P
t "smooth toys"; smooth toys; cp $S/toys_smoothed.npz $O/
t "after"; sha256sum -c $S/in.sha; test "$CODE0" = "$(code)" && echo "BumpNet code unchanged"
chmod -R g+rX,o-w $O; (cd $O && sha256sum * > $S/sums && cp $S/sums SHA256SUMS.txt && cat SHA256SUMS.txt)
echo "files at end: $(files)"; echo "finished OK $(date), $SECONDS s"
