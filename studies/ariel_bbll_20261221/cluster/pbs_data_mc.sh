#!/bin/bash
# Ariel bb+ll, 21 Dec 2026: DATA and MC per-event masses (independent of the LQ production).
#  1. DATA: node-local copy of the 25 Oct per-file outputs (hash-verified), then extract_data.py (25 Oct builder at
#     75b399e, Z cut on, peak removal off, tails kept; = the 16 Dec test's data) -> data/: data_events.npz, log, and
#     a content comparison of the rebuilt fullrun_bumpnet.root with the kept zcut_on_peak_off file (must be equal).
#  2. MC: extract_mc.py on the 29 Nov scratch (record by record copied to node-local disk) -> mc/.
# Inputs read only: data runs hashed before/after; MC scratch listed (size, mtime) before/after.
# Writes only $W/data, $W/mc, $W/evidence_data_mc. Nothing to $HOME.
#PBS -N bbll_data_mc
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=1:mem=32gb,walltime=04:00:00,io=25
set -euo pipefail
W=/storage/agrp/berkom/ariel_bbll_20261221
A=/storage/agrp/berkom/atlas-utilization
RUNS=$A/work/fullrun_20261025/data/runs
MCS=$A/work/mcexp_20261103/full/scratch_20261129
R75=$A/checkouts/fullrun_20261025/repo_75b399e
NOC=/storage/agrp/berkom/cms_nocuts_20261215/data_builds/zcut_on_peak_off/fullrun_bumpnet.root
L=${TMPDIR:?}/bbll_dm; mkdir -p $L/home $L/mpl $L/cache $L/tmp
trap 'rm -rf $L' EXIT
export HOME=$L/home MPLCONFIGDIR=$L/mpl XDG_CACHE_HOME=$L/cache TMPDIR=$L/tmp PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
source /usr/wipp/conda/24.5.0/etc/profile.d/conda.sh; conda activate $A/envs/atlas-pipeline
echo "Job ${PBS_JOBID:-} on $(hostname) at $(date)"; df -h $L | tail -1
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at start: $NF"; test "$NF" -lt 135000
cd $W/scripts && sha256sum -c SHA256SUMS_scripts.txt
test ! -e $W/data; test ! -e $W/mc; test ! -e $W/evidence_data_mc
mkdir $W/evidence_data_mc; E=$W/evidence_data_mc
test -z "$(git -C $R75 status --porcelain)"
hash_dir() { (cd "$1" && find . -type f | LC_ALL=C sort | xargs -d '\n' sha256sum); }
hash_dir $RUNS > $E/data_runs_sha256_before.txt; sha256sum $NOC > $E/nocuts_ref_sha256.txt
(cd $MCS && find . -type f -printf '%p %s %T@\n' | LC_ALL=C sort) > $E/mc_scratch_list_before.txt
echo "hashed at $(date)"
mkdir $L/runs; cp -a $RUNS/. $L/runs/
diff $E/data_runs_sha256_before.txt <(hash_dir $L/runs)
echo "node-local data copy verified at $(date)"; df -h $L | tail -1
/usr/bin/time -v python -u $W/scripts/extract_data.py --repo $R75 --runs-dir $L/runs --out-dir $L/data_out
test -z "$(git -C $R75 status --porcelain)"
python - $L/data_out/fullrun_bumpnet.root $NOC $L/data_out/data_events.npz > $L/data_compare.json <<'PY'
import json, sys, numpy as np, uproot
a, b = uproot.open(sys.argv[1]), uproot.open(sys.argv[2])
ka = sorted(k.split(";")[0] for k in a.keys()); kb = sorted(k.split(";")[0] for k in b.keys())
res = {"same_names": ka == kb, "n": len(ka), "n_content_equal": 0, "n_edges_equal": 0}
for k in ka:
    if k not in kb: continue
    res["n_content_equal"] += bool(np.array_equal(a[k].values(flow=True), b[k].values(flow=True)))
    res["n_edges_equal"] += bool(np.array_equal(a[k].axis().edges(), b[k].axis().edges()))
ev = np.load(sys.argv[3]); res["captured_vs_builder"] = {}
for key, lep, fs in (("ee_bb", "e", "2ex_0mx_0jx_2bx"), ("mumu_bb", "m", "0ex_2mx_0jx_2bx")):
    for c in ("l0b0", "l1b1", "l0b1", "l1b0"):
        name = f"ROI_mass_{c.replace('l', lep)}_cat_{fs}_width_10.0"
        res["captured_vs_builder"][name] = bool(np.array_equal(ev[f"{key}|h1d|{c}"], a[name].values()))
res["all_pass"] = (res["same_names"] and res["n_content_equal"] == res["n"] == res["n_edges_equal"]
                   and all(res["captured_vs_builder"].values()))
print(json.dumps(res, indent=1))
PY
cat $L/data_compare.json
mkdir $W/data
cp -p $L/data_out/data_events.npz $L/data_out/extract_data_log.json $L/data_compare.json $W/data/
sha256sum $L/data_out/*.root > $W/data/rebuilt_root_sha256.txt
python -c "import json,sys; sys.exit(0 if json.load(open('$L/data_compare.json'))['all_pass'] else 4)"
rm -rf $L/runs $L/data_out
/usr/bin/time -v python -u $W/scripts/extract_mc.py --scratch $MCS --local $L/mc_local --out-dir $L/mc_out
mkdir $W/mc; cp -p $L/mc_out/* $W/mc/
hash_dir $RUNS > $E/data_runs_sha256_after.txt
(cd $MCS && find . -type f -printf '%p %s %T@\n' | LC_ALL=C sort) > $E/mc_scratch_list_after.txt
cmp $E/data_runs_sha256_before.txt $E/data_runs_sha256_after.txt && cmp $E/mc_scratch_list_before.txt $E/mc_scratch_list_after.txt \
  && echo "INPUTS UNCHANGED" || { echo "INPUTS CHANGED"; exit 3; }
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at end: $NF"
echo "Job ${PBS_JOBID:-} finished at $(date)"
