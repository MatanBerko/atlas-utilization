#!/usr/bin/env python
"""Stage 2, inside each build job: lay out one variation's files exactly like the nominal deliveries.

  with_peakremoval/<V>/   mirrors CMS_delivary_13_Dec (the MC that BumpNet was trained on):
      MC/<summed>_mc.root, MC/<summed>_mc.root.start_masses.csv, MC/per_sample/<77 files>,
      BumpNet/<MC cropped>.root, BumpNet/<common start table>.csv, BumpNet/<data cropped>.root (unchanged copy),
      README.txt
  no_peakremoval/<V>/     mirrors CMS_delivary_14_Dec:
      MC_nopeakcut/<summed>_nopeakcut2026-12-14_mc.root, MC_nopeakcut/per_sample/<77 files>, MC_nopeakcut/README.txt
File names are the nominal ones, unchanged, so a config only changes its base path.
The start-mass table and the BumpNet crop are made with the nominal scripts, unchanged
(studies/mc_expansion_20261103/delivery/start_masses.py, studies/tails_rebuild_20261212/make_bumpnet_tails.py).
make_bumpnet_tails.py also checks that the crop start columns equal the 13 Dec table (--old-table).

    python assemble_variation.py --var V --build-on DIR --build-off DIR --data-uncropped F --data-cropped F \
        --old-table F --out OUT [--smoke]
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from studies.cms_datasets.common.scale_weights import SCALE_VARIATIONS  # noqa: E402

TAG13, TAG14 = "tailskept2026-12-12", "nopeakcut2026-12-14"
BASE = "CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29"
SUMMED13 = f"{BASE}_{TAG13}_mc.root"
SUMMED14 = f"{BASE}_{TAG13}_{TAG14}_mc.root"
DATA13_CROPPED = ("CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_"
                  f"{TAG13}_data_bumpnet_cropped.root")
NAMES = REPO / "studies/nominal6_additions_20261127/build_20261129/per_sample_names_20261129.txt"
NO_WEIGHT = {"40062", "71145", "74292"}


def per_sample_names() -> dict:
    out = {}
    for line in NAMES.read_text().split("\n"):
        if line.strip():
            rid, name = line.split()
            assert name.endswith("_mc.root")
            out[rid] = name[: -len("_mc.root")]
    assert len(out) == 77
    return out


def copy(src: Path, dst: Path) -> None:
    if dst.exists():
        raise SystemExit(f"STOP: {dst} exists")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def readme(var: str, version: str, report: dict) -> str:
    if var == "nominal":
        what = "NOMINAL rebuilt with the stage-2 code (proof only, not delivered)"
        mur = muf = 1.0
    else:
        mur, muf = SCALE_VARIATIONS[var]
        what = f"{var}: renormalisation scale x{mur:g}, factorisation scale x{muf:g}"
    miss = report.get("scale_variation_missing_samples") or []
    nominal = ("CMS_delivary_13_Dec (MC/ and BumpNet/): standard peak removal, tails kept"
               if version == "with" else
               "CMS_delivary_14_Dec/MC_nopeakcut: no peak removal, tails kept")
    lines = [
        f"CMS 2016 G+H background MC, scale variation {var}",
        "=" * 60,
        f"WHAT: {what}.",
        f"NOMINAL COUNTERPART: {nominal}.",
        "Same events, selection, histogram names, 10 GeV bins on 0-10 TeV, cut positions and file names as that",
        "nominal; the ONLY change is the per-event weight, multiplied by the generator's LHEScaleWeight entry for",
        "this muR/muF choice (index read per file from the weight description).",
        "NORMALISATION: rate+shape. Each sample is still divided by its NOMINAL sum of weights (as Yuval's ATLAS",
        "PR #46), so the variation can change both the total and the shape.",
    ]
    if var != "nominal":
        lines.append("SAMPLES WITHOUT SCALE WEIGHTS (nominal weight used, identical to the nominal files): "
                     + (", ".join(f"{m['record_id']} {m['physics_short']}" for m in miss) or "none"))
    for rid, f in sorted((report["options"].get("scale_weight_corrections") or {}).items()):
        ps = report.get("samples", {}).get(rid, {}).get("physics_short", "")
        lines.append(f"CORRECTED SAMPLE: {rid} {ps}: its files store every alternative weight (scale and PDF) at ~0.5 of")
        lines.append(f"the central weight; its varied weight is multiplied by {f!r} = 1 / (mean of its 100 PDF member")
        lines.append("weights relative to the central weight, which should be 1). See README.md / REPORT.md.")
    lines.append("Made 17-18 Dec 2026, branch feature/cms-scale-variations-20261217 (fork).")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    for x in ("--var", "--build-on", "--build-off", "--data-uncropped", "--data-cropped", "--old-table", "--out"):
        ap.add_argument(x, required=True)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    out, var = Path(a.out), a.var
    names = per_sample_names()
    log = {"var": var, "steps": {}}
    py = sys.executable
    for version, bdir in (("with", Path(a.build_on)), ("without", Path(a.build_off))):
        report = json.loads((bdir / "fullrun_build_report.json").read_text())
        want_peak = "off" if version == "without" else None
        if report["options"].get("peak_removal") != want_peak:
            raise SystemExit(f"STOP: {bdir} has peak_removal={report['options'].get('peak_removal')}")
        if var == "nominal":
            if report["options"].get("weight_variation"):
                raise SystemExit("STOP: the nominal build has a weight variation")
        elif (report["options"].get("weight_variation"), report["options"].get("variation_normalisation")) \
                != (var, "rate+shape"):
            raise SystemExit(f"STOP: {bdir} is not {var} rate+shape: {report['options']}")
        if version == "with":
            vdir = out / "with_peakremoval" / var
            mc = vdir / "MC"
            copy(bdir / "fullrun_summedSM_mc.root", mc / SUMMED13)
            suffix = f"_{TAG13}_mc.root"
        else:
            vdir = out / "no_peakremoval" / var
            mc = vdir / "MC_nopeakcut"
            copy(bdir / "fullrun_summedSM_mc.root", mc / SUMMED14)
            suffix = f"_{TAG13}_{TAG14}_mc.root"
        rids = sorted(p.name.removeprefix("fullrun_record").removesuffix("_mc.root")
                      for p in bdir.glob("fullrun_record*_mc.root"))
        if not a.smoke and len(rids) != 77:
            raise SystemExit(f"STOP: {bdir} has {len(rids)} per-sample files, expected 77")
        for rid in rids:
            copy(bdir / f"fullrun_record{rid}_mc.root", mc / "per_sample" / (names[rid] + suffix))
        (mc if version == "without" else vdir).joinpath("README.txt").write_text(readme(var, version, report))
        log["steps"][f"{version}_per_sample_files"] = len(rids)

        if version == "with":
            side = out / "side" / var
            side.mkdir(parents=True, exist_ok=True)
            csv_out = mc / f"{SUMMED13}.start_masses.csv"
            r = subprocess.run([py, str(REPO / "studies/mc_expansion_20261103/delivery/start_masses.py"),
                                "--data-root", a.data_uncropped, "--mc-root", str(mc / SUMMED13),
                                "--out-csv", str(csv_out), "--out-json", str(side / "start_masses.json")],
                               cwd=REPO)
            log["steps"]["start_masses_rc"] = r.returncode
            if r.returncode and not a.smoke:
                raise SystemExit("STOP: start_masses.py failed")
            bn = side / "bumpnet"
            r = subprocess.run([py, str(REPO / "studies/tails_rebuild_20261212/make_bumpnet_tails.py"),
                                "--data-cropped", a.data_cropped, "--data-uncropped", a.data_uncropped,
                                "--mc", str(mc / SUMMED13), "--table", str(csv_out), "--out-dir", str(bn),
                                "--old-table", a.old_table], cwd=REPO)
            log["steps"]["bumpnet_rc"] = r.returncode
            if r.returncode and not a.smoke:
                raise SystemExit("STOP: make_bumpnet_tails.py failed (or the crop start columns differ from 13 Dec)")
            bdst = vdir / "BumpNet"
            for f in sorted(bn.glob("*.root")) + sorted(bn.glob("*.csv")):
                copy(f, bdst / f.name)
            copy(Path(a.data_cropped), bdst / DATA13_CROPPED)
            log["steps"]["bumpnet_files"] = sorted(p.name for p in bdst.iterdir())
    (out / "side" / var).mkdir(parents=True, exist_ok=True)
    (out / "side" / var / "assemble_log.json").write_text(json.dumps(log, indent=1) + "\n")
    print(json.dumps(log, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
