#!/usr/bin/env python
"""Turn inspect/records/*.json into inspect/scale_weights_table.csv and inspect/SUMMARY.md.

The index of each variation is resolved with the SAME parser the driver uses
(studies/cms_datasets/common/scale_weights.py). Yield shares come from the 29 Nov 2026 build
report (weighted MC yield per sample after the event union, before the mass cuts)."""
from __future__ import annotations

import csv
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from studies.cms_datasets.common.scale_weights import SCALE_VARIATIONS, resolve_scale_indices  # noqa: E402

recs = [json.loads(p.read_text()) for p in sorted((HERE / "records").glob("record*.json"))]
yields = json.loads((HERE.parent / "evidence" / "yields_29nov_build.json").read_text())
total_w = sum(v["weighted_yield"] for v in yields.values())

rows = []
for d in sorted(recs, key=lambda r: int(r["record_id"])):
    sc, pdf, ps, sumw = d["LHEScaleWeight"], d["LHEPdfWeight"], d["PSWeight"], d["LHEScaleSumw"]
    lens = sc.get("lengths_seen_first_events") or []
    n = lens[0] if len(lens) == 1 else None
    res = resolve_scale_indices(sc.get("title", ""), n) if sc.get("present") else None
    idx = res["indices"] if res else {k: None for k in SCALE_VARIATIONS}
    vals = sumw.get("values") if sumw.get("present") else None
    closure = d.get("closure", {}).get("per_index", [])
    if not sc.get("present") or not n:
        status = "NONE (branch empty)" if sc.get("present") else "NONE (no branch)"
    elif all(v is not None for v in idx.values()):
        status = f"{n}-entry"
    else:
        status = f"{n}-entry, UNREADABLE doc"
    flags = []
    if status.startswith("NONE"):
        flags.append("no scale weights")
    if n == 8:
        flags.append("8 entries (nominal missing, indices shifted)")
    if res and not res["standard_order"]:
        flags.append("non-standard order")
    if res and not res["doc_entries_match_length"]:
        flags.append("doc lists a different number of entries than the vector holds")
    wy = yields.get(d["record_id"], {}).get("weighted_yield", 0.0)
    row = {
        "record_id": d["record_id"], "physics_short": d["physics_short"],
        "n_files_in_build": d["n_files_in_build"], "inspected_file_index": d["file_index"],
        "n_events_inspected_file": d.get("n_events"),
        "share_of_total_weighted_MC_yield_pct": float(f'{100 * wy / total_w:.4g}'),
        "scale_status": status, "flags": "; ".join(flags),
        "LHEScaleWeight_present": sc.get("present"), "LHEScaleWeight_length": n,
        "LHEScaleWeight_order": res["order_kind"] if res else "",
        **{f"index_{k}": ("" if v is None else v) for k, v in idx.items()},
        **{f"LHEScaleSumw_{k}": ("" if (v is None or vals is None or v >= len(vals)) else round(vals[v], 6))
           for k, v in idx.items()},
        "LHEScaleSumw_all": ";".join(f"{x:.6f}" for x in vals) if vals else "",
        "closure_max_rel_diff_LHEScaleSumw": (max(e["rel_diff"] for e in closure if e.get("rel_diff") is not None)
                                              if closure else ""),
        "LHEScaleWeight_doc": sc.get("title", ""),
        "LHEPdfWeight_present": pdf.get("present"),
        "LHEPdfWeight_length": ",".join(map(str, pdf.get("lengths_seen_first_events") or [])),
        "LHEPdfWeight_doc": pdf.get("title", ""),
        "PSWeight_present": ps.get("present"),
        "PSWeight_length": ",".join(map(str, ps.get("lengths_seen_first_events") or [])),
        "PSWeight_doc": ps.get("title", ""),
        "file_url": d.get("file_url"),
    }
    rows.append(row)

with open(HERE / "scale_weights_table.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

n9 = [r for r in rows if r["scale_status"] == "9-entry"]
n8 = [r for r in rows if r["scale_status"] == "8-entry"]
none = [r for r in rows if r["scale_status"].startswith("NONE")]
odd = [r for r in rows if r not in n9 + n8 + none]
pdf_lens = sorted({r["LHEPdfWeight_length"] for r in rows})
ps_lens = sorted({r["PSWeight_length"] for r in rows})
docs = sorted({r["LHEScaleWeight_doc"].split(";")[1].strip()[:40] if ";" in r["LHEScaleWeight_doc"] else ""
               for r in rows})
max_cl = max(r["closure_max_rel_diff_LHEScaleSumw"] for r in rows if r["closure_max_rel_diff_LHEScaleSumw"] != "")


def lst(rs):
    return "\n".join(f"| {r['record_id']} | {r['physics_short']} | {r['n_files_in_build']} | "
                     f"{r['share_of_total_weighted_MC_yield_pct']:.3g} |" for r in rs)


md = f"""# Scale-weight inspection of the 77 CMS MC samples (17 Dec 2026)

VERIFIED BY RUNNING: PBS job 5821960 opened one file per sample (the lowest file index used in the
29 Nov 2026 build), read-only over XRootD. Full table: `scale_weights_table.csv` (one row per sample,
with all doc strings). Index of each variation = the driver's own parser on that file's doc string.

## Counts
| scale weights | samples |
|---|---:|
| 9 entries (standard order, nominal at [4]) | {len(n9)} |
| 8 entries (nominal left out; later entries shift down by one) | {len(n8)} |
| none (branch exists but is EMPTY in every event) | {len(none)} |
| other / unreadable | {len(odd)} |
| **total** | **{len(rows)}** |

Every non-empty sample uses the standard order; there is no non-standard order. Two doc-string spellings
occur: `MUF="1.0" MUR="0.5"` (MadGraph / aMC@NLO) and `renscfact=0.5d0 facscfact=1d0` (Powheg).
Indices used: 9 entries -> muR x2 = [7], muR x0.5 = [1], muF x2 = [5], muF x0.5 = [3];
8 entries -> muR x2 = [6], muR x0.5 = [1], muF x2 = [4], muF x0.5 = [3].

## Samples without scale weights
| record | sample | files | share of total weighted MC yield (%) |
|---|---|---:|---:|
{lst(none)}

All three are small Higgs signals (JHUGen gg->ZH, and the two Powheg VH->Zgamma samples); no
important background lacks the weights. The ZZ / QCD-type pure-Pythia samples mentioned in the task are
not among our 77 (ZZTo4L 75589 is Powheg and has 9 entries).

## Samples with 8 entries (flagged)
| record | sample | files | share (%) |
|---|---|---:|---:|
{lst(n8)}

## Other weights
- LHEPdfWeight: present in every file; lengths seen {pdf_lens} (0 = the three samples above).
- PSWeight (parton shower ISR/FSR, 4 entries: ISR x2, FSR x2, ISR x0.5, FSR x0.5): present in all 77, length {ps_lens}.
  (Its doc string has a typo in every file - a missing ";" before [2] - harmless.)

## Runs tree check
`Runs.LHEScaleSumw[i]` was compared, over the whole inspected file, with
sum(genWeight x LHEScaleWeight[i]) / sum(genWeight): largest relative difference over all samples and
indices = {max_cl:.1e}. So LHEScaleSumw is exactly "the varied total divided by the nominal total" (the
tiny Powheg differences, <= 3e-5, come from the stored float precision).
"""
(HERE / "SUMMARY.md").write_text(md)
print(md)
