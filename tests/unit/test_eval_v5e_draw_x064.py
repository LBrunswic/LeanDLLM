"""X-064 M0: `v5e-draw --targets-file` and the schedule knobs. Default-off is what keeps every
[S43f] draw bitwise; the subset keeps population order and refuses an unknown name."""
from __future__ import annotations

import argparse
from pathlib import Path
from types import SimpleNamespace

import pytest

from scmd.eval import v5e_cli as C
from scmd.eval import v5e_population as P
from scmd.model.sample import SamplerConfig

NAMES = ["a.x", "b.y", "c.z", "d.w"]


def _src():
    return SimpleNamespace(shard=SimpleNamespace(manifest={"view": {"view_id": "V"}}))


@pytest.fixture
def fixture(monkeypatch):
    doc = {"final": True, "populations": {"test1000": {"view_id": "V", "names": NAMES,
                                                       "names_sha256": "s"}}}
    monkeypatch.setattr(P, "load_fixture", lambda p: doc)


def _args(**kw):
    base = dict(population="pop.json", dev_n=0, dev_seed=0, limit=0, targets_file="")
    base.update(kw)
    return argparse.Namespace(**base)


def test_no_targets_file_is_the_population(fixture):
    keys, info = C._keys(_args(), _src())
    assert keys == NAMES and "targets_file" not in info


def test_targets_file_keeps_population_order(fixture, tmp_path):
    f = tmp_path / "t.txt"
    f.write_text("c.z\na.x\n\n")
    keys, info = C._keys(_args(targets_file=str(f)), _src())
    assert keys == ["a.x", "c.z"] and info["targets_file_n"] == 2


def test_targets_file_refuses_unknown_names(fixture, tmp_path):
    f = tmp_path / "t.txt"
    f.write_text("a.x\nnope\n")
    with pytest.raises(SystemExit, match="not in the population"):
        C._keys(_args(targets_file=str(f)), _src())


def test_knob_defaults_are_sampler_defaults():
    """The CLI's knob defaults equal SamplerConfig's, so an unflagged job records no knob and
    builds the campaign's sampler."""
    from scmd.eval.cli import build_parser
    ns = build_parser().parse_args(["v5e-draw", "--config", "c", "--release", "r", "--out", "o"])
    for k in ("max_take_per_step", "seq_prefix_frac", "seq_prefix_order", "schedule_domain"):
        assert getattr(ns, k) == getattr(SamplerConfig, k)


# ── R22 / WP-M V10-02 option A: the l1seq step budget is the model's Ly, refused at draw ──────────
def _draw_ns(*extra):
    from scmd.eval.cli import build_parser

    repo = Path(__file__).resolve().parents[2]
    return build_parser().parse_args(["v5e-draw", "--config", str(repo / "configs" / "pilot40m-v6-none.toml"),
                                      "--release", "r", "--out", "o", "--run", "x", *extra])


L1SEQ_FLAGS = ("--syntax", "l1", "--max-take-per-step", "1", "--early-exit")


def test_an_l1seq_draw_below_the_models_ly_is_refused_before_anything_is_loaded():
    """`--syntax l1 --max-take-per-step 1` is the l1seq sampler, a SEQUENTIAL draw only when it has
    one step per position: at the default `--steps 32` on pilot_v6 (Ly 512) the loop's last step
    commits the remainder of any proof longer than 31 tokens in parallel, and the job was labelled
    `l1seq/steps=32` and drawn anyway, its mismatch found only at score time (V10-02). It is refused
    by name before the view, the checkpoint or a draw is touched (no host config is needed to see
    the refusal); the scorer's pin stays the stanza's `sampler_steps`."""
    from scmd.eval import v5e_cli as C
    from scmd.model.scmd import TIERS

    assert TIERS["pilot_v6"].ly == 512
    for steps in (None, "32", "511"):
        ns = _draw_ns(*L1SEQ_FLAGS, *(("--steps", steps) if steps else ()))
        with pytest.raises(SystemExit, match=r"l1seq .* --steps \d+ is below the model's Ly 512"):
            C.cmd_v5e_draw(ns)
    # at Ly the budget passes the check (the pure half: nothing past it is run here)
    assert C.check_l1seq_budget(_draw_ns(*L1SEQ_FLAGS, "--steps", "512")) == 512
    # not l1seq — the parallel sampler, or the grammar with no take cap — is not this rule's
    assert C.check_l1seq_budget(_draw_ns("--steps", "32")) is None
    assert C.check_l1seq_budget(_draw_ns("--syntax", "l1", "--steps", "32")) is None
    assert C.check_l1seq_budget(_draw_ns("--max-take-per-step", "1", "--steps", "32")) is None
    # the controls decode the view's gold, not the model: no budget applies
    assert C.check_l1seq_budget(_draw_ns(*L1SEQ_FLAGS, "--gold")) is None
