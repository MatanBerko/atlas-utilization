"""
B3 / B5 controlled test: what happens when one shared shard is write-locked
for longer than SQLite's default 5 s busy timeout while the 20 per-batch
post-processing jobs start.

On a fast local disk the jobs' own DELETEs never hold a lock that long (see
the stress runs), so the long lock is INJECTED here: a helper process opens
im_batch_<LOCKED>.sqlite, takes the write lock (BEGIN IMMEDIATE) and holds it
for HOLD seconds, standing in for another job's slow DELETE on a slow
shared filesystem. The pipeline itself is unmodified.

The histogram and merge stages are then run anyway, as they would be if the
failed job were ignored or if only the histogram stage were re-submitted
(PBS afterok would instead cancel the whole histogram stage).

With MODE=seq the 20 jobs start one after another (like PBS jobs that start
at different times) and the lock is taken OFFSET seconds after the first job
starts, so only the jobs running during the hold are hit.

Usage:  python lock_injection.py WORK DATASET MIN_EVENTS LOCKED HOLD TAG [MODE OFFSET]
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_pipeline_modes as rpm  # noqa: E402

HOLDER = r"""
import sqlite3, sys, time
conn = sqlite3.connect(sys.argv[1], isolation_level=None)
conn.execute("BEGIN IMMEDIATE")
print("locked", flush=True)
time.sleep(float(sys.argv[2]))
conn.execute("COMMIT")
"""


def main(work, dataset, min_events, locked, hold, tag, mode="par", offset=0.0):
    run_dir = os.path.join(work, "runs", f"{dataset}_me{min_events}_{tag}")
    # Let run() copy the shards first, then lock the copy: run() is split here
    # by launching it in a child and starting the holder as soon as the copy exists.
    target = os.path.join(run_dir, "im_arrays", f"im_batch_{locked}.sqlite")
    child = subprocess.Popen([sys.executable, rpm.__file__, work, dataset, str(min_events), mode, tag],
                             stdout=subprocess.PIPE, text=True, env={**os.environ, "PBPP_START_DELAY": "3"})
    while not os.path.exists(target):
        time.sleep(0.05)
    time.sleep(0.5 + offset)
    holder = subprocess.Popen([sys.executable, "-c", HOLDER, target, str(hold)], stdout=subprocess.PIPE, text=True)
    assert holder.stdout.readline().strip() == "locked"
    out, _ = child.communicate()
    holder.wait()
    print(out.strip().splitlines()[-1])
    return json.loads(out.strip().splitlines()[-1])


if __name__ == "__main__":
    w, ds, me, locked, hold, tag = sys.argv[1:7]
    mode = sys.argv[7] if len(sys.argv) > 7 else "par"
    offset = float(sys.argv[8]) if len(sys.argv) > 8 else 0.0
    main(w, ds, int(me), int(locked), float(hold), tag, mode, offset)
