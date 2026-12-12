#!/usr/bin/env python
"""
Reproducibility check: the audit run of the driver (lq_event_sums.py) must
have written the same rare4 shard content as the production job -- same
signatures, same arrays, in the same order. Read only on both shards.
"""
from __future__ import annotations

import json
import pathlib
import sqlite3
import sys

SHARD = "dataset_shard_rare4_inclusive.sqlite"


def rows(path: pathlib.Path) -> list:
    con = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    try:
        return con.execute("SELECT signature, payload FROM array_chunks ORDER BY id").fetchall()
    finally:
        con.close()


def main() -> int:
    runs, audit, out = map(pathlib.Path, sys.argv[1:4])
    res, ok = {}, True
    for prod in sorted(runs.glob(f"record*/job_0/{SHARD}")):
        rec = prod.parts[-3]
        a = rows(audit / rec / "job_0" / SHARD)
        b = rows(prod)
        same = a == b
        ok &= same
        res[rec] = {"n_rows_production": len(b), "n_rows_audit": len(a), "identical": same}
    pathlib.Path(out).write_text(json.dumps({"all_identical": ok, "per_record": res}, indent=2))
    print(json.dumps(res, indent=2))
    return 0 if ok and res else 1


if __name__ == "__main__":
    sys.exit(main())
