# MC "nopeakcut" background, 14 Dec 2026

**Request (Maryna, 14 Dec 2026):** rerun the last stage of the histogram production and produce a "nopeakcut"
background. This means the CMS background MC exactly as delivered in `CMS_delivary_13_Dec/MC/`, but without the
left-side peak removal. Everything else stays identical. MC only.

**Result:** done; checks 1–7 all pass. Delivery: `~/Desktop/CMS_delivary_14_Dec/` (90 files, 94 MB, not uploaded),
with the LQ signals copied in on 14 Dec (see Delivery).
Every number below is **VERIFIED BY RUNNING** unless marked otherwise.

## How it was built

- **How the 13 Dec MC was made.** `studies/tails_rebuild_20261212/tails_build_mc.py` (commit 4d5e441, used on 12 Dec
  in PBS 5779248):
  - It reads the 29 Nov build's kept intermediate files (`work/mcexp_20261103/full/scratch_20261129`: 77 records,
    1,867 shards). Each record is copied to node-local disk first.
  - It refills the histograms with the builder functions of the clean checkout `6de9d3e`. The tail is kept in the
    same histogram.
- **How the LQ nopeakcut was made.** `studies/lq_signals_20261212/lq_build.py`: the builder's own
  `postprocess_in_lockstep` with `peak_mass = None`. The Z cut and the 10 TeV cap still apply.
- **This build.** `nopeakcut_build_mc.py` is the 13 Dec driver plus one switch, `--peak-removal`:
  - `on` is the default, and it is exactly the 13 Dec behaviour.
  - `off` passes the combined cuts with `peak_mass = None`, which is the LQ mechanism.
  - Neither the builder nor any other repository file was changed. The pinned checkout `6de9d3e` was checked to be
    clean by the driver before the run, and by hand after it (`git status --porcelain` empty, HEAD 6de9d3e).
- Both versions were filled from the same arrays in one run: PBS 5794244 on wn033. Python build time: 1 h 58 min,
  18.8 GB peak memory. The driver itself compared the `on` version with the 13 Dec files (a node-local copy), and
  that comparison is a STOP condition. It found 78 files and 0 differences, and only then wrote the 156 files.
- Both jobs got the 13 Dec MC files as copies on the node's local disk. The intermediate files were copied record by
  record, never opened in place.
  - The SHA-256 of all 5,681 inputs is identical before and after: 5,601 shard/-wal/-shm files, the 29 Nov report,
    the 78 13 Dec ROOT files and their report. Evidence: `evidence/input_hashes_summary.txt`.
  - The cluster's 13 Dec files equal `~/Desktop/CMS_delivary_13_Dec/MC` byte for byte (78/78 SHA-256). The Mac folder
    still verifies 95/95 OK after the work.
- **Two extra jobs.**
  - In job 5794244, writing the files and then the checks became extremely slow on wn033: about 1 s of CPU per
    minute from about 17:20 onwards. Reading storage from the login node was fast (0.02 s per file).
  - So the checks were rerun read-only on node-local copies: PBS 5795398 on wn018, 5 min, exit 0, INPUTS UNCHANGED.
  - 5794244 was then stopped with `qdel`. Its build outputs had been written completely (78 + 78 files, report), and
    their SHA-256 are in `evidence/sha256_outputs_local.txt`.
  - A small smoke test of the checks script came first: 5794005, the 13 Dec files compared with themselves, all pass.
- Cluster outputs: `/storage/agrp/berkom/atlas-utilization/work/mc_nopeakcut_20261214/`, with `build/peak_on`
  (control), `build/peak_off` (nopeakcut), `checks_local/`, `logs/` and `scripts/`.

## Checks

| # | check | result |
|---|---|---|
| 1 | Control (`--peak-removal on`) vs 13 Dec, 78 files | **PASS.** 21,849 histograms and 21,892,698 bins: names, class, title, edges, contents incl. under/overflow, fSumw2, fEntries, fTsumw, fTsumw2, fTsumwx and fTsumwx2 all exactly equal. File SHA-256 equal: 0/78. Same sizes, 155,995 differing bytes (see below). |
| 2 | nopeakcut vs 13 Dec, bins at or above the 13 Dec start mass | **PASS.** 21,849 histograms, 21,578,009 bins compared, 0 differ. In 0 histograms do the 13 Dec bins below the start hold anything. |
| 3 | Σ 77 per-process files = summed file | **PASS.** 331/331 histograms equal bit for bit (max difference 0). |
| 4 | Histogram names vs 13 Dec | Summed: 331 = 331, none added or missing. Per process: 220 names added in 44 files, 0 missing. Every added name has 0 content at or above the start mass. Reason: on 13 Dec the peak removal emptied these (process, histogram) pairs, so they were not written. |
| 5 | Weighted content added below the old start / 13 Dec content (summed file, 331 histograms) | Median 34.7 %, mean 34.9 %, 90th percentile 57.6 %, max 125.6 %. Distribution: 0 % in 25, 1–10 % in 6, 10–50 % in 244, 50–100 % in 55, over 100 % in 1. |
| 6 | NaN, inf, negative variance | **PASS.** None in any of the 78 files. Negative-content bins (negative-weight MC events): summed file 4,790 (13 Dec 4,768); all 78 files 60,235 (13 Dec 58,050). |
| 7 | Overlays, 13 Dec vs nopeakcut, log y | `plots/`: the largest change (e0b0 2e1μ1b), μμ, eμ, μ+jet, e+2 jets, and the four-lepton 2e2μ near the Z and Higgs region. |

**File bytes in check 1.** "Bit-exact" holds for every number in every histogram. The file bytes themselves cannot be
equal, because ROOT stores the write time and a random file ID. `byte_diff_check.py` (run on the cluster, output in
`evidence/byte_diff_check.out`) classifies all 155,995 differing bytes:
- 154,272 are write dates (13 Dec in the old file, 14 Dec in the new one);
- 858 are the file ID in the file header;
- 856 are the top-directory record (its dates and ID);
- 9 bytes, in 7 files, each sit directly before a key header's length and cycle fields, where a write date is stored.
  These are leftover header copies between histograms. The three I located lie outside every record ROOT reads.

The 10 largest relative additions (summed file):

| histogram | 13 Dec start (GeV) | first filled now (GeV) | 13 Dec content | added below start | fraction |
|---|---|---|---|---|---|
| e0b0_cat_2ex_1mx_0jx_1bx | 140 | 10 | 151.7 | 190.5 | 1.256 |
| m0m1_cat_2ex_2mx_0jx_0bx | 180 | 110 | 3.5 | 3.5 | 0.995 |
| e0m0m1_cat_1ex_3mx_0jx_0bx | 230 | 110 | 2.9 | 2.5 | 0.874 |
| e0m0m1m2_cat_1ex_3mx_0jx_0bx | 280 | 110 | 3.0 | 2.6 | 0.862 |
| e1m0_cat_2ex_1mx_0jx_1bx | 80 | 0 | 184.8 | 157.4 | 0.852 |
| e1m1_cat_2ex_2mx_0jx_0bx | 70 | 0 | 59.2 | 49.9 | 0.843 |
| e0b1_cat_1ex_0mx_0jx_2bx | 100 | 10 | 38,793.2 | 32,459.9 | 0.837 |
| m1b0_cat_0ex_2mx_0jx_2bx | 100 | 10 | 17,691.0 | 14,114.0 | 0.798 |
| e0m0b0_cat_2ex_1mx_0jx_1bx | 220 | 30 | 191.4 | 150.8 | 0.788 |
| e0b1_cat_1ex_0mx_1jx_2bx | 100 | 10 | 196,302.2 | 151,817.7 | 0.773 |

Full table: `evidence/fraction_added_summed.csv`.

**A note for the reader.** The unchanged Z cut (110 GeV, `Z_PEAK_CUTOFF`) removes masses below 110 GeV whenever the
mass combination holds a same-flavour lepton pair. This holds for four-lepton masses too, so the 2e2μ nopeakcut
histogram starts at 110 GeV:
- the Higgs region (bins 120–130 GeV) is present;
- the Z region is not.

This is the 13 Dec behaviour, not a change.

## Delivery (Mac)

`~/Desktop/CMS_delivary_14_Dec/`, as Matan specified on 14 Dec:
- `README.md` at the top level;
- `MC_nopeakcut/`, holding `README.txt`, the summed file and `per_sample/` (77 files);
- `LQ_signals/`: added later on 14 Dec at Matan's request. It is an identical copy of
  `CMS_delivary_13_Dec/LQ_signals/` (9 files: 7 ROOT, the table CSV and the README). The signals are already nopeakcut
  and σ×BR×L-normalised, and they are included so signal and background are in one place. Each file was copied with
  `cp -p` and checked with `cmp`. The 9/9 SHA-256 match the 13 Dec SHA256SUMS entries, and `CMS_delivary_13_Dec`
  still verifies 95/95 OK afterwards. VERIFIED BY RUNNING
- `SHA256SUMS.txt` at the top level, regenerated after the LQ copy: 89 entries, 89/89 OK. VERIFIED BY RUNNING
  - The LQ lines equal the 13 Dec lines.
  - The MC_nopeakcut lines are unchanged from the first version.
  - The folder holds 90 files: the 89 listed plus SHA256SUMS.txt, 94 MB. Finder later added two hidden `.DS_Store`
    files, which are not listed and were left alone.
- The top-level `README.md` was rewritten (Matan approved the replacement) to describe both folders. It adds the line
  that both folders apply the same 110 GeV Z cut on same-flavour lepton pairs.

The 78 ROOT SHA-256 values equal the cluster's. File names are the 13 Dec names with `_nopeakcut2026-12-14` before
`_mc.root`, and the per-sample names map 1:1 onto `CMS_delivary_13_Dec/MC/per_sample`. Copies of the READMEs and
SHA256SUMS are in `delivery/`. The folder was built by `assemble_delivery.sh`: copies only, each checked with `cmp`,
and an existing target is refused.

## Cluster file count (`lfs quota`, column 6)

133,624 before; 133,936 after (ceiling 136,000).

## Next

1. The technical lead reviews branch `feature/mc-nopeakcut-20261214` on the fork.
2. Matan uploads `~/Desktop/CMS_delivary_14_Dec/` to the OneDrive and tells Maryna.
