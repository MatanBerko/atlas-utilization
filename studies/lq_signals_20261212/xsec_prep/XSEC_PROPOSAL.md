# LQ -> b mu signal cross sections: PROPOSED, NOT APPLIED

Prepared 12 Dec 2026 for Matan's hand check, before Maryna's "nopeakcut" normalisation to 16.393 fb^-1.
**No cross section has been applied anywhere, and no histogram was built or changed.**
Every number is labelled **[RUN]** (VERIFIED BY RUNNING: computed by `xsec_proposal_numbers.py` in this folder, or read
directly from a downloaded file) or **[UNVERIFIED]** (reasoning, not checked by running a generator).

Files in this folder:
- `cards/<sample>/`: generator files linked on each Open Data record's LHE GEN step (proc/param/customize/run cards,
  extramodels, runcmsgrid.sh, hadronizer fragment). 7 x 7 files, unchanged.
- `mcm/`: the 7 public McM request records.
- `sources/`: the NNLL-fast-LQ cross-section grid, plus verbatim UFO model lines. Where each came from is in `SOURCES.txt`.
- `xsec_proposal_numbers.py`: prints every number below (`python3 -I xsec_proposal_numbers.py`).

---------------------------------------------------------------------------------------------------------------------

## 1. What the cards say (all 7 samples)

| item | pair samples (M = 500, 700, 1000, 1300, 1500) | single samples (M = 1600, 2000) |
|---|---|---|
| model (`*_extramodels.dat`, line 1) | `LQbmu/NLO_LQ_S3/LQ_S3_NLO.tar.gz` (UFO "LQ_S3", authors Dorsner, Faroughy, Greljo, FeynRules 2.3.29, `sources/UFO_NLO_LQ_S3_excerpt.txt`) | same |
| proc card | `import model NLO_LQ_S3` / `generate p p > S3m43 S3m43* , ( S3m43 > mu- b ) , (S3m43* > mu+ b~)` | `generate    p p > S3m43  mu+ $$ S3m43*, ( S3m43  > mu- b )` / `add process p p > S3m43* mu- $$ S3m43 , ( S3m43* > mu+ b~)` |
| scalar or vector | **scalar**: param card `BLOCK QNUMBERS 9000007 #  s3m43` line `2 1 # number of spin states (2s+1)`; UFO `spin = 1` (MadGraph 2s+1 convention) | same |
| electric charge | **-4/3**: `1 -4 # 3 times electric charge`; UFO `charge = -4/3`. It is the -4/3 member of the weak triplet S3 | same |
| colour | `3 3 # colour rep` (triplet) | same |
| coupling to b mu | `3 2 3.000000e-01 # yll3x2` (quark gen 3 = b, lepton gen 2 = mu) | `3 2 1.000000 # yll3x2` |
| other couplings | **all nine `yll` entries = 0.3** (`1 1 3.000000e-01 # yll1x1` ... `3 3 3.000000e-01 # yll3x3`): couples to every down-type quark (d, s, b) with every charged lepton (e, mu, tau) | **all others 0** (`1 1 0.000000 # yll1x1` ...): couples only to b mu |
| coupling convention | UFO vertex S3m43-b-mu: `GC_122 ... value = '-(complex(0,1)*yLL3x2*cmath.sqrt(2))'`, Lorentz `ProjM`/`ProjP` (left-handed). So the real vertex strength is **sqrt(2) x yll3x2** | same |
| decay | forced in the proc card: only `S3m43 > mu- b` is generated | same (one LQ, forced `> mu- b`) |
| width (customizecards) | `set param_card decay 9000007 0.895` (M500), `1.253`, `1.790`, `2.328`, `2.686` | `31.831` (M1600), `39.789` (M2000) |
| diagrams | pair production only. **[UNVERIFIED]** MadGraph's default order choice keeps only QCD diagrams (gg, qq-bar), because the UFO's `coupling_orders.py` gives NP `hierarchy = 2` vs QCD `hierarchy = 1`, so t-channel lepton exchange (NP^2) is dropped. There is no generation log to confirm this | single production `p p > LQ mu`, with `$$ S3m43*` removing the resonant pair diagrams (b g -> LQ mu) |
| PDF | run card line 48: `315200 = lhaid ... this is NNPDF31_lo_as_0130`; scale fixed at M (`set run_card scale 500` ...) | same, scale = M |
| order | **LO** MadGraph (gridpack `.../madgraph/V5_2.6.5/LQToBMu/LQToBMu_madgraph_LO_pair-M500_...tar.xz` in the fragment; no `[QCD]` in the proc card) | LO, `..._LO_single-M1600_...` |
| events | `50000 = nevents`; `average =  event_norm` (each event weight = the job's cross section) | same |

### Width problem (matters for the generator value only) [RUN]
Every card width equals **y^2 M / (16 pi)** (e.g. 0.3^2 x 500 / 16pi = 0.895). With the sqrt(2) vertex, the UFO's real
partial width to b mu is **2 y^2 M / (16 pi)**, twice that (`xsec_proposal_numbers.py`, ratio column = 2.000 for all 7).
In a MadGraph decay chain the stored cross section is sigma(production) x [Gamma(b mu, computed) / Gamma(set in card)] per decay.
So the generator value is **inflated by 2 x 2 = 4 for the pair samples and by 2 for the single samples [UNVERIFIED reasoning]**.
The genWeight therefore can't be used as a cross section.

---------------------------------------------------------------------------------------------------------------------

## 2. Generator-level cross section

- **No generator cross section is written anywhere**: not in the 7 cards, not in runcmsgrid.sh, not in the Open Data
  record metadata (see the delivery README). McM `generator_parameters` has `"cross_section": 1` and `"filter_efficiency": 1` for all 7
  requests (`mcm/*.json`); that 1 is a placeholder, not a value. [RUN]
- Cross-check only, **not a source**: sum(genWeight)/N from the delivered CSV. With `event_norm = average`, the mean
  genWeight is MadGraph's own sigma x BR in pb, including the width inflation above. [RUN for the numbers]

| sample | sum genWeight | N | sum/N (pb) | sum/N divided by NLO+NNLL (table 3) |
|---|---|---|---|---|
| M-500_pair | 66,546.93 | 50,000 | 1.33094 | 2.586 |
| M-700_pair | 8,429.592 | 50,000 | 0.168592 | 2.604 |
| M-1000_pair | 723.7937 | 50,000 | 0.0144759 | 2.661 |
| M-1300_pair | 94.22951 | 50,000 | 0.00188459 | 2.824 |
| M-1500_pair | 28.19445 | 50,000 | 0.000563889 | 3.073 |
| M-1600_single | 16.32921 | 50,000 | 0.000326584 | (no table) |
| M-2000_single | 2.708996 | 50,000 | 5.41799e-05 | (no table) |

Reading [UNVERIFIED]: the pair values are 2.6 to 3.1 times the NLO+NNLL theory. If the factor 4 above is real, the LO
production value is 0.65 to 0.77 of NLO+NNLL, a normal LO-to-NLO ratio. **They do not match the theory as they are**, so
the genWeight value is not proposed for the pair samples. The ~5 % spread of genWeight inside a sample fits the
LHE being made in jobs of `nEvents = cms.untracked.uint32(5000)`, each with its own cross-section estimate.

---------------------------------------------------------------------------------------------------------------------

## 3. Proposal table: PROPOSED, NOT APPLIED

L = 16.393 fb^-1 = 16,393 pb^-1. Weight scale = sigma x BR x L / sum(genWeight). Multiply every histogram of that
sample by this number. All numbers [RUN] (`xsec_proposal_numbers.py`).

**Pair source:** NNLL-fast-LQ v1.1, file `grid_NNPDF31` (here `sources/nnllfast-lq-1.1_grid_NNPDF31.txt`), from
C. Borschensky, B. Fuks, A. Kulesza, D. Schwartlaender, *Scalar leptoquark pair production at hadron colliders*,
PRD 101 (2020) 115017, **arXiv:2002.08971**, and the same authors' JHEP 02 (2022) 157, **arXiv:2108.11404**.
It gives the 13 TeV scalar LQ pair cross section, **pure QCD** (the same for every scalar LQ type and coupling),
at **NLO+NNLL** with NNPDF3.1 and scale mu = M. **All five masses are exact rows (no interpolation).** The uncertainties are the
7-point scale variation (columns 18-23 minus column 17) and the PDF error (column 24, relative).

| sample | record | model | coupling (card) | BR(LQ -> b mu) | proposed sigma x BR (pb) | order | source (file row / column) | uncertainty | weight scale |
|---|---|---|---|---|---|---|---|---|---|
| M-500_pair | 42411 | S3, scalar, Q=-4/3 | yll3x2 = 0.3 (all 9 yll = 0.3) | **OPEN, Q1** (P1: 1) | 0.51467 x beta^2 | NLO+NNLL QCD | grid line 6 (`500`), col 17 | +0.0351 -0.0386 pb (scale), +-2.1 % (PDF) | P1: **0.126782** |
| M-700_pair | 42425 | same | same | OPEN, Q1 | 0.064736 x beta^2 | NLO+NNLL QCD | grid line 10 (`700`), col 17 | +0.00448 -0.00428, +-2.3 % | P1: **0.125892** |
| M-1000_pair | 42293 | same | same | OPEN, Q1 | 0.005441 x beta^2 | NLO+NNLL QCD | grid line 16 (`1000`), col 17 | +0.000392 -0.000346, +-3.7 % | P1: **0.123232** |
| M-1300_pair | 42311 | same | same | OPEN, Q1 | 0.00066729 x beta^2 | NLO+NNLL QCD | grid line 22 (`1300`), col 17 | +5.32e-05 -3.63e-05, +-8.2 % | P1: **0.116088** |
| M-1500_pair | 42319 | same | same | OPEN, Q1 | 0.00018348 x beta^2 | NLO+NNLL QCD | grid line 26 (`1500`), col 17 | +1.56e-05 -1.12e-05, +-15.1 % | P1: **0.106680** |
| M-1600_single | 42331 | same | yll3x2 = 1.0 (only one) | 1 (only coupling) | **OPEN, Q3** (S1: 0.00016329) | **LO** (generator) | sum(genWeight)/N / 2 (no published table found) | not available (LO) | S1: **0.16393** |
| M-2000_single | 42347 | same | yll3x2 = 1.0 (only one) | 1 | **OPEN, Q3** (S1: 2.709e-05) | **LO** (generator) | same | not available (LO) | S1: **0.16393** |

For the single samples under S1 the weight scale is L/(2N) = 16,393/100,000 = 0.16393 for both, because
sigma = sum(genWeight)/(2N).

### How to check each value by hand
- **Pair (each of the 5):**
  1. Open `sources/nnllfast-lq-1.1_grid_NNPDF31.txt` (or download the package from the Münster page in `sources/SOURCES.txt`).
     Find the row starting with the mass, and read the **17th number** (header: `NLO+NNLL`). It should match the table, e.g. `1000 ... 5.4410E-03`.
     Cross-check: the Münster web page prints, for `python NNLLfast_LQ.py NNPDF31 1000`, `NLO(QCD)+NNLL = 5.441E-03 + 3.915E-04 ( 7.2%) - 3.459E-04 ( 6.4%) +- 2.025E-04 ( 3.7%) pb`, the same row.
  2. Weight scale: sigma x beta^2 x 16,393 / (sum genWeight from the delivered CSV), e.g. 0.005441 x 16,393 / 723.7937 = 0.12323.
- **Single (both):**
  1. Open the delivered CSV and divide `sum_genWeight` by 50,000 and then by 2 (e.g. 16.32921 / 50,000 / 2 = 1.6329e-04 pb).
  2. Check the factor 2 in `sources/UFO_NLO_LQ_S3_excerpt.txt`: the vertex coupling is `yLL3x2*cmath.sqrt(2)`, so the real width
     is 2 x 1.0^2 x 1600 / (16 pi) = 63.66 GeV, while the card sets `31.831`.

---------------------------------------------------------------------------------------------------------------------

## 4. OPEN QUESTIONS: I stopped here. Matan chooses, nothing is picked silently

**Q1. Branching ratio of the pair samples (affects all 5 pair values).**
The generator forces both LQs to decay to b mu. But the coupling card gives the LQ the same coupling (0.3) to all nine
quark-lepton pairs, so taken literally only 1 in 9 LQ decays would be b mu.
- **P1 (my recommendation): beta = 1**, sigma x BR = the table value. This is the usual benchmark ("100 % to mu b"), and it is
  how the CMS b mu pair search with the same S3 model reads its samples: CMS-EXO-21-019, arXiv:2402.08668, section 2:
  "the LQ (LQbar) is forced to decay 100% to LQ -> mu- b". It also assumes a scalar
  LQ, pair cross sections "independent of lambda_LQ", and NLO cross sections.
- **P2: beta = 1/9** (literal card couplings), sigma x beta^2 = table / 81: 0.006354, 0.0007992, 6.717e-05, 8.238e-06,
  2.265e-06 pb; weight scales 0.001565, 0.001554, 0.001521, 0.001433, 0.001317.

**Q2. Order for the pair samples.** P1 above uses **NLO+NNLL** (the newest tabulated calculation, as the task suggests).
If Maryna wants plain **NLO** (column 2 of the same row, the order CMS-EXO-21-019 quotes), the values are 0.49852, 0.062608, 0.005241,
0.00064095, 0.00017607 pb, giving weight scales 0.122804, 0.121754, 0.118702, 0.111505, 0.102372 (at beta = 1). The difference is 3-4 %.

**Q3. Single production (both single samples).** Single production depends on the coupling (here 1.0 in the card convention,
which is a vertex of sqrt(2) x 1.0). I found **no published table** for S3(-4/3) single production into b mu at 13 TeV with this
coupling. The CMS b mu search (EXO-21-019) is pair-only, and the CMS single-LQ paper I found (arXiv:2308.07826) is for b tau.
- **S1 (my recommendation, labelled LO):** the generator value with the width factor 2 removed: 1.6329e-04 pb (M1600) and
  2.709e-05 pb (M2000). The factor 2 comes from reasoning [UNVERIFIED], not from rerunning MadGraph.
- **S2:** the raw generator value (3.2658e-04, 5.418e-05 pb). This keeps the width inflation, so I don't recommend it.
- **S3:** compute the LO value properly by rerunning the MadGraph process with the correct width (or with `auto`).
  This would be a separate cluster task, and it would also confirm the factor 2 and the factor 4.

**Q4 (for awareness, no choice needed now).** The value "coupling = 1" for the single samples is in the card's convention
(the vertex is sqrt(2) times it). Anyone comparing with a paper that quotes lambda must check which convention that paper uses.

---------------------------------------------------------------------------------------------------------------------

## 5. Next step
Matan checks the values above by hand and answers Q1-Q3. After that, a **separate** step builds the normalised "nopeakcut"
files: the delivered nopeakcut histograms times the chosen weight scale.
