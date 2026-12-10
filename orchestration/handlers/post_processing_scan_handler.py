"""
PostProcessingScanHandler - Handles the post-processing scan state.

Delegates to ``post_processing_pipeline.scan_post_processing_cuts``.
"""

from datetime import datetime

from orchestration.context import PipelineContext
from orchestration.states import PipelineState
from .base import StateHandler


class PostProcessingScanHandler(StateHandler):
    """
    Handler for POST_PROCESSING_SCAN state.

    Run once, after all mass-calculation batches and before the batch
    post-processing jobs. Reads every im_batch_<n>.sqlite shard (read-only)
    and writes the global prune list and cut values that the batch jobs apply.
    """

    def handle(self, context: PipelineContext) -> tuple[PipelineContext, PipelineState]:
        self._log_state_entry(context)

        pp = context.config.post_processing_config
        start = datetime.now()

        from services.pipelines.post_processing_pipeline import (
            post_processing_cuts_path,
            scan_post_processing_cuts,
        )

        config_dict = {
            "input_dir": pp.input_dir,
            "output_dir": pp.output_dir,
            "cuts_path": post_processing_cuts_path(pp.output_dir),
            "peak_detection_bin_width_gev": pp.peak_detection_bin_width_gev,
            "z_peak_cutoff": pp.z_peak_cutoff,
            "max_mass_cutoff": pp.max_mass_cutoff,
            "min_events_per_fs": context.config.mass_calculation_config.min_events_per_fs,
        }

        self.logger.info(
            f"Running post-processing scan: input={pp.input_dir}  cuts={config_dict['cuts_path']}"
        )
        cuts_path = scan_post_processing_cuts(config_dict)

        elapsed = (datetime.now() - start).total_seconds()
        self.logger.info(f"Post-processing scan complete in {elapsed:.1f}s")

        updated = context.with_custom_data(
            "post_processing_scan",
            {"total_time_sec": elapsed, "cuts_path": cuts_path},
        )
        next_state = self._determine_next_state(updated)
        self._log_state_exit(context, next_state)
        return updated, next_state
