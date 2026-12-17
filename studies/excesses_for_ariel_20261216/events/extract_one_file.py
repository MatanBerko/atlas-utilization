"""Event-level extraction for Ariel's excesses (16 Dec 2026): ONE data file.

Runs the UNCHANGED 25 Oct 2026 per-file driver (studies/cms_datasets/cluster/run_dataset_on_file.py at the pinned
checkout 75b399e, --population matched5, exactly the production arguments) in this process, plus its own
--debug-event-dump option (run, luminosityBlock, event per accepted event). Nothing in the driver is edited; this
wrapper only listens to three of its module-level functions (each wrapper calls the original and returns its result
unchanged):
  - run_combination_funnel: to know when the DELIVERED version (rare4) is being processed, and its exclusive flags;
  - _group_by_final_state_with_mask: the row mask of each final-state group;
  - _calculate_combination_invariant_mass: the per-event mass of each object combination (one value per row of the
    group, in row order, the same array the driver stores).
and replaces resolve_file_url with the URL the 25 Oct job itself recorded (so the same file is read even if the
portal's file list changed since).

For every mass that belongs to a target histogram (the build's mapping: multiplicity.cap_label + combination_allowed,
then the histogram name) and falls in a target bin (excess bin +- 1), the event's run/lumi/event is taken from the
debug dump row of the same event: the dump has one row per accepted event in the driver's own row order, and the
rare4 rows are the rows not labelled VERSION_B_REJECTED, in order. Checks per hit: the dump's final-state label equals
the label the mass was computed under, and the dump's exclusive flag equals the driver's. An event is kept as in the
delivery: DoubleMuon all accepted events, every other dataset its exclusive events.

Check per file: the rare4 shards this run writes must be identical (every signature, every value, the final-state
counts) to the 25 Oct shards (local copies given with --orig-dir).

    python -I -B extract_one_file.py   (-B: no bytecode files written into the checkout) --repo R --dataset DS --record N --file-index I --url URL --orig-dir D \
        --targets targets.json --workdir W --out OUT.json
"""
import argparse
import csv
import json
import os
import sqlite3
import sys
import time

import numpy as np

ap = argparse.ArgumentParser()
for k in ('--repo', '--dataset', '--url', '--orig-dir', '--targets', '--workdir', '--out'):
    ap.add_argument(k, required=True)
ap.add_argument('--record', type=int, required=True)
ap.add_argument('--file-index', type=int, required=True)
a = ap.parse_args()

t0 = time.time()
os.chdir(a.repo)                       # as production (pbs_matched4.sh: cd "$REPO_DIR")
sys.path.insert(0, a.repo)
import awkward as ak  # noqa: E402
import studies.cms_datasets.cluster.run_dataset_on_file as D  # noqa: E402
from studies.cms_datasets.common import multiplicity as M  # noqa: E402
from studies.m0m1j0_cms.histograms import _convert_to_bumpnet_name  # noqa: E402
from services.pipelines.im_pipeline import prepare_im_combination_name  # noqa: E402
from services.storage.sqlite_shards import _deserialize_array  # noqa: E402

T = json.load(open(a.targets))['targets']
TBINS = {h: {float(b['bin_low_gev']): b for b in t['bins'].values()} for h, t in T.items()}
S = {'rare4': False, 'masks': {}, 'excl': None, 'n_rows': None, 'hits': [], 'n_target_combos': 0,
     'n_rare4_funnel_calls': 0, 'max_target_signature_size': 0}

_orig_url, _orig_funnel = D.resolve_file_url, D.run_combination_funnel
_orig_group, _orig_calc = D._group_by_final_state_with_mask, D._calculate_combination_invariant_mass


def resolve_file_url(record_id, file_index):
    assert (record_id, file_index) == (a.record, a.file_index)
    return a.url


def run_combination_funnel(obj_record, is_exclusive_selected, job_tag, all_combinations, im_config, logger,
                           writer_incl, writer_excl, mc_siblings=None):
    r4 = str(writer_incl.db_path).endswith('dataset_shard_rare4_inclusive.sqlite')
    if r4:
        S['n_rare4_funnel_calls'] += 1
        S['excl'] = np.asarray(is_exclusive_selected, dtype=bool)
        S['n_rows'] = len(obj_record)
    S['rare4'] = r4
    try:
        return _orig_funnel(obj_record, is_exclusive_selected, job_tag, all_combinations, im_config, logger,
                            writer_incl, writer_excl, mc_siblings=mc_siblings)
    finally:
        S['rare4'] = False


def _group_by_final_state_with_mask(obj_record):
    for label, fs_events, mask in _orig_group(obj_record):
        if S['rare4']:
            S['masks'][label] = np.asarray(mask, dtype=bool)
        yield label, fs_events, mask


def _calculate_combination_invariant_mass(fs_events, combination, im_config, calculator, logger, label):
    res = _orig_calc(fs_events, combination, im_config, calculator, logger, label)
    if S['rare4'] and res[0] is not None:
        im = prepare_im_combination_name('x', 'x', combination).split('_IM_', 1)[1]
        capped = M.cap_label(label)
        if M.combination_allowed(capped, im):
            name = 'ROI_' + _convert_to_bumpnet_name(capped, im) + '_width_10.0'
            if name in TBINS:
                S['n_target_combos'] += 1
                rows = np.where(S['masks'][label])[0][D._recompute_exact_count_row_mask(fs_events, combination)]
                m = ak.to_numpy(res[0]).astype(np.float32)          # exactly as the driver stores it
                assert len(rows) == len(m), (name, len(rows), len(m))
                ok = ~np.isnan(m)
                rows, m = rows[ok], m[ok]
                S['max_target_signature_size'] = max(S['max_target_signature_size'], int(m.size))
                lo = np.floor(m.astype(np.float64) / 10.0) * 10.0
                for r, mv, lv in zip(rows, m, lo):
                    if float(lv) in TBINS[name]:
                        S['hits'].append((int(r), label, name, float(mv), float(lv)))
    return res


D.resolve_file_url = resolve_file_url
D.run_combination_funnel = run_combination_funnel
D._group_by_final_state_with_mask = _group_by_final_state_with_mask
D._calculate_combination_invariant_mass = _calculate_combination_invariant_mass

sys.argv = ['run_dataset_on_file.py', '--dataset-label', a.dataset, '--record-id', str(a.record),
            '--file-index', str(a.file_index), '--output-dir', a.workdir, '--population', 'matched5',
            '--debug-event-dump']
D.main()
t_driver = time.time() - t0
assert S['n_rare4_funnel_calls'] == 1, S['n_rare4_funnel_calls']
assert S['max_target_signature_size'] <= D.COVERAGE_CAP_PER_SIGNATURE   # no subsampled signature

# ---- join the hits to the debug dump (streamed; one row per accepted event, driver row order)
need = {}
for h in S['hits']:
    need.setdefault(h[0], []).append(h)
found, k = {}, 0
with open(os.path.join(a.workdir, 'debug_events.csv'), newline='') as f:
    rd = csv.DictReader(f)
    for row in rd:
        if row['final_state'] == 'VERSION_B_REJECTED':
            continue
        if k in need:
            found[k] = (int(row['run']), int(row['luminosityBlock']), int(row['event']), row['final_state'],
                        int(row['exclusive']))
        k += 1
assert k == S['n_rows'], (k, S['n_rows'])
events, n_label_mismatch, n_excl_mismatch, n_not_exclusive = [], 0, 0, 0
for r, hs in need.items():
    run, lumi, evt, fs, ex = found[r]
    for (_r, label, name, mass, lo) in hs:
        n_label_mismatch += int(fs != label)
        n_excl_mismatch += int(bool(ex) != bool(S['excl'][r]))
        if a.dataset == 'DoubleMuon' or ex:
            events.append([run, lumi, evt, name, round(mass, 4), lo])
        else:
            n_not_exclusive += 1


# ---- the rare4 shards must equal the 25 Oct ones
def shard_content(p):
    c = sqlite3.connect(f'file:{p}?mode=ro', uri=True)
    try:
        arrs = {}
        for sig, payload in c.execute('SELECT signature, payload FROM array_chunks ORDER BY id'):
            arrs.setdefault(sig, []).append(_deserialize_array(payload))
        fsc = sorted(c.execute('SELECT final_state, n_events FROM final_state_counts').fetchall())
    finally:
        c.close()
    return {s: np.concatenate(v) for s, v in arrs.items()}, fsc


identical = {}
for kind in ('inclusive', 'exclusive'):
    fn = f'dataset_shard_rare4_{kind}.sqlite'
    (na, nf), (oa, of) = shard_content(os.path.join(a.workdir, fn)), shard_content(os.path.join(a.orig_dir, fn))
    identical[kind] = bool(nf == of and na.keys() == oa.keys() and
                           all(np.array_equal(na[s], oa[s]) for s in na))

json.dump({'dataset': a.dataset, 'record': a.record, 'file_index': a.file_index, 'url': a.url,
           'seconds_driver': round(t_driver, 1), 'seconds_total': round(time.time() - t0, 1),
           'n_rare4_rows': S['n_rows'], 'n_target_combinations': S['n_target_combos'],
           'n_hits': len(S['hits']), 'n_hits_kept': len(events), 'n_hits_not_exclusive': n_not_exclusive,
           'n_label_mismatch': n_label_mismatch, 'n_exclusive_mismatch': n_excl_mismatch,
           'rare4_shards_identical_to_25oct': identical,
           'columns': ['run', 'luminosityBlock', 'event', 'histogram', 'mass_gev', 'bin_low_gev'],
           'events': events}, open(a.out, 'w'))
print(json.dumps({'file': f'{a.dataset} {a.record} {a.file_index}', 'hits': len(S['hits']), 'kept': len(events),
                  'label_mismatch': n_label_mismatch, 'excl_mismatch': n_excl_mismatch, 'identical': identical,
                  'seconds': round(time.time() - t0, 1)}))
