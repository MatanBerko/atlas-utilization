#!/usr/bin/env python
"""Write the README, the 77 per-sample READMEs and the MANIFEST of the Nominal-6 MC delivery draft (29 Nov 2026).

Starts from the 14 Nov generators (studies/mc_expansion_20261103/delivery/make_readme.py and
make_per_sample_readmes.py on feature/mc-expansion-20261103; their 14 Nov README is kept in
evidence/build_20261129/ref_14nov/README_20261114.txt) and changes only what changed:
  * 77 samples (registry v6), build date 2026-11-29, the new sample table rows and statuses;
  * 40062 corrected (old value stated);
  * the full DOCUMENTED_EXCEPTIONS.md content replaces the 14 Nov "EXCEPTIONS" block (E1-E3 are part of it);
  * the new check results, side by side with 14 Nov;
  * a line that this MC delivery supersedes the 14 Nov one and is used with the SAME 25 Oct data delivery.
Selection, triggers, weights and post-processing text are the 14 Nov text (same code, pin 6de9d3e).

Inputs: registry v6, sources/v7 (14 Nov) and v10 (hand check) decision records, evidence/build_20261129/*.json.
Output: studies/nominal6_additions_20261127/delivery_20261129/ (README, MANIFEST.md, per_sample/*.README.txt).

    conda run -n hep python studies/nominal6_additions_20261127/build_20261129/make_delivery_docs_20261129.py
"""
from __future__ import annotations

import json
import re
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
N6 = HERE.parent
REPO = N6.parents[1]
EV = N6 / "evidence" / "build_20261129"
REF = EV / "ref_14nov"
OUT = N6 / "delivery_20261129"
REG = json.loads((REPO / "studies/cms_mc_weights_v3/cms_mc_normalisation_v6.json").read_text())
V5 = json.loads((REPO / "studies/cms_mc_weights_v3/cms_mc_normalisation_v5.json").read_text())
V7 = json.loads((REPO / "studies/cms_mc_weights_v3/sources/v7_decisions_2026-11-14.json").read_text())
V10 = json.loads((REPO / "studies/cms_mc_weights_v3/sources/v10_hand_check_2026-11-28.json").read_text())
PIN = "6de9d3e605900a628bae372bdba4ea3308e9750f"
DATE = "2026-11-29"
FNAME = "CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_mc.root"
OLD_FNAME = "CMS_Run2016GH_MC-summedSM-71samples_16p393invfb_build2026-11-14_mc.root"
DATA = "CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_data_bumpnet_*.root"
NEW6 = ["75561", "72648", "71636", "71640", "74314", "72720"]
RULE_RECS = ["67801", "69715", "67841", "64759", "72648"]
DELIVERED_25OCT = {"35631", "35669", "37728", "64839", "64895", "67801", "67993", "68073", "68187", "68847",
                   "72676", "72752", "75589"}

# the 14 Nov text blocks (same code at the pin), verbatim from make_readme.py
SELECTION = """OBJECT SELECTION (identical for data and MC; unchanged since the 25 Oct delivery)
  Muons:     pT > 25 GeV, |eta| < 2.4, CMS Loose ID (Muon_looseId),
             isolation pfRelIso04_all < 0.15
  Electrons: pT > 25 GeV, |eta| < 2.5, cut-based ID >= 2 (Loose or tighter,
             Fall17 V2: 0 fail, 1 veto, 2 loose, 3 medium, 4 tight)
  Jets:      pT > 30 GeV, |eta| < 2.5, tight jet ID, removed within dR < 0.4
             of a selected lepton
  b-jets:    DeepJet Jet_btagDeepFlavB > 0.2489 (UL2016 postVFP medium WP)
  e-mu overlap removal: every selected electron within dR < 0.12 of a
             selected muon is removed, before trigger matching and before the
             final state is decided."""

TRIGGERS = """TRIGGERS AND OFFLINE THRESHOLDS (trigger-object match dR < 0.1)
  DoubleMuon     HLT_Mu17_TrkIsoVVL_Mu8_TrkIsoVVL_DZ OR ..._TkMu8_..._DZ;
                 >= 2 matched muons, leading > 17 GeV
  SingleMuon     HLT_IsoMu24 (matching); >= 1 matched muon > 24 GeV
  DoubleEG       HLT_Ele23_Ele12_CaloIdL_TrackIdL_IsoVL_DZ; 2 matched
                 electrons, BOTH offline > 30 GeV
  MuonEG         HLT_Mu23_TrkIsoVVL_Ele12_..._DZ OR HLT_Mu8_TrkIsoVVL_Ele23_..._DZ;
                 >= 1 selected muon, electron leg 12 / 23 GeV by path
  SingleElectron HLT_Ele27_WPTight_Gsf; matched electron, online >= 27,
                 offline > 32 GeV
  MC: no de-duplication; an MC event is kept if ANY of the five dataset
  acceptances above holds (the same functions as the data; the data use the
  priority DoubleMuon > SingleMuon > DoubleEG > MuonEG > SingleElectron)."""

BUILD = """FINAL STATES AND POST-PROCESSING (as the 25 Oct and 14 Nov deliveries)
  * Multiplicity rule of upstream #40 (5fbf1ef): at most 4 objects per final
    state; light jets fill the free slots; masses use the kept leading jets.
    (So there is no 3-lepton + 2-jet or 4-lepton + jets final state.)
  * >= 100 raw MC events per final state, applied once over all samples.
  * Same-flavour dilepton masses below 110 GeV are removed (Z-peak cut);
    masses above 10,000 GeV are removed.
  * Peak removal: entries below the rightmost highest peak are removed and the
    outlier tail is split off at the first empty bin (upstream
    post-processing). MC: on the WEIGHTED distribution of ALL samples combined
    (--peak-on weighted --peak-scope combined), so the cut masses depend on the
    set of samples (see START MASSES).
  * Fixed binning: 0-10,000 GeV in 10 GeV bins (1000 bins), uncropped.
  Names: ROI_mass_<combination>_cat_<n>ex_<n>mx_<n>jx_<n>bx_width_10.0"""

WEIGHTS = """MC WEIGHTS
  Each event: genWeight x L1PreFiringWeight_Nom x sigma_eff[pb] x 1000 x
  16.393 / Sigma_w. sigma_eff already contains every factor (k_factor =
  gen_filt_eff = 1.0 in the registry). Sigma_w = sum of genWeight over all
  files of the sample that pass the per-file check |sum genWeight -
  Runs.genEventSumw| / genEventSumw <= 1e-6 (a failing file is excluded).
  {excl}
  L = 16.393 fb^-1 (Run2016G 7.653 + Run2016H 8.740, golden JSON).
  No pileup reweighting (as ATLAS; Pileup_nTrueInt is stored).
  Histograms are TH1D with Sumw2 (bin errors = sqrt(sum w^2)). Negative bin
  contents can occur (negative generator weights of the NLO samples)."""


def load(name):
    return json.loads((EV / name).read_text())


def status(rid, r):
    """14 Nov status() plus the v6 records (decision_2026_11_28)."""
    if r.get("decision_2026_11_28"):
        return r["matan_hand_check"]
    if r.get("estimate"):
        return "ESTIMATE"
    d = r.get("decision_2026_11_07") or r.get("decision_2026_11_03")
    if d:
        v = d.get("verification", "")
        if rid == "64873":
            return "VERIFIED BY MATAN; generator LO only"
        if v.startswith("VERIFIED BY MATAN"):
            return "VERIFIED BY MATAN"
        if v.startswith("technical-lead saved copy"):
            return ("portal value " + V7["wjets_portal_values"]["verification"]
                    + "; 61526.7 VERIFIED BY MATAN (RazorAnalyzer stays SECONDARY)")
        return v.split(" (")[0]
    return "decided by Matan 15 Oct (25 Oct delivery)"


def construction(r):
    """14 Nov construction() with decision_2026_11_28 first."""
    d = (r.get("decision_2026_11_28") or r.get("decision_2026_11_07") or r.get("decision_2026_11_03")
         or r.get("decision_2026_10_15") or {})
    if "factors" in d:
        src = "; ".join(f["source"]["citation"] for f in d["factors"] if f.get("source"))
    else:
        src = "; ".join(s.get("citation", "") for s in d.get("sources", []))
    order = d.get("order", "")
    if r.get("physics_short") == V7["68847"]["physics_short"]:
        order = V7["68847"]["order"]
    return d.get("construction", ""), order, src


def md_to_text(md: str) -> str:
    """DOCUMENTED_EXCEPTIONS.md as plain text: headings upper-case, emphasis and code marks removed, wrapped."""
    out = []
    para = []

    def flush():
        if para:
            t = " ".join(para)
            bullet = t.startswith("- ")
            out.append(textwrap.fill(t[2:] if bullet else t, width=76, initial_indent="    - " if bullet else "  ",
                                     subsequent_indent="      " if bullet else "  "))
            para.clear()
    for ln in md.splitlines():
        ln = ln.replace("**", "").replace("`", "")
        if ln.startswith("# "):
            flush()
            continue
        if ln.startswith("## "):
            flush()
            out.append("")
            out.append("  " + ln[3:].upper())
            continue
        if not ln.strip():
            flush()
            out.append("")
            continue
        if ln.startswith("- "):
            flush()
        para.append(ln.strip())
    flush()
    txt = "\n".join(out)
    return re.sub(r"\n{3,}", "\n\n", txt).strip("\n")


def fmt_ratio(x):
    return "-" if x is None else f"{x:.3f}"


def main():
    chk = load("checks_n6.json")
    v4 = load("checks_v4.json")
    zp = load("zpeak_n6.json")
    bsum = load("build_summary_20261129.json")
    sm = load("start_masses_20261129.json")
    psum = load("per_sample_sumcheck_20261129.json")
    rules = {r: load(f"rule_check_mc_{r}_20261129.json") for r in RULE_RECS}
    o_chk = json.loads((REF / "checks_final.json").read_text())
    o_v4 = json.loads((REF / "checks_v4.json").read_text())
    o_sm = json.loads((REF / "start_masses_20261114.json").read_text())
    rows = {s["record"]: s for s in chk["samples"]}
    o_rows = {s["record"]: s for s in o_chk["samples"]}
    recs = REG["records"]
    groups = {str(m): g for g, ms, _ in chk_groups() for m in ms}
    n_hist = bsum["summed_sm"]["n_histograms"]
    n_fs = len({h.split("_cat_")[1] for h in bsum["summed_sm"]["histogram_names"]})
    excluded = [f"{rid} ({rows[rid]['physics_short']}): {rows[rid]['n_files_excluded']} file(s)"
                for rid in rows if rows[rid]["n_files_excluded"]]
    excl = ("Excluded by that check: " + "; ".join(excluded) + ".") if excluded else "No file failed that check."

    # ---- sample table (14 Nov format) ----
    table = ["  record  dataset (short)                                   process group             "
             "sigma_eff [pb]  order / construction / source  |  status"]
    for rid in sorted(rows, key=int):
        r = recs[rid]
        c, o, src = construction(r)
        mark = " NEW" if rid in NEW6 else (" CHANGED" if rid == "40062" else "")
        table.append(f"  {rid}   {r['physics_short'][:48]:<48s}  {groups.get(rid, '')[:24]:<24s}  "
                     f"{r['cross_section_pb']:>12.6g}  {o}: {c}  [{src}]  |  {status(rid, r)}{mark}")

    # ---- what changed ----
    new_lines = []
    for rid in NEW6:
        s, r = rows[rid], recs[rid]
        c, o, src = construction(r)
        new_lines.append(f"    {rid} {r['physics_short']}: sigma_eff {r['cross_section_pb']:.6g} pb; source: {src}; "
                         f"{r['matan_hand_check']}; weighted yield {s['total_weighted_yield']:.4g} "
                         f"({100 * s['share_of_total']:.3g} % of the summed MC).")
    new_txt = "\n".join(textwrap.fill(x.strip(), width=76, initial_indent="  * ", subsequent_indent="    ")
                        for x in new_lines)
    r40, o40 = rows["40062"], o_rows["40062"]
    old40 = V5["records"]["40062"]["cross_section_pb"]

    # ---- checks side by side ----
    zr = v4["check3_zpeak"]["ratios"]
    ozr = o_v4["check3_zpeak"]["ratios"]
    cats = {c["key"]: c for c in chk["data_mc_categories"] if not c.get("missing")}
    ocats = {c["key"]: c for c in o_chk["data_mc_categories"] if not c.get("missing")}
    cat_lines = []
    for key, c in cats.items():
        cat_lines.append(f"    {c['label']:<26s} {fmt_ratio(c['data_over_mc_new']):>7s}  "
                         f"{fmt_ratio(c['data_over_mc_old']):>7s}  {fmt_ratio(c['data_over_mc_new_common']):>7s}")
    d3, od3 = chk["d3"], o_chk["d3"]
    nb, onb = chk["names_binning"], o_chk["names_binning"]
    ed = nb["edges"]
    n_both = sm["n_both"]
    n_diff = n_both - sm["n_first_filled_same"]
    o_diff = o_sm["n_both"] - o_sm["n_first_filled_same"]
    shifts = sm["shift_mc_minus_data_gev"]
    n_one_bin = shifts.get("10.0", 0) + shifts.get("-10.0", 0)
    n_later = sum(v for k, v in shifts.items() if float(k) > 0)
    shift_txt = ", ".join(f"{float(k):+.0f}: {v}" for k, v in sorted(shifts.items(), key=lambda kv: float(kv[0])))
    mu1j = sm["examples"]["ROI_mass_m0j0_cat_0ex_1mx_1jx_0bx_width_10.0"]
    chg = load("start_masses_diff_20261129.json")
    chg["n_mc_last_changed"] = sum("mc_last_filled_gev" in r for r in chg["rows_start_mass_columns_changed"])
    cuts = load("cuts_14nov_vs_29nov.json")
    max_int_change = max(abs(c["mc_new"] / c["mc_old"] - 1) for c in chk["data_mc_all"] if c["mc_old"])
    max_old_change = max(abs(r["yield_new_over_14nov"] - 1) for r in chk["samples"]
                         if r.get("yield_new_over_14nov") and r["record"] != "40062")
    emu = cats["emu_0j"]
    sl = [cats[k] for k in ("e_1j", "mu_1j", "e_2j", "mu_2j", "e_3j", "mu_3j")]
    sl_lo = min(min(c["data_over_mc_new"], c["data_over_mc_new_common"]) for c in sl)
    sl_hi = max(max(c["data_over_mc_new"], c["data_over_mc_new_common"]) for c in sl)
    csv_name = f"{FNAME}.start_masses.csv"
    mc_only = textwrap.fill(", ".join(n.replace("ROI_mass_", "mass_").replace("_width_10.0", "") for n in sm["mc_only"]),
                            width=76, initial_indent="    ", subsequent_indent="    ")
    rules_ok = all(rules[r]["all_rules_pass"] for r in RULE_RECS)
    exc_txt = md_to_text((N6 / "DOCUMENTED_EXCEPTIONS.md").read_text())
    new_in_d3 = {r: v for r, v in d3["new_samples"].items() if v["bins"]}

    txt = f"""{FNAME}
{'=' * len(FNAME)}

CMS 2016 SIMULATION (MC), summed Standard Model: the sum of the {len(rows)} samples below,
normalised to 16.393 fb^-1 (Run2016G+H), RunIISummer20UL16 NanoAODv9 (postVFP).
Built 29 Nov 2026 (DRAFT, to be verified by the technical lead before hand-over).

THIS MC DELIVERY SUPERSEDES THE 14 NOV 2026 MC DELIVERY
  ({OLD_FNAME}
  and its per_sample/ folder). Use it with the SAME data delivery of
  25 Oct 2026, which is unchanged:
  {DATA}

CONTENTS
  {n_hist} histograms (TH1D with Sumw2), weighted events, in {n_fs} final states.
  Names in both this file and the data: {nb['n_both']}; MC-only: {len(nb['mc_only'])}; data-only: {len(nb['data_only'])}.

WHAT CHANGED SINCE THE 14 NOV DELIVERY (decisions of Matan, 27-28 Nov 2026)
  Six samples were added (the ATLAS "Nominal-6" correspondence, see
  DOCUMENTED DIFFERENCES below); all their normalisations were checked by
  Matan by hand on their sources (VERIFIED BY MATAN 2026-11-28):
{new_txt}
  * 40062 (gg -> ZH, H -> ZZ -> 4l) is CORRECTED: sigma_eff {recs['40062']['cross_section_pb']:.6g} pb
    (14 Nov: {old40:.6g} pb, an ESTIMATE), x{recs['40062']['cross_section_pb'] / old40:.4f}. Its weighted yield
    goes from {o40['total_weighted_yield']:.4g} to {r40['total_weighted_yield']:.4g}.
  * Everything else is unchanged: the same code (commit {PIN[:7]}), the same
    71 samples with the same values and the same production files (checked:
    unchanged since 14 Nov). The summed weighted MC yield goes from
    {chk['total_weighted_yield_summed_14nov']:.6g} to {chk['total_weighted_yield_summed']:.6g} (x{chk['total_weighted_yield_summed'] / chk['total_weighted_yield_summed_14nov']:.5f}).
  * Start masses: the peak-removal (start) mass is found on the sum of all
    samples, so adding samples could move it; it did NOT move in any of the
    {cuts['n']} histograms: every first filled bin and every common start in the
    start-mass table is the same as on 14 Nov. What moved is the END of the MC
    histograms: the outlier tail is split off at the first empty bin above
    the peak, and the new samples fill some bins that were empty, so in
    {cuts['n_split_changed']} of {cuts['n']} histograms the split lies later (never earlier) and the MC
    reaches further into the sparse high-mass tail (the last filled MC bin
    moved in {chg['n_mc_last_changed']} rows of the table; the MC integrals change in {chg['n_rows_changed']} rows, by
    at most {100 * max_int_change:.1f} %). This is also why the yields
    of the 71 unchanged samples move by up to {max_old_change:.1e} (relative), and
    why more tail bins appear in SINGLE-EVENT DOMINANCE below.

CHECKS OF THIS BUILD (VERIFIED BY RUNNING; 14 Nov value in brackets)
  * Registry v6 passed explicitly; exactly the {bsum['n_in_full_run']} samples marked for the full
    run were built (none missing, none extra; 69771 and the Higgs Dalitz
    samples are not in it).
  * sigma_eff and normalisation equal the registry for all {len(rows)} samples
    (largest relative difference {chk['max_rel_diff_sigma_registry_vs_build']:.1e} and {chk['max_abs_rel_diff_normalisation_build_vs_recomputed']:.1e}).
  * NaN/inf contents or variances, negative variances: {chk['nan_inf_negvar']['n_bad']} [{o_chk['nan_inf_negvar']['n_bad']}];
    500,000-entry cap reached: {bsum['n_capped_signatures_total']} times [0].
  * Rule checks R1-R7 pass for {', '.join(RULE_RECS)}: {'all pass' if rules_ok else 'NOT ALL PASS'}
    [14 Nov: all pass for the first four].
  * Z peak 76-106 GeV, 0 jets, data/MC: mumu {zr['mumu']['76_106_0j']['data_over_mc']:.4f} [{ozr['mumu']['76_106_0j']['data_over_mc']:.4f}],
    ee {zr['ee']['76_106_0j']['data_over_mc']:.4f} [{ozr['ee']['76_106_0j']['data_over_mc']:.4f}].
  * Data/MC per final state (integral over each file's own range; 14 Nov;
    from the common start):
{chr(10).join(cat_lines)}

COMPARING THESE MC HISTOGRAMS WITH THE CMS DATA HISTOGRAMS (START MASSES)
  Read this before comparing data and MC.
  * What peak removal does: in each histogram the masses below the highest
    10 GeV bin of the spectrum (the rightmost one if several are equally
    high) are removed, so every histogram starts at its peak; the tail is cut
    at the first empty bin above it (the upstream ATLAS post-processing
    functions). This is done SEPARATELY for data and MC: the data are cut at a
    mass found from the data, the MC at a mass found from the sum of all
    {len(rows)} MC samples (weighted). The two cuts can land in different bins.
  * The ATLAS pipeline works the same way: data and MC are separate pipeline
    runs and each finds its own peak, so ATLAS data and MC histograms can also
    start at different masses.
  * This MC file and the UNCROPPED data file use the same axis: 0-10,000 GeV
    in 10 GeV bins (1000 bins), so bin i of the data is bin i of the MC
    (one-to-one; identical axis in all {ed['n_axis_equal']} shared histograms). The CROPPED data
    file (the one for BumpNet) keeps only the data's filled range (its axis
    runs from the data's first to its last filled bin, on the same 10 GeV
    grid), so to use it, match bins by their mass edges, not by bin number.
  * In {n_diff} of the {n_both} histograms present in both files the first filled
    bin differs [14 Nov: {o_diff}] (MC minus data, in GeV: number of histograms):
      {shift_txt}
    {n_one_bin} of the {n_diff} differ by one bin (10 GeV); in {n_later} the MC starts
    later than the data.
  * RULE: before comparing shapes or computing data/MC, crop BOTH histograms
    to the common start = the later of the two first filled bins. The common
    start of every histogram is in the file
      {csv_name}
    (column common_start_gev), with the data and MC integrals from there.
  * Worked example, mu + 1 jet (ROI_mass_m0j0_cat_0ex_1mx_1jx_0bx_width_10.0):
    data start {mu1j['data_first_filled_gev']:.0f} GeV, MC start {mu1j['mc_first_filled_gev']:.0f} GeV. data/MC over each file's own range =
    {mu1j['data_over_mc_own_range']:.2f}; from the common start ({mu1j['common_start_gev']:.0f} GeV) = {mu1j['data_over_mc_from_common_start']:.2f}. The low-mass bins hold
    most of the events, so a one-bin offset changes the ratio a lot.
  * Compared with the 14 Nov table, the MC first filled bin moved in
    {chg['n_mc_first_changed']} histograms and the common start in {chg['n_common_start_changed']} (none); only the last filled MC
    bin moved (later, in {chg['n_mc_last_changed']}).
  * {len(sm['mc_only'])} MC histograms have no data counterpart (four-lepton final states
    not in the data file):
{mc_only}

PER-SAMPLE FILES (folder per_sample/)
  * One file per sample, {psum['n_per_sample_files']} files, named
    CMS_Run2016GH_MC-<dataset short>-rec<record>_16p393invfb_build2026-11-29_mc.root,
    each with a short README (sample, record, dataset, sigma_eff and its
    source and status, Sigma_w, normalisation, files used and published).
    Each holds only the histograms its sample fills ({psum['n_histogram_entries_per_sample_total']:,} histograms in all).
  * They come from the same build as the summed file and add up to it: for
    every one of the {psum['n_histograms_summed']} histograms, the sum of the per-sample histograms
    equals the summed histogram to {psum['largest_relative_difference']['value']:.1e} (relative; floating-point
    rounding), bin errors (Sumw2) to {psum['largest_relative_difference_sumw2']['value']:.1e}.
  * Start masses: every per-sample histogram is cut at the SAME peak-removal
    and split masses as the summed histogram of the same name (found once on
    the weighted sum of all {len(rows)} samples and applied to each sample), so the
    per-sample files are slices of the summed file. A sample can be empty in
    the lowest bins, so its own first filled bin can lie later; compare with
    data only from the common start in the CSV (rule above).

SAMPLES ({len(rows)}; registry studies/cms_mc_weights_v3/cms_mc_normalisation_v6.json)
{chr(10).join(table)}

DOCUMENTED DIFFERENCES FROM THE ATLAS BACKGROUND LIST (decided by Matan)
  (the full text of studies/nominal6_additions_20261127/DOCUMENTED_EXCEPTIONS.md)
{exc_txt}

LO-ONLY AND SECONDARY SOURCES
  * 64873 (ST_tWll): generator LO value {recs['64873']['cross_section_pb']:g} pb, the only value
    available (no NLO sample or published total for this phase space).
  * The 6 new samples: CMS generator (portal) values at LO for the five
    VV+2 jets samples; 74314 from YR4 x BR x the McM filter efficiency.
  * Secondary source RazorAnalyzer data/xSections.dat (a CMS analysis group's
    public table, not a primary theory source): DY M-10to50 18,610 pb and
    M-50 3 x 1921.8 pb; the W+jets NNLO total 61,526.7 pb used for the W+jets
    k-factor; the Z -> nunu NNLO/LO k-factor 5765.4 / 5396 (from DY).
  * W+jets (69715, 69717, 69719): the portal generator values (MiniAOD 69714
    5.330e+04 pb, 69716 8.958e+03 pb, 69718 3.330e+03 pb) are VERIFIED BY
    MATAN on the live portal (14 Nov 2026); the NNLO total 61,526.7 pb is
    VERIFIED BY MATAN; its source RazorAnalyzer stays a SECONDARY source.
  * No value in this delivery is an ESTIMATE any more (40062 was the last).

FILES LISTED BY CERN BUT NOT PUBLISHED (cannot be processed)
  * 69717 W+jets 1 jet: 30 of 117 files published -> this piece's MC
    luminosity is about 0.08 x the data luminosity (ESTIMATE).
  * 72761 WZZ: 6 of 9 files published.
  Normalisation is still correct (Sigma_w over the files used); the effect is
  fewer MC events, i.e. larger single-event weights. 69717 is nevertheless the
  largest single sample in the sum ({100*rows['69717']['share_of_total']:.0f} % of the summed weighted yield,
  from {rows['69717']['n_files_included']} of 117 files), and its few heavy events give isolated spikes,
  e.g. in e-mu 0 jets at high mass (data/MC there {emu['data_over_mc_new']:.2f} overall).
  The 6 new samples: every listed file is published and was processed.

SINGLE-EVENT DOMINANCE (decision D3)
  Bins where ONE MC event can carry more than 50 % of the bin's MC content
  (upper bound on the single-event weight, per sample and bin):
  {d3['n_bins_flagged']:,} bins in {d3['n_histograms_with_flagged_bin']} of {d3['n_histograms']} histograms [14 Nov: {od3['n_bins_flagged']:,} in {od3['n_histograms_with_flagged_bin']} of {od3['n_histograms']}].
  Samples causing most of them: {', '.join(f"{k} ({v:,})" for k, v in list(d3['bins_by_sample'].items())[:6])}.
  W+jets 1 jet (69717): {d3['wjets_1j_69717']['bins']:,} bins in {d3['wjets_1j_69717']['histograms']} histograms;
  WZZ (72761): {d3['wzz_72761']['bins']:,} bins in {d3['wzz_72761']['histograms']} histograms.
  The 6 new samples: {', '.join(f"{r} {v['bins']} bins in {v['histograms']} histograms" for r, v in new_in_d3.items()) or 'none flagged'}.
  The increase over 14 Nov comes from the 5 new VV+2j samples ({sum(v['bins'] for v in new_in_d3.values()):,} bins: few
  generated events with large weights in the multi-lepton tails) and from the
  longer MC tails (see WHAT CHANGED: the split mass lies later in {cuts['n_split_changed']}
  histograms, so more sparse tail bins are kept). The worst 20 bins are all
  {', '.join(sorted(set(w['sample'] for w in d3['worst20_by_single_event_weight'])))} (as on 14 Nov); no new sample is among them.
  The bound is an upper bound (it uses the sample's largest |genWeight|), so
  the true count is lower. Most flagged bins are in the far tails, where the
  MC content is small; {d3['n_bins_with_mc_le_zero_and_some_weight']:,} of them have a summed MC content <= 0
  (negative generator weights). Such bins can show isolated spikes; treat
  them with care.

MISSING FROM THE MC (important when comparing data with MC)
  * QCD multijet: NOT included (Matan, 14 Nov 2026; the question to Maryna is
    open; it may follow as a separate component). Where it matters: the
    single-lepton + jets final states, where data/MC is still {sl_lo:.1f}-{sl_hi:.1f}
    with this MC (e or mu + 1-3 jets, own or common range). A one-file probe
    (ESTIMATE) puts QCD (jets faking a lepton) at the scale of that excess;
    it is negligible in two-lepton final states.
  * Photon processes (gamma + jets, V gamma, tt gamma).
  * BSM signals (none is part of the SM background).
  * The other items of DOCUMENTED DIFFERENCES above (e.g. Higgs Dalitz N3,
    electroweak single V + 2 jets E2, tH and the further Higgs extras D13).
  * 5-flavour t-channel single top: the 4-flavour samples are used (D4, as ATLAS).

{WEIGHTS.format(excl=excl)}

{SELECTION}

{TRIGGERS}

{BUILD}

OPEN ITEMS (for the analysis team)
  * QCD multijet (see MISSING); photons / photon-jet overlap removal (P1).
  Decided (Matan, 14 Nov 2026): the binning is delivered as is (same axis;
  start masses differ in {n_diff} of {n_both} histograms); compare data and MC
  only from the common start (see "COMPARING ... (START MASSES)" above).

PRODUCTION
  Produced 28 Nov 2026 (the 6 new samples), 3-9 Nov 2026 (58 samples) and
  25-26 Oct 2026 (13 samples), all reused unchanged, on the Weizmann WIPP
  cluster from the code at commit {PIN} (github.com/MatanBerko/atlas-utilization);
  built 29 Nov 2026 with registry v6 (decisions:
  studies/cms_mc_weights_v3/sources/v9_decisions_2026-11-28.json and the hand
  check v10_hand_check_2026-11-28.json).
  Files: this README, the ROOT file, {csv_name},
  per_sample/ ({psum['n_per_sample_files']} ROOT files + {psum['n_per_sample_files']} READMEs), MANIFEST.md (sources of every
  value) and SHA256SUMS.txt (checksums of every file in the package).
"""
    OUT.mkdir(exist_ok=True)
    (OUT / f"{FNAME}.README.txt").write_text(txt)
    per_sample_readmes(chk, psum, groups)
    print("wrote", OUT / f"{FNAME}.README.txt")


def chk_groups():
    import importlib.util
    spec = importlib.util.spec_from_file_location("checks_n6", HERE / "checks_n6.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.GROUPS


def portal_files() -> dict:
    out = {}
    base = REPO / "studies" / "mc_expansion_20261103" / "mappings"
    for f in (base / "inputs_20261103.json", base / "inputs_D15_20261107.json",
              N6 / "production_20261128" / "mappings" / "inputs_20261128.json"):
        for rid, r in json.loads(f.read_text())["records"].items():
            out[rid] = r["portal_number_files"]
    return out


def per_sample_readmes(chk, psum, groups):
    portal = portal_files()
    d = OUT / "per_sample"
    d.mkdir(exist_ok=True)
    for s in sorted(chk["samples"], key=lambda s: int(s["record"])):
        rid = s["record"]
        r = REG["records"][rid]
        c, o, src = construction(r)
        fname = f"CMS_Run2016GH_MC-{s['physics_short']}-rec{rid}_16p393invfb_build{DATE}_mc.root"
        if rid in DELIVERED_25OCT:
            pub = (f"{s['n_files_included'] + s['n_files_excluded']} (every file of the record's complete file index; "
                   "reused unchanged from the 25 Oct production)")
        else:
            pub = str(portal[rid])
            if portal[rid] != s["n_files_included"] + s["n_files_excluded"]:
                pub += (f" listed by the portal, only {s['n_files_included'] + s['n_files_excluded']} published "
                        "(the rest cannot be processed)")
        excl = (f"; {s['n_files_excluded']} excluded by the per-file Sigma_w check" if s["n_files_excluded"] else "")
        extra = ""
        if rid in NEW6:
            extra = "\n  Added:           29 Nov 2026 delivery (new sample; value VERIFIED BY MATAN 2026-11-28)"
        if rid == "40062":
            extra = (f"\n  Changed:         29 Nov 2026: corrected from {V5['records']['40062']['cross_section_pb']:g} pb "
                     "(14 Nov, ESTIMATE); VERIFIED BY MATAN 2026-11-28")
        txt = f"""{fname}
{'=' * len(fname)}

CMS 2016 SIMULATION (MC), ONE sample: {s['physics_short']} (CMS Open Data record {rid}),
normalised to 16.393 fb^-1 (Run2016G+H), RunIISummer20UL16 NanoAODv9 (postVFP).
Part of the MC delivery of 29 Nov 2026 (supersedes the 14 Nov one); the summed file
{FNAME}
is the sum of this file and the other {len(chk['samples']) - 1} per-sample files.

SAMPLE
  Record:          {rid} (NanoAOD; MiniAOD record {r['mini_recid']})
  Dataset:         {r['portal_dataset_title']}
  Process group:   {groups.get(rid, '')}
  sigma_eff:       {r['cross_section_pb']:g} pb (k_factor = gen_filt_eff = 1; all factors inside)
  Order:           {o}
  Construction:    {c}
  Source:          {src}
  Status:          {status(rid, r)}{extra}

NORMALISATION
  Sigma_w (sum of genWeight, files used): {s['sigma_w']:.6g}
  Normalisation factor sigma_eff x 1000 x 16.393 / Sigma_w: {s['normalisation_build']:.6g}
  Each event: genWeight x L1PreFiringWeight_Nom x normalisation factor.
  Files used: {s['n_files_included']}{excl}; files in the record: {pub}.
  Fraction of stored events with a negative generator weight: {s['negative_weight_fraction_stored']:.3f}

CONTENTS
  {psum['n_histograms_per_file'][rid]} histograms (TH1D with Sumw2), weighted events; only the histograms
  this sample fills. Share of the summed MC yield: {100 * s['share_of_total']:.3g} %.
  Start masses: each histogram is cut at the SAME peak and split masses as the
  summed file (found once on the sum of all samples), so this file is a slice
  of the summed histogram; its own first filled bin can lie later where this
  sample is empty. Compare with data only from the common start given in
  {FNAME}.start_masses.csv.

SEE THE MAIN README
  {FNAME}.README.txt
  for the object selection, triggers, final states, post-processing, start
  masses (how to compare with data), single-event dominance, and the MISSING
  list (QCD multijet and photon processes are NOT in the MC).
"""
        (d / f"{fname}.README.txt").write_text(txt)


if __name__ == "__main__":
    main()
