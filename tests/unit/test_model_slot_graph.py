"""V-C3a's slot-graph block (`scmd.model.slot_graph`, `ScmdConfig.slot_graph`; WP-S2, 2026-10-26).

The module, its graph and its knob, at the module level and through a built `Scmd`: the adjacency on a
hand-written batch (handles, a core-headed slot, padding, the diagonal, the target), the parameter
formula against the built block and the built model, no `K`-sized axis, construction that is bitwise
reproducible and draws nothing from the global RNG, the identity at init, and the refusals. The
encoder wiring and its forward-pass properties are `test_model_slot_graph_wiring.py`.
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from unittest import mock

import pytest

torch = pytest.importorskip("torch")

from scmd.model import slot_graph as SG  # noqa: E402
from scmd.model.encoder import SetEncoder  # noqa: E402
from scmd.model.scmd import MICRO_V6, PILOT_V6, SMALL_V6, Scmd  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
PREREG = REPO / "tests" / "fixtures" / "slot_graphs_prereg.json"


def _no_r9():
    return mock.patch.object(Scmd, "_calibrate_pointer", lambda self, gen: {})


# ══ the pre-registered surface ═══════════════════════════════════════════════════════════════════
def test_the_modes_edge_types_and_widths_are_the_pre_registered_ones(fixture_sha):
    fixture_sha(PREREG)
    fx = json.loads(PREREG.read_text(encoding="utf-8"))
    assert sorted(SG.SLOT_GRAPHS) == fx["modes"] and SG.SLOT_GRAPHS[0] == "none"
    assert list(SG.EDGE_TYPES) == fx["edge_types"]
    assert [SG.EDGE_NONE, SG.EDGE_OUT, SG.EDGE_IN, SG.EDGE_MUTUAL, SG.EDGE_SELF] == list(range(5))
    assert (SG.D_ATTN, SG.N_HEADS, SG.HEAD_DIM) == (fx["d_attn"], fx["heads"], fx["d_attn"] // fx["heads"])
    for tier, by_mode in fx["expected_params"].items():
        d = {"pilot_v6": PILOT_V6, "micro_v6": MICRO_V6, "small_v6": SMALL_V6}[tier].d
        for mode, n in by_mode.items():
            assert SG.SlotMentionBias.expected_params(d, mode=mode) == n, (tier, mode)


def test_the_brief_s_parameter_figures():
    """+132,144 (0.277% of 47,744,513) at the pilot, 66,096 at the micro; the twin 48 fewer."""
    assert SG.SlotMentionBias.expected_params(512, mode="mention_bias") == 132_144
    assert SG.SlotMentionBias.expected_params(256, mode="mention_bias") == 66_096
    assert SG.SlotMentionBias.expected_params(512, mode="attend") == 132_096
    assert SG.SlotMentionBias.expected_params(512, mode="none") == 0
    assert round(132_144 / PILOT_V6.expected_params() * 100, 3) == 0.277


# ══ the graph ════════════════════════════════════════════════════════════════════════════════════
#: A hand-written layout: V_tok 20, 4 core rows (V_out 24), K 4, H 8 -> index ids [28, 36), <c> 36.
V_TOK, N_CORE, K, H, LP, LT = 20, 4, 4, 8, 6, 5
IB = V_TOK + N_CORE + K                     # index_base = 28
OVER = IB + H                               # <c> = 36


def _enc() -> SetEncoder:
    return SetEncoder(vocab_size=V_TOK, d=8, h=2, n_layers=1, lt=LT, lp=LP, n_core=N_CORE, k_max=K,
                      index_pool=H, anchor="late", core_shown=True)


def graph_batch() -> dict:
    """Two examples. Example 0: slot 0 (handle 1), slot 1 (handle 5), slot 2 core-headed (core id 21,
    handle -1), slot 3 padding. Example 1: one real slot naming only constants no slot shows."""
    prem = torch.zeros(2, K, LP, dtype=torch.long)
    lens = torch.zeros(2, K, dtype=torch.long)
    # ex 0, slot 0: own handle, a token, η5 (-> slot 1), a token, core 21 (-> slot 2)
    prem[0, 0, :5] = torch.tensor([IB + 1, 7, IB + 5, 8, 21])
    # ex 0, slot 1: own handle, η1 (-> slot 0), η6 (shown by no slot), <c>
    prem[0, 1, :4] = torch.tensor([IB + 5, IB + 1, IB + 6, OVER])
    # ex 0, slot 2: own core token, η1 (-> slot 0), core 22 (shown by no slot); η5 at a DEAD
    # position past its length must not count
    prem[0, 2, :3] = torch.tensor([21, IB + 1, 22])
    prem[0, 2, 4] = IB + 5
    # ex 0, slot 3 is padding, and carries an index id that must never count
    prem[0, 3, 1] = IB + 1
    lens[0, :3] = torch.tensor([5, 4, 3])
    # ex 1, slot 0: own handle 2, then η7 (shown by no slot)
    prem[1, 0, :2] = torch.tensor([IB + 2, IB + 7])
    lens[1, 0] = 2
    handle = torch.tensor([[1, 5, -1, -1], [2, -1, -1, -1]])
    target = torch.tensor([[IB + 5, 9, 21, 9, IB + 1], [IB + 7, 9, 9, 0, 0]])
    tmask = torch.tensor([[True, True, True, True, False], [True, True, True, False, False]])
    return {"target": target, "target_mask": tmask, "premise": prem, "premise_len": lens,
            "premise_mask": lens > 0, "slot_handle": handle}


def _core_match(enc: SetEncoder, ids: torch.Tensor, slot_core: torch.Tensor) -> torch.Tensor:
    """`SetEncoder._anchor_core`'s one-hot, restated: a core id against the slots' core ids."""
    is_core = (ids >= enc.vocab_tok) & (ids < enc.v_out)
    q = torch.where(is_core, ids, torch.full_like(ids, -2))
    return q.unsqueeze(-1) == slot_core.unsqueeze(1)


def graph_of(bt: dict) -> tuple[torch.Tensor, torch.Tensor]:
    enc = _enc()
    b = bt["premise"].shape[0]
    shown = torch.where(bt["premise_mask"], bt["slot_handle"], torch.full_like(bt["slot_handle"], -1))
    flat = bt["premise"].reshape(b, K * LP)
    live = (torch.arange(LP) < bt["premise_len"].unsqueeze(-1)).reshape(b, K * LP)
    core = enc.slot_core_ids(bt["premise"], bt["premise_mask"])
    match = enc._index_positions(flat, shown)[2] | _core_match(enc, flat, core)
    tmatch = enc._index_positions(bt["target"], shown)[2] | _core_match(enc, bt["target"], core)
    return SG.mention_adjacency(match, live, bt["premise_mask"], tmatch, bt["target_mask"])


#: The hand-derived answer for `graph_batch`.
WANT_ADJ = {(0, 0, 1), (0, 0, 2), (0, 1, 0), (0, 2, 0)}
WANT_T = {(0, 1), (0, 2)}


def test_the_adjacency_on_a_hand_written_batch():
    """Handles and a core-headed slot make edges; the diagonal (a slot's own handle / core token),
    a dead position, a padded slot, an unshown constant and `<c>` do not; the target mentions slot 1
    (η5) and slot 2 (core 21) and not slot 0, whose η1 sits at a masked target position."""
    adj, tmen = graph_of(graph_batch())
    assert adj.shape == (2, K, K) and tmen.shape == (2, K) and adj.dtype == torch.bool
    assert {tuple(x) for x in adj.nonzero().tolist()} == WANT_ADJ
    assert {tuple(x) for x in tmen.nonzero().tolist()} == WANT_T


def test_edge_types_are_directed_and_the_diagonal_is_self():
    adj, _ = graph_of(graph_batch())
    t = SG.edge_types(adj)[0]
    assert t[0, 1] == SG.EDGE_MUTUAL and t[1, 0] == SG.EDGE_MUTUAL      # 0 -> 1 and 1 -> 0
    assert t[0, 2] == SG.EDGE_MUTUAL                                    # 0 -> 2 and 2 -> 0
    assert t[1, 2] == SG.EDGE_NONE and t[2, 1] == SG.EDGE_NONE
    assert all(int(t[i, i]) == SG.EDGE_SELF for i in range(K))
    one = torch.zeros(1, 3, 3, dtype=torch.bool)
    one[0, 0, 2] = True
    t1 = SG.edge_types(one)[0]
    assert (int(t1[0, 2]), int(t1[2, 0]), int(t1[0, 1])) == (SG.EDGE_OUT, SG.EDGE_IN, SG.EDGE_NONE)


def test_the_adjacency_refuses_a_mismatched_geometry():
    adj_in = torch.zeros(1, 7, 2, dtype=torch.bool)               # 7 positions is not K·Lp at K = 2
    with pytest.raises(ValueError, match="not K·Lp"):
        SG.mention_adjacency(adj_in, torch.ones(1, 7, dtype=torch.bool), torch.ones(1, 2, dtype=torch.bool),
                             torch.zeros(1, 3, 2, dtype=torch.bool), torch.ones(1, 3, dtype=torch.bool))


# ══ the block ════════════════════════════════════════════════════════════════════════════════════
def _block(d: int = 16, mode: str = "mention_bias", seed: int = 0) -> SG.SlotMentionBias:
    return SG.SlotMentionBias(d, mode=mode, generator=torch.Generator().manual_seed(seed), init_std=0.02)


@pytest.mark.parametrize("mode", ["mention_bias", "attend"])
@pytest.mark.parametrize("d", [48, 256, 512])
def test_the_parameter_formula_equals_the_built_block(mode, d):
    m = _block(d, mode)
    assert sum(p.numel() for p in m.parameters()) == SG.SlotMentionBias.expected_params(d, mode=mode)
    names = sorted(n for n, _ in m.named_parameters())
    graph = ["edge.weight", "target_bias"] if mode == "mention_bias" else []
    assert names == sorted(["k.weight", "ln.bias", "ln.weight", "out.weight", "q.weight", "v.weight",
                            *graph])


def test_the_block_draws_from_its_generator_alone_and_starts_as_the_identity():
    state = torch.get_rng_state()
    a, b = _block(seed=3), _block(seed=3)
    assert torch.equal(torch.get_rng_state(), state), "building the block drew from the global RNG"
    for (n, p), (_, q) in zip(sorted(a.state_dict().items()), sorted(b.state_dict().items())):
        assert torch.equal(p, q), n
    assert not torch.equal(_block(seed=4).q.weight, a.q.weight)
    for z in (a.out.weight, a.edge.weight, a.target_bias):
        assert not z.detach().any()
    assert torch.equal(a.ln.weight, torch.ones(16)) and torch.equal(a.ln.bias, torch.zeros(16))
    # the twin's shared weights are the arm's at one seed: same names, same order, same stream
    t = _block(mode="attend", seed=3)
    for n in ("q.weight", "k.weight", "v.weight", "out.weight", "ln.weight", "ln.bias"):
        assert torch.equal(t.state_dict()[n], a.state_dict()[n]), n


def _inputs(seed: int = 0, b: int = 2, k: int = 5, d: int = 16):
    g = torch.Generator().manual_seed(seed)
    pooled = torch.randn(b, k, d, generator=g)
    mask = torch.ones(b, k, dtype=torch.bool)
    mask[1, 3:] = False
    pooled = pooled * mask.unsqueeze(-1)
    adj = (torch.rand(b, k, k, generator=g) < 0.4) & mask.unsqueeze(-1) & mask.unsqueeze(-2)
    adj &= ~torch.eye(k, dtype=torch.bool)
    tmen = (torch.rand(b, k, generator=g) < 0.5) & mask
    return pooled, mask, adj, tmen


def _live(m: SG.SlotMentionBias, seed: int = 1) -> SG.SlotMentionBias:
    """The block after some training: every weight non-zero."""
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for p in m.parameters():
            p.copy_(torch.randn(p.shape, generator=g) * 0.5)
    return m


@pytest.mark.parametrize("mode", ["mention_bias", "attend"])
def test_at_init_the_block_is_the_identity_bit_for_bit(mode):
    pooled, mask, adj, tmen = _inputs()
    out = _block(mode=mode)(pooled, mask, adj, tmen)
    assert torch.equal(out, pooled)


@pytest.mark.parametrize("mode", ["mention_bias", "attend"])
def test_padded_slots_stay_exactly_zero_and_nothing_is_nan(mode):
    pooled, mask, adj, tmen = _inputs()
    m = _live(_block(mode=mode))
    out = m(pooled, mask, adj, tmen)
    assert torch.isfinite(out).all()
    assert float(out[1, 3:].abs().sum()) == 0.0 and torch.equal(out[1, 3:], pooled[1, 3:])
    assert not torch.equal(out[mask], pooled[mask])
    # an example with no real slot at all: every query still has itself as a key
    none = torch.zeros(1, 5, dtype=torch.bool)
    z = m(torch.zeros(1, 5, 16), none, torch.zeros(1, 5, 5, dtype=torch.bool), none)
    assert torch.isfinite(z).all() and float(z.abs().sum()) == 0.0


def test_flipping_one_edge_moves_delta_and_the_twin_reads_no_graph():
    pooled, mask, adj, tmen = _inputs()
    arm = _live(_block(mode="mention_bias"))
    twin = _live(_block(mode="attend"))
    flip = adj.clone()
    flip[0, 1, 2] = ~flip[0, 1, 2]
    a0, a1 = arm(pooled, mask, adj, tmen), arm(pooled, mask, flip, tmen)
    assert not torch.equal(a0, a1)
    assert not torch.equal(a0[0, 1], a1[0, 1]) and not torch.equal(a0[0, 2], a1[0, 2])
    assert torch.equal(a0[1], a1[1]), "an edge in example 0 moved example 1"
    t2 = tmen.clone()
    t2[0, 4] = ~t2[0, 4]
    assert not torch.equal(arm(pooled, mask, adj, t2), a0), "the target key bias reads nothing"
    assert torch.equal(twin(pooled, mask, adj, tmen), twin(pooled, mask, flip, t2))


def test_the_capture_records_only_inside_capturing():
    pooled, mask, adj, tmen = _inputs()
    m = _live(_block())
    m(pooled, mask, adj, tmen)
    assert m.capture is None
    with m.capturing() as cap:
        out = m(pooled, mask, adj, tmen)
        with pytest.raises(RuntimeError, match="re-entrant"):
            with m.capturing():
                pass
    assert m.capture is None
    assert set(cap) == {"pooled", "slot_mask", "adj", "tmen", "qk", "attn", "delta", "bias"}
    assert torch.equal(torch.where(mask.unsqueeze(-1), cap["pooled"] + cap["delta"], cap["pooled"]), out)


# ══ the knob ═════════════════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("mode", ["mention_bias", "attend"])
@pytest.mark.parametrize("base", [SMALL_V6, MICRO_V6, PILOT_V6], ids=["small", "micro", "pilot"])
def test_the_config_formula_adds_exactly_the_block(base, mode):
    on = replace(base, slot_graph=mode)
    assert on.expected_params() - base.expected_params() == SG.SlotMentionBias.expected_params(base.d, mode=mode)
    assert base.slot_graph == "none"


@pytest.mark.parametrize("mode", ["mention_bias", "attend"])
def test_the_built_model_has_the_formula_s_count_and_no_k_axis(mode):
    cfg = replace(SMALL_V6, slot_graph=mode, r9_calibrate=False)
    torch.manual_seed(0)
    with _no_r9():
        m = Scmd(cfg)
        off = Scmd(replace(cfg, slot_graph="none"))
    assert m.n_params() == cfg.expected_params()
    assert m.k_axis_offenders() == [], m.k_axis_offenders()
    assert sum(p.numel() for p in m.mgraph.parameters()) == SG.SlotMentionBias.expected_params(cfg.d, mode=mode)
    added = set(m.state_dict()) - set(off.state_dict())
    assert added and all(n.startswith("mgraph.") for n in added) and set(off.state_dict()) <= set(m.state_dict())


def test_two_constructions_are_bitwise_identical_and_draw_what_the_none_twin_draws():
    """`_build_mgraph` draws from `derive(init_seed, "mgraph")` alone: two builds are bitwise equal,
    every shared tensor is the knob-off twin's, and the GLOBAL RNG ends where the twin's does."""
    on = replace(SMALL_V6, slot_graph="mention_bias", r9_calibrate=False)
    off = replace(on, slot_graph="none")
    builds, states = [], []
    for cfg in (on, on, off):
        torch.manual_seed(20261026)
        with _no_r9():
            builds.append(Scmd(cfg).state_dict())
        states.append(torch.get_rng_state())
    a, b, z = builds
    assert sorted(a) == sorted(b) and all(torch.equal(a[n], b[n]) for n in a)
    assert all(torch.equal(a[n], z[n]) for n in z), "a shared parameter moved with the knob on"
    assert torch.equal(states[0], states[2]) and torch.equal(states[1], states[2])
    with _no_r9():
        other = Scmd(replace(on, init_seed=1)).state_dict()
    assert not torch.equal(other["mgraph.q.weight"], a["mgraph.q.weight"])


@pytest.mark.parametrize("bad, match", [
    ({"slot_graph": "gnn"}, "must be one of"),
    ({"slot_graph": "mention_bias", "dual_key": True, "sig_split_id": 100}, "dual_key"),
    ({"slot_graph": "mention_bias", "sig_bag": True, "sig_vocab": 64}, "sig_bag"),
    ({"slot_graph": "attend", "target_pointers": True}, "target_pointers"),
    ({"slot_graph": "mention_bias", "k_max": 64, "index_pool": 1024}, "K-sized axis"),
    ({"slot_graph": "mention_bias", "tree": True, "ln": 1024}, "tree"),
])
def test_the_knob_is_refused_where_it_cannot_mean_what_it_says(bad, match):
    with pytest.raises(ValueError, match=match):
        replace(SMALL_V6, **bad)


def test_the_knob_needs_index_tokens_and_late_anchoring_and_is_refused_beside_gnn_and_dv():
    from scmd.model.scmd import SMALL, SMALL_V5E, SMALL_V6_DV
    with pytest.raises(ValueError, match="index_pool"):
        replace(SMALL, slot_graph="mention_bias")
    with pytest.raises(ValueError, match="anchor='late'"):
        replace(SMALL_V5E, slot_graph="mention_bias", anchor="none")
    assert replace(SMALL_V5E, slot_graph="attend").slot_graph == "attend", "core_shown is not required"
    with pytest.raises(ValueError, match="gnn_mp"):
        replace(SMALL_V6, slot_graph="mention_bias", encoder_kind="gnn_mp", mp_rounds=2)
    with pytest.raises(ValueError, match="dv"):
        replace(SMALL_V6_DV, slot_graph="mention_bias")
