"""`inloop-score` (scmd.eval.inloop_cli): the step selector, pure, and the subcommand's registration.
The pass itself needs a run's checkpoints and a view and ran on node1 for
doc/v6-loss-thresholds-2026-10-19.md; its artifact format is read by
tools/measure/v6_loss_thresholds.py (tested in test_v6_loss_thresholds.py). `unit` tier."""
from __future__ import annotations

import pytest

from scmd.eval import inloop_cli as I


def test_steps_for_resolves_all_a_range_and_a_list_against_what_exists():
    have = [10, 20, 30, 40]
    assert I.steps_for(have, "all") == have and I.steps_for(have, "") == have
    assert I.steps_for(have, "15-35") == [20, 30]
    assert I.steps_for(have, "40,20") == [40, 20]
    with pytest.raises(SystemExit, match="no checkpoint at step"):
        I.steps_for(have, "10,25")
    with pytest.raises(SystemExit, match="selects no checkpoint"):
        I.steps_for(have, "41-99")
    with pytest.raises(SystemExit, match="no checkpoints"):
        I.steps_for([], "all")


def test_the_subcommand_is_registered_with_the_decks_defaults():
    from scmd.eval.cli import build_parser

    ns = build_parser().parse_args(["inloop-score", "--config", "c.toml", "--run", "r", "--out", "o"])
    assert ns.func is I.cmd_inloop_score
    assert (ns.limit, ns.draws, ns.micro_batch, ns.device, ns.steps) == (250, 4, 16, "cpu", "all")
