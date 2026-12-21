#!/usr/bin/env python
"""Assemble Ariel's ee+bb / mumu+bb histograms from the per-event extractions (21 Dec 2026), and run the checks.

Inputs (copied from the cluster job outputs): data_events.npz (extract_data.py), mc_events.npz (extract_mc.py),
signal_events.npz + signal_events_report.json (extract_signal.py), the two LQToBEle nopeakcut ROOT files of today's
lq_build.py run, and the delivered reference files (see --refs).

VERSIONS per final state (ee_bb, mumu_bb):
  data_only           real CMS 2016 G+H data (whole-number counts)
  data_plus_LQ500/700 data + ONE pseudo-experiment of the matching-lepton LQ signal (LQToBEle for ee, LQToBMu for mumu)
  LQ500/700_signal    the expected LQ signal (sigma x BR x 16.393 fb^-1, not fluctuated)
  SM_MC               the expected SM background: the 77-sample summed MC (13 Dec weights, no peak removal = 14 Dec)
1D: the four pairings l0b0, l1b1 (straight), l0b1, l1b0 (crossed); sum w and sum w^2 on the 10 GeV 0-10 TeV grid.
2D: 1000 x 1000 (10 GeV): each event adds (m(l0 b0), m(l1 b1)) AND (m(l0 b1), m(l1 b0)).

PSEUDO-EXPERIMENT (one per final state and mass, fixed seed): N ~ Poisson(mu), mu = expected signal events in the
category; then N events drawn from the simulated LQ events with probability proportional to their weight (with
replacement). Each drawn event enters the four 1D histograms once and the 2D twice. This is a Poisson process: the
count in every bin of every 1D histogram is Poisson-distributed with mean = the expected signal in that bin (the same
distribution as the 16 Dec per-bin draw), and 1D and 2D stay consistent (same pseudo-events).
Seed: numpy default_rng(SeedSequence(20261221, spawn_key=(fs_index, mass))), fs_index ee_bb=0, mumu_bb=1.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import uproot

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bbll_core as C  # noqa: E402

LUMI_PB = 16.393e3
GRID = HERE.parent / "lq_signals_20261212" / "xsec_prep" / "sources" / "nnllfast-lq-1.1_grid_NNPDF31.txt"
APPROVED_BMU = {"42411": 0.126782, "42425": 0.125892}     # 13 Dec, normalise_lq_nopeakcut.py
SIGNALS = {"ee_bb": {500: "42267", 700: "42281"}, "mumu_bb": {500: "42411", 700: "42425"}}
SEED = 20261221
FS_INDEX = {"ee_bb": 0, "mumu_bb": 1}
VERSIONS = ["data_only", "data_plus_LQ500", "data_plus_LQ700", "LQ500_signal", "LQ700_signal", "SM_MC"]
REFS = {
    "data_nopeak": "fullrun_bumpnet_zcut_on_peak_off.root",
    "data13_unc": "CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_tailskept2026-12-12_data_bumpnet_uncropped.root",
    "mc14_nopeak": "CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_tailskept2026-12-12_nopeakcut2026-12-14_mc.root",
    "mc13": "CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_tailskept2026-12-12_mc.root",
    "bmu500": "CMS_2016GH_LQToBMu_M-500_pair_signal_nopeakcut_normalised_2026-12-13.root",
    "bmu700": "CMS_2016GH_LQToBMu_M-700_pair_signal_nopeakcut_normalised_2026-12-13.root",
    "bele500": "CMS_2016GH_LQToBEle_M-500_pair_signal_nopeakcut_2026-12-21.root",
    "bele700": "CMS_2016GH_LQToBEle_M-700_pair_signal_nopeakcut_2026-12-21.root",
}


def grid_xsec(mass: int) -> float:
    for line in GRID.read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        v = line.split()
        if int(float(v[0])) == mass:
            return float(v[16])           # column 17: NLO+NNLL, mu = M (as normalise_lq_nopeakcut.py)
    raise KeyError(mass)


def read_ref(path: Path) -> dict:
    out = {}
    with uproot.open(path) as f:
        for k in f.keys(cycle=False):
            h = f[k]
            v = np.asarray(h.values(), dtype=np.float64)
            try:
                w2 = np.asarray(h.variances(), dtype=np.float64)
            except Exception:
                w2 = None
            out[k] = (v, w2)
    return out


def reldiff(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    nz = (a != 0) | (b != 0)
    if not nz.any():
        return 0.0
    return float((np.abs(a - b)[nz] / np.maximum(np.abs(b[nz]), 1e-300)).max())


def subset(ev: dict, mask) -> dict:
    return {k: v[mask] for k, v in ev.items()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", required=True, help="folder with data_events.npz, mc_events.npz, signal_events.npz/.json")
    ap.add_argument("--refs", required=True, help="folder with the reference ROOT files (names in REFS)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    inp, refd, out = Path(a.inputs), Path(a.refs), Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    refs = {k: read_ref(refd / v) for k, v in REFS.items()}
    D = np.load(inp / "data_events.npz")
    M = np.load(inp / "mc_events.npz")
    S = np.load(inp / "signal_events.npz")
    srep = json.loads((inp / "signal_events_report.json").read_text())
    checks, info = {}, {"seed": SEED, "seed_rule": "default_rng(SeedSequence(20261221, spawn_key=(fs_index, mass)))",
                        "fs_index": FS_INDEX}

    # ---- signal normalisation
    xs = {}
    for fs_key, by_m in SIGNALS.items():
        for mass, rid in by_m.items():
            sig = grid_xsec(mass)
            sgw = srep[rid]["sum_genweight"]
            scale_formula = sig * LUMI_PB / sgw
            scale = APPROVED_BMU.get(rid, scale_formula)
            xs[rid] = {"sample": srep[rid]["sample"], "mass_gev": mass, "sigma_pb_NLO_NNLL": sig, "BR": 1.0,
                       "lumi_fb": 16.393, "n_files": srep[rid]["n_files"], "n_events": srep[rid]["n_events"],
                       "sum_genweight": sgw, "scale_formula": scale_formula, "scale_applied": scale,
                       "mean_genweight_pb": sgw / srep[rid]["n_events"],
                       "genweight_over_sigma": (sgw / srep[rid]["n_events"]) / sig}
            if rid in APPROVED_BMU:      # the approved 13 Dec scale must follow from the same formula
                xs[rid]["approved_matches_formula_6sig"] = float(f"{scale_formula:.6g}") == scale
    info["signals"] = xs
    checks["approved_bmu_scales_reproduced"] = all(v.get("approved_matches_formula_6sig", True) for v in xs.values())

    H1, H2D = {}, {}     # H1[(fs, version, col)] = (w, w2); H2D[(fs, version)] = (w, w2)
    expected_peak = {}
    for fs_key, (fs, lep) in C.FINAL_STATES.items():
        # data
        dev = {c: D[f"{fs_key}|{c}"] for c in C.COLS}
        dev["w"] = np.ones(len(dev["l0b0"]))
        # MC: per record 1D in sorted record order (as validated on 18 Dec), events concatenated for the 2D
        recs = sorted({k.split("|")[0] for k in M.files if k.split("|")[1] == fs_key})
        mev = {c: np.concatenate([M[f"{r}|{fs_key}|{c}"] for r in recs]) for c in C.COLS}
        mev["w"] = np.concatenate([M[f"{r}|{fs_key}|w"] for r in recs])
        for c in C.HISTS:
            H1[(fs_key, "data_only", c)] = C.hist1d_from_events(dev, c, use_w=False)
            sw = sum(M[f"{r}|{fs_key}|h1d|{c}|w"] for r in recs)
            sw2 = sum(M[f"{r}|{fs_key}|h1d|{c}|w2"] for r in recs)
            H1[(fs_key, "SM_MC", c)] = (sw, sw2)
        H2D[(fs_key, "data_only")] = C.hist2d_from_events(dev)
        H2D[(fs_key, "SM_MC")] = C.hist2d_from_events(mev)
        info.setdefault("events", {})[fs_key] = {"data_events": int(len(dev["w"])), "mc_sum_w": float(mev["w"].sum())}
        for mass, rid in SIGNALS[fs_key].items():
            k = xs[rid]["scale_applied"]
            sev = {c: S[f"s{rid}|{fs_key}|{c}"] for c in C.COLS}
            sev["w"] = S[f"s{rid}|{fs_key}|w"] * k
            for c in C.HISTS:
                w_raw = S[f"s{rid}|{fs_key}|w"]
                sw, sw2 = C.hist1d_from_events({**sev, "w": w_raw}, c)
                H1[(fs_key, f"LQ{mass}_signal", c)] = (sw * k, sw2 * k * k)   # as normalise_lq_nopeakcut.py
            H2 = C.hist2d_from_events({**sev, "w": S[f"s{rid}|{fs_key}|w"]})
            H2D[(fs_key, f"LQ{mass}_signal")] = (H2[0] * k, H2[1] * k * k, H2[2])
            # one pseudo-experiment
            if np.any(sev["w"] < 0):
                raise SystemExit(f"STOP: negative signal weights in {rid}")
            mu = float(sev["w"].sum())
            rng = np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=(FS_INDEX[fs_key], mass)))
            n = int(rng.poisson(mu))
            idx = rng.choice(len(sev["w"]), size=n, replace=True, p=sev["w"] / sev["w"].sum())
            pe = {c: sev[c][idx] for c in C.COLS}
            pe["w"] = np.ones(n)
            info.setdefault("pseudo_experiments", {})[f"{fs_key}|M{mass}"] = {
                "record": rid, "expected_events_mu": mu, "drawn_events_N": n}
            v = f"data_plus_LQ{mass}"
            for c in C.HISTS:
                p1 = C.hist1d_from_events(pe, c, use_w=False)[0]
                d1 = H1[(fs_key, "data_only", c)][0]
                H1[(fs_key, v, c)] = (d1 + p1, d1 + p1)
            p2 = C.hist2d_from_events(pe)
            d2 = H2D[(fs_key, "data_only")]
            H2D[(fs_key, v)] = (d2[0] + p2[0], d2[0] + p2[0], d2[2] + p2[2])
            # cross-flavour leakage (not injected): the other-flavour LQ in this final state
        other = {"ee_bb": SIGNALS["mumu_bb"], "mumu_bb": SIGNALS["ee_bb"]}[fs_key]
        info.setdefault("cross_flavour_expected_events_not_injected", {})[fs_key] = {
            f"M{m}_{xs[r]['sample']}": float(S[f"s{r}|{fs_key}|w"].sum() * xs[r]["scale_applied"]) for m, r in other.items()}

    # ---- CHECK 1: 2D projections == sum of the matching 1D
    c1 = {}
    for fs_key in C.FINAL_STATES:
        for v in VERSIONS:
            H, H2v, ndrop = H2D[(fs_key, v)]
            px, py = H.sum(axis=1), H.sum(axis=0)
            wx = H1[(fs_key, v, "l0b0")][0] + H1[(fs_key, v, "l0b1")][0]
            wy = H1[(fs_key, v, "l1b1")][0] + H1[(fs_key, v, "l1b0")][0]
            c1[f"{fs_key}|{v}"] = {"x_max_rel_diff": reldiff(px, wx), "y_max_rel_diff": reldiff(py, wy),
                                   "points_dropped_above_10TeV": ndrop,
                                   "x_sum2D": float(px.sum()), "x_sum1D": float(wx.sum())}
    checks["1_projections"] = c1
    checks["1_projections_pass"] = all(max(r["x_max_rel_diff"], r["y_max_rel_diff"]) < 1e-12 for r in c1.values())

    # ---- CHECK 2: data and MC (and signal) 1D vs the delivered files
    c2 = {}
    for fs_key, (fs, lep) in C.FINAL_STATES.items():
        for c in C.HISTS:
            name = C.bumpnet_name(c, fs)
            dv = H1[(fs_key, "data_only", c)][0]
            r_np = refs["data_nopeak"][name][0]
            r13 = refs["data13_unc"][name][0]
            s13 = int(np.nonzero(r13)[0][0])
            mv, mw2 = H1[(fs_key, "SM_MC", c)]
            m14, m14w2 = refs["mc14_nopeak"][name]
            m13 = refs["mc13"][name][0]
            sm13 = int(np.nonzero(m13)[0][0])
            row = {
                "data_vs_16Dec_input_zcut_on_peak_off_identical": bool(np.array_equal(dv, r_np)),
                "data_vs_13Dec_delivered_identical_from_its_first_bin": bool(np.array_equal(dv[s13:], r13[s13:])),
                "data_13Dec_first_bin_gev": s13 * 10.0,
                "data_entries_below_13Dec_first_bin(peak removal)": float(dv[:s13].sum()),
                "mc_vs_14Dec_nopeakcut_bit_identical": bool(np.array_equal(mv, m14) and np.array_equal(mw2, m14w2)),
                "mc_vs_14Dec_max_rel_diff": max(reldiff(mv, m14), reldiff(mw2, m14w2)),
                "mc_vs_13Dec_identical_from_its_first_bin": bool(np.array_equal(mv[sm13:], m13[sm13:])),
                "mc_vs_13Dec_max_rel_diff_from_its_first_bin": reldiff(mv[sm13:], m13[sm13:]),
            }
            for mass, rid in SIGNALS[fs_key].items():
                key = ("bmu" if fs_key == "mumu_bb" else "bele") + str(mass)
                rv, rw2 = refs[key][name]
                sv, sw2 = H1[(fs_key, f"LQ{mass}_signal", c)]
                if key.startswith("bele"):          # today's lq_build output is unnormalised: apply the scale
                    k = xs[rid]["scale_applied"]
                    rv, rw2 = rv * k, rw2 * k * k
                row[f"LQ{mass}_vs_reference_max_rel_diff"] = max(reldiff(sv, rv), reldiff(sw2, rw2))
                row[f"LQ{mass}_reference"] = REFS[key]
            c2[name] = row
    checks["2_vs_delivered"] = c2
    checks["2_data_pass"] = all(r["data_vs_16Dec_input_zcut_on_peak_off_identical"] and
                                r["data_vs_13Dec_delivered_identical_from_its_first_bin"] for r in c2.values())
    checks["2_mc_pass"] = all(r["mc_vs_14Dec_max_rel_diff"] < 1e-12 and
                              r["mc_vs_13Dec_max_rel_diff_from_its_first_bin"] < 1e-12 for r in c2.values())
    checks["2_mc_bit_identical_14Dec"] = sum(r["mc_vs_14Dec_nopeakcut_bit_identical"] for r in c2.values())
    checks["2_signal_pass"] = all(r[f"LQ{m}_vs_reference_max_rel_diff"] < 1e-12 for r in c2.values() for m in (500, 700))

    # ---- CHECK 3: LQ peaks near the nominal mass in the lepton+b histograms
    c3 = {}
    cent = np.arange(1000) * 10.0 + 5.0
    for fs_key in C.FINAL_STATES:
        for mass in (500, 700):
            row = {}
            for c in C.HISTS:
                v = H1[(fs_key, f"LQ{mass}_signal", c)][0]
                row[c] = {"peak_bin_centre_gev": float(cent[int(np.argmax(v))]),
                          "fraction_within_pm10pct_of_M": float(v[(cent > 0.9 * mass) & (cent < 1.1 * mass)].sum() / v.sum())}
            row["best_peak_gev"] = max(row[c]["peak_bin_centre_gev"] for c in C.HISTS
                                       if row[c]["fraction_within_pm10pct_of_M"] ==
                                       max(row[x]["fraction_within_pm10pct_of_M"] for x in C.HISTS))
            row["expected_events_in_category"] = info["pseudo_experiments"][f"{fs_key}|M{mass}"]["expected_events_mu"]
            c3[f"{fs_key}|M{mass}"] = row
    checks["3_signal_peaks"] = c3
    checks["3_pass"] = all(abs(r["best_peak_gev"] - int(k.split("|M")[1])) <= 0.1 * int(k.split("|M")[1])
                           for k, r in c3.items())

    # ---- CHECK 4: (data + LQ) - data is a non-negative whole number in every bin (1D and 2D)
    c4 = {}
    for fs_key in C.FINAL_STATES:
        for mass in (500, 700):
            v = f"data_plus_LQ{mass}"
            diffs = [H1[(fs_key, v, c)][0] - H1[(fs_key, "data_only", c)][0] for c in C.HISTS]
            diffs.append(H2D[(fs_key, v)][0] - H2D[(fs_key, "data_only")][0])
            ok = all(np.all(d >= 0) and np.all(d == np.round(d)) for d in diffs)
            c4[f"{fs_key}|M{mass}"] = {"pass": bool(ok), "added_1D_l0b0": float(diffs[0].sum()),
                                       "added_2D": float(diffs[-1].sum())}
    checks["4_injection_whole_nonneg"] = c4
    checks["4_pass"] = all(r["pass"] for r in c4.values())
    checks["all_pass"] = all(checks[k] for k in ("approved_bmu_scales_reproduced", "1_projections_pass", "2_data_pass",
                                                 "2_mc_pass", "2_signal_pass", "3_pass", "4_pass"))

    # ---- outputs (internal): all 1D, 2D at full 10 GeV, BumpNet inputs
    arr = {}
    for (fs_key, v, c), (w, w2) in H1.items():
        arr[f"{fs_key}|{v}|1D|{c}|w"] = w
        arr[f"{fs_key}|{v}|1D|{c}|w2"] = w2
    for (fs_key, v), (w, w2, _) in H2D.items():
        arr[f"{fs_key}|{v}|2D|w"] = w.astype(np.float32) if v == "SM_MC" or "signal" in v else w.astype(np.int32)
        arr[f"{fs_key}|{v}|2D|w2"] = w2.astype(np.float32)
    np.savez_compressed(out / "bbll_histograms.npz", **arr)
    bn = {}
    for fs_key, (fs, lep) in C.FINAL_STATES.items():
        for v in ("data_only", "data_plus_LQ500", "data_plus_LQ700"):
            for c in C.HISTS:
                bn[f"{v}|{fs_key}|{C.bumpnet_name(c, fs)}"] = H1[(fs_key, v, c)][0]
    # the BumpNet script splits the key at the first '|': version = '<version>|<fs>' is not wanted; flatten
    np.savez_compressed(out / "bumpnet_inputs.npz",
                        **{f"{k.split('|')[0]}@{k.split('|')[1]}|{k.split('|')[2]}": v for k, v in bn.items()})
    (out / "checks.json").write_text(json.dumps(checks, indent=1))
    (out / "info.json").write_text(json.dumps(info, indent=1))
    print(json.dumps({k: v for k, v in checks.items() if not isinstance(v, dict)}, indent=1))
    print(json.dumps(info, indent=1))
    return 0 if checks["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
