"""P17's `<eos>` terminator modes on a hand-built model whose failure is known.

The stub wants a STRAY `<pad>` inside the proof (position 4), the terminator at the proof's end and
`<pad>` after it. Today's sampler commits the interior pad and `render_proof` deletes it — the
splice. `cut` must remove it at its source; `void` must too once the terminator is committed.
"""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID  # noqa: E402
from scmd.eval.variants import VARIANTS, resolve  # noqa: E402
from scmd.model.sample import ConfidenceSampler, SampleError, SamplerConfig  # noqa: E402

V, K, LT, LP, LY = 48, 4, 8, 6, 16
PLEN = 10
STRAY = 4
GOLD = [9 + i for i in range(PLEN)]


class _Cfg:
    causal, ly, vocab_size, k_max = False, LY, V, K


class StrayPadThenEos:
    cfg = _Cfg()

    def __init__(self, eos_logit: float = 6.0) -> None:
        self.eos_logit = eos_logit

    def encode(self, *a, **k):
        return None

    def decode(self, enc, y, **k):
        b = int(y.shape[0])
        lg = torch.full((b, LY, V + K), -8.0)
        lg[..., MASK_ID] = float("-inf")
        for j in range(LY):
            if j < PLEN:
                lg[:, j, GOLD[j]] = 3.0
                if j == STRAY:
                    lg[:, j, PAD_ID] = 5.0
            elif j == PLEN:
                lg[:, j, EOS_ID] = self.eos_logit
            else:
                lg[:, j, PAD_ID] = 20.0
        return lg


def batch(b: int = 2) -> dict:
    return {"target": torch.randint(8, V, (b, LT)), "target_mask": torch.ones(b, LT, dtype=torch.bool),
            "premise": torch.randint(8, V, (b, K, LP)), "premise_len": torch.full((b, K), LP),
            "premise_mask": torch.ones(b, K, dtype=torch.bool),
            "proof": torch.full((b, LY), PAD_ID, dtype=torch.long)}


def run(mode: str, *, eos_logit: float = 6.0):
    cfg = SamplerConfig(steps=8, schedule_domain="eligible", eos_mode=mode)
    return ConfidenceSampler(cfg).sample(StrayPadThenEos(eos_logit), batch()).y


def test_off_reproduces_the_splice_the_mode_exists_to_remove():
    y = run("off")
    assert bool((y[:, STRAY] == PAD_ID).all()), "the stub must reproduce today's interior pad"


def test_cut_bans_the_interior_pad_and_ends_at_the_terminator():
    y = run("cut")
    assert y[:, :PLEN].tolist() == [GOLD, GOLD]
    assert bool((y[:, PLEN] == EOS_ID).all())
    assert bool((y[:, PLEN + 1:] == PAD_ID).all())


def test_void_bans_pad_before_a_committed_terminator_and_fills_after_it():
    y = run("void", eos_logit=30.0)          # the terminator is the most confident position
    assert y[:, :PLEN].tolist() == [GOLD, GOLD]
    assert bool((y[:, PLEN] == EOS_ID).all())
    assert bool((y[:, PLEN + 1:] == PAD_ID).all())


def test_the_default_is_off_and_counts_as_the_shipped_sampler():
    assert SamplerConfig().eos_mode == "off"
    assert SamplerConfig().is_shipped_default
    assert not SamplerConfig(eos_mode="cut").is_shipped_default
    with pytest.raises(SampleError):
        SamplerConfig(eos_mode="always")


def test_off_is_bitwise_the_path_without_the_field():
    a = ConfidenceSampler(SamplerConfig(steps=8, schedule_domain="eligible")).sample(
        StrayPadThenEos(), batch())
    b = ConfidenceSampler(SamplerConfig(steps=8, schedule_domain="eligible", eos_mode="off")).sample(
        StrayPadThenEos(), batch())
    assert torch.equal(a.y, b.y) and torch.equal(a.resolved_at, b.resolved_at)


def test_the_g_variants_resolve_to_the_modes_on_the_eligible_domain():
    for name, mode in (("G1_eos_cut", "cut"), ("G2_eos_void", "void")):
        assert VARIANTS[name]["ar"] is None
        c = resolve(name, steps=32, temperature=0.7)
        assert (c.eos_mode, c.schedule_domain) == (mode, "eligible")


def test_family_g_is_marked_as_needing_an_eos_checkpoint_and_nothing_else_is():
    from scmd.eval.variants import requires_eos_checkpoint

    assert {n for n in VARIANTS if requires_eos_checkpoint(n)} == {"G1_eos_cut", "G2_eos_void"}


def test_the_structural_row_reports_the_terminator_only_when_one_exists():
    from scmd.eval.smoke import structural_row

    plain = structural_row([9, 10, PAD_ID, PAD_ID], vocab_size=V)
    assert "first_eos" not in plain, "pre-P17 artifacts must stay byte-identical"
    row = structural_row([9, 10, EOS_ID, 11, PAD_ID], vocab_size=V)
    assert (row["first_eos"], row["n_eos"], row["content_after_eos"]) == (2, 1, 1)
