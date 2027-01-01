# Check against Maryna's plot (1 January 2027)

`mass_m1b0_cat_0ex_2mx_1jx_1bx`: muon 2 and b-jet 1 in 2 muons + 1 jet + 1 b-jet. LQ 700 GeV, nominal strength, half luminosity. Template = 0.5 × (smoothed MC + LQ). 100 pseudo-experiments (PEs), our MC network.

| quantity | Maryna | ours |
|---|---|---|
| Z_LR of the unfluctuated template, 1-bin Gaussian hypothesis | 5.58 (printed) | 5.80 |
| Z_LR of the unfluctuated template, true LQ shape as hypothesis | 5.58 (printed) | 8.69 |
| True signal bin [GeV] | 695 (printed) | 695 |
| Smooth background per bin at 75 GeV | about 3,400 (by eye) | 3,622 |
| Smooth background per bin at 695 GeV | about 4 (by eye) | 2.59 |
| Background + LQ per bin at 695 GeV | about 10-11 (by eye) | 9.19 |
| Highest Z_LR in a PE, within 2 bins of the peak: median (16-84%) | about 7 (one PE, by eye) | 5.99 (4.92 to 7.07) |
| Highest BumpNet Z in a PE, within 2 bins of the peak: median (16-84%) | about 6 (one PE, by eye) | 3.19 (2.07 to 4.31) |
| Highest Z_LR in a PE, all scanned bins: median (16-84%) | about 7 (one PE, by eye) | 6.11 (5.00 to 7.07) |
| Highest BumpNet Z in a PE, all scanned bins: median (16-84%) | about 6 (one PE, by eye) | 3.23 (2.17 to 4.31) |
| PEs with BumpNet Z of 5 or more at the peak, of 100 | - | 4 |

**The inputs and the exact Z_LR agree.** Her printed 5.58 matches the 1-bin Gaussian hypothesis, not the true LQ shape. BumpNet's code says the same: the number labelled "template (half lumi)" is the highest Z_LR per bin of the unfluctuated template with a 1-bin Gaussian, from the weaker of the even and odd halves. The small difference (4%) is what about 10% more background at the peak would give.

**BumpNet does not clearly agree.** Our network gives about half of Z_LR here; on her plot it is close to Z_LR. Of our 100 PEs, 1 reached Z = 6. Reason on our side: the LQ peak is wide, and our networks underestimate wide bumps. Same place, same template Z_LR of 5.80, half luminosity, 100 PEs each (medians):

| bump width (sigma, bins) | Z_LR | our MC network | our DATA network |
|---|---|---|---|
| 1 | 5.66 | 5.21 | 5.21 |
| 2 | 5.76 | 4.74 | 4.87 |
| 3 | 6.01 | 4.33 | 4.64 |
| 4 | 6.31 | 3.91 | 4.54 |
| 6 | 6.45 | 2.72 | 3.85 |
| 8 | 6.59 | 2.30 | 3.50 |

Half luminosity is not the reason: full luminosity gives the same pattern (`why_bumpnet_differs.csv`). The result also depends on the network: our DATA network gives 3.82 for the same 100 PEs. So her own network is the likely reason for the difference, but one PE cannot prove it. To settle it, we need her network, or her median over many PEs. Nothing was tuned.
