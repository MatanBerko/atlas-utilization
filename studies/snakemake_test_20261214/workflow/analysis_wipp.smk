# ---------------------------------------------------------------------------------------------------------------
# analysis_wipp.smk: OUR COPY of BumpNet's snakemake/workflow/analysis.smk (Ilan's code, md5 3a5772e1d3432d92ad12aa6ff9befc53),
# for the WIPP cluster. The rules, their order, wildcards, seeds and file layout are UNCHANGED. Exactly these changes:
#   1. The line  configfile: "BumpNet/configs/snakemake.yaml"  is removed: the settings come only from OUR config file,
#      given on the command line (--configfile), so nothing from the group's snakemake.yaml leaks in.
#   2. Every  --config BumpNet/configs/analysis.yaml  ->  --config {BN_CONFIG}  (config key bn_config): the BumpNet
#      settings (our function count, generation, training, ...) are in OUR config file, not in Ilan's analysis.yaml.
#   3. Every  python[3] BumpNet/<script>  ->  python[3] {BN_CODE}/<script>  (config key bn_code): absolute path to the
#      read-only BumpNet code, so the workflow does not depend on a folder called "BumpNet" in the working directory.
#   4. rule smooth runs OUR robust driver (config key smooth_driver: smooth_snakemake.py -> smooth_robust.py of 13 Dec)
#      in place of BumpNet's smooth.py, with the same command-line options. Why: BumpNet's smooth.py crashed on one CMS
#      histogram (numpy LinAlgError in the GPR fit) after 64 min and saved nothing (REPORT.md of 13 Dec, section 4a);
#      our driver calls BumpNet's own smooth_histogram() unchanged and records such a histogram as rejected.
#   5. These header lines and the 3 lines that read the config keys below.
# Nothing else differs (check: diff against the original).
# ---------------------------------------------------------------------------------------------------------------
import random
import os

BN_CODE = config["bn_code"]
BN_CONFIG = config["bn_config"]
SMOOTH_DRIVER = config["smooth_driver"]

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

mode_smoothing = config["mode_smoothing"]

# Shape combination of the train/val backgrounds; passed only to `rule generate`,
# so the test sets keep the nominal shapes. Compared as a string, since
# `--config shape_combination=false` arrives as the truthy string "false".
shape_comb_opt = "--shape_combination" if str(config.get("shape_combination", False)).lower() == "true" else ""

# create four independent RNGs, seeded differently
rng1 = random.Random(12345)
rng2 = random.Random(67890)
rng3 = random.Random(13579)
rng4 = random.Random(78782)

# generate four independent sequences of seeds
seq1 = [rng1.randint(0, 1_000_000_000) for _ in range(n_parallel)]
seq2 = [rng2.randint(0, 1_000_000_000) for _ in range(n_parallel//10)]
seq3 = [rng3.randint(0, 1_000_000_000) for _ in range(n_parallel//10)]
seq4 = [rng4.randint(0, 1_000_000_000) for _ in range(n_BN)]

# Set test/val sample size to be 10% of train size via number of parallel jobs
SPLIT_SEEDS = {
    "train": seq1,
    "val":   seq2,
    "test":  seq3
}

TEST_SOURCES = ["mc", "functions"]

wildcard_constraints:
    split=r"[^/]+",
    source=r"mc|functions",
    mode=r"accepted|rejected",


def test_bkg_input(wildcards):
    if wildcards.source == "mc":
        if split_shapes:
            return f"{base_dir}/bkg_split/test/NOSYS"
        elif morph_systematics:
            return f"{base_dir}/morphed/test/seed_{wildcards.seed}"
        else:
            return f"{base_dir}/smoothed/NOSYS"
    else:  # functions
        if split_shapes:
            return f"{base_dir}/bkg_split/test/functions"
        else:
            return f"{base_dir}/functions"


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

rule function:
    input:
        smooth_dir=f"{base_dir}/smoothed/NOSYS"
    output:
        directory(f"{base_dir}/functions")
    shell:
        r"""
        python3 {BN_CODE}/sample_generation/function.py --config {BN_CONFIG} --smooth_dir {input} --output_dir {output}
        """

if split_shapes:
    rule split:
        input: 
            MC_path=f"{base_dir}/smoothed/NOSYS",
            func_path=f"{base_dir}/functions"
        output:
            directory(f"{base_dir}/bkg_split/test/NOSYS"),
            directory(f"{base_dir}/bkg_split/test/functions"),
            directory(f"{base_dir}/bkg_split/train/NOSYS"),
            directory(f"{base_dir}/bkg_split/train/functions"),
            directory(f"{base_dir}/bkg_split/val/NOSYS"),
            directory(f"{base_dir}/bkg_split/val/functions")
        shell:
            r"""
            python3 {BN_CODE}/sample_generation/split.py --config {BN_CONFIG} --input_paths {input.MC_path} {input.func_path}
            """

if morph_systematics:
    rule morph:
        input:
            NOSYS_path=f"{base_dir}/smoothed/NOSYS",
            syst_path=expand(f"{base_dir}/smoothed/{{sys}}", sys=systematics),
            syst_base_path=f"{base_dir}/smoothed"
        output:
            directory(f"{base_dir}/morphed/{{split}}/seed_{{seed}}")
        params:
            number_of_samples=lambda wildcards: f"{train_size//n_parallel}"
        shell:
            r"""
            python3 {BN_CODE}/sample_generation/morphing.py --config {BN_CONFIG} --input_path_nominal {input.NOSYS_path} --base_syst_path {input.syst_base_path} --output_dir {output} --number_of_samples {params.number_of_samples} --seed {wildcards.seed}
            """

rule generate:
    input:
        MC_path=f"{base_dir}/bkg_split/{{split}}/NOSYS" if split_shapes else (f"{base_dir}/morphed/{{split}}/seed_{{seed}}" if morph_systematics else f"{base_dir}/smoothed/NOSYS"),
        func_path=f"{base_dir}/bkg_split/{{split}}/functions" if split_shapes else f"{base_dir}/functions"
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
        number_of_samples=lambda wildcards: f"{train_size//n_parallel}"
    shell:
        r"""
        python {BN_CODE}/sample_generation/generate.py --config {BN_CONFIG} --input_paths {input.bkg_path} --output_dir {output} --percent_with_signal {wildcards.percent_with_signal} --number_of_samples {params.number_of_samples} --seed {wildcards.seed}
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



