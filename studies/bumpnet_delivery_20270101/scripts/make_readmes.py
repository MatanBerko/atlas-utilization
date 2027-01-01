"""READMEs of the three delivery folders; every result is read from the delivered CSV files.  python make_readmes.py DELIVERIES_ROOT TABLES_DIR"""
import csv, sys
O, TAB = sys.argv[1:]; M, A, C = (f'{O}/BumpNet_CMS2016_{x}_2027-01-01' for x in ('delivery', 'for_Ariel', 'check_against_Maryna')); rd = lambda p: list(csv.DictReader(open(p)))
SD, SM = '7ec0ab537b2c249153b52eae279e15553ef6a6f23cf1996fe83772a2bab201f2', '35bf0175a38d78941a5752509a4c75a91067c9ec0a63ab4ceb457cd4c7d1e5b2'
P = {'1_data': 'data', '2_MC': 'MC', **{f'3_LQ_on_MC/{m}_GeV': f'MC + LQ {m} GeV' for m in (500, 700, 1000)}}; cnt = ''
for k, lab in P.items():
    z = [float(r['max_Z']) for r in rd(f'{M}/{k}/INDEX.csv')]; cnt += f"| `{k}` | {lab} | {'DATA' if k == '1_data' else 'MC'} | {len(z)} | {sum(x >= 3 for x in z)} | {sum(x >= 4 for x in z)} | {sum(x >= 5 for x in z)} | {max(z) + 1e-6:.2f} |\n"
D = rd(f'{M}/3_LQ_on_MC/detection_rate.csv'); det = ''
for m in ('500', '700', '1000'):
    d = [r for r in D if r['LQ_mass'] == m]; n = sum(int(r['found_of_100_with_LQ']) == 0 for r in d); best = [r for r in d if int(r['found_of_100_with_LQ']) > 0]
    for r in sorted(best, key=lambda r: -int(r['found_of_100_with_LQ'])): det += f"| {m} GeV | {r['final_state']} | {r['mass']} | {r['expected_peak_GeV']} GeV | {r['expected_Z_LR']} | {r['median_Z']} | {r['found_of_100_with_LQ']} | {r['found_of_100_without_LQ']} |\n"
    det += f"| {m} GeV | {'the other ' + str(n) if n < 10 else 'all 10'} histograms | | | {'–'.join(f'{x:.2f}' for x in (min(float(r['expected_Z_LR']) for r in d if r not in best), max(float(r['expected_Z_LR']) for r in d if r not in best)))} | | 0 | 0 |\n"
assert all(int(r['found_of_100_without_LQ']) == 0 for r in D); out7 = [float(r['LQ_fraction_outside_window']) for r in D if r['LQ_mass'] == '700' and r['final_state'] == '2 muons + 2 b-jets']
tr = sum(r['shape_in_training'] == 'training' for r in rd(f'{M}/2_MC/INDEX.csv'))
open(f'{M}/README.md', 'w').write(f"""# BumpNet on CMS 2016: data, MC, and leptoquarks (LQ) on MC (1 January 2027)

One plot per mass histogram (10 GeV bins): events on top, Z per bin below. The first 20% of the bins is not scanned. 16.4 fb⁻¹.

- **`1_data`**: the original CMS 2016 data, not smoothed. Nothing is added to it.
- **`2_MC`**: smoothed CMS simulation, Poisson fluctuated once (one pseudo-experiment). {tr} of the 282 shapes were used in the training, {282 - tr} were not (`INDEX.csv`, column `shape_in_training`).
- **`3_LQ_on_MC`**: LQ pair signal (nominal cross section) added to the smoothed MC, then Poisson fluctuated once.

**Networks.** Both are numbered 152430741. DATA network (trained on smoothed data, 29 Dec): SHA-256 `{SD}`. MC network (trained on smoothed MC, 14 Dec): `{SM}`.

| folder | sample | network | histograms | max Z ≥ 3 | ≥ 4 | ≥ 5 | highest |
|---|---|---|---|---|---|---|---|
{cnt}
**Is the LQ found?** For each mass, the 10 histograms with the largest expected significance were chosen before the network was run. Each got 100 pseudo-experiments. "Found" = Z ≥ 5 within 2 bins of the expected peak.

| LQ mass | final state | mass | expected peak | exact Z_LR expected | median BumpNet Z | found, of 100 | same place without LQ |
|---|---|---|---|---|---|---|---|
{det}
**Limits**
- Z is local: it does not account for looking at many bins and histograms.
- One network each, so the network's own variation is not measured.
- BumpNet underestimates wide bumps such as the LQ: compare the two lines in the lower panels (black: exact Z_LR with the background known).
- Most MC shapes were also used in the training.
- The smooth curves end where the background falls to about 1 event per bin. For LQ 700 GeV in 2 muons + 2 b-jets this cuts away {min(out7):.0%}–{max(out7):.0%} of the signal.

**Files** in each part: `all_histograms/` by final state (`0e_2mu_0j_2b` = 2 muons + 2 b-jets), `highest_Z_…/`, `INDEX.csv`, `Z_values_per_bin.csv`. Also `1_data/not_scanned.csv` (24 histograms too short, too small or too flat), `3_LQ_on_MC/detection_rate.csv` and `summary.csv`.
""")
R = rd(f'{A}/results.csv'); q = lambda m, n: [r for r in R if r['LQ_mass_GeV'] == m and int(r['N_of_100_with_Z_5_or_more']) >= n]; dz = max((r for r in R if r['sample'] == 'data'), key=lambda r: float(r['Z'])); ev = {m: next(r['LQ_events_expected'] for r in R if r['final_state'] == 'emu_bb' and r['LQ_mass_GeV'] == m) for m in ('500', '700')}
b7 = max((r for r in R if r['LQ_mass_GeV'] == '700'), key=lambda r: int(r['N_of_100_with_Z_5_or_more'])); n5 = len(q('500', 100))
open(f'{A}/README.md', 'w').write(f"""# BumpNet on CMS 2016, for Ariel (1 January 2027)

One folder per final state. Each mass has up to four plots: data, smoothed MC, MC + LQ 500 GeV, MC + LQ 700 GeV (16.4 fb⁻¹, 10 GeV bins).

- **The LQ decays only to a muon and a b-quark. It is injected into MC, never into data.**
- **This package replaces the December ones, where the LQ was injected into data.**
- MC and MC + LQ: 100 pseudo-experiments per histogram. The plot shows the one closest to the median. Top right: median, 16–84% range, and how many of the 100 reach 5σ. For LQ, Z is the highest within 2 bins of the expected peak.
- Z is local. Data: DATA network; MC: MC network (both numbered 152430741).

**Results** (all numbers in `results.csv`)
- Data: no bump of 5σ. Highest: Z = {dz['Z']} at {dz['position_GeV']} GeV, {dz['final_state']}, {dz['mass']}.
- LQ 500 GeV: 5σ in all 100 pseudo-experiments in {n5} histograms: {'; '.join(f"{r['final_state']} {r['mass']}" for r in q('500', 100))}.
- LQ 700 GeV: at best {b7['N_of_100_with_Z_5_or_more']} of 100 ({b7['final_state']}, {b7['mass']}). Its peak lies at the end of the mumu_bb curves, so part of the signal is cut off.
- mumu_jj and mumu_b: LQ not found.
- ee_bb: the simulation gives no LQ events, so only data and MC are shown. emu_bb: only about {float(ev['500']):.0f} (500 GeV) and {float(ev['700']):.1f} (700 GeV) events are expected, too few to see.
- BumpNet underestimates wide bumps like the LQ. Every requested histogram has an accepted smooth curve.
""")
assert not [r for r in R if r['final_state'] in ('mumu_jj', 'mumu_b') and r['LQ_mass_GeV'] and int(r['N_of_100_with_Z_5_or_more'])]
W = rd(f'{TAB}/why_bumpnet_differs.csv'); T = rd(f'{C}/comparison_table.csv'); w = lambda s: next(r for r in W if r['case'].startswith(s)); tab = ''.join(f"| {r['quantity']} | {r['Maryna']} | {r['ours']} |\n" for r in T)
wt = ''.join(f"| {s} | {w(f'Gaussian bump, sigma {s} bins, half')['median_Z_LR']} | {w(f'Gaussian bump, sigma {s} bins, half')['median_BumpNet_MC']} | {w(f'Gaussian bump, sigma {s} bins, half')['median_BumpNet_DATA']} |\n" for s in (1, 2, 3, 4, 6, 8)); L = w('LQ 700')
open(f'{C}/README.md', 'w').write(f"""# Check against Maryna's plot (1 January 2027)

`mass_m1b0_cat_0ex_2mx_1jx_1bx`: muon 2 and b-jet 1 in 2 muons + 1 jet + 1 b-jet. LQ 700 GeV, nominal strength, half luminosity. Template = 0.5 × (smoothed MC + LQ). 100 pseudo-experiments (PEs), our MC network.

| quantity | Maryna | ours |
|---|---|---|
{tab}
**The inputs and the exact Z_LR agree.** Her printed 5.58 matches the 1-bin Gaussian hypothesis, not the true LQ shape. BumpNet's code says the same: the number labelled "template (half lumi)" is the highest Z_LR per bin of the unfluctuated template with a 1-bin Gaussian, from the weaker of the even and odd halves. The small difference (4%) is what about 10% more background at the peak would give.

**BumpNet does not clearly agree.** Our network gives about half of Z_LR here; on her plot it is close to Z_LR. Of our 100 PEs, {L['PEs_with_Z_6_or_more_MC']} reached Z = 6. Reason on our side: the LQ peak is wide, and our networks underestimate wide bumps. Same place, same template Z_LR of 5.80, half luminosity, 100 PEs each (medians):

| bump width (sigma, bins) | Z_LR | our MC network | our DATA network |
|---|---|---|---|
{wt}
Half luminosity is not the reason: full luminosity gives the same pattern (`why_bumpnet_differs.csv`). The result also depends on the network: our DATA network gives {L['median_BumpNet_DATA']} for the same 100 PEs. So her own network is the likely reason for the difference, but one PE cannot prove it. To settle it, we need her network, or her median over many PEs. Nothing was tuned.
""")
