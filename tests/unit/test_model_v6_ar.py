"""X-085, arm A5: the matched natural-AR reference on v6 (`configs/ar40m-v6.toml`, WP-G 2026-10-20).

The question the row asked first — can a CAUSAL model carry the v6 tier's `n_core = 500`,
`core_shown = True`, `anchor = "late"`? — answered by the model, not by reading:

  * `PILOT_V6.matched_ar()` differs from `PILOT_V6` in `causal` alone and has its parameter count;
  * `core_shown` acts per position, so the causal ambient-core decoder reads NO later token through
    it: logits at positions < i are bitwise unchanged when every token from i on — core ids shown by
    a slot, core ids shown by none, pointers — is replaced, and they DO change at i (the probe is
    live, not vacuous);
  * natural AR (`ArObjective(scoring="natural")`, X-074's ruling) trains on that model: finite loss,
    finite gradients, core ids in the proof scored as vocabulary.

And the config: against A0 the resolved diff is the arm, the run tier and the ruling's three
objective fields; `matched_pair_diff` reads exactly those three and nothing else.

`cpu` tier: tiny models on the CPU, in double precision.
"""
from __future__ import annotations

from dataclasses import fields
from pathlib import Path
from typing import Any

import pytest

torch = pytest.importorskip("torch")

from scmd.common.config import resolve  # noqa: E402
from scmd.common.schemas import MASK_ID, PROOF_ID  # noqa: E402
from scmd.model.objective import ArObjective, encode_batch  # noqa: E402
from scmd.model.scmd import MICRO_V6, PILOT_V6, Scmd, build  # noqa: E402
from scmd.train import run as R  # noqa: E402

from tests.unit.test_model_v5e import cfg  # noqa: E402
from tests.unit.test_model_v5e_core_shown import N_CORE, _core_batch  # noqa: E402

CONFIGS = Path(__file__).resolve().parents[2] / "configs"


def _flat(d: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(_flat(v, f"{prefix}{k}."))
        else:
            out[f"{prefix}{k}"] = v
    return out


def _causal_core_model() -> tuple[Scmd, Any]:
    c = cfg(anchor="late", n_core=N_CORE, core_shown=True, causal=True)
    torch.manual_seed(0)
    return Scmd(c).double().eval(), c


def _ar_batch(c) -> dict[str, Any]:
    """`_core_batch` (core ids shown by slot 0 at proof position 6, unshown at 7, pointers at 1
    and 4) with `<mask>` gone from the gold proof and a proof length of 8 per row."""
    bt = _core_batch(c)
    proof = bt["proof"]
    bt["proof"] = torch.where(proof == MASK_ID, torch.full_like(proof, c.vocab_size - 1), proof)
    pm = torch.zeros_like(proof, dtype=torch.bool)
    pm[:, :8] = True
    bt["proof_mask"] = pm
    return bt


# ── the model ────────────────────────────────────────────────────────────────────────────────────
def test_the_v6_tier_has_a_matched_ar_twin_differing_in_causal_alone():
    ar = PILOT_V6.matched_ar()
    assert [f.name for f in fields(ar) if getattr(ar, f.name) != getattr(PILOT_V6, f.name)] == ["causal"]
    assert (ar.n_core, ar.core_shown, ar.anchor) == (500, True, "late")
    assert ar.expected_params() == PILOT_V6.expected_params()
    m, a = build("micro_v6"), build("micro_v6", causal=True)
    assert a.cfg.causal and not m.cfg.causal and a.cfg == MICRO_V6.matched_ar()
    assert sum(p.numel() for p in a.parameters()) == sum(p.numel() for p in m.parameters())


def test_the_causal_ambient_core_decoder_reads_no_later_token():
    model, c = _causal_core_model()
    bt = _ar_batch(c)
    shown, unshown = c.vocab_size + 1, c.vocab_size + 2
    y0 = bt["proof"]
    y_in = torch.cat([torch.full_like(y0[:, :1], PROOF_ID), y0[:, :-1]], dim=1)
    assert bool((y_in == shown).any()) and bool((y_in == unshown).any()), "core ids are read"
    with torch.no_grad():
        enc = encode_batch(model, bt)
        base = model.decode(enc, y_in)
        for i in (2, 5, 7):
            for fill in (shown, unshown, c.v_out + 1):
                y2 = y_in.clone()
                y2[:, i:] = fill
                out = model.decode(enc, y2)
                assert torch.equal(out[:, :i], base[:, :i]), (i, fill)
                assert not torch.equal(out[:, i:], base[:, i:]), (i, fill)


def test_the_shown_core_is_live_on_the_causal_arm():
    """The anchoring is not switched off by `causal`: the same weights without `core_shown` read a
    different decoder input exactly at the position of a core id a slot shows."""
    on, c = _causal_core_model()
    off = Scmd(cfg(anchor="late", n_core=N_CORE, causal=True)).double().eval()
    off.load_state_dict(on.state_dict(), strict=True)
    bt = _ar_batch(c)
    with torch.no_grad():
        x_on = on.decoder_input(encode_batch(on, bt), bt["proof"])
        x_off = off.decoder_input(encode_batch(off, bt), bt["proof"])
    differs = (x_on != x_off).any(-1)
    assert differs[:, 6].all(), "proof position 6 carries the core id slot 0 shows"
    assert not differs[:, 7].any(), "a core id no slot shows adds nothing"


def test_natural_ar_trains_on_the_causal_ambient_core_model():
    model, c = _causal_core_model()
    model.train()
    bt = _ar_batch(c)
    obj = ArObjective(scoring="natural")
    terms = obj(model, bt)
    assert terms.n_examples == 2 and torch.isfinite(terms.loss_sum) and terms.denom == 2 * 9
    terms.loss_sum.backward()
    grads = [p.grad for p in model.parameters() if p.grad is not None]
    assert grads and all(torch.isfinite(g).all() for g in grads)
    # the core rows of the tied table are written and read: some of them get a gradient
    assert model.encoder.emb.weight.grad[c.vocab_size:c.v_out].abs().sum() > 0


# ── the config ───────────────────────────────────────────────────────────────────────────────────
def test_a5_differs_from_a0_in_the_arm_the_tier_and_the_ruled_objective_fields():
    fa = _flat(resolve(CONFIGS / "pilot40m-v6-none.toml"))
    fb = _flat(resolve(CONFIGS / "ar40m-v6.toml"))
    diff = {k: (fa.get(k), fb.get(k)) for k in sorted(set(fa) | set(fb)) if fa.get(k) != fb.get(k)}
    assert diff == {
        "run.arm": ("scmd", "ar"),
        "run.tier": ("pilot40m-v6-none", "ar40m-v6"),
        "objective.ar_scoring": (None, "natural"),
        "objective.eos_terminator": (True, False),
        "objective.pad_weight": (0.1, 1.0),
    }


def test_matched_pair_diff_against_a0_reads_the_ruling_and_nothing_else():
    a0 = R.RunSpec.load(CONFIGS / "pilot40m-v6-none.toml", ["seed=1"])
    a5 = R.RunSpec.load(CONFIGS / "ar40m-v6.toml", ["seed=1"])
    assert R.matched_pair_diff(a0, a5) == {
        "pad_weight": (0.1, 1.0), "eos_terminator": (True, False), "ar_scoring": ("all", "natural")}
    assert a5.model_tier == a0.model_tier == "pilot_v6" and a5.arm == "ar"
    assert (a5.total_steps, a5.schedule_steps, a5.eval_spec) == (a0.total_steps, a0.schedule_steps, a0.eval_spec)
    obj = R._objective_for(a5)
    assert isinstance(obj, ArObjective) and obj.scoring == "natural"
    assert a5.train_config(tokens_per_example=1, corpus_id="c").resolved()["objective"] == {
        "ar_scoring": "natural"}
