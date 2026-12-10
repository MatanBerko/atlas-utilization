"""
Post-processing pipeline for invariant mass arrays.

Processes IM arrays to:
1. Remove the Z-peak for appropriate channels + apply 10TeV hard cutoff
2. Bin data using specified bin widths
3. Find the rightmost highest bin (peak)
4. Remove data before the peak
5. Split arrays by the first empty bin into main + outliers

Distributed runs: the post_processing_scan task reads every mass-calculation
shard once and writes the global prune list and per-key cut values (steps
3-5 on the whole data) to the cuts file; each batch job then applies them to
its own shard, so 20 batches give the same arrays as one job.
"""
import json
import logging
import sys
import os
import re
from collections import defaultdict
from typing import Dict, Iterable, Iterator, List, Optional, Tuple
import numpy as np

from services.pipelines.im_pipeline import MC_WEIGHT_SUFFIX
from services.storage.sqlite_shards import (
    SqliteArrayShardWriter,
    final_state_of_signature,
    final_states_below_min_events,
    iter_arrays_for_signature,
    iter_arrays_for_signature_readonly,
    list_signatures,
    prune_final_states_below_min_events,
    signature_entry_counts,
)



# Mass-calculation shard written by batch job <n>
_IM_SHARD_PATTERN = re.compile(r'^im_batch_(\d+)\.sqlite$')

# Written by the scan, read by every batch post-processing job
CUTS_FILENAME = "post_processing_cuts.json"
CUTS_FORMAT_VERSION = 1

# Signature layout: <prefix>_FS_<final_state>_IM_<letter><rank>...
_IM_PART_PATTERN = re.compile(r'_IM_([a-z0-9]+)(?:_main|_outliers)?$')
_IM_PARTICLE_PATTERN = re.compile(r'([emjgtb])(\d+)')
_DILEPTON_LETTERS = frozenset({'e', 'm'})


def _dilepton_flavor(signature: str) -> bool:
    """
    Return True when the IM part of ``signature`` contains a same-flavor
    lepton pair (an ee or a mumu pair), else False.
    """
    match = _IM_PART_PATTERN.search(signature)
    if not match:
        return False

    particles = _IM_PARTICLE_PATTERN.findall(match.group(1))
    letters = [letter for letter, _rank in particles]
    return any(letters.count(flavor) >= 2 for flavor in _DILEPTON_LETTERS)


def _z_peak_mask(
    arr: np.ndarray, signature: str, z_peak_cutoff: float, logger: logging.Logger
) -> np.ndarray:
    """
    Mask keeping masses at or above ``z_peak_cutoff`` GeV for channels containing
    same-flavour dileptons.

    Everything is kept for every other channel and when the cut is disabled
    (cutoff <= 0).
    """
    if z_peak_cutoff <= 0 or not _dilepton_flavor(signature):
        return np.ones(len(arr), dtype=bool)

    keep = arr >= z_peak_cutoff
    removed = len(arr) - int(np.count_nonzero(keep))
    if removed:
        logger.debug(
            f"{signature}: Z-peak cut removed {removed} dilepton values "
            f"below {z_peak_cutoff:.1f} GeV"
        )
    return keep


def _apply_z_peak_cut(
    arr: np.ndarray, signature: str, z_peak_cutoff: float, logger: logging.Logger
) -> np.ndarray:
    """Drop masses below ``z_peak_cutoff`` GeV for same-flavour dilepton channels."""
    return arr[_z_peak_mask(arr, signature, z_peak_cutoff, logger)]


def process_im_arrays(config: Dict, file_list: Optional[List[str]] = None) -> List[str]:
    logger = _init_logging()

    input_dir = config["input_dir"]
    output_dir = config["output_dir"]
    peak_detection_bin_width_gev = config["peak_detection_bin_width_gev"]
    z_peak_cutoff = config["z_peak_cutoff"]
    max_mass_cutoff = config["max_mass_cutoff"]

    os.makedirs(output_dir, exist_ok=True)

    if file_list is not None:
        sqlite_files = [f for f in file_list if f.endswith(".sqlite")]
        if sqlite_files:
            logger.info(f"Using explicit file list with {len(sqlite_files)} SQLite shard file(s)")
            existing_sqlite = []
            for filename in sqlite_files:
                file_path = os.path.join(input_dir, filename)
                if os.path.exists(file_path):
                    existing_sqlite.append(filename)
                else:
                    logger.warning(f"File {filename} not found in {input_dir}, skipping")
            if not existing_sqlite:
                logger.warning(f"None of the {len(sqlite_files)} specified SQLite files exist in {input_dir}")
                return []
            return _process_im_sqlite(config, existing_sqlite, logger)

        im_array_files = [f for f in file_list if f.endswith(".npy")]
        logger.info(f"Using explicit file list with {len(im_array_files)} IM array files")

        existing_files = []
        for filename in im_array_files:
            file_path = os.path.join(input_dir, filename)
            if os.path.exists(file_path):
                existing_files.append(filename)
            else:
                logger.warning(f"File {filename} not found in {input_dir}, skipping")
        im_array_files = existing_files

        if not im_array_files:
            logger.warning(f"None of the {len(file_list)} specified files exist in {input_dir}")
            return []
    else:
        if not os.path.exists(input_dir) or len(os.listdir(input_dir)) == 0:
            logger.warning(f"Input directory '{input_dir}' is empty or doesn't exist.")
            return []

        sqlite_files = [f for f in os.listdir(input_dir) if f.endswith(".sqlite")]
        if sqlite_files:
            return _process_im_sqlite(config, sorted(sqlite_files), logger)

        im_array_files = [f for f in os.listdir(input_dir) if f.endswith(".npy")]
        if not im_array_files:
            logger.warning(f"No .npy files found in {input_dir}")
            return []

        batch_job_index = config.get("batch_job_index")
        total_batch_jobs = config.get("total_batch_jobs")
        if batch_job_index is not None and total_batch_jobs is not None:
            im_array_files = _get_batch_files(im_array_files, batch_job_index, total_batch_jobs)
            logger.info(f"Batch {batch_job_index}/{total_batch_jobs}: Processing {len(im_array_files)} files")

    total_arrays = len(im_array_files)
    logger.info(f"Processing {total_arrays} IM arrays for peak removal and splitting...")

    processed_files = []
    for im_array_filename in im_array_files:
        try:
            output_files = _process_single_array(
                im_array_filename, input_dir, output_dir, peak_detection_bin_width_gev, logger,
                z_peak_cutoff, max_mass_cutoff
            )
            if output_files:
                processed_files.extend(output_files)
        except Exception as e:
            logger.error(f"Error processing {im_array_filename}: {e}", exc_info=True)

    logger.info(f"Post-processing complete. Created {len(processed_files)} processed arrays.")
    return processed_files


def _select_batch_shard(sqlite_files: List[str], batch_idx: int) -> str:
    """The one shard im_batch_<batch_idx>.sqlite of a batch job (exact name match).

    Raises ValueError when there is no such shard or more than one.
    """
    matches = []
    for filename in sqlite_files:
        m = _IM_SHARD_PATTERN.match(os.path.basename(filename))
        if m and int(m.group(1)) == int(batch_idx):
            matches.append(filename)
    if len(matches) != 1:
        raise ValueError(
            f"Batch {batch_idx}: expected exactly one im_batch_{batch_idx}.sqlite "
            f"among {len(sqlite_files)} shard file(s), found {matches}"
        )
    return matches[0]


def _process_im_sqlite(config: Dict, sqlite_files: List[str], logger: logging.Logger) -> List[str]:
    if config.get("batch_job_index") is not None:
        return _apply_scanned_cuts(config, sqlite_files, logger)

    input_dir = config["input_dir"]
    output_dir = config["output_dir"]
    bin_width = config["peak_detection_bin_width_gev"]
    z_peak_cutoff = config["z_peak_cutoff"]
    max_mass_cutoff = config["max_mass_cutoff"]
    min_events_per_fs = int(config.get("min_events_per_fs", 0))
    db_paths = [os.path.join(input_dir, filename) for filename in sqlite_files]
    removed_final_states = prune_final_states_below_min_events(
        db_paths, min_events_per_fs
    )
    if removed_final_states:
        logger.info(
            "Removed %d final states below the global %d-event threshold",
            len(removed_final_states),
            min_events_per_fs,
        )

    batch_idx = config.get("batch_job_index")
    if batch_idx is None:
        # Fall back to parsing from shard names like im_batch_3.sqlite
        for f in sqlite_files:
            m = re.search(r"(\d+)", f)
            if m:
                batch_idx = int(m.group(1))
                break
    shard_name = f"processed_batch_{batch_idx if batch_idx else 1}.sqlite"
    shard_path = os.path.join(output_dir, shard_name)
    if os.path.exists(shard_path):
        os.remove(shard_path)

    writer = SqliteArrayShardWriter(shard_path)

    signatures = set()
    for filename in sqlite_files:
        signatures.update(list_signatures(os.path.join(input_dir, filename)))

    logger.info(
        f"Processing {len(signatures)} signatures from {len(sqlite_files)} IM shard file(s) "
        f"into {shard_name}"
    )
# NEW — group by FS_IM key first, then merge all chunks:
    # group signatures by FS_IM key (strip batch/chunk prefix)
    from collections import defaultdict
    fs_im_groups = defaultdict(list)
    for sig in signatures:
        # extract FS_IM part: everything from "_FS_" onward
        m = re.search(r'(_FS_.+)', sig)
        fs_im_key = m.group(1) if m else sig
        fs_im_groups[fs_im_key].append(sig)

    logger.info(f"Grouped {len(signatures)} signatures into {len(fs_im_groups)} unique FS_IM keys")

    written = 0
    COMMIT_EVERY = 1000
    processed = 0
    try:
        for fs_im_key in sorted(fs_im_groups.keys()):
            # Per-event MC weight arrays are processed as siblings of their
            # physics signature below, never as signatures in their own right.
            if fs_im_key.endswith(MC_WEIGHT_SUFFIX):
                continue

            chunk_sigs = fs_im_groups[fs_im_key]
            chunks = []
            weight_chunks = []
            for sig in chunk_sigs:
                for filename in sqlite_files:
                    db_path = os.path.join(input_dir, filename)
                    sig_chunks = list(iter_arrays_for_signature(db_path, sig))
                    chunks.extend(sig_chunks)
                    # Gather the parallel weights in the SAME order so that
                    # mass[i] and weight[i] stay aligned through every step.
                    weight_chunks.extend(
                        iter_arrays_for_signature(db_path, sig + MC_WEIGHT_SUFFIX)
                    )
            if not chunks:
                continue

            arr = np.concatenate(chunks) if len(chunks) > 1 else chunks[0]
            if len(arr) == 0:
                continue

            warr = None
            if weight_chunks:
                warr = np.concatenate(weight_chunks) if len(weight_chunks) > 1 else weight_chunks[0]
                if len(warr) != len(arr):
                    logger.warning(
                        f"{fs_im_key}: {len(warr)} MC weights for {len(arr)} masses; "
                        "alignment lost, writing it unweighted"
                    )
                    warr = None

            # Every step is a boolean mask on the mass array, applied to the
            # weights as well so both stay aligned.
            keep = _z_peak_mask(arr, fs_im_key, z_peak_cutoff, logger)
            if max_mass_cutoff > 0:
                keep &= arr <= max_mass_cutoff
            arr = arr[keep]
            if warr is not None:
                warr = warr[keep]
            if len(arr) == 0:
                continue

            # The peak is located on the weighted spectrum when weights exist:
            # that is the distribution BumpNet will see, and for sliced samples
            # the raw-count maximum sits where the tiny-weight slice piles up.
            peak_mass = _find_rightmost_highest_peak(arr, bin_width, logger, weights=warr)
            if peak_mass is not None:
                keep = arr >= peak_mass
                arr = arr[keep]
                if warr is not None:
                    warr = warr[keep]
            if len(arr) == 0:
                continue

            main_mask = _main_array_mask(arr, bin_width, logger)
            main_array, outliers_array = arr[main_mask], arr[~main_mask]
            if len(main_array) > 0:
                writer.append_array(f"{fs_im_key}_main", main_array)
                written += 1
                if warr is not None:
                    writer.append_array(f"{fs_im_key}_main{MC_WEIGHT_SUFFIX}", warr[main_mask])
            if len(outliers_array) > 0:
                writer.append_array(f"{fs_im_key}_outliers", outliers_array)
                written += 1
                if warr is not None:
                    writer.append_array(f"{fs_im_key}_outliers{MC_WEIGHT_SUFFIX}", warr[~main_mask])

            processed += 1                          # ← new
            if processed % COMMIT_EVERY == 0:       # ← new
                writer.commit()                     # ← new: periodic commit
                logger.info(f"Post-processing progress: {processed}/{len(fs_im_groups)} signatures committed")  # ← new

        writer.commit()  # ← final commit for remainder    
    finally:
        writer.close()

    logger.info(f"Post-processing complete. Created {written} processed array chunks in {shard_name}.")
    return [shard_name]


def post_processing_cuts_path(output_dir: str) -> str:
    """The cuts file sits in the run directory, next to im_arrays_processed/."""
    return os.path.join(os.path.dirname(os.path.normpath(output_dir)), CUTS_FILENAME)


def _cuts_config_values(config: Dict) -> Dict:
    """Config values the cut values depend on; scan and batch jobs must agree."""
    return {
        "min_events_per_fs": int(config.get("min_events_per_fs", 0)),
        "peak_detection_bin_width_gev": float(config["peak_detection_bin_width_gev"]),
        "z_peak_cutoff": float(config["z_peak_cutoff"]),
        "max_mass_cutoff": float(config["max_mass_cutoff"]),
    }


def _fs_im_key(signature: str) -> str:
    """FS_IM key of a signature: everything from "_FS_" onward."""
    m = re.search(r'(_FS_.+)', signature)
    return m.group(1) if m else signature


def scan_post_processing_cuts(config: Dict) -> str:
    """
    Read-only pass over every mass-calculation shard, run once after all
    mass-calculation batches and before the batch post-processing jobs.

    Computes what the single job computes on the whole data: the global list
    of final states below min_events_per_fs (nothing is deleted) and, per
    FS_IM key, the peak and split masses. Keys are streamed chunk by chunk,
    never loaded whole. Writes the cuts file and returns its path.
    """
    logger = _init_logging()
    input_dir = config["input_dir"]
    values = _cuts_config_values(config)
    cuts_path = config.get("cuts_path") or post_processing_cuts_path(config["output_dir"])

    sqlite_files = sorted(f for f in os.listdir(input_dir) if f.endswith(".sqlite"))
    shards = sorted(
        (f for f in sqlite_files if _IM_SHARD_PATTERN.match(f)),
        key=lambda f: int(_IM_SHARD_PATTERN.match(f).group(1)),
    )
    unexpected = [f for f in sqlite_files if f not in shards]
    if unexpected:
        raise ValueError(
            f"{input_dir} holds SQLite files that are not im_batch_<n>.sqlite shards: {unexpected}"
        )
    if not shards:
        raise ValueError(f"No im_batch_<n>.sqlite shards in {input_dir}")
    db_paths = [os.path.join(input_dir, f) for f in shards]

    removed = final_states_below_min_events(db_paths, values["min_events_per_fs"])
    removed_set = set(removed)
    entries_by_path = {path: signature_entry_counts(path) for path in db_paths}
    sources_by_key = defaultdict(list)
    for path, entries in entries_by_path.items():
        for sig in entries:
            fs_im_key = _fs_im_key(sig)
            if fs_im_key.endswith(MC_WEIGHT_SUFFIX) or final_state_of_signature(sig) in removed_set:
                continue
            sources_by_key[fs_im_key].append((path, sig))
    logger.info(
        f"Scanning {len(sources_by_key)} FS_IM keys in {len(shards)} shard(s); "
        f"{len(removed)} final states below the global {values['min_events_per_fs']}-event threshold"
    )

    cuts = {}
    for n_done, fs_im_key in enumerate(sorted(sources_by_key), start=1):
        key_cuts = _scan_key_cuts(fs_im_key, sources_by_key[fs_im_key], entries_by_path, values, logger)
        if key_cuts is not None:
            cuts[fs_im_key] = key_cuts
        if n_done % 1000 == 0:
            logger.info(f"Scan progress: {n_done}/{len(sources_by_key)} keys")

    doc = {
        "format_version": CUTS_FORMAT_VERSION,
        "config": values,
        "shards": {
            f: sum(entries_by_path[path].values()) for f, path in zip(shards, db_paths)
        },
        "removed_final_states": removed,
        "cuts": cuts,
    }
    tmp_path = f"{cuts_path}.tmp"
    with open(tmp_path, "w") as fh:
        json.dump(doc, fh, indent=1)
    os.replace(tmp_path, cuts_path)
    logger.info(f"Wrote cut values for {len(cuts)} FS_IM keys to {cuts_path}")
    return cuts_path


def _load_cuts(config: Dict, shard: str, shard_entries: int) -> Dict:
    """
    Read the scan's cuts file and check it was made for this run and config.

    Raises instead of falling back to per-batch cuts.
    """
    cuts_path = config.get("cuts_path") or post_processing_cuts_path(config["output_dir"])
    if not os.path.exists(cuts_path):
        raise FileNotFoundError(
            f"Batch post-processing needs {cuts_path}. Run the post_processing_scan task "
            "once, after all mass-calculation batches, before the batch jobs."
        )
    with open(cuts_path) as fh:
        doc = json.load(fh)
    if doc.get("format_version") != CUTS_FORMAT_VERSION:
        raise ValueError(
            f"{cuts_path} has format version {doc.get('format_version')}, "
            f"expected {CUTS_FORMAT_VERSION}; rerun post_processing_scan"
        )
    expected = _cuts_config_values(config)
    if doc.get("config") != expected:
        raise ValueError(
            f"{cuts_path} was made with {doc.get('config')}, but this job uses {expected}; "
            "rerun post_processing_scan with the same config"
        )
    if doc["shards"].get(shard) != shard_entries:
        raise ValueError(
            f"{shard} has {shard_entries} entries but the scan in {cuts_path} saw "
            f"{doc['shards'].get(shard)}; rerun post_processing_scan"
        )
    return doc


def _apply_scanned_cuts(config: Dict, sqlite_files: List[str], logger: logging.Logger) -> List[str]:
    """
    Batch post-processing: this job's shard only, with the global cuts from
    the scan. Final states on the scan's prune list are skipped, and the peak
    and split masses are taken from the cuts file instead of recomputed. The
    shard is opened read-only; nothing is pruned or deleted.
    """
    input_dir = config["input_dir"]
    output_dir = config["output_dir"]
    z_peak_cutoff = config["z_peak_cutoff"]
    max_mass_cutoff = config["max_mass_cutoff"]
    batch_idx = int(config["batch_job_index"])

    shard = _select_batch_shard(sqlite_files, batch_idx)
    db_path = os.path.join(input_dir, shard)
    entries = signature_entry_counts(db_path)
    doc = _load_cuts(config, shard, sum(entries.values()))
    removed = set(doc["removed_final_states"])
    cuts = doc["cuts"]

    fs_im_groups = defaultdict(list)
    for sig in entries:
        fs_im_key = _fs_im_key(sig)
        if fs_im_key.endswith(MC_WEIGHT_SUFFIX) or final_state_of_signature(sig) in removed:
            continue
        fs_im_groups[fs_im_key].append(sig)

    shard_name = f"processed_batch_{batch_idx}.sqlite"
    shard_path = os.path.join(output_dir, shard_name)
    if os.path.exists(shard_path):
        os.remove(shard_path)
    logger.info(
        f"Applying scanned cuts to {len(fs_im_groups)} FS_IM keys of {shard} into {shard_name}"
    )

    writer = SqliteArrayShardWriter(shard_path)
    written = 0
    try:
        for n_done, fs_im_key in enumerate(sorted(fs_im_groups), start=1):
            key_cuts = cuts.get(fs_im_key)
            if key_cuts is None:
                continue  # the single job writes nothing for this key
            chunks, weight_chunks = [], []
            for sig in sorted(fs_im_groups[fs_im_key]):
                chunks.extend(iter_arrays_for_signature_readonly(db_path, sig))
                if key_cuts["weighted"]:
                    weight_chunks.extend(
                        iter_arrays_for_signature_readonly(db_path, sig + MC_WEIGHT_SUFFIX)
                    )
            arr = np.concatenate(chunks)
            warr = np.concatenate(weight_chunks) if key_cuts["weighted"] else None
            if warr is not None and len(warr) != len(arr):
                raise ValueError(
                    f"{shard} {fs_im_key}: {len(warr)} MC weights for {len(arr)} masses, "
                    "but the scan found them aligned"
                )

            keep = _z_peak_mask(arr, fs_im_key, z_peak_cutoff, logger)
            if max_mass_cutoff > 0:
                keep &= arr <= max_mass_cutoff
            if key_cuts["peak_mass"] is not None:
                keep &= arr >= key_cuts["peak_mass"]
            arr = arr[keep]
            if warr is not None:
                warr = warr[keep]
            if len(arr) == 0:
                continue

            if key_cuts["split_mass"] is None:
                main_mask = np.ones(len(arr), dtype=bool)
            else:
                main_mask = arr < key_cuts["split_mass"]
            if main_mask.any():
                writer.append_array(f"{fs_im_key}_main", arr[main_mask])
                written += 1
                if warr is not None:
                    writer.append_array(f"{fs_im_key}_main{MC_WEIGHT_SUFFIX}", warr[main_mask])
            if not main_mask.all():
                writer.append_array(f"{fs_im_key}_outliers", arr[~main_mask])
                written += 1
                if warr is not None:
                    writer.append_array(f"{fs_im_key}_outliers{MC_WEIGHT_SUFFIX}", warr[~main_mask])

            if n_done % 1000 == 0:
                writer.commit()
                logger.info(f"Post-processing progress: {n_done}/{len(fs_im_groups)} keys committed")
        writer.commit()
    finally:
        writer.close()

    logger.info(f"Post-processing complete. Created {written} processed array chunks in {shard_name}.")
    return [shard_name]


def _iter_aligned_chunks(
    mass_chunks: Iterable[np.ndarray], weight_chunks: Iterable[np.ndarray]
) -> Iterator[Tuple[np.ndarray, np.ndarray]]:
    """Pair two chunk streams of equal total length into equal-length pieces."""
    weight_iter = iter(weight_chunks)
    pending = np.zeros(0)
    for masses in mass_chunks:
        while len(pending) < len(masses):
            nxt = next(weight_iter, None)
            if nxt is None:
                raise ValueError("fewer MC weights than masses in a signature")
            pending = np.concatenate([pending, nxt])
        yield masses, pending[:len(masses)]
        pending = pending[len(masses):]
    if len(pending) or next(weight_iter, None) is not None:
        raise ValueError("more MC weights than masses in a signature")


def _scan_key_cuts(
    fs_im_key: str,
    sources: List[Tuple[str, str]],
    entries_by_path: Dict[str, Dict[str, int]],
    values: Dict,
    logger: logging.Logger,
) -> Optional[Dict]:
    """
    Peak and split mass of one FS_IM key over all shards, streamed.

    Reproduces _find_rightmost_highest_peak and _main_array_mask on the
    concatenated key: the edges come from _aligned_bin_edges on the global
    min/max, and histograms of the chunks on the same edges add up to the
    histogram of the whole array. Returns None when the single job would
    write nothing for this key.
    """
    bin_width = values["peak_detection_bin_width_gev"]
    z_peak_cutoff = values["z_peak_cutoff"]
    max_mass_cutoff = values["max_mass_cutoff"]

    n_masses = sum(entries_by_path[path].get(sig, 0) for path, sig in sources)
    n_weights = sum(entries_by_path[path].get(sig + MC_WEIGHT_SUFFIX, 0) for path, sig in sources)
    if n_masses == 0:
        return None
    weighted = n_weights > 0 and n_weights == n_masses
    if n_weights and not weighted:
        logger.warning(
            f"{fs_im_key}: {n_weights} MC weights for {n_masses} masses; "
            "alignment lost, writing it unweighted"
        )

    def cut_chunks(with_weights: bool):
        """The key's chunks after the Z-peak and max-mass cuts, one row at a time."""
        for path, sig in sources:
            masses = iter_arrays_for_signature_readonly(path, sig)
            if with_weights:
                pairs = _iter_aligned_chunks(
                    masses, iter_arrays_for_signature_readonly(path, sig + MC_WEIGHT_SUFFIX)
                )
            else:
                pairs = ((arr, None) for arr in masses)
            for arr, warr in pairs:
                keep = _z_peak_mask(arr, fs_im_key, z_peak_cutoff, logger)
                if max_mass_cutoff > 0:
                    keep &= arr <= max_mass_cutoff
                if keep.any():
                    yield arr[keep], (warr[keep] if warr is not None else None)

    # Pass 1: global min/max fix the bin edges.
    lowest_mass, highest_mass = np.inf, -np.inf
    for arr, _ in cut_chunks(False):
        lowest_mass = min(lowest_mass, arr.min())
        highest_mass = max(highest_mass, arr.max())
    if lowest_mass > highest_mass:
        return None
    edges = _aligned_bin_edges(np.array([lowest_mass, highest_mass]), bin_width)
    n_bins = len(edges) - 1

    # Pass 2: counts (and weighted counts) per bin, plus the smallest mass at
    # or above each edge, which gives the minimum of the post-peak array.
    counts = np.zeros(n_bins, dtype=np.int64)
    weighted_counts = np.zeros(n_bins) if weighted else None
    bin_minimum = np.full(len(edges), np.inf)
    for arr, warr in cut_chunks(weighted):
        if n_bins > 0:
            counts += np.histogram(arr, bins=edges)[0]
            if weighted:
                weighted_counts += np.histogram(arr, bins=edges, weights=warr)[0]
        idx = np.searchsorted(edges, arr, side="right") - 1
        inside = idx >= 0
        np.minimum.at(bin_minimum, idx[inside], arr[inside])

    peak_counts = weighted_counts if weighted else counts
    peak_idx = None
    if n_bins > 0:
        peak_idx = int(np.flatnonzero(peak_counts == np.max(peak_counts))[-1])
    peak_mass = float(edges[peak_idx]) if peak_idx is not None else None

    # The split works on the masses >= peak_mass, binned from their own minimum.
    post_minimum = lowest_mass if peak_idx is None else bin_minimum[peak_idx:].min()
    if not np.isfinite(post_minimum):
        return None
    split_edges = _aligned_bin_edges(np.array([post_minimum, highest_mass]), bin_width)
    start = int(np.searchsorted(edges, split_edges[0]))
    if np.array_equal(edges[start:], split_edges):
        # Same edges as pass 2 from bin `start` on: reuse its counts.
        split_counts = counts[start:].copy()
        if peak_idx is not None and start < peak_idx:
            split_counts[:peak_idx - start] = 0
    else:
        # Pass 3 (only when the two grids do not line up exactly).
        split_counts = np.zeros(len(split_edges) - 1, dtype=np.int64)
        if len(split_counts):
            for arr, _ in cut_chunks(False):
                if peak_mass is not None:
                    arr = arr[arr >= peak_mass]
                split_counts += np.histogram(arr, bins=split_edges)[0]

    split_mass = None
    empty = np.flatnonzero(split_counts == 0)
    # Same rule as _main_array_mask: no split when bin 0 or 1 is the first empty one.
    if len(empty) and empty[0] > 1:
        split_mass = float(split_edges[empty[0]])
    return {"peak_mass": peak_mass, "split_mass": split_mass, "weighted": weighted}


def _process_single_array(
    filename: str, input_dir: str, output_dir: str,
    peak_detection_bin_width_gev: float, logger: logging.Logger,
    z_peak_cutoff: float,
    max_mass_cutoff: float
) -> List[str]:
    file_path = os.path.join(input_dir, filename)
    im_array = np.load(file_path)

    if len(im_array) == 0:
        logger.warning(f"Array {filename} is empty, skipping")
        return []

    base_name = filename.replace(".npy", "")

    # Remove the Z resonance before peak detection
    im_array = _apply_z_peak_cut(im_array, base_name, z_peak_cutoff, logger)
    im_array = im_array[im_array <= max_mass_cutoff] if max_mass_cutoff > 0 else im_array
    if len(im_array) == 0:
        logger.warning(f"Array {filename} is empty after the Z-peak cut, skipping")
        return []

    bin_width = peak_detection_bin_width_gev
    peak_mass = _find_rightmost_highest_peak(im_array, bin_width, logger)

    if peak_mass is None:
        logger.warning(f"Could not find peak in {filename}, keeping all data")
        filtered_array = im_array
    else:
        filtered_array = im_array[im_array >= peak_mass]
        logger.debug(
            f"{filename}: Removed {len(im_array) - len(filtered_array)} "
            f"values before peak at {peak_mass:.2f} GeV"
        )

    if len(filtered_array) == 0:
        logger.warning(f"Array {filename} is empty after filtering, skipping")
        return []

    main_array, outliers_array = _split_by_first_empty_bin(filtered_array, bin_width, logger)

    output_files = []

    if len(main_array) > 0:
        main_filename = f"{base_name}_main.npy"
        np.save(os.path.join(output_dir, main_filename), main_array)
        output_files.append(main_filename)
        logger.debug(f"Saved main array: {main_filename} ({len(main_array)} values)")

    if len(outliers_array) > 0:
        outliers_filename = f"{base_name}_outliers.npy"
        np.save(os.path.join(output_dir, outliers_filename), outliers_array)
        output_files.append(outliers_filename)
        logger.debug(f"Saved outliers array: {outliers_filename} ({len(outliers_array)} values)")

    return output_files


def _aligned_bin_edges(im_array: np.ndarray, bin_width: float) -> np.ndarray:
    """Bin edges on the global grid (multiples of bin_width from 0) covering im_array.

    Both peak detection and the outlier split use this grid so their cut
    boundaries coincide with the fixed-range histogram bin edges.
    """
    min_mass = np.floor(np.min(im_array) / bin_width) * bin_width
    max_mass = np.ceil(np.max(im_array) / bin_width) * bin_width
    return np.arange(min_mass, max_mass + bin_width, bin_width)


def _find_rightmost_highest_peak(
    im_array: np.ndarray, bin_width: float, logger: logging.Logger,
    weights: Optional[np.ndarray] = None,
) -> Optional[float]:
    if len(im_array) == 0:
        return None

    bin_edges = _aligned_bin_edges(im_array, bin_width)
    counts, _ = np.histogram(im_array, bins=bin_edges, weights=weights)
    if len(counts) == 0:
        return None

    max_count = np.max(counts)
    peak_bin_idx = None
    for i in range(len(counts) - 1, -1, -1):
        if counts[i] == max_count:
            peak_bin_idx = i
            break

    if peak_bin_idx is None:
        return None

    peak_mass = bin_edges[peak_bin_idx]
    logger.debug(f"Found peak at bin {peak_bin_idx} with count {max_count}, mass = {peak_mass:.2f} GeV")
    return peak_mass


def _main_array_mask(
    im_array: np.ndarray, bin_width: float, logger: logging.Logger
) -> np.ndarray:
    """
    Mask selecting the main array: everything below the first empty bin.

    Exposed as a mask (rather than the two split arrays) so the SAME split can
    be applied to a parallel per-event weight array.
    """
    if len(im_array) == 0:
        return np.zeros(0, dtype=bool)

    bin_edges = _aligned_bin_edges(im_array, bin_width)
    counts, _ = np.histogram(im_array, bins=bin_edges)
    if len(counts) == 0:
        return np.ones(len(im_array), dtype=bool)

    first_empty_bin_idx = None
    for i in range(len(counts)):
        if counts[i] == 0:
            first_empty_bin_idx = i
            break

    if first_empty_bin_idx is None or first_empty_bin_idx <= 1:
        logger.debug("No empty bin found or at position 1, keeping all data in main array")
        return np.ones(len(im_array), dtype=bool)

    split_mass = bin_edges[first_empty_bin_idx]
    main_mask = im_array < split_mass

    logger.debug(
        f"Split at bin {first_empty_bin_idx} (mass = {split_mass:.2f} GeV): "
        f"main={int(np.count_nonzero(main_mask))}, outliers={int(np.count_nonzero(~main_mask))}"
    )
    return main_mask


def _split_by_first_empty_bin(
    im_array: np.ndarray, bin_width: float, logger: logging.Logger
) -> Tuple[np.ndarray, np.ndarray]:
    main_mask = _main_array_mask(im_array, bin_width, logger)
    return im_array[main_mask], im_array[~main_mask]


def _get_batch_files(files: List[str], batch_index: int, total_batches: int) -> List[str]:
    batch_index = int(batch_index)
    total_batches = int(total_batches)
    total_files = len(files)
    files_per_batch = total_files // total_batches
    start_idx = (batch_index - 1) * files_per_batch

    if batch_index == total_batches:
        end_idx = total_files
    else:
        end_idx = start_idx + files_per_batch
    return files[start_idx:end_idx]


def _init_logging() -> logging.Logger:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)]
    )
    return logging.getLogger(__name__)
