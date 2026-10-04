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
    """A pointer id outside the proof and an id past `<c>` are both upstream off-by-ones. Neither
    may be clamped into a plausible row; both reach a table out of range."""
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
        moved["slot_handle"][0, j] = next(h2 for h2 in range(H) if h2 not in used)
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


# ══ late anchoring: the handle table ═════════════════════════════════════════════════════════════
def _pair(**kw: Any) -> tuple[Scmd, Scmd]:
    """One set of weights under `anchor="late"` and under `"none"`. `U` is 1-D and zero at init, so
    the seeded draw is the same; the R9 solve is not (its forward pass reads the anchors), so the
    late model's solved knobs are loaded into the other. What remains different is the anchoring."""
    late = Scmd(cfg(anchor="late", **kw)).double().eval()
    none = Scmd(cfg(anchor="none", **kw)).double().eval()
    res = none.load_state_dict(late.state_dict(), strict=False)
    assert res.missing_keys == [] and res.unexpected_keys == ["encoder.unanchored"]
    with torch.no_grad():
        late.encoder.unanchored.copy_(torch.linspace(-1.0, 1.0, late.cfg.d))   # a visible U
    return late, none


def _expected_anchor(m: Scmd, bt: dict[str, Any], enc: Any, ids: Any) -> Any:
    """`A[b, h]` at every index-token position of `ids` `(B, L)`, 0 elsewhere, by hand."""
    c = m.cfg
    vec = m.ptr.ptr_in(enc.pooled)
    out = torch.zeros(*ids.shape, c.d, dtype=vec.dtype)
    for b in range(ids.shape[0]):
        real = {int(h): j for j, h in enumerate(bt["slot_handle"][b].tolist())
                if bool(bt["premise_mask"][b, j]) and h >= 0}
        for t, x in enumerate(ids[b].tolist()):
            h = x - c.index_base
            if 0 <= h < c.index_pool:
                out[b, t] = vec[b, real[h]] if h in real else m.encoder.unanchored
    return out


def test_late_anchoring_keeps_the_pointer_keys_and_adds_the_anchor_to_slot_memory_only_at_indices():
    """The pointer key is the first pass's mean, untouched; the slot memory gains exactly `A[b, h]`
    at every live index-token position — `ptr_in(pooled_j)` for a shown constant, `U` for one no
    slot shows — and not one bit anywhere else."""
    late, none = _pair()
    c = late.cfg
    bt = batch(c)
    with torch.no_grad():
        el, en = encode(late, bt), encode(none, bt)
        want = _expected_anchor(late, bt, el, bt["premise"].reshape(2, -1))
    assert torch.equal(el.pooled, en.pooled), "the anchors reached the pointer keys"
    live = el.mem_mask[:, c.lt:]
    got = (el.mem[:, c.lt:] - en.mem[:, c.lt:]) * live.unsqueeze(-1)
    want = want * live.unsqueeze(-1)
    assert torch.allclose(got, want, rtol=0, atol=1e-12)
    idx = live & (bt["premise"].reshape(2, -1) >= c.index_base)
    assert bool(idx.any()) and float(want[idx].abs().max()) > 0.1, "the anchor is vacuous"
    assert torch.equal(el.mem[:, c.lt:][~idx], en.mem[:, c.lt:][~idx])


def test_the_target_embeds_an_index_token_as_its_row_plus_its_anchor_and_c_as_its_row_alone():
    """Read at the stack's input (a pre-hook on the first encoder layer: its first call is the slot
    pass, its second the target). Position 0 names slot 1's constant, position 1 one no slot shows,
    position 2 is `<c>`."""
    late, _ = _pair()
    c = late.cfg
    bt = batch(c)
    seen: list[Any] = []
    hook = late.encoder.layers[0].register_forward_pre_hook(lambda _m, a: seen.append(a[0]))
    try:
        with torch.no_grad():
            enc = encode(late, bt)
    finally:
        hook.remove()
    xt = seen[1]
    e = late.encoder
    base = e.pos_enc.weight[: c.lt] + e.seg.weight[ROLE_TARGET]
    vec = late.ptr.ptr_in(enc.pooled)
    h0, h1 = (int(bt["target"][0, t]) - c.index_base for t in (0, 1))
    assert int(bt["slot_handle"][0, 1]) == h0
    assert torch.allclose(xt[0, 0], e.index.weight[h0] + vec[0, 1] + base[0], atol=1e-12)
    assert torch.allclose(xt[0, 1], e.index.weight[h1] + e.unanchored + base[1], atol=1e-12)
    assert torch.allclose(xt[0, 2], e.index.weight[H] + base[2], atol=1e-12)


def test_without_anchoring_an_index_token_reads_its_row_alone_and_ptr_in_reaches_no_encoding():
    """The negative control for the two tests above: under `"none"` the encoder never touches
    `ptr_in`, so perturbing it moves nothing; under `"late"` the same perturbation moves the
    memory, which is what makes "the anchor is there" a measurement."""
    late, none = _pair()
    bt = batch(late.cfg)
    with torch.no_grad():
        a_none, a_late = encode(none, bt).mem, encode(late, bt).mem
        for m in (none, late):
            m.ptr.ptr_in.weight.mul_(1.5)
        b_none, b_late = encode(none, bt).mem, encode(late, bt).mem
    assert torch.equal(a_none, b_none)
    assert not torch.equal(a_late, b_late)


@pytest.mark.parametrize("anchor", ["none", "late"])
def test_the_unanchored_count_is_distinct_constants_named_but_not_shown_and_c_is_counted_apart(
        anchor):
    """`batch()` names two unshown constants per example (`free[0]` in every slot, `free[1]` in the
    target) and one `<c>`. Example 0 then gets a second `<c>`, a repeat of `free[1]`, `free[2]` in a
    PADDED slot and `free[3]` past a real slot's length — the last two masked, so neither counts."""
    c = cfg(anchor=anchor)
    m = Scmd(c).eval()
    bt = batch(c)
    shown = set(bt["slot_handle"][0].tolist())
    named = {int(bt["premise"][0, 0, 2]) - c.index_base, int(bt["target"][0, 1]) - c.index_base}
    free = [h for h in range(H) if h not in shown and h not in named]
    bt["target"][0, 3] = c.overflow_id
    bt["target"][0, 4] = bt["target"][0, 1]
    bt["premise"][0, K - 1, 0] = c.index_base + free[0]          # a padded slot: masked
    bt["premise_len"][0, 0] = 3
    bt["premise"][0, 0, 4] = c.index_base + free[1]              # past slot 0's length: masked
    with torch.no_grad():
        e = encode(m, bt)
    assert e.n_unanchored.tolist() == [2, 2]
    assert e.n_overflow.tolist() == [2, 1]


def test_a_padded_slot_never_anchors_even_when_the_batch_gives_it_a_handle():
    """The data contract puts −1 in a padded slot's handle; the model does not rely on it. A padded
    slot claiming the handle the target names at position 1 (a constant no real slot shows) must
    leave that position unanchored — `U`, not the padded slot's zero pooled vector — and the count
    unchanged."""
    late, _ = _pair()
    c = late.cfg
    bt = batch(c)
    claimed = dict(bt, slot_handle=bt["slot_handle"].clone())
    claimed["slot_handle"][0, K - 1] = int(bt["target"][0, 1]) - c.index_base
    with torch.no_grad():
        a, b = encode(late, bt), encode(late, claimed)
    assert torch.equal(a.mem[a.mem_mask], b.mem[b.mem_mask])
    assert a.n_unanchored.tolist() == b.n_unanchored.tolist()


def test_a_model_without_index_tokens_reports_no_index_diagnostics():
    e = encode(Scmd(cfg(index_pool=0)), batch(cfg(index_pool=0)))
    assert e.n_unanchored is None and e.n_overflow is None and e.slot_handle is None


def test_late_anchoring_without_the_pointer_projection_is_refused():
    c = cfg(anchor="late")
    m = Scmd(c)
    bt = batch(c)
    with pytest.raises(ValueError, match="slot_in"):
        m.encoder(bt["target"], bt["target_mask"], bt["premise"], bt["premise_len"],
                  bt["premise_mask"], slot_handle=bt["slot_handle"],
                  premise_role=bt["premise_role"])


def test_the_anchoring_path_is_static_no_sync_and_no_data_dependent_shape():
    """`torch.compile`'s constraint, checked on the source: no `.item()`, no `bool(tensor)`, no
    `nonzero`/`tolist`/`unique` (data-dependent shapes) in the anchoring and counting code."""
    import inspect

    from scmd.model.encoder import SetEncoder
    for fn in (SetEncoder._embed, SetEncoder._index_positions, SetEncoder._anchor,
               SetEncoder._index_counts, SetEncoder.handle_embedding):
        src = inspect.getsource(fn)
        for bad in (".item()", "bool(", "nonzero", ".tolist(", "unique(", "int("):
            assert bad not in src, (fn.__name__, bad)


# ══ the invariances, with indices ════════════════════════════════════════════════════════════════
def _permute(bt: dict[str, Any], p: Any, c: ScmdConfig, *, handles: bool = True) -> dict[str, Any]:
    """New slot `j` holds old slot `p[j]`; a proof pointer to old slot `s` becomes `inv[s]`. The
    target's index tokens do NOT move: they name constants by handle, and the handles travel with
    their slots."""
    inv = torch.empty_like(p)
    inv[p] = torch.arange(p.numel())
    out = dict(bt)
    keys = ["premise", "premise_len", "premise_mask", "premise_role"]
    keys += ["slot_handle"] if handles else []
    for key in keys:
        out[key] = bt[key][:, p]
    proof = bt["proof"]
    is_ptr = (proof >= c.v_out) & (proof < c.v_out + c.k_max)
    out["proof"] = torch.where(is_ptr, c.v_out + inv[(proof - c.v_out).clamp(0, c.k_max - 1)],
                               proof)
    return out


def _scored(m: Scmd, bt: dict[str, Any], corruption: Any) -> Any:
    return MdlmObjective(p_tac=0.0, seed=0).score_positions(m, bt, corruption=corruption)


def test_slot_permutation_with_handles_roles_and_proof_pointers_keeps_the_loss_permutes_logits():
    """§5.1 with indices: permute the slots together with `slot_handle`, `premise_role` and the
    proof's pointer ids, and the loss is the same while the pointer logits follow the slots. The
    negative control permutes the slots and leaves the handles behind — every index token then
    names another slot — and the loss moves."""
    c = cfg(anchor="late", n_core=3)
    m = Scmd(c).double().eval()
    bt = batch(c)
    g = torch.Generator().manual_seed(5)
    obj = MdlmObjective(p_tac=0.0, seed=1)
    c0 = obj.draw(bt)
    with torch.no_grad():
        ref = _scored(m, bt, c0)
        logits0 = m.decode(encode(m, bt), c0.y_noisy)
        for _ in range(8):
            p = torch.randperm(K, generator=g)
            pb = _permute(bt, p, c)
            inv = torch.empty_like(p)
            inv[p] = torch.arange(K)
            y = c0.y_noisy
            yp = torch.where((y >= c.v_out) & (y < c.v_out + K),
                             c.v_out + inv[(y - c.v_out).clamp(0, K - 1)], y)
            c1 = replace(c0, y_noisy=yp)
            got = _scored(m, pb, c1)
            assert torch.allclose(got.losses, ref.losses, rtol=1e-12, atol=0), "loss moved"
            logits1 = m.decode(encode(m, pb), yp)
            v = c.v_out
            want = torch.cat([logits0[..., :v], logits0[..., v:][..., p]], dim=-1)
            fin = torch.isfinite(want)
            assert torch.equal(fin, torch.isfinite(logits1))
            assert torch.allclose(logits1[fin], want[fin], rtol=1e-12, atol=1e-12)
        bad = _permute(bt, p, c, handles=False)
        moved = _scored(m, bad, c1)
    assert float((moved.losses - ref.losses).abs().max()) > 1e-6, (
        "leaving the handles behind changed nothing — the permutation test is not looking at them")


def test_the_cli_permutation_benchmark_carries_handles_and_roles_at_fp64():
    """The measurement tool the report uses (`scmd.model.cli.permutation_invariance`) permutes the
    v5e channels with the slots; at fp64 the model is invariant to reduction order."""
    from scmd.model.cli import permutation_invariance

    r = permutation_invariance(Scmd(cfg(anchor="late", n_core=3)), perms=24, dtype="fp64",
                               device="cpu", chunk=8)
    assert r["rel_err"] < 1e-12, r
    assert r["argmax_agree"] == 1.0, r


def test_the_same_example_padded_to_two_K_buckets_gives_the_same_loss():
    """K-bucketing (`K ∈ {16, 32, …}`): an example with five real slots, padded to 16 and to 32.
    Padded slots are `ROLE_PAD`, handle −1, masked. The loss and every real logit agree to fp64
    reduction order; the extra pointer columns are `-inf`. The negative control makes one padded
    slot of the 32-bucket real, and the loss moves."""
    c = cfg(anchor="late", n_core=3, k_max=32, index_pool=48)
    m = Scmd(c).double().eval()
    b32 = batch(c, b=1, real=5)
    b16 = dict(b32)
    for key in ("premise", "premise_len", "premise_mask", "slot_handle", "premise_role"):
        b16[key] = b32[key][:, :16]
    assert int(b32["premise_mask"].sum()) == 5 and b32["slot_handle"][0, 5:].eq(-1).all()
    assert b32["premise_role"][0, 5:].eq(ROLE_PAD).all()
    corr = MdlmObjective(p_tac=0.0, seed=2).draw(b32)
    with torch.no_grad():
        s32, s16 = _scored(m, b32, corr), _scored(m, b16, corr)
        l32 = m.decode(encode(m, b32), corr.y_noisy)
        l16 = m.decode(encode(m, b16), corr.y_noisy)
        assert torch.allclose(s32.losses, s16.losses, rtol=1e-12, atol=0)
        v = c.v_out
        # `-inf` (the `<mask>` column) is close to itself; everything else to fp64 reduction order.
        assert torch.allclose(l32[..., : v + 5], l16[..., : v + 5], rtol=1e-12, atol=1e-12)
        assert torch.isneginf(l32[..., v + 5:]).all() and torch.isneginf(l16[..., v + 5:]).all()
        leak = dict(b32, premise=b32["premise"].clone(), premise_len=b32["premise_len"].clone(),
                    premise_mask=b32["premise_mask"].clone(),
                    slot_handle=b32["slot_handle"].clone(),
                    premise_role=b32["premise_role"].clone())
        used = set(b32["slot_handle"][0].tolist())
        leak["premise_len"][0, 20], leak["premise_mask"][0, 20] = 4, True
        leak["slot_handle"][0, 20] = next(h for h in range(48) if h not in used)
        leak["premise_role"][0, 20] = ROLE_FIRST_KIND
        leak["premise"][0, 20, :4] = torch.tensor([c.index_base + int(leak["slot_handle"][0, 20]),
                                                  N_SPECIAL, N_SPECIAL + 1, N_SPECIAL + 2])
        moved = _scored(m, leak, corr)
    assert float((moved.losses - s32.losses).abs().max()) > 1e-6, "a 6th real slot changed nothing"


# ══ the AR arm and training ══════════════════════════════════════════════════════════════════════
def test_matched_ar_builds_and_runs_on_the_v5e_id_layout():
    """§9's baseline on the new layout: the same config but `causal`, the same parameters, and an AR
    loss over a proof carrying pointers, core tokens and the v5e channels."""
    from scmd.model.objective import ArObjective

    c = cfg(anchor="late", n_core=3)
    ar = c.matched_ar()
    assert [f for f in c.__dataclass_fields__ if getattr(c, f) != getattr(ar, f)] == ["causal"]
    m, a = Scmd(c), Scmd(ar)
    assert a.n_params() == m.n_params() == c.expected_params()
    bt = batch(c)
    bt["proof"][:, 7] = V + 1                                    # a core token, written
    terms = ArObjective()(a, bt)
    assert torch.isfinite(terms.loss_sum) and terms.ptr_gold_n == 2 * bt["proof"].shape[0]
    terms.loss_sum.backward()
    assert all(torch.isfinite(p.grad).all() for p in a.parameters() if p.grad is not None)


def test_every_v5e_parameter_is_reached_by_the_loss():
    """`[S10]`'s exit criterion on the v5e model: the index table, `U`, the role table and the core
    rows all train. Accumulated over draws, as the pre-v5e test does, because `ptr_in` and the
    handle rows are reached only through some positions."""
    c = cfg(anchor="late", n_core=3)
    m = Scmd(c)
    bt = batch(c, b=3)
    obj = MdlmObjective(p_tac=0.0, seed=0)
    for _ in range(6):
        obj(m, bt).loss_sum.backward()
    dead = [n for n, p in m.named_parameters() if p.grad is None or not bool(p.grad.any())]
    assert not dead, f"parameters the loss never reached: {dead}"


def test_the_v5e_paths_add_no_graph_break_under_dynamo():
    """`torch.compile`'s constraint MEASURED rather than read off the source: dynamo's own count of
    graph breaks in `encode` and in `decode` is the pre-v5e twin's under both anchoring modes. The
    pre-v5e breaks are the documented ones (`SetEncoder.forward`'s `bool(bad.any())` guard, the
    decoder's `bool(is_ptr.any())`); the v5e paths add none, because every switch is static and the
    anchoring is comparisons, a `bmm` and `where`s."""
    import torch._dynamo as dynamo

    from scmd.model.objective import V5E_KEYS

    def breaks(c: ScmdConfig) -> tuple[int, int]:
        m = Scmd(c).eval()
        bt = batch(c)
        kw = {key: bt[key] for key in V5E_KEYS if key in bt}
        try:
            dynamo.reset()
            e = dynamo.explain(lambda: m.encode(
                bt["target"], bt["premise"], target_mask=bt["target_mask"],
                premise_len=bt["premise_len"], premise_mask=bt["premise_mask"], **kw))()
            enc = encode(m, bt)
            dynamo.reset()
            d = dynamo.explain(lambda: m.decode(enc, bt["proof"]))()
        finally:
            dynamo.reset()
        return e.graph_break_count, d.graph_break_count

    base = breaks(cfg(index_pool=0, n_roles=0))
    for anchor in ("none", "late"):
        assert breaks(cfg(anchor=anchor, n_core=3)) == base, anchor
