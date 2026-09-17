"""`lr_branches.py`'s record layer: what counts as a finished branch, and what gets re-run.

Both wrong answers here are SILENT. Trusting a half-written record drops a measurement from the
grid while the readout looks complete; re-running a finished one burns a GPU-hour. The reducer's
own tests cover the statistics — these cover the bookkeeping that decides which records exist.

Imported by path, and deliberately without `torch`: everything under test is pure stdlib, so this
runs in the `unit` tier on any host.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
spec = importlib.util.spec_from_file_location("lrb_run", REPO / "tools" / "measure" / "lr_branches.py")
lrb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lrb)


def test_a_finished_branch_is_complete_and_a_missing_one_is_absent(tmp_path):
    lrb._write_json(tmp_path / "m1_r0.json", {"mult": 1.0, "replica": 0, "diverged": None})
    assert lrb.branch_state(tmp_path, 1.0, 0) == "complete"
    assert lrb.branch_state(tmp_path, 1.0, 1) == "absent"


def test_a_diverged_branch_is_its_own_state_not_complete_and_not_absent(tmp_path):
    """It must not be re-run by default (divergence is deterministic in the seed, so the re-run
    reproduces it and costs the same GPU time twice) and must not read as a clean branch either."""
    lrb._write_json(tmp_path / "m30_r0.json",
                    {"mult": 30.0, "replica": 0,
                     "diverged": {"at_attempt": 118, "reason": "6 consecutive non-finite steps"}})
    assert lrb.branch_state(tmp_path, 30.0, 0) == "diverged"


def test_a_truncated_record_counts_absent_rather_than_finished(tmp_path):
    """The failure this replaced: skip-if-present keyed on `is_file()`, so a write interrupted by a
    reboot left a fragment that every later run treated as a finished branch, forever."""
    (tmp_path / "m1_r0.json").write_text('{"mult": 1.0, "points": {"100": ', encoding="utf-8")
    assert lrb.branch_state(tmp_path, 1.0, 0) == "absent"


def test_the_writer_leaves_no_partial_file_under_its_own_name(tmp_path):
    """`_write_json` stages to a temp path and renames, so a reader never sees half a record."""
    payload = {"mult": 1.0, "points": {str(n): {"heldout_loss": 0.25} for n in (100, 300, 1000)}}
    lrb._write_json(tmp_path / "m1_r0.json", payload)
    assert json.loads((tmp_path / "m1_r0.json").read_text(encoding="utf-8")) == payload
    assert not list(tmp_path.glob("*.tmp")), "the staging file must not survive the write"


def test_the_multiplier_in_a_filename_round_trips_through_the_state_check(tmp_path):
    """`%g` formatting is the filename contract shared with the reducer's cell keys: 0.03 and 30
    must not collide, and 1.0 must write `m1`, not `m1.0`."""
    for m in (0.01, 0.03, 0.1, 1.0, 3.0, 10.0, 30.0):
        lrb._write_json(tmp_path / f"m{m:g}_r0.json", {"mult": m, "diverged": None})
    assert (tmp_path / "m1_r0.json").is_file() and (tmp_path / "m30_r0.json").is_file()
    assert all(lrb.branch_state(tmp_path, m, 0) == "complete"
               for m in (0.01, 0.03, 0.1, 1.0, 3.0, 10.0, 30.0))
