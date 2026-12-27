"""Today's data-alone Z values against the 16 Dec and 26 Dec runs (read only, on the cluster)."""
import numpy as np
W = "/storage/agrp/berkom/"
L = lambda p: dict(np.load(W + p, allow_pickle=True))  # noqa: E731
a = L("heavy_higgs_injection_20261227/run_full_5948213/data_alone.npz")
b = L("lq_injection_data_20261216/run_5814712/data_alone.npz")
c = L("realdata_delivery_20261226/run_5929435/data_only_predictions.npz")
assert list(a["names"]) == list(b["names"])
D = dict(zip(c["names"], c["z_data"]))
k = lambda n: n if n in D else n[4:]  # noqa: E731
x = [abs(p - q).max() for p, q in zip(a["z"], b["z"]) if p is not None]
y = [abs(p - D[k(n)]).max() for n, p in zip(a["names"], a["z"]) if p is not None]
print("vs 16 Dec:", len(x), "histograms, max |dZ| =", max(x))
print("vs 26 Dec:", len(y), "histograms, max |dZ| =", max(y))
