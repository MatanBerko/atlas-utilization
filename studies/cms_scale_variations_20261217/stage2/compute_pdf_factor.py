"""Exact correction factor for the ST s-channel sample (record 64635), 18 Dec 2026.

Fault: in this sample every alternative generator weight (8 scale variations, 100 PDF members) is stored at
~0.5 of the central weight (LHEScaleWeight[4] == 1.0 exactly in all 5,471,000 events).
Factor: the mean of the 100 PDF member weights [1..100] should equal the central weight, so
    factor = 1 / M,  M = sum_files sum_runs genEventSumw * mean_k(LHEPdfSumw[k], k=1..100)
                         / sum_files sum_runs genEventSumw
which is the generator-level (all events, before selection) genWeight-weighted mean of the 100 member weights.
Read-only: opens the NanoAOD Runs trees over xrootd, prints one JSON document to stdout, writes nothing.

usage: python compute_pdf_factor.py --target URL [URL ...] --control LABEL=URL [LABEL=URL ...]
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import uproot


def runs_sums(url: str) -> dict:
    with uproot.open(url) as f:
        r = f["Runs"]
        g = np.asarray(r["genEventSumw"].array(library="np"), float)
        pdf = [np.asarray(x, float) for x in r["LHEPdfSumw"].array(library="np")]
        sc = [np.asarray(x, float) for x in r["LHEScaleSumw"].array(library="np")]
        doc = f["Events"]["LHEPdfWeight"].title
    if any(len(p) not in (101, 103) for p in pdf):   # 103 = central + 100 members + 2 alpha_s (members still 1..100)
        raise SystemExit(f"STOP: {url}: LHEPdfSumw length {[len(p) for p in pdf]} (expected 101 or 103)")
    return {"url": url, "pdf_doc": doc, "genEventSumw": g.tolist(),
            "pdf0": [float(p[0]) for p in pdf], "pdf_lengths": sorted({len(p) for p in pdf}),
            "pdf_member_mean": [float(p[1:101].mean()) for p in pdf],
            "scale_sumw": [p.tolist() for p in sc]}


def combine(files: list) -> dict:
    num = den = 0.0
    sc_num = np.zeros(9)
    for fi in files:
        for g, m, s in zip(fi["genEventSumw"], fi["pdf_member_mean"], fi["scale_sumw"]):
            num += g * m
            den += g
            if len(s) == 9:
                sc_num += g * np.asarray(s)
    M = num / den
    return {"n_files": len(files), "sum_genEventSumw": den, "pdf_member_mean_M": M, "factor_1_over_M": 1.0 / M,
            "factor_repr": repr(1.0 / M),
            "pdf0_values_seen": sorted({round(v, 12) for fi in files for v in fi["pdf0"]}),
            "scale_sumw_combined": (sc_num / den).tolist()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", nargs="+", required=True)
    ap.add_argument("--control", nargs="*", default=[])
    a = ap.parse_args()
    tf = [runs_sums(u) for u in a.target]
    out = {"what": __doc__.strip().splitlines()[0], "target_record": "64635",
           "target": combine(tf), "target_per_file": [
               {"url": x["url"], "genEventSumw": sum(x["genEventSumw"]),
                "pdf_member_mean": x["pdf_member_mean"], "pdf0": x["pdf0"]} for x in tf],
           "pdf_doc": tf[0]["pdf_doc"], "controls": {}}
    for c in a.control:
        lab, url = c.split("=", 1)
        try:
            out["controls"][lab] = combine([runs_sums(url)]) | {"url": url}
        except SystemExit as e:
            out["controls"][lab] = {"url": url, "skipped": str(e)}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
