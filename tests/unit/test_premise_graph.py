"""S30's model seam — the structural properties `[S30]`'s model rows name, at unit cost.

Everything here runs on `SMALL`-derived configs (the [S9] discipline: the properties are
structural and hold at any width, so the fast tier exercises them and `cpu`/`gpu` confirm at
pilot). The three load-bearing ones: relabeling EQUIVARIANCE (permute slots and adjacency
together, fp64, [S9]'s bar), pad-slot inertness (exactly zero, and flipping pad edges changes
nothing), and the no-K-axis rule holding WITHOUT an exemption.
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest
import torch

from scmd.model.premise_graph import ENCODERS, SigBag, SlotGraphRefiner, resolve
from scmd.model.scmd import SMALL, SMALL_GNN, Scmd, ScmdConfig, TIERS, build

REPO = Path(__file__).resolve().parents[2]
SMALL_SIG = replace(SMALL, sig_bag=True, sig_vocab=96)   # never == K_MAX, the config refuses it
SMALL_BOTH = replace(SMALL_GNN, sig_bag=True, sig_vocab=96)


def _batch(cfg: ScmdConfig, *, seed: int = 3, dtype=torch.float64):
    g = torch.Generator().manual_seed(seed)
    b, k = 2, cfg.k_max
    ids = lambda *sh: torch.randint(8, cfg.vocab_size, sh, generator=g)
    out = {
        "target": ids(b, cfg.lt),
        "target_mask": torch.ones(b, cfg.lt, dtype=torch.bool),
        "premise": ids(b, k, cfg.lp),
        "premise_len": torch.full((b, k), cfg.lp, dtype=torch.long),
        "premise_mask": torch.ones(b, k, dtype=torch.bool),
    }
    # Example 1 carries pad slots: only the first k//2 are real.
    out["premise_mask"][1, k // 2:] = False
    out["premise_len"][1, k // 2:] = 0
    if cfg.encoder_kind == "gnn_mp":
        adj = torch.rand(b, k + 1, k + 1, generator=g) < 0.15
        adj[:, 0, :] = False
        adj[:, :, 0] = False
        d = torch.arange(k + 1)
        adj[:, d, d] = False
        out["slot_adj"] = adj
    if cfg.sig_bag:
        out["slot_sig"] = torch.randint(1, cfg.sig_vocab, (b, k + 1, 6), generator=g)
        out["slot_sig"][1, 1 + k // 2:] = 0     # pad slots carry pad atoms, as collate does
    return out


def _encode(m: Scmd, batch):
    return m.encode(batch["target"], batch["premise"], target_mask=batch["target_mask"],
                    premise_len=batch["premise_len"], premise_mask=batch["premise_mask"],
                    slot_adj=batch.get("slot_adj"), slot_sig=batch.get("slot_sig"))


# ══ the registry is pre-registered ═══════════════════════════════════════════════════════════════
def test_encoder_kinds_match_the_prereg_fixture() -> None:
    fx = json.loads((REPO / "tests" / "fixtures" / "encoder_kinds_prereg.json").read_text())
    assert sorted(ENCODERS) == fx["kinds"]


def test_resolve_is_loud_and_names_the_legal_kinds() -> None:
    with pytest.raises(ValueError, match="gnn_mp"):
        resolve("transformer_xl")


def test_config_refuses_a_knob_that_does_nothing() -> None:
    with pytest.raises(ValueError, match="does nothing|mislabeled"):
        replace(SMALL, mp_rounds=2)          # set + rounds
    with pytest.raises(ValueError, match="mp_rounds"):
        replace(SMALL, encoder_kind="gnn_mp")  # gnn + no rounds


# ══ the K-axis rule holds with NO exemption ══════════════════════════════════════════════════════
@pytest.mark.parametrize("cfg", [SMALL_GNN, SMALL_SIG, SMALL_BOTH], ids=["gnn", "sig", "both"])
def test_no_k_axis_without_an_exemption(cfg: ScmdConfig) -> None:
    Scmd(cfg).assert_no_k_axis()


# ══ params stay a formula ════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("cfg", [SMALL_GNN, SMALL_SIG, SMALL_BOTH], ids=["gnn", "sig", "both"])
def test_expected_params_matches_the_built_module(cfg: ScmdConfig) -> None:
    m = Scmd(cfg)
    assert m.n_params() == cfg.expected_params()


def test_every_variant_tier_stays_a_miniature_of_its_base() -> None:
    """The matching contract, with the measured ratios stated: gnn +1.67%/+1.78%, sig-bag
    +1.11%/+1.18%, dual-key +1.11%/+1.18%, combo +2.78%/+2.96% (pilot/micro). Single channels stay
    under 2%; the combo
    under 3%, disclosed rather than squeezed — shrinking its vocab to fit a round number would
    make the combo a different sig arm than the one it combines."""
    for name, cfg in TIERS.items():
        # `dual_key` is in this condition because WITHOUT it a readout arm is silently EXEMPT: it is
        # `encoder_kind == "set"` with no bag, so the first clause skips it and the contract this
        # test states would not cover the newest channel at all. A silent exemption is worse than a
        # red row, and it is the shape that let the 2026-08-22 tier collision through.
        if cfg.encoder_kind == "set" and not cfg.sig_bag and not cfg.dual_key:
            continue
        if name.startswith(("small", "perm")):
            continue        # structural-test tiers: 241K params, the ratio is about COMPARISON arms
        base = replace(cfg, encoder_kind="set", mp_rounds=0, sig_bag=False, sig_vocab=4096,
                       dual_key=False, sig_split_id=0, null_channel=False)
        ratio = cfg.expected_params() / base.expected_params()
        cap = 1.03 if (cfg.encoder_kind == "gnn_mp" and cfg.sig_bag) else 1.02
        assert 1.0 < ratio < cap, (name, ratio)


def test_sig_vocab_may_never_equal_k_max() -> None:
    with pytest.raises(ValueError, match="K-sized axis|k_axis"):
        replace(SMALL, sig_bag=True, sig_vocab=SMALL.k_max)


# ══ the refusals run both ways ═══════════════════════════════════════════════════════════════════
def test_a_set_model_refuses_a_graph_and_a_graph_model_requires_one() -> None:
    b_gnn = _batch(SMALL_GNN)
    with pytest.raises(ValueError, match="received slot_adj"):
        _encode(Scmd(SMALL), b_gnn)
    b_set = {k: v for k, v in b_gnn.items() if k != "slot_adj"}
    with pytest.raises(ValueError, match="requires slot_adj"):
        _encode(Scmd(SMALL_GNN), b_set)


def test_sig_refusals_run_both_ways() -> None:
    b = _batch(SMALL_SIG)
    with pytest.raises(ValueError, match="received slot_sig"):
        _encode(Scmd(SMALL), b)
    with pytest.raises(ValueError, match="requires slot_sig"):
        _encode(Scmd(SMALL_SIG), {k: v for k, v in b.items() if k != "slot_sig"})


# ══ relabeling equivariance, fp64, [S9]'s bar ════════════════════════════════════════════════════
@pytest.mark.parametrize("cfg", [SMALL_GNN, SMALL_SIG, SMALL_BOTH], ids=["gnn", "sig", "both"])
def test_relabeling_equivariance_fp64(cfg: ScmdConfig) -> None:
    m = Scmd(cfg).double().eval()
    batch = _batch(cfg)
    k = cfg.k_max
    g = torch.Generator().manual_seed(11)
    perm = torch.randperm(k, generator=g)
    permed = dict(batch)
    for key in ("premise", "premise_len", "premise_mask"):
        permed[key] = batch[key][:, perm]
    if "slot_adj" in batch:
        node_perm = torch.cat([torch.zeros(1, dtype=torch.long), 1 + perm])
        permed["slot_adj"] = batch["slot_adj"][:, node_perm][:, :, node_perm]
    if "slot_sig" in batch:
        node_perm = torch.cat([torch.zeros(1, dtype=torch.long), 1 + perm])
        permed["slot_sig"] = batch["slot_sig"][:, node_perm]
    with torch.no_grad():
        a = _encode(m, batch).pooled
        b = _encode(m, permed).pooled
    ref = a[:, perm]
    denom = ref.abs().clamp(min=1e-30)
    # 1e-11, not [S9]'s 1e-12: conjugating the adjacency genuinely reorders the bmm's row
    # reductions, and the measured fp64 noise for the combo arm is 1.33e-12 — a reduction-order
    # property, not an invariance violation. 1e-11 keeps 7x headroom and stays five orders below
    # anything fp32 could hide behind. `[S30].thresholds.perm_rel_err_max` states the same number
    # with the same basis.
    assert ((b - ref).abs() / denom).max().item() < 1e-11


# ══ pad slots are inert, exactly ═════════════════════════════════════════════════════════════════
def test_pad_slots_stay_exactly_zero_through_both_channels() -> None:
    m = Scmd(SMALL_BOTH).double().eval()
    batch = _batch(SMALL_BOTH)
    k = SMALL_BOTH.k_max
    with torch.no_grad():
        enc = _encode(m, batch)
    assert (enc.pooled[1, k // 2:] == 0).all()


def test_flipping_pad_edges_changes_no_output() -> None:
    m = Scmd(SMALL_GNN).double().eval()
    batch = _batch(SMALL_GNN)
    k = SMALL_GNN.k_max
    dirty = dict(batch)
    adj = batch["slot_adj"].clone()
    adj[1, 1 + k // 2:, :] = True       # every pad row and column lit up
    adj[1, :, 1 + k // 2:] = True
    dirty["slot_adj"] = adj
    with torch.no_grad():
        a = _encode(m, batch).pooled
        b = _encode(m, dirty).pooled
    assert torch.equal(a, b)


# ══ construction is bitwise-reproducible, and the sig pad row is the zero row ═══════════════════
def test_two_constructions_are_bitwise_identical() -> None:
    a, b = Scmd(SMALL_BOTH), Scmd(SMALL_BOTH)
    for (na, pa), (nb, pb) in zip(sorted(a.state_dict().items()), sorted(b.state_dict().items())):
        assert na == nb and torch.equal(pa, pb), na


def test_sig_pad_row_is_exactly_zero_after_init() -> None:
    m = Scmd(SMALL_SIG)
    assert (m.sigbag.emb.weight[0] == 0).all()


def test_r9_records_the_calibration_density() -> None:
    assert Scmd(SMALL_GNN).r9_calibration["cal_edge_density"] == pytest.approx(0.05)
    assert Scmd(SMALL).r9_calibration["cal_edge_density"] == 0.0
