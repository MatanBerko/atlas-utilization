#!/usr/bin/env python
"""
Check 1, file level (14 Dec 2026): the control files (peak removal ON) have the same size as the 13 Dec files and
identical histogram content; this script classifies every differing BYTE. Read only.
Run (on the cluster, 14 Dec, inline from the login node; result in REPORT.md):
    python -I byte_diff_check.py <13 Dec mc_build> <build/peak_on>
Classes: a ROOT write date (TDatime, 4 bytes, decoding to 13 or 14 Dec 2026 in both files); the file UUID in the
file header (bytes 45-62); the top-directory record (its creation/modification dates and UUID); anything else is
printed with a hex excerpt for inspection.
"""
import glob, os, sys
from collections import Counter
import numpy as np
import uproot


def dt(v):
    return ((v >> 26) + 1995, (v >> 22) & 15, (v >> 17) & 31, (v >> 12) & 31, (v >> 6) & 63, v & 63)


def ok_date(t):
    return t[0] == 2026 and t[1] == 12 and t[2] in (13, 14) and t[3] < 24 and t[4] < 60 and t[5] < 60


R, C = sys.argv[1], sys.argv[2]
cnt = Counter()
for rp in sorted(glob.glob(R + "/*.root")):
    a = open(rp, "rb").read(); b = open(os.path.join(C, os.path.basename(rp)), "rb").read()
    assert len(a) == len(b), rp
    with uproot.open(rp) as f:
        top = f.file._fBEGIN + f.file._fNbytesName
    d = np.flatnonzero(np.frombuffer(a, np.uint8) != np.frombuffer(b, np.uint8))
    for i in map(int, d):
        if any(w >= 0 and ok_date(dt(int.from_bytes(a[w:w + 4], "big"))) and ok_date(dt(int.from_bytes(b[w:w + 4], "big")))
               for w in range(i - 3, i + 1)):
            cnt["write date"] += 1
        elif 45 <= i < 63:
            cnt["file UUID"] += 1
        elif top <= i < top + 64:
            cnt["top directory record"] += 1
        else:
            cnt["other"] += 1
            print(os.path.basename(rp), i, a[i - 12:i + 6].hex(), b[i - 12:i + 6].hex())
print(dict(cnt), "total", sum(cnt.values()))
