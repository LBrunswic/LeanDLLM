"""The code-tree run on REAL data (`measure` tier): `build_runner` over `configs/micro-tree.toml`, the
built sidecar and the v5e view, on the CPU.

A throwaway host (`testbox`) whose `data_root` is a temp directory holding SYMLINKS to the real view
(`shards/corpus_v5e_ml_view`) and sidecar (`scratch/tree-train/sidecar`), so the metric store, the
run directory and the checkpoints are the test's and no production record is written. The config is
the committed one with `data.k_bucket = false`: K-bucketing runs the view's whole assembly once per
row per epoch to key the stream (`V5eSource.final_k`, 324 s of a 350 s start [m] node1 2026-10-12,
cProfile), which a test does not need — the bucketed path is the v5e source's, tested there.

What is checked: the dry construction (model, objective and source are the tree ones, the model's
tables are the sidecar's TreeVocab — D25), real optimizer steps (finite loss, gold pointers scored),
and a checkpoint + resume that continues BITWISE (the tree state is drawn in the collate from
`state_rng(seed, epoch, i)`, so `[S11]`'s property is the data path's).
"""
from __future__ import annotations

import math
from pathlib import Path

import pytest

pytestmark = pytest.mark.measure

REPO = Path(__file__).resolve().parents[2]
VIEW = "corpus_v5e_ml_view"
SIDECAR = Path("scratch") / "tree-train" / "sidecar"


@pytest.fixture(scope="module")
def box(tmp_path_factory, artifact_sha):
    from scmd.common import paths as P

    real = P.load_host_config()
    for p in (real.shard_root / VIEW / "manifest.json", real.data_root / SIDECAR / "manifest.json",
              real.data_root / SIDECAR / "vocab.json"):
        artifact_sha(p)
    tmp = tmp_path_factory.mktemp("treebox")
    d = tmp / "cfg" / "hosts"
    d.mkdir(parents=True)
    data = tmp / "data"
    (d / "testbox.toml").write_text(
        '[host]\nname = "testbox"\nrole = "dev"\n'
        f'[paths]\ndata_root = "{data}"\n[lean]\nenabled = false\n'
        '[gpu]\nindex = 0\nname = "NVIDIA GeForce RTX 4090"\nvram_gb = 24\ntiers_allowed = []\n'
        f'lock_path = "{data / "locks" / "gpu0.lock"}"\n', encoding="utf-8")
    (data / "shards").mkdir(parents=True)
    (data / SIDECAR).parent.mkdir(parents=True)
    (data / "shards" / VIEW).symlink_to((real.shard_root / VIEW).resolve())
    (data / SIDECAR).symlink_to((real.data_root / SIDECAR).resolve())
    mp = pytest.MonkeyPatch()
    mp.setenv(P.ENV_CONFIG_DIR, str(tmp / "cfg"))
    mp.setenv(P.ENV_HOST, "testbox")
    yield P.load_host_config()
    mp.undo()


def _spec(**over):
    from scmd.common import config as config_mod
    from scmd.train import run as R

    cfg = config_mod.resolve(REPO / "configs" / "micro-tree.toml")
    cfg["data"]["k_bucket"] = False
    for k, v in over.items():
        table, key = k.split(".")
        cfg[table][key] = v
    return R.RunSpec.from_resolved(cfg)


def test_micro_tree_constructs_its_model_objective_and_source_from_the_sidecar(box):
    from scmd.model.tree_objective import TreeMdlmObjective
    from scmd.train import metrics as M
    from scmd.train import run as R
    from scmd.train.tree import TreeSource

    spec = _spec()
    store = M.MetricStore.for_host(box)
    try:
        runner = R.build_runner(spec, box, store=store, take_lease=False, supervise=False)
        try:
            src, model, obj = runner.source, runner.trainer.model, runner.trainer.loss_fn
            assert isinstance(src, TreeSource) and isinstance(obj, TreeMdlmObjective)
            assert obj.policy == "frontier" and obj.seed == spec.seed
            v = src.vocab
            assert (model.cfg.n_cons, model.cfg.n_slots) == (v.n_cons, v.n_slots)
            assert model.tree_cons.weight.shape[0] == v.n_cons
            assert model.tree_slot.weight.shape[0] == v.n_slots + 1
            assert runner.flops_cfg.n_cons == v.n_cons and runner.flops.out_head > 0
            assert int(model.cfg.init_seed) == spec.seed            # D22
            d = src.describe()
            assert d["tree_vocab_sha"] == src.tree.manifest["vocab_sha"]
            assert d["view_id"] == spec.view_id and d["n_examples"] == spec.n_examples
            ident = R.shard_identity(box, spec)
            assert ident["corpus_id"] != spec.view_id and ident["view_id"] == spec.view_id
            assert ident["tree_vocab_sha"] == src.tree.manifest["vocab_sha"]
        finally:
            runner.close()
    finally:
        store.close()


def test_micro_tree_steps_checkpoints_and_resumes_bitwise(box):
    import torch

    from scmd.train import metrics as M
    from scmd.train import run as R

    spec = _spec(**{"ckpt.every_steps": 2})
    store = M.MetricStore.for_host(box)
    try:
        first = R.build_runner(spec, box, store=store, take_lease=False, supervise=False)
        run_id = first.run_id
        try:
            first.fit(2)                                   # checkpoint at step 2
            first.fit(1)
            want = [p.detach().clone() for p in first.trainer.model.parameters()]
            rows = [r for r in M.read_jsonl(store.record_path(run_id)).records
                    if r["kind"] == "step"]
            assert len(rows) == 3
            assert all(math.isfinite(r["loss"]) for r in rows)
            # Not every 4-example step scores a pointer at its frontier state; three in a row
            # scoring none would be the GAP-RUNS-016 shape.
            assert any((r.get("ptr_frac_gold") or 0.0) > 0.0 for r in rows), rows
            assert all(0.0 < r["mfu"] < 1.0 for r in rows)
        finally:
            first.close()
        again = R.build_runner(spec, box, store=store, run_id=run_id, take_lease=False,
                               supervise=False)
        try:
            assert again.resume_latest() == 2
            again.fit(1)
            got = list(again.trainer.model.parameters())
            assert all(torch.equal(a, b) for a, b in zip(want, got)), \
                "a resumed tree run did not continue bitwise"
        finally:
            again.close()
    finally:
        store.close()


@pytest.mark.parametrize("arm,policy", [("scmd", "extension"), ("ar", "preorder")])
def test_the_other_arms_build_their_objective_and_take_a_real_step(box, arm, policy):
    """X-069's `extension` and X-068's TreeAr control through the same wiring: the causal model, the
    preorder canvas (`ar_arrays`, shifted by `TreeArObjective`) and a finite step."""
    from scmd.model.tree_objective import TreeArObjective, TreeMdlmObjective
    from scmd.train import metrics as M
    from scmd.train import run as R

    spec = _spec(**{"run.arm": arm, "objective.tree_policy": policy})
    store = M.MetricStore.for_host(box)
    try:
        runner = R.build_runner(spec, box, store=store, take_lease=False, supervise=False)
        try:
            obj, model = runner.trainer.loss_fn, runner.trainer.model
            assert model.cfg.causal == (arm == "ar")
            assert isinstance(obj, TreeArObjective if arm == "ar" else TreeMdlmObjective)
            assert obj.policy == policy and runner.source.ar == (arm == "ar")
            out = runner.trainer.run_step()
            assert not out.skipped and math.isfinite(out.loss)
        finally:
            runner.close()
    finally:
        store.close()


def test_a_trained_tree_checkpoint_passes_the_draw_path_s_load_and_corpus_check(box):
    """The adversarial review's blocking finding, on a REAL checkpoint: a tree run records
    `corpus_id = tree_corpus_id(view_id, sidecar)` (not the `view_id`), and `v5e-draw`'s check
    compared it to the bare `view_id`, refusing every tree checkpoint. This trains micro-tree two
    steps, checkpoints, and takes the draw CLI's own path — `_source`, `TreeShard` on the view (as
    `--sampler tree` builds it), `_checkpoint(tree_vocab=)`, `check_checkpoint_view` — on it.

    OWNERSHIP: the `--sampler tree` branch of `cmd_v5e_draw` is `tt2/sampler`'s. Its merge must call
    `check_checkpoint_view(args, ck, vman)` (which reads `args.tree_sidecar`) in place of the inline
    `!= vman["view_id"]` comparison; `test_train_tree.py` fails on the inline form."""
    from argparse import Namespace

    import torch

    from scmd.data.tree.shard import TreeShard
    from scmd.eval import v5e_cli as C
    from scmd.train import metrics as M
    from scmd.train import run as R
    from scmd.train.tree import tree_corpus_id

    spec = _spec(**{"ckpt.every_steps": 2})
    store = M.MetricStore.for_host(box)
    try:
        runner = R.build_runner(spec, box, store=store, take_lease=False, supervise=False)
        run_id = runner.run_id
        try:
            runner.fit(2)
        finally:
            runner.close()
    finally:
        store.close()
    side = box.data_root / SIDECAR
    args = Namespace(host="", config=str(REPO / "configs" / "micro-tree.toml"),
                     set=["data.k_bucket=false"], run=run_id, step=0, tree_sidecar=str(side))
    cfg, dspec, src = C._source(args)
    vman = src.shard.manifest["view"]
    shard = TreeShard(args.tree_sidecar, view=src.shard)
    model, ema, meta, ck = C._checkpoint(cfg, args, dspec, "cpu", tree_vocab=shard.vocab)
    assert ck["step"] == 2
    assert ck["corpus_id"] == R.shard_identity(box, spec)["corpus_id"] \
        == tree_corpus_id(vman["view_id"], side) != vman["view_id"]
    C.check_checkpoint_view(args, ck, vman)                           # refused before the fix
    with pytest.raises(SystemExit, match="draw it with its sidecar"):
        C.check_checkpoint_view(Namespace(run=run_id), ck, vman)      # a flat job on a tree ckpt
    assert model.cfg.tree and (model.cfg.n_cons, model.cfg.n_slots) == (shard.vocab.n_cons,
                                                                       shard.vocab.n_slots)
    with ema.average_parameters(model):
        assert all(torch.isfinite(p).all() for p in model.parameters())
