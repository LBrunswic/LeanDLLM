"""corpus v5e's model: the id layout, the range-split input, roles, the named core, index tokens.

`doc/v5e-model-2026-10-04.md` states the contract these tests hold the model to. They run at a width
that builds in milliseconds, because every property here is a property of the ID LAYOUT and the
SHAPES — which ids read which table, which rows the output has, which switch refuses what — and
none of them depends on `d`. The pilot-width tiers are checked in the `cpu` tier at the bottom of
the tiers' own test module.

Where a property could hold vacuously, the test carries its negative control: the anchoring tests
show the anchor MOVES something before they show where it may not, and the invariance tests show
that permuting the slots without their handles is caught.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import MASK_ID, N_SPECIAL, PREMISE_ID  # noqa: E402
from scmd.model.encoder import ROLE_FIRST_KIND, ROLE_PAD, ROLE_TARGET  # noqa: E402
from scmd.model.heads import exchangeable_pointer_mass, output_vocab  # noqa: E402
from scmd.model.objective import MdlmObjective, encode_batch, position_classes  # noqa: E402
from scmd.model.objective import CLASS_POINTER  # noqa: E402
from scmd.model.scmd import Scmd, ScmdConfig  # noqa: E402

#: Tokenizer rows, slots, index pool. Chosen away from each other and from every width below so a
#: `K`-sized axis cannot be produced by accident (`k_axis_offenders` reports any axis of length K).
V, K, H, ROLES = 64, 8, 16, 5


def cfg(**kw: Any) -> ScmdConfig:
    base: dict[str, Any] = {"vocab_size": V, "d": 24, "h": 2, "n_enc": 1, "n_dec": 1,
                            "lt": 12, "ly": 10, "lp": 6, "k_max": K, "index_pool": H,
                            "n_roles": ROLES, "init_seed": 0}
    base.update(kw)
    return ScmdConfig(**base)


def batch(c: ScmdConfig, *, b: int = 2, real: int = 5, seed: int = 0) -> dict[str, Any]:
    """`real` slots per example, each opening with its own handle; the rest are padding with
    handle −1 and `ROLE_PAD`. Index tokens in the target and the slot views name both shown and
    unshown constants, and the proof carries pointers, `<mask>` and vocabulary ids."""
    g = torch.Generator().manual_seed(seed)
    v_out = c.v_out
    lens = torch.zeros(b, c.k_max, dtype=torch.long)
    lens[:, :real] = torch.randint(3, c.lp + 1, (b, real), generator=g)
    prem = torch.randint(N_SPECIAL, v_out, (b, c.k_max, c.lp), generator=g)
    target = torch.randint(N_SPECIAL, v_out, (b, c.lt), generator=g)
    out: dict[str, Any] = {"target": target, "target_mask": torch.ones(b, c.lt, dtype=torch.bool),
                           "premise_len": lens, "premise_mask": lens > 0}
    if c.index_pool:
        perm = torch.argsort(torch.rand(b, c.index_pool, generator=g), dim=1)
        shown, free = perm[:, :real], perm[:, real:]
        handle = torch.full((b, c.k_max), -1, dtype=torch.long)
        handle[:, :real] = shown
        prem[:, :real, 0] = c.index_base + shown
        prem[:, :real, 1] = c.index_base + shown.roll(1, dims=1)     # another slot's constant
        prem[:, :real, 2] = c.index_base + free[:, :1]               # a constant no slot shows
        target[:, 0] = c.index_base + shown[:, 1]
        target[:, 1] = c.index_base + free[:, 1]
        target[:, 2] = c.overflow_id
        out["slot_handle"] = handle
    if c.n_roles:
        role = torch.full((b, c.k_max), ROLE_PAD, dtype=torch.long)
        role[:, :real] = torch.randint(ROLE_FIRST_KIND, c.n_roles, (b, real), generator=g)
        out["premise_role"] = role
    prem = torch.where(torch.arange(c.lp) < lens.unsqueeze(-1), prem, torch.zeros_like(prem))
    proof = torch.randint(N_SPECIAL, v_out, (b, c.ly), generator=g)
    proof[:, 1] = v_out + torch.randint(0, real, (b,), generator=g)
    proof[:, 4] = v_out + torch.randint(0, real, (b,), generator=g)
    out.update(premise=prem, proof=proof, target=target)
    return out


def encode(m: Scmd, bt: dict[str, Any]):
    return encode_batch(m, bt)


def forward(m: Scmd, bt: dict[str, Any], y: Any = None):
    return m.decode(encode(m, bt), bt["proof"] if y is None else y)


# ── the configuration ────────────────────────────────────────────────────────────────────────────
def test_the_v5e_fields_default_to_the_pre_v5e_model():
    """The defaults are what makes every older tier the same model; the golden in
    `test_model_v5e_defaults.py` is what checks the arithmetic, this checks the declarations."""
    c = ScmdConfig(vocab_size=V, d=24, h=2, n_enc=1, n_dec=1)
    assert (c.index_pool, c.n_roles, c.anchor, c.n_core) == (0, 0, "none", 0)
    assert c.v_out == c.vocab_size and c.out_dim == c.vocab_size + c.k_max == c.in_dim
    m = Scmd(replace(c, lt=12, ly=10, lp=6, k_max=K))
    assert not hasattr(m.encoder, "index") and not hasattr(m.encoder, "unanchored")
    assert m.encoder.seg.num_embeddings == 2


def test_the_id_layout_is_static_contiguous_and_ordered_as_the_contract_states():
    c = cfg(n_core=7)
    assert c.v_out == V + 7
    assert c.out_dim == V + 7 + K == c.index_base
    assert c.overflow_id == c.index_base + H
    assert c.in_dim == c.overflow_id + 1
    # The ranges partition [0, in_dim): tokens, core, pointers, index tokens, <c>.
    spans = [(0, V), (V, c.v_out), (c.v_out, c.v_out + K), (c.index_base, c.index_base + H),
             (c.overflow_id, c.overflow_id + 1)]
    assert [a for a, _ in spans[1:]] == [b for _, b in spans[:-1]] and spans[-1][1] == c.in_dim


@pytest.mark.parametrize("bad,match", [
    ({"anchor": "late", "index_pool": 0}, "does nothing"),
    ({"anchor": "early"}, "must be one of"),
    ({"index_pool": K - 1}, "OWN"),
    ({"n_roles": 2}, "at least one slot row kind"),
    ({"n_roles": K}, "K-sized axis"),
    ({"n_core": -1}, ">= 0"),
])
def test_the_config_refuses_a_knob_that_does_nothing_or_cannot_work(bad, match):
    with pytest.raises(ValueError, match=match):
        cfg(**bad)


@pytest.mark.parametrize("over", [{}, {"n_core": 7}, {"n_roles": 0}, {"index_pool": 0},
                                  {"index_pool": 0, "n_roles": 0, "n_core": 3}])
def test_the_parameter_count_matches_the_formula_with_core_index_and_role_tables(over):
    m = Scmd(cfg(**over))
    c = m.cfg
    assert m.n_params() == c.expected_params()
    assert m.encoder.emb.num_embeddings == c.v_out
    assert m.encoder.seg.num_embeddings == (c.n_roles or 2)
    if c.index_pool:
        assert m.encoder.index.num_embeddings == c.index_pool + 1
    m.assert_no_k_axis()


# ── the output space ─────────────────────────────────────────────────────────────────────────────
def test_the_output_is_the_written_vocabulary_plus_the_batchs_K_slots_and_nothing_read_only():
    """Index tokens and `<c>` have no output row, so no logit can name one: the joint is exactly
    `V_out + K` wide and every column below `V_out` is a row of the tied table."""
    c = cfg(n_core=7)
    m = Scmd(c).eval()
    bt = batch(c)
    with torch.no_grad():
        out = forward(m, bt)
        want = torch.nn.functional.linear(m._decoder_hidden(encode(m, bt), bt["proof"]),
                                          m.encoder.emb.weight)
    want[..., MASK_ID] = float("-inf")
    # The first id with no output column is η_0: the joint ends exactly where the index ids begin.
    assert out.shape[-1] == c.v_out + K == c.out_dim == c.index_base
    assert torch.equal(out[..., :c.v_out], want), "the vocabulary half is not the tied table"


def test_an_index_id_in_the_proof_canvas_raises_rather_than_reading_as_a_pointer():
    """`split_ptr_in_ids` clamps a slot into range, which is right for a pointer and would read an
    index id as slot `k_max − 1`. An index id is never a proof token, so it must fail loudly."""
    c = cfg()
    m = Scmd(c).eval()
    bt = batch(c)
    y = bt["proof"].clone()
    y[0, 3] = c.index_base + 2
    with pytest.raises(IndexError):
        forward(m, bt, y)


def test_the_core_rows_are_read_and_written_through_one_tied_row():
    c = cfg(n_core=7)
    m = Scmd(c).eval()
    core = torch.tensor([[V + 3]])
    assert torch.equal(m.encoder._embed(core)[0, 0], m.encoder.emb.weight[V + 3])


# ── the range split ──────────────────────────────────────────────────────────────────────────────
def test_the_range_split_reads_each_range_from_its_own_table():
    c = cfg(n_core=7)
    enc = Scmd(c).encoder
    ids = torch.tensor([[N_SPECIAL + 1, V + 2, c.index_base, c.index_base + H - 1, c.overflow_id]])
    got = enc._embed(ids)[0]
    want = torch.stack([enc.emb.weight[N_SPECIAL + 1], enc.emb.weight[V + 2], enc.index.weight[0],
                        enc.index.weight[H - 1], enc.index.weight[H]])
    assert torch.equal(got, want)


@pytest.mark.parametrize("which", ["pointer", "past_overflow"])
def test_an_id_outside_the_readable_ranges_raises_and_is_never_clamped(which):
    """A pointer id outside the proof and an id past `<c>` are both upstream off-by-ones. Neither may
    be clamped into a plausible row; both reach a table out of range."""
    c = cfg()
    enc = Scmd(c).encoder
    bad = c.v_out + 1 if which == "pointer" else c.overflow_id + 1
    with pytest.raises(IndexError):
        enc._embed(torch.tensor([[bad]]))


def test_the_overflow_index_reads_its_own_row_and_no_handles():
    c = cfg()
    enc = Scmd(c).encoder
    assert torch.equal(enc._embed(torch.tensor([[c.overflow_id]]))[0, 0], enc.index.weight[H])
    assert c.overflow_id == c.index_base + H


# ── roles ────────────────────────────────────────────────────────────────────────────────────────
def test_a_slots_role_reaches_that_slot_and_no_other_and_a_padded_slots_role_reaches_nothing():
    c = cfg()
    m = Scmd(c).double().eval()
    bt = batch(c)
    with torch.no_grad():
        e0 = encode(m, bt)
        alt = dict(bt, premise_role=bt["premise_role"].clone())
        cur = int(bt["premise_role"][0, 2])
        alt["premise_role"][0, 2] = ROLE_FIRST_KIND if cur != ROLE_FIRST_KIND else cur + 1
        e1 = encode(m, alt)
        pad = dict(bt, premise_role=bt["premise_role"].clone())
        pad["premise_role"][0, -1] = ROLE_FIRST_KIND + 1         # a padded slot
        e2 = encode(m, pad)
    assert not torch.equal(e0.pooled[0, 2], e1.pooled[0, 2]), "the role did not reach its slot"
    others = [j for j in range(K) if j != 2]
    assert torch.equal(e0.pooled[0, others], e1.pooled[0, others])
    assert torch.equal(e0.pooled[1], e1.pooled[1])
    assert torch.equal(e0.mem[e0.mem_mask], e2.mem[e2.mem_mask]) and torch.equal(e0.pooled,
                                                                                 e2.pooled)


def test_the_target_reads_the_target_role_row():
    c = cfg()
    m = Scmd(c).double().eval()
    bt = batch(c)
    with torch.no_grad():
        a = encode(m, bt).mem[:, : c.lt]
        m.encoder.seg.weight[ROLE_TARGET] += 1.0
        b = encode(m, bt).mem[:, : c.lt]
        m.encoder.seg.weight[ROLE_TARGET] -= 1.0
        m.encoder.seg.weight[ROLE_PAD] += 1.0
        p = encode(m, bt)
    assert not torch.equal(a, b)
    assert torch.equal(a, p.mem[:, : c.lt]), "the pad row reached the target"


# ── the channels, refused both ways ──────────────────────────────────────────────────────────────
@pytest.mark.parametrize("drop", ["slot_handle", "premise_role"])
def test_a_v5e_model_refuses_a_batch_without_its_channel(drop):
    c = cfg()
    bt = batch(c)
    del bt[drop]
    with pytest.raises(ValueError, match=drop):
        encode(Scmd(c), bt)


@pytest.mark.parametrize("extra", ["slot_handle", "premise_role"])
def test_a_pre_v5e_model_refuses_a_v5e_channel(extra):
    v5e = cfg()
    old = cfg(index_pool=0, n_roles=0)
    bt = batch(old)
    bt[extra] = batch(v5e)[extra]
    with pytest.raises(ValueError, match="mislabeled arm"):
        encode(Scmd(old), bt)


def test_a_channel_of_the_wrong_shape_is_refused():
    c = cfg()
    bt = batch(c)
    bt["slot_handle"] = bt["slot_handle"][:, :-1]
    with pytest.raises(ValueError, match="slot_handle"):
        encode(Scmd(c), bt)


# ── a pointer read as an input ───────────────────────────────────────────────────────────────────
def test_a_pointer_read_as_an_input_adds_its_slots_own_handle_row():
    """`emb(<premise>) + ptr_in(pooled_j) + IDX[slot_handle_j]`, exactly, and the handle term is
    live: give the slot another handle and the decoder input at that position moves."""
    c = cfg()
    m = Scmd(c).double().eval()
    bt = batch(c)
    with torch.no_grad():
        enc = encode(m, bt)
        x = m.decoder_input(enc, bt["proof"])
        j = int(bt["proof"][0, 1]) - c.v_out
        h = int(bt["slot_handle"][0, j])
        want = (m.encoder.emb.weight[PREMISE_ID] + m.pos_dec.weight[1]
                + m.ptr.ptr_in(enc.pooled[0, j]) + m.encoder.index.weight[h])
        assert torch.allclose(x[0, 1], want, rtol=0, atol=1e-12)
        moved = dict(bt, slot_handle=bt["slot_handle"].clone())
        used = set(bt["slot_handle"][0].tolist())
        moved["slot_handle"][0, j] = next(x for x in range(H) if x not in used)
        assert not torch.equal(m.decoder_input(encode(m, moved), bt["proof"])[0, 1], x[0, 1])


def test_without_index_tokens_a_pointer_input_is_the_pre_v5e_one():
    c = cfg(index_pool=0)
    m = Scmd(c).double().eval()
    bt = batch(c)
    with torch.no_grad():
        enc = encode(m, bt)
        x = m.decoder_input(enc, bt["proof"])
        j = int(bt["proof"][0, 1]) - c.v_out
        want = (m.encoder.emb.weight[PREMISE_ID] + m.pos_dec.weight[1]
                + m.ptr.ptr_in(enc.pooled[0, j]))
    assert torch.allclose(x[0, 1], want, rtol=0, atol=1e-12)


# ── the pointer offset is V_out ──────────────────────────────────────────────────────────────────
def test_the_objective_counts_pointers_from_v_out_and_a_core_token_is_not_one():
    """With a named core the first pointer is `V_out`, not `V_tok`. Reading `vocab_size` would score
    every core token as a pointer and every gold pointer to slot `j < n_core` as a core token —
    plausible numbers, nothing raised."""
    c = cfg(n_core=7)
    assert output_vocab(c) == c.v_out
    bt = batch(c)
    bt["proof"][:, 6] = V + 2                        # a core token, written
    cls = position_classes(bt["proof"], None, output_vocab(c))
    assert cls[:, 6].tolist() == [0, 0] and (cls[:, [1, 4]] == CLASS_POINTER).all()
    obj = MdlmObjective(p_tac=0.0, seed=0)
    every = obj.draw(bt, t=torch.ones(bt["proof"].shape[0]))      # t = 1: every position scored
    assert bool(every.masked.all())
    s = obj.score_positions(Scmd(c), bt, corruption=every)
    assert s.ptr_counts[1] == 2 * bt["proof"].shape[0], "the gold pointers were not all counted"
    assert int((s.classes == CLASS_POINTER).sum()) == s.ptr_counts[1]
    assert not bool(((s.gold >= V) & (s.gold < c.v_out) & (s.classes == CLASS_POINTER)).any())


def test_the_r9_solve_targets_each_configs_own_exchangeable_mass():
    """R9's unit is `K/(V_out + K)`: a core arm's output space is wider, so its exchangeable point
    is lower, and the solve must aim at that arm's point and not at the tokenizer's."""
    for n_core in (0, 7):
        m = Scmd(cfg(n_core=n_core))
        want = exchangeable_pointer_mass(V + n_core, K)
        assert m.r9_calibration["exchangeable_mass"] == pytest.approx(want)
        assert m.r9_calibration["target_mass"] == pytest.approx(want)
        # 5%, not the 1% `test_model_scmd` uses at V = 2,048: the solve's `logsumexp` over the
        # vocabulary half includes the `<mask>` column the realised mass excludes, which is 1/V of
        # the vocabulary mass at init — 1.6% at this file's V = 64, 0.05% at 2,048.
        assert m.r9_calibration["mass_after"] == pytest.approx(want, rel=5e-2)
