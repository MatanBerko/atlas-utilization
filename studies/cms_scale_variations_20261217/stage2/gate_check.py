#!/usr/bin/env python
"""Stage 2, step 2 of 4: is the re-read complete? Runs after the read array (afterany) and exits 1 unless
every (record, file) of read_mapping.txt is in exactly one tar with its shard, job_metadata.json (with the
mc_scale_weights block) and driver log. The builds only start if this job succeeds (afterok).
    python gate_check.py RUN_DIR
Writes RUN_DIR/gate.json. Reads the tars only (tar headers and the small metadata members).
"""
import json
import sys
import tarfile
from collections import Counter, defaultdict
from pathlib import Path

run = Path(sys.argv[1])
want = {}
for line in (run / "read_mapping.txt").read_text().split("\n"):
    if line.strip():
        j, rid, fi, _ = line.split()
        want[(rid, fi)] = int(j)
jobs = sorted(set(want.values()))
seen = defaultdict(list)
problems = []
scale = Counter()
n_bytes = 0
for j in jobs:
    tp = run / "read" / f"read_{j:03d}.tar"
    if not tp.exists():
        problems.append(f"missing tar {tp.name}")
        continue
    try:
        with tarfile.open(tp) as tf:
            members = {m.name: m for m in tf.getmembers()}
            for name, m in members.items():
                parts = name.split("/")
                if len(parts) != 4 or parts[0] != "runs":
                    problems.append(f"{tp.name}: unexpected member {name}")
                    continue
                if parts[3] == "job_metadata.json":
                    rid, fi = parts[1].removeprefix("record"), parts[2].removeprefix("job_")
                    base = "/".join(parts[:3])
                    for need in ("dataset_shard_rare4_inclusive.sqlite", "driver_log.txt"):
                        if f"{base}/{need}" not in members or members[f"{base}/{need}"].size == 0:
                            problems.append(f"{tp.name}: {base}/{need} missing or empty")
                    meta = json.load(tf.extractfile(m))
                    sw = meta.get("mc_scale_weights")
                    if not sw:
                        problems.append(f"{tp.name}: {base} has no mc_scale_weights")
                    else:
                        scale["available" if sw.get("variations_available") else "none"] += 1
                    if (str(meta.get("record_id")), str(meta.get("file_index"))) != (rid, fi):
                        problems.append(f"{tp.name}: {base} metadata says {meta.get('record_id')}/{meta.get('file_index')}")
                    seen[(rid, fi)].append(j)
                n_bytes += m.size
    except Exception as ex:  # a truncated tar is a failure, not a crash
        problems.append(f"{tp.name}: unreadable ({ex})")
missing = sorted(k for k in want if k not in seen)
dupes = sorted(k for k, v in seen.items() if len(v) > 1)
extra = sorted(k for k in seen if k not in want)
res = {"n_expected": len(want), "n_found": len(seen), "missing": missing, "duplicated": dupes,
       "unexpected": extra, "problems": problems, "scale_weight_files": dict(scale),
       "gigabytes_in_tars": round(n_bytes / 1e9, 2),
       "missing_by_job": sorted({want[k] for k in missing})}
res["pass"] = not (missing or dupes or extra or problems)
(run / "gate.json").write_text(json.dumps(res, indent=1) + "\n")
print(json.dumps({k: v for k, v in res.items() if k not in ("missing",)}, indent=1)[:3000])
sys.exit(0 if res["pass"] else 1)
