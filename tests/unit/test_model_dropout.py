"""Decoder dropout exists now, and at its default it changes NOTHING.

§8.1 specifies 0.0 encoder / 0.1 decoder. The decoder half was never implemented: until 2026-08-09
`grep -rn "nn.Dropout\|F.dropout" scmd/` returned nothing at all, while
`doc/techreport/sections/A-provenance.tex:40` recorded 0.1 as the SHIPPED value. No GAP id, no gate
row and no WORK_REVIEW finding disclosed the absence.

It matters more than a missing knob usually would. `xue2023repeat` measures dropout at **-0.9 with
plentiful data and +1.2 UNDER REPETITION** (optimum 0.2-0.3) on a T5 encoder-decoder under MLM at
2^8 epochs — SCMD's regime almost exactly. The one setting where the literature says the sign flips
is the one this project could not express.

THIS MODULE IS THE INERTNESS PROOF, because everything committed depends on it. `nn.Dropout(0.0)`
must be (a) bitwise identity, so every `[S9]`/`[S10]` figure stands, (b) RNG-free, so `[S11]`'s
bitwise resume across a process boundary holds, and (c) parameter- and buffer-free, so parameter
counts, `state_dict` keys and existing checkpoints do not move. All three are asserted rather than
assumed — (b) especially, since a module that silently drew from the generator would desynchronise a
resumed run in a way no loss curve would reveal.

`unit` tier: CPU, no GPU.
"""

from __future__ import annotations

import torch
from torch import nn

from scmd.model.cli import synthetic_batch
from scmd.model.scmd import MICRO, Scmd, build

#: `perm` rather than `micro`: it is the tier the model suite already uses for structural checks,
#: it is tiny, and the property under test is width-independent.
TIER = "perm"


def _forward(model, batch):
    with torch.no_grad():
        return model(batch["target"], batch["premise"], batch["y_noisy"],
                     target_mask=batch["target_mask"], premise_len=batch["premise_len"],
                     premise_mask=batch["premise_mask"])


# ── the module exists at all ─────────────────────────────────────────────────────────────────────

def test_the_decoder_has_a_dropout_module_now():
    m = build(TIER)
    assert all(isinstance(layer.drop, nn.Dropout) for layer in m.dec), \
        "the decoder layers carry no dropout — §8.1's 0.1 is unexpressible again"


def test_the_default_is_zero_because_that_is_what_every_run_so_far_did():
    assert MICRO.dropout_dec == 0.0        # the search tier, and every other
    assert all(layer.drop.p == 0.0 for layer in build(TIER).dec)


def test_the_knob_reaches_every_decoder_layer():
    m = build(TIER, dropout_dec=0.15)
    assert [layer.drop.p for layer in m.dec] == [0.15] * len(m.dec)


def test_an_illegal_rate_is_refused_at_construction():
    import pytest
    for bad in (-0.1, 1.0, 1.5):
        with pytest.raises(ValueError, match="dropout_dec"):
            build(TIER, dropout_dec=bad)


# ── (a) bitwise identity at the default ──────────────────────────────────────────────────────────

def test_a_forward_pass_is_bitwise_unchanged_at_p_zero():
    """The claim every committed `[S9]`/`[S10]` figure rests on."""
    m = build(TIER)
    m.train()                                   # train mode: where dropout would fire if it could
    batch = synthetic_batch(m.cfg, examples=2, seed=12, device="cpu")
    a = _forward(m, batch)
    for layer in m.dec:                         # excise the modules entirely
        layer.drop = nn.Identity()
    b = _forward(m, batch)
    assert torch.equal(a, b), \
        "Dropout(0.0) is not bitwise identity here — every committed model figure is affected"


# ── (b) the RNG property that protects [S11]'s bitwise resume ────────────────────────────────────

def test_dropout_at_p_zero_draws_nothing_from_the_generator():
    """THE ONE THAT PROTECTS RESUME. A module that consumed RNG would desynchronise a resumed run
    against the checkpoint it continued from, and no loss curve would show it."""
    x = torch.randn(4, 8)
    drop = nn.Dropout(0.0).train()

    torch.manual_seed(123)
    before = torch.randn(3)
    torch.manual_seed(123)
    _ = drop(x)
    after = torch.randn(3)
    assert torch.equal(before, after), "Dropout(0.0) consumed RNG; [S11]'s bitwise resume is broken"


def test_the_control_a_real_rate_does_perturb_and_does_consume():
    """Anti-vacuity: if p > 0 changed nothing either, the tests above would be measuring a no-op."""
    x = torch.randn(64, 64)
    torch.manual_seed(5)
    y = nn.Dropout(0.5).train()(x)
    assert not torch.equal(x, y), "p = 0.5 changed nothing — the module is not wired"

    torch.manual_seed(123)
    before = torch.randn(3)
    torch.manual_seed(123)
    _ = nn.Dropout(0.5).train()(x)
    after = torch.randn(3)
    assert not torch.equal(before, after), "p = 0.5 drew nothing — dropout is not sampling"


def test_a_nonzero_rate_actually_changes_the_forward_pass():
    m = build(TIER, dropout_dec=0.5)
    m.train()
    batch = synthetic_batch(m.cfg, examples=2, seed=12, device="cpu")
    torch.manual_seed(0)
    a = _forward(m, batch)
    torch.manual_seed(1)
    b = _forward(m, batch)
    assert not torch.equal(a, b), "dropout at 0.5 is not reaching the residual branches"


# ── (c) nothing about the checkpoint moves ───────────────────────────────────────────────────────

def test_parameters_and_state_dict_are_unmoved_by_the_rate():
    """`nn.Dropout` holds no parameters and no buffers, so an existing checkpoint still loads."""
    a, b = build(TIER), build(TIER, dropout_dec=0.3)
    assert sum(p.numel() for p in a.parameters()) == sum(p.numel() for p in b.parameters())
    assert set(a.state_dict()) == set(b.state_dict())
    assert isinstance(a, Scmd)


def test_eval_mode_is_identity_at_any_rate():
    """Sampling and every eval pass run under `eval()`, so a swept rate must not reach pass@1."""
    m = build(TIER, dropout_dec=0.5)
    m.eval()
    batch = synthetic_batch(m.cfg, examples=2, seed=12, device="cpu")
    assert torch.equal(_forward(m, batch), _forward(m, batch)), \
        "eval() is not deterministic under dropout"
