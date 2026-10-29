"""The `measure` tier for the render-safe `TreeSampler`: the BUILT sidecar and the v5e view.

Reads `$data_root/scratch/tree-train/sidecar` (scmd-tree/1, vocab_sha f88228ea…) and
`$data_root/shards/corpus_v5e_ml_view`. CPU only, no model.

* THE GOLD IS NEVER FORBIDDEN: over every node of the full sidecar (178,717 rows, train and held-out),
  the leaf categories (`scmd.data.tree.leafcat`) forbid 0 of the 1,075,094 TOKEN leaves and 0 of the
  812,800 CONST leaves; and every gold escape NODE parses under the l1 hole grammar the sampler
  applies to escapes;
* THE PROPERTY: a RANDOM-LOGIT stub model on real test1000 targets — each target's own assembled
  slots, the arm's core list and the example's `view_grammar` — draws 208 trees under `parallel` (160)
  and `sequential` (48), and EVERY complete one renders (`render.to_plain`, the smoke's renderer), with every
  escape node closing under the grammar; `illegal` and `canvas_overflow` 0.
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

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
    torch.set_num_threads(1)
    return ts, sh, view_tokenizer(sh)


def test_the_leaf_categories_forbid_no_gold_leaf_of_the_built_sidecar(real):
    from scmd.data.tree import leafcat as LC
    ts, _, tok = real
    lc = LC.leaf_categories(ts.vocab, tok)
    f = LC.forbidden_leaves(lc, np.asarray(ts.cols["slot"]), np.asarray(ts.cols["leaf_kind"]),
                            np.asarray(ts.cols["leaf_val"]))
    assert (f["token_leaves"], f["const_leaves"]) == (1_075_094, 812_800)
    assert f["token_forbidden"] == 0 and f["const_forbidden"] == 0, f
    s = lc.summary()
    assert s["slots_by_kind"] == {"atom": 1995, "escape": 1, "field": 2, "name": 2675, "numeral": 1}


def test_every_gold_escape_node_parses_under_the_l1_hole_grammar(real):
    from scmd.data.tree import vocab as VB
    from scmd.data.tree.types import LEAF_CONST
    from scmd.eval.v5e_draw import view_grammar
    ts, _, tok = real
    esc = ts.vocab.slot_keys.index(VB.ESC_TOK)
    lay = SimpleNamespace(vocab_size=tok.V, v_out=tok.V)
    g = view_grammar(tok, lay, [], [])
    sl, lk = np.asarray(ts.cols["slot"]), np.asarray(ts.cols["leaf_kind"])
    lv, par = np.asarray(ts.cols["leaf_val"]), np.asarray(ts.cols["parent"])
    at = np.flatnonzero(sl == esc)
    row = np.searchsorted(ts.off, at, side="right") - 1
    node = (row.astype(np.int64) << 32) | par[at].astype(np.int64)     # (row, parent) = one node
    # a CONST leaf is a hole ordinal in the sidecar: a NAME in any assembly (⟨self⟩ stands for it)
    ids = np.where(lk[at] == LEAF_CONST, tok.self_id, lv[at])
    order = np.lexsort((at, node))
    bad, n_nodes = 0, 0
    for _, span in _groups(node[order], ids[order]):
        n_nodes += 1
        bad += not g.accepts(span.tolist())
    assert n_nodes > 1000 and bad == 0


def _groups(keys, vals):
    cut = np.flatnonzero(np.diff(keys)) + 1
    for k, v in zip(np.split(keys, cut), np.split(vals, cut)):
        yield int(k[0]), v


class RandomLogits:
    """A stand-in model: seeded N(0, 2²) logits at every canvas position, nothing else."""

    def __init__(self, n_out, seed):
        self.cfg = SimpleNamespace(causal=False, slot_pack=False)
        self.n_out = n_out
        self.g = torch.Generator().manual_seed(seed)

    def encode(self, target, premise, **kw):
        return SimpleNamespace(rows=target[:, 0].clone(), mem_block_mask=None)

    def decode_tree(self, enc, tb):
        b, n = tb["canvas"].shape
        return torch.randn((b, n, self.n_out), generator=self.g) * 2.0


#: draws per policy: 40 targets x 4 under `parallel`, 12 x 4 under `sequential` (one node a step, so
#: ~10x the decoder calls: 486 s for 32 targets on node1's E-cores) — 208 draws in all
N_TARGETS = {"parallel": 40, "sequential": 12}


@pytest.mark.parametrize("policy", ["parallel", "sequential"])
def test_random_logit_draws_on_real_targets_all_render(real, policy):
    from scmd.data.tree import leafcat as LC
    from scmd.data.tree import render as R
    from scmd.data.tree import vocab as VB
    from scmd.data.tree.types import TreeLayout
    from scmd.data.view.assemble2 import Arm, V5eAssembler
    from scmd.eval.v5e_draw import LOAD_EPOCH, LOAD_SEED, view_grammar
    from scmd.model import tree_sample as TS
    from scmd.model.scmd import TIERS
    from scmd.train.v5e import view_spec
    ts, sh, tok = real
    cfg = TIERS["micro_tree"]
    vs = view_spec(sh.manifest)
    asm = V5eAssembler(sh, Arm("none", ()), vocab_size=int(cfg.vocab_size), self_id=tok.self_id,
                       H=int(cfg.index_pool), k_max=int(cfg.k_max), buckets=tuple(vs.k_buckets),
                       c_max=int(vs.c_max), draw=str(vs.draw), strict=False, cutoff=str(vs.cutoff))
    lay = TreeLayout(vocab_size=asm.layout.vocab_size, n_core=asm.layout.n_core, k_max=asm.layout.k_max,
                     H=asm.layout.H, n_cons=ts.vocab.n_cons)
    lc = LC.leaf_categories(ts.vocab, tok)
    core = list(asm.arm.core)
    smp = TS.TreeSampler(ts.vocab, lay, policy=policy, self_id=tok.self_id, ln=1024, leaf_cats=lc,
                         core=core)
    pop = json.loads((REPO / "tests" / "fixtures" / "eval_populations_v5e.json").read_text())
    idx = {int(c): i for i, c in enumerate(sh.const.tolist())}
    rows = [idx[int(c)] for c in pop["populations"]["test1000"]["const_ids"][:N_TARGETS[policy]]]
    esc = ts.vocab.slot_keys.index(VB.ESC_TOK)
    n_draws = n_ok = n_esc = 0
    for j, row in enumerate(rows):
        a = asm.assemble(row, seed=LOAD_SEED, epoch=LOAD_EPOCH)
        k = max(1, len(a.slot_consts))
        b = 4
        batch = {"target": torch.zeros((b, 2), dtype=torch.long),
                 "target_mask": torch.ones(b, 2, dtype=torch.bool),
                 "premise": torch.zeros(b, k, 2, dtype=torch.long), "premise_len": torch.full((b, k), 2),
                 "premise_mask": torch.zeros(b, k, dtype=torch.bool)}
        batch["premise_mask"][:, :len(a.slot_consts)] = True
        g = view_grammar(tok, asm.layout, a.slot_consts, core)
        res = smp.sample(RandomLogits(lay.v_out + k + lay.n_cons, seed=1000 + j), batch, seed=j,
                         draw_index=range(b), grammar=g)
        assert res.illegal == 0 and res.canvas_overflow == 0
        names = R.NameResolver(vocab_size=lay.vocab_size, v_out=lay.v_out, self_id=tok.self_id,
                               core=core, slot_consts=list(a.slot_consts), target=int(a.const_id),
                               name_parts=lambda c: (("s", "C"), ("s", f"c{c}")))
        for t in res.trees:
            n_draws += 1
            assert t["status"] in ("ok", "step_cap")
            if t["status"] != "ok":
                continue
            n_ok += 1
            tr = t["tree"]
            R.to_plain(SimpleNamespace(**tr), ts.vocab, tok=tok, names=names)   # raises if refused
            spans: dict[int, list[int]] = {}
            for v in range(len(tr["cons"])):
                if tr["slot"][v] == esc and tr["cons"][v] < 0:
                    spans.setdefault(tr["parent"][v], []).append(tr["leaf_val"][v])
            for span in spans.values():
                n_esc += 1
                assert g.accepts(span), span
    assert n_draws == 4 * N_TARGETS[policy] and 2 * n_ok >= n_draws and n_esc > 0, (n_draws, n_ok, n_esc)
