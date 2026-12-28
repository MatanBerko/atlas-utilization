#!/usr/bin/env python
"""Builds the delivery folder + zip from the output of analyze.py. Stops if either exists."""
import csv
import hashlib
import re
import shutil
import sys
import zipfile
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
zp = Path(str(dst) + ".zip")
if dst.exists() or zp.exists():
    raise SystemExit("STOP: delivery exists")
rows = list(csv.DictReader(open(src / "results.csv")))
n = lambda s: re.sub(r"(\w)(\d)", lambda m: {"e": "e", "m": "mu", "j": "j", "b": "b"}[m[1]] + str(int(m[2]) + 1) + ",", s).rstrip(",")  # noqa: E731
f = lambda v: f"{float(v):.0f}" if float(v) >= 100 else f"{float(v):.1f}"  # noqa: E731
s = lambda v: f"{float(v):+.1f}"  # noqa: E731
t = ["| pair | parent -> daughter (GeV) | events in box | expected, A | expected, B | difference A / B | significance A / B | run G: seen (exp. A / B) | run H: seen (exp. A / B) | simulation | verdict |",
     "|---|---|---|---|---|---|---|---|---|---|---|"]
for r in rows:
    mark = {x: " (!)" if float(r[f"neighbour_disagreement_sigma_{x}"]) > 2 else "" for x in "AB"}
    t.append(f"| {r['pair']} | m({n(r['parent'])}) {r['parent_gev']} -> m({n(r['daughter'])}) {r['daughter_gev']} | {r['observed']} | "
             + " | ".join(f"{f(r['expected_' + x])} ± {f(r['unc_' + x])}{mark[x]}" for x in "AB")
             + f" | {s(r['difference_A'])} / {s(r['difference_B'])} | {s(r['significance_A'])} / {s(r['significance_B'])} | "
             + " | ".join(f"{r['observed_' + e]} ({f(r[f'expected_A_{e}'])} / {f(r[f'expected_B_{e}'])})" for e in "GH")
             + f" | {f(r['simulation'])} ± {f(r['simulation_unc'])} | {r['verdict']} |")
nb, ni = sum(int(r["observed"]) for r in rows), sum(int(r["events_with_run_lumi_event"]) for r in rows)
readme = f"""# Decay-chain test in CMS 2016 data (28 December 2026)

**Question.** Could two bumps of the real-data scan be one decay chain: a heavy parent decaying to an object plus a
lighter daughter? In a real chain the same events fill both bumps, so a plot of one mass against the other shows a blob.

**Answer.** No. None of the 10 pairs shows a blob. The largest excess is pair 2a: 16 events seen, 9 to 10 expected,
about 1.5 standard deviations, which is not notable among 10 pairs.

{chr(10).join(t)}

"(!)" = the two neighbouring windows disagree with each other by more than 2 standard deviations, so that estimate is
less reliable than its error says. mu1, e1, j1, b1 = highest-momentum muon, electron, jet, b-jet; j2 = second jet.

**How to read it.** The box is each mass ±10% (parent of pair 1: 1000-1200 GeV). Test A cuts on the parent mass and
looks at the daughter mass; test B does the reverse. A cut on one mass always makes a hump in the other, so a hump alone
means nothing. The expected number comes from the windows just below and above the cut: their distribution of
daughter mass / parent mass is averaged and scaled to the events outside the box. Significance = difference /
sqrt(expected + uncertainty^2). "Blob" required 3 or more in both tests; windows and rule were fixed before looking.

**Please keep in mind**
- 10 pairs were tested, and they were chosen because they already looked high. The significances are local: they do not
  account for either fact. The pairs also share events (2a-2c, 4a-4c).
- Pair 1, test B shows a shortage of 3 standard deviations. It most likely comes from the method: the two neighbours
  disagree strongly (5 standard deviations), so this estimate is unreliable. Test A, where they agree better, gives -1.3.
- "No blob" is not "no particle". A blob had to add roughly 12 to 145 events, depending on the pair, to be called.
- The simulation lacks multijet background, so its totals are unreliable in the electron final states.

**Files.** `candidate_1` to `candidate_5`: for each pair, `pair_X_2D.png` (data and simulation, 50 GeV bins, box and
crossing point marked) and `pair_X_tests_A_B.png`. `results.csv`: all numbers, including each neighbour alone and the
same method applied to the simulation. `events_in_boxes.csv`: every data event in each box with both masses. Run, lumi block and
event number are filled for {ni} of {nb} rows; they are not stored in our intermediate files and were matched to the
16 December excess list. For the others, the run period and CMS file are given.

**Data.** CMS Open Data 2016, runs G and H, 16.4 fb-1; same selection and duplicate removal as the delivered histograms.
"""
dst.mkdir()
for d in sorted(src.glob("candidate_*")):
    shutil.copytree(d, dst / d.name)
for x in ("results.csv", "events_in_boxes.csv"):
    shutil.copy(src / x, dst / x)
(dst / "README.md").write_text(readme)
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(dst.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(dst.parent))
with zipfile.ZipFile(zp) as z:
    ok = z.testzip() is None and all(z.read(str(p.relative_to(dst.parent))) == p.read_bytes() for p in dst.rglob("*") if p.is_file())
    print("zip identical to folder:", ok, "files:", len(z.namelist()))
print(zp, zp.stat().st_size, hashlib.sha256(zp.read_bytes()).hexdigest())
