"""
Acceptance baseline for the later fix: the post_processing_pipeline names the
CMS code imports must keep existing with the same signatures.

  studies/cms_mc_weights_v3/deliver/build_mc_delivery.py:
      _aligned_bin_edges, _dilepton_flavor, _find_rightmost_highest_peak
  studies/cms_coverage/cluster/merge_and_count.py:
      _apply_z_peak_cut, _find_rightmost_highest_peak, _split_by_first_empty_bin
(read from the fork's master with `git show`; those files are not on this branch)

Usage:
  python check_cms_imports.py record OUT_JSON    # at 0f4c614 (done, results/)
  python check_cms_imports.py verify BASE_JSON   # after the fix: exits 1 on any change
"""
import inspect
import json
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, REPO)

import services.pipelines.post_processing_pipeline as ppp  # noqa: E402

NAMES = ["_aligned_bin_edges", "_dilepton_flavor", "_find_rightmost_highest_peak",
         "_apply_z_peak_cut", "_split_by_first_empty_bin"]


def current():
    return {n: str(inspect.signature(getattr(ppp, n))) if hasattr(ppp, n) else None for n in NAMES}


if __name__ == "__main__":
    mode, path = sys.argv[1], sys.argv[2]
    if mode == "record":
        with open(path, "w") as fh:
            json.dump(current(), fh, indent=1)
        print(json.dumps(current(), indent=1))
    else:
        base, now = json.load(open(path)), current()
        bad = {n: (base[n], now.get(n)) for n in base if base[n] != now.get(n)}
        print("OK" if not bad else f"CHANGED: {bad}")
        sys.exit(1 if bad else 0)
