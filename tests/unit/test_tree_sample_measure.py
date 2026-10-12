"""The `measure` tier for `scmd.model.tree_sample.TreeSampler`: the BUILT sidecar and the v5e view.

Reads `$data_root/scratch/tree-train/sidecar` (scmd-tree/1, vocab_sha f88228ea…) and
`$data_root/shards/corpus_v5e_ml_view`. CPU only.

* the stage-2 id-class ruling holds on the data: no gold TOKEN leaf is a special or `⟨self⟩`;
* `min_sizes` over the real grammar is finite at every slot, and the root is completable;
* THE GOLD ORACLE on real rows — a seeded sample of train-side rows (where D10 admits every gold by
  construction) plus rows holding an escape span — is reproduced EXACTLY under every policy,
  `illegal` and `canvas_overflow` 0;
* a RANDOMLY INITIALISED `micro_tree` (built at the sidecar's `n_cons` / `n_slots`, D25) draws, on 4
  real test1000 targets through the view's own assembler and collate, trees that are legal and
  either complete or `step_cap` — under a bidirectional policy and, as its causal twin, `preorder`.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")

pytestmark = pytest.mark.measure

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def real(artifact_sha):
    from scmd.common.paths import load_host_config
    from scmd.data.tree.build import view_tokenizer
    from scmd.data.tree.shard import TreeShard
    from scmd.data.view.shard2 import Shard2
    root = Path(load_host_config().data_root)
    side = root / "scratch" / "tree-train" / "sidecar"
    view = root / "shards" / "corpus_v5e_ml_view"
    for p in (side / "manifest.json", side / "vocab.json", view / "manifest.json", view / "splits.json"):
        artifact_sha(p)
    sh = Shard2(view)
    ts = TreeShard(side, view=sh)
    torch.set_num_threads(4)
    return ts, sh, view_tokenizer(sh)


def test_no_gold_token_leaf_is_a_special_or_self(real):
    from scmd.data.tree.types import LEAF_TOKEN
    ts, _, tok = real
    lk = np.asarray(ts.cols["leaf_kind"])
    lv = np.asarray(ts.cols["leaf_val"])
    tv = lv[lk == LEAF_TOKEN]
    assert tok.self_id == 8
    assert int(((tv < 9) | (tv >= tok.V)).sum()) == 0


def test_min_sizes_are_finite_and_the_root_completes(real):
    from scmd.model import tree_sample as TS
    ts, _, _ = real
    ms = TS.min_sizes(ts.vocab)
    assert int((ms.hole_min >= TS.INF).sum()) == 0
    root = ts.vocab.slot_keys.index("<root>#")
    assert int(ms.hole_min[root]) <= 1024
    for s, cons in enumerate(ts.vocab.allowed_cons):
        if cons:
            assert int(ms.cons_min[s, sorted(cons)].min()) >= 1


def _oracle_world(ts, sh, tok):
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import test_tree_sample as U
    from scmd.data.tree.types import TreeLayout
    splits = json.loads((Path(sh.dir) / "splits.json").read_text())["assignment_by_id"]
    train = [i for i, c in enumerate(ts.const.tolist())
             if all(v == "train" for v in splits[str(int(c))].values())]
    rng = np.random.default_rng(20261012)
    lens = np.diff(ts.off)
    pick = [int(i) for i in rng.choice(train, size=400, replace=False) if lens[i] <= 300][:40]
    # rows holding an escape (`⟨other/L⟩`: L chained token leaves) — the chained-span growth path
    other = [c for c, n in enumerate(ts.vocab.kinds) if n.startswith("⟨other/")]
    at = np.flatnonzero(np.isin(np.asarray(ts.cols["cons"]), other))
    has = set(np.searchsorted(ts.off, at, side="right").astype(int) - 1)
    esc = [i for i in train if i in has and lens[i] <= 150][:6]
    rows = pick + esc
    exs = [ts.example(i) for i in rows]
    lay = TreeLayout(vocab_size=tok.V, n_core=3, k_max=128, H=1024, n_cons=ts.vocab.n_cons)
    golds = [U.gold_tree(ex, lay, tok.self_id) for ex in exs]
    return U, rows, exs, lay, golds, esc


@pytest.mark.parametrize("policy", ["frontier-random", "sequential", "confidence-topq", "parallel",
                                    "preorder"])
def test_a_gold_oracle_reproduces_real_sidecar_rows_under_every_policy(real, policy):
    from scmd.model import tree_sample as TS
    ts, sh, tok = real
    U, rows, exs, lay, golds, esc = _oracle_world(ts, sh, tok)
    assert len(esc) >= 1 and len(rows) >= 30
    model = U.GoldOracle(golds, lay, causal=policy == "preorder")
    smp = TS.TreeSampler(ts.vocab, lay, policy=policy, self_id=tok.self_id)
    res = smp.sample(model, U.batch_of(list(range(len(rows)))), seed=20261012)
    assert res.illegal == 0 and res.canvas_overflow == 0
    for j, ex in enumerate(exs):
        assert res.trees[j]["status"] == "ok", (rows[j], res.trees[j]["status"])
        assert res.trees[j]["tree"] == golds[j], rows[j]


@pytest.mark.parametrize("policy", ["parallel", "frontier-random", "preorder"])
def test_a_random_micro_tree_draws_legal_trees_on_real_targets(real, policy):
    from scmd.data.tree.types import LEAF_CONST, LEAF_TOKEN, TreeLayout
    from scmd.data.view.assemble2 import Arm, V5eAssembler
    from scmd.model import tree_sample as TS
    from scmd.model.scmd import TIERS, build
    from scmd.train.v5e import V5eSource, view_spec
    ts, sh, tok = real
    cfg = TIERS["micro_tree"]
    vs = view_spec(sh.manifest)
    asm = V5eAssembler(sh, Arm("none", ()), vocab_size=int(cfg.vocab_size), self_id=tok.self_id,
                       H=int(cfg.index_pool), k_max=int(cfg.k_max), buckets=tuple(vs.k_buckets),
                       c_max=int(vs.c_max), draw=str(vs.draw), strict=False, cutoff=str(vs.cutoff))
    pop = json.loads((REPO / "tests" / "fixtures" / "eval_populations_v5e.json").read_text())
    idx = {int(c): i for i, c in enumerate(sh.const.tolist())}
    rows = [idx[int(c)] for c in pop["populations"]["test1000"]["const_ids"][:4]]
    src = V5eSource(sh, asm, model_cfg=cfg, seed=0)
    batch = src.device_batch(src.collate([asm.assemble(r, seed=20261004, epoch=0) for r in rows],
                                         sampling=True), "cpu")
    torch.manual_seed(0)
    model = build("micro_tree", causal=policy == "preorder", n_cons=ts.vocab.n_cons,
                  n_slots=ts.vocab.n_slots).eval()
    lay = TreeLayout(vocab_size=asm.layout.vocab_size, n_core=asm.layout.n_core,
                     k_max=asm.layout.k_max, H=asm.layout.H, n_cons=ts.vocab.n_cons)
    assert lay.cons_base == model.cfg.cons_base
    smp = TS.TreeSampler(ts.vocab, lay, policy=policy, self_id=tok.self_id, ln=model.cfg.tree_ln,
                         max_steps=200)
    res = smp.sample(model, batch, seed=7)
    assert res.illegal == 0 and res.canvas_overflow == 0
    v = ts.vocab
    k = int(batch["premise"].shape[1])
    for b, t in enumerate(res.trees):
        assert t["status"] in ("ok", "step_cap")
        assert t["n_nodes"] <= model.cfg.tree_ln
        tr = t["tree"]
        real_k = int(batch["premise_mask"][b].sum())
        for n in range(t["n_nodes"]):
            s = tr["slot"][n]
            if tr["cons"][n] >= 0:
                assert tr["cons"][n] in v.allowed_cons[s]
            elif tr["leaf_kind"][n]:
                assert tr["leaf_kind"][n] in v.allowed_leaf[s]
                x = tr["leaf_val"][n]
                if tr["leaf_kind"][n] == LEAF_TOKEN:
                    assert 9 <= x < lay.vocab_size
                else:
                    assert tr["leaf_kind"][n] == LEAF_CONST
                    assert x == tok.self_id or lay.vocab_size <= x < lay.v_out + min(k, real_k)


def test_draw_target_records_real_tree_draws(real):
    """End to end through `v5e_draw.draw_target`: a random `micro_tree` and a `TreeSampler` on one
    real test1000 target give `n` tree records, each a valid status with its tree's sha."""
    from scmd.data.tree.types import TreeLayout
    from scmd.data.view.assemble2 import Arm, V5eAssembler
    from scmd.eval import v5e_draw as D
    from scmd.model import tree_sample as TS
    from scmd.model.scmd import TIERS, build
    from scmd.train.v5e import V5eSource, view_spec
    ts, sh, tok = real
    cfg = TIERS["micro_tree"]
    vs = view_spec(sh.manifest)
    asm = V5eAssembler(sh, Arm("none", ()), vocab_size=int(cfg.vocab_size), self_id=tok.self_id,
                       H=int(cfg.index_pool), k_max=int(cfg.k_max), buckets=tuple(vs.k_buckets),
                       c_max=int(vs.c_max), draw=str(vs.draw), strict=False, cutoff=str(vs.cutoff))
    src = V5eSource(sh, asm, model_cfg=cfg, seed=0)
    pop = json.loads((REPO / "tests" / "fixtures" / "eval_populations_v5e.json").read_text())
    key = pop["populations"]["test1000"]["names"][1]
    row = {int(c): i for i, c in enumerate(sh.const.tolist())}[
        int(pop["populations"]["test1000"]["const_ids"][1])]
    torch.manual_seed(0)
    model = build("micro_tree", n_cons=ts.vocab.n_cons, n_slots=ts.vocab.n_slots).eval()
    lay = TreeLayout(vocab_size=asm.layout.vocab_size, n_core=asm.layout.n_core,
                     k_max=asm.layout.k_max, H=asm.layout.H, n_cons=ts.vocab.n_cons)
    smp = TS.TreeSampler(ts.vocab, lay, policy="parallel", self_id=tok.self_id, max_steps=100)
    recs = D.draw_target(model, src, key, row, D.DrawConfig(n=3, batch=2), sampler=smp, tok=tok,
                         name_parts=lambda c: (("s", "x"),), device="cpu")
    assert [r["draw"] for r in recs] == [0, 1, 2]
    for r in recs:
        assert r["tree_status"] in ("ok", "step_cap") and r["text"] is None
        assert r["tree_sha"] == TS.tree_sha(r["tree"]) and r["n_real"] == len(r["tree"]["cons"])
    assert json.dumps(recs)
