"""`collate_tree` on REAL rows (`measure` tier): the built sidecar beside the v5e view it was built on.

Reads `$data_root/scratch/tree-train/sidecar` and `$data_root/shards/corpus_v5e_ml_view`, assembles
train rows through the view's own `V5eAssembler` (strict, as training does) wrapped by
`TreeAssembler`, and checks the batch contract `scmd.data.tree.types` states — on the real data,
because every other tree test builds its batch by hand (the S16 rule: where a module has a
synthetic and a real source, one test must cross the seam with the real one):

* shapes: the encoder half is `collate_v5e`'s bit for bit; the canvas axis is the batch's
  power-of-two bucket (>= 16, <= 1,024) of its longest canvas;
* `target_id` ranges: unscored -100; a scored token leaf in `[0, V)`, a scored global leaf in
  `[0, V_out)` (⟨self⟩ / core) or a pointer to a REAL slot `[V_out, V_out + n_real)`, a scored
  constructor at `V_out + K + c` with K the batch's pointer width;
* weights: positive exactly where a gold is scored, and summing to the example's decision count n;
* no unresolved global leaf reaches a batch: `⟨c⟩` (the view's unresolved-hole id) never appears,
  and a load carrying one is refused;
* determinism: `(seed, epoch, i)` fixes the state; another epoch draws another.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.measure

N_ROWS = 64
B = 8


@pytest.fixture(scope="module")
def real(artifact_sha):
    from scmd.common.paths import load_host_config
    from scmd.data.tree.assemble import TreeAssembler
    from scmd.data.tree.shard import TreeShard
    from scmd.data.tree.types import TreeLayout
    from scmd.data.view.assemble2 import Arm, IdLayout, V5eAssembler
    from scmd.data.view.shard2 import Shard2
    from scmd.train import v5e as V

    root = Path(load_host_config().data_root)
    side = root / "scratch" / "tree-train" / "sidecar"
    view = root / "shards" / "corpus_v5e_ml_view"
    for p in (side / "manifest.json", side / "vocab.json", view / "manifest.json",
              view / "splits.json"):
        artifact_sha(p)
    man = V.read_manifest(view)
    vs = V.view_spec(man)
    sh = Shard2(view)
    ts = TreeShard(side, view=sh)
    u, _doc = V.train_universe(view, sh, ("file", "novel_premises"))
    v_tok = int(man["tokenizer"]["vocab_size"])
    asm = V5eAssembler(sh, Arm("none", ()), vocab_size=v_tok, self_id=int(man["tokenizer"]["self_id"]),
                       pool_rows=list(u), H=int(vs.index_pool), k_max=int(vs.k_max),
                       buckets=tuple(vs.k_buckets), c_max=int(vs.c_max), draw=str(vs.draw),
                       strict=True, cutoff=str(vs.cutoff))
    lay = TreeLayout(vocab_size=v_tok, n_core=0, k_max=int(vs.k_max), H=int(vs.index_pool),
                     n_cons=ts.vocab.n_cons)
    rows = np.random.default_rng(20261012).choice(np.asarray(u), size=N_ROWS, replace=False)
    geo = {"lt": int(vs.lt), "ly": int(vs.ly), "lp": int(vs.lp),
           "check_layout": IdLayout(v_tok, 0, int(vs.k_max), int(vs.index_pool))}
    return TreeAssembler(asm, ts), lay, [int(r) for r in rows], geo


def _batches(real, *, seed=0, epoch=0, policy="frontier", ar=False):
    from scmd.data.tree.assemble import collate_tree

    ta, lay, rows, geo = real
    for j in range(0, len(rows), B):
        loads = [ta.assemble(i, seed=seed, epoch=epoch) for i in rows[j:j + B]]
        yield loads, collate_tree(loads, layout=lay, policy=policy, seed=seed, epoch=epoch,
                                  ar=ar, **geo)


@pytest.mark.parametrize("policy", ["frontier", "extension"])
def test_collate_tree_on_real_rows_keeps_the_contract(real, policy):
    from scmd.data.tree.assemble import LN_MIN
    from scmd.data.tree.types import LEAF_CONST, LEAF_TOKEN, PATH_LEN, POLICIES
    from scmd.data.view.assemble2 import collate_v5e

    _ta, lay, _rows, geo = real
    for loads, b in _batches(real, policy=policy):
        n_b, ln = b["canvas"].shape
        k = int(b["premise"].shape[1])
        enc = collate_v5e([a for a, _e, _i in loads], lt=geo["lt"], ly=geo["ly"], lp=geo["lp"],
                          layout=geo["check_layout"])
        for key in ("target", "target_mask", "premise", "premise_len", "premise_mask",
                    "premise_role", "slot_handle"):
            assert np.array_equal(b[key], enc[key]), key          # the encoder half, unchanged
        lens = b["canvas_mask"].sum(axis=1)
        assert ln & (ln - 1) == 0 and LN_MIN <= ln <= 1024 and int(lens.max()) <= ln
        assert ln == LN_MIN or int(lens.max()) > ln // 2
        assert b["path"].shape == (n_b, ln, PATH_LEN)
        for key in ("depth", "child", "parent_cons", "slot", "parent_pos", "target_id", "weight"):
            assert b[key].shape == (n_b, ln), key
        assert (b["tree_policy"] == POLICIES.index(policy)).all()
        tid, w = b["target_id"], b["weight"]
        assert ((tid >= 0) == (w > 0)).all() and (tid[w == 0] == -100).all()
        assert (b["canvas"] != lay.overflow_id).all()
        for r, (a, ex, ids) in enumerate(loads):
            n_real = int(b["premise_mask"][r].sum())
            assert w[r].sum() == pytest.approx(float(ex.n_decisions), rel=1e-5)
            assert int(b["tree_n"][r]) == ex.n_decisions
            for p in np.nonzero(w[r] > 0)[0].tolist():
                v = int(b["node_of_pos"][r, p])
                g = int(tid[r, p])
                if ex.cons[v] >= 0:
                    assert g == lay.v_out + k + ex.cons[v]
                elif ex.leaf_kind[v] == LEAF_TOKEN:
                    assert 0 <= g < lay.vocab_size and g == ids[v]
                else:
                    assert ex.leaf_kind[v] == LEAF_CONST and g == ids[v]
                    assert 0 <= g < lay.v_out + n_real, (g, n_real)
            for v in range(ex.n_nodes):
                if ex.leaf_kind[v] == LEAF_CONST:
                    assert ids[v] != lay.overflow_id


def test_the_ar_canvas_is_the_whole_tree_every_decision_at_weight_one(real):
    from scmd.common.schemas import MASK_ID

    for loads, b in _batches(real, policy="preorder", ar=True):
        assert not (b["canvas"][b["canvas_mask"]] == MASK_ID).any()
        assert set(np.unique(b["weight"]).tolist()) <= {0.0, 1.0}
        for r, (_a, ex, _ids) in enumerate(loads):
            assert int((b["weight"][r] > 0).sum()) == ex.n_decisions
            assert int(b["canvas_mask"][r].sum()) == ex.n_nodes


def test_the_state_is_a_function_of_seed_epoch_and_row(real):
    one = [b for _l, b in _batches(real, seed=5, epoch=3)]
    two = [b for _l, b in _batches(real, seed=5, epoch=3)]
    other = [b for _l, b in _batches(real, seed=5, epoch=4)]
    for x, y in zip(one, two):
        for key in ("canvas", "target_id", "weight", "tree_m"):
            assert np.array_equal(x[key], y[key]), key
    assert any(not np.array_equal(x["tree_m"], z["tree_m"]) for x, z in zip(one, other))


def test_an_unresolved_global_leaf_is_refused(real):
    from scmd.data.tree.assemble import collate_tree
    from scmd.data.tree.types import LEAF_CONST, TreeContractError

    ta, lay, rows, geo = real
    loads = [ta.assemble(i) for i in rows[:B]]
    b = next(j for j, (_a, ex, _i) in enumerate(loads) if LEAF_CONST in ex.leaf_kind)
    a, ex, ids = loads[b]
    v = ex.leaf_kind.index(LEAF_CONST)
    bad = list(ids)
    bad[v] = lay.overflow_id
    loads[b] = (a, ex, bad)
    with pytest.raises(TreeContractError, match="unresolved leaf"):
        collate_tree(loads, layout=lay, policy="frontier", seed=0, epoch=0, **geo)
