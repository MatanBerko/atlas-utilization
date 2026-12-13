#!/bin/bash
# Tidy-master proof, 13 Dec 2026. OLD = tidy/master-20261213, NEW = tidy/master-upstream-20261213, each exported
# with `git archive` to checkouts/tidy_20261213/<side>_<sha>.tar and unpacked into NODE-LOCAL scratch by the job.
# All inputs (data shards, MC scratch, LQ shard) are COPIED to node-local disk first: they are SQLite files with
# -wal/-shm side files, which even a read-only open may rewrite. Nothing outside $W is written; nothing to $HOME.
#   WHAT=data SIDE=old|new  data builder, tail cut and tail kept           -> $W/$SIDE/data_{cut,kept}
#   WHAT=mc   SIDE=old|new  77-sample MC refill, both settings             -> $W/$SIDE/mc/{cut,kept}
#   WHAT=lq   SIDE=old|new  LQToBMu_M-1000_pair standard + nopeakcut, normalised -> $W/$SIDE/lq, lq_norm
#   WHAT=post               start masses + BumpNet crops per side/setting, then every comparison
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
set -euo pipefail
B=/storage/agrp/berkom/atlas-utilization; W=$B/work/tidy_proof_20261213; CK=$B/checkouts/tidy_20261213
F=$B/work/mcexp_20261103/full; T=$B/work/tails_rebuild_20261212; LQW=$B/work/lq_signals_20261212
WHAT=${WHAT:?}; SIDE=${SIDE:-}
L=${TMPDIR:?}/tidyproof_${WHAT}_${SIDE:-all}; mkdir -p $L/home $L/mpl $L/cache $L/tmp
trap 'rm -rf $L' EXIT
export HOME=$L/home MPLCONFIGDIR=$L/mpl XDG_CACHE_HOME=$L/cache TMPDIR=$L/tmp PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $B/envs/atlas-pipeline
echo "Job ${PBS_JOBID:-} WHAT=$WHAT SIDE=$SIDE on $(hostname) at $(date)"; df -h $L | tail -1
cd $W/scripts && sha256sum -c SHA256SUMS_scripts.txt
unpack() {  # unpack <side> -> echo code dir
  local tar; tar=$(ls $CK/$1_*.tar); mkdir -p $L/code_$1
  tar -xf $tar -C $L/code_$1
  test -f $L/code_$1/studies/cms_mc_weights_v3/deliver/build_mc_delivery.py
  echo "$1 tar $(basename $tar) commit $(git get-tar-commit-id < $tar)" >&2
  echo $L/code_$1
}
S=studies/lq_signals_20261212
case "$WHAT" in
  data)
    R=$(unpack $SIDE)
    mkdir -p $L/runs && cp -a $B/work/fullrun_20261025/data/runs/. $L/runs/
    echo "copied runs: $(find $L/runs -type f | wc -l) files"; df -h $L | tail -1
    for m in cut kept; do
      python -u $W/scripts/proof_data.py --repo $R --runs-dir $L/runs --out-dir $W/$SIDE/data_$m --mode $m
    done ;;
  mc)
    R=$(unpack $SIDE)
    /usr/bin/time -v python -u $W/scripts/proof_mc.py --repo $R --old-build $F/build_20261129 \
      --scratch $F/scratch_20261129 --local $L/copies --out-root $W/$SIDE/mc ;;
  lq)
    R=$(unpack $SIDE)
    mkdir -p $L/runs && cp -a $LQW/runs/record42293 $L/runs/
    TITLE=$(python -c "import json;print(json.load(open('$R/$S/samples.json'))['records']['42293']['title'])")
    mkdir -p $W/$SIDE
    (cd $R && python -u $S/lq_build.py --runs-dir $L/runs --record 42293 --sample LQToBMu_M-1000_pair \
      --title "$TITLE" --out-dir $W/$SIDE/lq --out-stem CMS_2016GH_LQToBMu_M-1000_pair_signal --date 2026-12-12 \
      --scratch-dir $L/lqscratch --min-events-per-fs 1)
    mkdir -p $L/lqin
    for f in $LQW/build/*_nopeakcut_2026-12-12.root; do ln -s $f $L/lqin/; done
    rm $L/lqin/CMS_2016GH_LQToBMu_M-1000_pair_signal_nopeakcut_2026-12-12.root
    ln -s $W/$SIDE/lq/CMS_2016GH_LQToBMu_M-1000_pair_signal_nopeakcut_2026-12-12.root $L/lqin/
    ls -la $L/lqin
    (cd $R && python -u $S/normalise_20261213/normalise_lq_nopeakcut.py --in-dir $L/lqin \
      --out-dir $W/$SIDE/lq_norm --report $W/$SIDE/lq_norm_report.json) ;;
  post)
    rc=0
    for side in old new; do
      R=$(unpack $side)
      for m in cut kept; do
        mkdir -p $W/$side/sm_$m
        (cd $R && python -u studies/mc_expansion_20261103/delivery/start_masses.py \
          --data-root $W/$side/data_$m/fullrun_bumpnet.root --mc-root $W/$side/mc/$m/fullrun_summedSM_mc.root \
          --out-csv $W/$side/sm_$m/start_masses.csv --out-json $W/$side/sm_$m/start_masses.json) || rc=1
        (cd $R && python -u studies/tails_rebuild_20261212/make_bumpnet_tails.py \
          --data-cropped $W/$side/data_$m/fullrun_bumpnet_cropped.root --data-uncropped $W/$side/data_$m/fullrun_bumpnet.root \
          --mc $W/$side/mc/$m/fullrun_summedSM_mc.root --table $W/$side/sm_$m/start_masses.csv \
          --out-dir $W/$side/bumpnet_$m \
          --old-table studies/nominal6_additions_20261127/bumpnet_input_20261202/CMS_Run2016GH_data-prod2026-10-25_MC-build2026-11-29_common_start_masses.csv) || rc=1
      done
    done
    D25=$B/work/fullrun_20261025/deliver/data/CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_data_bumpnet
    LS=CMS_2016GH_LQToBMu_M-1000_pair_signal
    python -u $W/scripts/compare_proof.py --out $W/compare_proof.json \
      --pair data_cut_OLD_vs_NEW $W/old/data_cut $W/new/data_cut \
      --pair data_kept_OLD_vs_NEW $W/old/data_kept $W/new/data_kept \
      --pair data_cut_OLD_vs_25Oct_uncropped $W/old/data_cut/fullrun_bumpnet.root ${D25}_uncropped.root \
      --pair data_cut_OLD_vs_25Oct_cropped $W/old/data_cut/fullrun_bumpnet_cropped.root ${D25}_cropped.root \
      --pair data_kept_OLD_vs_12Dec $W/old/data_kept $T/data_build \
      --pair mc_cut_OLD_vs_NEW $W/old/mc/cut $W/new/mc/cut \
      --pair mc_kept_OLD_vs_NEW $W/old/mc/kept $W/new/mc/kept \
      --pair mc_cut_OLD_vs_29Nov $W/old/mc/cut $F/build_20261129 \
      --pair mc_kept_OLD_vs_12Dec $W/old/mc/kept $T/mc_build \
      --pair lq_OLD_vs_NEW $W/old/lq $W/new/lq \
      --pair lq_standard_OLD_vs_12Dec $W/old/lq/${LS}_standard_2026-12-12.root $LQW/build/${LS}_standard_2026-12-12.root \
      --pair lq_nopeakcut_OLD_vs_12Dec $W/old/lq/${LS}_nopeakcut_2026-12-12.root $LQW/build/${LS}_nopeakcut_2026-12-12.root \
      --pair lq_norm_OLD_vs_NEW $W/old/lq_norm $W/new/lq_norm \
      --pair start_masses_cut_OLD_vs_NEW $W/old/sm_cut/start_masses.csv $W/new/sm_cut/start_masses.csv \
      --pair start_masses_kept_OLD_vs_NEW $W/old/sm_kept/start_masses.csv $W/new/sm_kept/start_masses.csv \
      --pair start_masses_cut_OLD_vs_29Nov $W/old/sm_cut/start_masses.csv $F/deliver_20261129/CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_mc.root.start_masses.csv \
      --pair start_masses_kept_OLD_vs_12Dec $W/old/sm_kept/start_masses.csv $T/post/start_masses_tails.csv \
      --pair bumpnet_cut_OLD_vs_NEW $W/old/bumpnet_cut $W/new/bumpnet_cut \
      --pair bumpnet_kept_OLD_vs_NEW $W/old/bumpnet_kept $W/new/bumpnet_kept || rc=1
    echo "post rc=$rc"; exit $rc ;;
  *) echo "unknown WHAT=$WHAT" >&2; exit 1 ;;
esac
echo "Job WHAT=$WHAT SIDE=$SIDE finished at $(date)"
