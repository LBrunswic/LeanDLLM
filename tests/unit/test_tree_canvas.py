"""The tree canvas's estimator, checked exactly — and checked to FAIL when it is wrong.

THE NEGATIVE CONTROLS ARE THE POINT OF THIS FILE
────────────────────────────────────────────────
`doc/tree-train/workload-2026-10-12.md` §3 claims that drawing m ~ U{0…n−1}, running π for m steps
and scoring every available hole at weight n·π(v|S) is exact for ANY Markov π:

    E_S[ Σ_{v∈A(S)} n·π(v|S)·ℓ_v ] = Σ_v ℓ_v            (ℓ context-independent)

An identity that holds for every π is cheap to satisfy by accident, so each positive check here is
paired with a wrong estimator that must miss: the forward π differing from the weight π; the series
bug (a parallel component sized by its first part only — `rem` where `unit` belongs); and uniform
weights. And `extension` is checked against an ORACLE that shares no code with `canvas`: brute-force
linear-extension counting over the precedence relation written down from `types.py`'s definitions.

`cpu` tier: the Monte Carlo half (1e5 draws per policy through `sample_state` + `weights`, within
2%) and a wider exact sweep.
"""

from __future__ import annotations

import os
import random
import subprocess
import sys
from functools import lru_cache

import pytest

from scmd.common.rng import derive
from scmd.data.tree import canvas as C
from scmd.data.tree import synth
from scmd.data.tree.types import MAX_CHILD, PATH_LEN, POLICIES, TreeContractError

TOL = 1e-12
#: the trees every exact test runs over: two designed shapes and random ones with chains, branching
#: chains and auto nodes (some carrying `after`). Seeds, not fixtures: `synth.random_tree(seed)`.
DESIGNED = (synth.designed_series_parallel, synth.designed_tactic_block)
RANDOM_SEEDS = tuple(range(40))


def _trees(seeds=RANDOM_SEEDS, **kw):
    kw = {"p_leaf": 0.4, "max_decisions": 8, **kw}
    out = [f() for f in DESIGNED]
    for s in seeds:
        out.append(synth.random_tree(s, **kw))
    return out


# ══ the oracle — written from types.py's definitions, sharing no code with canvas ════════════════
class Oracle:
    """Decisions, their predecessor sets, and linear-extension counts by memoised enumeration.

    `pred(v)` = the nearest non-auto ancestor (an auto node is revealed with its parent, so a child
    of an auto node waits for whoever reveals it), plus — for a non-auto v with `after[v] = u` —
    every decision in subtree(u). That is the relation `types.py` states, with `canvas`'s "auto
    wins" rule for an auto node's `after`.
    """

    def __init__(self, ex):
        self.ex = ex
        n = ex.n_nodes
        self.dec = [v for v in range(n) if not ex.auto[v]]
        self.bit = {v: 1 << j for j, v in enumerate(self.dec)}
        kids = [[] for _ in range(n)]
        for v in range(1, n):
            kids[ex.parent[v]].append(v)

        def sub(u):
            out, st = [], [u]
            while st:
                x = st.pop()
                out.append(x)
                st.extend(kids[x])
            return out

        self.pred = {}
        for v in self.dec:
            m = 0
            p = ex.parent[v]
            while p >= 0 and ex.auto[p]:
                p = ex.parent[p]
            if p >= 0:
                m |= self.bit[p]
            if ex.after[v] >= 0:
                for x in sub(ex.after[v]):
                    if not ex.auto[x]:
                        m |= self.bit[x]
            self.pred[v] = m
        self.full = (1 << len(self.dec)) - 1
        self.L = lru_cache(maxsize=None)(self._L)

    def avail(self, mask):
        return [v for v in self.dec
                if not mask & self.bit[v] and (self.pred[v] & mask) == self.pred[v]]

    def _L(self, mask):
        if mask == self.full:
            return 1
        return sum(self.L(mask | self.bit[v]) for v in self.avail(mask))

    def pi_ext(self, mask):
        tot = self.L(mask)
        return {v: self.L(mask | self.bit[v]) / tot for v in self.avail(mask)}

    def state(self, mask, ids):
        """The canvas state for a revealed-decision mask, built through `canvas.reveal` in pre-order
        (ascending index is a linear extension of every order ideal of a gold tree)."""
        t = C.from_example(self.ex, ids)
        for v in self.dec:
            if mask & self.bit[v]:
                C.reveal(t, v)
        return t


def _ideals(o):
    seen, todo = {0}, [0]
    while todo:
        m = todo.pop()
        for v in o.avail(m):
            m2 = m | o.bit[v]
            if m2 not in seen:
                seen.add(m2)
                todo.append(m2)
    return sorted(seen)


# ══ π functions used as forward / weight laws in the exact enumeration ═══════════════════════════
def _canvas_pi(policy):
    def f(o, mask, t):
        return C.weights(t, 1, policy)
    return f


def _oracle_pi(o, mask, t):
    return o.pi_ext(mask)


def _series_bug_pi(o, mask, t):
    """The tempting wrong `extension`: a parallel split sized by each component's FIRST part only
    (`rem`, the subtree), not its whole remaining size (`unit`, the series remainder included)."""
    rem, unit = C._sizes(t)
    akids = [[] for _ in range(t.n_nodes)]
    for v in range(t.n_nodes):
        u = C._eff_after(t, v)
        if u >= 0:
            akids[u].append(v)

    def first(r):  # the first non-empty part of unit(r)
        return rem[r] if rem[r] > 0 else sum(first(w) for w in akids[r] if unit[w] > 0)

    out = {}
    for v in C.available(t):
        p, a = 1.0, v
        while t.parent[a] >= 0:
            x = t.parent[a]
            # the component of x's block containing a: walk a's chain up to its root
            r = a
            chain = [a]
            while C._eff_after(t, r) >= 0:
                r = t.after[r]
                chain.append(r)
            roots = [c for c in range(t.n_nodes) if t.parent[c] == x and C._eff_after(t, c) < 0
                     and unit[c] > 0]
            p *= first(r) / sum(first(c) for c in roots)
            for lo, hi in zip(chain[1:], chain[:-1]):  # inside the chain: parallel akids of lo
                live = [w for w in akids[lo] if unit[w] > 0]
                p *= first(hi) / sum(first(w) for w in live)
            a = x
        out[v] = p
    return out


def _uniform_w(o, mask, t):
    """Weight 1 per available hole — "score the frontier, no n·π"."""
    return {v: 1.0 for v in C.available(t)}


def _exact(ex, ids, ell, forward, weight, *, scale_n=True):
    """Σ_m (1/n) Σ_S P_m(S) Σ_v n·w(v|S)·ℓ_v, with P_m from running `forward` from the empty state.
    `weight` returns π (scaled by n here) or, with `scale_n=False`, the raw weight."""
    o = Oracle(ex)
    n = len(o.dec)
    dist = {0: 1.0}
    total = 0.0
    for _m in range(n):
        nxt: dict[int, float] = {}
        for mask, pm in dist.items():
            t = o.state(mask, ids)
            w = weight(o, mask, t)
            total += pm / n * sum((n if scale_n else 1) * w[v] * ell[v] for v in w)
            for v, q in forward(o, mask, t).items():
                if q > 0:
                    nxt[mask | o.bit[v]] = nxt.get(mask | o.bit[v], 0.0) + pm * q
        dist = nxt
    return total


def _ell(ex, seed):
    r = random.Random(seed)
    return {v: r.uniform(0.2, 3.0) for v in range(ex.n_nodes) if not ex.auto[v]}


# ══ import discipline and RNG discipline ═════════════════════════════════════════════════════════
def test_importing_canvas_pulls_in_neither_torch_nor_numpy():
    code = ("import sys, scmd.data.tree.canvas, scmd.data.tree.synth; "
            "bad = [m for m in ('torch', 'numpy') if m in sys.modules]; "
            "assert not bad, bad")
    env = dict(os.environ, PYTHONNOUSERSITE="1")
    subprocess.run([sys.executable, "-c", code], check=True, env=env)


def test_sample_state_draws_from_its_rng_only_and_is_bitwise_reproducible():
    ex, ids = synth.designed_tactic_block()
    g_state = random.getstate()
    for policy in POLICIES:
        for i in range(30):
            a, ma = C.sample_state(ex, ids, policy, C.state_rng(7, 3, i))
            b, mb = C.sample_state(ex, ids, policy, random.Random(derive("tree/state", 7, 3, i)))
            assert (ma, a.revealed) == (mb, b.revealed)
    assert random.getstate() == g_state, "a global RNG was drawn from"


def test_state_rng_is_keyed_by_seed_epoch_and_index():
    ex, ids = synth.designed_tactic_block()

    def run(seed, epoch):
        return [tuple(C.sample_state(ex, ids, "frontier", C.state_rng(seed, epoch, i))[0].revealed)
                for i in range(40)]
    assert run(1, 0) == run(1, 0)
    assert run(1, 0) != run(1, 1)
    assert run(1, 0) != run(2, 0)


# ══ the structure ════════════════════════════════════════════════════════════════════════════════
def test_available_is_the_oracles_minimal_set_on_every_ideal():
    n_after = n_auto_after = 0
    for ex, ids in _trees():
        o = Oracle(ex)
        n_after += any(a >= 0 for a in ex.after)
        n_auto_after += any(a >= 0 and au for a, au in zip(ex.after, ex.auto))
        for mask in _ideals(o):
            t = o.state(mask, ids)
            assert C.available(t) == o.avail(mask)
            assert set(C.available(t)) <= set(C.open_holes(t))
    assert n_after >= 10 and n_auto_after >= 1, "the random trees no longer exercise `after`"


def test_reveal_refuses_an_unavailable_node_and_closes_over_autos():
    ex, ids = synth.designed_tactic_block()
    t = C.from_example(ex, ids)
    with pytest.raises(TreeContractError):
        C.reveal(t, 1)  # parent unrevealed
    C.reveal(t, 0)
    chained = [v for v in range(ex.n_nodes) if ex.after[v] >= 0 and ex.parent[v] == 0]
    with pytest.raises(TreeContractError):
        C.reveal(t, chained[0])  # its predecessor's subtree is not complete
    mid = next(v for v in range(ex.n_nodes) if ex.cons[v] == 2)
    auto = next(v for v in range(ex.n_nodes) if ex.auto[v])
    assert ex.parent[auto] == mid
    for v in (1, 2, 3, mid):
        C.reveal(t, v)
    assert t.revealed[auto], "an auto child is revealed with its parent"


def test_engine_matches_the_from_scratch_definitions_step_by_step():
    for ex, ids in _trees():
        for policy in POLICIES:
            rng = random.Random(derive("engine", ex.i, policy))
            t = C.from_example(ex, ids)
            eng = C._Engine(t)
            for _ in range(ex.n_decisions):
                assert eng.avail == C.available(t)
                assert (eng.rem, eng.unit) == C._sizes(t)
                eng.reveal(eng.pick(policy, rng))
            assert all(t.revealed) and eng.avail == []


class _ScriptRng:
    """A `random.Random` stand-in that replays a script of `randrange` outcomes and records which
    call ran past it — so every branch of a sampler can be enumerated with its exact probability."""

    def __init__(self, script):
        self.script, self.i, self.need = list(script), 0, None

    def randrange(self, n):
        if self.i < len(self.script):
            self.i += 1
            return self.script[self.i - 1]
        self.need = n
        raise LookupError


def _engine_pick_law(t, policy):
    law: dict[int, float] = {}
    todo = [((), 1.0)]
    while todo:
        script, p = todo.pop()
        eng = C._Engine(C.PartialTree(**{**t.__dict__, "revealed": list(t.revealed),
                                         "meta": dict(t.meta)}))
        rng = _ScriptRng(script)
        try:
            v = eng.pick(policy, rng)
        except LookupError:
            todo.extend(((*script, j), p / rng.need) for j in range(rng.need))
            continue
        law[v] = law.get(v, 0.0) + p
    return law


def test_the_engines_draw_law_is_exactly_policy_prob():
    """`sample_state` does not call `policy_prob`; it descends the decomposition. This enumerates
    every `randrange` outcome of that descent and checks its law IS π, on every ideal."""
    for ex, ids in _trees(RANDOM_SEEDS[:15]):
        o = Oracle(ex)
        for mask in _ideals(o):
            if mask == o.full:
                continue
            t = o.state(mask, ids)
            for policy in POLICIES:
                law = _engine_pick_law(t, policy)
                want = {v: q for v, q in C.weights(t, 1, policy).items() if q > 0}
                assert law.keys() == want.keys()
                for v in want:
                    assert abs(law[v] - want[v]) < TOL


# ══ π ════════════════════════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("policy", POLICIES)
def test_pi_is_a_distribution_over_the_available_set(policy):
    for ex, ids in _trees():
        o = Oracle(ex)
        for mask in _ideals(o):
            t = o.state(mask, ids)
            pi = C.weights(t, 1, policy)
            assert sorted(pi) == C.available(t)
            if pi:
                assert abs(sum(pi.values()) - 1.0) < TOL
            for v in pi:
                assert C.policy_prob(t, v, policy) == pi[v]
            for v in range(ex.n_nodes):
                if v not in pi:
                    assert C.policy_prob(t, v, policy) == 0.0


def test_extension_is_the_uniform_linear_extension_law():
    """π_ext(v|S) = #(linear extensions of the rest starting with v) / #(all), by brute force."""
    for ex, ids in _trees():
        o = Oracle(ex)
        for mask in _ideals(o):
            t = o.state(mask, ids)
            want = o.pi_ext(mask)
            got = C.weights(t, 1, "extension")
            assert got.keys() == want.keys()
            for v in want:
                assert abs(got[v] - want[v]) < TOL, (ex.i, mask, v)


def test_extension_is_h_over_n_on_a_forest():
    ex, ids = synth.build({"cons": 0, "kids": [
        {"cons": 1, "kids": [{"leaf": 1}, {"leaf": 2}, {"cons": 2, "kids": [{"leaf": 3}]}]},
        {"leaf": 4}]})
    t = C.from_example(ex, ids)
    C.reveal(t, 0)
    rem, _ = C._sizes(t)
    for v, p in C.weights(t, 1, "extension").items():
        assert p == rem[v] / rem[0]


def test_the_series_bug_is_not_the_extension_law():
    ex, ids = synth.designed_series_parallel()
    o = Oracle(ex)
    t = o.state(o.bit[0], ids)
    a, c = 1, ex.n_nodes - 1
    assert o.pi_ext(o.bit[0]) == pytest.approx({a: 0.75, c: 0.25}, abs=TOL)
    assert C.weights(t, 1, "extension") == pytest.approx({a: 0.75, c: 0.25}, abs=TOL)
    assert _series_bug_pi(o, o.bit[0], t) == pytest.approx({a: 2 / 3, c: 1 / 3}, abs=TOL)


def test_preorder_on_a_grown_tree_follows_preorder_not_creation_order():
    """On a grown tree index = creation order: node 3 (a child of 1) was created after 2, but sits
    before 2 in pre-order; `preorder` must pick it, and `extension` must refuse a grown tree."""
    t = C.PartialTree(cons=[0, 1, -1, -1], leaf_kind=[0, 0, 0, 0], leaf_val=[0, 0, 0, 0],
                      parent=[-1, 0, 0, 1], child=[0, 0, 1, 0], slot=[0, 0, 1, 1],
                      after=[-1, -1, -1, -1], auto=[False] * 4,
                      revealed=[True, True, False, False])
    assert C.available(t) == [2, 3]
    assert C.policy_prob(t, 3, "preorder") == 1.0 and C.policy_prob(t, 2, "preorder") == 0.0
    assert C.policy_prob(t, 2, "frontier") == 0.5
    assert C.canvas_nodes(t) == [0, 1, 3, 2]
    with pytest.raises(TreeContractError, match="TRAINING-only"):
        C.policy_prob(t, 2, "extension")


# ══ the identity, exactly ════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("policy", POLICIES)
def test_identity_is_exact_for_every_policy(policy):
    for ex, ids in _trees():
        ell = _ell(ex, ex.i)
        got = _exact(ex, ids, ell, _canvas_pi(policy), _canvas_pi(policy))
        assert abs(got - sum(ell.values())) < TOL * max(1.0, sum(ell.values())), (ex.i, policy)


def test_identity_holds_for_the_oracle_extension_with_canvas_weights():
    """Forward = the brute-force uniform-linear-extension law, weights = `canvas`'s closed form:
    exact only because the two are the same law."""
    for ex, ids in _trees():
        ell = _ell(ex, ex.i)
        got = _exact(ex, ids, ell, _oracle_pi, _canvas_pi("extension"))
        assert abs(got - sum(ell.values())) < TOL * sum(ell.values())


NEGATIVE = {
    "forward frontier, weights extension": (_canvas_pi("frontier"), _canvas_pi("extension"), True),
    "forward extension, weights frontier": (_canvas_pi("extension"), _canvas_pi("frontier"), True),
    "forward preorder, weights frontier": (_canvas_pi("preorder"), _canvas_pi("frontier"), True),
    "forward oracle extension, weights series bug": (_oracle_pi, _series_bug_pi, True),
    "forward frontier, uniform weights": (_canvas_pi("frontier"), _uniform_w, False),
}


@pytest.mark.parametrize("name", list(NEGATIVE))
def test_negative_control_fails_the_identity(name):
    fwd, wgt, scale = NEGATIVE[name]
    ex, ids = synth.designed_series_parallel()
    ell = _ell(ex, 0)
    got = _exact(ex, ids, ell, fwd, wgt, scale_n=scale)
    assert abs(got - sum(ell.values())) > 1e-3 * sum(ell.values()), (name, got)
    # and it is not one unlucky tree: it misses on most of the random population that has the
    # structure it needs (a parallel split; for the series bug, a chain beside it)
    misses = sum(abs(_exact(e, i, _ell(e, e.i), fwd, wgt, scale_n=scale) - sum(_ell(e, e.i).values()))
                 > 1e-6 for e, i in _trees(RANDOM_SEEDS[:20]))
    assert misses >= 3, (name, misses)


# ══ the identity, by Monte Carlo through sample_state + weights (cpu tier) ═══════════════════════
def _mc(ex, ids, ell, policy, draws, weight_fn=None):
    n = ex.n_decisions
    acc = 0.0
    for i in range(draws):
        t, _m = C.sample_state(ex, ids, policy, C.state_rng("mc", 0, i))
        w = C.weights(t, n, policy) if weight_fn is None else weight_fn(t)
        acc += sum(w[v] * ell[v] for v in w)
    return acc / draws


@pytest.mark.cpu_int
@pytest.mark.parametrize("policy", POLICIES)
def test_monte_carlo_identity_within_two_percent_at_1e5_draws(policy):
    ex, ids = synth.designed_tactic_block()
    ell = _ell(ex, 11)
    est = _mc(ex, ids, ell, policy, 100_000)
    assert abs(est / sum(ell.values()) - 1.0) < 0.02


@pytest.mark.cpu_int
def test_monte_carlo_resolves_the_uniform_weights_control():
    """The 2% bound is only evidence if a wrong estimator lands outside it at the same draw count."""
    ex, ids = synth.designed_tactic_block()
    ell = _ell(ex, 11)
    est = _mc(ex, ids, ell, "frontier", 100_000,
              weight_fn=lambda t: {v: 1.0 for v in C.available(t)})
    assert abs(est / sum(ell.values()) - 1.0) > 0.05


@pytest.mark.cpu_int
@pytest.mark.parametrize("policy", POLICIES)
def test_identity_is_exact_over_a_wider_random_population(policy):
    for ex, ids in _trees(range(40, 440), max_decisions=9, max_nodes=16, p_leaf=0.5):
        ell = _ell(ex, ex.i)
        got = _exact(ex, ids, ell, _canvas_pi(policy), _canvas_pi(policy))
        assert abs(got - sum(ell.values())) < TOL * max(1.0, sum(ell.values()))


# ══ features ═════════════════════════════════════════════════════════════════════════════════════
def _state_after(ex, ids, nodes):
    t = C.from_example(ex, ids)
    for v in nodes:
        C.reveal(t, v)
    return t


def test_features_layout_on_a_designed_state():
    ex, ids = synth.designed_tactic_block()
    lay = synth.LAYOUT
    t = _state_after(ex, ids, [0, 1])  # root, then the first chain step (cons 1)
    f = C.features(t, lay, k=synth.K, ln=12, mask_id=99, pad_id=0)
    nodes = C.canvas_nodes(t)
    assert nodes == sorted(nodes)  # gold tree: pre-order is index order
    assert nodes == [0, 1, 2, 3] + [v for v in range(4, ex.n_nodes) if ex.parent[v] == 0]
    L = len(nodes)
    assert list(f["node_of_pos"][:L]) == nodes and (f["node_of_pos"][L:] == -1).all()
    assert f["canvas_mask"][:L].all() and not f["canvas_mask"][L:].any()
    for p, v in enumerate(nodes):
        if t.revealed[v]:
            assert f["canvas"][p] == lay.cons_base + ex.cons[v]
        else:
            assert f["canvas"][p] == 99
        par = ex.parent[v]
        assert f["parent_pos"][p] == (nodes.index(par) if par >= 0 else -1)
        assert f["parent_cons"][p] == (ex.cons[par] + 1 if par >= 0 else 0)
        assert f["slot"][p] == ex.slot[v]
    # path: nearest branch first, +1, zero beyond the root
    p2 = nodes.index(2)
    assert list(f["path"][p2][:3]) == [ex.child[2] + 1, ex.child[1] + 1, 0]
    assert (f["path"][0] == 0).all() and f["depth"][p2] == 2
    assert (f["canvas"][L:] == 0).all() and (f["parent_pos"][L:] == -1).all()
    assert (f["target_id"] == C.IGNORE_ID).all() and (f["weight"] == 0).all()
    assert f["path"].shape == (12, PATH_LEN)


def test_features_never_read_a_hidden_nodes_gold():
    """Change every hidden node's content (constructor, leaf id): the arrays of a state must not
    move. (A hidden node's own subtree is never on the canvas, by `canvas_nodes`.)"""
    ex, ids = synth.designed_tactic_block()
    rng = random.Random(0)
    for _ in range(40):
        t, _m = C.sample_state(ex, ids, "frontier", random.Random(rng.random()))
        f = C.features(t, synth.LAYOUT, k=synth.K, ln=16, mask_id=99)
        t2 = C.PartialTree(**{**t.__dict__, "cons": list(t.cons), "leaf_val": list(t.leaf_val),
                              "meta": dict(t.meta)})
        for v in range(t.n_nodes):
            if not t.revealed[v]:
                t2.leaf_val[v] = 9 - t2.leaf_val[v] % 10
                if t2.cons[v] >= 0:
                    t2.cons[v] = (t2.cons[v] + 1) % synth.LAYOUT.n_cons
        f2 = C.features(t2, synth.LAYOUT, k=synth.K, ln=16, mask_id=99)
        for key in f:
            assert (f[key] == f2[key]).all(), key


def test_features_clamp_and_refuse_overflow():
    deep = {"leaf": 1}
    for _ in range(70):
        deep = {"cons": 0, "kids": [deep]}
    ex, ids = synth.build(deep)
    t = C.reveal_all(ex, ids)
    f = C.features(t, synth.LAYOUT, k=synth.K, ln=80, mask_id=99)
    assert f["depth"].max() == 63
    wide, wids = synth.build({"cons": 0, "kids": [{"leaf": 1}] * 100})
    f = C.features(C.reveal_all(wide, wids), synth.LAYOUT, k=synth.K, ln=128, mask_id=99)
    assert f["child"].max() == MAX_CHILD - 1 and f["path"][:, 0].max() == MAX_CHILD
    with pytest.raises(TreeContractError, match="exceeds ln"):
        C.features(t, synth.LAYOUT, k=synth.K, ln=10, mask_id=99)


def test_draw_arrays_scores_exactly_the_available_holes_and_weights_sum_to_n():
    lay = synth.LAYOUT
    for ex, ids in _trees(RANDOM_SEEDS[:20]):
        n = ex.n_decisions
        for policy in POLICIES:
            for i in range(10):
                d = C.draw_arrays(ex, ids, lay, policy=policy, rng=C.state_rng(3, 0, i),
                                  k=synth.K, ln=24, mask_id=99)
                t, m = C.sample_state(ex, ids, policy, C.state_rng(3, 0, i))
                assert int(d["tree_m"]) == m and int(d["tree_n"]) == n
                assert d["tree_policy"] == POLICIES.index(policy)
                scored = d["weight"] > 0
                assert abs(float(d["weight"].sum()) - n) < 1e-5
                assert ((d["target_id"] >= 0) == scored).all()
                assert (d["canvas"][scored] == 99).all()
                want = {v for v, q in C.weights(t, n, policy).items() if q > 0}
                assert set(d["node_of_pos"][scored].tolist()) == want
                for p in scored.nonzero()[0]:
                    v = int(d["node_of_pos"][p])
                    gold = (lay.cons_output(ex.cons[v], synth.K) if ex.cons[v] >= 0 else ids[v])
                    assert d["target_id"][p] == gold


def test_ar_arrays_score_every_decision_once():
    lay = synth.LAYOUT
    for ex, ids in _trees(RANDOM_SEEDS[:20]):
        d = C.ar_arrays(ex, ids, lay, k=synth.K, ln=24, mask_id=99)
        L = ex.n_nodes
        assert list(d["node_of_pos"][:L]) == list(range(L))
        assert not (d["canvas"][:L] == 99).any()
        assert (d["weight"][:L] == [0.0 if a else 1.0 for a in ex.auto]).all()
        assert int(d["weight"].sum()) == ex.n_decisions


# ══ legality ═════════════════════════════════════════════════════════════════════════════════════
def test_legal_mask_follows_the_tables():
    torch = pytest.importorskip("torch")
    lay, k = synth.LAYOUT, synth.K
    tables = C.legal_tables(synth.VOCAB, lay, synth.TOKEN_CLASS, synth.CONST_CLASS)
    slot = torch.tensor([[synth.SLOT_NODE, synth.SLOT_TOKEN], [synth.SLOT_CONST, synth.SLOT_ANY]])
    m = C.legal_mask(slot, tables, lay, k)
    assert m.shape == (2, 2, lay.v_out + k + lay.n_cons) and m.dtype == torch.bool
    V, vo = lay.vocab_size, lay.v_out
    node, tok, const, anyy = m[0, 0], m[0, 1], m[1, 0], m[1, 1]
    assert not node[:vo + k].any() and node[vo + k:].all()
    assert tok[:V].all() and not tok[V:].any()
    assert not const[:V].any() and const[V:vo + k].all() and not const[vo + k:].any()
    assert anyy.all()
    flat = C.legal_mask(slot.reshape(-1), tables, lay, k)
    assert torch.equal(flat, m.reshape(4, -1))


def test_every_synthetic_gold_is_legal_at_its_slot():
    torch = pytest.importorskip("torch")
    lay, k = synth.LAYOUT, synth.K
    tables = C.legal_tables(synth.VOCAB, lay, synth.TOKEN_CLASS, synth.CONST_CLASS)
    for ex, ids in _trees():
        t = C.reveal_all(ex, ids)
        slot = torch.tensor(list(ex.slot))
        m = C.legal_mask(slot, tables, lay, k)
        for v in range(ex.n_nodes):
            assert m[v, C.gold_output(t, v, lay, k)]
