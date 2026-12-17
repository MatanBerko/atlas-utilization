#!/usr/bin/env python
"""Stage 2: split the 1,868 MC files of the 29 Nov build into N read jobs of about equal length.

Input: original_per_file_seconds.csv (record, file_index, seconds of the original production job, from its
PBS logs). Longest-first greedy packing ("LPT"). Output lines: "<job> <record> <file_index> <seconds>".
    python make_read_mapping.py original_per_file_seconds.csv N out.txt
"""
import csv
import heapq
import sys

rows = list(csv.DictReader(open(sys.argv[1])))
n = int(sys.argv[2])
assert len(rows) == 1868 and len({(r["record"], r["file_index"]) for r in rows}) == 1868
rows.sort(key=lambda r: -float(r["seconds"]))
heap = [(0.0, j) for j in range(1, n + 1)]
heapq.heapify(heap)
out = []
for r in rows:
    t, j = heapq.heappop(heap)
    out.append((j, int(r["record"]), int(r["file_index"]), float(r["seconds"])))
    heapq.heappush(heap, (t + float(r["seconds"]), j))
out.sort()
with open(sys.argv[3], "w") as f:
    for j, rid, fi, s in out:
        f.write(f"{j} {rid} {fi} {s:.0f}\n")
loads = sorted(t for t, _ in heap)
print(f"{len(out)} files in {n} jobs; per job (original seconds): min {loads[0]/3600:.2f} h, "
      f"max {loads[-1]/3600:.2f} h, total {sum(loads)/3600:.1f} h")
