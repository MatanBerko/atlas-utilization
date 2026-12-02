#!/usr/bin/env python
"""Summary of a build report (Nominal-6 build, 29 Nov 2026), in the format of the 14 Nov
evidence/final_build/build_report_summary.json, plus the checks of step 4. REPORT ONLY; reads JSON, prints JSON.

  * registry file used, its sha256, code commit, runs folders, options, constants;
  * samples built vs the registry's in_full_run set (none missing, none extra), and that 69771 and the 8 Dalitz
    records are absent;
  * sigma_eff in the build vs the registry, per sample (max relative difference);
  * the 500,000-entry cap (capped signatures), files excluded, read-back assertions.

    python build_summary_n6.py BUILD_REPORT.json REGISTRY.json > summary.json
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

DALITZ = ["37276", "37420", "68459", "68559", "69681", "69699", "74652", "74670"]


def main() -> int:
    rp, gp = Path(sys.argv[1]), Path(sys.argv[2])
    rep = json.loads(rp.read_text())
    reg = json.loads(gp.read_text())
    built = sorted(rep["samples"], key=int)
    full = sorted(reg["full_run_records"], key=int)
    ra = rep.get("readback_assertions") or {}
    out = {
        "source": f"{rp} (sha256 {hashlib.sha256(rp.read_bytes()).hexdigest()})",
        "git_commit": rep["git_commit"], "registry": rep["registry"],
        "registry_sha256": hashlib.sha256(Path(rep["registry"]).read_bytes()).hexdigest(),
        "runs_dir": rep["runs_dir"], "extra_runs_dirs": rep["extra_runs_dirs"],
        "options": rep["options"], "constants": rep["constants"],
        "n_built": len(built), "n_in_full_run": len(full),
        "missing": sorted(set(full) - set(built), key=int), "extra": sorted(set(built) - set(full), key=int),
        "absent_69771_and_dalitz": not ({"69771", *DALITZ} & set(built)),
        "sigma_eff_max_rel_diff_build_vs_registry": max(
            abs(rep["samples"][r]["cross_section_pb_sigma_eff"] / reg["records"][r]["cross_section_pb"] - 1) for r in built),
        "k_factor_gen_filt_eff_all_one": all(rep["samples"][r]["k_factor"] == 1.0 == rep["samples"][r]["gen_filt_eff"]
                                             for r in built),
        "n_capped_signatures_total": sum(rep["samples"][r].get("n_capped_signatures_total") or 0 for r in built),
        "n_files_excluded": {r: rep["samples"][r]["n_files_excluded"] for r in built if rep["samples"][r]["n_files_excluded"]},
        "n_files_included_total": sum(rep["samples"][r]["n_files_included"] for r in built),
        "readback_all_passed": all(v.get("all_passed", v.get("passed", True)) if isinstance(v, dict) else bool(v)
                                   for v in ra.values()) if ra else None,
        "n_readback_files": len(ra),
        "summed_sm": {"n_histograms": rep["summed_sm"]["n_histograms"], "n_samples_summed": rep["summed_sm"]["n_samples_summed"],
                      "histogram_names": sorted(rep["summed_sm"].get("negative_bin_inventory", {}))},
        "per_sample": {r: {"physics_short": rep["samples"][r]["physics_short"],
                           "sigma_eff_pb": rep["samples"][r]["cross_section_pb_sigma_eff"],
                           "registry_pb": reg["records"][r]["cross_section_pb"],
                           "sigma_w": rep["samples"][r]["sigma_w_over_surviving_files"],
                           "normalisation": rep["samples"][r]["normalisation_factor"],
                           "n_files_included": rep["samples"][r]["n_files_included"],
                           "n_files_excluded": rep["samples"][r]["n_files_excluded"]} for r in built},
    }
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
