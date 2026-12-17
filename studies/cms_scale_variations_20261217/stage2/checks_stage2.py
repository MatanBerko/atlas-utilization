#!/usr/bin/env python
"""Stage 2, step 4 of 4 (cluster part of the checks), for both versions x 4 variations.

  a) same files, histogram names, count, class, binning (0-10 TeV grid, same edges) and crop as the nominal
  b) same per-sample file list and format (TH1D in ROOT files, same CSV columns and rows)
  c) the 3 samples without scale weights are identical to the nominal (rebuilt AND delivered)
  d) the nominal rebuilt through the same new code equals the delivered nominal, every file, bit for bit
     in every number ROOT stores for a histogram (file bytes differ only by write date and file ID)
  e) sizes: per-sample total ratios, summed-histogram ratios, up/down opposite-direction fractions, flags
plus NaN/inf/negative-variance checks and comparison plots.

    python checks_stage2.py --builds DIR --ref-with DIR --ref-without DIR --out DIR [--smoke]
DIR layout of --builds: <V>/with_peakremoval/<V>/..., <V>/no_peakremoval/<V>/..., <V>/side/<V>/...
--ref-with holds MC/ and BumpNet/ (13 Dec), --ref-without holds MC_nopeakcut/ (14 Dec), with delivered names.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
import uproot

VARS = ["GEN_muR_20_muF_10", "GEN_muR_05_muF_10", "GEN_muR_10_muF_20", "GEN_muR_10_muF_05"]
NO_WEIGHT = ("40062", "71145", "74292")
MEMBERS = ("fEntries", "fTsumw", "fTsumw2", "fTsumwx", "fTsumwx2")
PLOT_NAMES = ["ROI_mass_m0j0_cat_0ex_1mx_1jx_0bx_width_10.0", "ROI_mass_e0j0_cat_1ex_0mx_1jx_0bx_width_10.0",
              "ROI_mass_j0j1_cat_0ex_1mx_2jx_0bx_width_10.0", "ROI_mass_e0m0_cat_1ex_1mx_0jx_0bx_width_10.0"]
FLAG = {"muR": 0.30, "muF": 0.15}   # |ratio - 1| above this is flagged for a look (not a failure)


def files_of(root: Path) -> dict:
    return {str(p.relative_to(root)): p for p in sorted(root.rglob("*"))
            if p.is_file() and p.name != "README.txt"}


def load(path: Path) -> dict:
    out = {}
    with uproot.open(path) as f:
        for k in f.keys(cycle=False):
            h = f[k]
            out[k] = {"cls": h.classname, "edges": np.asarray(h.axis().edges()),
                      "v": np.asarray(h.values(flow=True), float), "s": np.asarray(h.variances(flow=True), float),
                      "m": tuple(float(h.member(x)) for x in MEMBERS)}
    return out


def rid_of(name: str) -> str | None:
    i = name.find("-rec")
    return name[i + 4:].split("_")[0] if i >= 0 else None


def compare(a: dict, b: dict, full: bool) -> dict:
    only_a, only_b = sorted(set(a) - set(b)), sorted(set(b) - set(a))
    bad = []
    for k in sorted(set(a) & set(b)):
        x, y = a[k], b[k]
        if x["cls"] != y["cls"] or x["edges"].shape != y["edges"].shape or not np.array_equal(x["edges"], y["edges"]):
            bad.append([k, "class/edges"])
        elif full and not (np.array_equal(x["v"], y["v"]) and np.array_equal(x["s"], y["s"]) and x["m"] == y["m"]):
            bad.append([k, "content"])
    return {"n_a": len(a), "n_b": len(b), "only_a": only_a, "only_b": only_b, "differ": bad,
            "same": not (only_a or only_b or bad)}


def health(h: dict, mc: bool = True) -> list:
    """NaN/inf, negative variances; MC histograms must be TH1D (the data copy is TH1F, as delivered)."""
    issues = []
    for k, x in h.items():
        if not (np.all(np.isfinite(x["v"])) and np.all(np.isfinite(x["s"]))):
            issues.append([k, "nan/inf"])
        if np.any(x["s"] < 0):
            issues.append([k, "negative variance"])
        if mc and x["cls"] != "TH1D":
            issues.append([k, f"class {x['cls']}"])
    return issues


def grid_ok(h: dict) -> bool:
    return all(len(x["edges"]) == 1001 and x["edges"][0] == 0.0 and x["edges"][-1] == 10000.0
               and np.allclose(np.diff(x["edges"]), 10.0) for x in h.values())


def csv_rows(p: Path):
    with open(p, newline="") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def compare_dirs(vdir: Path, rdir: Path, full: bool, check_grid: bool) -> dict:
    fv, fr = files_of(vdir), files_of(rdir)
    res = {"only_variation": sorted(set(fv) - set(fr)), "only_nominal": sorted(set(fr) - set(fv)), "files": {}}
    ok = not (res["only_variation"] or res["only_nominal"])
    for rel in sorted(set(fv) & set(fr)):
        if rel.endswith(".root"):
            a, b = load(fv[rel]), load(fr[rel])
            c = compare(a, b, full)
            c["health"] = health(a, mc="_data_bumpnet" not in rel)
            if check_grid and "cropped" not in rel:
                c["grid_0_10TeV_10GeV"] = grid_ok(a)
                ok &= c["grid_0_10TeV_10GeV"]
            ok &= c["same"] and not c["health"]
            res["files"][rel] = {k: v for k, v in c.items() if v or k in ("same", "n_a", "n_b")}
        elif rel.endswith(".csv"):
            (ha, ra), (hb, rb) = csv_rows(fv[rel]), csv_rows(fr[rel])
            ka, kb = [r["histogram"] for r in ra], [r["histogram"] for r in rb]
            same_text = fv[rel].read_bytes() == fr[rel].read_bytes()
            cols_differ = sorted({c for x, y in zip(ra, rb) for c in ha if x.get(c) != y.get(c)})
            same = ha == hb and ka == kb and (same_text or not full)
            ok &= same
            res["files"][rel] = {"same_columns": ha == hb, "same_rows": ka == kb, "identical_text": same_text,
                                 "columns_with_different_values": cols_differ, "same": same}
        else:
            ok &= fv[rel].read_bytes() == fr[rel].read_bytes()
    res["pass"] = bool(ok)
    return res


def totals(p: Path) -> dict:
    with uproot.open(p) as f:
        return {k: np.asarray(f[k].values(), float) for k in f.keys(cycle=False)}


def per_sample_table(vroot: Path, nroot: Path, sub: str, build_reports: dict) -> list:
    rows = []
    for p in sorted((nroot / sub / "per_sample").glob("*.root")):
        rid = rid_of(p.name)
        nom = sum(v.sum() for v in totals(p).values())
        row = {"record": rid, "sample": p.name.split("-rec")[0].removeprefix("CMS_Run2016GH_MC-"),
               "nominal_total": nom}
        for v in VARS:
            q = vroot[v] / sub / "per_sample" / p.name
            t = sum(x.sum() for x in totals(q).values()) if q.exists() else float("nan")
            row[v] = t / nom if nom else float("nan")
        rows.append(row)
    return rows


def summed_stats(nfile: Path, vfiles: dict) -> dict:
    nom = totals(nfile)
    var = {v: totals(f) for v, f in vfiles.items()}
    out = {"per_histogram": {}, "pairs": {}}
    for k in sorted(nom):
        n = nom[k].sum()
        out["per_histogram"][k] = {"nominal": n, **{v: (var[v][k].sum() / n if n else None) for v in VARS}}
    allnom = np.concatenate([nom[k] for k in sorted(nom)])
    tot = allnom.sum()
    out["total_ratio"] = {v: float(np.concatenate([var[v][k] for k in sorted(nom)]).sum() / tot) for v in VARS}
    for lab, up, dn in (("muR", VARS[0], VARS[1]), ("muF", VARS[2], VARS[3])):
        u = np.concatenate([var[up][k] for k in sorted(nom)])
        d = np.concatenate([var[dn][k] for k in sorted(nom)])
        m = allnom > 0
        du, dd = u[m] - allnom[m], d[m] - allnom[m]
        both = (du != 0) & (dd != 0)
        rel = np.abs(np.concatenate([du, dd]) / np.concatenate([allnom[m], allnom[m]]))
        hist_opp = []
        for k in sorted(nom):
            n = nom[k].sum()
            if n:
                hist_opp.append((var[up][k].sum() - n) * (var[dn][k].sum() - n) < 0)
        out["pairs"][lab] = {
            "n_bins_nominal_positive": int(m.sum()),
            "fraction_bins_up_down_opposite": float(np.mean(np.sign(du[both]) != np.sign(dd[both]))),
            "fraction_histograms_up_down_opposite": float(np.mean(hist_opp)),
            "median_abs_bin_change": float(np.median(rel)),
            "p90_abs_bin_change": float(np.percentile(rel, 90)),
            "total_up": out["total_ratio"][up] - 1, "total_down": out["total_ratio"][dn] - 1}
    return out


def flags(rows: list, summed: dict) -> list:
    out = []
    for r in rows:
        for lab, (up, dn) in (("muR", VARS[:2]), ("muF", VARS[2:])):
            ru, rd = r[up] - 1, r[dn] - 1
            if r["record"] in NO_WEIGHT:
                continue
            if max(abs(ru), abs(rd)) > FLAG[lab]:
                out.append({"what": "sample", "record": r["record"], "sample": r["sample"], "pair": lab,
                            "up": ru, "down": rd, "why": f"|change| > {FLAG[lab]:.0%}"})
            if ru * rd > 0 and max(abs(ru), abs(rd)) > 0.01:
                out.append({"what": "sample", "record": r["record"], "sample": r["sample"], "pair": lab,
                            "up": ru, "down": rd, "why": "up and down move the same way"})
    for k, h in summed["per_histogram"].items():
        for lab, (up, dn) in (("muR", VARS[:2]), ("muF", VARS[2:])):
            if h[up] is None:
                continue
            ru, rd = h[up] - 1, h[dn] - 1
            if max(abs(ru), abs(rd)) > FLAG[lab]:
                out.append({"what": "summed histogram", "histogram": k, "nominal": h["nominal"], "pair": lab,
                            "up": ru, "down": rd, "why": f"|change| > {FLAG[lab]:.0%}"})
    return out


def plot(nfile: Path, vfiles: dict, name: str, title: str, out: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    style = {VARS[0]: ("muR x2", "#257de0", "-"), VARS[1]: ("muR x0.5", "#257de0", "--"),
             VARS[2]: ("muF x2", "#f47230", "-"), VARS[3]: ("muF x0.5", "#f47230", "--")}
    with uproot.open(nfile) as f:
        h = f[name]
        edges, v0 = h.axis().edges(), h.values()
    nz = np.nonzero(v0)[0]
    lo, hi = nz[0], nz[-1] + 1
    k = max(1, (hi - lo) // 60)
    def grp(v):
        v = v[lo:hi]; n = (len(v) // k) * k
        return v[:n].reshape(-1, k).sum(1)
    g0 = grp(v0)
    e = edges[lo:hi + 1][::k][: len(g0) + 1]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.5, 5.6), sharex=True,
                                 gridspec_kw={"height_ratios": [2.2, 1], "hspace": 0.06})
    a1.stairs(g0, e, color="#222222", lw=2, label="nominal")
    for var, (lab, col, ls) in style.items():
        with uproot.open(vfiles[var]) as f:
            g = grp(f[name].values())
        a1.stairs(g, e, color=col, lw=1.4, ls=ls, label=lab)
        with np.errstate(divide="ignore", invalid="ignore"):
            a2.stairs(np.where(g0 != 0, g / g0, np.nan), e, color=col, lw=1.4, ls=ls)
    a1.set_yscale("log"); a1.set_ylabel(f"events / {10*k:g} GeV")
    a1.set_title(title, fontsize=10, color="#222222", loc="left")
    a1.legend(frameon=False, fontsize=8, ncol=5, loc="upper right")
    a2.axhline(1, color="#6b6b6b", lw=0.8); a2.set_ylim(0.7, 1.3)
    a2.set_ylabel("variation / nominal"); a2.set_xlabel("invariant mass [GeV]")
    for ax in (a1, a2):
        ax.grid(color="#e6e6e6", lw=0.6); ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    fig.savefig(out, dpi=130, bbox_inches="tight"); plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser()
    for x in ("--builds", "--ref-with", "--ref-without", "--out"):
        ap.add_argument(x, required=True)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    B, out = Path(a.builds), Path(a.out)
    (out / "plots").mkdir(parents=True, exist_ok=True)
    refs = {"with": Path(a.ref_with), "without": Path(a.ref_without)}
    vers = {"with": ("with_peakremoval", "MC"), "without": ("no_peakremoval", "MC_nopeakcut")}
    res = {"smoke": a.smoke, "checks": {}}
    allpass = True
    for ver, (top, sub) in vers.items():
        nomdir = B / "nominal" / top / "nominal"
        # d) nominal rebuilt vs delivered nominal: every file, full content
        d = compare_dirs(nomdir, refs[ver], full=True, check_grid=True)
        res["checks"][f"d_{ver}_nominal_rebuilt_vs_delivered"] = d
        allpass &= d["pass"]
        vroot = {v: B / v / top / v for v in VARS}
        for v in VARS:
            # a + b) structure vs the delivered nominal (names, class, edges, file list, CSV rows/columns)
            s = compare_dirs(vroot[v], refs[ver], full=False, check_grid=True)
            res["checks"][f"ab_{ver}_{v}_structure_vs_delivered"] = s
            allpass &= s["pass"]
            # c) the samples without scale weights: identical to nominal (rebuilt and delivered)
            c = {}
            for p in sorted((vroot[v] / sub / "per_sample").glob("*.root")):
                if rid_of(p.name) in NO_WEIGHT:
                    hv = load(p)
                    c[rid_of(p.name)] = {
                        "vs_rebuilt_nominal": compare(hv, load(nomdir / sub / "per_sample" / p.name), True)["same"],
                        "vs_delivered_nominal": compare(hv, load(refs[ver] / sub / "per_sample" / p.name),
                                                        True)["same"]}
            okc = (len(c) == 3 or a.smoke) and all(x["vs_rebuilt_nominal"] and (x["vs_delivered_nominal"] or a.smoke)
                                                    for x in c.values())
            res["checks"][f"c_{ver}_{v}_no_weight_samples"] = {"samples": c, "pass": bool(okc)}
            allpass &= okc
        # e) sizes
        rows = per_sample_table(vroot, nomdir, sub, {})
        summed_name = next(p.name for p in (nomdir / sub).glob("*_mc.root"))
        sm = summed_stats(nomdir / sub / summed_name, {v: vroot[v] / sub / summed_name for v in VARS})
        fl = flags(rows, sm)
        res["checks"][f"e_{ver}_sizes"] = {k: sm[k] for k in ("total_ratio", "pairs")} | {"n_flags": len(fl)}
        with open(out / f"per_sample_totals_{ver}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["record", "sample", "nominal_total"] + VARS)
            w.writeheader()
            for r in rows:
                w.writerow({k: (f"{x:.6g}" if isinstance(x, float) else x) for k, x in r.items()})
        with open(out / f"summed_histogram_ratios_{ver}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["histogram", "nominal_total"] + VARS)
            for k, h in sm["per_histogram"].items():
                w.writerow([k, f"{h['nominal']:.6g}"] + [("" if h[v] is None else f"{h[v]:.6g}") for v in VARS])
        (out / f"flags_{ver}.json").write_text(json.dumps(fl, indent=1, default=float) + "\n")
        names = [n for n in PLOT_NAMES if n in sm["per_histogram"]]
        if len(names) < 4:
            names += [k for k, _ in sorted(sm["per_histogram"].items(), key=lambda kv: -kv[1]["nominal"])
                      if k not in names][: 4 - len(names)]
        for n in names:
            short = n.removeprefix("ROI_mass_").removesuffix("_width_10.0")
            plot(nomdir / sub / summed_name, {v: vroot[v] / sub / summed_name for v in VARS}, n,
                 f"summed MC, {short} ({'with' if ver == 'with' else 'no'} peak removal)",
                 out / "plots" / f"{ver}_peakremoval_{short}.png")
    res["all_pass"] = bool(allpass)
    (out / "checks.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    brief = {k: v.get("pass", None) if isinstance(v, dict) else v for k, v in res["checks"].items()}
    print(json.dumps(brief, indent=1))
    for ver in vers:
        print(ver, json.dumps(res["checks"][f"e_{ver}_sizes"], indent=1, default=float))
    print("ALL PASS" if allpass else "SOME CHECK FAILED")
    return 0 if allpass else 1


if __name__ == "__main__":
    raise SystemExit(main())
