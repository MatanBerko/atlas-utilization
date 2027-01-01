"""Builds the three delivery folders from the job's output. Reads nothing else. Each output folder must not exist.  python make_deliveries.py RESULTS_DIR OUT_ROOT TABLES_DIR [main ariel check]"""
import csv, json, os, shutil, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from plotlib import LUMI, draw, draw_check, info, used0
R, ROOT, TAB = sys.argv[1:4]; WHAT = sys.argv[4:] or ['main', 'ariel', 'check']
MAIN, ARI, CHK = (f'{ROOT}/BumpNet_CMS2016_{x}_2027-01-01' for x in ('delivery', 'for_Ariel', 'check_against_Maryna'))
A = np.load(f'{R}/data_scan.npz', allow_pickle=True); M = np.load(f'{R}/mc_lq_scan.npz', allow_pickle=True)
NAMES = [str(x) for x in M['names']]; STAT = [str(x) for x in M['status']]; IX = M['index']; F = lambda x: np.asarray(x, float)
T = {}
for t, (s, h) in enumerate(zip(M['sample'], M['hist'])):
    T[int(s), NAMES[h]] = dict(e=F(M['edges'][t]), b=F(M['background'][t]), g=F(M['signal'][t]), zt=np.nan_to_num(F(M['zlr_template'][t])), shape=STAT[h], ztrue=float(M['z_true_shape'][t]), pe=[])
keys = list(T)
CO, ZB, ZL = M['counts'], M['z_bumpnet'], M['zlr_pe']
for i, (t, k) in enumerate(IX): assert len(T[keys[t]]['pe']) == k; T[keys[t]]['pe'].append(i)
DATA = {str(n): dict(e=F(e), d=F(d), z=F(z)) for n, e, d, z in zip(A['names'], A['edges'], A['data'], A['z_data'])}
MASS = {1: 500, 2: 700, 3: 1000}; SUB = {0: f'Smoothed CMS MC, Poisson fluctuated, {LUMI}', 'd': f'CMS 2016 data, {LUMI}'}
for s, m in MASS.items(): SUB[s] = f'Smoothed CMS MC + LQ ({m} GeV), Poisson fluctuated, {LUMI}'
ESIG = {(int(r['lq_mass']), r['histogram']): r for r in csv.DictReader(open(f'{TAB}/expected_significance.csv'))}


def zmax(z, c=None, half=2):
    a, b = used0(len(z)), len(z)
    if c is not None: a, b = max(a, c - half), min(b, c + half + 1)
    k = a + int(np.nanargmax(z[a:b])); return float(z[k]), k


def peak(x): return zmax(x['zt'])[1]


def wcsv(path, rows):
    with open(path, 'w', newline='') as f: w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)


def _d(a): return draw(*a[0], **a[1])


def drawall(jobs):
    with ProcessPoolExecutor(max_workers=8) as ex: list(ex.map(_d, jobs, chunksize=4))


def stats100(x, lq):
    """(per-PE highest BumpNet Z, chosen PE, per-PE highest Z_LR, expected-peak bin) by the rules of DEFINITIONS.md"""
    c = peak(x) if lq else None; assert len(x['pe']) == 100
    v = np.array([zmax(F(ZB[i]), c)[0] for i in x['pe']]); l = np.array([zmax(F(ZL[i]), c)[0] for i in x['pe']]); return v, int(np.argmin(np.abs(v - np.median(v)))), l, c


PARTS = [('d', '1_data', 3, DATA), *((s, d, t, {n: x for (q, n), x in T.items() if q == s}) for s, d, t in ((0, '2_MC', 3), (1, '3_LQ_on_MC/500_GeV', 5), (2, '3_LQ_on_MC/700_GeV', 5), (3, '3_LQ_on_MC/1000_GeV', 5)))]


def main_delivery():
    os.makedirs(MAIN); jobs, summary = [], []
    for s, folder, thr, H in PARTS:
        O = f'{MAIN}/{folder}'; top = f"highest_Z_{thr}_or_more"; rows, perbin = [], []
        for n in sorted(H, key=lambda n: info(n)['sort']):
            x, q = H[n], info(n); e = x['e']
            d, z = (x['d'], x['z']) if s == 'd' else (F(CO[x['pe'][0]]), F(ZB[x['pe'][0]])); zl = None if s == 'd' else F(ZL[x['pe'][0]]); m, k = zmax(z); e0 = used0(len(d))
            path = f"all_histograms/{q['folder']}/{q['file']}{'' if s in ('d', 0) else f'__LQ{MASS[s]}'}.png"; os.makedirs(os.path.dirname(f'{O}/{path}'), exist_ok=True)
            r = dict(rank=0, final_state=q['fs'], mass=q['mass'], max_Z=f'{m:.3f}', position_GeV=int(e[k] + 5), scanned_from_GeV=int(e[e0]), scanned_to_GeV=int(e[-1]), window_from_GeV=int(e[0]), n_bins=len(d), n_events=int(round(d.sum())))
            if s != 'd': lm, lk = zmax(np.nan_to_num(zl)); r.update(max_Z_LR=f'{lm:.3f}', Z_LR_position_GeV=int(e[lk] + 5), shape_in_training=x['shape'])
            if s in MASS:
                c = peak(x); w = ESIG[MASS[s], n]; assert int(w['expected_peak_bin']) == c and abs(float(w['expected_Z']) - x['zt'][c]) < 1e-3
                r.update(expected_peak_GeV=int(e[c] + 5), expected_Z_LR=f"{x['zt'][c]:.3f}", max_Z_within_2_bins_of_expected_peak=f'{zmax(z, c)[0]:.3f}', LQ_events_expected=f"{float(w['lq_total']):.4g}", LQ_events_in_window=f"{x['g'].sum():.4g}", LQ_fraction_outside_window=f"{float(w['fraction_outside']):.4f}")
            r.update(histogram_name=n, file=path); rows.append((-m, q['sort'], r)); kw = {} if s == 'd' else dict(b=x['b'], zlr=np.nan_to_num(zl), label='pseudo-experiment (error bars: √N)')
            if s in MASS: kw.update(sig=x['g'], lq=MASS[s])
            jobs.append(((f'{O}/{path}', n, e, d, z, SUB[s]), kw))
            for j in range(len(d)):
                v = dict(histogram=n, bin_low_GeV=int(e[j]), bin_high_GeV=int(e[j + 1]), count=int(round(d[j])), bumpnet_Z=f'{z[j]:.4f}')
                if s != 'd': v.update(Z_LR=f'{np.nan_to_num(zl)[j]:.4f}', smooth_background=f"{x['b'][j]:.5g}")
                if s in MASS: v.update(LQ_expected=f"{x['g'][j]:.5g}", Z_LR_unfluctuated=f"{x['zt'][j]:.4f}")
                perbin.append({**v, 'excluded': 'yes' if j < e0 else 'no'})
        rows = [r for _, _, r in sorted(rows, key=lambda r: r[:2])]
        for i, r in enumerate(rows, 1): r['rank'] = i
        wcsv(f'{O}/INDEX.csv', rows); wcsv(f'{O}/Z_values_per_bin.csv', perbin)
        summary.append(dict(part=folder, histograms=len(rows), **{f'Z_at_least_{t}': sum(float(r['max_Z']) >= t for r in rows) for t in (3, 4, 5)}, highest_Z=rows[0]['max_Z'], highest_Z_position_GeV=rows[0]['position_GeV'], highest_Z_histogram=rows[0]['histogram_name'],
                            **{f'Z_LR_at_least_{t}': '' if s == 'd' else sum(float(r['max_Z_LR']) >= t for r in rows) for t in (3, 4, 5)}))
        H2 = [(r, f"{r['rank']:02d}_Z{float(r['max_Z']):.2f}_{os.path.basename(r['file'])}") for r in rows if float(r['max_Z']) >= thr]; os.makedirs(f'{O}/{top}'); x = [(f"{O}/{r['file']}", f'{O}/{top}/{f}') for r, f in H2]
        if not H2: open(f'{O}/{top}/NONE.txt', 'w').write(f'No histogram has a highest Z of {thr} or more.\n')
        jobs.append(x)
    copies = [c for j in jobs if isinstance(j, list) for c in j]; drawall([j for j in jobs if isinstance(j, tuple)]); [shutil.copyfile(a, b) for a, b in copies]
    shutil.copyfile(f'{R}/not_scanned.csv', f'{MAIN}/1_data/not_scanned.csv'); det = detection(); wcsv(f'{MAIN}/3_LQ_on_MC/detection_rate.csv', det); wcsv(f'{TAB}/detection_rate.csv', det); wcsv(f'{TAB}/summary.csv', summary); wcsv(f'{MAIN}/summary.csv', summary)
    print(json.dumps(summary, indent=0)); [print(r) for r in det]


def detection():
    out = []
    for r in csv.DictReader(open(f'{TAB}/top10.csv')):
        m, n = int(r['lq_mass']), r['histogram']; s = {v: k for k, v in MASS.items()}[m]; x, x0 = T[s, n], T[0, n]; c = peak(x); q = info(n)
        v, _, l, _ = stats100(x, True); w = np.array([zmax(F(ZB[i]), c)[0] for i in x0['pe']]); assert len(w) == 100
        strict = lambda y: sum(z >= 5 and abs(k - c) <= 2 for z, k in (zmax(F(ZB[i])) for i in y['pe'])); p = np.percentile(v, [16, 50, 84])
        out.append(dict(LQ_mass=m, rank=int(r['rank']), final_state=q['fs'], mass=q['mass'], expected_peak_GeV=int(x['e'][c] + 5), expected_Z_LR=f"{x['zt'][c]:.2f}", LQ_fraction_outside_window=f"{float(r['fraction_outside']):.3f}", found_of_100_with_LQ=int((v >= 5).sum()), found_of_100_without_LQ=int((w >= 5).sum()),
                        found_of_100_with_LQ_if_highest_of_histogram=strict(x), found_of_100_without_LQ_if_highest_of_histogram=strict(x0), median_Z=f'{p[1]:.2f}', Z_16pct=f'{p[0]:.2f}', Z_84pct=f'{p[2]:.2f}', Z_LR_found_of_100_with_LQ=int((l >= 5).sum()), shape_in_training=x['shape'], histogram_name=n))
    return out


def ariel():
    from dlib import ARIEL
    os.makedirs(ARI); jobs, rows, lab = [], [], 'pseudo-experiment (error bars: √N)'
    for fs, (cat, ms) in ARIEL.items():
        os.makedirs(f'{ARI}/{fs}')
        for mm in ms:
            n = f'mass_{mm}_cat_{cat}_width_10.0'; q = info(n, True); f = q['file'].split('__')[1]; base = dict(final_state=fs, mass=q['mass'])
            x = DATA[n]; m, k = zmax(x['z']); p = f'{fs}/{f}__data.png'; jobs.append(((f'{ARI}/{p}', n, x['e'], x['d'], x['z'], SUB['d']), dict(single_plain=True)))
            rows.append({**base, 'sample': 'data', 'LQ_mass_GeV': '', 'position_GeV': int(x['e'][k] + 5), 'Z': f'{m:.2f}', 'median_Z': '', 'Z_16pct': '', 'Z_84pct': '', 'N_of_100_with_Z_5_or_more': '', 'expected_peak_GeV': '', 'LQ_events_expected': '', 'LQ_fraction_outside_window': '', 'network': 'DATA', 'file': p, 'histogram_name': n})
            for s in (0, 1, 2):
                if (s, n) not in T: continue
                x = T[s, n]; v, i, l, c = stats100(x, s > 0); j = x['pe'][i]; d, z = F(CO[j]), F(ZB[j]); m, k = zmax(z, c); assert abs(m - v[i]) < 1e-9; pc = np.percentile(v, [16, 50, 84]); w = ESIG.get((MASS.get(s), n))
                p = f"{fs}/{f}__MC{'' if s == 0 else f'_plus_LQ{MASS[s]}'}.png"; kw = dict(b=x['b'], zlr=np.nan_to_num(F(ZL[j])), label=lab, single_plain=True, circle=k, head=(f'Z = {m:.2f} at {x["e"][k] + 5:.0f} GeV', f'100 pseudo-experiments: median {pc[1]:.2f}, 16–84%: {pc[0]:.2f} to {pc[2]:.2f}, Z ≥ 5 in {(v >= 5).sum()}'))
                if s: kw.update(sig=x['g'], lq=MASS[s])
                jobs.append(((f'{ARI}/{p}', n, x['e'], d, z, SUB[s]), kw))
                rows.append({**base, 'sample': 'MC' if s == 0 else 'MC + LQ', 'LQ_mass_GeV': MASS.get(s, ''), 'position_GeV': int(x['e'][k] + 5), 'Z': f'{m:.2f}', 'median_Z': f'{pc[1]:.2f}', 'Z_16pct': f'{pc[0]:.2f}', 'Z_84pct': f'{pc[2]:.2f}', 'N_of_100_with_Z_5_or_more': int((v >= 5).sum()), 'expected_peak_GeV': '' if c is None else int(x['e'][c] + 5),
                             'LQ_events_expected': '' if w is None else f"{float(w['lq_total']):.3g}", 'LQ_fraction_outside_window': '' if w is None else f"{float(w['fraction_outside']):.3f}", 'network': 'MC', 'file': p, 'histogram_name': n})
    drawall(jobs); wcsv(f'{ARI}/results.csv', rows); wcsv(f'{TAB}/ariel_results.csv', rows); print('Ariel: plots', len(jobs))
    for r in rows: print(r['final_state'], r['mass'], r['sample'], r['LQ_mass_GeV'], '| Z', r['Z'], 'at', r['position_GeV'], '| median', r['median_Z'], r['Z_16pct'], r['Z_84pct'], 'N', r['N_of_100_with_Z_5_or_more'], '| exp peak', r['expected_peak_GeV'], 'out', r['LQ_fraction_outside_window'], 'n', r['LQ_events_expected'])


def check():
    from dlib import CHECK
    os.makedirs(CHK); x = T[9, CHECK]; e = x['e']; v, i, l, c = stats100(x, True); j = x['pe'][i]; pz, pl = np.percentile(v, [16, 50, 84]), np.percentile(l, [16, 50, 84])
    full = T[2, CHECK]; a = {m: np.percentile([zmax(F(Z[q]))[0] for q in x['pe']], [16, 50, 84]) for m, Z in (('bn', ZB), ('lr', ZL))}; at = lambda y, g: float(y[int((g - e[0]) // 10)]); rg = lambda p: f'{p[1]:.2f} ({p[0]:.2f} to {p[2]:.2f})'
    draw_check(f'{CHK}/comparison_plot.png', e, F(CO[j]), F(ZB[j]), np.nan_to_num(F(ZL[j])), x['b'], x['g'], c, '2 muons + 1 jet + 1 b-jet: m(μ2, b1)', f'template Z_LR = {x["zt"][c]:.2f} (half lumi)', f'Smoothed CMS MC + LQ (700 GeV), Poisson fluctuated, half luminosity (8.2 fb⁻¹)  ·  pseudo-experiment closest to the median of 100')
    rows = [('Z_LR of the unfluctuated template, 1-bin Gaussian hypothesis', '5.58 (printed)', f"{x['zt'][c]:.2f}"), ('Z_LR of the unfluctuated template, true LQ shape as hypothesis', '5.58 (printed)', f"{x['ztrue']:.2f}"), ('True signal bin [GeV]', '695 (printed)', f'{e[c] + 5:.0f}'),
            ('Smooth background per bin at 75 GeV', 'about 3,400 (by eye)', f"{at(x['b'], 75):,.0f}"), ('Smooth background per bin at 695 GeV', 'about 4 (by eye)', f"{at(x['b'], 695):.2f}"), ('Background + LQ per bin at 695 GeV', 'about 10-11 (by eye)', f"{at(x['b'] + x['g'], 695):.2f}"),
            ('Highest Z_LR in a PE, within 2 bins of the peak: median (16-84%)', 'about 7 (one PE, by eye)', rg(pl)), ('Highest BumpNet Z in a PE, within 2 bins of the peak: median (16-84%)', 'about 6 (one PE, by eye)', rg(pz)),
            ('Highest Z_LR in a PE, all scanned bins: median (16-84%)', 'about 7 (one PE, by eye)', rg(a['lr'])), ('Highest BumpNet Z in a PE, all scanned bins: median (16-84%)', 'about 6 (one PE, by eye)', rg(a['bn'])),
            ('PEs with BumpNet Z of 5 or more at the peak, of 100', '-', str(int((v >= 5).sum())))]
    wcsv(f'{CHK}/comparison_table.csv', [dict(quantity=q, Maryna=h, ours=o) for q, h, o in rows]); [print(r) for r in rows]
    print('PEs with Z_LR >= 7 near the peak', int((l >= 7).sum()), 'BumpNet >= 6', int((v >= 6).sum()), '| both', int(((l >= 7) & (v >= 6)).sum()), '| plotted PE', i, 'BumpNet', round(v[i], 2), 'Z_LR', round(l[i], 2), '| signal in 695 bin', at(x['g'], 695), '| full lumi template Z', round(full['zt'][c], 2), '/sqrt2', round(full['zt'][c] / 2 ** .5, 2))


if __name__ == '__main__':
    for w in WHAT: dict(main=main_delivery, ariel=ariel, check=check)[w]()
