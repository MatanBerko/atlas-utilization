#!/bin/bash
# Heavy Higgs step 2, 27 Dec 2026: A->mumu into the REAL CMS 2016 data, network 152430741 (full_20261214, best_model.ckpt), CPU.
#  1. control_data.py (16 Dec, unchanged): peak-off data + peak removal + crop == 13 Dec data, bin for bin (STOP if not)
#  2. data_alone.py : direct BumpNet run on the data alone (8 parts in parallel)
#  3. inject_hh.py  : 2 masses x 11 N x 100 pseudo-experiments, one single-thread process per (mass, N)
# Inputs read only, node-local copies, SHA-256 before and after. MODE=smoke: N = 0 and 100, 5 pseudo-experiments, timing only.
#PBS -N hh_inject
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=16:mem=64gb,walltime=03:00:00,io=25
#PBS -j oe
#PBS -o /storage/agrp/berkom/heavy_higgs_injection_20261227/logs/
set -eo pipefail
MODE=${MODE:-full}
W=/storage/agrp/berkom/heavy_higgs_injection_20261227
BN=/storage/agrp/berkom/bumpnet
RUN=$BN/work/full_20261214
DATA=/storage/agrp/berkom/cms_nocuts_20261215/data_builds/zcut_on_peak_off/fullrun_bumpnet.root
DATA13=/storage/agrp/berkom/atlas-utilization/work/tails_rebuild_20261212/data_build/fullrun_bumpnet_cropped.root
CKPT=$RUN/run/BumpNetModel_152430741/best_model.ckpt
CFG=$RUN/ours/configs/cms_full_20261214.yaml
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at start: $NF"
test $((NF + 40)) -le 135900 || { echo "STOP: file guard"; exit 3; }
O=$W/run_${MODE}_${PBS_JOBID%%.*}; test ! -e $O
cd $W/scripts && sha256sum -c SHA256SUMS_step2.txt
(cd $W/build && sha256sum -c SHA256SUMS_build.txt)
source $BN/ours/scripts/bn_env.sh
export MPLBACKEND=Agg OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 BUMPNET_CODE=$BN/BumpNet-main
S=$BN_SCR/hh; mkdir -p $S/in $S/out $S/code
cat > $S/expected.txt <<X
a0c9476faae3788e38728cfbee38886c6cd9cd4c4841945463ec7f74bca47f57  $DATA
372f325b6400eb8c3f4a1a7e8e8ccd7177b996296f80c39ce05da74f8ed2ec3a  $DATA13
35bf0175a38d78941a5752509a4c75a91067c9ec0a63ab4ceb457cd4c7d1e5b2  $CKPT
8fa1d37872339133c405888989b9cf8b04246ac387fbddf8d5c5ddaf83ee9718  $CFG
X
cat > $S/md5.txt <<X
5334ec766262a30874f4299f5caed591  ml_scripts/predict.py
7560538ef2b23604ac815c67573e65fc  ml_scripts/dataset.py
6dd6563ff2ff88462b277ee8ed291077  ml_scripts/models/Znet3.py
801048629f11b29b0df17d27bb7d4274  utilities/data_loading.py
X
echo "== inputs before"; sha256sum -c $S/expected.txt; (cd $BN/BumpNet-main && md5sum -c $S/md5.txt)
cp $DATA $S/in/data.root; cp $DATA13 $S/in/data13.root; cp -L $CKPT $S/in/best.ckpt; cp $CFG $S/in/cfg.yaml
for m in 500 800; do cp $W/build/CMS_2016GH_MSSMGluGluToAToMuMu_MA-${m}_Tanb-10_signal_nopeakcut_2026-12-27.root $S/in/sig_$m.root; done
awk '{print $1}' $S/expected.txt | cmp - <(cd $S/in && sha256sum data.root data13.root best.ckpt cfg.yaml | awk '{print $1}')
cp $W/scripts/*.py $S/code/; cd $S/code
echo "== 1 control"; python -u control_data.py $S/in/data.root $S/in/data13.root $S/out/control_data.json
echo "== 2 data alone, direct"; T=$SECONDS
pids=(); for i in 0 1 2 3 4 5 6 7; do
  python -u data_alone.py $BUMPNET_CODE $S/in/cfg.yaml $S/in/best.ckpt $S/in/data.root $S/in/data13.root $S/part$i.npz $i 8 > $S/part$i.log 2>&1 & pids+=($!); done
for p in "${pids[@]}"; do wait $p || { tail -5 $S/part*.log; exit 5; }; done; tail -qn1 $S/part*.log
python - $S <<'PY'
import sys, numpy as np
S = sys.argv[1]; P = [np.load(f'{S}/part{i}.npz', allow_pickle=True) for i in range(8)]
z = P[0]['z'].copy()
for i in range(len(z)):
    g = [p['z'][i] for p in P if p['z'][i] is not None]
    assert len(g) == int(P[0]['passed'][i]); z[i] = g[0] if g else None
np.savez(f'{S}/out/data_alone.npz', **{k: P[0][k] for k in ('names', 'passed', 'start', 'end', 'meta')}, z=z)
PY
echo "data alone: $((SECONDS - T)) s"
echo "== 3 injection"; T=$SECONDS
if [ $MODE = smoke ]; then NS="0 100"; NPE=5; else NS="300 200 150 100 75 50 30 20 10 5 0"; NPE=100; fi
for n in $NS; do for m in 500 800; do echo "$m $n"; done; done > $S/tasks.txt
xargs -P 16 -L 1 bash -c 'python -u inject_hh.py --bumpnet $BUMPNET_CODE --ckpt '$S'/in/best.ckpt --data '$S'/in/data.root --signal '$S'/in/sig_$0.root --alone '$S'/out/data_alone.npz --mass $0 --n $1 --npe '$NPE' --out '$S'/out/MA$0_N$1.npz > '$S'/out_$0_$1.log 2>&1 || { tail -5 '$S'/out_$0_$1.log; exit 255; }' < $S/tasks.txt
cat $S/out_*.log | grep '^{'
test $(ls $S/out/MA*.npz | wc -l) = $(wc -l < $S/tasks.txt)
echo "injection: $((SECONDS - T)) s"
echo "== inputs after"; sha256sum -c $S/expected.txt; (cd $BN/BumpNet-main && md5sum -c $S/md5.txt); (cd $W/build && sha256sum -c SHA256SUMS_build.txt)
(cd $S/out && sha256sum *.npz *.json > sha256_outputs.txt); mkdir $O; cp $S/out/* $O/
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at end: $NF"
echo "Job ${PBS_JOBID:-} MODE=$MODE finished OK at $(date), $SECONDS s"
