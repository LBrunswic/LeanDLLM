"""A6's model half (X-083 phase 2): the DV input (R6/P-5), the pointer-over-declarations output, the
DV tiers, and [S9]'s permutation invariance restated on entries with their anchors.

`unit` tier: CPU, the `small_v6_dv` geometry (d = 48), hand-made and seeded examples built by the
real allocator (`_dv_standin`).
"""
from __future__ import annotations

import random
from dataclasses import replace

import pytest

torch = pytest.importorskip("torch")

from _dv_standin import example_hand, example_random  # noqa: E402

from scmd.common.schemas import MASK_ID  # noqa: E402
from scmd.model.dv import (DvLayout, DvModule, dv_sampling_mask, proof_candidates,  # noqa: E402
                           couple_of_from_proof)
from scmd.model.scmd import (MICRO_V6, MICRO_V6_DV, PILOT_V6, PILOT_V6_DV, SMALL_V6,  # noqa: E402
                             SMALL_V6_DV, TIERS, Scmd, ScmdConfig, build)
from scmd.train.dv import collate_dv  # noqa: E402

LY = 12


def _batch(cfg, exs, ly=LY):
    return collate_dv(exs, v_out=cfg.v_out, ly=ly, dynamic_size=cfg.dynamic_size)


def _examples(n=3, seed=0):
    rng = random.Random(seed)
    return [example_hand()] + [example_random(rng, i=i + 1) for i in range(n)]


@pytest.fixture(scope="module")
def small():
    return build("small_v6_dv").double().eval()


# ── the tiers ────────────────────────────────────────────────────────────────────────────────────
#: Parameter counts [d] from `ScmdConfig.expected_params`, asserted against the built module. The
#: DV delta over the v6 twin: − the 500 core rows − the 2,049-row index table − (`n_roles` − 2) role
#: rows − the unanchored `U` + `DvModule` (`kind` 4d, `decl` d, `unknown` d, `alloc` 4d + 4,
#: `proof_k` d², `bind` d²).
DV_PARAMS = {"pilot_v6_dv": 47_488_005, "micro_v6_dv": 7_418_373, "small_v6_dv": 338_885}


@pytest.mark.parametrize("name", sorted(DV_PARAMS))
def test_the_dv_tiers_are_pilot_v6_with_the_switch_on_and_their_counts_are_the_formula(name):
    cfg = TIERS[name]
    base = {"pilot_v6_dv": PILOT_V6, "micro_v6_dv": MICRO_V6, "small_v6_dv": SMALL_V6}[name]
    assert cfg.dv and cfg.dynamic_size == 2048 and cfg.n_core == 0 and cfg.index_pool == 0
    assert cfg.dv_bind_layer == cfg.n_dec // 2 >= 1
    for f in ("vocab_size", "d", "h", "n_enc", "n_dec", "lt", "ly", "lp", "k_max", "slot_pack"):
        assert getattr(cfg, f) == getattr(base, f), f
    assert cfg.v_out == 2560
    assert cfg.expected_params() == DV_PARAMS[name]
    d = cfg.d
    delta = (DvModule.expected_params(d, bind=True) - d * base.n_core
             - d * (base.index_pool + 1) - d * (base.n_roles - 2) - d)
    assert cfg.expected_params() - base.expected_params() == delta


@pytest.mark.parametrize("name", ["micro_v6_dv", "small_v6_dv"])
def test_the_built_module_has_exactly_the_formulas_parameters_and_no_D_axis(name):
    m = build(name)
    assert m.n_params() == DV_PARAMS[name] == m.cfg.expected_params()
    assert not [n for n, p in m.named_parameters() if 2048 in tuple(p.shape)], (
        "R6: no parameter has a |D| axis (no per-id row)")
    m.assert_no_k_axis()
    assert m.summary()["dv"] == {"dynamic_size": 2048, "dv_bind_layer": m.cfg.n_dec // 2,
                                 "cross_att_init_std": 0.1}         # R21


@pytest.mark.cpu_int
def test_the_pilot_dv_tier_builds_to_its_count():
    assert build("pilot_v6_dv").n_params() == DV_PARAMS["pilot_v6_dv"]


def test_a_dv_model_shares_every_common_parameter_with_its_non_dv_twin_and_the_global_rng():
    """The DV module is built AFTER the shared init from `derive(init_seed, "dv")` (the tree's rule):
    every other tensor is the twin's draw bit for bit, and the global RNG ends where the twin's does."""
    twin_cfg = replace(SMALL_V6_DV, dv=False, dynamic_size=0, dv_bind_layer=0, r9_calibrate=False)
    torch.manual_seed(5)
    twin = Scmd(twin_cfg)
    after_twin = torch.get_rng_state()
    torch.manual_seed(5)
    m = Scmd(SMALL_V6_DV)
    assert torch.equal(torch.get_rng_state(), after_twin)
    sd, tw = m.state_dict(), twin.state_dict()
    assert set(sd) - set(tw) == {n for n in sd if n.startswith("dv.")}
    assert set(tw) <= set(sd)
    # R9's DV solve (WP-E3) moves exactly the two calibrated tensors, as the non-DV solve does
    calibrated = {"ptr.ptr_q.weight", "ptr.balance"}
    for n in tw:
        if n not in calibrated:
            assert torch.equal(sd[n], tw[n]), n
    scale = m.r9_calibration["scale"]
    assert torch.allclose(sd["ptr.ptr_q.weight"], tw["ptr.ptr_q.weight"] * scale)
    assert float(sd["ptr.balance"]) == pytest.approx(m.r9_calibration["balance"])
    assert float(m.dv.bind.weight.detach().abs().max()) == 0.0, "the binder copy starts at zero"


def test_the_config_refuses_every_knob_the_switch_makes_meaningless():
    with pytest.raises(ValueError, match="without dv"):
        replace(SMALL_V6, dynamic_size=2048)
    with pytest.raises(ValueError, match="without dv"):
        replace(SMALL_V6, dv_bind_layer=1)
    with pytest.raises(ValueError, match="dynamic_size"):
        replace(SMALL_V6_DV, dynamic_size=0)
    with pytest.raises(ValueError, match="dv_bind_layer"):
        replace(SMALL_V6_DV, dv_bind_layer=SMALL_V6_DV.n_dec)
    for f, v in (("n_core", 500), ("index_pool", 2048), ("ptr_gate", True), ("causal", True),
                 ("target_pointers", True)):
        with pytest.raises(ValueError, match="dv=True with"):
            replace(SMALL_V6_DV, **{f: v})
    assert isinstance(SMALL_V6_DV, ScmdConfig) and MICRO_V6_DV.dv and PILOT_V6_DV.dv


def test_a_dv_model_refuses_the_static_paths_and_a_static_model_refuses_the_dv_ones(small):
    b = _batch(small.cfg, _examples(1))
    with pytest.raises(ValueError, match="encode_dv"):
        small.encode(b["target"], b["premise"], target_mask=b["target_mask"],
                     premise_len=b["premise_len"], premise_mask=b["premise_mask"])
    with pytest.raises(ValueError, match="dv=True"):
        build("small_v6").encode_dv(b)
    bad = dict(b)
    del bad["p_first"]
    with pytest.raises(ValueError, match="p_first"):
        small.encode_dv(bad)
    bad = dict(b, premise_role=torch.zeros_like(b["premise_len"]))
    with pytest.raises(ValueError, match="premise_role"):
        small.encode_dv(bad)


# ── the output space ─────────────────────────────────────────────────────────────────────────────
def test_the_output_is_vocab_entries_target_proof_and_allocate_with_the_hard_rules(small):
    b = _batch(small.cfg, _examples(2))
    with torch.no_grad():
        denc = small.encode_dv(b)
        y = b["proof"].clone()
        y[:, ::2] = MASK_ID
        lg = small.decode_dv(denc, y)
    lay = small.dv_layout(denc, LY)
    assert lay == DvLayout(*b["dv_layout"])
    assert lg.shape == (b["proof"].shape[0], LY, lay.n_out)
    assert bool(torch.isneginf(lg[..., MASK_ID]).all()), "<mask> is never an output (fix 3)"
    # an absent entry is -inf; a target position that is not a binder is -inf
    ent = lg[..., lay.entry_base:lay.target_base]
    assert bool(torch.isneginf(ent[~b["premise_mask"].unsqueeze(1).expand_as(ent)]).all())
    tgt = lg[..., lay.target_base:lay.proof_base]
    binder = b["t_decl"] & b["target_mask"] & ((b["t_kind"] == 1) | (b["t_kind"] == 2))
    assert bool(torch.isneginf(tgt[~binder.unsqueeze(1).expand_as(tgt)]).all())
    assert bool(torch.isfinite(tgt[binder.unsqueeze(1).expand_as(tgt)]).all())
    # the proof block: q < t, and q a committed declaration or still masked
    prf = lg[..., lay.proof_base:lay.alloc_base]
    ok = proof_candidates(y, lay, resolved_only=False)
    assert bool(torch.isneginf(prf[~ok]).all()) and bool(torch.isfinite(prf[ok]).all())
    assert bool(torch.isfinite(lg[..., lay.alloc_base:]).all())
    # the gold is always admissible under the training rule, at every masked position
    gold = b["proof"]
    assert bool(torch.isfinite(lg.gather(-1, gold.unsqueeze(-1)).squeeze(-1)[y == MASK_ID]).all())


def test_D6_at_sampling_admits_only_committed_declarations(small):
    b = _batch(small.cfg, [example_hand()])
    lay = DvLayout(*b["dv_layout"])
    gold = b["proof"]
    y = gold.clone()
    y[0, 1] = MASK_ID                      # the binder y masked, its use at 3 masked too (R14)
    y[0, 3] = MASK_ID
    with torch.no_grad():
        lg = small.decode_dv(small.encode_dv(b), y)
    s = dv_sampling_mask(lg, y, lay)
    assert bool(torch.isfinite(lg[0, 3, lay.proof_base + 1])), "training rule: a masked binder"
    assert bool(torch.isneginf(s[0, 3, lay.proof_base + 1])), "D6: not yet a declaration"
    y2 = gold.clone()
    y2[0, 3] = MASK_ID
    with torch.no_grad():
        lg2 = small.decode_dv(small.encode_dv(b), y2)
    assert bool(torch.isfinite(dv_sampling_mask(lg2, y2, lay)[0, 3, lay.proof_base + 1]))
    assert torch.equal(couple_of_from_proof(gold, lay), b["couple_of"])


# ── the input: anchors, not rows ─────────────────────────────────────────────────────────────────
def test_no_id_number_reaches_the_model_renumbering_entries_changes_nothing_but_the_labels(small):
    """R6: the D-ids are labels. The batch carries no D-id at all — two examples whose allocations
    differ only by the numbers (here: the same example served twice) give identical inputs — and the
    collate's columns are positions and entry indices, never `dyn`."""
    ex = example_hand()
    b = _batch(small.cfg, [ex])
    keys = {k for k in b if k not in ("spans", "dv_layout")}
    assert not any("dyn" in k for k in keys)
    assert int(b["proof"].max()) < DvLayout(*b["dv_layout"]).n_out


def test_a_use_reads_its_declarations_anchor_and_an_unresolved_one_reads_unknown(small):
    b = _batch(small.cfg, [example_hand()])
    lay = DvLayout(*b["dv_layout"])
    gold = b["proof"]
    with torch.no_grad():
        denc = small.encode_dv(b)
        from scmd.model.dv import proof_inputs
        f = proof_inputs(gold, lay, denc)
        # the hand example's proof: 24, alloc(term), 25, use y (q=1), entry 1, target binder 1, eos
        assert f["decl"][0].tolist()[:3] == [False, True, False]
        assert bool(f["in_p"][0, 3]) and int(f["q"][0, 3]) == 1 and bool(f["binder_live"][0, 3])
        assert bool(f["in_e"][0, 4]) and int(f["j"][0, 4]) == 1
        assert bool(f["in_t"][0, 5]) and int(f["p"][0, 5]) == 1
        assert f["kind"][0].tolist()[:6] == [0, 1, 0, 1, 3, 2]
        # a different binder anchor (the entry the use names) moves the use's output
        y1 = gold.clone()
        y1[0, 4] = lay.entry_base + 2
        a = small.decode_dv(denc, gold)
        c = small.decode_dv(denc, y1)
        fin = torch.isfinite(a[0, 4]) & torch.isfinite(c[0, 4])
        assert float((a[0, 4][fin] - c[0, 4][fin]).abs().max()) > 1e-6


def test_a_stubs_anchor_is_pooled_over_its_mentions_P5(small):
    """R13 + P-5: the stub (entry 0, constant 200) has no statement; its pooled key is the mean
    encoder state over its mentions (in entry 1 and in the target), so changing a mention's CONTEXT
    moves it, while a shown entry's key is its own slot's pool."""
    ex = example_hand()
    b = _batch(small.cfg, [ex])
    assert b["entry_stub"][0].tolist() == [True, False, False]
    with torch.no_grad():
        p0 = small.encode_dv(b).pooled[0].clone()
        b2 = {k: (v.clone() if hasattr(v, "clone") else v) for k, v in b.items()}
        b2["target"][0, 0] += 1                    # the target's first token (context of ⟨200⟩)
        p1 = small.encode_dv(b2).pooled[0]
    assert float((p0[0] - p1[0]).abs().max()) > 1e-9, "the stub's key reads its target mention"
    assert float((p0[1:] - p1[1:]).abs().max()) == 0.0, "a shown entry's key is its own pool"


def test_the_binder_copy_acts_only_through_a_visible_use_of_a_visible_proof_binder(small):
    """`bind` (the mid-stack copy, `DvModule`) starts at zero, so at init it is inert; once non-zero it
    moves the output (the decoder is bidirectional, so every position may move) — but ONLY when the
    canvas holds a visible use of a visible proof binder: mask the use (position 3) and it is inert
    again, whatever its weights."""
    b = _batch(small.cfg, [example_hand()])
    m = build("small_v6_dv").double().eval()
    masked_use = b["proof"].clone()
    masked_use[0, 3] = MASK_ID

    def run(y):
        with torch.no_grad():
            out = m.decode_dv(m.encode_dv(b), y)
        return torch.where(torch.isfinite(out), out, torch.zeros_like(out))
    before, before_m = run(b["proof"]), run(masked_use)
    with torch.no_grad():
        m.dv.bind.weight.normal_(0.0, 0.5, generator=torch.Generator().manual_seed(0))
    assert float((run(b["proof"]) - before).abs().max()) > 1e-6
    assert float((run(masked_use) - before_m).abs().max()) == 0.0


# ── [S9], restated on entries with their anchors (design note §3) ────────────────────────────────
def _permute_entries(b, perm):
    """Entry j' of the result is entry `perm[j']` of `b`; every reference to an entry (`p_entry`,
    `t_entry`, the proof's entry columns) is relabelled by the same bijection."""
    k = b["premise"].shape[1]
    inv = torch.empty(k, dtype=torch.long)
    inv[perm] = torch.arange(k)
    out = dict(b)
    for f in ("premise", "premise_len", "premise_mask", "entry_stub", "p_kind", "p_decl",
              "p_first", "p_entry"):
        out[f] = b[f][:, perm]
    relabel = lambda e: torch.where(e >= 0, inv[e.clamp(min=0)], e)  # noqa: E731
    out["p_entry"] = relabel(out["p_entry"])
    out["t_entry"] = relabel(b["t_entry"])
    lay = DvLayout(*b["dv_layout"])
    y = b["proof"]
    is_e = (y >= lay.entry_base) & (y < lay.target_base)
    out["proof"] = torch.where(is_e, lay.entry_base + inv[(y - lay.entry_base).clamp(0, k - 1)], y)
    return out


def _perm_err(m, b, perms, *, relabel=True):
    lay = DvLayout(*b["dv_layout"])
    y = b["proof"].clone()
    y[:, 2::3] = MASK_ID
    with torch.no_grad():
        ref = m.decode_dv(m.encode_dv(b), y)
    k = lay.k
    worst = 0.0
    for perm in perms:
        bp = _permute_entries(b, perm)
        yp = bp["proof"].clone() if relabel else b["proof"].clone()
        yp[:, 2::3] = MASK_ID
        with torch.no_grad():
            out = m.decode_dv(m.encode_dv(bp), yp)
        expect = ref.clone()
        expect[..., lay.entry_base:lay.entry_base + k] = ref[..., lay.entry_base:lay.entry_base + k][..., perm]
        fin = torch.isfinite(expect)
        assert torch.equal(fin, torch.isfinite(out)), "the -inf pattern moved"
        num = (out[fin] - expect[fin]).abs().max()
        den = expect[fin].abs().max()
        worst = max(worst, float(num / den))
    return worst


def test_permuting_entries_permutes_the_pointer_block_exactly_fp64(small):
    """[S9] under A6: for a permutation of the shown entries (stubs included, every reference to an
    entry relabelled by the same bijection — `allocate`'s Q4 property makes every permutation the
    per-load shuffle can produce one of these), the joint output equals the original with the entry
    block permuted, at fp64 within `perm_rel_err_fp64_max = 1e-12` (`config/gates.toml` [S9])."""
    b = _batch(small.cfg, [example_hand()] + [example_random(random.Random(3), k=7, i=1)])
    k = b["premise"].shape[1]
    g = torch.Generator().manual_seed(0)
    perms = [torch.randperm(k, generator=g) for _ in range(24)]
    assert _perm_err(small, b, perms) < 1e-12


def test_the_permutation_test_discriminates_a_wrong_relabel_is_order_one(small):
    """The negative control: the same entry permutation with the proof's entry pointers NOT
    relabelled (so the proof now names other entries) is an O(1) change — the tolerance has
    content."""
    b = _batch(small.cfg, [example_hand()])
    k = b["premise"].shape[1]
    perms = [torch.tensor([2, 0, 1])[:k]]
    assert _perm_err(small, b, perms, relabel=False) > 1e-4
