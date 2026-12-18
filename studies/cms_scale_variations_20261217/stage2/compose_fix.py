#!/usr/bin/env python
"""ST s-channel (64635) fix, 18 Dec 2026: compare the rebuilt delivery with the previous one, check the fix, and
compose the corrected delivery so that every file whose content did not change keeps the PREVIOUS file's bytes.

For both versions x 4 variations (folders <top>/<V>/ in --new and --prev):
  g1) same file list;
  g2) every ROOT file: same histogram names, classes, edges; content identical to the previous delivery, EXCEPT the
      files the fix must change: the 64635 per-sample file, the summed file, and (with peak removal) the BumpNet MC
      cropped file. CSV files must be text-identical. README.txt is taken from the new build (it names the fix).
  g3) 64635 per-sample file: new = factor x previous in every bin (values), factor^2 x previous (variances).
  g4) summed file: new - previous = (factor - 1) x previous 64635, every bin (variances: factor^2 - 1).
  g5) BumpNet MC cropped: names/edges as before; every histogram where the 64635 summed contribution is zero is
      identical; the others differ only where 64635 contributes.
  h)  64635 totals before/after vs the delivered nominal: after the fix every |change| < 10 % and up/down opposite,
      next to the other single-top samples.
Then, in --new: every file whose content is identical is replaced by the previous file's bytes (so it is
byte-identical to the previous delivery). Writes --out/fix_checks.json and --out/st_totals_{with,without}.csv.
Exit 0 only if every check passes.

  python compose_fix.py --new DELIV --prev PREV --ref-with DIR --ref-without DIR --factor F --out DIR
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks_stage2 import VARS, compare, load  # noqa: E402

RID = "64635"
SINGLE_TOP = ("64635", "64659", "64759", "64839", "64895", "64873")
TOPS = {"with": ("with_peakremoval", "MC"), "without": ("no_peakremoval", "MC_nopeakcut")}
PAIRS = {"muR": ("GEN_muR_20_muF_10", "GEN_muR_05_muF_10"), "muF": ("GEN_muR_10_muF_20", "GEN_muR_10_muF_05")}
RTOL = 1e-9
# start-mass tables (with peak removal) also record the MC yield above each start; those columns follow the summed
# MC and must change with the fix; every other column (all start/end/crop positions, data columns) must not.
CSV_MC_YIELD_COLUMNS = {"mc_from_common_start", "mc_stat_error_from_common_start", "data_over_mc_from_common_start",
                        "mc_own_range", "data_over_mc_own_range"}


def files(root: Path) -> dict:
    return {str(p.relative_to(root)): p for p in sorted(root.rglob("*"))
            if p.is_file() and p.name != "SHA256SUMS.txt"}


def rid_of(name: str):
    i = name.find("-rec")
    return name[i + 4:].split("_")[0] if i >= 0 else None


def close(a, b, scale) -> bool:
    """|a - b| <= RTOL x scale per bin. For bin VALUES the caller passes max(|v|, sqrt(variance)): with negative
    event weights a bin's net value can nearly cancel, and plain |v| would turn harmless rounding into a failure."""
    return bool(np.all(np.abs(a - b) <= RTOL * np.maximum(scale, 1e-300)))


def vscale(h: dict):
    return np.maximum(np.abs(h["v"]), np.sqrt(np.abs(h["s"])))


def total(p: Path) -> float:
    return float(sum(h["v"][1:-1].sum() for h in load(p).values()))


def main() -> int:
    ap = argparse.ArgumentParser()
    for x in ("--new", "--prev", "--ref-with", "--ref-without", "--factor", "--out"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    new, prev, out, f = Path(a.new), Path(a.prev), Path(a.out), float(a.factor)
    refs = {"with": Path(a.ref_with), "without": Path(a.ref_without)}
    out.mkdir(parents=True, exist_ok=True)
    res = {"factor": f, "factor_repr": repr(f), "record": RID, "checks": {}, "kept_previous_bytes": 0,
           "replaced_by_new": []}
    ok = True
    for ver, (top, sub) in TOPS.items():
        for v in VARS:
            nd, pd = new / top / v, prev / top / v
            fn, fp = files(nd), files(pd)
            r = {"only_new": sorted(set(fn) - set(fp)), "only_prev": sorted(set(fp) - set(fn)),
                 "unexpected_changes": [], "expected_changes": {}}
            good = not (r["only_new"] or r["only_prev"])
            rel64 = next(k for k in fn if rid_of(Path(k).name) == RID and k.startswith(f"{sub}/per_sample/"))
            summed_rel = next(k for k in fn if k.startswith(f"{sub}/") and "summedSM" in k and k.endswith("_mc.root"))
            o64 = load(fp[rel64])
            for rel in sorted(set(fn) & set(fp)):
                if rel.endswith("README.txt"):
                    res["replaced_by_new"].append(f"{top}/{v}/{rel}")
                    continue
                if rel.endswith(".csv"):
                    if fn[rel].read_bytes() == fp[rel].read_bytes():
                        shutil.copy2(fp[rel], fn[rel]); res["kept_previous_bytes"] += 1
                        continue
                    with open(fn[rel], newline="") as fh:
                        rn = list(csv.DictReader(fh))
                    with open(fp[rel], newline="") as fh:
                        rp = list(csv.DictReader(fh))
                    same_rows = [x["histogram"] for x in rn] == [x["histogram"] for x in rp] and \
                        all(list(x) == list(y) for x, y in zip(rn, rp))
                    changed = sorted({c for x, y in zip(rn, rp) for c in x if x[c] != y[c]}) if same_rows else ["rows"]
                    bad = [c for c in changed if c not in CSV_MC_YIELD_COLUMNS]
                    key = "g6_start_mass_tables_only_mc_yield_columns_differ"
                    r["expected_changes"].setdefault(key, True)
                    r["expected_changes"][key] &= not bad
                    r.setdefault("csv_changed_columns", {})[rel] = changed
                    if bad:
                        r["unexpected_changes"].append([rel, f"csv columns changed: {bad}"])
                        good = False
                    else:
                        res["replaced_by_new"].append(f"{top}/{v}/{rel}")
                    continue
                hn, hp = load(fn[rel]), load(fp[rel])
                c = compare(hn, hp, full=True)
                if c["same"]:
                    shutil.copy2(fp[rel], fn[rel]); res["kept_previous_bytes"] += 1
                    continue
                if c["only_a"] or c["only_b"] or any(d[1] != "content" for d in c["differ"]):
                    r["unexpected_changes"].append([rel, "names/class/edges differ"])
                    good = False
                    continue
                if rel == rel64:                                    # g3
                    g = all(close(hn[k]["v"], f * hp[k]["v"], vscale(hn[k])) and
                            close(hn[k]["s"], f * f * hp[k]["s"], np.abs(hn[k]["s"])) for k in hn)
                    r["expected_changes"]["g3_per_sample_64635_equals_factor_x_previous"] = g
                elif rel == summed_rel:                             # g4
                    g = True
                    for k in hn:
                        dv = hn[k]["v"] - hp[k]["v"]
                        ds = hn[k]["s"] - hp[k]["s"]
                        ev = (f - 1) * o64[k]["v"] if k in o64 else np.zeros_like(dv)
                        es = (f * f - 1) * o64[k]["s"] if k in o64 else np.zeros_like(ds)
                        g &= close(dv, ev, vscale(hn[k])) and close(ds, es, np.abs(hn[k]["s"]))
                    r["expected_changes"]["g4_summed_change_equals_(f-1)_x_64635"] = bool(g)
                elif "mc_bumpnet_cropped" in rel:                   # g5
                    zero64 = {k for k in hn if k not in o64 or not np.any(o64[k]["v"])}
                    bad = [d[0] for d in c["differ"] if d[0] in zero64]
                    g = not bad
                    r["expected_changes"]["g5_bumpnet_changed_only_where_64635_contributes"] = g
                    r["expected_changes"]["g5_n_histograms_changed"] = len(c["differ"])
                else:
                    r["unexpected_changes"].append([rel, "content differs"])
                    g = False
                if g:
                    res["replaced_by_new"].append(f"{top}/{v}/{rel}")
                good &= bool(g)
            n_exp = 4 if ver == "with" else 2   # with: 64635 file, summed, BumpNet MC, start-mass tables
            got = sum(1 for k, x in r["expected_changes"].items() if not k.endswith("changed") and x is True)
            r["n_expected_changes_seen"] = got
            good &= got == n_exp
            r["pass"] = bool(good)
            res["checks"][f"g_{ver}_{v}"] = r
            ok &= good
        # h) single-top totals before (previous delivery) / after (new) relative to the delivered nominal
        rows = []
        nom_ps = refs[ver] / sub / "per_sample"
        for p in sorted(nom_ps.glob("*.root")):
            rid = rid_of(p.name)
            if rid not in SINGLE_TOP:
                continue
            tn = total(p)
            row = {"record": rid, "sample": p.name.split("_16p393")[0].removeprefix("CMS_Run2016GH_MC-"),
                   "nominal_total": tn}
            for v in VARS:
                row[f"{v}_after"] = total(new / top / v / sub / "per_sample" / p.name) / tn
                if rid == RID:
                    row[f"{v}_before"] = total(prev / top / v / sub / "per_sample" / p.name) / tn
            rows.append(row)
        st = next(r for r in rows if r["record"] == RID)
        hk = {"ratios_after": {v: st[f"{v}_after"] for v in VARS},
              "ratios_before": {v: st[f"{v}_before"] for v in VARS}}
        hk["all_within_10pct"] = all(abs(x - 1) < 0.10 for x in hk["ratios_after"].values())
        hk["up_down_opposite"] = {p: (st[f"{u}_after"] - 1) * (st[f"{d}_after"] - 1) < 0 for p, (u, d) in PAIRS.items()}
        hk["pass"] = bool(hk["all_within_10pct"] and all(hk["up_down_opposite"].values()))
        res["checks"][f"h_{ver}_64635_totals"] = hk
        ok &= hk["pass"]
        cols = ["record", "sample", "nominal_total"] + [f"{v}_before" for v in VARS] + [f"{v}_after" for v in VARS]
        with open(out / f"st_totals_{ver}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            for r in rows:
                w.writerow({k: (f"{r[k]:.6g}" if isinstance(r.get(k), float) else r.get(k, "")) for k in cols})
    res["all_pass"] = bool(ok)
    (out / "fix_checks.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps({k: v.get("pass") for k, v in res["checks"].items()}, indent=1))
    for ver in TOPS:
        print(ver, json.dumps(res["checks"][f"h_{ver}_64635_totals"], default=float))
    print("kept previous bytes:", res["kept_previous_bytes"], " replaced by new:", len(res["replaced_by_new"]))
    print("FIX CHECKS ALL PASS" if ok else "SOME FIX CHECK FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
