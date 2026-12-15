"""MC flags outside the Z histograms (15 Dec 2026): is the flagged bin (+-1) a heavy-weight MC spike according to
BumpNet's own find_heavy_weight_bumps (utilities/data_loading.py, imported read-only; the function behind its MC=True
spike fix, which this check did NOT apply to the predictions)? Also records MC content, MC stat error and data there.
Ran on the Mac (conda env research311) with the BumpNet copy ~/Research/BumpNet/BumpNet-main (md5 equal to the cluster's).

    python spikecheck_mc_flags.py predictions.npz zcheck_results.json OUT.json
"""
import json, sys, numpy as np
sys.path.insert(0, '/Users/matan/Research/BumpNet/BumpNet-main')  # BumpNet copy, read only
from utilities.data_loading import find_heavy_weight_bumps
P = np.load(sys.argv[1], allow_pickle=True); R = json.load(open(sys.argv[2]))['rows']
out = []
for k, r in enumerate(R):
    if r['sf_pair'] or r['mc_maxz_excl'] <= 5: continue
    c, e = np.asarray(P['mc'][k], float), np.asarray(P['mc_err'][k], float)
    _, rep = find_heavy_weight_bumps(c, e)
    i = r['mc_pos_excl_idx']
    near = bool(rep[max(0, i-1):i+2].any())
    out.append({'name': r['short'], 'rel': r['mc_pos_excl_rel'], 'gev': r['mc_pos_excl_gev'], 'mc_z': r['mc_maxz_excl'],
                'spike_within_1bin': near, 'mc': float(c[i]), 'mc_err': float(e[i]), 'data': float(P['data'][k][i])})
far = [o for o in out if o['rel'] >= 0.2]; near = [o for o in out if o['rel'] < 0.2]
s = {'mc_flags_other': len(out), 'far_rel_ge_0.2': len(far), 'far_spike_within_1bin': sum(o['spike_within_1bin'] for o in far),
     'near_rel_lt_0.2': len(near), 'near_spike_within_1bin': sum(o['spike_within_1bin'] for o in near),
     'far_median_rel_err': float(np.median([o['mc_err']/abs(o['mc']) for o in far if o['mc'] != 0]))}
json.dump({'summary': s, 'rows': out}, open(sys.argv[3], 'w'), indent=1); print(json.dumps(s, indent=1))
for o in far[:8]: print(o)
