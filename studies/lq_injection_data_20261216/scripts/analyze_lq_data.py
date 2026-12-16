"""Analysis of the LQ injection into real CMS data (16 Dec 2026) and of the 15 Dec MC-based LQ injection, with the
paper's Global Analysis Algorithm (GAA) applied exactly as in ../../realdata_search_20261215/analyze_search.py.

Inputs (job outputs, copied from the cluster): data_alone.npz, scan_<sample>.npz, detail_<sample>.npz,
mc_scan_20261215.npz, build_log.json.

Definitions
  - scan bins: [floor(0.1 n), n) of each window; max Z = max of BumpNet's predicted Z there; position = bin centre;
  - flag: max Z > 5;
  - GAA (paper §4.2, our choices as on 15 Dec): seeds in decreasing max Z; family = seed + other flagged, unclaimed
    histograms within +-2 bins (+-20 GeV); keep the majority object type (e/m -> l, j/b -> j; tie -> seed's type);
    keep the highest-Z histogram per category (same category = same events = correlated); survives with >= 2;
  - family AT the LQ mass: a surviving family whose position (its seed's max-Z position) is within +-20 GeV
    (+-2 bins) of the nominal LQ mass; any other surviving family is a FALSE family;
  - detection fraction: share of the 100 pseudo-experiments with >= 1 family at the LQ mass;
  - best histogram: the one with the highest expected (Asimov, ESTIMATE) max Z; data: b = data counts; MC: b = MC;
    best-histogram detection: predicted max Z > 5 within +-2 bins of the expected peak position.
Background types: 'data' = real data + Poisson signal (this study); 'MC' = Poisson(MC + signal) (15 Dec study; its
B-only pseudo-experiments, Poisson(MC), are the MC reference). The MC study holds only the histograms that have a
signal histogram and pass the cuts (its build), not all data histograms.

    python analyze_lq_data.py JOB_DIR OUT_DIR
"""
import collections
import csv
import json
import math
import os
import re
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LogNorm  # noqa: E402
import numpy as np  # noqa: E402

J, OUT = sys.argv[1], sys.argv[2]
for d in ('results', 'plots'):
    os.makedirs(f'{OUT}/{d}', exist_ok=True)
THR, TOL = 5.0, 20.0
BLUE, ORANGE, INK, INK2, GRID, GREY = '#257de0', '#f47230', '#191919', '#666666', '#d9d9d9', '#9a9a9a'
SAMPLES = [('M500_pair', 500, 'pair'), ('M700_pair', 700, 'pair'), ('M1000_pair', 1000, 'pair'),
           ('M1300_pair', 1300, 'pair'), ('M1500_pair', 1500, 'pair'), ('M1600_single', 1600, 'single'),
           ('M2000_single', 2000, 'single')]
STR = ['nominal', 'z5']
LOG = json.load(open(f'{J}/build_log.json'))

OBJNAME = {'e': 'electron', 'm': 'muon', 'j': 'jet', 'b': 'b-jet'}


def parse(name):
    m = re.fullmatch(r'(?:ROI_)?mass_([a-z0-9]+)_cat_(\w+?)_width_10\.0', name)
    objs, cat = m.group(1), m.group(2)
    letters = re.findall(r'[a-z]', objs)
    typ = ''.join(sorted({'e': 'l', 'm': 'l', 'j': 'j', 'b': 'j'}[c] for c in letters))
    return objs, cat, typ


def plain_objs(objs):
    """'m1b0' -> 'muon 2 + b-jet 1' (objects are numbered from 0 by decreasing pT)."""
    return ' + '.join(f'{OBJNAME[c]} {int(k) + 1}' for c, k in re.findall(r'([a-z])(\d)', objs))


def plain_cat(cat):
    """'0ex_2mx_0jx_2bx' -> '0 e, 2 mu, 0 jets, 2 b-jets (exactly)'."""
    n = dict((k, int(v)) for v, k in re.findall(r'(\d+)([emjb])x', cat))
    return f"{n['e']} electrons, {n['m']} muons, {n['j']} jets, {n['b']} b-jets"


def plain_type(t):
    return ' + '.join({'l': 'lepton', 'j': 'jet'}[c] for c in sorted(t, key=lambda c: c != 'l'))


def gaa(idx, maxz, pos, typ, cat):
    """GAA on histograms idx (list), with dicts/arrays maxz, pos [GeV], typ, cat indexed by histogram id."""
    flagged = [i for i in idx if maxz[i] > THR]
    order = sorted(flagged, key=lambda i: -maxz[i])
    claimed, fams = set(), []
    for s in order:
        if s in claimed:
            continue
        mem = [s] + [j for j in order if j != s and j not in claimed and abs(pos[j] - pos[s]) <= TOL + 1e-6]
        claimed.update(mem)
        cnt = collections.Counter(typ[j] for j in mem)
        top = max(cnt.values())
        maj = typ[s] if cnt[typ[s]] == top else sorted(t for t, c in cnt.items() if c == top)[0]
        typed = [j for j in mem if typ[j] == maj]
        best = {}
        for j in typed:
            if cat[j] not in best or maxz[j] > maxz[best[cat[j]]]:
                best[cat[j]] = j
        kept = sorted(best.values(), key=lambda j: -maxz[j])
        fams.append({'seed': s, 'pos': float(pos[s]), 'type': maj, 'kept': kept, 'survives': len(kept) >= 2,
                     'seed_z': float(maxz[s])})
    return {'n_flagged': len(flagged), 'families': [f for f in fams if f['survives']]}


# ----------------------------------------------------------------------------------------------- data-based
DA = np.load(f'{J}/data_alone.npz', allow_pickle=True)
names = [str(n) for n in DA['names']]
NH = len(names)
OBJ, CAT, TYP = zip(*[parse(n) for n in names])
edges = DA['edges']
cent = 0.5 * (edges[:-1] + edges[1:])
d_pass = DA['passed']
d_pos_gev = np.where(d_pass, cent[np.clip(DA['start'] + DA['pos'], 0, 999)], np.nan)
d_maxz = DA['maxz']
g_alone = gaa(list(np.nonzero(d_pass)[0]), d_maxz, d_pos_gev, TYP, CAT)

R = {'label': 'VERIFIED BY RUNNING unless a key says ESTIMATE', 'data_alone': {
    'n_hist': NH, 'n_pass_cuts': int(d_pass.sum()), 'n_flagged': g_alone['n_flagged'],
    'n_families': len(g_alone['families']), 'max_maxz': float(np.nanmax(d_maxz)),
    'max_hist': names[int(np.nanargmax(d_maxz))], 'max_pos_gev': float(d_pos_gev[int(np.nanargmax(d_maxz))])},
    'build_log': {k: v for k, v in LOG.items() if k != 'samples'}, 'samples': {}}
d_alone_lq = {}

summary_rows, fam_rows_all, maps = [], [], {}
fam_store = {}       # (sample, strength, bg) -> list of (pe, family dict with names)


def fam_record(pe, f, nm, posfun, zfun):
    # 'seed' here = the LEAD histogram: the highest-Z histogram kept in the family (the GAA seed itself can be dropped
    # by the object-type rule); 'pos' stays the GAA seed's position (the family's mass position)
    return {'pe': pe, 'pos': f['pos'], 'type': f['type'], 'seed': nm[f['kept'][0]], 'seed_z': float(zfun(f['kept'][0])),
            'members': [nm[j] for j in f['kept']], 'member_z': [float(zfun(j)) for j in f['kept']],
            'member_pos': [float(posfun(j)) for j in f['kept']]}


for key, mass, prod in SAMPLES:
    S = np.load(f'{J}/scan_{key}.npz', allow_pickle=True)
    info = json.loads(str(S['info']))
    ex = json.loads(str(S['expected']))
    PASS, START, MAXZ, POS = S['passed'], S['start'], S['maxz'].astype(float), S['pos']
    NPE = PASS.shape[1]
    rs = {'info': info, 'strengths': {}}
    d_alone_lq[key] = [f for f in g_alone['families'] if abs(f['pos'] - mass) <= TOL]
    for ki, sname in enumerate(STR):
        exk = {r['hist']: r for r in ex if r['strength'] == ki and r['has_signal'] and r.get('pass')}
        rank = sorted(exk, key=lambda i: -exk[i]['zmax'])
        bi = rank[0]
        fams, nflag = [], []
        for p in range(NPE):
            idx = list(np.nonzero(PASS[ki, p])[0])
            pos = np.full(NH, np.nan)
            pos[idx] = cent[START[ki, p, idx] + POS[ki, p, idx]]
            g = gaa(idx, MAXZ[ki, p], pos, TYP, CAT)
            nflag.append(g['n_flagged'])
            for f in g['families']:
                fams.append(fam_record(p, f, names, lambda j: pos[j], lambda j: MAXZ[ki, p, j]))
        fam_store[(key, sname, 'data')] = fams
        # best histogram
        bpass = PASS[ki, :, bi]
        bz = MAXZ[ki, :, bi]
        bpos = np.where(bpass, cent[np.clip(START[ki, :, bi] + POS[ki, :, bi], 0, 999)], np.nan)
        epos = exk[bi]['zpos_gev']
        rs['strengths'][sname] = {
            'scale': float(S['scales'][ki]), 'best_hist': names[bi],
            'best_expected_maxZ_ESTIMATE': exk[bi]['zmax'], 'best_expected_pos_gev': epos,
            'best_fwhm_bins': exk[bi].get('fwhm_bins'), 'best_pred_maxZ_mean': float(np.nanmean(bz)),
            'best_pred_maxZ_sd': float(np.nanstd(bz, ddof=1)), 'best_pred_pos_median': float(np.nanmedian(bpos)),
            'best_pass_fraction': float(bpass.mean()),
            'best_detected_fraction': float(np.mean(bpass & (bz > THR) & (np.abs(bpos - epos) <= TOL + 1e-6))),
            'data_alone_best_maxZ': float(d_maxz[bi]) if d_pass[bi] else None,
            'top3_expected': [(names[i], exk[i]['zmax'], exk[i]['zpos_gev']) for i in rank[:3]],
            'n_flagged_mean': float(np.mean(nflag)),
            'n_start_moved_by_signal_expected': int(sum(r.get('peak_start_moved_by_signal', 0) for r in exk.values())),
            'injected_events_in_best_window_mean': float(S['nsig_window'][ki, :, bi].mean())}
    R['samples'][key] = rs

# ----------------------------------------------------------------------------------------------- MC-based
M = np.load(f'{J}/mc_scan_20261215.npz', allow_pickle=True)
mrow, mkind, mpe, mmaxz, mpos = M['row'], M['kind'], M['pe'], M['maxz'].astype(float), M['pos']
mname = [str(n) for n in M['name']]
mOBJ, mCAT, mTYP = zip(*[parse(n) for n in mname])
mcent = 0.5 * (M['edges'][:-1] + M['edges'][1:])
mposg = mcent[M['start'][mrow] + mpos]
mc_info = {}
order = np.lexsort((mrow, mpe, mkind))
for si, (key, mass, prod) in enumerate(SAMPLES):
    assert str(M['sample_keys'][si]) == key
    for ki, sname in enumerate(STR):
        rows = np.nonzero((M['sample'] == si) & (M['strength'] == ki))[0]
        bi = int(rows[np.argmax(M['true_zmax'][rows])])
        epos = float(mcent[M['start'][bi] + M['true_zpos'][bi]])
        sel = np.isin(mrow, rows)
        out = {}
        for kind, kname in ((0, 'MC'), (1, 'MC B-only')):
            fams, nflag = [], []
            t = np.nonzero(sel & (mkind == kind))[0]
            by_pe = collections.defaultdict(list)
            for x in t:
                by_pe[int(mpe[x])].append(x)
            for p in sorted(by_pe):
                xs = by_pe[p]
                mz = {int(mrow[x]): mmaxz[x] for x in xs}
                ps = {int(mrow[x]): mposg[x] for x in xs}
                g = gaa(list(mz), mz, ps, mTYP, mCAT)
                nflag.append(g['n_flagged'])
                for f in g['families']:
                    fams.append(fam_record(p, f, mname, lambda j: ps[j], lambda j: mz[j]))
            fam_store[(key, sname, kname)] = fams
            bt = np.nonzero((mrow == bi) & (mkind == kind))[0]
            bz, bp = mmaxz[bt], mposg[bt]
            out[kname] = {'n_flagged_mean': float(np.mean(nflag)), 'npe': len(by_pe), 'best_hist': mname[bi],
                          'best_true_maxZ_ESTIMATE': float(M['true_zmax'][bi]), 'best_expected_pos_gev': epos,
                          'best_pred_maxZ_mean': float(bz.mean()), 'best_pred_maxZ_sd': float(bz.std(ddof=1)),
                          'best_pred_pos_median': float(np.median(bp)),
                          'best_detected_fraction': float(np.mean((bz > THR) & (np.abs(bp - epos) <= TOL + 1e-6))),
                          'n_hist': len(rows)}
        mc_info[(key, sname)] = out
        R['samples'][key]['strengths'][sname]['MC'] = out


# ----------------------------------------------------------------------------------------------- tables
def frac_pe_at_mass(fams, mass, npe=100):
    return len({f['pe'] for f in fams if abs(f['pos'] - mass) <= TOL + 1e-6}) / npe


def false_per_pe(fams, mass, npe=100):
    c = collections.Counter(f['pe'] for f in fams if abs(f['pos'] - mass) > TOL + 1e-6)
    v = np.array([c.get(p, 0) for p in range(npe)])
    return float(v.mean()), float(v.std(ddof=1))


def cluster(fams):
    """Group families of one (sample, strength, background) across pseudo-experiments: anchor = the family with the
    most same-type families within +-20 GeV; its cluster = all unassigned same-type families within +-20 GeV."""
    if not fams:
        return []
    pos = np.array([f['pos'] for f in fams])
    typ = np.array([f['type'] for f in fams])
    sz = np.array([f['seed_z'] for f in fams])
    A = (np.abs(pos[:, None] - pos[None, :]) <= TOL + 1e-6) & (typ[:, None] == typ[None, :])
    alive = np.ones(len(fams), bool)
    out = []
    while alive.any():
        dens = np.where(alive, (A & alive[None, :]).sum(1), -1)
        cand = np.nonzero(dens == dens.max())[0]
        a = cand[np.argmax(sz[cand])]
        mem = np.nonzero(A[a] & alive)[0]
        out.append([fams[j] for j in mem])
        alive[mem] = False
    return out


ref_hdr = None
for key, mass, prod in SAMPLES:
    for ki, sname in enumerate(STR):
        rs = R['samples'][key]['strengths'][sname]
        for bg in ('data', 'MC', 'MC B-only'):
            fams = fam_store[(key, sname, bg)]
            fr = frac_pe_at_mass(fams, mass)
            fm, fsd = false_per_pe(fams, mass)
            if bg == 'data':
                ref_fr = float(len(d_alone_lq[key]) > 0)
                ref_false = float(len(g_alone['families']) - len(d_alone_lq[key]))
                b = rs
                exz, prz, prsd = b['best_expected_maxZ_ESTIMATE'], b['best_pred_maxZ_mean'], b['best_pred_maxZ_sd']
                bdet, bh, bpos = b['best_detected_fraction'], b['best_hist'], b['best_expected_pos_gev']
                nfl = b['n_flagged_mean']
            else:
                o = mc_info[(key, sname)][bg]
                exz, prz, prsd, bdet = o['best_true_maxZ_ESTIMATE'], o['best_pred_maxZ_mean'], o['best_pred_maxZ_sd'], o['best_detected_fraction']
                bh, bpos, nfl = o['best_hist'], o['best_expected_pos_gev'], o['n_flagged_mean']
                bo = fam_store[(key, sname, 'MC B-only')]
                ref_fr = frac_pe_at_mass(bo, mass)
                ref_false = false_per_pe(bo, mass)[0]
            o, c, t = parse(bh)
            row = {'sample': key, 'lq_mass_GeV': mass, 'production': prod, 'strength': sname,
                   'signal_scale_factor': f"{(rs['scale'] if bg == 'data' else float(M['scale'][[s[0] for s in SAMPLES].index(key), ki])):.4g}",
                   'background': bg, 'n_pseudo_experiments': 100,
                   'detection_fraction_family_at_LQ_mass': round(fr, 3),
                   'mean_false_families_per_pe': round(fm, 3), 'sd_false_families_per_pe': round(fsd, 3),
                   'mean_flagged_histograms_per_pe': round(nfl, 2),
                   'reference_family_at_LQ_mass_without_signal': round(ref_fr, 3),
                   'reference_false_families_without_signal': round(ref_false, 3),
                   'best_histogram': bh, 'best_histogram_final_state': plain_cat(c),
                   'best_histogram_objects': plain_objs(o), 'best_expected_peak_GeV': bpos,
                   'best_expected_maxZ_ESTIMATE': round(exz, 3), 'best_predicted_maxZ_mean': round(prz, 3),
                   'best_predicted_maxZ_sd': round(prsd, 3), 'best_histogram_detection_fraction': round(bdet, 3)}
            if bg != 'MC B-only':
                summary_rows.append(row)
            else:
                R['samples'][key]['strengths'][sname]['MC_Bonly_summary'] = row
            if bg == 'MC B-only':
                continue
            for cl in cluster(fams):
                pes = {f['pe'] for f in cl}
                seeds = collections.Counter(f['seed'] for f in cl)
                seed = seeds.most_common(1)[0][0]
                so, sc, st = parse(seed)
                memc = collections.Counter(m for f in cl for m in f['members'])
                mem_txt = '; '.join(f"{parse(m)[0]} {parse(m)[1]} ({v / 100:.2f})" for m, v in memc.most_common())
                posv = [f['pos'] for f in cl]
                fam_rows_all.append({
                    'sample': key, 'lq_mass_GeV': mass, 'strength': sname, 'background': bg,
                    'at_LQ_mass': 'yes' if abs(np.median(posv) - mass) <= TOL + 1e-6 else 'no',
                    'n_families_outside_pm20GeV_of_LQ_mass': sum(abs(p - mass) > TOL + 1e-6 for p in posv),
                    'fraction_of_pseudo_experiments': round(len(pes) / 100, 3),
                    'mass_position_GeV_median': float(np.median(posv)),
                    'mass_position_GeV_min': float(min(posv)), 'mass_position_GeV_max': float(max(posv)),
                    'object_combination_type': plain_type(cl[0]['type']),
                    'lead_histogram': seed, 'lead_final_state_category': plain_cat(sc),
                    'lead_object_combination': plain_objs(so),
                    'predicted_maxZ_median': round(float(np.median([f['seed_z'] for f in cl])), 2),
                    'predicted_maxZ_min': round(float(min(f['seed_z'] for f in cl)), 2),
                    'predicted_maxZ_max': round(float(max(f['seed_z'] for f in cl)), 2),
                    'n_histograms_median': float(np.median([len(f['members']) for f in cl])),
                    'n_histograms_max': max(len(f['members']) for f in cl),
                    'members_with_fraction_of_PEs': mem_txt})

fam_rows_all.sort(key=lambda r: ([s[0] for s in SAMPLES].index(r['sample']), STR.index(r['strength']),
                                 r['background'], -r['fraction_of_pseudo_experiments']))


def write_csv(path, rows):
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


write_csv(f'{OUT}/results/results_summary.csv', summary_rows)
write_csv(f'{OUT}/results/results_families_all.csv', fam_rows_all)
main = [r for r in fam_rows_all if r['at_LQ_mass'] == 'yes' or r['fraction_of_pseudo_experiments'] >= 0.05]
write_csv(f'{OUT}/results/results_families.csv', main)
R['n_family_rows_all'] = len(fam_rows_all)
R['n_family_rows_main'] = len(main)

# typical family at the LQ mass (modal kept-member set)
for key, mass, prod in SAMPLES:
    for sname in STR:
        for bg in ('data', 'MC'):
            fl = [f for f in fam_store[(key, sname, bg)] if abs(f['pos'] - mass) <= TOL + 1e-6]
            if not fl:
                R['samples'][key]['strengths'][sname][f'typical_family_{bg}'] = None
                continue
            sets = collections.Counter(tuple(sorted(f['members'])) for f in fl)
            ms, nms = sets.most_common(1)[0]
            R['samples'][key]['strengths'][sname][f'typical_family_{bg}'] = {
                'n_families_at_mass': len(fl), 'modal_member_set': [f'{parse(m)[0]} {parse(m)[1]}' for m in ms],
                'modal_set_count': nms, 'type': plain_type(collections.Counter(f['type'] for f in fl).most_common(1)[0][0]),
                'pos_median': float(np.median([f['pos'] for f in fl])),
                'seed_z_median': float(np.median([f['seed_z'] for f in fl])),
                'seed_z_q16_84': [float(np.percentile([f['seed_z'] for f in fl], q)) for q in (16, 84)],
                'n_members_median': float(np.median([len(f['members']) for f in fl])),
                'member_freq': {f'{parse(m)[0]} {parse(m)[1]}': round(v / 100, 2) for m, v in
                                collections.Counter(m for f in fl for m in f['members']).most_common(8)}}

json.dump(R, open(f'{OUT}/results/results_lq_data.json', 'w'), indent=1, default=float)

# ----------------------------------------------------------------------------------------------- plots
plt.rcParams.update({'font.size': 9, 'axes.edgecolor': INK2, 'axes.labelcolor': INK, 'xtick.color': INK2,
                     'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})


def fig18(key, mass):
    D = np.load(f'{J}/detail_{key}.npz', allow_pickle=True)
    keys = [tuple(k) for k in D['keys']]
    ekeys = [tuple(k) for k in D['exp_keys']]
    for ki, sname in enumerate(STR):
        top = R['samples'][key]['strengths'][sname]['top3_expected']
        hs = [names.index(t[0]) for t in top]
        fig, ax = plt.subplots(3, len(hs), figsize=(4.6 * len(hs), 8.2), squeeze=False, sharex='col')
        for c, i in enumerate(hs):
            if (ki, 0, i) not in keys:
                continue
            x = keys.index((ki, 0, i))
            st, en = int(D['start'][x]), int(D['end'][x])
            xc = cent[st:en]
            dat, sig, z = D['data'][x], D['sig'][x], D['z'][x]
            n = en - st
            e0 = int(math.floor(0.1 * n))
            for r in range(3):
                ax[r, c].axvspan(xc[0] - 5, xc[e0] - 5, color=GRID, alpha=0.6, lw=0)
                ax[r, c].axvline(mass, color=INK2, ls=':', lw=1)
            a = ax[0, c]
            a.step(xc, dat + sig, where='mid', color=ORANGE, lw=1.5, label='data + injected signal (PE 0)')
            a.step(xc, dat, where='mid', color=BLUE, lw=1.2, label='data alone')
            a.set_yscale('log')
            a.set_title(f'{OBJ[i]}  {CAT[i]}', fontsize=9)
            a = ax[1, c]
            a.step(xc, sig, where='mid', color=ORANGE, lw=1.5, label='injected signal, PE 0 (events)')
            if (ki, i) in ekeys:
                y = ekeys.index((ki, i))
                es, ee = int(D['exp_start'][y]), int(D['exp_end'][y])
                a.plot(cent[es:ee], D['exp_s'][y], color=INK, lw=1, label='expected signal')
                ax[2, c].plot(cent[es:ee], D['exp_z'][y], color=INK, lw=1, ls='--',
                              label='expected per-bin Z (Asimov, b = data; ESTIMATE)')
            a = ax[2, c]
            a.plot(xc, z, color=ORANGE, lw=1.5, label='BumpNet Z, data + signal (PE 0)')
            if d_pass[i]:
                ds, de = int(DA['start'][i]), int(DA['end'][i])
                a.plot(cent[ds:de], DA['z'][i], color=BLUE, lw=1.2, label='BumpNet Z, data alone')
            a.axhline(THR, color=INK2, lw=0.8)
            a.set_xlabel('mass [GeV]')
            lo = max(xc[0] - 5, mass - 900)
            hi = min(xc[-1] + 5, mass + 1100)
            a.set_xlim(lo, hi)
        ax[0, 0].set_ylabel('events / 10 GeV')
        ax[1, 0].set_ylabel('signal events / 10 GeV')
        ax[2, 0].set_ylabel('significance Z')
        for r in range(3):
            ax[r, 0].legend(fontsize=7, frameon=False, loc='upper right')
        sc = R['samples'][key]['strengths'][sname]['scale']
        fig.suptitle(f'LQ {key.replace("_", " ")} injected into CMS 2016 data, {sname} (signal x {sc:.3g}); '
                     f'grey = first 10% excluded; dotted = LQ mass', fontsize=10)
        fig.tight_layout()
        fig.savefig(f'{OUT}/plots/fig18_data_{key}_{sname}.png', dpi=110)
        plt.close(fig)


def fig20(key, mass):
    panels = [(s, bg) for bg in ('data', 'MC') for s in STR]
    allpos = [p for s, bg in panels for f in fam_store[(key, s, bg)] for p in f['member_pos']]
    xmax = max(2.0 * mass, (max(allpos) + 100) if allpos else 0, 1200)
    xb = np.arange(0, xmax + 20, 20)
    yb = np.arange(5, 30.5, 0.5)
    norm = LogNorm(vmin=0.01, vmax=3)
    fig, ax = plt.subplots(2, 2, figsize=(12, 7.5), sharex=True, sharey=True)
    m = None
    for a, (sname, bg) in zip(ax.flat, panels):
        fl = fam_store[(key, sname, bg)]
        xs = [p for f in fl for p in f['member_pos']]
        ys = [min(z, 29.9) for f in fl for z in f['member_z']]
        H, _, _ = np.histogram2d(xs, ys, bins=(xb, yb))
        H = np.where(H > 0, H / 100.0, np.nan)
        m = a.pcolormesh(xb, yb, H.T, cmap='Blues', norm=norm)
        a.axvline(mass, color=ORANGE, lw=1, ls=':')
        fr = frac_pe_at_mass(fl, mass)
        fm = false_per_pe(fl, mass)[0]
        a.set_title(f'{bg}-based, {sname}\nfamily at the LQ mass in {fr:.0%} of PEs; '
                    f'{fm:.2f} false families per PE', fontsize=8)
        a.grid(color=GRID, lw=0.4)
    for a in ax[1]:
        a.set_xlabel('mass position of the max Z [GeV]')
    for a in ax[:, 0]:
        a.set_ylabel('predicted max Z')
    fig.colorbar(m, ax=ax, label='histograms per pseudo-experiment (members of GAA-surviving families)', shrink=0.8)
    fig.suptitle(f'LQ {key.replace("_", " ")}: histograms in GAA-surviving families, 100 pseudo-experiments '
                 f'(dotted = LQ mass)', fontsize=10)
    fig.savefig(f'{OUT}/plots/fig20_{key}.png', dpi=110, bbox_inches='tight')
    plt.close(fig)


for key, mass, prod in SAMPLES:
    fig18(key, mass)
    fig20(key, mass)

# summary plot: detection fraction and false families, data vs MC
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
xs = np.arange(len(SAMPLES))
for sname, mk in (('nominal', 'o'), ('z5', 's')):
    for bg, col in (('data', BLUE), ('MC', ORANGE)):
        rr = [r for r in summary_rows if r['strength'] == sname and r['background'] == bg]
        ax[0].plot(xs, [r['detection_fraction_family_at_LQ_mass'] for r in rr], marker=mk, color=col, lw=1.5,
                   ls='-' if sname == 'nominal' else '--', ms=7, label=f'{bg}-based, {sname}')
        ax[1].plot(xs, [r['mean_false_families_per_pe'] for r in rr], marker=mk, color=col, lw=1.5,
                   ls='-' if sname == 'nominal' else '--', ms=7, label=f'{bg}-based, {sname}')
for sname, ls in (('nominal', '-'), ('z5', '--')):
    rr = [r for r in summary_rows if r['strength'] == sname and r['background'] == 'MC']
    ax[0].plot(xs, [r['reference_family_at_LQ_mass_without_signal'] for r in rr], color=GREY, lw=1.2, ls=ls,
               label=f'MC B-only (no signal), same histograms as MC {sname}')
    ax[1].plot(xs, [r['reference_false_families_without_signal'] for r in rr], color=GREY, lw=1.2, ls=ls,
               label=f'MC B-only (no signal), {sname} set')
for a in ax:
    a.set_xticks(xs, [s[0].replace('_', '\n') for s in SAMPLES])
    a.grid(axis='y', color=GRID, lw=0.6)
ax[0].set_ylabel('share of PEs with a GAA family at the LQ mass')
ax[0].set_ylim(-0.03, 1.03)
ax[1].set_ylabel('false families per pseudo-experiment')
ax[1].set_ylim(-0.2, 10)
ax[0].legend(frameon=False, fontsize=7)
ax[1].legend(frameon=False, fontsize=7, loc='center right')
fig.suptitle('LQ injection, GAA families: data-based vs MC-based (100 pseudo-experiments each). Data alone: 0 families', fontsize=10)
fig.tight_layout()
fig.savefig(f'{OUT}/plots/summary_detection_false_families.png', dpi=110)
plt.close(fig)
print(json.dumps({k: v for k, v in R.items() if k != 'samples'}, indent=1, default=float))
for r in summary_rows:
    print(r['sample'], r['strength'], r['background'], r['signal_scale_factor'], r['detection_fraction_family_at_LQ_mass'],
          r['mean_false_families_per_pe'], r['reference_false_families_without_signal'],
          r['best_expected_maxZ_ESTIMATE'], r['best_predicted_maxZ_mean'], r['best_histogram_detection_fraction'])
