#!/bin/bash
# Delivery draft of the Nominal-6 MC build (29 Nov 2026), packaged like deliver_20261109/ (14 Nov). COPIES only
# (cp -p, then cmp) from build_20261129/ into the NEW folder deliver_20261129/; never moves, deletes or overwrites:
#  * the summed file as CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_mc.root;
#  * per_sample/: the 77 per-sample files under the names of build_jobs/per_sample_names_20261129.txt;
#  * start_masses.py (14 Nov script, report checkout 070a569, unchanged) -> the CSV in the folder + a JSON in evidence/;
#  * per_sample_sumcheck.py (report checkout bac88d7, unchanged) -> evidence/per_sample_sumcheck_20261129.json.
# README, MANIFEST and SHA256SUMS.txt are added afterwards (written in git, copied in).
#PBS -N n6_deliver
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
set -euo pipefail
B=/storage/agrp/berkom/atlas-utilization; W=$B/work/mcexp_20261103/full; O=$B/work/fullrun_20261025; D=$W/deliver_20261129; P=$D/per_sample
F=CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_mc.root
export OMP_NUM_THREADS=1 MPLCONFIGDIR=$W/.mplconfig XDG_CACHE_HOME=$W/.cache HOME=$W/.jobhome
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $B/envs/atlas-pipeline
echo "on $(hostname) at $(date)"
mkdir $D $P
cp -p $W/build_20261129/fullrun_summedSM_mc.root $D/$F; cmp $W/build_20261129/fullrun_summedSM_mc.root $D/$F
n=0
while read rid name; do
  src=$W/build_20261129/fullrun_record${rid}_mc.root
  test ! -e $P/$name
  cp -p $src $P/$name
  cmp $src $P/$name
  n=$((n+1))
done < $W/build_jobs/per_sample_names_20261129.txt
echo "copied and cmp-identical: $n"; test $n = 77; test "$(ls $P | wc -l)" = 77
sha256sum $D/$F
cd $B/checkouts/mcexp_20261103/report_070a56996671f00ee483b7f42f910410a8094b73; echo "commit=$(git rev-parse HEAD)"
python -u studies/mc_expansion_20261103/delivery/start_masses.py \
  --data-root $O/deliver/data/CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_data_bumpnet_uncropped.root \
  --mc-root $D/$F --out-csv $D/$F.start_masses.csv --out-json $W/evidence/start_masses_20261129.json
cd $B/checkouts/mcexp_20261103/report_bac88d74261db0cfd21c69941cf78820328ae514; echo "commit=$(git rev-parse HEAD)"
python -u studies/mc_expansion_20261103/delivery/per_sample_sumcheck.py --summed $D/$F --per-sample-dir $P \
  --out $W/evidence/per_sample_sumcheck_20261129.json
sha256sum $D/$F $O/deliver/data/CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_data_bumpnet_uncropped.root
echo "done $(date)"
