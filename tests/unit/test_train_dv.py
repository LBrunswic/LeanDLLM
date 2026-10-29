"""A6's collate (`scmd.train.dv.collate_dv`): the THIN adapter between the data half's contract
(`scmd-dv-example/1`) and the model batch, exercised on the stand-in (`_dv_standin`, built by the
real `allocate`). The joint columns are `[V_out | K | Lt | Ly | 4]` (`scmd.model.dv.DvLayout`).

`unit` tier: CPU, no model.
"""
from __future__ import annotations

import random

import pytest

torch = pytest.importorskip("torch")

from _dv_standin import example_hand, example_random  # noqa: E402

from scmd.common.schemas import EOS_ID, N_SPECIAL, PAD_ID  # noqa: E402
from scmd.train.dv import DvCollateError, collate_dv  # noqa: E402

V_OUT = 2560


def test_the_hand_example_collates_to_the_columns_the_contract_implies():
    ex = example_hand()
    b = collate_dv([ex], v_out=V_OUT, ly=10, dynamic_size=2048)
    assert b["dv_layout"] == (V_OUT, 3, 6, 10)
    entry_base, target_base = V_OUT, V_OUT + 3
    proof_base = target_base + 6
    alloc_term = proof_base + 10                          # ALLOCATE, kind 1 (term)
    s = N_SPECIAL
    assert b["proof"][0].tolist() == [s + 16, alloc_term, s + 17, proof_base + 1,
                                      entry_base + 1, target_base + 1, EOS_ID,
                                      PAD_ID, PAD_ID, PAD_ID]
    assert b["proof_mask"][0].tolist() == [True] * 7 + [False] * 3
    assert b["couple_of"][0].tolist() == [-1, -1, -1, 1] + [-1] * 6
    assert b["entry_stub"][0].tolist() == [True, False, False]
    assert b["premise_len"][0].tolist() == [1, 6, 4]
    # entry 1: ⟨100⟩ 20 x₀ 21 x₀ ⟨200⟩ — the head declares, x₀'s use reads its binder at 2, ⟨200⟩
    # names entry 0 (the stub)
    assert b["p_kind"][0, 1].tolist() == [3, 0, 1, 0, 1, 3]
    assert b["p_decl"][0, 1].tolist() == [True, False, True, False, False, False]
    assert b["p_entry"][0, 1].tolist() == [1, -1, -1, -1, -1, 0]
    assert b["p_first"][0, 1].tolist() == [0, -1, 2, -1, 2, 5]
    assert b["premise"][0, 1].tolist() == [PAD_ID, s + 10, PAD_ID, s + 11, PAD_ID, PAD_ID]
    # target: 24 h 25 ⟨300⟩ h ⟨200⟩
    assert b["t_kind"][0].tolist() == [0, 2, 0, 4, 2, 3]
    assert b["t_entry"][0].tolist() == [-1, -1, -1, 2, -1, 0]
    assert b["t_first"][0].tolist() == [-1, 1, -1, 3, 1, 5]
    assert b["spans"] == [[(0, 2), (2, 6)]]


def test_the_adapter_refuses_what_the_batch_cannot_carry():
    ex = example_hand()
    with pytest.raises(DvCollateError, match="dynamic_capacity"):
        collate_dv([ex], v_out=V_OUT, dynamic_size=ex.k - 1)
    collate_dv([ex], v_out=V_OUT, dynamic_size=ex.k)
    with pytest.raises(DvCollateError, match="Lp"):
        collate_dv([ex], v_out=V_OUT, lp=5, dynamic_size=2048)
    with pytest.raises(DvCollateError, match="Ly"):
        collate_dv([ex], v_out=V_OUT, ly=6, dynamic_size=2048)
    ex.couple = []
    with pytest.raises(DvCollateError, match="couple"):
        collate_dv([ex], v_out=V_OUT, dynamic_size=2048)


def test_a_batch_pads_entries_streams_and_the_proof():
    rng = random.Random(1)
    exs = [example_hand()] + [example_random(rng, k=4 + i, i=i) for i in range(3)]
    b = collate_dv(exs, v_out=V_OUT, ly=12, dynamic_size=2048)
    assert b["dv_layout"][1] == 6 and b["premise_mask"].sum(1).tolist() == [3, 4, 5, 6]
    assert b["proof"].shape == (4, 12) and b["target"].shape == (4, 6)
    assert bool((b["premise_len"] == b["premise_mask"].long() * b["premise_len"]).all())
    # a padded entry has no entity; every real entry opens with a declaration of a constant
    assert int(b["p_kind"][~b["premise_mask"]].abs().sum()) == 0
    real = b["premise_mask"]
    assert bool(b["p_decl"][..., 0][real].all()) and bool((b["p_kind"][..., 0][real] >= 3).all())
