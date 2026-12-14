# BumpNet training test on the WIPP cluster: 13 Dec 2026

**What this was:** a *test* of whether we can train BumpNet ourselves on the cluster (approved by Shikma on 13 Dec),
using the group's BumpNet code (Ilan's `BumpNet-main.tar`) and our CMS delivery of 13 Dec.
No full training-data generation and no long GPU job were run. The BumpNet code was **not** changed and is **not** in this
repository. Only our own scripts, configs, figures and this report are committed.

Everything ran on the cluster under `/storage/agrp/berkom/bumpnet/` (code copy `BumpNet-main/`, our scripts/configs
`ours/`, environment add-on `env/`, CMS input copies `input/`, outputs `work/`). Nothing was written to `$HOME` by any job.

---

## 1. Environment

| | Result |
|---|---|
| Shared env (`/usr/wipp/conda/24.5.0u`, `conda activate common`, as in `submission/run_on_node_pbs.sh`) | Of the 81 packages in `requirements.txt`: 10 at the exact pinned version, 56 present with another version, 15 missing (mostly packaging helpers the code never imports: `appdirs`, `jaraco.*`, `pybind11`, ...). **It cannot run the smoothing step**: no PyROOT, no `rpy2`, no R libraries. It **can** run training/prediction (PyTorch 2.6 + CUDA, pytorch_lightning 2.3.3, comet_ml). |
| R used by the smoothing | The code loads R and the 4 R libraries `tmvtnorm`, `mvtnorm`, `TruncatedNormal`, `truncnorm` **as soon as the smoothing module is imported**, so smoothing cannot run without them. The shared R 4.3.1 (`/usr/wipp/conda/24.5.0`) has none of the four. |
| What we use for the CPU steps (smooth, function, generate) | **LCG_110_cuda from CVMFS** (`/cvmfs/sft.cern.ch/lcg/views/LCG_110_cuda/x86_64-el9-gcc13-opt`: ROOT 6.40, Python 3.13, numpy 2.4, scipy 1.17, PyTorch 2.11, pytorch_lightning 2.5): adds **0 files** to our storage, **plus a small add-on** with only what LCG lacks: `comet_ml` 3.59, `rpy2` 3.5.17 (the 3.6 series needs R 4.5) and the 4 R libraries (+10 R dependencies), built against the shared R 4.3.1. |
| Add-on storage | **1 file** (`env/bn_addon_LCG110cuda.tar.gz`, 18.9 MB). Unpacked it would be 3,045 files; each job unpacks it into the node's local scratch (`$TMPDIR`) and deletes it at the end. Built with `scripts/build_addon.sh` in the login node's local `/tmp` (not `$HOME`). No conda environment was created. |
| What we use for the GPU steps (train, predict) | **The shared `common` env**, exactly as `run_on_node_pbs.sh` sets it up. LCG's PyTorch 2.11 cannot be used for training: BumpNet passes `verbose=` to `CosineAnnealingLR`, which PyTorch removed (first GPU attempt failed on this; PyTorch 2.6 in `common` still accepts it). |
| `$HOME` protection | All job scripts set `HOME`, `XDG_*`, `MPLCONFIGDIR`, pip/torch caches to job-local scratch and `PYTHONDONTWRITEBYTECODE=1` (no `__pycache__` files on storage). Verified: nothing written to the real home. |

Scripts: `scripts/bn_env.sh` (CPU runtime), `scripts/build_addon.sh`, `scripts/check_env.py` (package-by-package comparison), `scripts/job_envtest.sh`.

## 2. Built-in mini-example (`configs/ci_pipeline.yaml`, input `input/ci/rebinned_NOSYS.root`)

Our copy `configs/ci_ours.yaml`: identical settings, only absolute paths, `pool: 4`, and `device: cuda` for the training.

| Step | How | Result |
|---|---|---|
| smooth | CPU job, queue N | **Fails inside BumpNet** (not our environment): the CI input has a single 6-bin histogram; when all input histograms have the same length the loader builds a 2-D object array and `np.log` fails (`TypeError: loop of ufunc does not support argument 0 of type float`). The group's GitLab CI never runs this step, so it was not noticed. Our CMS input (histograms of different lengths) does not hit this (section 4). |
| function (100 exponential shapes) | CPU job | OK, 1 s |
| generate train / val / test(signal) / test(no signal), 100 histograms each | CPU job | OK, 3-4 s each. Whole CPU job: no queue wait, 28 s. |
| train (1 epoch) + predict, **one GPU job** submitted from **wipp-ml2** to queue `gpu` (1 GPU, 4 CPUs, 20 GB, walltime 1 h, `io=25`) | GPU job | **OK end to end** (2nd attempt): training 12 s (validation loss 54.4, checkpoint written), prediction on both test sets 4 s (`pred_z.npy`, `pred_b.npy`). |

GPU job details:
- **GPU type:** NVIDIA RTX 6000 Ada Generation, 48 GB (node gwn247, driver 615.71).
- **1st attempt** (LCG PyTorch 2.11): **waited 51.5 min** in the queue (queued 21:44:53, started 22:36:26; at submission gpuE had 11 jobs running, 14 waiting), ran 39 s, training failed on the `verbose` issue above.
- **2nd attempt** (shared `common` env): waited **1 s** (a GPU had just been freed), ran **19 s**, exit 0.
- Practical notes: wipp-ml1 was unreachable ("no route to host"). wipp-ml2 refuses logins from the login node (no accepted key for our account), so jobs were submitted by SSH from the Mac through the jump host (wipp-ml2's host key accepted with Matan's OK, ED25519 `SHA256:ySqyl8lOV7U+s/F8D+AjdVzy9a7x3VCFOi+cbL5JQ/E`). Queue `gpu` requires an `io` value (minimum 0.1); without one qsub says "Job violates queue and/or server resource limits". The repository's `submission/submit_pbs.py` is out of date (uses `json` without importing it, needs a `wis_stuff` block) and `run_on_node_pbs.sh` runs `DDP.py` from the `submission/` folder, so we used our own job scripts (`scripts/job_ci_cpu.sh`, `scripts/job_ci_gpu.sh`).

## 3. Input compatibility of our CMS files

Checked with `scripts/inspect_cms_input.py` (ROOT + BumpNet's own `load_ATLAS`, read-only).

| Item | BumpNet expects | Our cropped summed MC (`BumpNet/..._mc_bumpnet_cropped.root`) | Verdict |
|---|---|---|---|
| Object type / location | TH1 or THStack, top level with `ROI_` prefix (or inside a `NOSYS` folder) | 331 × TH1D, top level, all start with `ROI_` | **matches** |
| Name format | `mass_<objects>_cat_<N>ex_<N>mx_..._<N>jx_<N>bx...` (`utilities/signatures.py`) | `ROI_mass_b0b1_cat_0ex_1mx_0jx_2bx_width_10.0` (all 331 follow this pattern) | **matches**. The parsers read observable `{b:2}` and final state `{ex:0, mx:1, jx:0, bx:2}` correctly; plot labels work. Differences that do not matter: our order is ex,mx,jx,bx (the parser is order-free); no `Zx`/`MET`/`SS`/`OS` tokens; the extra `_width_10.0` suffix is ignored. |
| Even/odd halves | optional (`_even`/`_odd`) | none | fine for training. Only the later unblinding cross-check of real data uses even/odd. |
| Binning | any; per-histogram edges are read | fixed 10 GeV, first edge 30-300 GeV, last edge 1,020-8,100 GeV, 94-787 bins | **matches** |
| Cropping | the first bin must be well above the last (`min_first_last_drop: 10`) | cropped to first..last non-zero bin | **matches**: 286 of 331 pass the default cuts before smoothing |
| Uncropped summed MC (`MC/..._mc.root`, 0-10 TeV) | same | first bins at 0 GeV are empty | **not usable as is**: 294 of 331 fail the first-vs-last-bin cut. Use the cropped file. |
| Negative bins | not treated specially | 326 of 331 MC histograms have some negative bins (negative-weight MC events) | loads fine. Note: the framework computes Z_LR as if bin contents were raw event counts, which is only approximate for weighted MC. |

**Conclusion: no conversion is needed.** BumpNet reads the cropped summed MC of the 13 Dec delivery directly.

## 4. Small CMS test (CPU only)

### 4a. Smoothing (framework defaults: `raw_cuts` + `smooth` block of `configs/analysis.yaml`, unchanged): `configs/cms_smooth.yaml`

- **1st run with BumpNet's `smooth.py`: crashed after 64 min (8.5 CPU-h) and saved nothing.** One histogram's GPR fit raised `numpy.linalg.LinAlgError: not positive definite, even with jitter`. BumpNet does not catch this, and it writes results only at the end.
- **2nd run with our driver `scripts/smooth_robust.py`**: it calls BumpNet's own `smooth_histogram()` unchanged for each histogram, catches an exception in one histogram and records that histogram as rejected, and writes the same output files in the same format. 16 cores: **26.7 min wall, 6.8 CPU-h** (median 20 CPU-s per histogram, mean 74 s, slowest 628 s).
- BumpNet's own per-histogram plots also fail for ROOT input (`KeyError: 'bin_content_bsm'`: only the Dark Machines loader sets this key). Our `scripts/summarize_smoothing.py` makes the plots instead.

**Result: 281 of 331 CMS MC histograms accepted** (list: `accepted_names.txt`). Rejected 50 (`rejected_names_reasons.txt`):
- 43: fewer than 25 bins with more than 1 event
- 4: fewer than 25 bins above the minimum background (1 event) after smoothing
- 2: too flat (first bin less than 10 events above the last)
- 1: the GPR crash above (`mass_m0j0j1_cat_0ex_1mx_3jx_0bx`)

Fit methods used for the 281: GPR 217, "Gaussian" functional form 33, polynomials of order 2-5: 31.
Kept range: 25-356 bins (median 107), starting at 60-300 GeV and ending at 330-3,850 GeV.

Six examples (`figures/`), black = raw summed MC with its MC errors, orange = smoothed curve, lower panel = Z_LR (MC vs curve):

| Figure | Verdict |
|---|---|
| `smooth_mass_b0b1_cat_1ex_1mx_0jx_2bx...png` (best Z_LR) | **Good.** The GPR curve follows the MC over 120-1,000 GeV. |
| `smooth_mass_e0j0b0_cat_1ex_0mx_2jx_1bx...png` (typical GPR) | **Good.** Above ~1.5 TeV the MC is spiky (few heavy-weight events, empty/negative bins) and the curve goes sensibly through the middle. |
| `smooth_mass_m0j0_cat_1ex_1mx_2jx_0bx...png` (typical polynomial) | **Good.** Deviations look random. |
| `smooth_mass_e0m0_cat_2ex_1mx_1jx_0bx...png` (small sample, "Gaussian" form) | **Acceptable.** Mild systematic pattern (curve a little high at 150-220 GeV, a little low at 230-390 GeV). |
| `smooth_mass_m0j0_cat_0ex_1mx_1jx_0bx...png` (worst Z_LR) | **Looks right by eye, but is not precise enough for its statistics:** ~2 million events per bin at the start, so a few-tenths-of-a-percent deviation (250-450 GeV) shows as >5σ. Matters little for training (training uses only the smooth curve), but this is the kind of histogram where the smoothing is least faithful. |
| `smooth_mass_m0j0j1_cat_0ex_1mx_3jx_0bx...png` (crashed, rejected) | **Bad input for the fit:** the kept range runs to 7.3 TeV, and above ~2 TeV it is mostly empty or tiny-weight bins (down to 1e-5 events). The cut keeps everything up to the **last** bin with >1 event, so the kept high-mass tails can stretch the fitted range into very sparse regions. |

Overall: the smoothing is usable. The Z_LR RMS per histogram is 2.1 (median), but it is not a clean quality measure for weighted MC. 225 of the 281 accepted histograms still contain at least one negative bin inside their kept range (in the sparse tails).

### 4b. Functions + generation (`configs/cms_generate.yaml`, `scripts/job_cms_generate.sh`, 8 cores)

- **D1 (background mix):** `generate.py` gives every input shape the same number of copies, so the analytic/simulated mix is set by how many shapes each source has. **The framework's default makes 980 function shapes; with our 281 MC shapes that would be 78 % functions / 22 % MC, the opposite of D1.** We set `function.number_of_samples: 141` (= 281/2; the code rounds up to 13 per function × 11 functions = 143). **Measured mix in the generated sample: 66.3 % smoothed CMS MC, 33.7 % analytic functions**, i.e. the paper's ~2/3 : 1/3.
- **D2 (signals):** unchanged framework standard: Gaussian, 1 bin wide (injected and hypothesis), strength Z uniformly 3-10. The fraction with signal was 0.5, as the group's workflow uses for training (`configs/snakemake.yaml: train_percent_with_signal: 0.5`); measured 49.8 %.
- **D3 (size):** train 15,000 requested → **14,840 generated** (= 35 copies × 424 shapes); validation 1,500 → 1,696. That is 1 % of `analysis.yaml`'s 1,500,000 (0.5 % of the workflow's 3,000,000).
- Sanity: generated histograms have 25-356 bins; the true maximum Z is a median 6.5 with a signal and 2.4 without (expected).

## 5. Measured cost and projection to the full size

Measured (train sample, 14,840 histograms; validation gave the same within 2 %):

| per 1,000 generated histograms | value |
|---|---|
| CPU time | **88 CPU-seconds** (0.024 CPU-h) |
| Disk | **3.9 MB** |
| Files | **none extra**: each generation job writes a fixed 8 files whatever its size |

One-off costs: smoothing 6.8 CPU-h (already done, reusable), functions ~1 s.

| Full size | Generation CPU | Disk | Files |
|---|---|---|---|
| `analysis.yaml` standard: 1,500,000 training | 37 CPU-h | 5.9 GB | 8 per job |
| Paper / group workflow: 3,000,000 training | 73 CPU-h | 11.8 GB | 8 per job |
| **Complete workflow set** (`snakemake.yaml`): 3.0 M train + 0.3 M validation + 4 × 0.3 M test = 4.5 M | **110 CPU-h** | **17.7 GB**, ~35 GB at peak if the per-job folders are kept next to the merged copies | ~75 generation jobs × 8 + merged sets + 5 models + predictions + logs ≈ **900 files** |

Against our limit: now **133,394** files in `/storage/agrp/berkom` (132,871 before this test; our BumpNet area is 500 files / 255 MB). A full run adds about 900 → **~134,300, well below 140,000**. Disk is not a problem.
Wall time: 50 parallel jobs of 60,000 histograms each are ~1.5 CPU-h each, about 11 min on 8 cores.

**Not measured yet: GPU training time on the full set.** The config uses up to 500 epochs (early stopping, patience 50), 5 networks, and the gpu queue's 72 h limit. Training resumes automatically from `last.ckpt` if resubmitted. Loading 3 M histograms needs roughly 10-15 GB of memory, so the 20 GB used by `submit_pbs.py` may be tight.

## 6. Decisions needed before the full run (with recommendation)

1. **Training size: 1.5 M (`analysis.yaml` default) or 3 M (paper and the group's workflow)?** Recommend **3 M**, as in the paper. Cost 73 CPU-h for training data, 110 CPU-h for the full set. Cheap on our cluster.
2. **Background mix:** keep D1 (1/3 functions, 2/3 CMS MC, i.e. ~141 function shapes for our 281 MC shapes) rather than the framework default (980 functions = 78 % functions)? Recommend **keep D1**.
3. **Share of training histograms with a signal: 0.5 (group workflow) or 1.0 (`analysis.yaml`)?** Recommend **0.5**, what the group actually trains with.
4. **Smoothing robustness:** use our driver (one crashing histogram is rejected instead of stopping the run) or blacklist the crashing histogram by name in the config? Recommend **our driver**, and tell Ilan about the three BumpNet problems we found (GPR crash not caught, `bin_content_bsm` plot error for ROOT input, equal-length-input `np.log` error), plus the `verbose` / PyTorch issue.
5. **High-mass tails:** the default cut keeps each histogram up to its last bin with >1 event, so the kept tails stretch some fits into very sparse regions (one crash, and negative bins in 225 of 281 accepted histograms). **This is a physics choice for Matan/Shikma.** Options: (a) keep the framework default (recommended for the first training: it is what BumpNet expects, and 281/331 fits are usable); (b) use the 7 Dec delivery without tails for the smoothing; (c) a stricter cut (e.g. a higher `min_num_events`).
6. **Next GPU step:** before the full run, one ≤1 h GPU job training on this 1 % CMS sample, to measure the time per epoch and the memory. That gives a real estimate of the full training time. Recommend **yes**.
7. **Number of networks:** the workflow trains 5 and merges their outputs. Recommend **1 first**, then 5 once the time per network is known.
8. **Environment:** keep LCG_110_cuda + our 1-file add-on for CPU steps and the shared `common` env for GPU steps (no conda environment, no file-count risk). Recommend **keep**.

## 7. Files in this folder

- `configs/`: `ci_ours.yaml` (mini-example), `cms_smooth.yaml`, `cms_generate.yaml`
- `scripts/`: environment (`bn_env.sh`, `build_addon.sh`, `check_env.py`), PBS jobs (`job_*.sh`), `inspect_cms_input.py`, `smooth_robust.py`, `summarize_smoothing.py`
- `figures/`: the 6 smoothing examples
- `accepted_names.txt`, `rejected_names_reasons.txt`: smoothing result per histogram

Follow-up 14 Dec (GPU timing test, test sets, projection for the full training): `GPU_TIMING_20261214.md`.

Not in git (stay on the cluster): the BumpNet code, the add-on tarball, the CMS input copies and all generated data (`/storage/agrp/berkom/bumpnet/work/`).
