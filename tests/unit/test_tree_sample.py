"""`scmd.model.tree_sample.TreeSampler` (workload §5 row "sampler"; D13, D19, D25), unit tier.

Runs on `tests/fixtures/tree_train_rows.json` (34 real rows, the vocabulary fitted on the fixture with
every row train-side so D10 admits every gold) and on the committed cst2k artifact — no `$data_root`.
The real sidecar and a random `micro_tree` model on real targets are `test_tree_sample_measure.py`'s.

* THE GOLD ORACLE: a stub whose logits put all mass on the gold tree's choice at every canvas
  position (mapped from the canvas STRUCTURE alone — `parent_pos` + `child` — so it reads what the
  real model reads) is reproduced EXACTLY under every policy, at temperature 0.7 and 0: grammar
  growth, auto-fill, chaining, the pre-order renumbering and the shifted `preorder` canvas all have
  to be right for that to hold;
* D19: a row's draw is a function of (seed, draw index), not of the batch it sits in;
* the budget: `min_sizes` is the true least completion, the canvas never exceeds `ln`, and the bug
  counters `illegal` / `canvas_overflow` are 0 — with a uniform-logit model too, where nothing but
  the masks keeps the tree finite;
* the step cap records `step_cap` and fills nothing.
"""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

from scmd.data.tree import build as B  # noqa: E402
from scmd.data.tree import canvas as C  # noqa: E402
from scmd.data.tree.types import LEAF_CONST, LEAF_TOKEN, TreeLayout  # noqa: E402
from scmd.model import tree_sample as TS  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
FIX = REPO / "tests" / "fixtures" / "tree_train_rows.json"
K = 6


@pytest.fixture(scope="module")
def world():
    from scmd.tok.cst.tokenizer import Cst2k
    doc = json.loads(FIX.read_text(encoding="utf-8"))
    tok = Cst2k.load()
    vocab, _tables, results = B.build_in_memory(doc["rows"], tok, train=lambda c: True)
    exs = []
    for j, r in enumerate(doc["rows"]):
        packed = results[j][0]
        cols = {f: packed[:, k].tolist() for k, f in enumerate(B.FIELDS[:-2])}
        exs.append(B.to_example(cols, j, int(r["tree"]["c"])))
    lay = TreeLayout(vocab_size=tok.V, n_core=3, k_max=8, H=4, n_cons=vocab.n_cons)
    golds = [gold_tree(ex, lay, tok.self_id) for ex in exs]
    return SimpleNamespace(vocab=vocab, exs=exs, lay=lay, golds=golds, self_id=tok.self_id)


def gold_tree(ex, lay, self_id):
    """The gold as a sampler would emit it: a CONST leaf's hole ordinal `h` resolved to a model id
    the way an assembler could (⟨self⟩, a core row or a pointer below K), a TOKEN leaf its cst2k id."""
    leaf_val = []
    for v in range(ex.n_nodes):
        if ex.leaf_kind[v] == LEAF_CONST:
            h = ex.leaf_val[v]
            leaf_val.append([self_id, lay.vocab_size + h % lay.n_core, lay.v_out + h % K][h % 3])
        elif ex.leaf_kind[v] == LEAF_TOKEN:
            leaf_val.append(int(ex.leaf_val[v]))
        else:
            leaf_val.append(0)
    return {"cons": list(ex.cons), "leaf_kind": list(ex.leaf_kind), "leaf_val": leaf_val,
            "parent": list(ex.parent), "child": list(ex.child), "slot": list(ex.slot),
            "after": list(ex.after), "auto": [bool(a) for a in ex.auto]}


@dataclasses.dataclass(frozen=True)
class StubEnc:
    rows: torch.Tensor
    mem_block_mask: object = None


class GoldOracle:
    """`decode_tree` puts all mass on the gold choice of the node at each position — the node found
    by walking the canvas's own `parent_pos` / `child` from the root, as the real model must."""

    def __init__(self, golds, lay, *, causal=False):
        self.cfg = SimpleNamespace(causal=causal, slot_pack=False)
        self.golds, self.lay = golds, lay
        self.kids = []
        for g in golds:
            kids = {}
            for v in range(1, len(g["cons"])):
                kids[(g["parent"][v], g["child"][v])] = v
            self.kids.append(kids)
        self.calls = 0

    def encode(self, target, premise, *, target_mask, premise_len, premise_mask, **kw):
        return StubEnc(rows=target[:, 0].clone())

    def decode_tree(self, enc, tb):
        self.calls += 1
        k = K
        lay = self.lay
        b, n = tb["canvas"].shape
        out = torch.full((b, n, lay.v_out + k + lay.n_cons), -30.0)
        real, par, ch = (tb[key].tolist() for key in ("canvas_mask", "parent_pos", "child"))
        hot = []
        for i, r in enumerate(enc.rows.tolist()):
            g, kids = self.golds[r], self.kids[r]
            node = {}
            for p in range(n):
                if not real[i][p]:
                    continue
                pp = par[i][p]
                v = 0 if pp < 0 else kids[(node[pp], ch[i][p])]
                node[p] = v
                hot.append((i, p, (lay.v_out + k + g["cons"][v]) if g["cons"][v] >= 0
                            else g["leaf_val"][v]))
        if hot:
            ii, pp_, oo = zip(*hot)
            out[list(ii), list(pp_), list(oo)] = 30.0
        return out


class Uniform:
    """Every logit 0: only the legality and budget masks shape the tree."""

    def __init__(self, lay, *, causal=False):
        self.cfg = SimpleNamespace(causal=causal, slot_pack=False)
        self.lay = lay

    def encode(self, target, premise, **kw):
        return StubEnc(rows=target[:, 0].clone())

    def decode_tree(self, enc, tb):
        b, n = tb["canvas"].shape
        return torch.zeros((b, n, self.lay.v_out + K + self.lay.n_cons))


def batch_of(rows):
    b = len(rows)
    return {"target": torch.tensor([[r, 0] for r in rows]), "target_mask": torch.ones(b, 2, dtype=torch.bool),
            "premise": torch.zeros(b, K, 2, dtype=torch.long), "premise_len": torch.full((b, K), 2),
            "premise_mask": torch.ones(b, K, dtype=torch.bool)}


def sampler(world, policy, **kw):
    return TS.TreeSampler(world.vocab, world.lay, policy=policy, self_id=world.self_id, **kw)


# ── the gold oracle ────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("policy", TS.POLICIES)
@pytest.mark.parametrize("temperature", [0.7, 0.0])
def test_a_gold_oracle_is_reproduced_exactly_under_every_policy(world, policy, temperature):
    rows = list(range(len(world.exs)))
    model = GoldOracle(world.golds, world.lay, causal=policy == "preorder")
    res = sampler(world, policy, temperature=temperature).sample(model, batch_of(rows), seed=11)
    assert res.illegal == 0 and res.canvas_overflow == 0
    for i in rows:
        tr = res.trees[i]
        assert tr["status"] == "ok", (i, tr["status"])
        assert tr["tree"] == world.golds[i], i
        assert tr["n_nodes"] == world.exs[i].n_nodes
        assert tr["n_steps"] >= 1
        if policy in ("frontier-random", "sequential", "preorder"):
            assert tr["n_steps"] == world.exs[i].n_decisions          # one decision per step
    # `.y` is the training canvas of the gold tree, fully revealed
    for i in rows[:5]:
        f = C.features(C.reveal_all(world.exs[i], world.golds[i]["leaf_val"]), world.lay, k=K,
                       ln=1024, mask_id=1)
        assert res.y[i].tolist() == f["canvas"].tolist()


def test_parallel_takes_fewer_steps_than_one_per_step(world):
    rows = list(range(len(world.exs)))
    a = sampler(world, "parallel").sample(GoldOracle(world.golds, world.lay), batch_of(rows))
    s = sampler(world, "sequential").sample(GoldOracle(world.golds, world.lay), batch_of(rows))
    assert sum(t["n_steps"] for t in a.trees) < sum(t["n_steps"] for t in s.trees)
    assert a.steps_taken < s.steps_taken


def test_preorder_reads_the_shifted_canvas_and_needs_a_causal_model(world):
    from scmd.model.objective import ObjectiveError
    seen = []

    class Spy(GoldOracle):
        def decode_tree(self, enc, tb):
            seen.append(tb["canvas"].clone())
            return super().decode_tree(enc, tb)

    with pytest.raises(ObjectiveError):
        sampler(world, "preorder").sample(GoldOracle(world.golds, world.lay), batch_of([0]))
    with pytest.raises(ObjectiveError):
        sampler(world, "parallel").sample(GoldOracle(world.golds, world.lay, causal=True),
                                          batch_of([0]))
    sampler(world, "preorder").sample(Spy(world.golds, world.lay, causal=True), batch_of([0]))
    assert all(int(c[0, 0]) == TS.PROOF_ID for c in seen)       # bos first: the canvas is shifted


def test_preorder_reads_the_tree_ar_training_canvas_at_every_hole(world):
    """At every step, the positions up to and including the hole being decided carry exactly what
    `TreeArObjective` trains that position on: the shifted gold canvas and the gold structure
    (`canvas.ar_arrays` → `TreeArObjective.shifted`). Causality hides the rest."""
    from scmd.model.tree_objective import TreeArObjective
    seen = []

    class Spy(GoldOracle):
        def decode_tree(self, enc, tb):
            seen.append({key: val.clone() for key, val in tb.items()})
            return super().decode_tree(enc, tb)

    i = sorted(range(len(world.exs)), key=lambda j: world.exs[j].n_decisions)[-3]
    ex = world.exs[i]
    sampler(world, "preorder").sample(Spy(world.golds, world.lay, causal=True), batch_of([i]))
    assert len(seen) == ex.n_decisions
    ar = C.ar_arrays(ex, world.golds[i]["leaf_val"], world.lay, k=K, ln=ex.n_nodes, mask_id=TS.MASK_ID)
    sm = sampler(world, "preorder")
    want = sm._shift.shifted({key: torch.from_numpy(ar[key])[None] for key in
                              ("canvas", "canvas_mask", "depth", "child", "parent_cons", "slot",
                               "path", "parent_pos")})
    assert isinstance(sm._shift, TreeArObjective)
    decided = []
    for tb in seen:
        holes = (tb["canvas"][0] == TS.MASK_ID).nonzero()
        p = int(holes[0]) - 1 if len(holes) else int(tb["canvas_mask"][0].sum()) - 1
        decided.append(p)
        for key in ("canvas", "depth", "child", "parent_cons", "slot", "path", "parent_pos"):
            assert torch.equal(tb[key][0, :p + 1], want[key][0, :p + 1]), (key, p)
    # one decision per step, in pre-order, skipping exactly the auto nodes
    assert decided == [v for v in range(ex.n_nodes) if not ex.auto[v]]


# ── D19 ─────────────────────────────────────────────────────────────────────────────────────────────
def test_counter_uniform_is_a_pure_function_in_unit_interval():
    us = [TS.counter_uniform(5, d, s, n) for d in range(4) for s in range(4) for n in range(-1, 4)]
    assert all(0.0 <= u < 1.0 for u in us)
    assert len(set(us)) == len(us)
    assert TS.counter_uniform(5, 1, 2, 3) == TS.counter_uniform(5, 1, 2, 3)
    assert TS.counter_uniform(5, 1, 2, 3) != TS.counter_uniform(5, 1, 2, 3, salt=1)
    assert TS.counter_uniform(2 ** 63 - 1, 2 ** 40, 10 ** 6, 10 ** 6) < 1.0


def test_inverse_cdf_takes_only_positive_mass():
    p = torch.tensor([0.0, 0.25, 0.0, 0.75, 0.0], dtype=torch.float64)
    assert TS.inverse_cdf(p, 0.0) == 1 and TS.inverse_cdf(p, 0.2499) == 1
    assert TS.inverse_cdf(p, 0.25) == 3 and TS.inverse_cdf(p, 1.0 - 2 ** -53) == 3
    assert TS.inverse_cdf(p, 1.0) == 3                              # rounding up to the total
    with pytest.raises(TS.TreeSampleError):
        TS.inverse_cdf(torch.zeros(3, dtype=torch.float64), 0.5)


@pytest.mark.parametrize("policy", ["frontier-random", "parallel", "confidence-topq"])
def test_a_row_s_draw_does_not_depend_on_its_batch(world, policy):
    """The same (seed, draw index) gives the same tree alone, in a batch of 6 beside other targets,
    and in another position of the batch — with a model whose logits are a function of the row and
    the position's structure only."""
    sm = sampler(world, policy, ln=200, max_steps=60)
    rows = [3, 7, 3, 12, 3, 20]
    full = sm.sample(Uniform(world.lay), batch_of(rows), seed=99, draw_index=[0, 0, 1, 0, 2, 0])
    for j, (r, d) in enumerate(zip(rows, [0, 0, 1, 0, 2, 0])):
        alone = sm.sample(Uniform(world.lay), batch_of([r]), seed=99, draw_index=[d])
        assert alone.trees[0] == full.trees[j]
        assert alone.y[0].tolist() == full.y[j].tolist()
    assert full.trees[0] != full.trees[2] or full.trees[0] != full.trees[4]   # draws differ
    other = sm.sample(Uniform(world.lay), batch_of([3]), seed=100, draw_index=[0])
    assert other.trees[0] != full.trees[0]


def test_the_seed_defaults_to_the_generator_s_seed_and_leaves_it_untouched(world):
    sm = sampler(world, "parallel", ln=200, max_steps=40)
    g = torch.Generator().manual_seed(1234)
    state = g.get_state().clone()
    a = sm.sample(Uniform(world.lay), batch_of([4, 4]), generator=g)
    b = sm.sample(Uniform(world.lay), batch_of([4, 4]), seed=1234)
    assert a.trees == b.trees
    assert torch.equal(g.get_state(), state)


def test_sampling_draws_from_no_global_generator(world):
    """D19 and the inert rule: a draw consumes nothing from torch's, numpy's or `random`'s global
    state, so adding a tree draw to a job moves no other draw."""
    import random

    import numpy as np
    torch.manual_seed(5)
    random.seed(5)
    np.random.seed(5)
    states = (torch.get_rng_state().clone(), random.getstate(), np.random.get_state()[1].copy())
    sampler(world, "frontier-random", ln=80, max_steps=50).sample(Uniform(world.lay),
                                                                  batch_of([0, 1]), seed=3)
    assert torch.equal(torch.get_rng_state(), states[0])
    assert random.getstate() == states[1]
    assert (np.random.get_state()[1] == states[2]).all()


# ── the budget ────────────────────────────────────────────────────────────────────────────────────
def test_min_sizes_is_the_least_completion(world):
    """Brute force on the fixture grammar: grow every slot's least tree greedily from the tables,
    and check no legal one-level choice beats the table."""
    v = world.vocab
    ms = TS.min_sizes(v)
    hole, cons = ms.hole_min.tolist(), ms.cons_min
    for s in range(v.n_slots):
        best = 1 if v.allowed_leaf[s] else TS.INF
        for c in v.allowed_cons[s]:
            tot = 1
            for cs in v.expand(c, s):
                tot += int(cons[cs.slot, cs.auto]) if cs.auto >= 0 else hole[cs.slot]
            tot = min(tot, TS.INF)
            assert int(cons[s, c]) == tot
            best = min(best, tot)
        assert hole[s] == best
        for c in range(v.n_cons):
            if c not in v.allowed_cons[s]:
                assert int(cons[s, c]) == TS.INF
    root = v.slot_keys.index("<root>#")
    assert hole[root] < TS.INF


@pytest.mark.parametrize("policy", ["frontier-random", "parallel", "confidence-topq"])
def test_a_uniform_model_never_overflows_and_never_draws_illegal(world, policy):
    """No logit prefers anything: the canvas cap and legality are the masks' alone."""
    ln = 40
    sm = sampler(world, policy, ln=ln, max_steps=200)
    res = sm.sample(Uniform(world.lay), batch_of([0] * 16), seed=3, draw_index=range(16))
    assert res.illegal == 0 and res.canvas_overflow == 0
    v = world.vocab
    for t in res.trees:
        assert t["status"] in ("ok", "step_cap")
        assert t["n_nodes"] <= ln
        tr = t["tree"]
        for n in range(t["n_nodes"]):
            s = tr["slot"][n]
            if tr["cons"][n] >= 0:
                assert tr["cons"][n] in v.allowed_cons[s]
            elif tr["leaf_kind"][n]:
                assert tr["leaf_kind"][n] in v.allowed_leaf[s]
                x = tr["leaf_val"][n]
                if tr["leaf_kind"][n] == LEAF_TOKEN:
                    assert TS.N_SPECIAL <= x < world.lay.vocab_size and x != world.self_id
                else:
                    assert x == world.self_id or world.lay.vocab_size <= x < world.lay.v_out + K
    assert sum(t["status"] == "ok" for t in res.trees) > 0


class PointerHeavy(Uniform):
    """Pointers +8 at every position: a CONST-legal hole draws a pointer almost surely."""

    def decode_tree(self, enc, tb):
        out = super().decode_tree(enc, tb)
        out[..., self.lay.v_out:self.lay.v_out + K] = 8.0
        return out


def test_pointers_only_to_real_slots(world):
    b = batch_of([0] * 8)
    b["premise_mask"][:, 2:] = False
    res = sampler(world, "parallel", ln=60, max_steps=100).sample(PointerHeavy(world.lay), b,
                                                                   seed=8, draw_index=range(8))
    assert res.illegal == 0 and res.canvas_overflow == 0
    lo = world.lay.v_out
    vals = [x for t in res.trees for x, kd in zip(t["tree"]["leaf_val"], t["tree"]["leaf_kind"])
            if kd == LEAF_CONST]
    assert vals and all(x < lo + 2 for x in vals)


# ── the step cap ──────────────────────────────────────────────────────────────────────────────────
def test_the_step_cap_records_step_cap_and_fills_nothing(world):
    big = max(range(len(world.exs)), key=lambda i: world.exs[i].n_decisions)
    model = GoldOracle(world.golds, world.lay)
    res = sampler(world, "sequential", max_steps=3).sample(model, batch_of([big]))
    t = res.trees[0]
    assert t["status"] == "step_cap" and t["n_steps"] == 3 and res.steps_taken == 3
    holes = [n for n in range(t["n_nodes"]) if t["tree"]["cons"][n] < 0
             and t["tree"]["leaf_kind"][n] == 0]
    assert holes                                                      # left open, not filled
    assert (res.y[0] == TS.MASK_ID).sum() == len(holes)


def test_finished_rows_leave_the_decoder(world):
    small = min(range(len(world.exs)), key=lambda i: world.exs[i].n_decisions)
    big = max(range(len(world.exs)), key=lambda i: world.exs[i].n_decisions)
    model = GoldOracle(world.golds, world.lay)
    res = sampler(world, "sequential").sample(model, batch_of([small, big]))
    assert res.decoded_rows == world.exs[small].n_decisions + world.exs[big].n_decisions
    assert [t["status"] for t in res.trees] == ["ok", "ok"]


def test_construction_refusals(world):
    with pytest.raises(TS.TreeSampleError):
        sampler(world, "nope")
    with pytest.raises(TS.TreeSampleError):
        TS.TreeSampler(world.vocab, dataclasses.replace(world.lay, n_cons=world.lay.n_cons + 1))
    with pytest.raises(TS.TreeSampleError):
        sampler(world, "parallel", ln=1)
    with pytest.raises(TS.TreeSampleError):
        sampler(world, "parallel").sample(Uniform(world.lay), batch_of([0]), bogus=1)


def test_id_classes_follow_the_stage_2_ruling(world):
    tok, con = TS.id_classes(world.lay, self_id=8)
    assert not any(tok[:8]) and not any(con[:8])
    assert con[8] and not tok[8]
    assert all(tok[9:world.lay.vocab_size]) and not any(con[9:world.lay.vocab_size])
    assert all(con[world.lay.vocab_size:]) and not any(tok[world.lay.vocab_size:])


def test_tree_sha_is_canonical():
    a = {"cons": [1, -1], "leaf_kind": [0, 1], "auto": [False, True]}
    b = dict(reversed(list(a.items())))
    assert TS.tree_sha(a) == TS.tree_sha(b) and len(TS.tree_sha(a)) == 64
    assert TS.tree_sha(a) != TS.tree_sha({**a, "cons": [1, -2]})
