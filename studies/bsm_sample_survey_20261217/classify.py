#!/usr/bin/env python3
"""Classify the CMS 2016 NANOAODSIM catalogue records into new-physics model families and grade each family as a
candidate for a BumpNet injection test (like the LQ -> b mu test).

Inputs
  CATALOGUE  nanoaodsim_all_slim.jsonl from fetch_catalogue.py (catalogue metadata only)
  HISTS      hist286.json: name, object combination, category and window of the 286 histograms BumpNet scanned
             on 15 Dec (from search_predictions.npz, job 5808427); scan_from = end of the excluded first 20%
  CARDS      folder from fetch_cards.py (generator cards of representative records), optional
Outputs (OUTDIR)
  bsm_samples.csv        one row per BSM record (every record id kept)
  bsm_families.csv       one row per model family: grade, reasons, mass points in our scanned windows, cost
  scope_counts.json      how many records were scanned and why records were left out
"""
import collections
import csv
import json
import re
import sys

# ----------------------------------------------------------------------------------------------------------------
# Which records are "new physics" (BSM). Primary categories that are BSM by definition, plus BSM-named samples
# filed under other categories (checked by hand in the survey).
BSM_PRIMARY = {'Exotica', 'Supersymmetry', 'Beyond 2 Generations'}
EXTRA_BSM = re.compile(r'^(DYToHppHmm|GluGluHToZZTo2L2Q_M|VBF_HToZZTo2L2Q_M|GluGluHToZZTo4L_M|GluGluHToWWTo2L2Nu_M|'
                       r'GluGluHToWWToLNuQQ_M|HZJ_HToWW|GluGluHToGG_M|GluGluHToEE_M|EtaTTo2L2Nu|SuuToChiChi)')
SM_IN_MISC = re.compile(r'^(WWWjj)')
SM_HIGGS_MASS = re.compile(r'_M-?12[0-9](_|$)')     # 120-129 GeV: the SM Higgs and its neighbours, not BSM

# ----------------------------------------------------------------------------------------------------------------
# Reason codes for POOR and their plain-language text.
WHY = {
    'nu': 'decay includes neutrinos (invisible), so there is no sharp mass peak in our visible-object masses',
    'tau': 'decays to tau leptons, which we do not histogram (and they hide neutrinos)',
    'photon': 'decays to photons, which we do not histogram',
    'nolep': 'no electron or muon in the decay: every one of our 286 histograms needs at least one e or mu',
    'llp': 'long-lived or stable particle (displaced vertices, stable charged tracks): our selection is for prompt objects',
    'light': 'the new particle is lighter than the start of our scanned windows (~150-380 GeV for lepton pairs)',
    'top': 'decays through top quarks (neutrinos, many objects), so no clean peak in our masses',
    'dm': 'dark matter / invisible particles: the signature is missing energy, not a peak',
    'nonres': 'non-resonant (contact interaction or continuum): no peak to find',
    'many': 'too many objects for our at-most-4-object categories, or a multi-step decay with no single clean mass',
    'fourlep': 'peak needs four leptons together; our categories stop at three leptons',
    'merged': 'peak needs a merged (boosted) heavy boson inside one jet; our jets are standard narrow jets',
    'heavy': 'all or most mass points lie above our scanned windows (they end where the data run out, ~1-4 TeV)',
}

# ----------------------------------------------------------------------------------------------------------------
# Families: (key, regex on the dataset short name, info). Order matters: first match wins.
# targets: (object combination, category 'NeNmNjNb', which mass) = where the peak lands in OUR histograms.
# Statements are from the dataset name and standard physics knowledge unless the card was read (see the report).
def T(*xs):
    return [tuple(x.split(':')) if ':' in x else (x.split('@')[0], x.split('@')[1], 'M') for x in xs]


FAM = [
    # ---------------- leptoquarks
    ('LQ_BMu_pair', r'^LQToBMu_M-\d+_pair', dict(
        evidence="card read: 42411 (M500): pp > LQ LQ*, LQ -> mu b only, width 0.895 GeV",
        family='Leptoquark -> b + mu, pair production (our reference test)', group='Leptoquarks',
        decay='LQ -> b mu (both), fully visible', peak='m(mu, b): mu+b pairs (m0b0, m0b1, m1b0)',
        targets=T('m0b0@0e2m0j2b', 'm0b1@0e2m0j2b', 'm1b0@0e2m0j2b', 'm0b0@0e2m0j1b', 'm0b0@0e1m0j2b'),
        production='strong (QCD pair production)', width='narrow', grade='GOOD',
        why='Already used: found at 500 and 700 GeV, not at >= 1 TeV (15-16 Dec).')),
    ('LQ_BEle_pair', r'^LQToBEle_M-\d+_pair', dict(
        evidence="card read: 42267 (M500), 42149 (M1000): LQ -> e b only, width 0.895 GeV at 500 GeV",
        family='Leptoquark -> b + e, pair production', group='Leptoquarks',
        decay='LQ -> b e (both), fully visible', peak='m(e, b): e+b pairs (e0b0, e0b1, e1b0)',
        targets=T('e0b0@2e0m0j2b', 'e0b1@2e0m0j2b', 'e1b0@2e0m0j2b', 'e0b0@2e0m0j1b', 'e0b0@1e0m0j2b'),
        production='strong (QCD pair production)', width='narrow', grade='GOOD',
        why='The electron twin of the leptoquark test: same production, same sharp peak, in e+b histograms.')),
    ('LQ_DEle_pair', r'^LQToDEle_M-\d+_pair', dict(
        evidence="card read: 42639 (M500), 42439 (M1000): LQ -> e d only, width 0.895 / 1.79 GeV",
        family='Leptoquark -> d-quark + e, pair production', group='Leptoquarks',
        decay='LQ -> d e (both), fully visible (d-quark = light jet)', peak='m(e, jet): e0j0, e0j1, e1j0, e1j1',
        targets=T('e0j0@2e0m2j0b', 'e0j1@2e0m2j0b', 'e1j0@2e0m2j0b', 'e1j1@2e0m2j0b', 'e0j0@2e0m1j0b', 'e0j0@1e0m2j0b'),
        production='strong (QCD pair production)', width='narrow', grade='GOOD',
        why='Like the leptoquark test but with an electron and a light jet; peak in e+jet histograms.')),
    ('LQ_SMu_pair', r'^LQToSMu_M-\d+_pair', dict(
        evidence="card read: 42879 (M500), 42679 (M1000): LQ -> mu s only, width 0.716 GeV at 500 GeV",
        family='Leptoquark -> s-quark + mu, pair production', group='Leptoquarks',
        decay='LQ -> s mu (both), fully visible (s-quark = light jet)', peak='m(mu, jet): m0j0, m0j1, m1j0, m1j1',
        targets=T('m0j0@0e2m2j0b', 'm0j1@0e2m2j0b', 'm1j0@0e2m2j0b', 'm1j1@0e2m2j0b', 'm0j0@0e2m1j0b', 'm0j0@0e1m2j0b'),
        production='strong (QCD pair production)', width='narrow', grade='GOOD',
        why='Like the leptoquark test but with a light jet instead of the b-jet; peak in mu+jet histograms.')),
    ('LQ_single', r'^LQTo(BMu|BEle|DEle|SMu)_M-\d+_single', dict(
        evidence="card read: 42275, 42419, 42643 (M500): pp > LQ + lepton, LQ -> lepton quark, width 9.95 GeV",
        family='Leptoquark (b mu, b e, d e, s mu), single production', group='Leptoquarks',
        decay='LQ -> lepton + quark, plus one extra lepton from production', peak='m(lepton, quark) in 2-lepton + 1-jet histograms',
        targets=T('m0b0@0e2m0j1b', 'm1b0@0e2m0j1b', 'e0b0@2e0m0j1b', 'e1b0@2e0m0j1b', 'm0j0@0e2m1j0b', 'm1j0@0e2m1j0b',
                  'e0j0@2e0m1j0b', 'e1j0@2e0m1j0b'),
        production='single production through the leptoquark coupling (rate set by the coupling)', width='narrow',
        grade='POSSIBLE', why='Same sharp peak, but fewer events than pair production (depends on the coupling), and the '
                              'extra lepton can be picked instead of the right one.')),
    # ---------------- doubly charged Higgs
    ('Hpp', r'^(HPlusPlusHMinusMinusHTo\dL|DYToHppHmmTo4L)', dict(
        evidence="card read: 35709/35711 (DYToHppHmmTo4L M500/700): H_L++ pairs, decays to ee and mumu only; 40687/40691 (HTo2L): all six lepton couplings 0.1, taus included",
        family='Doubly charged Higgs pair (H++ H--) -> same-sign lepton pairs', group='Extended Higgs',
        decay='H++ -> l+ l+ (fully visible, four leptons in total)', peak='m(l, l) of a same-sign pair',
        targets=T('e0e1@3e0m0j0b', 'm0m1@0e3m0j0b', 'e0m0@2e1m0j0b', 'e0m0@1e2m0j0b'),
        production='electroweak (Drell-Yan pair production)', width='narrow', grade='POSSIBLE',
        why='Sharp, fully visible lepton-pair peak (the Drell-Yan samples decay only to ee and mumu), but four leptons: our '
            'histograms keep at most three and pair the two leading leptons (often the wrong pair); electroweak rate.')),
    # ---------------- heavy neutral scalars
    ('MSSM_HA_mumu', r'^MSSMGluGluTo(BB)?[AHh]ToMuMu', dict(
        evidence="card read: 43165 (A, MA500, tanb10): A -> mu mu only; 43485 (bbA): width 3.78 GeV at 500 GeV",
        family='MSSM heavy Higgs A/H -> mu mu (gluon fusion or with b quarks)', group='Extended Higgs',
        decay='A/H -> mu mu, fully visible', peak='m(mu0, mu1)',
        targets=T('m0m1@0e2m0j0b', 'm0m1@0e2m0j1b', 'm0m1@0e2m1j0b', 'm0m1@0e2m0j2b'),
        production='gluon fusion / b-quark associated (electroweak-strength couplings)', width='3.8 GeV at 500 GeV for tan(beta)=10 (card); grows with tan(beta)',
        grade='POSSIBLE', why='Clean mu+mu peak in our cleanest histogram, but a small production rate and the width grows '
                              'with tan(beta); mass points from 130 GeV to 1.2 TeV.')),
    ('H_ZA_llbb', r'^(GluGluTo)?(HToZA|AToZH)To2L2B', dict(
        evidence="card read: 39140, 38938, 41411, 32137, 37924: Z -> l l, A (or H) -> b b; heavy width 37.9 GeV (MH500, tanb1.5), 290 GeV (MH1000, tanb20)",
        family='Heavy Higgs H -> Z A (or A -> Z H) -> l l b b', group='Extended Higgs',
        decay='H -> Z A, Z -> l l, A -> b b: fully visible, two peaks', peak='m(l,l,b,b) = heavy mass; m(b,b) = light mass',
        targets=T('m0m1b0b1:0e2m0j2b:M', 'e0e1b0b1:2e0m0j2b:M', 'b0b1:0e2m0j2b:M2', 'b0b1:2e0m0j2b:M2'),
        production='gluon fusion or b-quark associated (in the name: GluGluTo / tb)', width='narrow (UNVERIFIED)',
        grade='POSSIBLE', why='Fully visible with two peaks (llbb and bb), but electroweak-size rate and most of the grid '
                              'has light A (30-100 GeV), below our b+b windows.')),
    ('HeavyH_ZZ_2l2q', r'^(GluGluHToZZTo2L2Q_M|VBF_HToZZTo2L2Q_M)', dict(
        evidence="card read: 37700/68819 (M500): width 68 GeV; 37676/68797 (M1000): width 647 GeV",
        family='Heavy SM-like Higgs -> Z Z -> l l q q (filed under Higgs / Standard Model)', group='Extended Higgs',
        decay='H -> Z Z, one Z -> l l, one Z -> q q: fully visible', peak='m(l,l,j,j) (m0m1j0j1, e0e1j0j1)',
        targets=T('m0m1j0j1@0e2m2j0b', 'e0e1j0j1@2e0m2j0b', 'm0m1j0@0e2m1j0b', 'e0e1j0@2e0m1j0b'),
        production='gluon fusion or vector-boson fusion', width='wide: 68 GeV at 500 GeV, 647 GeV at 1 TeV (card)',
        grade='POOR', poor=['heavy'],
        note='Fully visible, but our l+l+j+j histograms are scanned only from ~900 GeV, where these SM-like heavy Higgs '
             'samples are hundreds of GeV wide; the narrower low-mass points (200-500 GeV) fall in the excluded first 20%. '
             'The l+l+j targets (one merged Z jet) are listed for completeness.')),
    ('HeavyH_ZZ_4l', r'^GluGluHToZZTo4L_M', dict(
        family='Heavy SM-like Higgs -> Z Z -> 4 leptons', group='Extended Higgs', decay='H -> ZZ -> 4 l',
        peak='m(4 leptons)', targets=[], production='gluon fusion', width='wide at high mass', grade='POOR', poor=['fourlep'])),
    ('HToAATo4L', r'^HToAATo4L', dict(
        evidence="card read: 41351 (H2000 A100): a -> e e or mu mu, 50/50",
        family='H -> a a -> 4 leptons', group='Extended Higgs', decay='H -> a a, a -> l l', peak='m(l,l) = a, m(4l) = H',
        targets=[], production='gluon fusion', width='narrow', grade='POOR', poor=['fourlep', 'light'],
        note='Most a masses are 1-50 GeV (below our windows); the 4-lepton mass needs a 4-lepton histogram.')),
    ('Higgs125_AC', r'^(GluGluToHiggs0|Higgs0|HiggsDec0|JJHiggs0|GluGluToZHiggs0|VBFHiggs0|VBFHiggsDec0|VBFToHiggs0|'
                    r'WHiggs0|WHiggsDec0|ZHiggs0|ZHiggsDec0|ttHiggs0|ttHiggs_|gammaHiggs0|gammaHiggsDec0|tWH_|tWHiggs_|tqHiggs_)', dict(
        family='Anomalous couplings of the 125 GeV Higgs (ggH, VBF, WH, ZH, ttH, tH; H -> ZZ, WW, photons)', group='Extended Higgs',
        decay='H(125) -> Z Z -> 4 l or photons', peak='', targets=[], production='gluon fusion, VBF, ZH', width='SM',
        grade='POOR', poor=['light', 'fourlep', 'photon'])),
    ('ggX_YY_4mu', r'^ggXToYY_YToMuMu', dict(
        family='X -> Y Y -> 4 muons (Y around 19-20 GeV)', group='Extended Higgs', decay='Y -> mu mu', peak='m(mu, mu) = Y',
        targets=[], production='gluon fusion', width='narrow', grade='POOR', poor=['light', 'fourlep'])),
    ('LFV_H_emu', r'^(GluGlu|VBF)_LFV_HToEMu', dict(
        family='Lepton-flavour-violating H -> e mu (110-160 GeV)', group='Extended Higgs', decay='H -> e mu, fully visible',
        peak='m(e0, mu0)', targets=T('e0m0@1e1m0j0b', 'e0m0@1e1m1j0b', 'e0m0@1e1m0j1b'),
        production='gluon fusion / VBF', width='narrow', grade='POOR', poor=['light'],
        note='Fully visible and narrow, but 110-160 GeV is below the scanned part of our e+mu windows (from 230 GeV).')),
    # ---------------- heavy neutrinos, excited leptons
    ('HN_DY_dilepton', r'^DYTypeIHeavyN-(SF|DF)mix_Dilepton', dict(
        evidence="card read: 35803 (DF MN500): pp > l N, N -> W l, W -> j j",
        family='Heavy Majorana neutrino N (Drell-Yan) -> l W -> l q q', group='Heavy neutrinos',
        decay='W* -> l N, N -> l W, W -> q q: l l q q, fully visible', peak='m(l, j, j) = N mass (one of the two leptons)',
        targets=T('m0j0j1@0e2m2j0b', 'm1j0j1@0e2m2j0b', 'e0j0j1@2e0m2j0b', 'e1j0j1@2e0m2j0b', 'm0j0j1@1e1m2j0b', 'e0j0j1@1e1m2j0b'),
        production='electroweak (Drell-Yan, scaled by the mixing |V|^2)', width='narrow', grade='POSSIBLE',
        why='Fully visible l+q+q peak, but electroweak rate set by a small mixing, and the right lepton must be picked.')),
    ('HN_VBF', r'^VBFTypeIHeavyN', dict(
        family='Heavy Majorana neutrino N (vector-boson fusion)', group='Heavy neutrinos', decay='l N + 2 forward jets, N -> l q q',
        peak='m(l, j, j)', targets=[], production='electroweak (VBF)', width='narrow', grade='POOR', poor=['many'],
        note='Six objects (2 leptons + 4 jets): our at-most-4-object categories keep the two leading jets, often the forward ones.')),
    ('Lstar_qq', r'^(Mustar|Estar)To(MuQQ|EQQ|MuZToMuQQ|EZToEQQ)', dict(
        evidence="card read: 35867 (e* -> e q q, CI, Lambda 10 TeV), 35899 (e* -> e Z, Z -> q q), 44213 (mu* -> mu q q); produced as q qbar -> l l*",
        family='Excited muon / electron -> l q q (contact interaction, Lambda = 10 TeV)', group='Excited fermions',
        decay='l* -> l Z(-> q q) or l* -> l q q: fully visible; produced with a second lepton',
        peak='m(l, j, j) = l* mass', targets=T('m0j0j1@0e2m2j0b', 'm1j0j1@0e2m2j0b', 'e0j0j1@2e0m2j0b', 'e1j0j1@2e0m2j0b'),
        production='contact interaction with scale Lambda = 10 TeV (in the name)', width='narrow (UNVERIFIED)', grade='POSSIBLE',
        why='Fully visible l+q+q peak, but produced through a 10 TeV contact interaction (small rate), and at high '
            'mass the Z -> q q jets merge.')),
    ('VV_lep_had', r'^(Wprime_(ggF|VBF)_WZ_WhadZlep|BulkGraviton_(ggF|VBF)_ZZ_ZlepZhad|Radion_(ggF|VBF)_ZZ_ZlepZhad|ZprimeToZHToZlepHinc)', dict(
        evidence="card read: 33625 (graviton ggF M1000: Z Z -> l l q q, width 0.001 GeV), 63328 (radion VBF M1000)",
        family="Heavy resonance -> Z(-> l l) + hadronic W/Z/H (W', bulk graviton, radion, Z' -> ZH)", group='Heavy bosons',
        decay='X -> Z V, Z -> l l, V -> q q (one merged jet at high mass)', peak='m(l, l, jet) (m0m1j0, e0e1j0)',
        targets=T('m0m1j0@0e2m1j0b', 'e0e1j0@2e0m1j0b', 'm0m1b0@0e2m0j1b', 'e0e1b0@2e0m0j1b'),
        production="electroweak (W', Z') or gluon / vector-boson fusion (graviton, radion)", width='narrow (in the name)',
        grade='POSSIBLE', why='Z -> l l is clean, but the hadronic boson must sit inside one narrow jet (partly lost), '
                              'and most mass points (1-8 TeV) are above our windows; only 600-2000 GeV fit.')),
    ('BprimeBprime', r'^BprimeBprime_M', dict(
        evidence="card read: 33395 (M400), 33357 (M1000): pair production, B' -> t W / b Z / b H, 1/3 each",
        family="Vector-like B' quark pair", group='Vector-like quarks', decay="B' -> b Z / b H / t W (decay mix from the card)",
        peak="m(l, l, b) if B' -> b Z(-> l l)", targets=T('m0m1b0@0e2m0j1b', 'e0e1b0@2e0m0j1b', 'm0m1b0@0e2m0j2b', 'e0e1b0@2e0m0j2b'),
        production='strong (QCD pair production)', width='narrow', grade='POSSIBLE',
        why="Strong production, but only B' -> b Z (1/3) with Z -> e e / mu mu (~7%) gives the clean l+l+b peak (~2% of "
            "B' decays); the rest have tops or Higgs bosons.")),
    ('RPV_stop_short', r'^DisplacedSUSY_stopTo(LBottom|LD)_M_\d+_(0p1|0p3|1)mm', dict(
        family='R-parity-violating stop -> lepton + b (or d) quark, short decay length (0.1-1 mm)', group='Supersymmetry (RPV)',
        decay='stop -> b e / b mu / b tau (1/3 each; d instead of b in the LD samples), decay length 0.1-1 mm',
        peak='m(l, b) or m(l, j), like a leptoquark',
        targets=T('m0b0@0e2m0j2b', 'e0b0@2e0m0j2b', 'e0b0@1e1m0j2b', 'm0b0@1e1m0j2b', 'm0j0@0e2m2j0b', 'e0j0@2e0m2j0b', 'e0j0@1e1m2j0b', 'm0j0@1e1m2j0b'),
        production='strong (QCD pair production)', width='narrow (width set by the decay length)', grade='POSSIBLE',
        why='Physically a leptoquark-like b+lepton peak with strong production, but one third of decays go to taus and the '
            'flavours mix (e+mu events split into e-mu categories); at 0.1-1 mm the small displacement should matter little '
            'for our electrons and muons (UNVERIFIED).',
        evidence='card read: 34205 (stopToLBottom M600 0.1 mm), 34305 (stopToLD M600 0.1 mm)')),
    ('RPV_stop_long', r'^DisplacedSUSY_stopTo(LBottom|LD)', dict(
        family='R-parity-violating stop -> lepton + quark, long decay length (3-1000 mm)', group='Supersymmetry (RPV)',
        decay='as above, but displaced by centimetres or more', peak='', targets=[], production='strong', width='',
        grade='POOR', poor=['llp'])),
    # ---------------- POOR groups
    ('LQ_other', r'^LQTo', dict(family='Leptoquark, other', group='Leptoquarks', decay='', peak='', targets=[],
                                production='', width='', grade='POOR', poor=['tau'])),
    ('HN_other', r'(HeavyN|HeavyNeutrino)', dict(
        family='Heavy neutrinos with neutrinos or taus in the decay (trilepton, W->lN->l nu jj, ttbar, W_R -> tau N)',
        group='Heavy neutrinos', decay='N -> l W / nu Z / nu H with invisible neutrinos or taus', peak='', targets=[],
        production='electroweak', width='narrow', grade='POOR', poor=['nu'])),
    ('WR_tau', r'^WRtoTauN', dict(family='W_R -> tau N -> tau tau jets', group='Heavy gauge bosons', decay='taus', peak='',
                                  targets=[], production='electroweak', width='', grade='POOR', poor=['tau'])),
    ('Lstar_nu_tau', r'^(MustarToNuW|EstarToNuW|Taustar)', dict(
        family='Excited leptons with neutrino or tau+photon decays', group='Excited fermions', decay='l* -> nu W or tau gamma',
        peak='', targets=[], production='contact interaction', width='', grade='POOR', poor=['nu', 'photon'])),
    ('Qstar', r'^(QstarToQW|BstarToTW|TstarTstar)', dict(
        family="Excited quarks (q* -> q W, b* -> t W, t* t*)", group='Excited fermions', decay='q W / t W / t gamma / t g',
        peak='', targets=[], production='strong', width='', grade='POOR', poor=['top', 'nolep', 'photon'])),
    ('VLL', r'^VLL', dict(
        evidence="card read: 69415 (VLLD_ele M800): L -> boson + electron (W/Z/H mixed)",family='Vector-like leptons (doublet / singlet)', group='Vector-like leptons',
                          decay='L -> Z l / W nu / H l (mixed)', peak='', targets=[], production='electroweak (Drell-Yan)',
                          width='narrow', grade='POOR', poor=['nu', 'many'],
                          note='Mixed decays, most with neutrinos or several bosons; tau versions also present.')),
    ('VLQ_other', r'^(Tprime|BprimeBToHB|BprimeBtoTW|WpToBpT|ZpToTpTp|PairVLQ_|tH_tH_x)', dict(
        family="Vector-like T'/B' single production and T'/B' in W'/Z' decays", group='Vector-like quarks',
        decay="T' -> t H, B' -> t W / b H(gamma gamma), via top quarks", peak='', targets=[], production='electroweak (single)',
        width='', grade='POOR', poor=['top', 'photon'])),
    ('Wprime_lep', r'^(WprimeToWZToWlepZlep|WprimeTotb)', dict(
        family="W' -> W Z (all leptonic) or t b (leptonic)", group='Heavy gauge bosons', decay='with a W -> l nu', peak='',
        targets=[], production='electroweak', width='narrow', grade='POOR', poor=['nu'])),
    ('Zprime_B3L2_mumu', r'^ZPrimeToMuMuSB_Allanach', dict(
        evidence="card read: 75112 (M1000): g g / b / s initiated Z' + b or s jet, Z' -> mu mu only",
        family="Z' -> mu mu in the B3-L2 model (Allanach), produced with b or s quarks; one mass point (1 TeV)",
        group='Heavy gauge bosons', decay="Z' -> mu mu, fully visible", peak='m(mu0, mu1)',
        targets=T('m0m1@0e2m0j0b', 'm0m1@0e2m0j1b', 'm0m1@0e2m1j0b'),
        production="electroweak-size, through Z' couplings to b and s quarks", width='not in the cards (UNVERIFIED)',
        grade='POSSIBLE', why="Clean mu+mu peak at 1 TeV inside our cleanest mu+mu window, but only one mass point, small "
                              "production rate, and 1 TeV is where the LQ test started to lose sensitivity.")),
    ('Zprime_low', r'^ZpToMuMu_M', dict(
        family="Light Z' -> mu mu (1-90 GeV)", group='Heavy gauge bosons', decay="Z' -> mu mu, fully visible", peak='m(mu, mu)',
        targets=T('m0m1@0e2m0j0b'), production='electroweak', width='narrow', grade='POOR', poor=['light'],
        note='Clean and visible, but 1-90 GeV, far below our mu+mu windows (from ~380 GeV, and masses < 110 GeV are cut).')),
    ('Zprime_other', r'^(ZPrimeToTT|ZprimeToTT|ZprimeDMToTTbar|ZprimeToBB|VectorZPrime|btWprimeToBottomTop|RSGluonToTT|ZprimeToTTJets|BFF_Zprime|ZprimeToHGamma|ZprimeToZHToZinv|ZprimeTo2ChiTo2L|ZPrime2DarkPhoton|DM_MonoZPrime)', dict(
        family="Z'/W'/KK gluon to tops, b-quark or quark pairs (no lepton), taus, photons, invisible or dark particles", group='Heavy gauge bosons', decay='', peak='',
        targets=[], production='', width='', grade='POOR', poor=['top', 'nolep', 'tau', 'photon', 'dm'])),
    ('VV_had_or_HH', r'^(BulkGravToWWToWhad|BulkGravToZZToZhad|GkkTogRadion|RSGravitonToGluonGluon|GluGluToBulkGraviton|'
                     r'GluGluToRadion|VBFToBulkGraviton|VBFToRadion|RadionTohh|WkkToWRadion|YtoHH|XToYYprime|XtoAAto)', dict(
        family='Gravitons / radions / generic X to hadronic boson pairs, Higgs pairs, photons or gluons', group='Heavy bosons',
        decay='WW/ZZ hadronic, HH -> bb + tau/photon/W/Z, gg, 4 quarks, photons', peak='', targets=[], production='',
        width='', grade='POOR', poor=['nolep', 'tau', 'photon', 'many'])),
    ('ExtHiggs_other', r'^(AToZHToLLTTbar|BBAToZh|GluGluToAToZh|ChargedHiggs|CGToBHpm|HPlusAndH|HPlusCharm|HPlusBottom|'
                       r'HscalarToTT|HpseudoToTT|GluGluToHToAA|HToAATo2Mu2B|SUSY_|SUSYVH|SUSYttH|SUSYGluGluToBBHToBB|'
                       r'GGHToBB|IDM_|HAHM|HHHTo|GluGluHHTo|GluGluToHHTo|AToTauTau_ALP|GluGlu_LFV_HTo(ETau|MuTau)|'
                       r'VBF_LFV_HTo(ETau|MuTau)|GluGluSpin0ToZGamma|HZaTo|HToZandDarkPhoton|HTo2DarkPhoton|HToFourDarkPhoton|'
                       r'SUSYTo2DarkPhoton|NMSSM_|BGToTHpm|TAToTTQ|TS\dToTTQ|TTToH(plus|minus)|WHToAA|ZHToAA|'
                       r'bbHToZaToLLChiChi|ZstarToPhiA|SUSYGluGluHToAA|SUSYGluGluToHToAA|SUSYVBFHToAA|SUSYVBFToHToAA)', dict(
        family='Other extended-Higgs models (charged Higgs, H/A -> tops, taus, photons, light a -> bb/tautau, NMSSM X -> YH, '
               'inert doublet, dark photons, triple-Higgs)', group='Extended Higgs',
        decay='tops, taus, photons, b-quarks without leptons, invisible, or light (< 60 GeV) intermediate states', peak='',
        targets=[], production='', width='', grade='POOR', poor=['top', 'tau', 'photon', 'nolep', 'light', 'nu'])),
    ('HeavyH_WW_gg', r'^(GluGluHToWWTo2L2Nu_M|GluGluHToWWToLNuQQ_M|HZJ_HToWW|GluGluHToGG_M|GluGluHToEE_M)', dict(
        family='Heavy SM-like Higgs -> W W or photons; H -> e e near 125 GeV', group='Extended Higgs', decay='', peak='',
        targets=[], production='', width='', grade='POOR', poor=['nu', 'photon', 'light'])),
    ('LLP', r'(LongLived|HToSSTo|HSCP|splitSUSY|gluinoGMSB|StopStopbarTo|GluinoGluinoToNeutralino|Displaced|SingletTripletHDM|'
            r'ZDfD|ZDsD|ZDfDsD|SUEP|ggH_HToSSTo)', dict(
        family='Long-lived / stable particles and hidden valleys (displaced decays, HSCP, SUEP)', group='Long-lived',
        decay='', peak='', targets=[], production='', width='', grade='POOR', poor=['llp'])),
    ('SUSY_prompt_other', r'^SMS-', dict(family='SUSY simplified models (charginos/neutralinos)', group='Supersymmetry',
                                         decay='to the lightest neutralino (invisible)', peak='', targets=[], production='electroweak',
                                         width='', grade='POOR', poor=['dm'])),
    ('DM', r'^(ADDmonoPhoton|DM_|MonoPhoton|TPhiTo2Chi|ALP_|GGToGG|ttPhi|ZPhi|WPhi)', dict(
        family='Dark matter / mono-X / ALPs and light scalars with tops or bosons', group='Dark matter',
        decay='invisible particles or photons', peak='', targets=[], production='', width='', grade='POOR', poor=['dm', 'photon'])),
    ('CI', r'^(bbll_|bsll_|ST_t-channel_.*anomwtb|SMEFTfr_|ST_LFV_|TT_LFV_|VBS_SSWW_c|LFV_ZToLL)', dict(
        family='Contact interactions and effective couplings (b b -> l l, b s -> l l, anomalous W t b, lepton-flavour-'
               'violating top couplings, same-sign WW EFT, Z -> e mu)', group='Contact interactions',
                                   decay='', peak='', targets=[], production='', width='', grade='POOR', poor=['nonres'])),
    ('Misc_jets', r'^(SuuToChiChi|EtaTTo|HbToPsiX|QGToDYQTo|QGToWQToLNu|RChiWZ|RPV_2t6j|StealthS)', dict(
        family='Other exotica (Suu -> jets, toponium-like eta_t, b-hadron decays, RPV chargino/neutralino and stop to many '
               'jets, stealth SUSY, generic q g -> DY+q / W+q)',
                                                     group='Miscellaneous', decay='', peak='', targets=[], production='',
                                                     width='', grade='POOR', poor=['nolep', 'nu', 'many', 'top'])),
]
FAM = [(k, re.compile(rx), info) for k, rx, info in FAM]

# Best-first order of the candidates (the reference LQ -> b mu test first, then the new ones); judgement in REPORT.md.
RANK = ['LQ_BMu_pair', 'LQ_BEle_pair', 'LQ_SMu_pair', 'LQ_DEle_pair', 'RPV_stop_short', 'LQ_single', 'MSSM_HA_mumu',
        'Zprime_B3L2_mumu', 'H_ZA_llbb', 'Hpp', 'HN_DY_dilepton', 'BprimeBprime', 'VV_lep_had', 'Lstar_qq']

MASS_RE = [re.compile(p) for p in (
    r'_M[HA]-(?P<M>\d+(?:p\d+)?)_M[AH]-(?P<M2>\d+(?:p\d+)?)',      # HToZA / AToZH: first = heavy, second = light
    r'_MA-(?P<M>\d+)_',                                              # MSSM
    r'_M_(?P<M>\d+)_',                                               # displaced stops
    r'(?:_M-|_M|_MN|-M)(?P<M>\d+(?:p\d+)?)(?:_|$)',
    r'_M(?P<M>\d+)$',
)]
WIDTH_RE = re.compile(r'(narrow|NWALO|_W-?\d+p?\d*|_w\d+p?\d*|Width\d+)')


def num(s):
    return float(s.replace('p', '.')) if s else None


def parse_mass(name):
    for rx in MASS_RE:
        m = rx.search(name)
        if m:
            d = m.groupdict()
            return num(d.get('M')), num(d.get('M2'))
    return None, None


def cat_key(c):
    ne, nm, nj, nb = re.match(r'(\d)e(\d)m(\d)j(\d)b', c).groups()
    return int(ne), int(nm), int(nj), int(nb)


def main(catalogue, hists, outdir):
    H = {(h['im'], (h['ne'], h['nm'], h['nj'], h['nb'])): h for h in json.load(open(hists))}
    recs = [json.loads(line) for line in open(catalogue)]
    scope = collections.Counter()
    rows, unclassified = [], []
    for r in recs:
        name = r['title'].split('/')[1]
        cat = r.get('categories') or {}
        prim, sec = cat.get('primary'), cat.get('secondary') or []
        campaign = r['title'].split('/')[2].split('-')[0]
        is_bsm = (prim in BSM_PRIMARY or (prim == 'Miscellaneous' and not SM_IN_MISC.search(name)) or
                  (prim == 'Higgs Physics' and 'Beyond Standard Model' in sec) or bool(EXTRA_BSM.search(name)))
        if is_bsm and prim == 'Higgs Physics' and 'Beyond Standard Model' not in sec and SM_HIGGS_MASS.search(name):
            is_bsm = False
        scope[(prim, 'BSM' if is_bsm else 'not BSM')] += 1
        if not is_bsm:
            continue
        fam = next(((k, info) for k, rx, info in FAM if rx.search(name)), None)
        if fam is None:
            unclassified.append(name)
            continue
        k, info = fam
        m1, m2 = parse_mass(name)
        w = WIDTH_RE.search(name)
        dist = r.get('distribution') or {}
        xs = r.get('cross_section')
        rows.append({
            'record_id': r['recid'], 'dataset_name': name, 'family_key': k, 'model_family': info['family'],
            'group': info['group'], 'portal_category': f"{prim} / {', '.join(sec)}" if sec else prim,
            'campaign': {'RunIISummer20UL16NanoAODv9': 'UL16', 'RunIISummer20UL16NanoAODAPVv9': 'UL16APV'}.get(campaign, campaign),
            'mass_gev': m1, 'second_mass_gev': m2, 'width_in_name': w.group(1).strip('_') if w else '',
            'n_events': dist.get('number_events'), 'n_files': dist.get('number_files'),
            'size_gb': round((dist.get('size') or 0) / 1e9, 3),
            'cross_section_on_record': json.dumps(xs) if xs else 'none given',
            'doi': r.get('doi'), 'record_url': f"https://opendata.cern.ch/record/{r['recid']}",
            'generators': ' '.join(r.get('generators') or []), 'grade': info['grade'],
        })
    # window check per record
    for row in rows:
        info = dict((k, i) for k, _, i in FAM)[row['family_key']]
        best, ok = '', False
        for t in info['targets']:
            im, c = t[0], t[1]
            which = t[2] if len(t) > 2 else 'M'
            h = H.get((im, cat_key(c)))
            if h is None:
                raise SystemExit(f'target {im} {c} is not one of the 286 scanned histograms')
            mass = row['mass_gev'] if which == 'M' else row['second_mass_gev']
            if mass is None:
                continue
            inside = h['scan_from'] <= mass <= h['hi'] - 30
            if inside and not ok:
                ok, best = True, f"{im} in {c} (scanned {h['scan_from']:.0f}-{h['hi']:.0f} GeV)"
        row['peak_in_scanned_window'] = ('yes: ' + best) if ok else ('no' if info['targets'] else 'n/a')
    # model_family and group are long and repeat per record: they are in bsm_families.csv (join on family_key)
    keys = [k for k in rows[0].keys() if k not in ('model_family', 'group')]
    with open(f'{outdir}/bsm_samples.csv', 'w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=keys, extrasaction='ignore')
        wr.writeheader()
        for row in sorted(rows, key=lambda x: (x['group'], x['family_key'], x['dataset_name'])):
            wr.writerow(row)
    # families
    order = {'GOOD': 0, 'POSSIBLE': 1, 'POOR': 2}
    rank = {k: i + 1 for i, k in enumerate(RANK)}
    fam_rows = []
    for k, _, info in FAM:
        rs = [x for x in rows if x['family_key'] == k]
        if not rs:
            continue
        ms = sorted({x['mass_gev'] for x in rs if x['mass_gev'] is not None})
        n_in = sum(1 for x in rs if x['peak_in_scanned_window'].startswith('yes'))
        tg = '; '.join(f"{t[0]} in {t[1]} ({H[(t[0], cat_key(t[1]))]['scan_from']:.0f}-{H[(t[0], cat_key(t[1]))]['hi']:.0f})"
                       for t in info['targets'])
        fam_rows.append({
            'rank': rank.get(k, ''), 'grade': info['grade'], 'family_key': k, 'model_family': info['family'], 'group': info['group'],
            'n_records': len(rs), 'campaigns': ' '.join(sorted({x['campaign'] for x in rs})),
            'mass_points_gev': ' '.join(f'{m:g}' for m in ms) if len(ms) <= 40 else f'{len(ms)} values, {ms[0]:g}-{ms[-1]:g}',
            'records_with_peak_in_scanned_window': n_in if info['targets'] else 'n/a',
            'decay': info['decay'], 'peak_mass': info['peak'],
            'our_histograms_scanned_gev': tg,
            'production': info['production'], 'width': info['width'],
            'decay_evidence': info.get('evidence', 'from the dataset name (card not read)'),
            'why': info.get('why') or '; '.join(WHY[c] for c in info.get('poor', [])) + (
                (' ' + info['note']) if info.get('note') else ''),
            'n_files_total': sum(x['n_files'] or 0 for x in rs), 'size_gb_total': round(sum(x['size_gb'] for x in rs), 1),
            'cross_section_on_record': 'none given' if all(x['cross_section_on_record'] == 'none given' for x in rs) else 'some given',
        })
    fam_rows.sort(key=lambda x: (x['rank'] if x['rank'] != '' else 99, order[x['grade']], x['family_key']))
    with open(f'{outdir}/bsm_families.csv', 'w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(fam_rows[0].keys()))
        wr.writeheader()
        wr.writerows(fam_rows)
    json.dump({'n_records_scanned': len(recs), 'n_bsm_records': len(rows), 'n_unclassified': len(unclassified),
               'unclassified_first': sorted(set(unclassified))[:200],
               'campaigns_all_records': collections.Counter(r['title'].split('/')[2].split('-')[0] for r in recs),
               'n_records_with_cross_section_field': sum(1 for r in recs if r.get('cross_section')),
               'by_category_and_scope': {f'{a} | {b}': n for (a, b), n in sorted(scope.items(), key=lambda x: str(x))}},
              open(f'{outdir}/scope_counts.json', 'w'), indent=1)
    print('records', len(recs), 'BSM', len(rows), 'unclassified', len(unclassified))
    for u in sorted(set(re.sub(r'\d+(p\d+)?', '#', x) for x in unclassified))[:80]:
        print('  UNCLASSIFIED', u)
    for x in fam_rows:
        print(x['grade'], x['family_key'], x['n_records'], x['records_with_peak_in_scanned_window'], x['mass_points_gev'][:80])


if __name__ == '__main__':
    main(*sys.argv[1:4])
