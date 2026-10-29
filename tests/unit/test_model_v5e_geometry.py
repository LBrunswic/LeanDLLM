"""corpus v5e's geometry switches (`ScmdConfig.slot_pack`, `pool_own`, `ptr_gate`), ruled 2026-10-05
(`doc/v5e-review-2026-10-05.md` §5–§8). What is asserted:

  * `slot_pack` computes the SAME function as the padded encoder: the packed slot pass and the
    compacted cross-attention memory change which positions are computed, never a real position's
    value (float reordering aside), so pooled keys and decoder logits agree with the padded path;
  * a packed encoder accepts a slot axis trimmed below `Lp` (length bucketing); the padded one
    refuses it;
  * `pool_own` pools the own statement: at `own == len` it is the shipped pooling exactly, and a
    shorter own length moves the key; a missing `premise_own_len` is refused, and so is one given
    to a model without the switch;
  * `ptr_gate`'s output is a normalised log-distribution over `[0, V_out + K)`, forbids `<mask>`,
    puts all mass on the vocabulary for an example with no slot, trains the gate, and R9 sets the
    gate's bias to the exchangeable mass.
"""
from __future__ import annotations

import math
from dataclasses import replace

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import MASK_ID  # noqa: E402
from scmd.model.heads import gated_output, pointer_mass  # noqa: E402
from scmd.model.objective import MdlmObjective, encode_batch  # noqa: E402
from scmd.model.scmd import Scmd, ScmdConfig  # noqa: E402
from scmd.train.run import SyntheticSource  # noqa: E402

BASE = ScmdConfig(vocab_size=64, d=32, h=4, n_enc=2, n_dec=2, lt=32, ly=32, lp=32, k_max=16,
                  index_pool=32, n_roles=11, anchor="late")


@pytest.fixture(autouse=True)
def _threads():
    torch.set_num_threads(1)


def _batch(cfg: ScmdConfig, n: int = 6) -> dict:
    src = SyntheticSource(cfg, n_examples=n, seed=5)
    return src(list(range(n)))


def _same_weights(a: Scmd, b: Scmd) -> bool:
    sa, sb = a.state_dict(), b.state_dict()
    return sa.keys() == sb.keys() and all(torch.equal(sa[k], sb[k]) for k in sa)


def test_slot_pack_adds_no_parameter_and_draws_the_same_init():
    pad, pack = Scmd(BASE), Scmd(replace(BASE, slot_pack=True))
    assert pack.n_params() == pad.n_params() == BASE.expected_params()
    assert _same_weights(pad, pack)


def test_slot_pack_computes_the_padded_function():
    cfg_pack = replace(BASE, slot_pack=True)
    pad, pack = Scmd(BASE).eval(), Scmd(cfg_pack).eval()
    batch = _batch(BASE)
    y = batch["proof"].clone()
    y[:, ::2] = MASK_ID
    with torch.no_grad():
        e_pad, e_pack = encode_batch(pad, batch), encode_batch(pack, batch)
        assert torch.allclose(e_pad.pooled, e_pack.pooled, atol=1e-5)
        # The compacted memory holds exactly the real keys, in order.
        assert int(e_pack.mem_mask.sum()) == int(e_pad.mem_mask.sum())
        assert e_pack.mem.shape[1] <= e_pad.mem.shape[1]
        real_pad = e_pad.mem[e_pad.mem_mask]
        real_pack = e_pack.mem[e_pack.mem_mask]
        assert torch.allclose(real_pad, real_pack, atol=1e-5)
        assert torch.allclose(pad.decode(e_pad, y), pack.decode(e_pack, y), atol=1e-4)


def test_a_packed_encoder_reads_a_trimmed_slot_axis_and_a_padded_one_refuses_it():
    cfg_pack = replace(BASE, slot_pack=True)
    pad, pack = Scmd(BASE).eval(), Scmd(cfg_pack).eval()
    batch = _batch(BASE)
    width = int(batch["premise_len"].max())
    trimmed = dict(batch, premise=batch["premise"][:, :, :width])
    with torch.no_grad():
        full = encode_batch(pack, batch)
        cut = encode_batch(pack, trimmed)
        assert torch.allclose(full.pooled, cut.pooled, atol=1e-5)
        if width < BASE.lp:
            with pytest.raises(ValueError, match="slot width"):
                encode_batch(pad, trimmed)


def test_pool_own_at_the_whole_slot_is_the_shipped_pooling_and_a_shorter_own_moves_the_key():
    cfg_own = replace(BASE, slot_pack=True, pool_own=True)
    plain, own = Scmd(replace(BASE, slot_pack=True)).eval(), Scmd(cfg_own).eval()
    assert _same_weights(plain, own)
    batch = _batch(BASE)
    with torch.no_grad():
        ref = encode_batch(plain, batch).pooled
        whole = encode_batch(own, dict(batch, premise_own_len=batch["premise_len"].clone())).pooled
        assert torch.allclose(ref, whole, atol=1e-6)
        short = (batch["premise_len"] // 2).clamp(min=1) * batch["premise_mask"].long()
        moved = encode_batch(own, dict(batch, premise_own_len=short)).pooled
        real = batch["premise_mask"] & (short < batch["premise_len"])
        assert bool(real.any())
        assert not torch.allclose(moved[real], ref[real], atol=1e-4)


def test_pool_own_without_its_lengths_is_refused_and_lengths_without_pool_own_are_refused():
    own = Scmd(replace(BASE, slot_pack=True, pool_own=True))
    plain = Scmd(replace(BASE, slot_pack=True))
    batch = _batch(BASE)
    with pytest.raises(ValueError, match="premise_own_len"):
        encode_batch(own, batch)
    with pytest.raises(ValueError, match="premise_own_len"):
        encode_batch(plain, dict(batch, premise_own_len=batch["premise_len"].clone()))


def test_gated_output_is_a_normalised_log_distribution_that_forbids_mask():
    g = torch.Generator().manual_seed(0)
    v = torch.randn(3, 5, 40, generator=g)
    p = torch.randn(3, 5, 7, generator=g)
    p[0, :, 4:] = float("-inf")                    # example 0 has 4 real slots
    p[2] = float("-inf")                           # example 2 has none
    gate = torch.randn(3, 5, 1, generator=g)
    out = gated_output(v, p, gate)
    assert out.shape == (3, 5, 47)
    assert torch.allclose(torch.logsumexp(out, dim=-1), torch.zeros(3, 5), atol=1e-5)
    assert torch.isneginf(out[..., MASK_ID]).all()
    assert torch.isneginf(out[0, :, 40 + 4:]).all()
    # No slot: every bit of mass on the vocabulary, none on pointers, and no NaN anywhere.
    assert torch.isneginf(out[2, :, 40:]).all() and not torch.isnan(out).any()
    # The pointer half's mass IS the gate.
    mass = torch.exp(out[1, :, 40:]).sum(-1)
    assert torch.allclose(mass, torch.sigmoid(gate[1, :, 0]), atol=1e-5)


def test_the_gated_model_trains_its_gate_and_r9_sets_the_gate_to_the_exchangeable_mass():
    cfg = replace(BASE, slot_pack=True, ptr_gate=True)
    m = Scmd(cfg)
    assert m.n_params() == cfg.expected_params() == BASE.expected_params() + BASE.d + 1
    exch = m.r9_calibration["exchangeable_mass"]
    assert math.isclose(m.r9_calibration["mass_after"], exch, rel_tol=1e-3)
    assert math.isclose(float(torch.sigmoid(m.ptr.gate.bias)), exch, rel_tol=1e-4)
    out = MdlmObjective(p_tac=0.0, seed=0)(m, _batch(cfg))
    assert math.isfinite(float(out.loss_sum))
    out.loss_sum.backward()
    assert m.ptr.gate.weight.grad is not None and float(m.ptr.gate.weight.grad.abs().sum()) > 0


def test_the_gated_joint_reads_as_a_distribution_to_every_consumer():
    cfg = replace(BASE, slot_pack=True, ptr_gate=True)
    m = Scmd(cfg).eval()
    batch = _batch(cfg)
    y = torch.full_like(batch["proof"], MASK_ID)
    with torch.no_grad():
        joint = m.decode(encode_batch(m, batch), y)
    assert torch.allclose(torch.logsumexp(joint, -1), torch.zeros(joint.shape[:2]), atol=1e-5)
    mass = pointer_mass(joint, cfg.v_out)
    assert bool(((mass > 0) & (mass < 1)).all())
