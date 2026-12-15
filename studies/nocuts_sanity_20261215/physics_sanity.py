#!/usr/bin/env python
"""
Check 5, physics sanity of the "no cuts" build (15 Dec 2026). Read only.

For the two-lepton masses with no other object (mumu: m0m1 cat 0ex_2mx_0jx_0bx; ee: e0e1 cat 2ex_0mx_0jx_0bx) and
the four-lepton masses (4e: e0e1e2e3 cat 4ex_0mx; 4mu: m0m1m2m3 cat 0ex_4mx; 2e2mu: e0e1m0m1 cat 2ex_2mx; no other
objects), and their sum (4l, made here by adding the three; there is no such histogram in the files):
  - a table per 10 GeV bin, 70-200 GeV: data, total MC (+- MC stat), the Higgs (125 GeV) samples, other MC;
  - Z peak: the highest bin in 60-120 GeV (low edge, content) in data and MC; data/MC in 80-100 GeV;
  - 120-130 GeV of each four-lepton histogram: expected Higgs s, expected other background b, observed data, and the
    rough expected significance Z = sqrt(2[(s+b) ln(1+s/b) - s]) from s and b (expected, not a measurement);
  - overlay plots: data points, stacked MC by group with the Higgs separate.

Higgs samples = every MC sample whose name contains M125 / M-125 (listed in the output).

    python physics_sanity.py --data DATA_uncropped.root --mc-dir MC_DIR --build-report fullrun_build_report.json \
        --out OUT [--compare-data 13Dec_data.root --compare-mc 13Dec_summed.root]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path

import numpy as np
import uproot

H = {"mumu": "ROI_mass_m0m1_cat_0ex_2mx_0jx_0bx_width_10.0",
     "ee": "ROI_mass_e0e1_cat_2ex_0mx_0jx_0bx_width_10.0",
     "4e": "ROI_mass_e0e1e2e3_cat_4ex_0mx_0jx_0bx_width_10.0",
     "4mu": "ROI_mass_m0m1m2m3_cat_0ex_4mx_0jx_0bx_width_10.0",
     "2e2mu": "ROI_mass_e0e1m0m1_cat_2ex_2mx_0jx_0bx_width_10.0"}
FOURL = ("4e", "4mu", "2e2mu")
LABEL = {"mumu": "μμ (no other objects)", "ee": "ee (no other objects)", "4e": "4e", "4mu": "4μ",
         "2e2mu": "2e2μ", "4l": "4ℓ = 4e + 4μ + 2e2μ (sum made here)"}
HIGGS = re.compile(r"M-?125")
GROUPS = [  # (group, regex on physics_short), first match wins; Higgs handled separately
    ("Z/γ*+jets (DY)", re.compile(r"^DYJets")),
    ("ZZ, WZ, WW, triboson", re.compile(r"^(ZZ|WZ|WW|WpWp|WWW|WWZ|WZZ|ZZZ)")),
    ("tt̄, single top, tt̄+X, tZq", re.compile(r"^(TT|ST_|tZq|TTTT)")),
    ("W+jets, Z→νν+jets", re.compile(r"^(WJets|ZJetsToNuNu)")),
]
COLORS = {"Z/γ*+jets (DY)": "#5b9bd5", "ZZ, WZ, WW, triboson": "#70ad47", "tt̄, single top, tt̄+X, tZq": "#ffc000",
          "W+jets, Z→νν+jets": "#a5a5a5", "other": "#c9c9c9", "Higgs (125 GeV)": "#e8473b"}


def zsig(s, b):
    if s <= 0 or b <= 0:
        return None
    return math.sqrt(2 * ((s + b) * math.log(1 + s / b) - s))


def read(path, names):
    out = {}
    with uproot.open(path) as f:
        keys = {k.split(";")[0] for k in f.keys()}
        for n in names:
            if n in keys:
                h = f[n]
                v2 = h.variances()
                out[n] = (np.asarray(h.values(), float), np.asarray(v2 if v2 is not None else h.values(), float),
                          np.asarray(h.axis().edges(), float))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--mc-dir", required=True)
    ap.add_argument("--build-report", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--compare-data", default=None, help="13 Dec data (Z cut + peak removal on), for the plots")
    ap.add_argument("--compare-mc", default=None, help="13 Dec summed MC, for the plots")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    rep = json.loads(Path(a.build_report).read_text())
    short = {rid: v["physics_short"] for rid, v in rep["samples"].items()}
    higgs = sorted((rid for rid, s in short.items() if HIGGS.search(s)), key=int)

    def group(rid):
        if rid in higgs:
            return "Higgs (125 GeV)"
        for g, rx in GROUPS:
            if rx.search(short[rid]):
                return g
        return "other"

    names = list(H.values())
    data = read(a.data, names)
    mc_dir = Path(a.mc_dir)
    summed = read(mc_dir / "fullrun_summedSM_mc.root", names)
    per = {}
    for rid in sorted(short, key=int):
        p = mc_dir / f"fullrun_record{rid}_mc.root"
        if p.exists():
            per[rid] = read(p, names)
    edges = next(iter(summed.values()))[2]
    nb = len(edges) - 1
    z = np.zeros(nb)

    def comp(tag):
        n = H[tag]
        tot = summed[n][0] if n in summed else z.copy()
        var = summed[n][1] if n in summed else z.copy()
        hig = sum((per[r][n][0] for r in higgs if r in per and n in per[r]), z.copy())
        by_group = {}
        for r in per:
            if n in per[r]:
                by_group[group(r)] = by_group.get(group(r), z.copy()) + per[r][n][0]
        by_sample_h = {f"{r} {short[r]}": per[r][n][0] for r in higgs if r in per and n in per[r]}
        dat = data[n][0] if n in data else None
        return {"tot": tot, "var": var, "higgs": hig, "groups": by_group, "higgs_samples": by_sample_h, "data": dat}

    C = {t: comp(t) for t in H}
    # the 4l sum (data: only the histograms that exist in the data file)
    C["4l"] = {k: sum((C[t][k] for t in FOURL), z.copy()) for k in ("tot", "var", "higgs")}
    C["4l"]["groups"] = {}
    for t in FOURL:
        for g, v in C[t]["groups"].items():
            C["4l"]["groups"][g] = C["4l"]["groups"].get(g, z.copy()) + v
    C["4l"]["higgs_samples"] = {}
    have = [t for t in FOURL if C[t]["data"] is not None]
    C["4l"]["data"] = sum((C[t]["data"] for t in have), z.copy()) if have else None
    C["4l"]["data_note"] = f"data = sum of {have} only (the others are not in the data file)"

    lo = edges[:-1]
    sel = (lo >= 70) & (lo < 200)
    res = {"higgs_samples": {r: short[r] for r in higgs}, "histograms": {t: H.get(t, "sum of 4e+4mu+2e2mu")
                                                                        for t in C},
           "in_data_file": {t: (H[t] in data) for t in H}, "in_mc_file": {t: (H[t] in summed) for t in H},
           "tables": {}, "z_peak": {}, "higgs_120_130": {}}
    rows = []
    for t, c in C.items():
        tab = []
        for i in np.flatnonzero(sel):
            r = {"histogram": t, "bin_gev": f"{lo[i]:.0f}-{lo[i] + 10:.0f}",
                 "data": None if c["data"] is None else float(c["data"][i]),
                 "mc_total": float(c["tot"][i]), "mc_stat_err": float(math.sqrt(max(c["var"][i], 0))),
                 "mc_higgs": float(c["higgs"][i]), "mc_other": float(c["tot"][i] - c["higgs"][i])}
            tab.append(r)
            rows.append(r)
        res["tables"][t] = tab
        # Z peak (dileptons and 4l: highest bin in 60-120 GeV)
        w = (lo >= 60) & (lo < 120)
        zp = {}
        for lab, arr in (("mc", c["tot"]), ("data", c["data"])):
            if arr is None:
                zp[lab] = None
                continue
            i = np.flatnonzero(w)[np.argmax(arr[w])]
            zp[lab] = {"peak_bin_gev": f"{lo[i]:.0f}-{lo[i] + 10:.0f}", "height": float(arr[i])}
        w2 = (lo >= 80) & (lo < 100)
        m, d = float(c["tot"][w2].sum()), (None if c["data"] is None else float(c["data"][w2].sum()))
        zp["window_80_100"] = {"mc": m, "mc_stat_err": float(math.sqrt(max(c["var"][w2].sum(), 0))), "data": d,
                               "data_over_mc": (d / m if (d is not None and m) else None)}
        res["z_peak"][t] = zp
        if t in FOURL or t == "4l":
            i = int(np.flatnonzero(lo == 120)[0])
            s, tot = float(c["higgs"][i]), float(c["tot"][i])
            b = tot - s
            res["higgs_120_130"][t] = {
                "expected_higgs_s": s, "expected_other_b": b, "mc_total": tot,
                "mc_stat_err": float(math.sqrt(max(c["var"][i], 0))),
                "observed_data": None if c["data"] is None else float(c["data"][i]),
                "rough_expected_Z": zsig(s, b),
                "higgs_by_sample": {k: float(v[i]) for k, v in c["higgs_samples"].items() if v[i] != 0}}
    with open(out / "physics_tables_70_200.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    (out / "physics_sanity.json").write_text(json.dumps(res, indent=1, default=str) + "\n")

    # ---- plots
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cmp_d = read(a.compare_data, names) if a.compare_data else {}
    cmp_m = read(a.compare_mc, names) if a.compare_mc else {}
    order = [g for g, _ in GROUPS] + ["other"]
    pngs = []
    for t, c in C.items():
        dilep = t in ("mumu", "ee")
        for logy in ((True,) if dilep else (False, True)):
            x0, x1 = (0, 300) if dilep else (50, 300)
            m = (lo >= x0) & (lo < x1)
            e = np.r_[lo[m], lo[m][-1] + 10]
            fig, ax = plt.subplots(figsize=(9.6, 4.8), facecolor="white")
            bottom = np.zeros(m.sum())
            for g in [g for g in order if g in c["groups"]] + ["Higgs (125 GeV)"]:
                v = c["higgs"][m] if g == "Higgs (125 GeV)" else c["groups"][g][m]
                if g != "Higgs (125 GeV)" and not np.any(v):
                    continue
                ax.stairs(bottom + v, e, baseline=bottom, fill=True, color=COLORS[g], label=g, lw=0)
                bottom = bottom + v
            ax.stairs(c["tot"][m], e, color="#333333", lw=0.8)
            err = np.sqrt(np.clip(c["var"][m], 0, None))
            ax.fill_between(np.repeat(e, 2)[1:-1], np.repeat(c["tot"][m] - err, 2), np.repeat(c["tot"][m] + err, 2),
                            facecolor="none", hatch="////", edgecolor="#555555", lw=0, label="MC stat. unc.")
            if c["data"] is not None:
                dv = c["data"][m]
                ctr = 0.5 * (e[:-1] + e[1:])
                k = dv > 0 if logy else np.ones_like(dv, bool)
                ax.errorbar(ctr[k], dv[k], yerr=np.sqrt(dv[k]), fmt="o", ms=3, color="black", lw=0.9,
                            label="data 2016 G+H, 16.4 fb⁻¹" + (" (2e2μ only)" if t == "4l" else ""))
            if H.get(t) in cmp_m:
                cm = cmp_m[H[t]][0][m]
                ax.stairs(cm, e, color="#1f4e79", lw=1.0, ls="--", label="13 Dec MC (Z cut + peak removal)")
            for xv in (91.19, 125.0):
                ax.axvline(xv, color="#888888", lw=0.6, ls=":")
            ax.set_xlim(x0, x1)
            if logy:
                ax.set_yscale("log")
                pos = c["tot"][m][c["tot"][m] > 0]
                ax.set_ylim(max(pos.min() * 0.3, 1e-3) if pos.size else 1e-3, None)
            else:
                ax.set_ylim(0, None)
            ax.set_xlabel("invariant mass [GeV]")
            ax.set_ylabel("events / 10 GeV")
            ax.set_title(f"{LABEL[t]}: no Z cut, no peak removal\n{H.get(t, '')}", fontsize=9, loc="left")
            ax.legend(fontsize=7, frameon=False, ncol=1, loc="upper left", bbox_to_anchor=(1.01, 1.0))
            for s_ in ("top", "right"):
                ax.spines[s_].set_visible(False)
            fig.tight_layout()
            p = out / f"overlay_{t}{'_log' if (logy and not dilep) else ''}.png"
            fig.savefig(p, dpi=120)
            plt.close(fig)
            pngs.append(p.name)
    res["plots"] = pngs
    (out / "physics_sanity.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k not in ("tables",)}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
