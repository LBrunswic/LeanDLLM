"""`ArObjective(scoring=...)` — X-074's natural AR (maintainer's ruling, 2026-10-13).

`all` is the default and must be the pre-ruling `ArObjective` bit for bit: every AR run to date
trained under it, and a default that moved would move R4's AR arm's committed losses. `natural`
scores the proof's own positions and the `<eos>` `with_eos` writes after it — never a `<pad>` —
and a row filling the canvas scores all `Ly` positions. The shipped arithmetic is written out here
independently, as `test_objective_pad_eos.py` writes out `MdlmObjective`'s.
"""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import EOS_ID, PAD_ID, PROOF_ID  # noqa: E402
from scmd.model.objective import (  # noqa: E402
    AR_SCORINGS,
    ArObjective,
    ObjectiveError,
    _ce_from_gathered,
    _gather_masked,
    _pointer_counts,
    _terms_from_positions,
    encode_batch,
    with_eos,
)
from scmd.model.heads import output_vocab  # noqa: E402
from scmd.model.scmd import Scmd, ScmdConfig  # noqa: E402

V, K, LT, LP, LY = 48, 4, 8, 6, 12
LENGTHS = (5, LY, 3)


def ar_model() -> Scmd:
    torch.manual_seed(0)
    return Scmd(ScmdConfig(vocab_size=V, d=16, h=2, n_enc=1, n_dec=1, lt=LT, ly=LY, lp=LP,
                           k_max=K, init_seed=0).matched_ar())


def padded_batch(lengths=LENGTHS, seed: int = 0) -> dict:
    """Right-padded proofs of unequal length (one filling the canvas by default), a pointer each."""
    g = torch.Generator().manual_seed(seed)
    b = len(lengths)
    proof = torch.full((b, LY), PAD_ID, dtype=torch.long)
    mask = torch.zeros(b, LY, dtype=torch.bool)
    for i, n in enumerate(lengths):
        proof[i, :n] = torch.randint(8, V, (n,), generator=g)
        proof[i, 1] = V + int(torch.randint(0, K, (1,), generator=g))
        mask[i, :n] = True
    return {"target": torch.randint(8, V, (b, LT), generator=g),
            "target_mask": torch.ones(b, LT, dtype=torch.bool),
            "premise": torch.randint(8, V, (b, K, LP), generator=g),
            "premise_len": torch.full((b, K), LP),
            "premise_mask": torch.ones(b, K, dtype=torch.bool),
            "proof": proof, "proof_mask": mask}


def ce_grid(m: Scmd, batch: dict, y0: torch.Tensor) -> torch.Tensor:
    """`(B, Ly)` fp32 CE of `y0` under teacher forcing from `<proof>` — the shift, written out."""
    bos = torch.full((y0.shape[0], 1), PROOF_ID, dtype=y0.dtype)
    logits = m.decode(encode_batch(m, batch), torch.cat([bos, y0[:, :-1]], dim=1))
    return torch.nn.functional.cross_entropy(logits.float().reshape(-1, logits.shape[-1]),
                                             y0.reshape(-1), reduction="none").reshape(y0.shape)


def test_the_scorings_are_the_two_the_ruling_names_and_all_is_the_default():
    assert AR_SCORINGS == ("all", "natural")
    assert ArObjective().scoring == "all"
    with pytest.raises(ObjectiveError, match="scoring"):
        ArObjective(scoring="mirror")


def pre_ruling_terms(m: Scmd, batch: dict):
    """`ArObjective.terms` as it stood at 51df1bd, before the ruling, line for line."""
    y0 = batch["proof"]
    bos = torch.full((y0.shape[0], 1), PROOF_ID, dtype=y0.dtype, device=y0.device)
    y_in = torch.cat([bos, y0[:, :-1]], dim=1)
    logits = m.decode(encode_batch(m, batch), y_in)
    scored = torch.ones_like(y0, dtype=torch.bool)
    flat, gold = _gather_masked(logits, y0, scored)
    losses = _ce_from_gathered(flat, gold)
    return _terms_from_positions(losses, torch.ones_like(losses), None,
                                 ptr_counts=_pointer_counts(flat, gold, output_vocab(m.cfg)),
                                 n_examples=int(y0.shape[0]))


def test_all_is_the_pre_ruling_objective_bit_for_bit():
    m, batch = ar_model(), padded_batch()
    with torch.no_grad():
        default = ArObjective()(m, batch)
        explicit = ArObjective(scoring="all")(m, batch)
        old = pre_ruling_terms(m, batch)
        grid = ce_grid(m, batch, batch["proof"])
    assert torch.equal(default.loss_sum, old.loss_sum)
    assert (default.denom, default.n_masked, default.bucket_sums, default.bucket_denoms,
            default.ptr_pred_n, default.ptr_gold_n, default.n_examples) == (
        old.denom, old.n_masked, old.bucket_sums, old.bucket_denoms, old.ptr_pred_n,
        old.ptr_gold_n, old.n_examples)
    assert torch.equal(default.loss_sum, explicit.loss_sum)
    assert (default.denom, default.n_masked) == (explicit.denom, explicit.n_masked)
    assert default.denom == float(len(LENGTHS) * LY) and default.n_masked == len(LENGTHS) * LY
    assert torch.allclose(default.loss_sum, grid.sum(), rtol=0, atol=1e-5)
    assert (default.ptr_pred_n, default.ptr_gold_n) == (explicit.ptr_pred_n, explicit.ptr_gold_n)


def test_natural_scores_exactly_the_proof_and_its_eos_and_never_a_pad():
    m, batch = ar_model(), padded_batch()
    obj = ArObjective(scoring="natural")
    y0 = obj.target(batch)
    assert torch.equal(y0, with_eos(batch["proof"], batch["proof_mask"]))
    scored = obj.scored(batch)
    want = [min(n + 1, LY) for n in LENGTHS]                      # 6, 12 (fills: no eos), 4
    assert scored.sum(dim=1).tolist() == want
    for r, n in enumerate(LENGTHS):
        assert scored[r, :min(n + 1, LY)].all() and not scored[r, min(n + 1, LY):].any()
        if n < LY:
            assert int(y0[r, n]) == EOS_ID
    assert not (y0[scored] == PAD_ID).any(), "a scored position is never a <pad>"
    assert (y0[~scored] == PAD_ID).all(), "every unscored position is the <pad> tail"
    with torch.no_grad():
        out = obj(m, batch)
        grid = ce_grid(m, batch, y0)
    assert out.n_masked == sum(want) and out.denom == float(sum(want))
    assert torch.allclose(out.loss_sum, grid[scored].sum(), rtol=0, atol=1e-5)
    assert out.ptr_gold_n == len(LENGTHS), "one gold pointer per row, all inside the scored set"


def test_natural_never_reads_the_tail_it_does_not_score():
    """Causality is what makes the unscored tail free: garbage past `<eos>` changes nothing."""
    m, batch = ar_model(), padded_batch()
    noisy = dict(batch)
    proof = batch["proof"].clone()
    g = torch.Generator().manual_seed(9)
    tail = ~batch["proof_mask"]
    proof[tail] = torch.randint(8, V, (int(tail.sum()),), generator=g)
    noisy["proof"] = proof
    obj = ArObjective(scoring="natural")
    with torch.no_grad():
        a, b = obj(m, batch), obj(m, noisy)
    assert a.n_masked == b.n_masked
    assert torch.allclose(a.loss_sum, b.loss_sum, rtol=0, atol=1e-5)


def test_a_row_filling_the_canvas_scores_all_ly_and_gets_no_eos():
    m, batch = ar_model(), padded_batch(lengths=(LY,))
    obj = ArObjective(scoring="natural")
    assert torch.equal(obj.target(batch), batch["proof"])
    with torch.no_grad():
        nat, full = obj(m, batch), ArObjective()(m, batch)
    assert nat.n_masked == LY and nat.denom == float(LY)
    assert torch.equal(nat.loss_sum, full.loss_sum), "no tail: natural and all coincide"


def test_natural_without_a_proof_mask_is_refused():
    m, batch = ar_model(), padded_batch()
    del batch["proof_mask"]
    with pytest.raises(ObjectiveError, match="proof_mask"):
        ArObjective(scoring="natural")(m, batch)
    ArObjective()(m, batch)                       # `all` never needed it, and still does not


def test_natural_still_refuses_the_diffusion_arm():
    torch.manual_seed(0)
    m = Scmd(ScmdConfig(vocab_size=V, d=16, h=2, n_enc=1, n_dec=1, lt=LT, ly=LY, lp=LP, k_max=K,
                        init_seed=0))
    with pytest.raises(ObjectiveError, match="causal"):
        ArObjective(scoring="natural")(m, padded_batch())
