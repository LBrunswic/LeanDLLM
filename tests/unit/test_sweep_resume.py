"""`tools/sweep.py --resume` must re-run an arm that was killed, not skip it.

2026-08-31: another tenant took both 5080 cards mid-batch and three `s30_telebag_*` arms came
back `train_rc = -9`. The sweep already refuses to SCORE a non-zero-rc arm (`if rc == 0:`), so a
killed arm can never enter a ranking. What it did not do was refuse to treat one as *done* on
resume — which would have left seed 2 permanently one-armed while the artifact looked complete.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "scmd_sweep", Path(__file__).resolve().parents[2] / "tools" / "sweep.py"
)
assert _SPEC and _SPEC.loader
sweep = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(sweep)


def _arm(name: str, rc: int, scored: bool = True) -> dict:
    row = {"arm": name, "run_id": f"sweep-{name}", "train_rc": rc, "train_s": 4963.3}
    if scored:
        row["heldout"] = {"union": 0.31151}
    return row


def test_a_clean_arm_counts_as_done() -> None:
    done, redo = sweep.resumable([_arm("ctl", 0)])
    assert set(done) == {"ctl"}
    assert redo == []


def test_a_killed_arm_is_re_run_not_skipped() -> None:
    """The real seed-2 shape: control finished, tele-bag took SIGKILL."""
    done, redo = sweep.resumable([_arm("s30s2-ctl", 0), _arm("s30s2-tele-bag", -9, scored=False)])
    assert set(done) == {"s30s2-ctl"}
    assert redo == ["s30s2-tele-bag"]


def test_a_killed_arm_is_re_run_even_if_it_somehow_scored() -> None:
    """rc is the criterion, not whether a checkpoint happened to be scorable.

    A kill late in training leaves a checkpoint that scores fine — and would be a measurement of
    a differently-trained model.
    """
    done, redo = sweep.resumable([_arm("late-kill", -9, scored=True)])
    assert done == {}
    assert redo == ["late-kill"]


@pytest.mark.parametrize("rc", [1, -9, -15, 137])
def test_every_non_zero_rc_is_re_run(rc: int) -> None:
    done, redo = sweep.resumable([_arm("a", rc)])
    assert (done, redo) == ({}, ["a"])


def test_a_row_with_no_rc_key_is_re_run() -> None:
    """An artifact written before this key existed must not be trusted as done."""
    done, redo = sweep.resumable([{"arm": "old", "heldout": {"union": 0.3}}])
    assert (done, redo) == ({}, ["old"])


def test_the_real_seed3_artifact_shape_re_runs_both_arms() -> None:
    done, redo = sweep.resumable(
        [_arm("s30s3-ctl", -9, scored=False), _arm("s30s3-tele-bag", -9, scored=False)]
    )
    assert done == {}
    assert redo == ["s30s3-ctl", "s30s3-tele-bag"]


class TestExitCode:
    """A batch whose arms were killed must not report success.

    `scmd.pm.supervisor` records a job terminal on its exit code and skips it on resume. On
    2026-08-31 three arms were SIGKILLed, `sweep.py` still exited 0, both telebag jobs were logged
    `ok`, and the relaunched supervisor stopped in 65 ms — "resuming: 2 job(s) already terminal in
    the log". The inner `--resume` fix could not be reached through that.
    """

    def test_a_clean_batch_reports_nothing(self) -> None:
        assert sweep.incomplete_arms([_arm("ctl", 0), _arm("tele-bag", 0)]) == []

    def test_a_killed_arm_is_reported(self) -> None:
        assert sweep.incomplete_arms([_arm("ctl", 0), _arm("tele-bag", -9)]) == ["tele-bag"]

    def test_order_is_preserved_for_the_message(self) -> None:
        arms = [_arm("a", -9), _arm("b", 0), _arm("c", 1)]
        assert sweep.incomplete_arms(arms) == ["a", "c"]

    def test_a_row_predating_the_key_is_not_called_a_kill(self) -> None:
        """Unknown is not failure: the caller cannot tell success from failure on an old row."""
        assert sweep.incomplete_arms([{"arm": "old"}]) == []

    def test_the_real_seed2_shape(self) -> None:
        arms = [_arm("s30s2-ctl", 0), _arm("s30s2-tele-bag", -9, scored=False)]
        assert sweep.incomplete_arms(arms) == ["s30s2-tele-bag"]
