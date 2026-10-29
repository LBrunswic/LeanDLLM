"""The render-safe `TreeSampler` (tree_sample, "WHAT THE RENDERER CAN WRITE"), unit tier.

The CPU micro smoke (20261012T230113Z) had 42 of its 64 `ok` trees refused by `render.to_plain`: D10's
mask admitted, at leaves, cst2k ids the renderer cannot write. Built with `leaf_cats` and handed the
example's `view_grammar`, the sampler and the renderer must agree BY CONSTRUCTION:

* PROPERTY: every complete tree a render-safe sampler emits renders — under a model that PREFERS what
  the renderer refuses (templates, merges, a core row naming nothing), every policy, many draws;
* NEGATIVE CONTROL: the stage-2 sampler (no `leaf_cats`), same model, same draws, emits trees the
  renderer refuses — the property is not vacuous;
* every escape node a render-safe draw closes parses under the l1 hole grammar (`ViewGrammar.accepts`)
  and the draws do put templates inside escapes, so the grammar path is exercised;
* the gold is never forbidden: the fixture's gold trees are reproduced EXACTLY by the gold oracle
  under the render-safe sampler, and `forbidden_leaves` is 0 on them;
* the refusals and the two narrowings outside the categories (`id_classes(core=…)`,
  `min_sizes(leaf_ok=…)`).

Runs on `tests/fixtures/tree_train_rows.json` and the committed cst2k artifact (no `$data_root`), with
`test_tree_sample.py`'s world, gold oracle and stub models. The built sidecar's 200-draw property and
its full gold count are `test_tree_render_safe_measure.py`'s.
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_tree_sample as U  # noqa: E402

from scmd.data.tree import leafcat as LC  # noqa: E402
from scmd.data.tree import render as R  # noqa: E402
from scmd.data.tree import vocab as VB  # noqa: E402
from scmd.data.tree.types import LEAF_CONST, LEAF_TOKEN  # noqa: E402
from scmd.model import tree_sample as TS  # noqa: E402

K = U.K
#: the fixture world's core rows (`n_core = 3`): the last names NO constant, as an arm's core list may
CORE = [7001, 7002, None]
SLOTS = [9000 + j for j in range(K)]


@pytest.fixture(scope="module")
def world():
    """`test_tree_sample.py`'s world (the 34 fixture rows, every row train-side), plus the tokenizer."""
    import json

    from scmd.data.tree import build as B
    from scmd.data.tree.types import TreeLayout
    from scmd.tok.cst.tokenizer import Cst2k
    doc = json.loads(U.FIX.read_text(encoding="utf-8"))
    tok = Cst2k.load()
    vocab, _t, results = B.build_in_memory(doc["rows"], tok, train=lambda c: True)
    exs = []
    for j, r in enumerate(doc["rows"]):
        packed = results[j][0]
        cols = {f: packed[:, k].tolist() for k, f in enumerate(B.FIELDS[:-2])}
        exs.append(B.to_example(cols, j, int(r["tree"]["c"])))
    lay = TreeLayout(vocab_size=tok.V, n_core=3, k_max=8, H=4, n_cons=vocab.n_cons)
    golds = [U.gold_tree(ex, lay, tok.self_id) for ex in exs]
    return SimpleNamespace(vocab=vocab, exs=exs, lay=lay, golds=golds, self_id=tok.self_id, tok=tok)


@pytest.fixture(scope="module")
def lc(world):
    return LC.leaf_categories(world.vocab, world.tok)


def grammar(world):
    from scmd.eval.v5e_draw import view_grammar
    return view_grammar(world.tok, world.lay, SLOTS, CORE)


def names(world):
    return R.NameResolver(vocab_size=world.lay.vocab_size, v_out=world.lay.v_out, self_id=world.self_id,
                          core=CORE, slot_consts=SLOTS, target=4242,
                          name_parts=lambda c: (("s", "Foo"), ("s", f"c{c}")))


def safe(world, lc, policy, **kw):
    return TS.TreeSampler(world.vocab, world.lay, policy=policy, self_id=world.self_id, leaf_cats=lc,
                          core=CORE, **kw)


class Adversary(U.Uniform):
    """Seeded noise, plus a large bonus on every id the renderer refuses at a leaf: templates
    (a `P` in the merge view), multi-symbol merges and the core row that names no constant."""

    def __init__(self, lay, tok, *, seed=0):
        super().__init__(lay)
        from scmd.tok.cst.encode import NAME_CHAR
        a = tok.alphabet
        self.bad = [x for x in range(a.n_special, tok.V)
                    if x >= len(a.keys) or (a.keys[x][0] != "x" and NAME_CHAR in tok.token_view[x])]
        self.bad.append(lay.vocab_size + 2)                # CORE[2] is None
        self.g = torch.Generator().manual_seed(seed)

    def decode_tree(self, enc, tb):
        out = super().decode_tree(enc, tb)
        out += torch.randn(out.shape, generator=self.g) * 2.0
        out[..., self.bad] += 6.0
        return out


def _render(world, tr):
    return R.to_plain(SimpleNamespace(**tr), world.vocab, tok=world.tok, names=names(world))


def _escape_spans(world, tr):
    """Each escape NODE's leaf ids in order (`⟨other⟩#0` children of one node)."""
    esc = world.vocab.slot_keys.index(VB.ESC_TOK)
    spans: dict[int, list[int]] = {}
    for v in range(len(tr["cons"])):
        if tr["slot"][v] == esc and tr["cons"][v] < 0:
            spans.setdefault(tr["parent"][v], []).append(tr["leaf_val"][v])
    return list(spans.values())


@pytest.mark.parametrize("policy", ["sequential", "parallel", "frontier-random"])
def test_every_complete_tree_a_render_safe_sampler_emits_renders(world, lc, policy):
    res = safe(world, lc, policy, ln=120, max_steps=400).sample(
        Adversary(world.lay, world.tok, seed=1), U.batch_of([0] * 48), seed=11, draw_index=range(48),
        grammar=grammar(world))
    assert res.illegal == 0 and res.canvas_overflow == 0
    ok = [t for t in res.trees if t["status"] == "ok"]
    assert len(ok) >= 24
    g = grammar(world)
    for t in ok:
        _render(world, t["tree"])                           # raises RenderError / DecodeError if not
        for span in _escape_spans(world, t["tree"]):
            assert g.accepts(span), span


def test_the_draws_do_put_templates_inside_escapes(world, lc):
    """The escape grammar is EXERCISED, not vacuously satisfied: some escape holds a template whose
    names follow it inside the node."""
    res = safe(world, lc, "parallel", ln=120, max_steps=400).sample(
        Adversary(world.lay, world.tok, seed=2), U.batch_of([0] * 48), seed=12, draw_index=range(48),
        grammar=grammar(world))
    g = grammar(world)
    with_tmpl = sum(1 for t in res.trees if t["status"] == "ok" for span in _escape_spans(world, t["tree"])
                    if any(int(g.arity[x]) > 0 for x in span if x < g.arity.shape[0]))
    assert with_tmpl > 0


def test_the_stage_2_sampler_emits_trees_the_renderer_refuses(world):
    """NEGATIVE CONTROL: D10's mask alone, the same adversary — the renderer refuses some tree."""
    res = U.sampler(world, "parallel", ln=120, max_steps=400).sample(
        Adversary(world.lay, world.tok, seed=1), U.batch_of([0] * 48), seed=11, draw_index=range(48))
    refused = 0
    for t in res.trees:
        if t["status"] != "ok":
            continue
        try:
            _render(world, t["tree"])
        except Exception:  # noqa: BLE001 — RenderError or the tokenizer's DecodeError
            refused += 1
    assert refused > 0


@pytest.mark.parametrize("policy", ["sequential", "parallel"])
def test_the_gold_oracle_is_still_reproduced_and_no_gold_leaf_is_forbidden(world, lc, policy):
    named = [7001, 7002, 7003]                              # the gold oracle uses every core row
    smp = TS.TreeSampler(world.vocab, world.lay, policy=policy, self_id=world.self_id, leaf_cats=lc,
                         core=named)
    from scmd.eval.v5e_draw import view_grammar
    res = smp.sample(U.GoldOracle(world.golds, world.lay), U.batch_of(list(range(len(world.golds)))),
                     grammar=view_grammar(world.tok, world.lay, SLOTS, named))
    assert res.illegal == 0
    for j, t in enumerate(res.trees):
        assert t["status"] == "ok" and t["tree"] == world.golds[j]
    for ex in world.exs:
        f = LC.forbidden_leaves(lc, ex.slot, ex.leaf_kind, ex.leaf_val)
        assert f["token_forbidden"] == 0 and f["const_forbidden"] == 0, f


def test_a_render_safe_sampler_refuses_a_call_without_the_escape_grammar(world, lc):
    with pytest.raises(TS.TreeSampleError, match="escape grammar"):
        safe(world, lc, "parallel").sample(U.Uniform(world.lay), U.batch_of([0]))


def test_the_categories_and_the_narrowings_outside_them(world, lc):
    v = world.vocab
    a = world.tok.alphabet
    cat = {v.slot_keys[s]: lc.kinds[c] for s, c in enumerate(lc.slot_cat)}
    assert cat[VB.ESC_TOK] == "escape" and cat[VB.NUM_DIGIT] == "numeral"
    assert cat[VB.DOT_HEAD] == cat[VB.DOT_TAIL] == "field"
    num = lc.cat_token[lc.slot_cat[v.slot_keys.index(VB.NUM_DIGIT)]]
    assert num and all(a.keys[x][0] == "n" for x in num)
    # no leaf category but the escape's admits a template or a merge
    for c, k in enumerate(lc.kinds):
        if k != "escape":
            assert all(x < len(a.keys) and x != world.self_id for x in lc.cat_token[c])
    # an atom slot takes only its atoms, and no constant
    for s, c in enumerate(lc.slot_cat):
        if lc.kinds[c] == "atom":
            from scmd.tok.cst.symbols import symbol_text
            assert not lc.cat_const[c]
            assert {symbol_text(a.keys[x]) for x in lc.cat_token[c]} <= set(lc.atoms[c])
    # id_classes(core=…): the core row naming nothing is not CONST-class; without core, unchanged
    tok_c, con = TS.id_classes(world.lay, self_id=world.self_id, core=CORE)
    V = world.lay.vocab_size
    assert con[V] and con[V + 1] and not con[V + 2]
    assert TS.id_classes(world.lay, self_id=world.self_id)[1][V + 2]
    # min_sizes(leaf_ok=…): forbidding every leaf at a leaf-only slot makes it uncompletable
    leaf_only = next(s for s in range(v.n_slots) if not v.allowed_cons[s] and v.allowed_leaf[s])
    ok = [True] * v.n_slots
    ok[leaf_only] = False
    assert int(TS.min_sizes(v).hole_min[leaf_only]) == 1
    assert int(TS.min_sizes(v, ok).hole_min[leaf_only]) >= TS.INF
    assert all(lc.leaf_possible(v)[s] for s in range(v.n_slots)
               if (LEAF_TOKEN in v.allowed_leaf[s] and lc.kinds[lc.slot_cat[s]] != "atom")
               or (LEAF_CONST in v.allowed_leaf[s] and lc.cat_const[lc.slot_cat[s]]))
