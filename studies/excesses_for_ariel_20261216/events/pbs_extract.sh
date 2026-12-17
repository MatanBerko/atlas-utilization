#!/bin/bash
# Event-level extraction for Ariel's excesses (16 Dec 2026). One job = one bundle of 25 Oct data files (plan.json),
# or the 3-file pilot (PART=pilot). Per file: copy the file's 25 Oct rare4 shards to node-local scratch, run
# extract_one_file.py (the unchanged 25 Oct driver from the pinned checkout 75b399e + its event dump), keep only the
# small result. One output file per job: $W/out/<part>.json. Everything else stays on node-local scratch.
# Reads only: the pinned checkout, the 25 Oct per-file outputs, the NanoAOD files over XRootD.
#PBS -N exc_events
#PBS -q N
#PBS -m n
#PBS -S /bin/bash
#PBS -l select=1:ncpus=1:mem=12gb,walltime=06:00:00,io=25
set -uo pipefail
W=/storage/agrp/berkom/excesses_for_ariel_20261216
R=/storage/agrp/berkom/atlas-utilization/checkouts/fullrun_20261025/repo_75b399e
ORIG=/storage/agrp/berkom/atlas-utilization/work/fullrun_20261025/data/runs
PY=/storage/agrp/berkom/atlas-utilization/envs/atlas-pipeline/bin/python
C=75b399e2dfdacc50affd4e2c78bc865b12f000cc
PART=${PART:-${PBS_ARRAY_INDEX:?}}
OUTD=${OUTD:-out2}        # second run; out/ holds the empty results of array 5817395 (kept, not deleted)
PLANKEY=${PLANKEY:-jobs}  # 'jobs' (the 60 bundles) or 'smoke' (3 one-file jobs); PART=pilot uses the pilot
echo "part $PART host $(hostname) start $(date --iso-8601=seconds)"

NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at start: $NF"
test "$NF" -lt 135900 || { echo "STOP: file count $NF too close to 136,000"; exit 3; }
test "$(git -C $R rev-parse HEAD)" = $C || { echo "STOP: checkout not at $C"; exit 4; }
test -z "$(git --no-optional-locks -C $R status --porcelain)" || { echo "STOP: checkout not clean"; exit 4; }
(cd $W/scripts_v2 && sha256sum -c --quiet SHA256SUMS) || { echo "STOP: scripts changed"; exit 5; }
test -d $W/$OUTD && test ! -e $W/$OUTD/$PART.json || { echo "STOP: $W/$OUTD missing or $PART.json exists"; exit 6; }

SCR=${TMPDIR:?}/exc_$PART; mkdir -p $SCR/home $SCR/res; cd $SCR
export HOME=$SCR/home XDG_CACHE_HOME=$SCR/home/.cache MPLCONFIGDIR=$SCR/home/.mpl
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
trap 'rm -rf $SCR' EXIT

$PY -I -c "
import json,sys
p=json.load(open('$W/scripts_v2/plan.json'))
fs=p['pilot'] if '$PART'=='pilot' else p['$PLANKEY'][int('$PART')]
for f in fs: print(f['jobdir'], f['dataset'], f['record'], f['file_index'], f['url'])
" > $SCR/files.txt
# Writes $W/$OUTD/$PART.json from the per-file results so far. The node-local path contains "[n]" for array subjobs,
# so the results are listed with os.listdir (a glob pattern would treat the brackets as a wildcard: the bug of the
# first array 5817395, whose results were lost). Rewritten after every file, so finished files survive a failure.
merge() {
$PY -I -c "
import json,os
d='$SCR/res'
fs=[l.split() for l in open('$SCR/files.txt')]
res=[json.load(open(os.path.join(d,n))) for n in sorted(os.listdir(d)) if n.endswith('.json')]
done={(r['dataset'],r['record'],r['file_index']) for r in res}
missing=[f[0] for f in fs if (f[1],int(f[2]),int(f[3])) not in done]
tmp='$W/$OUTD/.$PART.json.tmp'
json.dump({'part':'$PART','n_files':len(fs),'missing':missing,'files':res},open(tmp,'w'))
os.replace(tmp,'$W/$OUTD/$PART.json')
print('files',len(fs),'done',len(res),'missing',missing)
"
}
n=0
while read -r JD DS REC FI URL; do
  n=$((n+1)); mkdir -p $SCR/orig $SCR/work
  cp $ORIG/$JD/dataset_shard_rare4_inclusive.sqlite $ORIG/$JD/dataset_shard_rare4_exclusive.sqlite $SCR/orig/
  /usr/bin/time -f "[$JD] maxrss_kb %M wall_s %e" $PY -I -B $W/scripts_v2/extract_one_file.py --repo $R \
    --dataset $DS --record $REC --file-index $FI --url "$URL" --orig-dir $SCR/orig \
    --targets $W/scripts_v2/targets.json --workdir $SCR/work --out $SCR/res/$n.json \
    2> >(grep -v -E "^\s*$" | tail -20 >&2)
  echo "[$JD] exit $?"
  rm -rf $SCR/orig $SCR/work
  merge
done < $SCR/files.txt

merge  # final write (also done after every file)
NF=$(lfs quota -u berkom /storage | tail -1 | awk '{print $6}'); echo "files at end: $NF"
echo "part $PART end $(date --iso-8601=seconds)"
