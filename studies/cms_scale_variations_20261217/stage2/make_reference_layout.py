#!/usr/bin/env python
"""Stage 2: copy the DELIVERED nominal files (cluster copies, read only) into the delivered layout and names, on
node-local disk, so the checks compare like with like.
  13 Dec: work/tails_rebuild_20261212/mc_build (78 ROOT), post/start_masses_tails.csv, data_build cropped data,
          and the 13 Dec BumpNet MC crop + common-start table copied from the Mac delivery (stage2/ref/).
  14 Dec: work/mc_nopeakcut_20261214/build/peak_off (78 ROOT).
    python make_reference_layout.py --a WORK --s2-ref DIR --out-with DIR --out-without DIR
"""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assemble_variation import (DATA13_CROPPED, SUMMED13, SUMMED14, TAG13, TAG14,  # noqa: E402
                                per_sample_names)

ap = argparse.ArgumentParser()
for x in ("--a", "--s2-ref", "--out-with", "--out-without"):
    ap.add_argument(x, required=True)
a = ap.parse_args()
A, R = Path(a.a), Path(a.s2_ref)
W, N = Path(a.out_with), Path(a.out_without)


def cp(s, d):
    d.parent.mkdir(parents=True, exist_ok=True)
    assert not d.exists(), d
    shutil.copy2(s, d)


names = per_sample_names()
t, p = A / "tails_rebuild_20261212", A / "mc_nopeakcut_20261214/build/peak_off"
cp(t / "mc_build/fullrun_summedSM_mc.root", W / "MC" / SUMMED13)
cp(t / "post/start_masses_tails.csv", W / "MC" / f"{SUMMED13}.start_masses.csv")
cp(p / "fullrun_summedSM_mc.root", N / "MC_nopeakcut" / SUMMED14)
for rid, stem in names.items():
    cp(t / f"mc_build/fullrun_record{rid}_mc.root", W / "MC/per_sample" / f"{stem}_{TAG13}_mc.root")
    cp(p / f"fullrun_record{rid}_mc.root", N / "MC_nopeakcut/per_sample" / f"{stem}_{TAG13}_{TAG14}_mc.root")
for f in sorted(R.iterdir()):
    cp(f, W / "BumpNet" / f.name)
cp(t / "data_build/fullrun_bumpnet_cropped.root", W / "BumpNet" / DATA13_CROPPED)
print("reference layout:", sum(1 for _ in W.rglob("*.*")), "+", sum(1 for _ in N.rglob("*.*")), "files")
