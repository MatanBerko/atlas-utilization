"""Position accuracy and dZmax split by the injected (wanted) Z, from make_paper_figures.py's per_histogram_summary.npz.
Position = bin of Z_max^pred - injected bin, injected bin outside the first 10%. Prints only.
Usage: python position_by_wanted_z.py <figures dir>/per_histogram_summary.npz"""
import sys
import numpy as np
d = np.load(sys.argv[1], allow_pickle=True)
for g in ["trainshapes_sig", "heldout_sig"]:
    zw = d[g + "__z_wanted"]; inj = d[g + "__inj"]; s0 = d[g + "__s0"]; pa = d[g + "__pa_ex"]; t = d[g + "__t_ex"]; p = d[g + "__p_ex"]; ok = inj >= s0
    print(g, "wanted Z range %.2f-%.2f" % (zw.min(), zw.max()))
    for lo, hi in [(1, 2), (2, 3), (3, 5), (5, 7), (7, 10.01)]:
        m = ok & (zw >= lo) & (zw < hi); dp = pa[m] - inj[m]; dz = (p - t)[(zw >= lo) & (zw < hi)]
        print("  wanted Z %g-%g: n=%d within+-1 bin %.1f%%  dZmax mean %+.3f std %.3f" % (lo, hi, m.sum(), 100 * (abs(dp) <= 1).mean(), dz.mean(), dz.std()))
    m = ok & (zw >= 3); print("  wanted Z>=3: within+-1 %.1f%%" % (100 * (abs(pa[m] - inj[m]) <= 1).mean()))
