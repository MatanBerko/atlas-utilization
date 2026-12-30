"""Small read-only follow-up to find_outliers.py (run by hand, 1-2 min): python extract_checks.py RUN all_outliers.csv worst|heldout|curves OUT.npz
worst: arrays of the 6 worst outliers of the new network | heldout: difference per held-out shape | curves: ends of the smooth curves"""
import csv, sys
import numpy as np
R, C, what, out = sys.argv[1:]; L = lambda f: np.load(f'{R}/{f}.npy', allow_pickle=True)
if what == 'worst':
    I = [int(x['index']) for x in csv.DictReader(open(C)) if x['network'] == 'new'][:6]; t = 'merged/test/trainshapes/percent_with_signal_1.0'; d = {'index': I}
    for k, f in dict(data=f'{t}/bin_content', b=f'{t}/background', sig=f'{t}/signal_shape', z=f'{t}/true_z', q=f'{t.replace("merged", "prediction_152430741")}/pred_z').items():
        x = L(f)
        for j, i in enumerate(I): d[f'{k}{j}'] = np.asarray(x[i], float).ravel()
        del x
    w = L(f'{t}/wanted_z_and_mu'); d['mu'] = [float(np.ravel(w[i])[1]) for i in I]
elif what == 'heldout':
    t = 'merged/test/heldout/percent_with_signal_1.0'; z, q = L(f'{t}/true_z'), L(f'{t.replace("merged", "prediction_152430741")}/pred_z'); p = np.load(f'{R}/provenance/test_heldout_sig.npz'); T = p['name_table']
    v = np.array([np.asarray(b, float).ravel()[int(.2 * len(b)):].max() - np.asarray(a, float).ravel()[int(.2 * len(a)):].max() for a, b in zip(z, q)]); h = p['host_idx']; u = np.unique(h)
    d = dict(name=T[u], n=[(h == i).sum() for i in u], mean=[v[h == i].mean() for i in u], std=[v[h == i].std() for i in u], out=[(abs(v[h == i]) > 3).sum() for i in u])
else:
    b, n = L('smoothed/NOSYS/background'), L('smoothed/NOSYS/names').reshape(-1); d = {'name': n.astype(str)}
    for j, x in enumerate(b): d[f'b{j}'] = np.asarray(x, float)
np.savez(out, **d); print(what, 'ok')
