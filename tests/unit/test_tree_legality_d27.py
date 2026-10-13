"""D27 — training and sampling share ONE legality mask (unit tier, no `$data_root`).

`scmd.model.tree_sample.render_safe_tables` is the one construction: `scmd.eval.v5e_cli.tree_sampler`
hands its `TreeLegality` to `TreeSampler(legality=…)`, and `scmd.train.tree.TreeSource.legality` builds
the objective's tables by the same call. What is checked here:

* on the render-safe fixture world (`test_tree_render_safe.py`'s: the 34 committed rows and the
  committed cst2k artifact), the tables `TreeSource.legality` builds — the property's own code, run on
  a stub carrying the world's vocabulary, layout, tokenizer and core list — are BITWISE the tables of
  the sampler built the way the draw CLI builds it, and of the pre-D27 `leaf_cats=`/`core=` sampler;
* the render-safe mask is strictly narrower than D10's on that world (the identity is not vacuous);
* the OBJECTIVE carries the leaf-category keys to its mask: before D27 `_TreeBase._scored` filtered
  the tables to the four D10 keys, so a render-safe source would have trained under D10's wide mask
  with nothing raised. A category that forbids a gold leaf is now refused, and a category that
  forbids a non-gold id changes the loss to exactly the closed form under the narrowed mask;
* the `legality=` argument's refusals.

The built sidecar's identity, its 0 forbidden gold leaves and real-row losses are
`test_tree_legality_d27_measure.py`'s.
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_tree_objective as O  # noqa: E402
import test_tree_render_safe as RS  # noqa: E402
from test_tree_render_safe import world  # noqa: E402,F401  (the module-scoped fixture)

from scmd.data.tree import canvas as C  # noqa: E402
from scmd.data.tree import synth  # noqa: E402
from scmd.model import tree_sample as TS  # noqa: E402
from scmd.model.objective import ObjectiveError  # noqa: E402
from scmd.model.tree_objective import (D10_KEYS, LEAF_CAT_KEYS, TreeArObjective,  # noqa: E402
                                       TreeMdlmObjective)


def _equal(a: dict, b: dict) -> None:
    assert set(a) == set(b)
    for k in a:
        assert a[k].dtype == b[k].dtype and a[k].shape == b[k].shape, k
        assert torch.equal(a[k].cpu(), b[k].cpu()), k


def _source_stub(world, core):
    """The attributes `TreeSource.legality` reads, nothing else: the property runs unchanged."""
    return SimpleNamespace(_legality=None, vocab=world.vocab, layout=world.lay, tok=world.tok,
                           device="cpu",
                           inner=SimpleNamespace(asm=SimpleNamespace(arm=SimpleNamespace(core=core))))


def test_the_training_tables_are_the_sampler_s_tables_bitwise(world):
    from scmd.train.tree import TreeSource

    stub = _source_stub(world, RS.CORE)
    train = TreeSource.legality.fget(stub)
    assert stub._legality is train                                     # built once
    assert TreeSource.tables.fget(SimpleNamespace(legality=train)) is train.tables
    # the sampler as `v5e_cli.tree_sampler` builds it (D27) …
    leg = TS.render_safe_tables(world.vocab, world.lay, world.tok, core=list(RS.CORE))
    cli = TS.TreeSampler(world.vocab, world.lay, policy="parallel", legality=leg)
    # … and as it was built before D27, from the leaf categories and the core list
    old = TS.TreeSampler(world.vocab, world.lay, policy="parallel", self_id=world.self_id,
                         leaf_cats=RS.LC.leaf_categories(world.vocab, world.tok), core=RS.CORE)
    assert set(train.tables) == set(D10_KEYS + LEAF_CAT_KEYS)
    _equal(train.tables, cli.tables)
    _equal(train.tables, old.tables)
    assert (train.token_class, train.const_class) == (leg.token_class, leg.const_class)
    assert cli.self_id == train.self_id == world.self_id
    assert train.summary()["leaf_cats"] == old.leaf_cats.summary() == cli.leaf_cats.summary()
    assert train.summary()["render_safe"] and train.summary()["core_named_only"]


def test_the_render_safe_mask_is_strictly_narrower_than_d10_s(world):
    leg = TS.render_safe_tables(world.vocab, world.lay, world.tok, core=list(RS.CORE))
    d10 = TS.tree_legality(world.vocab, world.lay, self_id=world.self_id)
    assert set(d10.tables) == set(D10_KEYS) and not d10.render_safe
    slots = torch.arange(world.vocab.n_slots)
    k = world.lay.k_max
    safe = C.legal_mask(slots, leg.tables, world.lay, k)
    wide = C.legal_mask(slots, d10.tables, world.lay, k)
    assert not bool((safe & ~wide).any())                              # never widens D10
    assert int((wide & ~safe).sum()) > 0                               # and does narrow it
    assert sum(d10.const_class) - sum(leg.const_class) == 1            # CORE[2] names nothing


def _leaf_gold(ex, ids):
    arr = C.ar_arrays(ex, ids, O.LAY, k=O.K, ln=O.LN, mask_id=O.MASK)
    t = C.reveal_all(ex, ids)
    for v in range(ex.n_nodes):
        if ex.cons[v] < 0 and not ex.auto[v]:
            g = int(C.gold_output(t, v, O.LAY, O.K))
            if g < O.LAY.vocab_size:
                return arr, g
    raise AssertionError("no token leaf in the designed tree")


def _with_cats(forbid: int) -> dict:
    """`synth`'s D10 tables plus one leaf category over every slot, forbidding TOKEN id `forbid`."""
    cat_token = torch.tensor(list(synth.TOKEN_CLASS), dtype=torch.bool).unsqueeze(0).clone()
    cat_token[0, forbid] = False
    return {**O.TABLES, "leaf_cat": torch.zeros(synth.VOCAB.n_slots, dtype=torch.long),
            "cat_token": cat_token, "cat_const": torch.ones(1, dtype=torch.bool)}


def test_the_objective_masks_with_the_leaf_categories_it_is_given():
    ex, ids = synth.designed_series_parallel()
    arr, gold = _leaf_gold(ex, ids)
    batch = O.collate([arr])
    model = O.StubModel([O.node_table(ex, 0)], causal=True)
    TreeArObjective(layout=O.LAY, tables=O.TABLES, mask_id=O.MASK).terms(model, batch)
    # a category forbidding a gold leaf: pre-D27 the keys were dropped and this passed silently
    with pytest.raises(ObjectiveError, match="forbidden by the legality mask"):
        TreeArObjective(layout=O.LAY, tables=_with_cats(gold), mask_id=O.MASK).terms(model, batch)


def test_a_forbidden_non_gold_id_leaves_the_normaliser():
    ex, ids = synth.designed_series_parallel()
    t = C.reveal_all(ex, ids)
    golds = {int(C.gold_output(t, v, O.LAY, O.K)) for v in range(ex.n_nodes) if not ex.auto[v]}
    x = next(i for i in range(O.LAY.vocab_size) if synth.TOKEN_CLASS[i] and i not in golds)
    table = O.node_table(ex, 5)
    table[:, x] = 30.0                                  # a dominant logit on the forbidden id
    tables = _with_cats(x)
    arr = C.ar_arrays(ex, ids, O.LAY, k=O.K, ln=O.LN, mask_id=O.MASK)
    run = lambda tb: float(TreeArObjective(layout=O.LAY, tables=tb, mask_id=O.MASK).terms(  # noqa: E731
        O.StubModel([table], causal=True), O.collate([arr])).loss_sum.detach())
    want = 0.0
    for v in range(ex.n_nodes):
        if ex.auto[v]:
            continue
        legal = C.legal_mask(torch.tensor([ex.slot[v]]), tables, O.LAY, O.K)[0]
        row = table[v].double().masked_fill(~legal, float("-inf"))
        want -= float(torch.log_softmax(row, -1)[C.gold_output(t, v, O.LAY, O.K)])
    assert abs(run(tables) - want) < 1e-4
    assert run(O.TABLES) > run(tables) + 1.0            # D10's mask keeps x in the normaliser


def test_partial_leaf_category_tables_and_mixed_sampler_arguments_are_refused(world):
    part = {k: v for k, v in _with_cats(0).items() if k != "cat_const"}
    with pytest.raises(ObjectiveError, match="leaf-category keys"):
        TreeMdlmObjective(layout=O.LAY, tables=part, mask_id=O.MASK)
    leg = TS.render_safe_tables(world.vocab, world.lay, world.tok, core=list(RS.CORE))
    with pytest.raises(TS.TreeSampleError, match="not both"):
        TS.TreeSampler(world.vocab, world.lay, legality=leg, core=RS.CORE)
    with pytest.raises(TS.TreeSampleError, match="not the legality's"):
        TS.TreeSampler(world.vocab, world.lay, legality=leg, self_id=world.self_id + 1)
    with pytest.raises(TS.TreeSampleError, match="core list"):
        TS.render_safe_tables(world.vocab, world.lay, world.tok, core=None)
