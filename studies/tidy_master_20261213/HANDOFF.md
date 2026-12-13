# Handoff: tidy fork master, 13 Dec 2026

## State

| branch | commit | what | pushed |
|---|---|---|---|
| `tidy/master-20261213` | `f4172a6` | origin/master `3054df3` + `delivery/2026-12-13` (ff to `aefba40`) + merge of `feature/lq-xsec-prep-20261212` `4d00757` | yes |
| `tidy/master-upstream-20261213` | this commit | the above + merge of upstream/master `0f4c614` (`76e5a9d`) + this study (`767a3dc`, then PROOF/HANDOFF/evidence) | yes (fork only) |
| `master` (origin) | `3054df3` | **unchanged**; waits for Matan | — |

**Branches deliberately NOT merged:**
- `fix/per-batch-postprocessing-20261210`
- `investigate/per-batch-postproc-20261207`

They change upstream files and are on hold per Maryna. No branch was deleted. The LQ worktree
`~/Research/atlas-utilization-lq` is untouched.

The gate (`git diff --name-status $(git merge-base upstream/master HEAD) HEAD -- <upstream files>`)
printed nothing before every push.

## Proof

See `PROOF.md`. In short, OLD = `f4172a6` and NEW = `76e5a9d` are bit-identical for:

- a. data, both settings;
- b. MC 77 samples, both settings;
- c. LQ M-1000 pair: standard, nopeakcut and normalised;
- d. start masses and BumpNet crops.

They are also bit-identical to the delivered 25 Oct, 29 Nov, 2 Dec, 12 Dec and 13 Dec files.
All 19 CMS test files pass on OLD and on NEW.

## Cluster

- **Work folder:** `/storage/agrp/berkom/atlas-utilization/work/tidy_proof_20261213/` (440 entries).
  - Tarballs: `checkouts/tidy_20261213/`.
  - Scripts and their sha256 list: `scripts/`.
- **Job 5786740** (post) was still running at 23:00 on 13 Dec, its comparison step being very slow on node
  wn017. The identical comparison was run on the login node instead (see PROOF.md). When the job
  ends it will add `compare_proof.json` and `logs/post.*`. These should say `all_identical True`
  and `post rc=0`.
- **File count:** 132,462 → 133,326.

## Next steps

1. The technical lead reviews `PROOF.md`.
2. Matan writes "update master".
3. Then (phase 3):
   - Fast-forward origin/master to `tidy/master-upstream-20261213`. This must be a fast-forward
     only; if it is not, STOP.
   - Run the gate, then push.
   - Report the new master hash, and confirm that master contains `delivery/2026-12-13` and
     `feature/lq-xsec-prep-20261212`.
   - Switch the main folder back to master.
