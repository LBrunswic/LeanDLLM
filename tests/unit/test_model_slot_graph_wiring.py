"""V-C3a wired into `SetEncoder` (`slot_refine=`) and `Scmd.encode` (WP-S2, 2026-10-26).

The block sits after slot pooling and before late anchoring, so its refined vectors reach the target
stream's anchors, the slot memory's anchors, the pointer key and the decoder's `pointer_input` /
`core_input`. What is checked here, through the real model:

  * the knob on is A0 at step 0, bit for bit (eager, fp32) — the logits, given shared weights;
  * the graph the encoder builds is the hand-derived one (`Encoded.slot_adj`);
  * fp64 slot-permutation EQUIVARIANCE with the block live: the loss to 1e-12, the pointer logits
    permuted (`test_model_v5e._permute`); and the negative control — moving the handles without their
    slots — moves the loss, so the test is looking at the graph;
  * padded slots stay exactly zero through the encoder; flipping one edge moves Δ;
  * the refusals run both ways (GAP-M3-001), and the tiers, the arm table and the checkpoint key.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any
from unittest import mock

import pytest

torch = pytest.importorskip("torch")

from test_model_v5e import _permute, batch  # noqa: E402

from scmd.common.schemas import MASK_ID  # noqa: E402
from scmd.model import slot_graph as SG  # noqa: E402
from scmd.model.objective import MdlmObjective, encode_batch  # noqa: E402
from scmd.model.scmd import MICRO_V6, PILOT_V6, SMALL_V6, TIERS, Scmd, ScmdConfig  # noqa: E402

#: `test_model_v5e`'s miniature, at K = 10 (its K = 8 is the block's head count, which
#: `ScmdConfig` refuses as a K-sized axis) and with a 3-row core.
V, K, H, ROLES = 64, 10, 16, 5


@pytest.fixture(autouse=True)
def _one_thread():
    """One intra-op thread: these models are tiny, and a 12-thread pool on node1 under a view build
    costs them an order of magnitude (`test_train_v6_mgraph_probe` measured 30x)."""
    n = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        yield
    finally:
        torch.set_num_threads(n)


def cfg(**kw: Any) -> ScmdConfig:
    base: dict[str, Any] = {"vocab_size": V, "d": 24, "h": 2, "n_enc": 1, "n_dec": 1, "lt": 12,
                            "ly": 10, "lp": 6, "k_max": K, "index_pool": H, "n_roles": ROLES,
                            "init_seed": 0, "anchor": "late", "n_core": 3}
    base.update(kw)
    return ScmdConfig(**base)


def _live(m: Scmd, seed: int = 11, scale: float = 0.3) -> Scmd:
    """The block after some training: every `mgraph` weight non-zero."""
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for n, p in m.mgraph.named_parameters():
            p.copy_(torch.randn(p.shape, generator=g, dtype=p.dtype) * scale
                    + (1.0 if n == "ln.weight" else 0.0))
    return m


def _pair(**kw: Any) -> tuple[Scmd, Scmd]:
    on = Scmd(cfg(slot_graph="mention_bias", **kw))
    off = Scmd(cfg(**kw))
    return on, off


# ══ step 0 is A0 ═════════════════════════════════════════════════════════════════════════════════
@pytest.mark.cpu_int
@pytest.mark.parametrize("mode", ["mention_bias", "attend"])
@pytest.mark.parametrize("core_shown", [False, True])
def test_with_the_knob_on_step_zero_logits_are_the_knob_off_model_s_bit_for_bit(mode, core_shown):
    """Both built with the REAL R9 solve at one seed: every shared tensor (`ptr_q` and `balance`
    included) is identical, the block's `out` is zero, so the encode and the decode are A0's to the
    bit in eager fp32 — `pooled`, `mem`, every logit."""
    on = Scmd(cfg(slot_graph=mode, core_shown=core_shown))
    off = Scmd(cfg(core_shown=core_shown))
    so, sf = on.state_dict(), off.state_dict()
    assert all(torch.equal(so[n], sf[n]) for n in sf), "a shared tensor differs at init"
    assert on.r9_calibration == off.r9_calibration
    bt = batch(on.cfg)
    if core_shown:
        bt["premise"][:, 2, 0] = on.cfg.vocab_size + 1           # a core-headed slot
        bt["slot_handle"][:, 2] = -1
        bt["premise"][:, 0, 3] = on.cfg.vocab_size + 1           # and a mention of it
    on.eval(), off.eval()
    with torch.no_grad():
        eo, ef = encode_batch(on, bt), encode_batch(off, bt)
        assert eo.slot_adj is not None and bool(eo.slot_adj.any()) and ef.slot_adj is None
        assert torch.equal(eo.pooled, ef.pooled) and torch.equal(eo.mem, ef.mem)
        lo, lf = on.decode(eo, bt["proof"]), off.decode(ef, bt["proof"])
    assert torch.equal(lo, lf)


def test_the_encoder_s_graph_is_the_hand_derived_one():
    """`test_model_slot_graph.graph_batch`'s hand-written example through the real encoder: the
    adjacency `Encoded.slot_adj` carries is the hand-derived one (handles, a core-headed slot,
    padding, the diagonal), so the model and the module test agree on the graph."""
    from test_model_slot_graph import LP, LT, N_CORE, V_TOK, WANT_ADJ, graph_batch
    from test_model_slot_graph import H as GH
    from test_model_slot_graph import K as GK
    c = ScmdConfig(vocab_size=V_TOK, d=24, h=2, n_enc=1, n_dec=1, lt=LT, ly=8, lp=LP, k_max=GK,
                   index_pool=GH, n_roles=ROLES, n_core=N_CORE, anchor="late", core_shown=True,
                   slot_graph="mention_bias")
    m = Scmd(c).eval()
    bt = graph_batch()
    bt["proof"] = torch.full((2, 8), 5, dtype=torch.long)
    bt["premise_role"] = torch.where(bt["premise_mask"], torch.full_like(bt["slot_handle"], 2),
                                     torch.zeros_like(bt["slot_handle"]))
    with torch.no_grad():
        enc = encode_batch(m, bt)
    assert {tuple(x) for x in enc.slot_adj.nonzero().tolist()} == WANT_ADJ


# ══ equivariance, with the block live ════════════════════════════════════════════════════════════
def _fp64_loss(logits: Any, gold: Any, scored: Any) -> Any:
    """Per-position cross-entropy IN fp64 at the scored positions. `MdlmObjective` reports its
    per-position losses in fp32 (measured: a 1-ulp, 4.8e-7 move at a loss of 4.2 when fp64 inputs
    differ by 1e-15), which a 1e-12 bar cannot read; the logits themselves are fp64."""
    import torch.nn.functional as F
    return F.cross_entropy(logits[scored].double(), gold[scored], reduction="none")


@pytest.mark.cpu_int
@pytest.mark.parametrize("core_shown", [False, True])
def test_fp64_slot_permutation_equivariance_with_the_block_live(core_shown):
    """[S9]'s bar with the block live: permute the slots with their handles, roles and the proof's
    pointer ids, and the fp64 loss moves by <= 1e-12 relative (the worst position over the scale, and
    the sum), the graph permutes with them and the pointer logits follow the slots. The NEGATIVE
    CONTROL leaves the handles behind — every index token then names another slot, so the graph and
    the anchors are rewired — and the loss moves."""
    c = cfg(slot_graph="mention_bias", core_shown=core_shown)
    m = _live(Scmd(c)).double().eval()
    bt = batch(c)
    g = torch.Generator().manual_seed(5)
    c0 = MdlmObjective(p_tac=0.0, seed=1).draw(bt)
    scored = c0.y_noisy == MASK_ID
    assert bool(scored.any())
    with torch.no_grad():
        e0 = encode_batch(m, bt)
        logits0 = m.decode(e0, c0.y_noisy)
        ref = _fp64_loss(logits0, bt["proof"], scored)
        assert bool(e0.slot_adj.any()) and ref.dtype == torch.float64
        for _ in range(6):
            p = torch.randperm(K, generator=g)
            pb = _permute(bt, p, c)
            inv = torch.empty_like(p)
            inv[p] = torch.arange(K)
            y = c0.y_noisy
            yp = torch.where((y >= c.v_out) & (y < c.v_out + K), c.v_out + inv[(y - c.v_out).clamp(0, K - 1)], y)
            e1 = encode_batch(m, pb)
            assert torch.equal(e1.slot_adj, e0.slot_adj[:, p][:, :, p]), "the graph did not permute"
            logits1 = m.decode(e1, yp)
            got = _fp64_loss(logits1, pb["proof"], scored)
            rel = float((got - ref).abs().max() / ref.abs().max())
            tot = abs(float(got.sum() - ref.sum())) / abs(float(ref.sum()))
            assert rel <= 1e-12 and tot <= 1e-12, (rel, tot)
            v = c.v_out
            want = torch.cat([logits0[..., :v], logits0[..., v:][..., p]], dim=-1)
            fin = torch.isfinite(want)
            assert torch.equal(fin, torch.isfinite(logits1))
            assert torch.allclose(logits1[fin], want[fin], rtol=1e-12, atol=1e-12)
        bad = _permute(bt, p, c, handles=False)
        moved = _fp64_loss(m.decode(encode_batch(m, bad), yp), bad["proof"], scored)
    assert float((moved - ref).abs().max()) > 1e-6


def test_padded_slots_stay_exactly_zero_and_one_edge_moves_delta_through_the_encoder():
    c = cfg(slot_graph="mention_bias")
    m = _live(Scmd(c)).eval()
    bt = batch(c, real=5)
    with torch.no_grad():
        with m.mgraph.capturing() as cap:
            enc = encode_batch(m, bt)
    pad = ~bt["premise_mask"]
    assert bool(pad.any()) and float(enc.pooled[pad].abs().sum()) == 0.0
    assert torch.isfinite(enc.pooled).all() and float(cap["delta"][bt["premise_mask"]].abs().sum()) > 0
    flip = cap["adj"].clone()
    flip[0, 0, 3] = ~flip[0, 0, 3]
    with torch.no_grad():
        d0 = m.mgraph(cap["pooled"], cap["slot_mask"], cap["adj"], cap["tmen"])
        d1 = m.mgraph(cap["pooled"], cap["slot_mask"], flip, cap["tmen"])
    assert not torch.equal(d0[0], d1[0]) and torch.equal(d0[1], d1[1])


def test_the_graph_and_the_block_are_static_no_sync_and_no_data_dependent_shape():
    """`torch.compile`'s constraint, on the source (`test_model_v5e`'s rule for the anchoring path):
    no `.item()`, no `bool(tensor)`, no `nonzero` / `tolist` / `unique`, no `int(` on a tensor."""
    import inspect

    from scmd.model.encoder import SetEncoder
    for fn in (SetEncoder._mention_graph, SetEncoder._core_match, SG.mention_adjacency,
               SG.edge_types, SG.SlotMentionBias.forward, SG.SlotMentionBias.bias):
        src = inspect.getsource(fn)
        for bad in (".item()", "bool(", "nonzero", ".tolist(", "unique(", "int("):
            assert bad not in src, (fn.__name__, bad)


# ══ the refusals, both ways ══════════════════════════════════════════════════════════════════════
def test_slot_refine_without_the_knob_and_the_knob_without_slot_refine_are_both_refused():
    on, off = _pair()
    bt = batch(on.cfg)
    args = (bt["target"], bt["target_mask"], bt["premise"], bt["premise_len"], bt["premise_mask"])
    kw = {"slot_handle": bt["slot_handle"], "premise_role": bt["premise_role"],
          "slot_in": on.ptr.ptr_in}
    with pytest.raises(ValueError, match="slot_refine"):
        on.encoder(*args, **kw)
    with pytest.raises(ValueError, match="slot_refine"):
        off.encoder(*args, **kw, slot_refine=on.mgraph)
    assert on.encoder(*args, **kw, slot_refine=on.mgraph).slot_adj is not None


def test_the_encoder_refuses_the_knob_without_late_anchoring():
    from scmd.model.encoder import SetEncoder
    with pytest.raises(ValueError, match="anchor"):
        SetEncoder(vocab_size=V, d=8, h=2, n_layers=1, lt=12, lp=6, k_max=K, index_pool=H,
                   slot_graph="mention_bias")
    with pytest.raises(ValueError, match="must be one of"):
        SetEncoder(vocab_size=V, d=8, h=2, n_layers=1, lt=12, lp=6, slot_graph="graph")


# ══ the tiers, the arm table, the checkpoint key, the FLOPs ══════════════════════════════════════
MGRAPH_TIERS = {"pilot_v6_mgraph": (PILOT_V6, "mention_bias"), "pilot_v6_mgraph_attend": (PILOT_V6, "attend"),
                "micro_v6_mgraph": (MICRO_V6, "mention_bias"), "micro_v6_mgraph_attend": (MICRO_V6, "attend"),
                "small_v6_mgraph": (SMALL_V6, "mention_bias")}


@pytest.mark.parametrize("name", sorted(MGRAPH_TIERS))
def test_each_tier_is_its_v6_base_with_the_one_field(name):
    from dataclasses import fields
    base, mode = MGRAPH_TIERS[name]
    t = TIERS[name]
    assert [f.name for f in fields(t) if getattr(t, f.name) != getattr(base, f.name)] == ["slot_graph"]
    assert t.slot_graph == mode
    assert t.expected_params() - base.expected_params() == SG.SlotMentionBias.expected_params(base.d, mode=mode)


def test_the_pilot_arm_is_47_876_657_parameters_and_its_twin_48_fewer():
    assert TIERS["pilot_v6_mgraph"].expected_params() == 47_744_513 + 132_144 == 47_876_657
    assert TIERS["pilot_v6_mgraph_attend"].expected_params() == 47_876_657 - 48
    assert TIERS["micro_v6_mgraph"].expected_params() == 7_677_697 + 66_096


def test_the_tiers_read_the_ambient500_arm_and_are_told_apart_by_their_weights():
    from scmd.eval.smoke import UNDECIDABLE_FROM_WEIGHTS, tier_key
    from scmd.train import v5e as V
    for name in MGRAPH_TIERS:
        assert V.arm_of(name) == "ambient500" and name in V.V6_TIERS
        assert name not in UNDECIDABLE_FROM_WEIGHTS
        assert [n for n, c in TIERS.items() if tier_key(c) == tier_key(TIERS[name])] == [name]
    # the mode is the key's last component, and an off tier's key is the tuple it always was
    assert tier_key(TIERS["pilot_v6_mgraph"])[-1] == "mention_bias"
    assert tier_key(TIERS["pilot_v6_mgraph_attend"])[-1] == "attend"
    assert tier_key(PILOT_V6) == tier_key(replace(TIERS["pilot_v6_mgraph"], slot_graph="none"))


@pytest.mark.parametrize("mode", ["mention_bias", "attend"])
def test_tier_of_checkpoint_reads_the_block_and_its_mode_off_a_real_state_dict(mode):
    from scmd.eval.smoke import tier_of_checkpoint
    name = "small_v6_mgraph" if mode == "mention_bias" else None
    c = replace(SMALL_V6, slot_graph=mode, r9_calibrate=False)
    with mock.patch.object(Scmd, "_calibrate_pointer", lambda self, gen: {}):
        sd = Scmd(c).state_dict()
    tensors = {f"model/{k}": v for k, v in sd.items()}
    assert ("model/mgraph.q.weight" in tensors) and (("model/mgraph.edge.weight" in tensors)
                                                      == (mode == "mention_bias"))
    # `small_v6` has no attend twin in the registry: its bytes match no tier, which is the designed
    # answer for an unregistered geometry, never a nearest match
    assert tier_of_checkpoint(tensors) == name
    off = {k: v for k, v in tensors.items() if not k.startswith("model/mgraph.")}
    assert tier_of_checkpoint(off) == "small_v6"


def test_the_flop_term_is_added_only_with_the_knob_and_is_under_a_tenth_of_a_percent():
    from scmd.train.run import flops_per_example, real_flops_per_example
    for base in (PILOT_V6, MICRO_V6):
        for mode in ("mention_bias", "attend"):
            on = replace(base, slot_graph=mode)
            f0, f1 = flops_per_example(base), flops_per_example(on)
            k, d, a = base.k_max, base.d, SG.D_ATTN
            assert f1.enc_proj - f0.enc_proj == 2.0 * k * d * a * 4
            assert f1.enc_attn - f0.enc_attn == 4.0 * k * k * a
            for f in ("dec_proj", "dec_self_attn", "dec_cross_attn", "out_head"):
                assert getattr(f1, f) == getattr(f0, f)
            assert (f1.forward - f0.forward) / f0.forward < 1e-3
            r0 = real_flops_per_example(base, t=300, s1=4000, s2=200_000, k=40, ly=64)
            r1 = real_flops_per_example(on, t=300, s1=4000, s2=200_000, k=40, ly=64)
            assert r1.forward - r0.forward == 2.0 * 40 * d * a * 4 + 4.0 * 40 * 40 * a
    assert flops_per_example(PILOT_V6) == flops_per_example(replace(PILOT_V6))


@pytest.mark.cpu_int
def test_the_pilot_arm_carries_a0_s_r9_solve_and_global_rng_and_its_own_count(fixture_sha):
    """`pilot_v6_mgraph` built as A0's trunk tier is (`test_model_tree_inert.pilot_fingerprint`, one
    thread): its R9 record is the inert golden's `pilot_v6` record to 1e-12 — the solve runs on A0's
    function, before the block exists — the global RNG ends where A0's does, and the count is the
    formula's 47,876,657. (~30 s on node1.)"""
    import json
    from pathlib import Path

    from test_model_tree_inert import R9_FIELDS, pilot_fingerprint
    golden = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "model_mgraph_inert_golden.json"
    fixture_sha(golden)
    want = json.loads(golden.read_text(encoding="utf-8"))["pilot_v6"]
    got = pilot_fingerprint(TIERS["pilot_v6_mgraph"])
    assert got["n_params"] == 47_876_657 == TIERS["pilot_v6_mgraph"].expected_params()
    for f in R9_FIELDS:
        assert got["r9"][f] == pytest.approx(want["r9"][f], rel=1e-12, abs=1e-15), f
    assert got["rng_after_sha256"] == want["rng_after_sha256"]
    shared = {k for k, *_ in want["keys"]}
    assert shared < {k for k, *_ in got["keys"]}
    assert all(k.startswith("mgraph.") for k in {k for k, *_ in got["keys"]} - shared)
