# Copy of ../../lq_injection_data_20261216/scripts/lq_common.py; only EXCL changed (0.1 -> 0.2). SAMPLES is not used here.
"""Shared helpers for the LQ injection test (15 Dec 2026), arXiv:2501.05603 section 4.2.

Processing of one histogram name (applied to S+B = background + k * signal, bin by bin, on the common 0-10 TeV grid of
10 GeV bins):
  1. standard peak removal: keep bins from the RIGHTMOST HIGHEST bin of S+B on (the rule of the MC/data builds,
     services/pipelines/post_processing_pipeline.py::_find_rightmost_highest_peak, here on the already-binned grid);
  2. the 13 Dec BumpNet/ cropping: first..last bin != 0 (the first bin is the peak, so only the end moves);
  3. BumpNet's own raw cuts, by calling BumpNet's apply_histogram_cuts (imported unchanged): cut after the last bin
     with MORE than min_num_events, then min_num_bins, min_total_events, min_first_last_drop.
The resulting window [start, end) is applied unchanged to the background-only histogram.
"""
import os
import sys

import numpy as np

BUMPNET = os.environ.get('BUMPNET_CODE', '/storage/agrp/berkom/bumpnet/BumpNet-main')
sys.dont_write_bytecode = True          # never write __pycache__ into BumpNet's folder
for p in (BUMPNET, f'{BUMPNET}/sample_generation'):
    if p not in sys.path:
        sys.path.insert(0, p)

# Maryna's raw cuts = our full-run config raw_cuts (cms_full_20261214.yaml); blacklist has no CMS names
RAW_CUTS = {'min_num_bins': 25, 'min_total_events': 100, 'min_num_events': 1.0, 'min_first_last_drop': 10,
            'skipped_bins': 0.0}
EXCL = 0.2          # 27 Dec 2026, the ONE change of this study: first 20% of bins excluded (16 Dec: 0.1)
BIN_W = 10.0

SAMPLES = [  # (key, mass GeV, production, file stem)
    ('M500_pair', 500, 'pair', 'CMS_2016GH_LQToBMu_M-500_pair_signal_nopeakcut_normalised_2026-12-13.root'),
    ('M700_pair', 700, 'pair', 'CMS_2016GH_LQToBMu_M-700_pair_signal_nopeakcut_normalised_2026-12-13.root'),
    ('M1000_pair', 1000, 'pair', 'CMS_2016GH_LQToBMu_M-1000_pair_signal_nopeakcut_normalised_2026-12-13.root'),
    ('M1300_pair', 1300, 'pair', 'CMS_2016GH_LQToBMu_M-1300_pair_signal_nopeakcut_normalised_2026-12-13.root'),
    ('M1500_pair', 1500, 'pair', 'CMS_2016GH_LQToBMu_M-1500_pair_signal_nopeakcut_normalised_2026-12-13.root'),
    ('M1600_single', 1600, 'single', 'CMS_2016GH_LQToBMu_M-1600_single_signal_nopeakcut_normalised_2026-12-13.root'),
    ('M2000_single', 2000, 'single', 'CMS_2016GH_LQToBMu_M-2000_single_signal_nopeakcut_normalised_2026-12-13.root'),
]
STRENGTHS = ['nominal', 'z5']
BKG_FILE = 'CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_tailskept2026-12-12_nopeakcut2026-12-14_mc.root'
CROPPED13_FILE = 'CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_tailskept2026-12-12_mc_bumpnet_cropped.root'
PE_ENTROPY = 20261215   # pseudo-experiment seeds: SeedSequence(PE_ENTROPY, spawn_key=(sample, strength, kind, hist))
N_PE = int(os.environ.get('LQ_N_PE', 100))   # 100; smaller only for smoke tests


def bumpnet_cuts():
    from utilities.data_loading import apply_histogram_cuts   # BumpNet's own function, unchanged
    return apply_histogram_cuts


def read_hists(path):
    """{name: (values[1000], edges[1001])} for every TH1 in a file."""
    import uproot
    out = {}
    with uproot.open(path) as f:
        for k in f.keys(cycle=False):
            h = f[k]
            out[k] = (np.asarray(h.values(), dtype=float), np.asarray(h.axis().edges(), dtype=float))
    return out


def rightmost_highest(v):
    m = np.max(v)
    return int(np.nonzero(v == m)[0][-1])


def peak_and_crop(v):
    """Steps 1-2: (start, end) with v[start:end] = peak-removed, cropped to first..last bin != 0."""
    start = rightmost_highest(v)
    nz = np.nonzero(v[start:] != 0)[0]
    end = start + int(nz[-1]) + 1
    return start, end


def process(sb, name, apply_cuts):
    """Steps 1-3 on S+B. Returns dict with start, end (full-grid bin indices) or the cut reason."""
    start, end = peak_and_crop(sb)
    win, reason = apply_cuts(RAW_CUTS, name, sb[start:end].copy())
    if win is None:
        return {'pass': False, 'reason': reason, 'peak_start': start, 'crop_end': end}
    s0, last = win
    return {'pass': True, 'reason': '', 'peak_start': start, 'crop_end': end,
            'start': start + int(s0), 'end': start + int(last)}


def zbin(s, b):
    """Per-bin expected significance sqrt(2[(s+b)ln(1+s/b) - s]); NaN where b <= 0 (negative-weight MC bins)."""
    s = np.asarray(s, float)
    b = np.asarray(b, float)
    z = np.full(len(s), np.nan)
    ok = b > 0
    sp = np.clip(s[ok], 0, None)
    z[ok] = np.sqrt(np.clip(2 * ((sp + b[ok]) * np.log1p(sp / b[ok]) - sp), 0, None))
    return z


def first_used(n):
    return int(np.floor(EXCL * n))


def max_in_used(z):
    """(max, argmax) over bins [floor(0.1 n), n); NaN treated as -inf."""
    n = len(z)
    e0 = first_used(n)
    zz = np.where(np.isfinite(z[e0:]), z[e0:], -np.inf)
    j = int(np.argmax(zz))
    return float(zz[j]), e0 + j


def widths_in_bins(s):
    """Signal peak width measures (in 10 GeV bins) of a signal histogram s:
    fwhm = contiguous run of bins >= half the highest bin, around the highest bin;
    w68 = 16-84% quantile range of the signal's distribution (bins), sigma_eq = w68 / 2."""
    s = np.clip(np.asarray(s, float), 0, None)
    if s.sum() <= 0:
        return {'fwhm_bins': np.nan, 'w68_bins': np.nan, 'sigma_eq_bins': np.nan}
    j = int(np.argmax(s))
    half = s[j] / 2
    lo = j
    while lo > 0 and s[lo - 1] >= half:
        lo -= 1
    hi = j
    while hi < len(s) - 1 and s[hi + 1] >= half:
        hi += 1
    c = np.cumsum(s) / s.sum()
    q16 = float(np.searchsorted(c, 0.16))
    q84 = float(np.searchsorted(c, 0.84))
    return {'fwhm_bins': hi - lo + 1, 'w68_bins': q84 - q16, 'sigma_eq_bins': (q84 - q16) / 2}
