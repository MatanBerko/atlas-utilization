#!/usr/bin/env python
"""
Checks 1-7 for the MC nopeakcut build (14 Dec 2026). Read only: every input is
opened with uproot (read-only), and the 13 Dec reference is a node-local COPY.

  --ref      COPY of work/tails_rebuild_20261212/mc_build (13 Dec, 78 ROOT files)
  --control  <build>/peak_on   (the new code with peak removal ON)
  --nopeak   <build>/peak_off  (the new code with peak removal OFF = nopeakcut)
  --report   <build>/nopeakcut_mc_report.json (combined cuts = the 13 Dec start masses)

1. control vs 13 Dec: names, class, title, edges, contents (with flow), fSumw2,
   fEntries and the four fTsumw* statistics, all exactly equal; file SHA-256 too.
2. nopeakcut vs 13 Dec: every bin at or above the 13 Dec start mass (the
   combined peak mass of that name) is bit-identical (content and sum w^2,
   including the overflow); the 13 Dec bins below it are all zero.
3. per-process nopeakcut files summed (record order) == the summed nopeakcut file.
4. histogram names: added / missing vs 13 Dec, with the reason.
5. weighted content added below the old start, as a fraction of the 13 Dec total.
6. NaN / inf / negative variance; negative-content bins vs 13 Dec.
7. six overlay plots (log y).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import uproot

PFX, SFX = "ROI_", "_width_10.0"
STATS = ("fEntries", "fTsumw", "fTsumw2", "fTsumwx", "fTsumwx2")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load(path):
    out = {}
    with uproot.open(str(path)) as f:
        for k, cls in f.classnames().items():
            h = f[k]
            out[k.split(";")[0]] = {
                "class": cls, "title": h.member("fTitle"),
                "edges": np.asarray(h.axis().edges(), dtype=np.float64),
                "values": np.asarray(h.values(flow=True), dtype=np.float64),
                "sumw2": np.asarray(h.member("fSumw2"), dtype=np.float64),
                **{s: float(h.member(s)) for s in STATS}}
    return out


def files(d):
    return {p.name: p for p in sorted(Path(d).glob("*.root"))}


def main():
    ap = argparse.ArgumentParser()
    for x in ("ref", "control", "nopeak", "report", "out"):
        ap.add_argument(f"--{x}", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    rep = json.loads(Path(a.report).read_text())
    start = {PFX + n + SFX: c["peak_mass"] for n, c in rep["combined_cuts"].items()}
    order = [f"fullrun_record{r}_mc.root" for r in rep["record_order"]]
    summed = "fullrun_summedSM_mc.root"
    ref, ctl, nop = files(a.ref), files(a.control), files(a.nopeak)
    res = {}

    # ---- 1. control
    c1 = {"n_ref": len(ref), "n_control": len(ctl), "files_same_set": set(ref) == set(ctl), "bad": [],
          "n_histograms": 0, "n_bins": 0, "sha_identical": 0, "sha_different": []}
    for fn in sorted(ref):
        A, B = load(ref[fn]), load(ctl[fn])
        if set(A) != set(B):
            c1["bad"].append([fn, "names", sorted(set(A) ^ set(B))[:10]])
        for k in sorted(set(A) & set(B)):
            x, y = A[k], B[k]
            d = [f for f in ("class", "title") + STATS if x[f] != y[f]]
            d += [f for f in ("edges", "values", "sumw2") if not np.array_equal(x[f], y[f])]
            c1["n_histograms"] += 1
            c1["n_bins"] += len(x["values"])
            if d:
                c1["bad"].append([fn, k, d])
        if sha(ref[fn]) == sha(ctl[fn]):
            c1["sha_identical"] += 1
        else:
            c1["sha_different"].append(fn)
    c1["pass"] = c1["files_same_set"] and len(ref) == 78 and not c1["bad"]
    res["1_control"] = c1
    print("check 1", {k: v for k, v in c1.items() if k not in ("sha_different",)}, flush=True)

    # ---- 2, 4, 5, 6 per file
    c2 = {"bad": [], "ref_nonzero_below_start": [], "n_histograms": 0, "n_bins_above": 0, "n_bins_below": 0}
    c4 = {"summed": {}, "per_process": {}}
    c6 = {"nan_or_inf": [], "negative_variance": [], "neg_bins_nopeak": {}, "neg_bins_13dec": {}}
    frac_rows = []
    nop_loaded = {}
    for fn in [summed] + order:
        N = load(nop[fn]) if fn in nop else {}
        R = load(ref[fn]) if fn in ref else {}
        nop_loaded[fn] = N
        added, missing = sorted(set(N) - set(R)), sorted(set(R) - set(N))
        reasons = {}
        for k in added:
            e = N[k]["edges"]
            s = start[k]
            above = np.r_[False, e[:-1] >= s, True] if s is not None else np.zeros(len(e) + 1, bool)
            reasons[k] = {"start_13dec": s, "content_at_or_above_start": float(N[k]["values"][above].sum()),
                          "n_bins_filled_at_or_above_start": int(np.count_nonzero(N[k]["values"][above])),
                          "total": float(N[k]["values"].sum())}
        entry = {"n_13dec": len(R), "n_nopeakcut": len(N), "added": reasons, "missing": missing}
        if fn == summed:
            c4["summed"] = entry
        elif added or missing or fn not in nop:
            c4["per_process"][fn] = entry
        nb_n = nb_r = 0
        for k, h in N.items():
            v, w2 = h["values"], h["sumw2"]
            if not (np.all(np.isfinite(v)) and np.all(np.isfinite(w2))):
                c6["nan_or_inf"].append([fn, k])
            if np.any(w2 < 0):
                c6["negative_variance"].append([fn, k])
            nb_n += int(np.count_nonzero(v < 0))
        for k, h in R.items():
            nb_r += int(np.count_nonzero(h["values"] < 0))
        c6["neg_bins_nopeak"][fn] = nb_n
        c6["neg_bins_13dec"][fn] = nb_r
        for k in sorted(set(N) & set(R)):
            n, r = N[k], R[k]
            s = start[k]
            e = n["edges"]
            # flow layout: [underflow, bin_1..bin_n, overflow]; a bin is "above" if its low edge >= start
            above = np.r_[False, e[:-1] >= s, True]
            below = ~above
            c2["n_histograms"] += 1
            c2["n_bins_above"] += int(above.sum())
            c2["n_bins_below"] += int(below.sum())
            if not (np.array_equal(e, r["edges"]) and np.array_equal(n["values"][above], r["values"][above])
                    and np.array_equal(n["sumw2"][above], r["sumw2"][above])):
                c2["bad"].append([fn, k])
            if np.any(r["values"][below] != 0) or np.any(r["sumw2"][below] != 0):
                c2["ref_nonzero_below_start"].append([fn, k])
            tot_r = float(r["values"].sum())
            add = float(n["values"][below].sum())
            frac_rows.append({"file": fn, "histogram": k, "start_13dec_gev": s,
                              "first_filled_nopeak_gev": float(e[np.flatnonzero(n["values"][1:-1])[0]])
                              if np.any(n["values"][1:-1]) else None,
                              "sum_13dec": tot_r, "added_below_start": add,
                              "fraction_added": add / tot_r if tot_r else None})
    c2["pass"] = not c2["bad"] and not c2["ref_nonzero_below_start"]
    res["2_bins_at_or_above_start"] = c2
    print("check 2", {k: (v if not isinstance(v, list) else len(v)) for k, v in c2.items()}, flush=True)

    # ---- 3. per-process sum vs summed
    S = nop_loaded[summed]
    acc = {}
    for fn in order:
        for k, h in nop_loaded[fn].items():
            if k not in acc:
                acc[k] = [h["values"].copy(), h["sumw2"].copy()]
            else:
                acc[k][0] += h["values"]
                acc[k][1] += h["sumw2"]
    worst_rel, worst_abs, n_exact = 0.0, 0.0, 0
    for k in S:
        dv = np.abs(acc[k][0] - S[k]["values"])
        dw = np.abs(acc[k][1] - S[k]["sumw2"])
        scale = max(np.abs(S[k]["values"]).sum(), 1e-300)
        worst_abs = max(worst_abs, float(dv.max()), float(dw.max()))
        worst_rel = max(worst_rel, float(dv.max() / scale))
        n_exact += int(not dv.any() and not dw.any())
    c3 = {"names_equal": set(acc) == set(S), "n_histograms": len(S), "n_bit_exact": n_exact,
          "max_abs_diff": worst_abs, "max_diff_over_histogram_total": worst_rel,
          "pass": set(acc) == set(S) and worst_rel < 1e-12}
    res["3_per_process_sum"] = c3
    print("check 3", c3, flush=True)
    c4["pass_summed_names_unchanged"] = not c4["summed"]["added"] and not c4["summed"]["missing"]
    res["4_names"] = c4

    # ---- 5. fractions (summed file)
    fr = [r for r in frac_rows if r["file"] == summed and r["fraction_added"] is not None]
    f = np.array([r["fraction_added"] for r in fr])
    res["5_fraction_added_summed"] = {
        "n": len(f), "n_zero": int(np.sum(f == 0)), "min": float(f.min()), "median": float(np.median(f)),
        "mean": float(f.mean()), "p90": float(np.quantile(f, .9)), "max": float(f.max()),
        "bins": {lab: int(np.sum((f >= lo) & (f < hi))) for lab, lo, hi in
                 [("0", -1e-300, 1e-300), ("(0,1%)", 1e-300, .01), ("[1%,10%)", .01, .1), ("[10%,50%)", .1, .5),
                  ("[50%,100%)", .5, 1), ("[100%,1000%)", 1, 10), (">=1000%", 10, np.inf)]},
        "top10": sorted(fr, key=lambda r: -r["fraction_added"])[:10]}
    print("check 5", {k: v for k, v in res["5_fraction_added_summed"].items() if k != "top10"}, flush=True)
    with open(out / "fraction_added.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(frac_rows[0]))
        wr.writeheader()
        wr.writerows(frac_rows)

    # ---- 6.
    c6["total_neg_bins_nopeak"] = sum(c6["neg_bins_nopeak"].values())
    c6["total_neg_bins_13dec"] = sum(c6["neg_bins_13dec"].values())
    c6["neg_bins_summed"] = {"nopeak": c6["neg_bins_nopeak"][summed], "13dec": c6["neg_bins_13dec"][summed]}
    c6["pass"] = not c6["nan_or_inf"] and not c6["negative_variance"]
    res["6_values"] = c6
    print("check 6", {k: v for k, v in c6.items() if not isinstance(v, dict)}, c6["neg_bins_summed"], flush=True)

    res["all_pass"] = all([c1["pass"], c2["pass"], c3["pass"], c4["pass_summed_names_unchanged"], c6["pass"]])
    (out / "checks.json").write_text(json.dumps(res, indent=1, default=str) + "\n")

    # ---- 7. plots
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    R = load(ref[summed])
    largest = res["5_fraction_added_summed"]["top10"][0]["histogram"]
    picks = [largest, "ROI_mass_m0m1_cat_0ex_2mx_0jx_0bx_width_10.0", "ROI_mass_e0m0_cat_1ex_1mx_0jx_0bx_width_10.0",
             "ROI_mass_m0j0_cat_0ex_1mx_1jx_0bx_width_10.0", "ROI_mass_e0j0j1_cat_1ex_0mx_2jx_0bx_width_10.0"]
    fourl = [k for k in ("ROI_mass_e0e1m0m1_cat_2ex_2mx_0jx_0bx_width_10.0",
                         "ROI_mass_m0m1m2m3_cat_0ex_4mx_0jx_0bx_width_10.0",
                         "ROI_mass_e0e1e2e3_cat_4ex_0mx_0jx_0bx_width_10.0") if k in S]
    picks = [k for k in picks if k in S and k in R]
    picks = list(dict.fromkeys(picks))[:5] + fourl[:1]
    chosen = []
    for k in picks:
        e = S[k]["edges"]
        n, r = S[k]["values"][1:-1], R[k]["values"][1:-1]
        nz = np.flatnonzero(n)
        is4l = k in fourl
        lo, hi = (0, 500) if is4l else (max(e[nz[0]] - 50, 0), min(e[nz[-1] + 1] + 50, 10000))
        fig, ax = plt.subplots(figsize=(7, 4.2))
        ax.stairs(np.where(n > 0, n, np.nan), e, label="nopeakcut (14 Dec)", color="tab:red", lw=1.4)
        ax.stairs(np.where(r > 0, r, np.nan), e, label="13 Dec (peak removed)", color="black", lw=1.0, ls="--")
        if start[k] is not None:
            ax.axvline(start[k], color="grey", lw=0.8, ls=":", label=f"13 Dec start {start[k]:.0f} GeV")
        if is4l:
            for m, t in ((91.19, "Z"), (125.0, "H")):
                ax.axvline(m, color="tab:blue", lw=0.6, alpha=.5)
                ax.text(m, 0.95, t, transform=ax.get_xaxis_transform(), color="tab:blue", ha="center")
        ax.set_yscale("log")
        ax.set_xlim(lo, hi)
        ax.set_xlabel("invariant mass [GeV] (10 GeV bins)")
        ax.set_ylabel("weighted events / bin (16.393 fb$^{-1}$)")
        fa = next((x["fraction_added"] for x in fr if x["histogram"] == k), None)
        ax.set_title(f"summed SM MC: {k[len(PFX):-len(SFX)]}\nadded below old start: "
                     f"{100 * fa:.1f}% of the 13 Dec content" if fa is not None else k, fontsize=9)
        ax.legend(fontsize=8)
        fig.tight_layout()
        p = out / f"overlay_{k[len(PFX):-len(SFX)]}.png"
        fig.savefig(p, dpi=110)
        plt.close(fig)
        chosen.append(p.name)
    (out / "plots.json").write_text(json.dumps({"plots": chosen, "largest_change": largest}, indent=1) + "\n")
    print("all_pass", res["all_pass"], "plots", chosen, flush=True)
    return 0 if res["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
