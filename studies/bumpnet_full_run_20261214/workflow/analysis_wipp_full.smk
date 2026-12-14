# ---------------------------------------------------------------------------------------------------------------
# analysis_wipp_full.smk: OUR COPY of BumpNet's snakemake/workflow/analysis.smk (Ilan's code, md5 3a5772e1d3432d92ad12aa6ff9befc53),
# for the FIRST FULL training on CMS (14 Dec 2026). Starting point: our 1% test copy
# studies/snakemake_test_20261214/workflow/analysis_wipp.smk, whose changes 1-4 are kept unchanged:
#   1. The line  configfile: "BumpNet/configs/snakemake.yaml"  is removed: the settings come only from OUR config file.
#   2. Every  --config BumpNet/configs/analysis.yaml  ->  --config {BN_CONFIG}  (config key bn_config).
#   3. Every  python[3] BumpNet/<script>  ->  python[3] {BN_CODE}/<script>  (config key bn_code, read-only code).
#   4. rule smooth runs OUR robust driver (config key smooth_driver) in place of BumpNet's smooth.py. For this run the
#      driver is smooth_snakemake_seeded.py -> smooth_robust_seeded.py: R's random generator is seeded before each
#      histogram's fit from the histogram name, so the smoothing is repeatable (REPORT.md section 3).
# NEW changes for the full run (each needed for the hold-out and the 4 test sets that Matan asked for):
#   5. rule holdout (NEW): after smoothing, our script holdout_split.py COPIES 25% of the accepted CMS MC shapes (random,
#      seed 2026; config keys holdout_script, holdout_fraction, holdout_seed) into holdout/heldout/NOSYS and the other
#      75% into holdout/train_pool/NOSYS. The smoothing output is only read.
#   6. rule function reads the TRAINING POOL (holdout/train_pool/NOSYS) instead of all smoothed MC: function.py takes
#      the dynamic range of its analytic shapes from these histograms, so no held-out shape influences training data.
#   7. rule generate (training and validation) reads training pool + functions (instead of smoothed/NOSYS + functions).
#      The rules split / morph and their branches are REMOVED (split_shapes and morph_systematics must be false; a
#      check below stops otherwise): BumpNet's split.py gives validation DIFFERENT shapes than training, while this run
#      uses the same 75% for training and validation, as asked.
#   8. Test sets: TEST_SOURCES mc/functions -> trainshapes/heldout:
#        trainshapes = training pool MC + functions, generated exactly like the training data, INCLUDING shape
#                      combination (--shape_combination), so the evaluation can be split by MC / function / combination;
#        heldout     = held-out MC shapes only, nominal (no combination).
#      With percent_with_signal 1.0 and 0.0 these are the 4 test sets (1)-(4). rule generate_test gets a params entry
#      that adds --shape_combination for trainshapes only.
#   9. Generation seeds: derived from ONE seed, config key generation_seed (= Maryna's generate.seed 1), instead of the
#      three fixed seeds 12345 / 67890 / 13579: random.Random(1).sample(range(1, 10**9), k) gives k DISTINCT seeds,
#      in this order: n_parallel training pieces, n_parallel//10 validation pieces, n_parallel//10 test pieces. Distinct
#      seeds matter: a "training shapes" test piece with a training piece's seed would repeat its histograms exactly.
#      As in the original, the 4 test sets share the test seeds (the original's design). The network seed (seq4,
#      random.Random(78782)) is unchanged. The seeds are listed in lists/generation_seeds.txt.
#  10. These header lines, and the lines that read the new config keys.
# Rules train, predict_generated, mergeBN_generated, validate_mergeBN_generated, plot_generated, predict_raw,
# mergeBN_raw, plot_raw and rule all are unchanged (the jobs ask for the prediction outputs explicitly).
# ---------------------------------------------------------------------------------------------------------------
import random
import os

BN_CODE = config["bn_code"]
BN_CONFIG = config["bn_config"]
SMOOTH_DRIVER = config["smooth_driver"]
HOLDOUT_SCRIPT = config["holdout_script"]
HOLDOUT_FRACTION = config["holdout_fraction"]
HOLDOUT_SEED = config["holdout_seed"]

# Load configuration from snakemake config file
container: config["container"]

n_parallel = config["n_parallel"]
n_BN = config["n_BN"]

train_size = config["train_size"]

# signal fraction used for the train/val datasets when training BumpNet
train_pws = config.get("train_percent_with_signal", 1.0)

# Training dropout; only forwarded when set, so existing runs see an unchanged command.
dropout_opt = f"--dropout {config['dropout']}" if config.get("dropout") else ""

# `--config key=false` arrives as the string "false", which is truthy.
def _config_flag(value):
    if isinstance(value, str):
        return value.strip().lower() not in ("", "false", "no", "0", "none")
    return bool(value)

amp_aug_opt = "--amplitude_augmentation" if _config_flag(config.get("amplitude_augmentation", False)) else ""

base_dir = config["directory"]
os.makedirs(base_dir, exist_ok=True)

systematics = config["sys"]

split_shapes = config["split_shapes"]
morph_systematics = config["morph_systematics"]
if split_shapes or morph_systematics:
    raise ValueError("analysis_wipp_full.smk: split_shapes and morph_systematics are not supported in this copy (change 7)")

mode_smoothing = config["mode_smoothing"]

# Shape combination of the train/val backgrounds; passed only to `rule generate`,
# so the test sets keep the nominal shapes. Compared as a string, since
# `--config shape_combination=false` arrives as the truthy string "false".
# (Our copy, change 8: also passed to the "trainshapes" test sets.)
shape_comb_opt = "--shape_combination" if str(config.get("shape_combination", False)).lower() == "true" else ""

# Change 9: all generation-piece seeds from ONE seed, distinct
_n_train, _n_val, _n_test = n_parallel, n_parallel // 10, n_parallel // 10
_gen_seeds = random.Random(config["generation_seed"]).sample(range(1, 1_000_000_000), _n_train + _n_val + _n_test)
seq1 = _gen_seeds[:_n_train]
seq2 = _gen_seeds[_n_train:_n_train + _n_val]
seq3 = _gen_seeds[_n_train + _n_val:]
rng4 = random.Random(78782)
seq4 = [rng4.randint(0, 1_000_000_000) for _ in range(n_BN)]

# Set test/val sample size to be 10% of train size via number of parallel jobs
SPLIT_SEEDS = {
    "train": seq1,
    "val":   seq2,
    "test":  seq3
}

TEST_SOURCES = ["trainshapes", "heldout"]

TRAIN_POOL = f"{base_dir}/holdout/train_pool/NOSYS"
HELDOUT = f"{base_dir}/holdout/heldout/NOSYS"

wildcard_constraints:
    split=r"[^/]+",
    source=r"trainshapes|heldout",
    mode=r"accepted|rejected",


def test_bkg_input(wildcards):
    if wildcards.source == "trainshapes":
        return [TRAIN_POOL, f"{base_dir}/functions"]
    else:  # heldout
        return [HELDOUT]


rule all:
    input:
        expand(f"{base_dir}/plots/BumpNet/generated/{{source}}", source=TEST_SOURCES),
        expand(f"{base_dir}/validateMerging/generated/{{source}}/", source=TEST_SOURCES),
        expand(f"{base_dir}/plots/BumpNet/{{mode}}/{{sys}}", sys=systematics, mode=mode_smoothing)


rule smooth:
    input:
        input_path=f"{base_dir}/rebinned/{{sys}}/rebinned.root",
        nominal_path = lambda wildcards: (
            [] if wildcards.sys == "NOSYS"
            else f"{base_dir}/smoothed/NOSYS"
        )
    output:
        directory(f"{base_dir}/smoothed/{{sys}}")
    shell:
        r"""
        python {SMOOTH_DRIVER} --bumpnet {BN_CODE} --config {BN_CONFIG} --input_path {input.input_path} --output_dir {output} --nominal_dir {input.nominal_path}
        """

rule holdout:
    input:
        f"{base_dir}/smoothed/NOSYS"
    output:
        train_pool=directory(TRAIN_POOL),
        heldout=directory(HELDOUT)
    shell:
        r"""
        python {HOLDOUT_SCRIPT} --input_dir {input} --train_pool_dir {output.train_pool} --heldout_dir {output.heldout} --fraction {HOLDOUT_FRACTION} --seed {HOLDOUT_SEED}
        """

rule function:
    input:
        smooth_dir=TRAIN_POOL
    output:
        directory(f"{base_dir}/functions")
    shell:
        r"""
        python3 {BN_CODE}/sample_generation/function.py --config {BN_CONFIG} --smooth_dir {input} --output_dir {output}
        """

rule generate:
    input:
        MC_path=TRAIN_POOL,
        func_path=f"{base_dir}/functions"
    output:
        directory(f"{base_dir}/generated/{{split}}/percent_with_signal_{{percent_with_signal}}/seed_{{seed}}")
    params:
        number_of_samples=lambda wildcards: f"{train_size//n_parallel}"
    shell:
        r"""
        python {BN_CODE}/sample_generation/generate.py --config {BN_CONFIG} --input_paths {input.MC_path} {input.func_path} --output_dir {output} --percent_with_signal {wildcards.percent_with_signal} --number_of_samples {params.number_of_samples} --seed {wildcards.seed} {amp_aug_opt} {shape_comb_opt}
        """

rule merge:
    input:
        lambda wc: expand(
            f"{base_dir}/generated/{{split}}/percent_with_signal_{{percent_with_signal}}/seed_{{seed}}",
            split=wc.split,
            percent_with_signal=wc.percent_with_signal,
            seed=SPLIT_SEEDS[wc.split]
        )
    output:
        directory(f"{base_dir}/merged/{{split}}/percent_with_signal_{{percent_with_signal}}/")
    shell:
        r"""
        python {BN_CODE}/sample_generation/merge.py --config {BN_CONFIG} --input_paths {input} --output_dir {output}
        """

rule generate_test:
    input:
        bkg_path=test_bkg_input
    output:
        directory(f"{base_dir}/generated/test/{{source}}/percent_with_signal_{{percent_with_signal}}/seed_{{seed}}")
    params:
        number_of_samples=lambda wildcards: f"{train_size//n_parallel}",
        comb=lambda wildcards: shape_comb_opt if wildcards.source == "trainshapes" else ""
    shell:
        r"""
        python {BN_CODE}/sample_generation/generate.py --config {BN_CONFIG} --input_paths {input.bkg_path} --output_dir {output} --percent_with_signal {wildcards.percent_with_signal} --number_of_samples {params.number_of_samples} --seed {wildcards.seed} {params.comb}
        """

rule merge_test:
    input:
        lambda wc: expand(
            f"{base_dir}/generated/test/{{source}}/percent_with_signal_{{percent_with_signal}}/seed_{{seed}}",
            source=wc.source,
            percent_with_signal=wc.percent_with_signal,
            seed=SPLIT_SEEDS["test"]
        )
    output:
        directory(f"{base_dir}/merged/test/{{source}}/percent_with_signal_{{percent_with_signal}}/")
    shell:
        r"""
        python {BN_CODE}/sample_generation/merge.py --config {BN_CONFIG} --input_paths {input} --output_dir {output}
        """

rule train:
    input:
        train_path=f"{base_dir}/merged/train/percent_with_signal_{train_pws}",
        val_path=f"{base_dir}/merged/val/percent_with_signal_{train_pws}"
    output:
        f"{base_dir}/BumpNetModel_{{BNseed}}/best_model.ckpt"
    retries: 3
    shell:
        r"""
        python {BN_CODE}/ml_scripts/train.py --config {BN_CONFIG} --train_dir {input.train_path} --val_dir {input.val_path} --output_dir {base_dir} --seed {wildcards.BNseed} {dropout_opt}
        """

rule predict_generated:
    input:
        input_dir=f"{base_dir}/merged/test/{{source}}/percent_with_signal_{{percent_with_signal}}",
        ckpt=f"{base_dir}/BumpNetModel_{{BNseed}}/best_model.ckpt"
    output:
        directory(f"{base_dir}/prediction_{{BNseed}}/test/{{source}}/percent_with_signal_{{percent_with_signal}}")
    shell:
        r"""
        python3 {BN_CODE}/ml_scripts/predict.py --config {BN_CONFIG} --input_dirs {input.input_dir} --output_dirs {output} --checkpoint_path {input.ckpt}
        """

rule mergeBN_generated:
    input:
        predictions=lambda wc: expand(
            f"{base_dir}/prediction_{{BNseed}}/test/{{source}}/percent_with_signal_{{percent_with_signal}}",
            source=wc.source,
            percent_with_signal=wc.percent_with_signal,
            BNseed=seq4
        )
    output:
        directory(f"{base_dir}/prediction/test/{{source}}/percent_with_signal_{{percent_with_signal}}"),
    shell:
        r"""
        python3 {BN_CODE}/ml_scripts/mergeBNoutput.py --config {BN_CONFIG} --output_dir {output} --input_dirs {input.predictions}
        """

rule validate_mergeBN_generated:
    input: 
        predictions_S=lambda wc: expand(
            f"{base_dir}/prediction_{{BNseed}}/test/{wc.source}/percent_with_signal_1.0",
            BNseed=seq4
        ),
        predictions_B=lambda wc: expand(
            f"{base_dir}/prediction_{{BNseed}}/test/{wc.source}/percent_with_signal_0.0",
            BNseed=seq4
        ),
        predictions_merge_S=f"{base_dir}/prediction/test/{{source}}/percent_with_signal_1.0",
        predictions_merge_B=f"{base_dir}/prediction/test/{{source}}/percent_with_signal_0.0",
        input_dir_S=f"{base_dir}/merged/test/{{source}}/percent_with_signal_1.0",
        input_dir_B=f"{base_dir}/merged/test/{{source}}/percent_with_signal_0.0"
    output:
        directory(f"{base_dir}/validateMerging/generated/{{source}}/")
    shell:
        r"""
        python3 {BN_CODE}/plotting/validate_merging_BN.py --config {BN_CONFIG} --output_dir {output} \
            --predictions_S {input.predictions_S} --predictions_merge_S {input.predictions_merge_S} \
            --predictions_B {input.predictions_B} --predictions_merge_B {input.predictions_merge_B} \
            --input_dir_S {input.input_dir_S} --input_dir_B {input.input_dir_B} 
        """

rule plot_generated:
    input:
        val=f"{base_dir}/validateMerging/generated/{{source}}/",
        sig_input_dir=f"{base_dir}/merged/test/{{source}}/percent_with_signal_1.0",
        bkg_input_dir=f"{base_dir}/merged/test/{{source}}/percent_with_signal_0.0",
        sig_pred_dir=f"{base_dir}/prediction/test/{{source}}/percent_with_signal_1.0",
        bkg_pred_dir=f"{base_dir}/prediction/test/{{source}}/percent_with_signal_0.0"
    output:
        directory(f"{base_dir}/plots/BumpNet/generated/{{source}}/")
    shell:
        r"""
        python3 {BN_CODE}/plotting/plot.py --config {BN_CONFIG} --bkg_input_dir {input.bkg_input_dir} --bkg_prediction_dir {input.bkg_pred_dir} --sig_input_dir {input.sig_input_dir} --sig_prediction_dir {input.sig_pred_dir} --output_dir {output}
        """

rule predict_raw:
    input: 
        input_dir=f"{base_dir}/smoothed/{{sys}}",
        ckpt=f"{base_dir}/BumpNetModel_{{BNseed}}/best_model.ckpt"
    output:
        directory(f"{base_dir}/prediction_{{BNseed}}/{{mode}}/{{sys}}")
    params:
        input_dir = lambda wildcards, input: (
            input.input_dir if wildcards.mode == "accepted" else f"{input.input_dir}/rejected"
        )
    shell:
        r"""
        python3 {BN_CODE}/ml_scripts/predict.py --config {BN_CONFIG} --input_dirs {params.input_dir} --output_dirs {output} --checkpoint_path {input.ckpt}
        """

rule mergeBN_raw:
    input: 
        predictions=lambda wc: expand(
            f"{base_dir}/prediction_{{BNseed}}/{wc.mode}/{wc.sys}",
            BNseed=seq4
        )
    output:
        directory(f"{base_dir}/prediction/{{mode}}/{{sys}}")
    shell:
        r"""
        python3 {BN_CODE}/ml_scripts/mergeBNoutput.py --config {BN_CONFIG} --output_dir {output} --input_dirs {input.predictions}
        """

rule plot_raw:
    input: 
        bkg_input_dir=f"{base_dir}/smoothed/{{sys}}",
        bkg_pred_dir=f"{base_dir}/prediction/{{mode}}/{{sys}}"
    output:
        directory(f"{base_dir}/plots/BumpNet/{{mode}}/{{sys}}")
    params:
        bkg_input_dir = lambda wildcards, input: (
            input.bkg_input_dir if wildcards.mode == "accepted" else f"{input.bkg_input_dir}/rejected"
        )
    shell:
        r"""
        python3 {BN_CODE}/plotting/plot.py --config {BN_CONFIG} --bkg_input_dir {params.bkg_input_dir} --bkg_prediction_dir {input.bkg_pred_dir}  --output_dir {output}
        """



