"""metadata.json for Ariel's excess package (16 Dec 2026). Every value is copied from an existing record in the
repository or the delivery folders; the source of each is written next to it. Values that could not be confirmed
from a record are labelled UNVERIFIED.

    python make_metadata.py MC_README.txt OUT/metadata.json
"""
import json
import re
import subprocess
import sys

MC_README, OUT = sys.argv[1:3]


def git_json(commit, path):
    return json.loads(subprocess.check_output(['git', 'show', f'{commit}:{path}']))


# ---- the 10 data records: stored portal metadata (repo commit 1528046, branch archive/master-2026-10-14)
REC_COMMIT = '1528046'
records = []
for ds, g, h, nfiles in (('DoubleMuon', 30522, 30555, 57), ('SingleMuon', 30530, 30563, 152),
                         ('DoubleEG', 30521, 30554, 133), ('MuonEG', 30528, 30561, 48),
                         ('SingleElectron', 30529, 30562, 151)):
    for era, r in (('Run2016G', g), ('Run2016H', h)):
        m = git_json(REC_COMMIT, f'studies/cms_coverage/portal_raw/data/record_{r}.json')
        m = m.get('metadata', m)
        records.append({'primary_dataset': ds, 'era': era, 'opendata_record_id': r,
                        'opendata_url': f'https://opendata.cern.ch/record/{r}', 'doi': m.get('doi'),
                        'dataset_name': m.get('title'), 'portal_number_files': m['distribution'].get('number_files'),
                        'portal_number_events': m['distribution'].get('number_events'),
                        'portal_size_bytes': m['distribution'].get('size')})
    records[-1]['files_used_both_eras'] = nfiles
    records[-2]['files_used_both_eras'] = nfiles

# ---- MC samples: the 77-sample table of the 29 Nov MC README (the summed MC used here = its tails-kept refill)
mc = []
for line in open(MC_README, encoding='utf-8').read().splitlines()[150:300]:
    m = re.match(r'^  (\d{5})\s+(\S+)\s+(.+?)\s{2,}([0-9.]+(?:e[+-]?\d+)?)\s+(.*)$', line)
    if m:
        src, _, status = m.group(5).partition('  |  ')
        mc.append({'record': int(m.group(1)), 'sample': m.group(2), 'group': m.group(3).strip(),
                   'sigma_eff_pb': float(m.group(4)), 'sigma_source': src.strip(), 'status': status.strip()})
assert len(mc) == 77, len(mc)

meta = {
 'description': 'Metadata of the CMS 2016 data and MC histograms given to BumpNet, and of the BumpNet network, for '
                'the excess list of 16 Dec 2026. Source of each value in "source"; UNVERIFIED = not confirmed from a '
                'record.',
 'collision_data': {
   'experiment': 'CMS', 'sqrt_s_TeV': 13, 'year': 2016, 'eras': ['Run2016G', 'Run2016H'],
   'format': 'NanoAOD v9 (UL2016_MiniAODv2_NanoAODv9), CERN Open Data',
   'run_range': {'Run2016G': [278820, 280385], 'Run2016H': [280919, 284044],
                 'source': 'text of Open Data record 14220 (golden JSON), quoted in data/cms/validated_runs/README.md',
                 'note': 'era boundaries; the first/last run actually present among the selected events was not '
                         'extracted (no run numbers are stored in the outputs, see README section 6)'},
   'records': records,
   'records_source': f'CERN Open Data portal API metadata stored in the repo, commit {REC_COMMIT} '
                     '(studies/cms_coverage/portal_raw/data/record_<id>.json); record ids and file counts also in '
                     'studies/cms_datasets/cluster/datasets_records.py:30-40 (production commit 75b399e)',
   'n_files_processed': 541,
   'events_after_deduplication': {'DoubleMuon': 9627969, 'SingleMuon': 155900821, 'DoubleEG': 6157959,
                                  'MuonEG': 19547, 'SingleElectron': 96293946,
                                  'source': '25 Oct data README (studies/fullrun_20261025/delivery/readmes)'},
 },
 'luminosity': {
   'certified_lumi_json': 'Cert_271036-284044_13TeV_Legacy2016_Collisions16_JSON.txt',
   'certified_lumi_json_record': 'https://opendata.cern.ch/record/14220',
   'certified_lumi_json_sha256': 'e63961f7d175746c3d1ba985d293de0a822d041094c7991c41cffa661d982e28',
   'certified_lumi_json_in_repo': 'data/cms/validated_runs/Cert_271036-284044_13TeV_Legacy2016_Collisions16_JSON.txt',
   'certified_lumi_json_applied_at': 'studies/cms_datasets/cluster/run_dataset_on_file.py:192-193, :2267 (commit 75b399e)',
   'certified_sections': {'Run2016G': {'runs': 70, 'lumisections': 43014},
                          'Run2016H': {'runs': 86, 'lumisections': 47793}},
   'integrated_luminosity_fb': 16.393, 'by_era_fb': {'Run2016G': 7.653261227, 'Run2016H': 8.740119304},
   'relative_uncertainty': 0.012,
   'source': 'Open Data record 1059 (Run2016Glumi.txt, Run2016Hlumi.txt; uncertainty 1.2% quoted verbatim from the '
             'record) as recorded in studies/hgg_cms/INVENTORY.md A.2 (repo commit c1e4da5); 16.393 is the value '
             'used for the MC normalisation (build_mc_delivery.py:149)',
   'caveat': 'The integrated luminosity is the documented G+H value for the certified sections; it was not '
             'recomputed for the exact trigger paths used (the portal says to sum per run for the chosen trigger). '
             'UNVERIFIED for the trigger mix used here.'},
 'trigger_and_deduplication': {
   'triggers': {'DoubleMuon': 'HLT_Mu17_TrkIsoVVL_Mu8_TrkIsoVVL_DZ OR HLT_Mu17_TrkIsoVVL_TkMu8_TrkIsoVVL_DZ; >= 2 '
                              'matched muons, leading > 17 GeV',
                'SingleMuon': 'HLT_IsoMu24 OR HLT_IsoTkMu24; >= 1 matched muon > 24 GeV',
                'DoubleEG': 'HLT_Ele23_Ele12_CaloIdL_TrackIdL_IsoVL_DZ; 2 matched electrons, both offline > 30 GeV',
                'MuonEG': 'HLT_Mu23_TrkIsoVVL_Ele12_CaloIdL_TrackIdL_IsoVL_DZ OR '
                          'HLT_Mu8_TrkIsoVVL_Ele23_CaloIdL_TrackIdL_IsoVL_DZ; >= 1 selected muon, electron leg '
                          '12/23 GeV by path',
                'SingleElectron': 'HLT_Ele27_WPTight_Gsf; matched electron, offline > 32 GeV',
                'trigger_object_match_dR': 0.1},
   'deduplication_priority': ['DoubleMuon', 'SingleMuon', 'DoubleEG', 'MuonEG', 'SingleElectron'],
   'deduplication_rule': 'each collision counted once: DoubleMuon contributes all its accepted events, every other '
                         'dataset only events that no higher-priority dataset accepted',
   'source': 'studies/fullrun_20261025/delivery/MANIFEST.md (file:line at commit 75b399e): datasets_records.py:30-40, '
             'run_dataset_on_file.py:247-251, 272, 400-461'},
 'object_selection': {
   'muons': 'pT > 25 GeV, |eta| < 2.4, Muon_looseId, pfRelIso04_all < 0.15',
   'electrons': 'pT > 25 GeV, |eta| < 2.5, cutBased >= 2 (Loose, Fall17 V2)',
   'jets': 'pT > 30 GeV, |eta| < 2.5, tight jet ID (Jet_jetId & 2), removed within dR < 0.4 of a selected lepton',
   'b_jets': 'DeepJet Jet_btagDeepFlavB > 0.2489 (UL2016 postVFP medium WP); b-tagged jets are counted as b, the '
             'others as light jets j',
   'e_mu_overlap': 'electrons within dR < 0.12 of a selected muon removed',
   'final_states': 'categories fix the exact numbers of e, mu, light jets, b-jets; at most 4 objects (e+mu+b > 4 '
                   'rejected; light jets fill free slots); >= 100 events per final state',
   'mass_post_processing': 'same-flavour dilepton masses < 110 GeV removed (Z-peak cut); masses > 10 TeV removed; '
                           'peak removal: entries below the rightmost highest 10 GeV bin removed; tails kept (13 Dec)',
   'object_indices': 'e0, m0, j0, b0 = highest-pT object of that type (written e1, mu1, j1, b1 in the excess list)',
   'source': 'studies/m0m1j0_cms/selection.py:56-77, :214; run_dataset_on_file.py:489; multiplicity.py:56-96; '
             'merge_and_count.py:60-73 (all at commit 75b399e, listed in studies/fullrun_20261025/delivery/MANIFEST.md)'},
 'code_versions': {
   'data_production_25oct2026': {'commit': '75b399e2dfdacc50affd4e2c78bc865b12f000cc',
                                 'branch': 'run/cms-fullrun-20261025', 'repo': 'github.com/MatanBerko/atlas-utilization',
                                 'note': 'all 541 per-file job_metadata.json record this commit (checked 16 Dec)'},
   'tails_rebuild_12dec2026': {'commit': '7ab56e5', 'scripts': 'studies/tails_rebuild_20261212/tails_build_data.py, '
                               'tails_build_mc.py, make_bumpnet_tails.py',
                               'note': 'data rebuilt from the same 541 per-file outputs with the 25 Oct code, tails '
                                       'kept; MC refilled from the 29 Nov build intermediates'},
   'delivery_13dec2026': {'commits': ['f5dc90d', 'aefba40'], 'branch': 'delivery/2026-12-13',
                          'folder': 'CMS_delivary_13_Dec'},
   'mc_build_29nov2026': {'commit': '6de9d3e605900a628bae372bdba4ea3308e9750f',
                          'cross_section_registry': 'studies/cms_mc_weights_v3/cms_mc_normalisation_v6.json at 871b2a5'},
   'realdata_scan_15dec2026': {'commit': '749eb3e', 'script': 'studies/realdata_search_20261215/search_predict_fast.py',
                               'job': 5808427,
                               'network_call_validated_in': 'studies/realdata_zcheck_20261215/predict_real.py (29e4e89)'},
 },
 'mc': {
   'summed_file': 'CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_tailskept2026-12-12_mc_bumpnet_cropped.root',
   'n_samples': 77, 'campaign': 'RunIISummer20UL16 NanoAODv9 (postVFP)',
   'normalisation': 'w = genWeight x L1PreFiringWeight_Nom x sigma_eff[pb] x 1000 x 16.393 / sum(genWeight)',
   'not_included': 'QCD multijet and photon processes (and others listed in the MC README)',
   'samples': mc, 'source': 'CMS_MC_delivery_2026-11-29 README (77-sample table)'},
 'bumpnet': {
   'code': "Ilan's BumpNet code, our unmodified copy BumpNet-main (cluster /storage/agrp/berkom/bumpnet/BumpNet-main)",
   'code_version': 'UNVERIFIED: the copy is not a git checkout, so no commit id exists; identified by md5 below',
   'md5': {'ml_scripts/predict.py': '5334ec766262a30874f4299f5caed591',
           'ml_scripts/dataset.py': '7560538ef2b23604ac815c67573e65fc',
           'ml_scripts/models/Znet3.py': '6dd6563ff2ff88462b277ee8ed291077',
           'utilities/data_loading.py': '801048629f11b29b0df17d27bb7d4274',
           'source': 'studies/realdata_search_20261215/results/bumpnet_md5_job5808427.txt'},
   'training_run': 'full_20261214', 'network_id': 152430741,
   'training_report': 'studies/bumpnet_full_run_20261214/REPORT.md, EVALUATION.md (commits e751f21, dc44f97, '
                      'branch feature/bumpnet-training-test-20261213)',
   'training_data': 'CMS 2016 MC shapes only (212 training-pool MC shapes + 110 functions); no collision data',
   'checkpoint': 'best_model.ckpt -> checkpoints/epoch=498-val/loss=0.3155.ckpt (epoch 498 of 500)',
   'checkpoint_sha256': '35bf0175a38d78941a5752509a4c75a91067c9ec0a63ab4ceb457cd4c7d1e5b2',
   'training_config': 'studies/bumpnet_full_run_20261214/configs/cms_full_20261214.yaml',
   'training_config_sha256': '8fa1d37872339133c405888989b9cf8b04246ac387fbddf8d5c5ddaf83ee9718',
   'raw_cuts': {'min_num_bins': 25, 'min_total_events': 100, 'min_num_events': 1.0, 'min_first_last_drop': 10},
   'evaluation': 'false alarms 0.12% per histogram at Z > 5 on simulated tests; underestimates peaks wider than '
                 'one bin',
   'checksum_source': 'studies/realdata_search_20261215/results/input_sha256_job5808427.txt'},
}
json.dump(meta, open(OUT, 'w'), indent=1, ensure_ascii=False)
print('records', len(records), 'mc samples', len(mc))
