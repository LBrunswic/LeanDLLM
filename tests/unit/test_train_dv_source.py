"""A6's training source and run wiring (`scmd.train.dv_source`, WP-E3) over a hand-built v6 view
carrying A6's `[dv]` table — the v6 stand-in of `test_train_v5e.build_view` with the spec's `[dv]`
added, numbered by the REAL producer (`allocate.DvSerializer.example`, the `scmd-dv-example/1`
contract). Asserted:

  * the run contract both ways: a DV tier reads a DV view only, a non-DV tier never reads one;
    `|D|` is the view's pin AND the measurement record's; the tokenizer must be a dynamic-locals card;
  * every served example meets the contract; the source is pure in `(seed, epoch, row)`; a refused
    load is SKIPPED and COUNTED, and an all-refused micro-batch is an empty micro-batch;
  * a real `build_runner` trains the tiny DV tier on the view (R9's DV solve on real examples, the
    in-loop held-out eval on DV batches, K-bucketing on the entry count) and the loss falls;
  * resume is bitwise across a NEW PROCESS (`[S11]`, the `_LOOP_SCRIPT` pattern).

`unit` tier except the two runner tests (`cpu_int`).
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

import test_train_v5e as TV  # noqa: E402

from scmd.common.schemas import V6_SLICES  # noqa: E402
from scmd.data.view.allocate import DvTokens  # noqa: E402
from scmd.data.view.dv_example import DvExample  # noqa: E402
from scmd.model.objective import DV_EMPTY  # noqa: E402
from scmd.model.scmd import TIERS, ScmdConfig  # noqa: E402
from scmd.train import dv_source as DS  # noqa: E402
from scmd.train import v5e as V  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
SHARD = "dv_test"
T_DV = ScmdConfig(vocab_size=64, d=16, h=2, n_enc=1, n_dec=2, lt=16, ly=32, lp=8, k_max=32,
                  dv=True, dynamic_size=2048, dv_bind_layer=1)
NO_LOCALS = DvTokens(local_kind={})
V6_SPLIT = ",".join(V6_SLICES)


def add_dv_table(root: Path, *, capacity: int = 2048, **kw) -> Path:
    """Give a built view's spec A6's `[dv]` table (R7 / R13 / R14), as `v6a-ml-cst2k-dv-encode.toml`
    carries it. The manifest's own sha256 is not recorded anywhere, so the view still verifies."""
    p = root / "manifest.json"
    m = json.loads(p.read_text(encoding="utf-8"))
    m["view"]["spec"]["dv"] = {"capacity": capacity, "stubs": True, "couple_decl_uses": True, **kw}
    p.write_text(json.dumps(m), encoding="utf-8")
    return root


@pytest.fixture(autouse=True)
def _dv(monkeypatch):
    """The test tier, and A6's tokenizer stood in: the fixture view has no locals, so the allocator's
    tokens are empty, and its (default cst2k) artifact is read as a dynamic-locals card."""
    monkeypatch.setitem(TIERS, "t_dv", T_DV)
    monkeypatch.setitem(TIERS, "t_v5e", TV.T_NONE)
    monkeypatch.setattr(DS, "artifact_is_dynamic", lambda art: True)
    import scmd.data.view.allocate as A
    monkeypatch.setattr(A, "tokens_for", lambda shard, artifact: NO_LOCALS)
    torch.set_num_threads(1)


@pytest.fixture
def dvview(tmp_path):
    root = add_dv_table(TV.build_view(tmp_path / "v", v6_slices=True))
    return tmp_path, root


class _Spec(TV._Spec):
    def __init__(self, **kw):
        super().__init__(**{"model_tier": "t_dv", "split": V6_SPLIT, "k_bucket": False,
                            "len_bucket": False, **kw})


def _src(tmp, **kw) -> DS.DvSource:
    return DS.DvSource.from_host(TV._Host(tmp), _Spec(**kw), tokens=NO_LOCALS)


# ── the run contract ─────────────────────────────────────────────────────────────────────────────

def test_the_dv_contract_holds_on_a_dv_view_and_refuses_each_mismatch(dvview):
    tmp, root = dvview
    man = V.read_manifest(root)
    info, problems = DS.dv_contract(man, T_DV, tokenizer_key="cst2k", tier_label="t_dv")
    assert problems == [] and info["view_dv_capacity"] == 2048 and info["dv"] is True
    assert info["capacity_record"]["dynamic_size"] == 2048, "config/views/dv_capacity.json is read"
    # |D|: the tier, the view and the measurement record are one number
    from dataclasses import replace
    _, p = DS.dv_contract(man, replace(T_DV, dynamic_size=4096), tokenizer_key="cst2k")
    assert any("dynamic_size = 4096" in x for x in p)
    _, p = DS.dv_contract(man, T_DV, tokenizer_key="cst2k", capacity_doc={"dynamic_size": 4096})
    assert any("dv_capacity.json" in x for x in p)
    # the geometry, and a tokenizer that is not A6's dynamic-locals card
    _, p = DS.dv_contract(man, replace(T_DV, ly=64), tokenizer_key="cst2k")
    assert any("ly = 64" in x for x in p)
    DS.artifact_is_dynamic = lambda art: False      # undone by monkeypatch at teardown
    _, p = DS.dv_contract(man, T_DV, tokenizer_key="cst2k")
    assert any("dynamic-locals" in x for x in p)


def test_a_dv_tier_on_a_non_dv_view_and_a_non_dv_tier_on_a_dv_view_are_both_refused(tmp_path, dvview):
    _tmp, root = dvview
    plain = TV.build_view(tmp_path / "plain", v6_slices=True)
    _, p = DS.dv_contract(V.read_manifest(plain), T_DV, tokenizer_key="cst2k")
    assert any("no [dv] table" in x for x in p)
    _, p = V.contract(V.read_manifest(root), TV.T_NONE, tokenizer_key="cst2k", tier_label="t_v5e")
    assert len(p) == 1 and "A6's dynamic-vocabulary view" in p[0]
    # and every non-DV view's v5e contract is untouched
    _, p = V.contract(V.read_manifest(plain), TV.T_NONE, tokenizer_key="cst2k", tier_label="t_v5e")
    assert p == []


def test_a_placeholder_view_id_is_refused_before_anything_is_read(dvview):
    tmp, _ = dvview
    with pytest.raises(V.V5eError, match="is not a view_id"):
        _src(tmp, view_id="placeholder:the-a6-dv-view-is-not-built-yet")


# ── the source ───────────────────────────────────────────────────────────────────────────────────

def test_every_served_example_meets_the_contract_and_the_batch_is_the_models(dvview):
    tmp, _ = dvview
    src = _src(tmp)
    assert src.is_dv and src.n_examples == 36 and src.capacity == 2048
    rows = list(src.universe[:8])
    for r in rows:
        x = src.example(r)
        assert isinstance(x, DvExample)
        x.check()
    b = src(rows)
    assert b["dv_layout"][0] == T_DV.v_out and b["proof"].shape == (8, T_DV.ly)
    assert int(b["premise"].shape[2]) <= T_DV.lp and b["target"].shape[1] <= T_DV.lt
    assert src.stats["examples"] == 8 and src.stats["refused"] == 0
    assert src.drain_shapes() == [(int(b["premise"].shape[1]), 8)]
    (ly, ex), = src.drain_canvases()
    assert ly == T_DV.ly and len(ex) == 8 and all(k > 0 for *_x, k in ex)


def test_the_source_is_pure_in_seed_epoch_and_row(dvview):
    tmp, _ = dvview
    a, b = _src(tmp), _src(tmp)
    rows = list(a.universe[:6])
    a.set_epoch(3)
    b.set_epoch(3)
    ba, bb = a(rows), b(rows)
    assert all(torch.equal(ba[k], bb[k]) for k in ba if isinstance(ba[k], torch.Tensor))
    assert ba["spans"] == bb["spans"]
    # another epoch draws another load: the distractors (entries) move
    a.set_epoch(4)
    other = [a.example(r) for r in rows]
    a.set_epoch(3)
    same = [a.example(r) for r in rows]
    assert [x.dyn for x in same] == [b.example(r).dyn for r in rows]
    assert [len(x.entries) for x in other] != [len(x.entries) for x in same] or \
        [x.entity_const for x in other] != [x.entity_const for x in same]


def test_a_refused_load_is_skipped_and_counted_and_an_all_refused_micro_batch_is_empty(dvview):
    tmp, _ = dvview
    src = _src(tmp)
    rows = list(src.universe[:6])
    ks = [src.example(r).k for r in rows]
    src.capacity = sorted(ks)[2]                   # D7: the three largest loads now refuse
    want = sum(1 for k in ks if k > src.capacity)
    b = src(rows)
    assert int(b["proof"].shape[0]) == len(rows) - want
    assert src.stats["refused"] == want == src.stats["refused:dynamic_capacity"]
    src.capacity = 1
    out = src(rows)
    assert out == {DV_EMPTY: len(rows)} and src.stats["empty_micro_batches"] == 1
    from scmd.model.objective import DvObjective
    t = DvObjective(seed=0)(None, out)
    assert (t.denom, t.n_masked, float(t.loss_sum)) == (0.0, 0, 0.0), "scored as an empty micro-batch"


def test_k_bucketing_keys_on_the_entry_count_and_len_bucketing_trims_only_training_canvases(dvview):
    tmp, _ = dvview
    src = _src(tmp, len_bucket=True)
    rows = list(src.universe[:8])
    for r in rows:
        k = src.final_k(0, r)
        assert k >= DS.K_BUCKET_MIN and k & (k - 1) == 0 and k >= len(src.example(r).entries)
    served = [src.example(r) for r in rows]
    longest = max(sum(1 for q in x.rank if q == 2) for x in served)
    train = src.collate(served)
    assert longest < int(train["proof"].shape[1]) <= T_DV.ly
    assert int(src.collate(served, sampling=True)["proof"].shape[1]) == T_DV.ly, \
        "a sampling canvas never carries the gold length"


# ── the run ──────────────────────────────────────────────────────────────────────────────────────

def _run_spec(n_examples: int, *, evals: bool = False, **data):
    from scmd.common import config as config_mod
    from scmd.train import run as R

    cfg = config_mod.resolve(REPO / "configs" / "tiny-v5e.toml")
    cfg["run"].update(model_tier="t_dv", device="cpu", epochs=3)
    cfg["data"].update({"shard": SHARD, "view_id": TV.VID, "n_examples": n_examples,
                        "split": V6_SPLIT, **data})
    cfg["optim"].update(micro_batch=4, accum_steps=2, warmup_steps=2, peak_lr=3e-3)
    cfg["ckpt"].update(every_steps=10_000)
    if evals:
        cfg["eval"] = {"enabled": True, "every_steps": 6, "limit": 10, "draws": 2, "micro_batch": 4,
                       "at_step_zero": True, "stratified": True}
    return R.RunSpec.from_resolved(cfg)


@pytest.fixture
def runbox(tmp_path, monkeypatch):
    from scmd.train import run as R

    cfg = TV._testbox(tmp_path, monkeypatch)
    add_dv_table(TV.build_view(cfg.shard_root / SHARD, v6_slices=True))
    return cfg, R


def test_the_run_level_contracts_route_a_dv_tier_to_the_dv_source(runbox):
    cfg, R = runbox
    spec = _run_spec(36)
    got = R.check_shard_vocab_contract(spec, cfg, T_DV)
    assert got["checked"] and got["dv"] and got["view_dv_capacity"] == 2048
    assert R.shard_identity(cfg, spec)["n_examples"] == 36
    assert isinstance(R.ShardSource.from_host(cfg, spec, device="cpu", v5e_ok=True), DS.DvSource)
    with pytest.raises(R.RunError, match="A6's dynamic-vocabulary view"):
        R.check_shard_vocab_contract(spec, cfg, TV.T_NONE)
    with pytest.raises(R.RunError, match="DvObjective implements"):
        R._objective_for(_with(spec, t_weight="flat"))
    obj = R._objective_for(_with(spec, eos_terminator=True, pad_weight=0.1))
    assert type(obj).__name__ == "DvObjective" and obj.eos_terminator and obj.pad_weight == 0.1


def _with(spec, **kw):
    from dataclasses import replace
    return replace(spec, **kw)


@pytest.mark.cpu_int
def test_build_runner_trains_the_tiny_dv_tier_on_a6s_view_and_the_loss_falls(runbox):
    """A real `build_runner`: the DV source K-bucketed by entry count, R9's DV solve on REAL examples
    on the record, the in-loop held-out eval scoring DV batches, and the loss falls."""
    import numpy as np

    from scmd.train import metrics as M

    cfg, R = runbox
    spec = _run_spec(36, evals=True, k_bucket=True, len_bucket=True)
    store = M.MetricStore.for_host(cfg)
    try:
        runner = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False)
        assert isinstance(runner.source, DS.DvSource)
        assert runner.trainer.stream.bucket_of.fn == runner.source.final_k   # wrapped by EpochBuckets
        assert type(runner.trainer.loss_fn).__name__ == "DvObjective"
        rec = runner.trainer.model.r9_calibration
        assert rec["dv_source_real"] == 1.0 and rec["bracketed"] == 1.0
        assert rec["mass_after"] == pytest.approx(rec["target_mass"], rel=0.05)
        assert runner.evaluator is not None and runner.evaluator.dv_empty_chunks == 0
        losses, gold = [], []
        for _ in range(spec.total_steps):
            out = runner.trainer.run_step()
            losses.append(out.loss)
            gold.append(out.ptr_frac_gold)
        assert all(math.isfinite(x) for x in losses) and min(gold) > 0.0
        k = len(losses) // 3
        assert np.mean(losses[-k:]) < np.mean(losses[:k]), losses
        scored = runner.evaluator.score(runner.trainer.model, step=runner.trainer.step)
        rows = dict((n, v) for n, v, _ in runner.evaluator.rows(scored))
        assert math.isfinite(rows["heldout_loss"]) and "heldout_content_loss" in rows
        assert {f"heldout_loss/{s}" for s in V6_SLICES} <= set(rows)
        # R21: the pooled t = 1 pointer row is split by the gold's DV block on an A6 design
        assert "heldout_ptr_top1_t1" in rows
        assert {"heldout_ptr_top1_t1_entry", "heldout_ptr_top1_t1_binder"} <= set(scored["classes"])
        assert "heldout_ptr_top1_t1_entry" in rows
    finally:
        store.close()


@pytest.mark.cpu_int
def test_the_in_loop_eval_scores_a_chunk_the_producer_refused_rows_of(runbox, monkeypatch):
    """A6's first card pre-flight (2026-11-10) died building the evaluator: a held-out row refused at
    load made a 32-row chunk collate 31, and the corruption's `t` was sized to the chunk ("t must be
    (B,) = (31,), got (32,)"). Every `t` is the SERVED batch's now; the refused rows score nothing and
    are counted (`dv_refused_rows`), beside the chunks refused whole."""
    from types import SimpleNamespace

    from scmd.train import metrics as M

    cfg, R = runbox
    spec = _run_spec(36, evals=True, k_bucket=True, len_bucket=True)
    orig = DS.DvSource.example
    refused: set[int] = set()

    def example(self, row, **kw):
        if int(row) in refused:
            return SimpleNamespace(refused=True, reasons=("test_refusal",), i=int(row))
        return orig(self, row, **kw)

    monkeypatch.setattr(DS.DvSource, "example", example)
    store = M.MetricStore.for_host(cfg)
    try:
        probe = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id="probe")
        chunks = probe.evaluator.design.chunks
        multi = [c for c in chunks if len(c.rows) > 1]
        assert multi, "the fixture's eval design has a chunk of more than one row"
        refused.update(int(r) for r in multi[0].rows[::2])        # refuse half of one chunk's rows
        assert not refused & set(int(r) for r in probe.source.universe), "held-out rows only"
        runner = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id="refused")
        ev = runner.evaluator
        assert ev.dv_refused_rows == len(refused) and ev.as_dict()["dv_refused_rows"] == len(refused)
        scored = ev.score(runner.trainer.model, step=0)
        rows = dict((n, v) for n, v, _ in ev.rows(scored))
        assert math.isfinite(rows["heldout_loss"])
    finally:
        store.close()


_RESUME_SCRIPT = '''
"""One A6 run segment through `build_runner`, so resume is tested across a process boundary."""
import argparse, random
import numpy as np
import torch
ap = argparse.ArgumentParser()
ap.add_argument("--steps", type=int, required=True)
ap.add_argument("--run-id", required=True)
ap.add_argument("--resume", action="store_true")
args = ap.parse_args()
torch.set_num_threads(1)
random.seed(0); np.random.seed(0); torch.manual_seed(0)
import test_train_dv_source as T
import scmd.data.view.allocate as A
from scmd.common.paths import load_host_config
from scmd.model.scmd import TIERS
from scmd.train import dv_source as DS
from scmd.train import metrics as M
from scmd.train import run as R
TIERS["t_dv"] = T.T_DV
DS.artifact_is_dynamic = lambda art: True
A.tokens_for = lambda shard, artifact: T.NO_LOCALS
cfg = load_host_config()
spec = T._run_spec(36, k_bucket=True, len_bucket=True)
store = M.MetricStore.for_host(cfg)
runner = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False, run_id=args.run_id)
if args.resume:
    assert runner.resume_latest() is not None
runner.fit(args.steps)
runner.checkpoint()
store.close()
'''


@pytest.mark.cpu_int
def test_dv_resume_is_bitwise_across_a_new_process(tmp_path, monkeypatch):
    """`[S11]` for A6: 12 straight steps equal 6 + checkpoint + A NEW INTERPRETER + 6, every tensor,
    the optimiser, the EMA, the RNG and the data position — the source being pure in
    `(seed, epoch, row)`, nothing else carries state (12 steps cross an epoch: 36 rows / 8 per step)."""
    from scmd.common import paths as paths_mod
    from scmd.train import ckpt as C
    from test_train_loop import _assert_bitwise

    cfg = TV._testbox(tmp_path, monkeypatch)
    add_dv_table(TV.build_view(cfg.shard_root / SHARD, v6_slices=True))
    script = tmp_path / "run_dv.py"
    script.write_text(_RESUME_SCRIPT, encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": f"{REPO}{os.pathsep}{REPO / 'tests' / 'unit'}",
           paths_mod.ENV_CONFIG_DIR: os.environ[paths_mod.ENV_CONFIG_DIR],
           paths_mod.ENV_HOST: os.environ[paths_mod.ENV_HOST]}

    def run(*a: str) -> None:
        p = subprocess.run([sys.executable, str(script), *a], cwd=str(REPO), env=env,
                           capture_output=True, text=True, timeout=1800)
        assert p.returncode == 0, f"{a}\n{p.stdout[-3000:]}\n{p.stderr[-3000:]}"

    run("--steps", "12", "--run-id", "straight")
    run("--steps", "6", "--run-id", "split")
    run("--steps", "6", "--run-id", "split", "--resume")
    a = C.stem_for(cfg.run_dir("straight") / "ckpt", 12)
    b = C.stem_for(cfg.run_dir("split") / "ckpt", 12)
    _assert_bitwise(a, b)
    assert C.load(a).meta.data_position.epoch >= 1, "the 12 steps crossed an epoch boundary"


def test_calibration_rows_are_the_first_served_rows(dvview):
    tmp, _ = dvview
    src = _src(tmp)
    got = DS.calibration_rows(src, 3)
    assert [x.i for x in got] == list(src.universe[:3])
    src.capacity = 1
    with pytest.raises(DS.DvSourceError, match="nothing to calibrate"):
        DS.calibration_rows(src, 3)


def test_the_refusal_counter_is_the_producers_reasons(dvview):
    tmp, _ = dvview
    src = _src(tmp)
    src.capacity = 1
    served, refused = src.serve(list(src.universe[:4]))
    assert served == [] and refused == Counter({"refused": 4, "refused:dynamic_capacity": 4})
