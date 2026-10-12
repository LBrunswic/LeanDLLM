"""`TreeMdlmObjective` / `TreeArObjective` on a stub model: the estimator identity through the SHIPPED
objective, the contract with `objective.LossTerms`, and what each arm refuses.

`test_tree_canvas.py` proves the identity on `canvas`'s own functions; this file proves it survives
the trip through the batch, the gather, the legality mask and `_terms_from_positions` — the path a
training step takes. The stub's logits at a position depend only on the NODE there (read from the
test-only `node_of_pos` key), so its per-node loss ℓ_v is context-independent and the expectation
over states has the closed form Σ_v ℓ_v.
"""

from __future__ import annotations

import random
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

from scmd.data.tree import canvas as C  # noqa: E402
from scmd.data.tree import synth  # noqa: E402
from scmd.data.tree.types import POLICIES, TREE_BATCH_KEYS  # noqa: E402
from scmd.model.objective import N_T_BUCKETS, LossTerms, ObjectiveError  # noqa: E402
from scmd.model.tree_objective import TreeArObjective, TreeMdlmObjective  # noqa: E402

LAY, K = synth.LAYOUT, synth.K
W = LAY.v_out + K + LAY.n_cons
MASK = 99
LN = 24
TABLES = C.legal_tables(synth.VOCAB, LAY, synth.TOKEN_CLASS, synth.CONST_CLASS)


class StubModel:
    """`encode` → a sentinel; `decode_tree` → `table[b, node_of_pos]`, a fixed per-node row."""

    def __init__(self, tables, *, causal=False):
        self.cfg = SimpleNamespace(causal=causal, slot_pack=False)
        self.tables = tables  # list over batch rows of (n_nodes, W) tensors
        self.seen = []

    def encode(self, target, premise, *, target_mask, premise_len, premise_mask, **kw):
        return SimpleNamespace(target=target)

    def decode_tree(self, enc, batch):
        self.seen.append(batch)
        nop = batch["node_of_pos"]
        out = torch.zeros((nop.shape[0], nop.shape[1], W))
        for b in range(nop.shape[0]):
            for p in range(nop.shape[1]):
                v = int(nop[b, p])
                if v >= 0:
                    out[b, p] = self.tables[b][v]
                else:
                    out[b, p] = float("nan")  # a pad row: must never reach the loss
        return out.requires_grad_(True)


def collate(rows):
    """Stack per-example arrays (as `collate_tree` will) plus a minimal encoder half."""
    import numpy as np
    out = {key: torch.as_tensor(np.stack([r[key] for r in rows])) for key in rows[0]}
    b = len(rows)
    out.update(target=torch.zeros((b, 4), dtype=torch.long),
               target_mask=torch.ones((b, 4), dtype=torch.bool),
               premise=torch.zeros((b, K, 5), dtype=torch.long),
               premise_len=torch.full((b, K), 5, dtype=torch.long),
               premise_mask=torch.ones((b, K), dtype=torch.bool))
    return out


def node_table(ex, seed):
    g = torch.Generator().manual_seed(seed)
    return torch.randn((ex.n_nodes, W), generator=g, dtype=torch.float32) * 2.0


def ell(ex, ids, table):
    """ℓ_v: the masked cross-entropy of node v's fixed row at its gold — computed here directly."""
    t = C.reveal_all(ex, ids)
    out = {}
    for v in range(ex.n_nodes):
        if ex.auto[v]:
            continue
        legal = C.legal_mask(torch.tensor([ex.slot[v]]), TABLES, LAY, K)[0]
        row = table[v].double().masked_fill(~legal, float("-inf"))
        out[v] = float(-torch.log_softmax(row, -1)[C.gold_output(t, v, LAY, K)])
    return out


def state_rows(ex, ids, policy):
    """Every reachable state under `policy`, as `(P(S)/n, state, arrays)` triples."""
    n = ex.n_decisions
    dist = {(): 1.0}
    out = []
    for _m in range(n):
        nxt = {}
        for seq, pm in dist.items():
            t = C.from_example(ex, ids)
            for v in seq:
                C.reveal(t, v)
            arr = C.features(t, LAY, k=K, ln=LN, mask_id=MASK)
            arr["target_id"], arr["weight"] = C.score(t, arr["node_of_pos"], n=n, policy=policy,
                                                      layout=LAY, k=K)
            arr["tree_t"] = (n - len(seq)) / n
            out.append((pm / n, t, arr))
            for v, q in C.weights(t, 1, policy).items():
                if q > 0:
                    key = tuple(sorted((*seq, v)))
                    nxt[key] = nxt.get(key, 0.0) + pm * q
        dist = nxt
    return out


TREES = [synth.designed_series_parallel(), synth.designed_tactic_block(),
         *(synth.random_tree(s, max_decisions=7) for s in range(6))]


@pytest.mark.parametrize("policy", ["frontier", "extension"])
def test_identity_through_the_shipped_objective(policy):
    obj = TreeMdlmObjective(layout=LAY, tables=TABLES, policy=policy, mask_id=MASK)
    for j, (ex, ids) in enumerate(TREES):
        table = node_table(ex, j)
        want = sum(ell(ex, ids, table).values())
        got = 0.0
        for p, _t, arr in state_rows(ex, ids, policy):
            batch = collate([arr])
            lt = obj.terms(StubModel([table]), batch)
            assert isinstance(lt, LossTerms)
            lt.check()
            assert abs(lt.denom - ex.n_decisions) < 1e-4  # the weights of a state sum to n
            assert lt.n_masked == int((arr["weight"] > 0).sum())
            got += p * float(lt.loss_sum.detach())
        assert abs(got - want) < 1e-5 * want, (j, policy, got, want)


def test_negative_control_weights_from_the_other_policy_miss():
    ex, ids = synth.designed_series_parallel()
    table = node_table(ex, 0)
    want = sum(ell(ex, ids, table).values())
    obj = TreeMdlmObjective(layout=LAY, tables=TABLES, policy="extension", mask_id=MASK)
    got = 0.0
    for p, t, arr in state_rows(ex, ids, "frontier"):  # states drawn under frontier …
        t_arr = dict(arr)  # … weighted under extension
        t_arr["target_id"], t_arr["weight"] = C.score(t, arr["node_of_pos"], n=ex.n_decisions,
                                                      policy="extension", layout=LAY, k=K)
        got += p * float(obj.terms(StubModel([table]), collate([t_arr])).loss_sum.detach())
    assert abs(got - want) > 1e-3 * want


def test_a_batch_drawn_under_another_policy_is_refused():
    ex, ids = synth.designed_tactic_block()
    arr = C.draw_arrays(ex, ids, LAY, policy="frontier", rng=C.state_rng(0, 0, 1), k=K, ln=LN,
                        mask_id=MASK)
    obj = TreeMdlmObjective(layout=LAY, tables=TABLES, policy="extension", mask_id=MASK)
    with pytest.raises(ObjectiveError, match="forward π ≠ weight π"):
        obj.terms(StubModel([node_table(ex, 0)]), collate([arr]))


def test_tree_ar_scores_every_decision_once_and_sums_to_the_closed_form():
    obj = TreeArObjective(layout=LAY, tables=TABLES, mask_id=MASK)
    rows, tabs, want, n = [], [], 0.0, 0
    for j, (ex, ids) in enumerate(TREES):
        rows.append(C.ar_arrays(ex, ids, LAY, k=K, ln=LN, mask_id=MASK))
        tabs.append(node_table(ex, j))
        want += sum(ell(ex, ids, tabs[-1]).values())
        n += ex.n_decisions
    lt = obj.terms(StubModel(tabs, causal=True), collate(rows))
    assert lt.n_masked == n and abs(lt.denom - n) < 1e-6 and lt.n_examples == len(TREES)
    assert abs(float(lt.loss_sum.detach()) - want) < 1e-5 * want
    assert lt.bucket_sums == (0.0,) * N_T_BUCKETS


def test_tree_ar_shifts_the_canvas_and_nothing_else():
    ex, ids = synth.designed_tactic_block()
    batch = collate([C.ar_arrays(ex, ids, LAY, k=K, ln=LN, mask_id=MASK)])
    obj = TreeArObjective(layout=LAY, tables=TABLES, mask_id=MASK, bos_id=7)
    model = StubModel([node_table(ex, 0)], causal=True)
    obj.terms(model, batch)
    seen = model.seen[-1]
    assert int(seen["canvas"][0, 0]) == 7
    assert torch.equal(seen["canvas"][:, 1:], batch["canvas"][:, :-1])
    for key in TREE_BATCH_KEYS:
        if key != "canvas":
            assert torch.equal(seen[key], batch[key]), key
    # position p never reads its own node's content: the only copy of node p's id is at p + 1
    L = ex.n_nodes
    for p in range(L - 1):
        assert int(seen["canvas"][0, p + 1]) == int(batch["canvas"][0, p])


def test_the_legality_mask_is_applied_before_the_cross_entropy():
    ex, ids = synth.designed_series_parallel()
    table = node_table(ex, 3)
    # a huge logit on an ILLEGAL column at every node: unmasked, it would dominate the loss
    illegal_col = 0  # token row 0 is illegal at a constructor slot (SLOT_NODE)
    table[:, illegal_col] = 50.0
    arr = C.ar_arrays(ex, ids, LAY, k=K, ln=LN, mask_id=MASK)
    lt = TreeArObjective(layout=LAY, tables=TABLES, mask_id=MASK).terms(
        StubModel([table], causal=True), collate([arr]))
    assert abs(float(lt.loss_sum.detach()) - sum(ell(ex, ids, table).values())) < 1e-4


def test_an_illegal_gold_is_refused_unless_unmasked():
    ex, ids = synth.designed_series_parallel()
    arr = C.ar_arrays(ex, ids, LAY, k=K, ln=LN, mask_id=MASK)
    leaf = int(next(p for p, v in enumerate(arr["node_of_pos"]) if v >= 0 and ex.cons[v] < 0))
    arr["slot"][leaf] = synth.SLOT_NODE  # a leaf's gold at a constructor-only slot
    batch = collate([arr])
    model = StubModel([node_table(ex, 0)], causal=True)
    with pytest.raises(ObjectiveError, match="forbidden by the legality mask"):
        TreeArObjective(layout=LAY, tables=TABLES, mask_id=MASK).terms(model, batch)
    lt = TreeArObjective(layout=LAY, tables=TABLES, mask_id=MASK,
                         illegal_gold="unmask").terms(model, batch)
    assert torch.isfinite(lt.loss_sum)


def test_unscored_rows_get_exactly_zero_gradient_and_cannot_poison_the_sum():
    ex, ids = synth.designed_tactic_block()
    arr = C.draw_arrays(ex, ids, LAY, policy="frontier", rng=C.state_rng(0, 0, 5), k=K, ln=LN,
                        mask_id=MASK)
    model = StubModel([node_table(ex, 0)])
    lt = TreeMdlmObjective(layout=LAY, tables=TABLES, mask_id=MASK).terms(model, collate([arr]))
    assert torch.isfinite(lt.loss_sum)  # the stub's pad rows are NaN
    logits = None

    class Grab(StubModel):
        def decode_tree(self, enc, batch):
            nonlocal logits
            logits = super().decode_tree(enc, batch)
            logits.retain_grad()
            return logits
    model = Grab([node_table(ex, 0)])
    TreeMdlmObjective(layout=LAY, tables=TABLES, mask_id=MASK).terms(
        model, collate([arr])).loss_sum.backward()
    scored = torch.as_tensor(arr["weight"] > 0)
    g = logits.grad[0]
    assert (g[~scored] == 0).all()
    assert (g[scored].abs().sum(-1) > 0).all()


def test_pointer_counts_are_taken_after_the_mask():
    ex, ids = synth.build({"cons": 0, "kids": [{"leaf": 12}, {"leaf": 3}, {"cons": 1}]})
    table = torch.zeros((ex.n_nodes, W))
    table[:, LAY.v_out] = 10.0  # every row's raw argmax is pointer 0
    arr = C.ar_arrays(ex, ids, LAY, k=K, ln=LN, mask_id=MASK)
    lt = TreeArObjective(layout=LAY, tables=TABLES, mask_id=MASK).terms(
        StubModel([table], causal=True), collate([arr]))
    # pointers are legal only at the CONST leaf (node 1): 1 predicted, 1 gold — not 4 predicted
    assert (lt.ptr_pred_n, lt.ptr_gold_n) == (1, 1)


def test_loss_by_t_buckets_partition_the_sum():
    rows = [C.draw_arrays(ex, ids, LAY, policy="frontier", rng=C.state_rng(1, 0, j), k=K, ln=LN,
                          mask_id=MASK) for j, (ex, ids) in enumerate(TREES)]
    model = StubModel([node_table(ex, j) for j, (ex, _i) in enumerate(TREES)])
    lt = TreeMdlmObjective(layout=LAY, tables=TABLES, mask_id=MASK).terms(model, collate(rows))
    assert abs(sum(lt.bucket_sums) - float(lt.loss_sum.detach())) < 1e-4
    assert abs(sum(lt.bucket_denoms) - lt.denom) < 1e-4
    assert lt.denom == pytest.approx(sum(ex.n_decisions for ex, _ in TREES), abs=1e-3)


def test_terms_draws_no_randomness():
    ex, ids = synth.designed_tactic_block()
    batch = collate([C.draw_arrays(ex, ids, LAY, policy="extension", rng=C.state_rng(0, 0, 2),
                                   k=K, ln=LN, mask_id=MASK)])
    obj = TreeMdlmObjective(layout=LAY, tables=TABLES, policy="extension", seed=5, mask_id=MASK)
    t_state, p_state = torch.random.get_rng_state(), random.getstate()
    a = obj.terms(StubModel([node_table(ex, 0)]), batch)
    b = obj.terms(StubModel([node_table(ex, 0)]), batch)
    assert torch.equal(torch.random.get_rng_state(), t_state) and random.getstate() == p_state
    assert torch.equal(a.loss_sum, b.loss_sum)
    assert obj.state_rng(3, 4).random() == C.state_rng(5, 3, 4).random()


# ══ refusals ═════════════════════════════════════════════════════════════════════════════════════
def test_each_arm_refuses_the_other_arms_model_and_batch():
    ex, ids = synth.designed_tactic_block()
    mdlm = collate([C.draw_arrays(ex, ids, LAY, policy="frontier", rng=C.state_rng(0, 0, 9), k=K,
                                  ln=LN, mask_id=MASK)])
    ar = collate([C.ar_arrays(ex, ids, LAY, k=K, ln=LN, mask_id=MASK)])
    tab = [node_table(ex, 0)]
    m_obj = TreeMdlmObjective(layout=LAY, tables=TABLES, mask_id=MASK)
    a_obj = TreeArObjective(layout=LAY, tables=TABLES, mask_id=MASK)
    with pytest.raises(ObjectiveError, match="causal"):
        m_obj.terms(StubModel(tab, causal=True), mdlm)
    with pytest.raises(ObjectiveError, match="causal"):
        a_obj.terms(StubModel(tab, causal=False), ar)
    with pytest.raises(ObjectiveError, match="hole"):
        a_obj.terms(StubModel(tab, causal=True), mdlm)
    with pytest.raises(ObjectiveError, match="not holes"):
        m_obj.terms(StubModel(tab), {**ar, "tree_policy": torch.zeros(1, dtype=torch.long)})


def test_construction_refusals():
    with pytest.raises(ObjectiveError, match="TreeArObjective"):
        TreeMdlmObjective(layout=LAY, tables=TABLES, policy="preorder")
    with pytest.raises(ObjectiveError, match="one of"):
        TreeMdlmObjective(layout=LAY, tables=TABLES, policy="random")
    with pytest.raises(ObjectiveError, match="missing"):
        TreeMdlmObjective(layout=LAY, tables={})
    with pytest.raises(ObjectiveError, match="illegal_gold"):
        TreeArObjective(layout=LAY, tables=TABLES, illegal_gold="ignore")
    assert set(POLICIES) == {"frontier", "extension", "preorder"}


def test_a_logit_width_that_is_not_v_out_plus_k_plus_n_cons_is_refused():
    ex, ids = synth.designed_series_parallel()
    batch = collate([C.ar_arrays(ex, ids, LAY, k=K, ln=LN, mask_id=MASK)])

    class Narrow(StubModel):
        def decode_tree(self, enc, batch):
            return super().decode_tree(enc, batch)[..., :-1]
    with pytest.raises(ObjectiveError, match="V_out \\+ K \\+ n_cons"):
        TreeArObjective(layout=LAY, tables=TABLES, mask_id=MASK).terms(
            Narrow([node_table(ex, 0)], causal=True), batch)


def test_a_missing_tree_key_is_named():
    ex, ids = synth.designed_series_parallel()
    batch = collate([C.ar_arrays(ex, ids, LAY, k=K, ln=LN, mask_id=MASK)])
    del batch["path"]
    with pytest.raises(ObjectiveError, match="path"):
        TreeArObjective(layout=LAY, tables=TABLES, mask_id=MASK).terms(
            StubModel([node_table(ex, 0)], causal=True), batch)


def test_the_flat_path_never_loads_a_tree_module():
    """Inert by construction: nothing existing imports the tree objective or the canvas, so the flat
    objective, the model and the v5e assembler run exactly the code they ran before this build."""
    import os
    import subprocess
    import sys
    code = ("import sys, scmd.model.objective, scmd.model.scmd, scmd.data.view.assemble2; "
            "bad = [m for m in sys.modules if m.startswith(('scmd.model.tree', "
            "'scmd.data.tree.canvas', 'scmd.data.tree.synth'))]; assert not bad, bad")
    subprocess.run([sys.executable, "-c", code], check=True,
                   env=dict(os.environ, PYTHONNOUSERSITE="1", CUDA_VISIBLE_DEVICES=""))
