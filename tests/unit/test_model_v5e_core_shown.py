"""[S43h] arms 1-2, the model half of `core_shown` (`doc/v5e-d7-arms-2026-10-13.md`; maintainer
rulings 2026-10-13): a named core constant is PRESENTED like every other constant — its slot opens
with its static core token — and every core-token position whose constant a real slot shows adds that
slot's `ptr_in(pooled_j)`, the same vector late anchoring adds at an index token.

What is pinned here:
  * the switch adds no parameter and is refused where it can do nothing;
  * off, and on a batch with no core-headed slot, the model is the one without it, bit for bit;
  * in the encoder (target and slot memory) and at the decoder's input, a core token gets EXACTLY
    `ptr_in(pooled_j)` when slot `j` shows its constant, and nothing when no slot does;
  * a pointer to a core-headed slot (handle −1) reads no index row;
  * slot permutation with core-headed slots keeps the loss;
  * the two [S43h] tiers differ from their bases in `n_core` / `core_shown` alone.
"""
from __future__ import annotations

from dataclasses import fields, replace
from typing import Any

import pytest

torch = pytest.importorskip("torch")

from scmd.model.objective import MdlmObjective, encode_batch  # noqa: E402
from scmd.model.scmd import (PILOT_V5E, PILOT_V5E_INIT_SHOWN, PILOT_V5E_LEANCORE,  # noqa: E402
                             PILOT_V5E_LEANCORE_SHOWN, TIERS, V5E_INIT_N_CORE, Scmd, ScmdConfig)

from tests.unit.test_model_v5e import K, _permute, _scored, batch, cfg  # noqa: E402

N_CORE = 3


def _models() -> tuple[Scmd, Scmd]:
    """One set of weights with and without `core_shown` (both `anchor="late"`, `n_core=3`)."""
    on = Scmd(cfg(anchor="late", n_core=N_CORE, core_shown=True)).double().eval()
    off = Scmd(cfg(anchor="late", n_core=N_CORE)).double().eval()
    res = off.load_state_dict(on.state_dict(), strict=True)
    assert res.missing_keys == [] and res.unexpected_keys == []
    return on, off


def _strip_core(bt: dict[str, Any], c: ScmdConfig) -> dict[str, Any]:
    """Every random core id in the batch replaced by an ordinary token, so no position is core."""
    out = dict(bt)
    for k in ("target", "premise", "proof"):
        x = bt[k].clone()
        core = (x >= c.vocab_size) & (x < c.v_out)
        out[k] = torch.where(core, torch.full_like(x, c.vocab_size - 1), x)
    return out


def _core_batch(c: ScmdConfig) -> dict[str, Any]:
    """`batch` with no stray core ids, then: slot 0 SHOWS core constant 1 (it opens with core id
    `V+1`, handle −1); core id `V+1` is named in the target (t=3), in slot 2's view (p=3) and in the
    proof (y=6); core id `V+2` — shown by no slot — in the target (t=4) and the proof (y=7)."""
    bt = _strip_core(batch(c), c)
    shown, unshown = c.vocab_size + 1, c.vocab_size + 2
    prem, handle = bt["premise"].clone(), bt["slot_handle"].clone()
    prem[:, 0, 0] = shown
    handle[:, 0] = -1
    prem[:, 2, 3] = shown
    tgt = bt["target"].clone()
    tgt[:, 3], tgt[:, 4] = shown, unshown
    proof = bt["proof"].clone()
    proof[:, 6], proof[:, 7] = shown, unshown
    proof[:, 1], proof[:, 4] = c.v_out + 1, c.v_out + 2    # pointers to ordinary (handled) slots
    lens = bt["premise_len"].clone()
    lens[:, :5] = torch.clamp(lens[:, :5], min=4)          # slot 2's position 3 must be real
    prem = torch.where(torch.arange(c.lp) < lens.unsqueeze(-1), prem, torch.zeros_like(prem))
    bt.update(premise=prem, slot_handle=handle, target=tgt, proof=proof, premise_len=lens,
              premise_mask=lens > 0)
    return bt


# ── the configuration ────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("kw", [{"n_core": 0, "anchor": "late"}, {"n_core": 3, "anchor": "none"}])
def test_core_shown_is_refused_where_it_can_do_nothing(kw):
    with pytest.raises(ValueError, match="core_shown"):
        cfg(core_shown=True, **kw)


def test_the_switch_adds_no_parameter():
    on, off = _models()
    assert sum(p.numel() for p in on.parameters()) == sum(p.numel() for p in off.parameters())


def test_the_two_s43h_tiers_differ_from_their_bases_in_n_core_and_core_shown_alone():
    def diff(a: ScmdConfig, b: ScmdConfig) -> set[str]:
        return {f.name for f in fields(ScmdConfig) if getattr(a, f.name) != getattr(b, f.name)}
    assert diff(PILOT_V5E_LEANCORE_SHOWN, PILOT_V5E_LEANCORE) == {"core_shown"}
    assert diff(PILOT_V5E_INIT_SHOWN, PILOT_V5E) == {"n_core", "core_shown"}
    assert PILOT_V5E_INIT_SHOWN.n_core == V5E_INIT_N_CORE == 1164
    assert TIERS["pilot_v5e_leancore_shown"] is PILOT_V5E_LEANCORE_SHOWN
    assert TIERS["pilot_v5e_init_shown"] is PILOT_V5E_INIT_SHOWN
    assert not PILOT_V5E_LEANCORE.core_shown and not PILOT_V5E.core_shown


# ── off is the shipped model ─────────────────────────────────────────────────────────────────────
def test_with_no_core_headed_slot_the_switch_changes_nothing_bit_for_bit():
    on, off = _models()
    c = on.cfg
    bt = _strip_core(batch(c), c)
    with torch.no_grad():
        a, b = encode_batch(on, bt), encode_batch(off, bt)
        assert torch.equal(a.mem, b.mem) and torch.equal(a.pooled, b.pooled)
        assert torch.equal(on.decode(a, bt["proof"]), off.decode(b, bt["proof"]))
    assert b.slot_core is None and a.slot_core is not None
    assert bool((a.slot_core == -1).all())


# ── the anchoring, by hand ───────────────────────────────────────────────────────────────────────
def test_slot_core_names_exactly_the_real_slots_that_open_with_a_core_id():
    on, _ = _models()
    c = on.cfg
    bt = _core_batch(c)
    with torch.no_grad():
        enc = encode_batch(on, bt)
    want = torch.full_like(enc.slot_core, -1)
    want[:, 0] = c.vocab_size + 1
    assert torch.equal(enc.slot_core, want)


def test_slot_memory_gains_exactly_the_showing_slots_vector_at_core_positions_and_nothing_else():
    on, off = _models()
    c = on.cfg
    bt = _core_batch(c)
    with torch.no_grad():
        a, b = encode_batch(on, bt), encode_batch(off, bt)
        vec = on.ptr.ptr_in(a.pooled)
    assert torch.equal(a.pooled, b.pooled), "core anchoring reached the pointer keys"
    live = a.mem_mask[:, c.lt:]
    ids = bt["premise"].reshape(2, -1)
    got = (a.mem[:, c.lt:] - b.mem[:, c.lt:]) * live.unsqueeze(-1)
    hit = live & (ids == c.vocab_size + 1)
    want = torch.zeros_like(got)
    want[hit] = vec[:, 0].unsqueeze(1).expand(-1, ids.shape[1], -1)[hit]
    assert bool(hit.sum() >= 4), "slot 0's own head and slot 2's mention, in both rows"
    assert torch.allclose(got, want, rtol=0, atol=1e-12)


def test_the_target_reads_a_shown_core_token_as_its_row_plus_the_slots_vector_and_an_unshown_one_alone():
    on, off = _models()
    c = on.cfg
    bt = _core_batch(c)
    seen: dict[str, list[Any]] = {"on": [], "off": []}
    hooks = [on.encoder.layers[0].register_forward_pre_hook(lambda _m, x: seen["on"].append(x[0])),
             off.encoder.layers[0].register_forward_pre_hook(lambda _m, x: seen["off"].append(x[0]))]
    try:
        with torch.no_grad():
            enc = encode_batch(on, bt)
            encode_batch(off, bt)
    finally:
        for h in hooks:
            h.remove()
    d = seen["on"][1] - seen["off"][1]                 # the second call is the target stack
    vec = on.ptr.ptr_in(enc.pooled)
    assert torch.allclose(d[:, 3], vec[:, 0], atol=1e-12)
    assert torch.equal(d[:, 4], torch.zeros_like(d[:, 4])), "an unshown core token was anchored"
    others = [t for t in range(c.lt) if t not in (3, 4)]
    assert torch.equal(d[:, others], torch.zeros_like(d[:, others]))


def test_the_decoder_reads_a_shown_core_token_with_the_slots_content_and_an_unshown_one_alone():
    on, off = _models()
    c = on.cfg
    bt = _core_batch(c)
    with torch.no_grad():
        enc = encode_batch(on, bt)
        xa = on.decoder_input(enc, bt["proof"])
        xb = off.decoder_input(replace(enc, slot_core=None), bt["proof"])
        vec = on.ptr.ptr_in(enc.pooled)
    d = xa - xb
    assert torch.allclose(d[:, 6], vec[:, 0], atol=1e-12)
    keep = [t for t in range(c.ly) if t != 6]
    assert torch.equal(d[:, keep], torch.zeros_like(d[:, keep]))


def test_a_pointer_to_a_core_headed_slot_reads_no_index_row():
    on, _ = _models()
    c = on.cfg
    bt = _core_batch(c)
    with torch.no_grad():
        enc = encode_batch(on, bt)
        slot = torch.zeros(2, 1, dtype=torch.long)              # slot 0: handle −1
        e = on.encoder.handle_embedding(enc.slot_handle, slot)
        e1 = on.encoder.handle_embedding(enc.slot_handle, slot + 1)
    assert torch.equal(e, torch.zeros_like(e))
    assert float(e1.abs().max()) > 0


def test_slot_permutation_with_core_headed_slots_keeps_the_loss():
    on, _ = _models()
    c = on.cfg
    bt = _core_batch(c)
    obj = MdlmObjective(p_tac=0.0, seed=1)
    c0 = obj.draw(bt)
    g = torch.Generator().manual_seed(7)
    with torch.no_grad():
        ref = _scored(on, bt, c0)
        for _ in range(6):
            p = torch.randperm(K, generator=g)
            pb = _permute(bt, p, c)
            inv = torch.empty_like(p)
            inv[p] = torch.arange(K)
            y = c0.y_noisy
            yp = torch.where((y >= c.v_out) & (y < c.v_out + K),
                             c.v_out + inv[(y - c.v_out).clamp(0, K - 1)], y)
            got = _scored(on, pb, replace(c0, y_noisy=yp))
            # the per-position losses are float32: a permutation reorders sums, so ~1e-7 moves
            assert torch.allclose(got.losses, ref.losses, rtol=1e-5, atol=1e-6)