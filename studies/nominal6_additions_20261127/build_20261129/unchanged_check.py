#!/usr/bin/env python
"""Are the production outputs the 14 Nov build used still unchanged? (Nominal-6 build, 29 Nov 2026). REPORT ONLY.

For each production folder and the audit that was written for it then:
  * mcexp full/runs (58 records, 1,289 subjobs) vs full/evidence/production_audit.json (14 Nov 2026, 09:10);
  * fullrun_20261025/mc/runs (the 13 reused records, 497 subjobs) vs fullrun_20261025/mc/evidence/production_audit.json,
per record and per mapping line: the job folder exists; the number of files and the total bytes in the job folders
equal the audit's n_output_files / output_bytes (the audit sums the files of exactly these folders); no file in them
was modified after the audit file was written (st_mtime); no record folder is missing or added. The audit records
no checksums, so sizes and modification times are what can be compared.

Reads only (os.stat / listdir); writes one new JSON (refuses to overwrite).

    python unchanged_check.py --set NAME:WORK_DIR:AUDIT_JSON [--set ...] --out OUT.json
    (WORK_DIR holds runs/ and mappings/; the 25 Oct run keeps them in WORK_DIR = .../fullrun_20261025/mc)
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat()


def check(name: str, work: Path, audit_path: Path) -> dict:
    audit = json.loads(audit_path.read_text())["records"]
    cutoff = audit_path.stat().st_mtime
    runs = work / "runs"
    on_disk = sorted(p.name[len("record"):] for p in runs.iterdir() if p.name.startswith("record"))
    res = {"work": str(work), "audit": str(audit_path), "audit_mtime_utc": iso(cutoff),
           "n_records_audit": len(audit), "n_records_on_disk": len(on_disk),
           "records_missing_on_disk": sorted(set(audit) - set(on_disk), key=int),
           "records_on_disk_not_in_audit": sorted(set(on_disk) - set(audit), key=int),
           "records": {}, "problems": []}
    for rid, a in sorted(audit.items(), key=lambda kv: int(kv[0])):
        mp = work / "mappings" / f"mapping_{rid}.txt"
        fidx = [ln.split()[2] for ln in mp.read_text().splitlines() if ln.strip()]
        n_files = n_bytes = 0
        missing, newer, newest = [], [], 0.0
        for f in fidx:
            jd = runs / f"record{rid}" / f"job_{f}"
            if not jd.is_dir():
                missing.append(int(f))
                continue
            for e in os.scandir(jd):
                if e.is_file():
                    st = e.stat()
                    n_files += 1
                    n_bytes += st.st_size
                    newest = max(newest, st.st_mtime)
                    if st.st_mtime > cutoff:
                        newer.append(f"job_{f}/{e.name}")
        extra = sorted({p.name for p in (runs / f"record{rid}").iterdir()} - {f"job_{f}" for f in fidx})
        r = {"mapping_lines": len(fidx), "audit_expected": a["expected"], "audit_ok": a["ok"],
             "n_output_files": n_files, "audit_n_output_files": a["n_output_files"],
             "output_bytes": n_bytes, "audit_output_bytes": a["output_bytes"],
             "missing_job_folders": missing, "files_modified_after_audit": newer[:20],
             "n_files_modified_after_audit": len(newer), "newest_file_mtime_utc": iso(newest) if newest else None,
             "entries_not_in_mapping": extra}
        ok = (len(fidx) == a["expected"] and n_files == a["n_output_files"] and n_bytes == a["output_bytes"]
              and not missing and not newer)
        r["unchanged"] = ok
        res["records"][rid] = r
        if not ok:
            res["problems"].append(rid)
    res["n_subjobs"] = sum(r["mapping_lines"] for r in res["records"].values())
    res["n_files"] = sum(r["n_output_files"] for r in res["records"].values())
    res["bytes"] = sum(r["output_bytes"] for r in res["records"].values())
    res["verdict"] = ("UNCHANGED" if not res["problems"] and not res["records_missing_on_disk"]
                      and not res["records_on_disk_not_in_audit"] else "CHANGED")
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", action="append", required=True, help="NAME:WORK_DIR:AUDIT_JSON")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists():
        raise SystemExit(f"refusing to overwrite {out}")
    res = {"what": "unchanged check of the production outputs reused by the 29 Nov build (report only)",
           "generated_utc": datetime.now(timezone.utc).isoformat(), "sets": {}}
    for s in a.set:
        name, work, audit = s.split(":")
        res["sets"][name] = check(name, Path(work), Path(audit))
    res["verdict"] = "UNCHANGED" if all(v["verdict"] == "UNCHANGED" for v in res["sets"].values()) else "CHANGED"
    out.write_text(json.dumps(res, indent=1) + "\n")
    for name, v in res["sets"].items():
        print(name, v["verdict"], "records", v["n_records_audit"], "subjobs", v["n_subjobs"], "files", v["n_files"],
              "bytes", v["bytes"], "problems", v["problems"], "missing", v["records_missing_on_disk"],
              "extra", v["records_on_disk_not_in_audit"])
    print("verdict", res["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
