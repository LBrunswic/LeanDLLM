"""The in-loop held-out eval — the branch `Runner.fit` never had.

`eval_metric` has had ZERO rows across every run this project has ever made. `MetricStore.log_eval`
was written, tested, and never called from production; `Runner.fit` was a bare
`while step < target`. So every loss figure in this repo is TRAINING loss on a corpus seen ~100
times, and "was the terminal checkpoint past its optimum" has been unanswerable after the fact —
by which time `ckpt.retain` has pruned the checkpoints that would answer it (GAP-RUNS-012,
GAP-RUNS-024).

Most of what these tests protect is not the number. It is the three things the eval must NOT
disturb: the config hash (adding a key to `base.toml` is what caused GAP-RUNS-020), the training
source's epoch view, and the model's train/eval mode.
"""

from __future__ import annotations

import pathlib

import pytest

from scmd.common.config import hash_of, resolve
from scmd.train.evalspec import EVAL_KEYS, EvalSpec, InLoopEvalError
from scmd.train.run import RunError, RunSpec, _build_evaluator  # noqa: PLC2701

CONFIGS = pathlib.Path("configs")


# ══ the schedule ═════════════════════════════════════════════════════════════════════════════════
def test_the_default_is_off_so_this_lands_inert():
    """Every config in the tree omits `[eval]`, so every run behaves exactly as before."""
    assert EvalSpec.from_mapping(None) == EvalSpec()
    assert EvalSpec().enabled is False


def test_an_enabled_eval_with_no_cadence_is_refused():
    """A cadence of 0 is a branch that never fires — which is precisely the state this table was
    added to end, so it must not be reachable by writing `enabled = true` and nothing else."""
    with pytest.raises(InLoopEvalError, match="never fires"):
        EvalSpec.from_mapping({"enabled": True})


def test_a_typod_key_is_refused_rather_than_ignored():
    """`apply_overrides` catches a typo'd `--set`; a key misspelled in the TOML itself has no
    override to catch and would silently do nothing for the whole run."""
    with pytest.raises(InLoopEvalError, match="unknown key"):
        EvalSpec.from_mapping({"enabled": True, "every_steps": 10, "evry_steps": 5})


def test_the_cadence_includes_step_zero_so_the_curve_has_an_origin():
    """And so that a broken eval is broken at step 0 rather than at hour seven."""
    es = EvalSpec.from_mapping({"enabled": True, "every_steps": 50})
    assert es.due(0) and es.due(50) and es.due(100)
    assert not es.due(1) and not es.due(49)
    assert not EvalSpec.from_mapping(
        {"enabled": True, "every_steps": 50, "at_step_zero": False}).due(0)


def test_a_disabled_spec_is_never_due():
    es = EvalSpec()
    assert not any(es.due(s) for s in (0, 1, 50, 1000))


# ══ the thing that must not move: the config hash ════════════════════════════════════════════════
@pytest.mark.parametrize("name", ["base", "pilot40m", "ar40m", "main150m", "micro", "smoke"])
def test_no_committed_config_declares_eval_so_no_config_hash_moves(name: str):
    """THE REGRESSION THIS FILE EXISTS FOR. `config_hash` is sha256 of the RESOLVED config, and
    `pilot40m`/`ar40m`'s hashes are the finished R4 arms' provenance — in `IMMUTABLE_PROVENANCE`,
    in `tests/fixtures/r4_prereg.json`, and the thing `--resume` checks. Adding `run.require_cuda`
    to `base.toml` moved every one of them and is why
    `test_the_finished_arms_hash_exactly_as_their_pre_registration_records` is an xfail today
    (GAP-RUNS-020). `[eval]` is an OPTIONAL TABLE for exactly that reason: absent from the resolved
    config, absent from the hash."""
    path = CONFIGS / f"{name}.toml"
    if not path.is_file():
        pytest.skip(f"{path} not in this checkout")
    cfg = resolve(path)
    assert "eval" not in cfg, (
        f"configs/{name}.toml declares [eval]; that moves its config_hash and breaks --resume "
        "on every checkpoint written before it")
    if name != "base":
        spec = RunSpec.from_resolved(cfg)
        assert spec.config_hash() == hash_of(cfg)
        assert spec.eval_spec == EvalSpec()


def test_an_unknown_table_is_still_refused():
    """The loosening is one-directional: optional tables are admitted by name, not by category."""
    cfg = dict(resolve(CONFIGS / "micro.toml"))
    cfg["evaluation"] = {"enabled": True}
    with pytest.raises(RunError, match="top-level key"):
        RunSpec.from_resolved(cfg)


def test_a_declared_eval_table_is_parsed_and_an_unknown_key_in_it_is_refused():
    cfg = dict(resolve(CONFIGS / "micro.toml"))
    cfg["eval"] = {"enabled": True, "every_steps": 25, "limit": 128}
    spec = RunSpec.from_resolved(cfg)
    assert spec.eval_spec.enabled and spec.eval_spec.every_steps == 25
    cfg["eval"] = {"enabled": True, "every_steps": 25, "limmit": 128}
    with pytest.raises((RunError, InLoopEvalError), match="limmit"):
        RunSpec.from_resolved(cfg)


def test_the_eval_keys_the_schema_admits_are_the_ones_the_spec_reads():
    """One spelling, checked — the WR-21 rule applied to a new table."""
    from scmd.train.run import _OPTIONAL_TABLES  # noqa: PLC2701

    assert _OPTIONAL_TABLES["eval"] == EVAL_KEYS
    assert set(EVAL_KEYS) == {f.name for f in EvalSpec.__dataclass_fields__.values()}
    assert {"splits", "stratified", "limit_per_split"} <= set(EVAL_KEYS)


# ══ corpus v6 (WP-C): the three new keys, each validated at parse time ═══════════════════════════
def test_the_v6_eval_keys_default_to_the_pre_v6_behaviour_and_parse_both_spellings():
    es = EvalSpec.from_mapping({"enabled": True, "every_steps": 10})
    assert es.splits == () and es.stratified is False and es.limit_per_split == ()
    es = EvalSpec.from_mapping({"enabled": True, "every_steps": 10, "splits": ["init", "std"],
                               "stratified": True, "limit_per_split": {"init": 4, "std": 2}})
    assert es.splits == ("init", "std") and es.stratified
    assert es.limit_per_split == (("init", 4), ("std", 2)) and dict(es.limit_per_split) == {"init": 4, "std": 2}
    assert EvalSpec.from_mapping({"splits": "init, std"}).splits == ("init", "std")
    assert hash(es)                                        # frozen and hashable, like the rest


@pytest.mark.parametrize("raw, match", [
    ({"splits": ["init", "stdd"]}, "stdd"),
    ({"splits": ["init", "init"]}, "repeated"),
    ({"limit_per_split": {"stdd": 3}}, "split names"),
    ({"limit_per_split": {"init": 0}}, "quota > 0"),
    ({"limit_per_split": [["init", 3]]}, "must be a table"),
    ({"splits": ["init"], "limit_per_split": {"std": 3}}, "does not hold out"),
    ({"enabled": True, "every_steps": 10, "limit": 0, "stratified": True}, "needs a `limit`"),
])
def test_a_v6_eval_key_that_cannot_hold_out_what_it_names_is_refused(raw, match):
    with pytest.raises(InLoopEvalError, match=match):
        EvalSpec.from_mapping(raw)


def test_a_v6_eval_table_resolves_through_run_spec_and_still_moves_no_committed_hash():
    cfg = dict(resolve(CONFIGS / "micro.toml"))
    cfg["eval"] = {"enabled": True, "every_steps": 25, "limit": 64, "stratified": True,
                   "splits": ["mathlib", "p2m"], "limit_per_split": {"p2m": 8}}
    spec = RunSpec.from_resolved(cfg)
    assert spec.eval_spec.splits == ("mathlib", "p2m") and spec.eval_spec.limit_per_split == (("p2m", 8),)


# ══ the builder's refusals ═══════════════════════════════════════════════════════════════════════
def test_a_disabled_eval_builds_nothing():
    cfg = resolve(CONFIGS / "micro.toml")
    spec = RunSpec.from_resolved(cfg)
    assert _build_evaluator(spec, None, None, "cpu") is None


def test_an_enabled_eval_on_a_synthetic_source_is_refused_rather_than_skipped():
    """REFUSING RATHER THAN SHRUGGING. The held-out population is the complement of a real shard's
    three-way train intersection; a synthetic source has no `splits.json` and no complement. A
    config that asks for a curve and silently does not get one is the `eval_metric`-is-empty
    failure with one extra step — and `SyntheticSource` is exactly how the S16 pre-flight's dtype
    bug hid for a whole module."""
    cfg = dict(resolve(CONFIGS / "micro.toml"))
    cfg["eval"] = {"enabled": True, "every_steps": 10}
    cfg["data"] = {**cfg["data"], "source": "synthetic"}
    spec = RunSpec.from_resolved(cfg)
    with pytest.raises(RunError, match="synthetic source has no splits"):
        _build_evaluator(spec, None, None, "cpu")


# ══ the real seam ════════════════════════════════════════════════════════════════════════════════
@pytest.mark.measure
def test_the_eval_scores_the_real_shard_and_disturbs_neither_the_source_nor_the_model():
    """WHERE A SYNTHETIC TEST WOULD LIE. `test_train_run.py` is entirely `SyntheticSource`, which
    builds torch tensors directly and hands the loop `int64`; the real `collate` stores `int32` and
    `F.cross_entropy` has no integer kernel below 64 bits — so an entire module's data contract was
    green against a dtype the corpus never produces, and it surfaced at step 1 of a 7.6-hour run.
    The rule that came out of it: where a module has a synthetic and a real source, ONE test must
    cross the seam with the real one. This is that test for the eval branch.

    It also asserts the two restorations, which are the ways this diagnostic could corrupt the run
    it is diagnosing: a source left on the eval epoch trains the wrong distractor draw, and a model
    left in `eval()` trains with dropout off."""
    from scmd.common.paths import load_host_config
    from scmd.model.scmd import build as build_model
    from scmd.train.run import ShardSource

    cfg = load_host_config()
    raw = dict(resolve(CONFIGS / "micro.toml"))
    raw["run"] = {**raw["run"], "device": "cpu", "require_cuda": False}
    raw["eval"] = {"enabled": True, "every_steps": 10, "limit": 64, "draws": 1, "micro_batch": 16}
    spec = RunSpec.from_resolved(raw)
    if not (cfg.shard_root / spec.shard / "manifest.json").is_file():
        pytest.fail(f"the `measure` tier was selected but {cfg.shard_root / spec.shard} is absent — "
                    "a selected tier whose dependency is missing is a session error, not a skip")

    src = ShardSource.from_host(cfg, spec, device="cpu")
    src.set_epoch(3)                       # a NON-zero epoch, so a failure to restore is visible
    ds_before, device_before = src.ds, src.device

    ev = _build_evaluator(spec, cfg, src, "cpu")
    assert src.ds is ds_before, "the eval left the training source on the design's epoch"
    assert src.device == device_before, "the eval left the training source pointed at the CPU"

    model = build_model(spec.model_tier)
    model.train()
    scored = ev.score(model, step=0, ema=None)
    assert model.training, "the eval left the model in eval() — it would train with dropout off"

    pops = scored["populations"]
    assert pops["union"]["n_rows"] == 64
    from scmd.common.schemas import SPLITS

    for s in SPLITS:
        assert 0 < pops[s]["n_rows"] <= 64
    # An untrained model sits near ln(vocab) = 9.704; anything far from it means the objective is
    # being fed something other than what it trains on.
    assert 5.0 < pops["union"]["loss"] < 11.0, pops["union"]["loss"]

    # COMMON RANDOM NUMBERS, MADE STRUCTURAL. The corruptions are drawn once at construction, so
    # two scorings of one model are the identical arithmetic — which is what makes a DIFFERENCE
    # between two checkpoints a difference between models rather than between two draws.
    again = ev.score(model, step=1, ema=None)
    assert again["populations"]["union"]["loss"] == pops["union"]["loss"]
    assert again["design_sha"] == scored["design_sha"]

    names = [n for n, _, _ in ev.rows(scored)]
    assert names[:4] == ["heldout_loss", "heldout_loss/file", "heldout_loss/temporal",
                         "heldout_loss/novel_premises"]
    # P17's class split rides after the headline, on the SAME scored positions: content and tail
    # recombine to the union loss by their weights, and the eos class is empty on a corpus with none.
    from scmd.eval.inloop import CLASS_METRICS, PTR_T1_METRICS

    got = dict((n, v) for n, v, _ in ev.rows(scored))
    for k in ("heldout_content_loss", "heldout_tail_loss", "heldout_ptr_loss", *PTR_T1_METRICS):
        assert k in got, k
    assert "heldout_eos_loss" not in got
    assert {n.split("/")[0] for n in names[4:]} <= set(CLASS_METRICS) | set(PTR_T1_METRICS)
    assert got["heldout_tail_loss"] < pops["union"]["loss"] < got["heldout_content_loss"]
    for k in PTR_T1_METRICS:
        assert 0.0 <= got[k] <= 1.0
