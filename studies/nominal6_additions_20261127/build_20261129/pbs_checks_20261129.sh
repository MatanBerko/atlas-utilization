#!/bin/bash
# Checks of the Nominal-6 MC build (29 Nov 2026). Report only, reads only; outputs go to NEW folders (the scripts
# refuse existing ones). As full/build_jobs/pbs_checks_20261109.sh (14 Nov), except:
#  * checks_v4.py (pin 6de9d3e, unchanged) runs on build_20261129 / scratch_20261129;
#  * checks_n6.py (report checkout 207709f0cfeac8924b9c44972aecc3d0617093d1; a copy of checks_final.py d7fc115 changed only for the 6 new
#    samples) replaces checks_final.py: registry v6, the 14 Nov build as the comparison build, all three production
#    folders and audits;
#  * zpeak_plots_n6.py (same checkout) redraws the Z-peak plots with groups covering all 77 samples.
#PBS -N n6_checks
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
set -euo pipefail
B=/storage/agrp/berkom/atlas-utilization; W=$B/work/mcexp_20261103/full; O=$B/work/fullrun_20261025; N=$B/work/mcexp_20261103/nominal6_runs_20261128
P=$B/checkouts/mcexp_20261103/repo_6de9d3e605900a628bae372bdba4ea3308e9750f; R=$B/checkouts/mcexp_20261103/report_207709f0cfeac8924b9c44972aecc3d0617093d1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export MPLCONFIGDIR=$W/.mplconfig XDG_CACHE_HOME=$W/.cache HOME=$W/.jobhome TMPDIR=$W/tmp_checks_20261129
mkdir -p $MPLCONFIGDIR $XDG_CACHE_HOME $HOME $TMPDIR
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $B/envs/atlas-pipeline
DU=$O/deliver/data/CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_data_bumpnet_uncropped.root
DC=$O/deliver/data/CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_data_bumpnet_cropped.root
echo "Job $PBS_JOBID on $(hostname) at $(date)"
sha256sum $DU $DC $W/registry/cms_mc_normalisation_v6.json
cd $P; test "$(git rev-parse HEAD)" = 6de9d3e605900a628bae372bdba4ea3308e9750f; test -z "$(git status --porcelain)"; echo "pin=$(git rev-parse HEAD)"
/usr/bin/time -v python -u studies/mc_expansion_20261103/post/checks_v4.py --build-dir $W/build_20261129 --prefix fullrun \
    --runs $W/runs --data-root $DU --out $W/evidence/checks_v4_20261129 --data-runs $O/data/runs --mc-scratch $W/scratch_20261129 || echo "checks_v4 rc=$?"
cd $R; test "$(git rev-parse HEAD)" = 207709f0cfeac8924b9c44972aecc3d0617093d1; echo "report=$(git rev-parse HEAD)"
S=studies/nominal6_additions_20261127/build_20261129
/usr/bin/time -v python -u $S/checks_n6.py --build-dir $W/build_20261129 --old-build-dir $W/build_20261109 \
    --data-root $DU --data-cropped $DC --registry $W/registry/cms_mc_normalisation_v6.json \
    --audit $W/evidence/production_audit.json --audit $O/mc/evidence/production_audit.json --audit $N/evidence/production_audit.json \
    --runs $W/runs --runs $O/mc/runs --runs $N/runs --out $W/evidence/checks_n6_20261129
/usr/bin/time -v python -u $S/zpeak_plots_n6.py --pin-repo $P --data-runs $O/data/runs --mc-scratch $W/scratch_20261129 \
    --build-dir $W/build_20261129 --out $W/evidence/zpeak_n6_20261129
rm -rf $TMPDIR
echo "Job $PBS_JOBID finished at $(date)"
