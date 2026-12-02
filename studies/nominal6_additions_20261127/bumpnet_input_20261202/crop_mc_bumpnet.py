#!/usr/bin/env python
"""BumpNet input folder (2 Dec 2026): crop the summed MC of the 29 Nov delivery, build the common-start table for the
cropped data + cropped MC pair, and check everything. CMS-only, new file; nothing existing is modified.

Crop rule (Matan's decision of 2 Dec 2026, option B):
  * keep every histogram from its first to its last bin with content != 0, on the unchanged 10 GeV grid; internal bins
    (empty or negative) are kept unchanged;
  * for the data this is the 25 Oct rule (crop_bumpnet_root.crop_arrays, content > 0): data counts are never negative,
    so "> 0" and "!= 0" select the same bins. The data file is NOT re-cropped: the 25 Oct cropped file is used as is;
  * for the MC "!= 0" equals the definition of first/last filled in the 29 Nov start-mass table (start_masses.py:
    content != 0), so the table and the cropped MC agree exactly. No MC histogram begins with a negative bin, so every
    cropped MC histogram starts with a positive bin (as BumpNet needs); 26 histograms end in negative-weight bins,
    which are kept.
The MC is written as TH1D with its per-bin variances (fSumw2) copied exactly (the 25 Oct data helper
to_writable_th1f writes TH1F without variances, so a small TH1D writer is used here). Under/overflow are 0, as in the
cropped data.

    conda run -n hep python crop_mc_bumpnet.py --data-cropped D_cropped.root --data-uncropped D_uncropped.root \
        --mc MC.root --table MC.root.start_masses.csv --out-dir OUT
Writes OUT/<mc>_bumpnet_cropped.root, OUT/<table>.csv, OUT/checks.json, OUT/example_*.png (refuses an existing OUT).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import uproot
from uproot.writing import identify as uid

BIN = 10.0
MC_OUT = "CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_mc_bumpnet_cropped.root"
TABLE_OUT = "CMS_Run2016GH_data-prod2026-10-25_MC-build2026-11-29_common_start_masses.csv"
EXAMPLES = {"dilepton": "ROI_mass_m0m1j0_cat_0ex_2mx_1jx_0bx_width_10.0",
            "lepton_jets": "ROI_mass_m0j0_cat_0ex_1mx_1jx_0bx_width_10.0"}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def keys(f):
    return sorted({k.split(";")[0] for k in f.keys()})


def window(v):
    nz = np.nonzero(v != 0)[0]
    if nz.size == 0:
        raise SystemExit("STOP: all-empty histogram")
    return int(nz[0]), int(nz[-1])


def th1d(values, variances, edges, title, entries):
    """TH1D with exact per-bin variances (fSumw2); under/overflow 0."""
    n = len(values)
    data = np.zeros(n + 2, dtype=np.float64)
    data[1:-1] = values
    sumw2 = np.zeros(n + 2, dtype=np.float64)
    sumw2[1:-1] = variances
    c = 0.5 * (edges[:-1] + edges[1:])
    xaxis = uid.to_TAxis("xaxis", "", n, float(edges[0]), float(edges[-1]), fXbins=np.asarray(edges, dtype=np.float64))
    return uid.to_TH1x(fName=None, fTitle=title, data=data, fEntries=float(entries), fTsumw=float(values.sum()),
                       fTsumw2=float(variances.sum()), fTsumwx=float((values * c).sum()),
                       fTsumwx2=float((values * c * c).sum()), fSumw2=sumw2, fXaxis=xaxis)


def fnum(x):
    return "" if x is None else (f"{x:.10g}" if isinstance(x, float) else x)


def main() -> int:
    ap = argparse.ArgumentParser()
    for a in ("--data-cropped", "--data-uncropped", "--mc", "--table", "--out-dir"):
        ap.add_argument(a, required=True)
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=False)
    res = {"what": "BumpNet input: MC crop + common-start table + checks (report)",
           "inputs": {p: {"path": getattr(a, p.replace("-", "_")), "sha256": sha(getattr(a, p.replace("-", "_")))}
                      for p in ("data-cropped", "data-uncropped", "mc", "table")},
           "crop_rule_mc": "first..last bin with content != 0 (Matan, 2 Dec 2026, option B)"}

    # ------------------------------------------------------------------ crop the MC
    fm = uproot.open(a.mc)
    mkeys = keys(fm)
    src, cropped, removed = {}, {}, {}
    with uproot.recreate(out / MC_OUT) as fo:
        for k in mkeys:
            h = fm[k]
            if h.classname != "TH1D":
                raise SystemExit(f"STOP: {k} is {h.classname}")
            v = np.asarray(h.values(flow=True), dtype=np.float64)
            s2 = np.asarray(h.variances(flow=True), dtype=np.float64)
            e = np.asarray(h.axis().edges(), dtype=np.float64)
            vin, sin = v[1:-1], s2[1:-1]
            i0, i1 = window(vin)
            src[k] = (vin, sin, e, float(v[0]), float(v[-1]))
            cv, cs, ce = vin[i0:i1 + 1].copy(), sin[i0:i1 + 1].copy(), e[i0:i1 + 2].copy()
            mask = np.ones(len(vin), bool)
            mask[i0:i1 + 1] = False
            removed[k] = {"content": float(vin[mask].sum()), "variance": float(sin[mask].sum()),
                          "n_bins_removed": int(mask.sum()), "n_removed_nonzero_content": int((vin[mask] != 0).sum()),
                          "underflow": float(v[0]), "overflow": float(v[-1])}
            fo[k] = th1d(cv, cs, ce, h.title, h.member("fEntries"))
            cropped[k] = (cv, cs, ce)

    # ------------------------------------------------------------------ re-open everything from disk
    fd, fdu, fmc = uproot.open(a.data_cropped), uproot.open(a.data_uncropped), uproot.open(out / MC_OUT)
    dkeys, ckeys = keys(fd), keys(fmc)
    chk = {}
    # a. bit-identical contents and variances
    bad_a = []
    for k in mkeys:
        vin, sin, e, _, _ = src[k]
        h = fmc[k]
        cv, cs, ce = h.values(), h.variances(), h.axis().edges()
        i0 = int(round((ce[0] - e[0]) / BIN))
        n = len(cv)
        ok = (h.classname == "TH1D" and np.array_equal(cv, vin[i0:i0 + n]) and np.array_equal(cs, sin[i0:i0 + n])
              and np.array_equal(ce, e[i0:i0 + n + 1]) and h.values(flow=True)[0] == 0 and h.values(flow=True)[-1] == 0)
        if not ok:
            bad_a.append(k)
    chk["a_mc_contents_variances_bit_identical"] = {"n_checked": len(mkeys), "n_bad": len(bad_a), "bad": bad_a,
                                                    "pass": not bad_a}
    # b. removed bins
    nz = {k: r for k, r in removed.items() if r["content"] != 0 or r["n_removed_nonzero_content"]}
    chk["b_removed_by_cropping"] = {
        "total_removed_content": sum(r["content"] for r in removed.values()),
        "total_removed_variance": sum(r["variance"] for r in removed.values()),
        "n_histograms_with_removed_content_not_zero": len(nz), "histograms_with_removed_content_not_zero": nz,
        "source_under_overflow_nonzero": [k for k, r in removed.items() if r["underflow"] or r["overflow"]],
        "per_histogram": removed, "pass": not nz}
    # data: cropped file vs uncropped file (25 Oct; the crop is not redone, only verified)
    bad_d = []
    for k in dkeys:
        hu, hc = fdu[k], fd[k]
        vu, eu = hu.values(), hu.axis().edges()
        i0, i1 = window(vu)
        if not (np.array_equal(hc.values(), vu[i0:i1 + 1]) and np.array_equal(hc.axis().edges(), eu[i0:i1 + 2])):
            bad_d.append(k)
    chk["data_cropped_equals_uncropped_window"] = {"n_checked": len(dkeys), "n_bad": len(bad_d), "bad": bad_d,
                                                   "pass": not bad_d}

    # ------------------------------------------------------------------ table
    rows = list(csv.DictReader(open(a.table, newline="")))
    cols = list(rows[0].keys()) + ["data_cropped_first_edge_gev", "mc_cropped_first_edge_gev"]
    t_bad, c_exact, c_print = [], [], []
    for r in rows:
        k = r["histogram"]
        me = fmc[k].axis().edges()
        r["mc_cropped_first_edge_gev"] = fnum(float(me[0]))
        if float(r["mc_first_filled_gev"]) != me[0]:
            t_bad.append([k, "mc first", r["mc_first_filled_gev"], me[0]])
        if float(r["mc_last_filled_gev"]) != me[-1]:
            t_bad.append([k, "mc last", r["mc_last_filled_gev"], me[-1]])
        if k in dkeys:
            de = fd[k].axis().edges()
            r["data_cropped_first_edge_gev"] = fnum(float(de[0]))
            if r["status"] != "both":
                t_bad.append([k, "status", r["status"]])
            if float(r["data_first_filled_gev"]) != de[0] or float(r["data_last_filled_gev"]) != de[-1]:
                t_bad.append([k, "data first/last", r["data_first_filled_gev"], de[0], r["data_last_filled_gev"], de[-1]])
            cs_ = float(r["common_start_gev"])
            on_edge = (de[0] <= cs_ <= de[-1] and me[0] <= cs_ <= me[-1]
                       and np.isclose(de, cs_, rtol=0, atol=1e-9).any() and np.isclose(me, cs_, rtol=0, atol=1e-9).any())
            if not on_edge:
                t_bad.append([k, "common start not on an edge of both cropped files", cs_])
            # c. integrals from the common start, from the cropped files
            dsum = float(fd[k].values().astype(np.float64)[de[:-1] >= cs_ - 1e-9].sum())
            msum = float(fmc[k].values().astype(np.float64)[me[:-1] >= cs_ - 1e-9].sum())
            # exact reference: the table's method (start_masses.py) on the SOURCE files
            vu, eu = fdu[k].values().astype(np.float64), fdu[k].axis().edges()
            vm, em = src[k][0], src[k][2]
            dref = float(vu[eu[:-1] >= cs_ - 1e-9].sum())
            mref = float(vm[em[:-1] >= cs_ - 1e-9].sum())
            c_exact.append(max(abs(dsum - dref) / abs(dref), abs(msum - mref) / abs(mref)))
            c_print.append(max(abs(dsum / float(r["data_from_common_start"]) - 1),
                               abs(msum / float(r["mc_from_common_start"]) - 1)))
        else:
            r["data_cropped_first_edge_gev"] = ""
            if r["status"] == "both":
                t_bad.append([k, "status both but absent from data"])
    if len(rows) != len(mkeys) or {r["histogram"] for r in rows} != set(mkeys):
        t_bad.append(["table names differ from the MC names"])
    chk["table_vs_cropped_files"] = {"n_rows": len(rows), "n_mismatch": len(t_bad), "mismatches": t_bad,
                                     "pass": not t_bad}
    chk["c_integrals_from_common_start"] = {
        "n_checked": len(c_exact),
        "max_rel_diff_vs_table_method_on_source_files": max(c_exact),
        "max_rel_diff_vs_table_csv_text": max(c_print),
        "note": "the CSV prints 6 significant figures (start_masses.py fmt '.6g'), so the CSV text is checked to its "
                "printed precision (< 1e-5 relative) and the exact check (< 1e-9) uses the table's own method on the "
                "source files",
        "pass": max(c_exact) < 1e-9 and max(c_print) < 1e-5}
    if t_bad:
        (out / "checks.json").write_text(json.dumps({**res, "checks": chk}, indent=1, default=str) + "\n")
        raise SystemExit(f"STOP: {len(t_bad)} table mismatches, see checks.json")
    with open(out / TABLE_OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    # d. counts, names, widths, NaN/inf, zero bins
    def scan(f, ks):
        bad = []
        for k in ks:
            h = f[k]
            e = h.axis().edges()
            v = h.values()
            s = h.variances()
            if (len(v) == 0 or not np.all(np.diff(e) == BIN) or not np.all(np.isfinite(v)) or not np.all(np.isfinite(s))
                    or not np.allclose(e / BIN, np.round(e / BIN), atol=1e-9, rtol=0)):
                bad.append(k)
        return bad
    bd, bm = scan(fd, dkeys), scan(fmc, ckeys)
    first_pos_mc = sum(fmc[k].values()[0] > 0 for k in ckeys)
    first_pos_d = sum(fd[k].values()[0] > 0 for k in dkeys)
    chk["d_structure"] = {"n_data_cropped": len(dkeys), "n_mc_cropped": len(ckeys), "n_mc_source": len(mkeys),
                          "mc_names_equal_source": ckeys == mkeys, "data_names_subset_of_mc": set(dkeys) <= set(ckeys),
                          "n_shared": len(set(dkeys) & set(ckeys)), "n_mc_only": len(set(ckeys) - set(dkeys)),
                          "bad_data": bd, "bad_mc": bm, "first_bin_positive_data": first_pos_d,
                          "first_bin_positive_mc": first_pos_mc, "classes_data": sorted({fd[k].classname for k in dkeys}),
                          "classes_mc": sorted({fmc[k].classname for k in ckeys}),
                          "n_mc_ending_in_negative_bin": sum(fmc[k].values()[-1] < 0 for k in ckeys),
                          "pass": (len(dkeys) == 313 and len(ckeys) == 331 and ckeys == mkeys and not bd and not bm
                                   and set(dkeys) <= set(ckeys) and first_pos_mc == len(ckeys) and first_pos_d == len(dkeys))}

    # e. plain ROOT reader
    try:
        import ROOT
        ROOT.gROOT.SetBatch(True)
        ex = []
        rd, rm = ROOT.TFile.Open(str(a.data_cropped)), ROOT.TFile.Open(str(out / MC_OUT))
        okr = True
        for k in (EXAMPLES["dilepton"], EXAMPLES["lepton_jets"], "ROI_mass_e0e1m0m1_cat_2ex_2mx_0jx_0bx_width_10.0"):
            hm, hu = rm.Get(k), fmc[k]
            item = {"histogram": k, "mc_class": hm.ClassName(), "mc_nbins": hm.GetNbinsX(),
                    "mc_first_low_edge": hm.GetBinLowEdge(1), "mc_bin1_content": hm.GetBinContent(1),
                    "mc_bin1_error": hm.GetBinError(1), "mc_sumw2_n": hm.GetSumw2N()}
            okr &= (item["mc_nbins"] == len(hu.values()) and item["mc_first_low_edge"] == hu.axis().edges()[0]
                    and item["mc_bin1_content"] == hu.values()[0]
                    and math.isclose(item["mc_bin1_error"], math.sqrt(hu.variances()[0]), rel_tol=1e-12)
                    and item["mc_sumw2_n"] == len(hu.values()) + 2)
            hd = rd.Get(k)
            if hd:
                hdu = fd[k]
                item.update({"data_class": hd.ClassName(), "data_nbins": hd.GetNbinsX(),
                             "data_first_low_edge": hd.GetBinLowEdge(1), "data_bin1_content": hd.GetBinContent(1),
                             "data_bin1_error": hd.GetBinError(1)})
                okr &= (item["data_nbins"] == len(hdu.values()) and item["data_first_low_edge"] == hdu.axis().edges()[0]
                        and item["data_bin1_content"] == hdu.values()[0])
            ex.append(item)
        chk["e_root_reader"] = {"root_version": ROOT.gROOT.GetVersion(), "examples": ex, "pass": bool(okr)}
    except ImportError:
        chk["e_root_reader"] = {"root_version": None, "note": "PyROOT not available", "pass": None}

    # f. example plots
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    trow = {r["histogram"]: r for r in rows}
    pngs = []
    for tag, k in EXAMPLES.items():
        hdc, hmc = fd[k], fmc[k]
        de, dv = hdc.axis().edges(), hdc.values()
        me, mv, ms = hmc.axis().edges(), hmc.values(), hmc.variances()
        cs_ = float(trow[k]["common_start_gev"])
        fig, ax = plt.subplots(figsize=(7.2, 4.6), facecolor="#fcfcfb")
        ax.set_facecolor("#fcfcfb")
        ax.stairs(mv, me, color="#2a78d6", lw=1.4, label=f"MC, cropped ({me[0]:.0f}–{me[-1]:.0f} GeV)")
        c = 0.5 * (me[:-1] + me[1:])
        ax.fill_between(np.repeat(me, 2)[1:-1], np.repeat(mv - np.sqrt(ms), 2), np.repeat(mv + np.sqrt(ms), 2),
                        color="#2a78d6", alpha=0.25, lw=0, label="MC ± sqrt(variance)")
        ax.errorbar(0.5 * (de[:-1] + de[1:]), dv, yerr=np.sqrt(dv), fmt="o", ms=2.5, color="#0b0b0b", lw=0.8,
                    label=f"data, cropped ({de[0]:.0f}–{de[-1]:.0f} GeV)")
        ax.axvline(cs_, color="#eb6834", lw=1.2, ls="--", label=f"common start {cs_:.0f} GeV")
        ax.set_yscale("log")
        ax.set_xlim(min(de[0], me[0]) - 20, min(max(de[-1], me[-1]), 3000))
        ax.set_xlabel("mass [GeV]")
        ax.set_ylabel("events / 10 GeV")
        ax.set_title(f"{k}\n(cropped files; x axis shown up to 3 TeV)", fontsize=9, loc="left")
        ax.text(0.99, 0.70, "MC missing: QCD multijet, photon processes", transform=ax.transAxes, ha="right",
                fontsize=8, color="#52514e")
        ax.legend(fontsize=8, frameon=False)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        fig.tight_layout()
        p = out / f"example_{tag}.png"
        fig.savefig(p, dpi=130)
        plt.close(fig)
        pngs.append(p.name)
    chk["f_plots"] = pngs

    res["outputs"] = {MC_OUT: sha(out / MC_OUT), TABLE_OUT: sha(out / TABLE_OUT)}
    res["checks"] = chk
    for v in chk.values():
        if isinstance(v, dict) and v.get("pass") is not None:
            v["pass"] = bool(v["pass"])
    res["all_pass"] = all(v.get("pass") in (True, None) for v in chk.values() if isinstance(v, dict))
    (out / "checks.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps({k: (v["pass"] if isinstance(v, dict) and "pass" in v else v) for k, v in chk.items()}, default=str))
    print("b total removed content", chk["b_removed_by_cropping"]["total_removed_content"],
          "variance", chk["b_removed_by_cropping"]["total_removed_variance"])
    print("c", chk["c_integrals_from_common_start"]["max_rel_diff_vs_table_method_on_source_files"],
          chk["c_integrals_from_common_start"]["max_rel_diff_vs_table_csv_text"])
    print("all_pass", res["all_pass"])
    return 0 if res["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
