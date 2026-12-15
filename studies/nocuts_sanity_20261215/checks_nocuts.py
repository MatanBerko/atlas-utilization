#!/usr/bin/env python
"""
Checks 1-4 for the "no cuts" sanity build (15 Dec 2026). Read only: every input
is opened with uproot (read-only); all inputs are node-local COPIES.

  --ref-data    COPY of work/tails_rebuild_20261212/data_build (13 Dec data)
  --ref-mc      COPY of work/tails_rebuild_20261212/mc_build   (13 Dec MC, 78 files)
  --ref-nopeak  COPY of work/mc_nopeakcut_20261214/build/peak_off (14 Dec nopeakcut MC, 78 files)
  --data        folder with zcut_on_peak_on/, zcut_on_peak_off/, zcut_off_peak_off/ (data builds)
  --mc          the same for the MC builds (nocuts_build_mc.py output)
  --out         new folder for checks.json and the CSV lists

1. control (Z cut ON, peak removal ON) vs 13 Dec: data (uncropped and cropped)
   and all 78 MC files: names, class, title, edges, contents with flow, fSumw2,
   fEntries, fTsumw, fTsumw2, fTsumwx, fTsumwx2 all exactly equal. File bytes:
   SHA-256 compared; every differing byte classified (ROOT write date, file UUID,
   top-directory record, other).
2. MC with only the Z cut ON (peak removal OFF) vs the 14 Dec nopeakcut MC: as 1.
3. both OFF vs Z on / peak off, data (uncropped) and all MC files: every bin
   whose low edge is >= 110 GeV (and the overflow) equal exactly, content and
   sum w^2. Below 110 GeV: which histograms changed; every changed one must
   have a same-flavour lepton pair (ee or mumu) in its mass combination;
   histograms without such a pair must be identical everywhere.
4. both OFF: per-process MC files sum to the summed MC; no NaN/inf/negative
   variance (data and MC); names vs 13 Dec, each added name with its reason.
"""
from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
import os
import re
from collections import Counter
from pathlib import Path

import numpy as np
import uproot

STATS = ("fEntries", "fTsumw", "fTsumw2", "fTsumwx", "fTsumwx2")
Z_CUT = 110.0
OBJ = re.compile(r"^ROI_mass_([a-z0-9]+)_cat_")
SETS = ("zcut_on_peak_on", "zcut_on_peak_off", "zcut_off_peak_off")
DATA_FILES = ("fullrun_bumpnet.root", "fullrun_bumpnet_cropped.root")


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
            s2 = h.member("fSumw2")
            out[k.split(";")[0]] = {
                "class": cls, "title": h.member("fTitle"),
                "edges": np.asarray(h.axis().edges(), dtype=np.float64),
                "values": np.asarray(h.values(flow=True), dtype=np.float64),
                "sumw2": np.asarray(s2, dtype=np.float64),
                **{s: float(h.member(s)) for s in STATS}}
    return out


def same_flavour_pair(name: str) -> bool:
    """The data path's rule (_dilepton_flavor): >= 2 electrons or >= 2 muons in the mass combination."""
    objs = re.findall(r"([emjb])\d+", OBJ.match(name).group(1))
    return objs.count("e") >= 2 or objs.count("m") >= 2


# ---- byte classification (as studies/mc_nopeakcut_20261214/byte_diff_check.py; dates 12-15 Dec 2026)
def _dt(v):
    return ((v >> 26) + 1995, (v >> 22) & 15, (v >> 17) & 31, (v >> 12) & 31, (v >> 6) & 63, v & 63)


def _ok_date(t):
    return t[0] == 2026 and t[1] == 12 and 12 <= t[2] <= 15 and t[3] < 24 and t[4] < 60 and t[5] < 60


def classify_bytes(rp, cp):
    a, b = open(rp, "rb").read(), open(cp, "rb").read()
    if len(a) != len(b):
        return {"size_differs": [len(a), len(b)]}
    with uproot.open(rp) as f:
        top = f.file._fBEGIN + f.file._fNbytesName
    cnt, other = Counter(), []
    d = np.flatnonzero(np.frombuffer(a, np.uint8) != np.frombuffer(b, np.uint8))
    for i in map(int, d):
        if any(w >= 0 and _ok_date(_dt(int.from_bytes(a[w:w + 4], "big")))
               and _ok_date(_dt(int.from_bytes(b[w:w + 4], "big"))) for w in range(i - 3, i + 1)):
            cnt["write date"] += 1
        elif 45 <= i < 63:
            cnt["file UUID"] += 1
        elif top <= i < top + 64:
            cnt["top directory record"] += 1
        else:
            cnt["other"] += 1
            if len(other) < 20:
                other.append([i, a[max(0, i - 12):i + 6].hex(), b[max(0, i - 12):i + 6].hex()])
    return {"counts": dict(cnt), "other_examples": other}


def compare_full(ref_path, new_path, bytes_too=True):
    """Everything in every histogram exactly equal; returns (bad list, n_hist, n_bins, sha_equal, bytes)."""
    A, B = load(ref_path), load(new_path)
    bad = []
    if set(A) != set(B):
        bad.append(["names", sorted(set(A) ^ set(B))[:10]])
    nb = 0
    for k in sorted(set(A) & set(B)):
        x, y = A[k], B[k]
        d = [f for f in ("class", "title") + STATS if x[f] != y[f]]
        d += [f for f in ("edges", "values", "sumw2") if not np.array_equal(x[f], y[f])]
        nb += len(x["values"])
        if d:
            bad.append([k, d])
    same = sha(ref_path) == sha(new_path)
    byt = None if (same or not bytes_too) else classify_bytes(ref_path, new_path)
    return bad, len(set(A) & set(B)), nb, same, byt


def full_check(pairs, expect_n):
    """pairs: list of (label, ref_path, new_path or None)."""
    c = {"n_files": 0, "n_histograms": 0, "n_bins": 0, "bad": [], "missing_files": [], "sha_identical": 0,
         "sha_different": 0, "byte_classes": Counter(), "byte_other_examples": [], "size_differs": []}
    for label, rp, np_ in pairs:
        if np_ is None or not Path(np_).exists():
            c["missing_files"].append(label)
            continue
        bad, nh, nb, same, byt = compare_full(rp, np_)
        c["n_files"] += 1
        c["n_histograms"] += nh
        c["n_bins"] += nb
        c["bad"] += [[label] + b for b in bad]
        c["sha_identical" if same else "sha_different"] += 1
        if byt:
            if "size_differs" in byt:
                c["size_differs"].append([label] + byt["size_differs"])
            else:
                c["byte_classes"].update(byt["counts"])
                c["byte_other_examples"] += [[label] + o for o in byt["other_examples"]][:5]
    c["byte_classes"] = dict(c["byte_classes"])
    c["pass"] = (not c["bad"] and not c["missing_files"] and c["n_files"] == expect_n)
    c["bytes_only_dates_ids"] = not c["size_differs"] and not c["byte_classes"].get("other", 0)
    return c


def mc_files(d):
    return {p.name: p for p in sorted(Path(d).glob("*.root"))}


def main():
    ap = argparse.ArgumentParser()
    for x in ("ref-data", "ref-mc", "ref-nopeak", "data", "mc", "out"):
        ap.add_argument(f"--{x}", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    D = {s: Path(a.data) / s for s in SETS}
    M = {s: Path(a.mc) / s for s in SETS}
    ref_mc, ref_np = mc_files(a.ref_mc), mc_files(a.ref_nopeak)
    summed = "fullrun_summedSM_mc.root"
    res = {}

    # ---- 1. control vs 13 Dec
    pairs = [(f"data/{f}", Path(a.ref_data) / f, D["zcut_on_peak_on"] / f) for f in DATA_FILES]
    c1d = full_check(pairs, 2)
    c1m = full_check([(f"mc/{fn}", p, M["zcut_on_peak_on"] / fn) for fn, p in ref_mc.items()], 78)
    extra = sorted(set(mc_files(M["zcut_on_peak_on"])) - set(ref_mc))
    c1m["extra_files_in_new"] = extra
    c1m["pass"] = c1m["pass"] and not extra and len(ref_mc) == 78
    res["1_control_vs_13dec"] = {"data": c1d, "mc": c1m, "pass": c1d["pass"] and c1m["pass"]}
    print("check 1 data", {k: v for k, v in c1d.items() if k != "byte_other_examples"}, flush=True)
    print("check 1 mc", {k: v for k, v in c1m.items() if k != "byte_other_examples"}, flush=True)

    # ---- 2. Z on / peak off vs 14 Dec nopeakcut
    c2 = full_check([(f"mc/{fn}", p, M["zcut_on_peak_off"] / fn) for fn, p in ref_np.items()], 78)
    extra = sorted(set(mc_files(M["zcut_on_peak_off"])) - set(ref_np))
    c2["extra_files_in_new"] = extra
    c2["pass"] = c2["pass"] and not extra and len(ref_np) == 78
    res["2_zon_peakoff_vs_14dec_nopeakcut"] = c2
    print("check 2", {k: v for k, v in c2.items() if k != "byte_other_examples"}, flush=True)

    # ---- 3. both off vs Z on / peak off
    rows3 = []

    def check3(label, pa, pb):
        A, B = load(pa), load(pb)        # A = Z on / peak off, B = both off
        r = {"file": label, "n_a": len(A), "n_b": len(B), "added": [], "missing": sorted(set(A) - set(B)),
             "bad_above": [], "changed_below": [], "changed_no_sf_pair": [], "n_bins_above_compared": 0}
        for k in sorted(set(B) - set(A)):
            e = B[k]["edges"]
            above = np.r_[False, e[:-1] >= Z_CUT, True]
            r["added"].append({"histogram": k, "same_flavour_pair": same_flavour_pair(k),
                               "content_at_or_above_110": float(B[k]["values"][above].sum()),
                               "total": float(B[k]["values"].sum())})
        for k in sorted(set(A) & set(B)):
            x, y = A[k], B[k]
            if not np.array_equal(x["edges"], y["edges"]):
                r["bad_above"].append([k, "edges"])
                continue
            e = x["edges"]
            above = np.r_[False, e[:-1] >= Z_CUT, True]          # flow layout: [under, bins..., over]
            below = ~above
            has_w2 = x["sumw2"].size and y["sumw2"].size
            ok_above = (np.array_equal(x["values"][above], y["values"][above])
                        and (not has_w2 or np.array_equal(x["sumw2"][above], y["sumw2"][above])))
            r["n_bins_above_compared"] += int(above.sum())
            if not ok_above:
                r["bad_above"].append([k, "bins >= 110 GeV differ"])
            ch_below = (not np.array_equal(x["values"][below], y["values"][below])
                        or (has_w2 and not np.array_equal(x["sumw2"][below], y["sumw2"][below])))
            sf = same_flavour_pair(k)
            if ch_below:
                r["changed_below"].append(k)
                rows3.append({"file": label, "histogram": k, "same_flavour_pair": sf,
                              "content_below_110_before": float(x["values"][below].sum()),
                              "content_below_110_after": float(y["values"][below].sum())})
            if not sf and (ch_below or not ok_above):
                r["changed_no_sf_pair"].append(k)
        r["n_changed_below"] = len(r["changed_below"])
        r["pass"] = (not r["bad_above"] and not r["changed_no_sf_pair"] and not r["missing"]
                     and all(x["same_flavour_pair"] and x["content_at_or_above_110"] == 0 for x in r["added"]))
        return r

    c3 = {"data": check3("data/fullrun_bumpnet.root", D["zcut_on_peak_off"] / DATA_FILES[0],
                         D["zcut_off_peak_off"] / DATA_FILES[0])}
    a_files, b_files = mc_files(M["zcut_on_peak_off"]), mc_files(M["zcut_off_peak_off"])
    per = [check3(f"mc/{fn}", a_files[fn], b_files[fn]) for fn in sorted(set(a_files) & set(b_files))]
    c3["mc_summed"] = next(r for r in per if r["file"] == f"mc/{summed}")
    c3["mc_files_only_in_one"] = sorted(set(a_files) ^ set(b_files))
    c3["mc_per_process"] = {
        "n_files": len(per) - 1,
        "n_histograms_changed_below_110": sum(r["n_changed_below"] for r in per if r["file"] != f"mc/{summed}"),
        "n_bins_above_compared": sum(r["n_bins_above_compared"] for r in per),
        "bad_above": [[r["file"]] + b for r in per for b in r["bad_above"]],
        "changed_no_sf_pair": [[r["file"], k] for r in per for k in r["changed_no_sf_pair"]],
        "added": {r["file"]: r["added"] for r in per if r["added"]},
        "missing": {r["file"]: r["missing"] for r in per if r["missing"]},
        "pass": all(r["pass"] for r in per)}
    sf_total = {"data": sum(same_flavour_pair(k) for k in load(D["zcut_off_peak_off"] / DATA_FILES[0])),
                "mc_summed": sum(same_flavour_pair(k) for k in load(M["zcut_off_peak_off"] / summed))}
    c3["n_histograms_with_same_flavour_pair"] = sf_total
    c3["pass"] = c3["data"]["pass"] and c3["mc_per_process"]["pass"] and not c3["mc_files_only_in_one"]
    res["3_bothoff_vs_zon_peakoff"] = {k: v for k, v in c3.items()}
    with open(out / "check3_changed_below_110.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["file", "histogram", "same_flavour_pair",
                                          "content_below_110_before", "content_below_110_after"])
        w.writeheader()
        w.writerows(rows3)
    print("check 3 data", {k: (len(v) if isinstance(v, list) else v) for k, v in c3["data"].items()}, flush=True)
    print("check 3 mc summed", {k: (len(v) if isinstance(v, list) else v) for k, v in c3["mc_summed"].items()},
          flush=True)
    print("check 3 mc per process", {k: (len(v) if isinstance(v, (list, dict)) else v)
                                     for k, v in c3["mc_per_process"].items()}, "sf", sf_total, flush=True)

    # ---- 4. both off: sums, NaN/inf/negative variance, names vs 13 Dec
    B = {fn: load(p) for fn, p in b_files.items()}
    S = B[summed]
    acc = {}
    for fn, hs in B.items():
        if fn == summed:
            continue
        for k, h in hs.items():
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
    c4a = {"n_per_process_files": len(B) - 1, "names_equal": set(acc) == set(S), "n_histograms": len(S),
           "n_bit_exact": n_exact, "max_abs_diff": worst_abs, "max_diff_over_histogram_total": worst_rel,
           "pass": set(acc) == set(S) and worst_rel < 1e-12}
    Dd = load(D["zcut_off_peak_off"] / DATA_FILES[0])
    Dc = load(D["zcut_off_peak_off"] / DATA_FILES[1])
    bad_num = {"nan_or_inf": [], "negative_variance": []}
    neg_bins = {}
    for fn, hs in list(B.items()) + [("data/" + DATA_FILES[0], Dd), ("data/" + DATA_FILES[1], Dc)]:
        nb = 0
        for k, h in hs.items():
            if not (np.all(np.isfinite(h["values"])) and np.all(np.isfinite(h["sumw2"]))):
                bad_num["nan_or_inf"].append([fn, k])
            if np.any(h["sumw2"] < 0):
                bad_num["negative_variance"].append([fn, k])
            nb += int(np.count_nonzero(h["values"] < 0))
        neg_bins[fn] = nb
    c4b = {**bad_num, "negative_content_bins_summed_mc": neg_bins[summed],
           "negative_content_bins_all_mc": sum(v for k, v in neg_bins.items() if not k.startswith("data/")),
           "negative_content_bins_data": neg_bins["data/" + DATA_FILES[0]],
           "classes_data": sorted({h["class"] for h in Dd.values()}),
           "classes_mc": sorted({h["class"] for hs in B.values() for h in hs.values()}),
           "pass": not bad_num["nan_or_inf"] and not bad_num["negative_variance"]}

    # names vs 13 Dec, with reasons
    A_np = {fn: set(load(p)) for fn, p in a_files.items()}          # Z on / peak off (this run)
    def reasons(new_names, ref13, zon_poff):
        added = {}
        for k in sorted(new_names - ref13):
            if k in zon_poff:
                added[k] = "on 13 Dec the peak removal emptied it (present with the Z cut on and peak removal off)"
            else:
                added[k] = ("the Z cut emptied it (all entries below 110 GeV); same-flavour pair: "
                            f"{same_flavour_pair(k)}")
        return added, sorted(ref13 - new_names)
    R_data = set(load(Path(a.ref_data) / DATA_FILES[0]))
    A_data = set(load(D["zcut_on_peak_off"] / DATA_FILES[0]))
    add_d, miss_d = reasons(set(Dd), R_data, A_data)
    names = {"data": {"n_13dec": len(R_data), "n_new": len(Dd), "added": add_d, "missing": miss_d}}
    per_proc = {}
    tot_add = Counter()
    for fn in sorted(set(B) | set(ref_mc)):
        R = set(load(ref_mc[fn])) if fn in ref_mc else set()
        N = set(B.get(fn, {}))
        add, miss = reasons(N, R, A_np.get(fn, set()))
        if fn == summed:
            names["mc_summed"] = {"n_13dec": len(R), "n_new": len(N), "added": add, "missing": miss}
        elif add or miss:
            per_proc[fn] = {"n_13dec": len(R), "n_new": len(N), "added": add, "missing": miss}
            for v in add.values():
                tot_add["peak removal" if v.startswith("on 13 Dec") else "Z cut"] += 1
    names["mc_per_process"] = {"n_files_with_changes": len(per_proc), "n_added_by_reason": dict(tot_add),
                               "n_missing": sum(len(v["missing"]) for v in per_proc.values()), "files": per_proc}
    names["pass_nothing_missing"] = (not miss_d and not names["mc_summed"]["missing"]
                                     and names["mc_per_process"]["n_missing"] == 0)
    res["4_bothoff"] = {"a_per_process_sum": c4a, "b_numbers": c4b, "c_names_vs_13dec": names,
                        "pass": c4a["pass"] and c4b["pass"] and names["pass_nothing_missing"]}
    print("check 4a", c4a, flush=True)
    print("check 4b", {k: (len(v) if isinstance(v, list) else v) for k, v in c4b.items()}, flush=True)
    print("check 4c data", {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in names["data"].items()},
          names["data"]["added"], flush=True)
    print("check 4c mc summed", {k: (len(v) if isinstance(v, (list, dict)) else v)
                                 for k, v in names["mc_summed"].items()}, names["mc_summed"]["added"], flush=True)
    print("check 4c mc per process", {k: v for k, v in names["mc_per_process"].items() if k != "files"}, flush=True)

    res["all_pass"] = all(v["pass"] for v in res.values() if isinstance(v, dict) and "pass" in v)
    (out / "checks.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print("all_pass", res["all_pass"], flush=True)
    return 0 if res["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
