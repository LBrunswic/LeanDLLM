"""D27 on REAL data (`measure` tier): the built sidecar (`$data_root/scratch/tree-train/sidecar`) and the
v5e view (`shards/corpus_v5e_ml_view`), CPU only, no trained model.

* THE IDENTITY: `TreeSource.from_host(…)`'s tables — what the objective trains under — are BITWISE
  the tables of the `TreeSampler` `scmd.eval.v5e_cli.tree_sampler` builds for a `--sampler tree`
  draw on the same view and sidecar (its own `_source`, `view_tokenizer`, `TreeShard` and core list),
  and the two record the same leaf-category summary (`describe()["render_safe"]` vs the draw
  manifest's `sampler.render_safe`);
* THE GOLD IS NEVER FORBIDDEN BY THE TRAINING MASK: over every node of the full sidecar (train and
  held-out), every TOKEN leaf is admitted by `allowed_leaf` ∧ the TOKEN class ∧ its slot's category
  and every CONST leaf by `allowed_leaf` ∧ its slot's category's `cat_const` — 0 of 1,075,094 / 0 of
  812,800 forbidden, and `leafcat.forbidden_leaves` on the source's own categories agrees. Of the
  6,522,364 constructor nodes, `allowed_cons` (D10's, unchanged by D27) forbids 7 — in 4 rows, all
  `novel_premises`-test and so outside the training universe: D10's held-out residual, pinned;
* REAL ROWS SCORE: `collate_tree` batches of real train rows through `TreeSource.__call__`, under
  `frontier` (`TreeMdlmObjective`) and the TreeAr control (`preorder`, every decision scored, so every
  CONST leaf's RESOLVED id — pointer, core row or `⟨self⟩` — meets the mask), give a finite loss with
  `illegal_gold = "raise"`, and every scored gold is legal under the source's tables, counted.
  The arm is `none` (`n_core = 0`, micro-tree's and pilot40m-tree's), so the core-row narrowing is
  vacuous on this view and a CONST gold is a pointer or `⟨self⟩`; the identity is checked on both
  configs' sources.

Uses `test_train_tree_measure.py`'s throwaway `testbox` host (symlinks to the real view and sidecar).
"""
from __future__ import annotations

import math
import sys
from argparse import Namespace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

torch = pytest.importorskip("torch")

pytestmark = pytest.mark.measure

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_train_tree_measure as TM  # noqa: E402
from test_train_tree_measure import box  # noqa: E402,F401  (the module-scoped host fixture)

REPO = TM.REPO
#: the train rows scored per arm: 4 batches of 16, from a fixed stride over the train universe
N_BATCHES, MICRO = 4, 16


@pytest.fixture(scope="module")
def src(box):
    from scmd.train.tree import TreeSource
    torch.set_num_threads(4)
    return TreeSource.from_host(box, TM._spec(), device="cpu")


def _equal(a, b):
    assert set(a) == set(b)
    for k in a:
        assert a[k].dtype == b[k].dtype and a[k].shape == b[k].shape, k
        assert torch.equal(a[k].cpu(), b[k].cpu()), k


def _source_for(box, config):
    from scmd.common import config as config_mod
    from scmd.train import run as R
    from scmd.train.tree import TreeSource

    if config == "micro-tree.toml":
        return None
    cfg = config_mod.resolve(REPO / "configs" / config)
    cfg["data"]["k_bucket"] = False
    return TreeSource.from_host(box, R.RunSpec.from_resolved(cfg), device="cpu")


@pytest.mark.parametrize("config", ["micro-tree.toml", "pilot40m-tree.toml"])
def test_the_training_tables_are_the_draw_cli_s_sampler_tables(box, src, config):
    from scmd.data.tree.shard import TreeShard
    from scmd.eval import v5e_cli as C
    from scmd.eval import v5e_draw as D
    from scmd.model.tree_objective import D10_KEYS, LEAF_CAT_KEYS

    src = _source_for(box, config) or src
    side = box.data_root / TM.SIDECAR
    args = Namespace(host="", config=str(REPO / "configs" / config),
                     set=["data.k_bucket=false"], tree_sidecar=str(side),
                     tree_policy="frontier-random", tree_max_steps=0, tree_ln=0)
    _cfg, _spec, vsrc = C._source(args)                       # `cmd_v5e_draw`'s own steps
    tok, _where = D.view_tokenizer(vsrc.shard)
    shard = TreeShard(args.tree_sidecar, view=vsrc.shard)
    model = SimpleNamespace(cfg=SimpleNamespace(tree_ln=int(src.cfg.tree_ln)))
    smp, entry = C.tree_sampler(args, vsrc, model, shard.vocab, SimpleNamespace(temperature=0.7),
                                tok)
    assert set(src.tables) == set(D10_KEYS + LEAF_CAT_KEYS)
    _equal(src.tables, smp.tables)
    assert src.tok.tokenizer_id == tok.tokenizer_id and src.self_id == smp.self_id
    assert list(src.inner.asm.arm.core) == list(vsrc.asm.arm.core)
    d = src.describe()["render_safe"]
    assert d["leaf_cats"] == entry["render_safe"]["leaf_cats"]
    assert d["render_safe"] and d["core_named_only"] and entry["render_safe"]["core_named_only"]
    assert d["leaf_cats"]["slots_by_kind"] == {"atom": 1995, "escape": 1, "field": 2, "name": 2675,
                                               "numeral": 1}
    # the objective the run builds holds these very tables
    assert src.objective(seed=0).tables is src.tables


def test_the_training_mask_forbids_no_gold_node_of_the_full_sidecar(src):
    from scmd.data.tree import leafcat as LC
    from scmd.data.tree.types import LEAF_CONST, LEAF_TOKEN

    t = {k: v.cpu().numpy() for k, v in src.tables.items()}
    cols = src.tree.cols
    sl = np.asarray(cols["slot"], dtype=np.int64)
    cons = np.asarray(cols["cons"], dtype=np.int64)
    lk = np.asarray(cols["leaf_kind"])
    lv = np.asarray(cols["leaf_val"], dtype=np.int64)
    cat = t["leaf_cat"][sl]
    out = {}
    m = cons >= 0
    bad_c = np.flatnonzero(m)[~t["allowed_cons"][sl[m], cons[m]]]
    out["cons"] = (int(m.sum()), int(bad_c.size))
    m = lk == LEAF_TOKEN
    v = lv[m]
    assert bool(((v >= 0) & (v < src.layout.v_out)).all())
    ok = (t["allowed_leaf"][sl[m], LEAF_TOKEN] & t["token_class"][v]
          & t["cat_token"][cat[m], v])
    out["token"] = (int(m.sum()), int((~ok).sum()))
    m = lk == LEAF_CONST
    ok = t["allowed_leaf"][sl[m], LEAF_CONST] & t["cat_const"][cat[m]]
    out["const"] = (int(m.sum()), int((~ok).sum()))
    assert out["token"] == (1_075_094, 0) and out["const"] == (812_800, 0), out
    # D10's own held-out residual, not D27's (D27 narrows LEAVES only, `allowed_cons` is D10's):
    # 7 constructor nodes in 4 rows the vocabulary never saw — all `novel_premises`-test, so
    # outside the training universe (train-side in both splits); a training row has 0
    assert out["cons"] == (6_522_364, 7), out
    bad_rows = sorted(set((np.searchsorted(np.asarray(src.tree.off), bad_c, side="right") - 1)
                          .tolist()))
    assert bad_rows == [46402, 66450, 77603, 172944]
    assert not set(bad_rows) & set(int(r) for r in src.universe)
    f = LC.forbidden_leaves(src.legality.leaf_cats, sl, lk, lv)
    assert (f["token_leaves"], f["token_forbidden"], f["const_leaves"], f["const_forbidden"]) == \
        (1_075_094, 0, 812_800, 0), f


class RandomLogits:
    """Seeded N(0, 2²) logits over the tree output space `(V_out + K + n_cons)` of the batch."""

    def __init__(self, lay, seed, *, causal):
        self.cfg = SimpleNamespace(causal=causal, slot_pack=False)
        self.lay = lay
        self.g = torch.Generator().manual_seed(seed)

    def encode(self, target, premise, **kw):
        return SimpleNamespace(premise=premise)

    def decode_tree(self, enc, tb):
        b, n = tb["canvas"].shape
        w = self.lay.v_out + int(enc.premise.shape[1]) + self.lay.n_cons
        return torch.randn((b, n, w), generator=self.g) * 2.0


@pytest.mark.parametrize("arm", ["frontier", "preorder"])
def test_real_rows_score_finitely_with_every_scored_gold_legal(src, arm):
    from scmd.data.tree import canvas as CV
    from scmd.train.tree import TreeSource

    s = src if arm == "frontier" else TreeSource(
        src.inner, src.tree, model_cfg=src.cfg, policy="preorder", ar=True, device="cpu",
        sidecar=src.sidecar)
    if s is not src:
        _equal(s.tables, src.tables)              # one legality per (vocab, view), whatever the arm
    obj = s.objective(seed=0)
    assert obj.illegal_gold == "raise"
    rows = sorted(int(r) for r in src.universe)
    step = max(1, len(rows) // (N_BATCHES * MICRO))
    pick = rows[::step][:N_BATCHES * MICRO]
    model = RandomLogits(s.layout, 7, causal=(arm == "preorder"))
    n_scored, n_ptr, n_self = 0, 0, 0
    for j in range(N_BATCHES):
        batch = s(pick[j * MICRO:(j + 1) * MICRO])
        lt = obj.terms(model, batch)                   # raises on any forbidden scored gold
        assert math.isfinite(float(lt.loss_sum)) and lt.n_masked > 0
        w, gold = batch["weight"], batch["target_id"]
        sel = w > 0
        k = int(batch["premise"].shape[1])
        legal = CV.legal_mask(batch["slot"][sel], s.tables, s.layout, k)
        g = gold[sel]
        assert bool(legal[torch.arange(g.shape[0]), g].all())
        n_scored += int(g.shape[0])
        lo = s.layout.v_out
        n_ptr += int(((g >= lo) & (g < lo + k)).sum())
        n_self += int((g == s.self_id).sum())
        # the `none` arm (micro-tree's and the pilot's): no core rows, so a CONST leaf resolves to
        # a pointer or `⟨self⟩` and the core-row narrowing (`id_classes(core=…)`) is vacuous here
        assert not bool(((g >= s.layout.vocab_size) & (g < lo)).any())
    assert s.layout.n_core == 0 and n_scored > 0 and n_ptr > 0, (n_scored, n_ptr, n_self)
