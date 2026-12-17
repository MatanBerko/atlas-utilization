"""Merge and validate the event-level extraction (16 Dec 2026) into events_in_excesses.csv.

Validation (all must hold, else no CSV is written):
  1. every one of the 541 planned files has a result, and no file is listed twice;
  2. per file: the rare4 shards written by the rerun are identical to the 25 Oct shards (inclusive and exclusive),
     0 final-state label mismatches and 0 exclusive-flag mismatches between the mass rows and the event dump;
  3. per target bin (147 histograms, 781 bins = each excess bin +- 1): the number of extracted entries equals the
     observed data count of the delivered histogram EXACTLY;
  4. no (run, luminosityBlock, event) appears twice in the same histogram (each collision counted once).

    python merge_events.py plan.json targets.json excesses.csv OUTDIR/*.json  --csv OUT.csv --summary OUT.json
"""
import argparse
import collections
import csv
import json

ap = argparse.ArgumentParser()
ap.add_argument('plan')
ap.add_argument('targets')
ap.add_argument('excesses')
ap.add_argument('parts', nargs='+')
ap.add_argument('--csv', required=True)
ap.add_argument('--summary', required=True)
a = ap.parse_args()

plan = json.load(open(a.plan))
planned = {(f['dataset'], f['record'], f['file_index']) for job in plan['jobs'] for f in job}
T = json.load(open(a.targets))['targets']
EX = {r['excess_id']: r for r in csv.DictReader(open(a.excesses))}

files, problems = {}, []
for p in a.parts:
    d = json.load(open(p))
    if d.get('part') == 'pilot':
        continue
    for m in d['missing']:
        problems.append(f'missing in part {d["part"]}: {m}')
    for r in d['files']:
        key = (r['dataset'], r['record'], r['file_index'])
        if key in files:
            problems.append(f'duplicate file {key}')
        files[key] = r
not_done = planned - set(files)
problems += [f'no result: {k}' for k in sorted(not_done)]
for k, r in files.items():
    if not all(r['rare4_shards_identical_to_25oct'].values()):
        problems.append(f'shards differ: {k}')
    if r['n_label_mismatch'] or r['n_exclusive_mismatch']:
        problems.append(f'alignment mismatch: {k}')

rows = []
for (ds, rec, fi), r in sorted(files.items()):
    for run, lumi, evt, h, mass, lo in r['events']:
        b = T[h]['bins'][f'{lo:.1f}']
        xid = b['excess_ids'][0]
        assert len(b['excess_ids']) == 1
        x = EX[xid]
        rows.append({'excess_id': xid, 'histogram': h, 'final_state': x['final_state'],
                     'objects_in_mass': x['objects_in_mass'], 'excess_position_gev': x['position_gev'],
                     'run': run, 'luminosityBlock': lumi, 'event': evt, 'mass_gev': mass,
                     'bin_low_gev': lo, 'bin_high_gev': b['bin_high_gev'],
                     'in_excess_bin': int(abs(lo - float(x['bin_low_gev'])) < 1e-6),
                     'primary_dataset': ds, 'opendata_record_id': rec, 'file_index_in_record': fi})

got = collections.Counter((r['histogram'], f"{r['bin_low_gev']:.1f}") for r in rows)
n_bad_bins, bad = 0, []
for h, t in T.items():
    for k, b in t['bins'].items():
        if got.get((h, k), 0) != b['data_count']:
            n_bad_bins += 1
            bad.append([h, k, b['data_count'], got.get((h, k), 0)])
dup = collections.Counter((r['histogram'], r['run'], r['luminosityBlock'], r['event']) for r in rows)
n_dup = sum(v > 1 for v in dup.values())
if n_bad_bins:
    problems.append(f'{n_bad_bins} target bins with a count different from the histogram')
if n_dup:
    problems.append(f'{n_dup} duplicated events within a histogram')

summary = {'n_files_planned': len(planned), 'n_files_done': len(files), 'n_entries': len(rows),
           'n_expected_entries': json.load(open(a.targets))['expected_entries'],
           'n_distinct_events': len({(r['run'], r['luminosityBlock'], r['event']) for r in rows}),
           'n_target_bins': sum(len(t['bins']) for t in T.values()), 'n_bins_count_mismatch': n_bad_bins,
           'bins_count_mismatch_first20': bad[:20], 'n_duplicates_within_histogram': n_dup,
           'n_hits_not_exclusive_dropped': sum(r['n_hits_not_exclusive'] for r in files.values()),
           'driver_hours': round(sum(r['seconds_driver'] for r in files.values()) / 3600, 2),
           'total_hours': round(sum(r['seconds_total'] for r in files.values()) / 3600, 2),
           'all_shards_identical': all(all(r['rare4_shards_identical_to_25oct'].values()) for r in files.values()),
           'problems': problems[:50], 'n_problems': len(problems)}
json.dump(summary, open(a.summary, 'w'), indent=1)
print(json.dumps(summary, indent=1))
if problems:
    raise SystemExit('VALIDATION FAILED: no CSV written')
rows.sort(key=lambda r: (r['excess_id'], r['bin_low_gev'], r['run'], r['luminosityBlock'], r['event']))
with open(a.csv, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print('wrote', a.csv, len(rows))
