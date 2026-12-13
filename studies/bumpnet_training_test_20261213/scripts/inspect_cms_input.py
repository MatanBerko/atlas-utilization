"""Inspect CMS summed-MC ROOT files for BumpNet compatibility (read-only).
Usage: python inspect_cms_input.py <BumpNet-main dir> <root file> [<root file> ...]"""
import sys, re, collections
import numpy as np
bn = sys.argv[1]; sys.path.insert(0, bn)
import ROOT
from utilities.data_loading import load_ATLAS, apply_histogram_cuts
from utilities.signatures import parse_observable, parse_final_state, parse_charge_tag, split_parity, get_signature_and_observable

CUTS_ANALYSIS = dict(min_num_bins=25, min_total_events=100, min_num_events=1.0, min_first_last_drop=10, skipped_bins=0.0)
for path in sys.argv[2:]:
    print('=' * 100); print(path)
    f = ROOT.TFile.Open(path)
    keys = list(f.GetListOfKeys())
    classes = collections.Counter(k.GetClassName() for k in keys)
    print('top-level keys:', len(keys), dict(classes), '| NOSYS dir:', bool(f.Get('NOSYS')))
    names = [k.GetName() for k in keys]
    print('start with ROI_:', sum(n.startswith('ROI_') for n in names), '| contain _beforeZ:', sum('_beforeZ' in n for n in names))
    print('examples:', names[:3])
    pat = re.compile(r'^ROI_mass_([a-zA-Z0-9]+)_cat_(\d+ex_\d+mx_\d+jx_\d+bx)_width_10\.0$')
    print('match pattern ROI_mass_<objs>_cat_<N>ex_<N>mx_<N>jx_<N>bx_width_10.0:', sum(bool(pat.match(n)) for n in names))
    nb, w, lo, hi, cls, neg, integ = [], set(), [], [], set(), 0, []
    for n in names:
        h = f.Get(n); cls.add(h.ClassName())
        ax = h.GetXaxis(); nb.append(h.GetNbinsX())
        edges = np.array([ax.GetBinLowEdge(i) for i in range(1, h.GetNbinsX() + 2)])
        w |= set(np.round(np.diff(edges), 6)); lo.append(edges[0]); hi.append(edges[-1])
        c = np.array([h.GetBinContent(i) for i in range(1, h.GetNbinsX() + 1)])
        neg += int((c < 0).any()); integ.append(c.sum())
    print('classes:', cls, '| bin widths:', sorted(w)[:5], '| nbins min/median/max:', min(nb), int(np.median(nb)), max(nb))
    print('first edge min/max:', min(lo), max(lo), '| last edge min/max:', min(hi), max(hi), '| hists with negative bins:', neg)
    print('integral min/median/max: %.3g %.3g %.3g' % (min(integ), np.median(integ), max(integ)))
    # name parsing by the framework helpers
    n0 = names[0].replace('ROI_', '')
    print('framework parse of', n0, ': observable', parse_observable(n0), 'final_state', parse_final_state(n0),
          'charge', parse_charge_tag(n0), 'parity', split_parity(n0))
    try: print('  LaTeX label:', get_signature_and_observable(n0))
    except Exception as e: print('  LaTeX label FAILED:', e)
    f.Close()
    # framework loader, no cuts (as smoothing does: MC=True applies the heavy-weight spike fix)
    d = load_ATLAS(path, MC=True)
    print('load_ATLAS(MC=True) loaded:', len(d['names']))
    # analysis.yaml raw_cuts as apply_histogram_cuts sees them before smoothing
    reasons = collections.Counter()
    for n, c in zip(d['names'], d['bin_content']):
        r, why = apply_histogram_cuts(CUTS_ANALYSIS, n, c); reasons[why or 'PASS'] += 1
    print('analysis.yaml raw_cuts before smoothing:', dict(reasons))
