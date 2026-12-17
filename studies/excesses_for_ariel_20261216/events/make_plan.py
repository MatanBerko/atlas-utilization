"""Job plan for the event-level extraction (16 Dec 2026): the 541 data files of the 25 Oct production (their own
job_metadata.json: dataset, record, file index, the URL actually read, elapsed time), packed into NJOBS bundles of
about equal 25 Oct run time (longest first, each to the currently lightest bundle), plus a 3-file pilot and a 3-job smoke test (smallest MuonEG, smallest DoubleMuon, median SingleMuon).

    python make_plan.py files_25oct.json NJOBS plan.json
"""
import json
import sys

files, njobs, out = json.load(open(sys.argv[1])), int(sys.argv[2]), sys.argv[3]
assert len(files) == 541 and all(f['commit'].startswith('75b399e') and f['population'] == 'matched5' for f in files)
jobs = [[] for _ in range(njobs)]
load = [0.0] * njobs
for f in sorted(files, key=lambda f: -f['elapsed_sec']):
    k = min(range(njobs), key=lambda i: load[i])
    jobs[k].append(f)
    load[k] += f['elapsed_sec']
small = sorted(files, key=lambda f: f['elapsed_sec'])
sm = [f for f in small if f['dataset'] == 'SingleMuon']
pilot = [next(f for f in small if f['dataset'] == 'MuonEG'), next(f for f in small if f['dataset'] == 'DoubleMuon'),
         sm[len(sm) // 2]]
# multi-job smoke test before the second full run (Matan, 16 Dec): 3 one-file jobs submitted together as an array,
# so their scratch paths carry the bracketed array ids; small files that had hits in the lost first run's logs.
SMOKE = [('DoubleMuon', 30522, 27), ('DoubleEG', 30554, 46), ('SingleMuon', 30563, 51)]
smoke = [[next(f for f in files if (f['dataset'], f['record'], f['file_index']) == k)] for k in SMOKE]
json.dump({'pilot': pilot, 'smoke': smoke, 'jobs': jobs, 'job_load_sec_25oct': load}, open(out, 'w'), indent=0)
print('jobs', njobs, 'files/job', min(map(len, jobs)), '-', max(map(len, jobs)),
      'h/job 25oct %.2f-%.2f' % (min(load) / 3600, max(load) / 3600), 'total h %.1f' % (sum(load) / 3600),
      'pilot', [(f['jobdir'], round(f['elapsed_sec'])) for f in pilot])
