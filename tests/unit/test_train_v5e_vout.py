"""The consumers outside `scmd/model` that read "the pointer offset" now read `V_out`.

`doc/v5e-model-2026-10-04.md` §7 lists them: `SyntheticSource`, `flops_per_example`'s output head,
the eval decoders (here: `InLoopEval`'s t = 1 pointer metrics) and `scmd.model.negate.probe_batch`
(P17, not ported until now). With `n_core = 0` each was already right, so the pre-v5e batches are
pinned BIT FOR BIT against digests taken from `2f565a7`'s code; with a D7 core arm each reads
`V_out = V_tok + n_core`, and a v5e tier's synthetic batches carry the slot format its model
refuses to run without (handles, roles, slots opening with their handles).
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import replace
from typing import Any

import pytest

torch = pytest.importorskip("torch")

from scmd.model.heads import output_vocab  # noqa: E402
from scmd.model.scmd import TIERS, ScmdConfig  # noqa: E402

#: `(SyntheticSource(cfg, n_examples=64, seed=3)([0, 5, 17, 63]), probe_batch(cfg, n=3, seed=7))`,
#: digested by `_digest`, computed with 2f565a7's `scmd/train/run.py` and `scmd/model/negate.py`
#: on node1 (torch 2.10.0+cu128, CPU generator).
PRE_V5E = {
    "small": ("48d29831b2528c4f3674d9408943e0fe4784e16b00d8f71958272a3fa76af2a7",
              "84e0ab0496831d91be1c83d347178d7f23ab9ca0b47d3035c44895bc78383399"),
    "perm": ("dc27b2cc35bcbbcd52cb21ed56717a636c356baa2f8453fa73fbb40dcf4dd085",
             "5b74d001a5880b8498ceba60fde7a9862d7622848aed96f3a907f99d53b8b547"),
    "pilot": ("b80bad8b2a2dc0d3a0aae1c362586da7e91921f5ef9e188745631e679322af01",
              "d958b92dbf9df93b4921067bb4a919bdc850470c5bf499a31c503cfa4cee75a1"),
}

#: A v5e geometry small enough to build in milliseconds, and its core arm.
V5 = ScmdConfig(vocab_size=64, d=16, h=2, n_enc=1, n_dec=1, lt=12, ly=20, lp=6, k_max=16,
                index_pool=32, n_roles=11, anchor="late")
V5_CORE = replace(V5, n_core=5)


def _digest(batch) -> str:
    h = hashlib.sha256()
    for k in sorted(batch):
        t = batch[k]
        h.update(k.encode())
        h.update(str(tuple(t.shape)).encode())
        h.update(str(t.dtype).encode())
        h.update(t.contiguous().cpu().numpy().tobytes())
    return h.hexdigest()


@pytest.fixture(autouse=True)
def _one_thread():
    before = torch.get_num_threads()
    torch.set_num_threads(1)
    yield
    torch.set_num_threads(before)


# ── pre-v5e: bit for bit ─────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("tier", sorted(PRE_V5E))
def test_pre_v5e_synthetic_and_probe_batches_are_the_base_commits_bit_for_bit(tier):
    from scmd.model.negate import probe_batch
    from scmd.train.run import SyntheticSource

    cfg = TIERS[tier]
    syn = SyntheticSource(cfg, n_examples=64, seed=3)([0, 5, 17, 63])
    assert set(syn) == {"target", "target_mask", "proof", "premise", "premise_len", "premise_mask"}
    assert _digest(syn) == PRE_V5E[tier][0]
    pb = probe_batch(cfg, n=3, seed=7)
    assert "slot_handle" not in pb and "premise_role" not in pb
    assert _digest(pb) == PRE_V5E[tier][1]


# ── SyntheticSource on a v5e tier ────────────────────────────────────────────────────────────────

def _check_v5e_batch(cfg, b):
    v_out = output_vocab(cfg)
    real = b["premise_mask"]
    h = b["slot_handle"]
    assert (h[~real] == -1).all() and (h[real] >= 0).all() and (h[real] < cfg.index_pool).all()
    for r in range(h.shape[0]):
        hr = h[r][real[r]].tolist()
        assert len(set(hr)) == len(hr), "handles are distinct within an example"
    assert torch.equal(b["premise"][:, :, 0][real], cfg.index_base + h[real])
    role = b["premise_role"]
    assert (role[~real] == 0).all() and (role[real] >= 2).all() and (role[real] < cfg.n_roles).all()
    ptr = b["proof"] >= v_out
    assert ptr.any()
    n_real = real.sum(1, keepdim=True).expand_as(b["proof"])
    assert ((b["proof"] - v_out)[ptr] < n_real[ptr]).all(), "pointers name real slots only"
    assert (b["proof"] < v_out + cfg.k_max).all(), "no index id in the proof"
    tgt = b["target"][b["target_mask"]]
    assert ((tgt < v_out) | ((tgt >= cfg.index_base) & (tgt < cfg.overflow_id))).all()
    assert (tgt >= cfg.index_base).any(), "the target reads index tokens"


@pytest.mark.parametrize("cfg", [V5, V5_CORE], ids=["none", "core5"])
def test_a_v5e_tiers_synthetic_batch_is_the_models_contract_and_trains(cfg):
    from scmd.model.objective import MdlmObjective
    from scmd.model.scmd import Scmd
    from scmd.train.run import SyntheticSource

    b = SyntheticSource(cfg, n_examples=32, seed=1)(list(range(6)))
    _check_v5e_batch(cfg, b)
    torch.manual_seed(0)
    terms = MdlmObjective(p_tac=0.0, seed=0)(Scmd(cfg), b)
    assert math.isfinite(float(terms.loss_sum)) and terms.ptr_gold_n > 0


def _pointer_mask(seed: int, i: int, cfg) -> tuple[int, Any]:
    """`SyntheticSource._example`'s first draws, replayed: `(n_y, which proof positions are
    pointers)`. White-box on purpose — it is the one way to tell a pointer at `V + j` (the old
    offset) from a core token at the same id."""
    g = torch.Generator().manual_seed((seed * 1_000_003 + int(i)) & 0x7FFF_FFFF)
    torch.randint(1, cfg.k_max + 1, (1,), generator=g)
    n_t = int(torch.randint(cfg.lt // 2, cfg.lt + 1, (1,), generator=g).item())
    n_y = int(torch.randint(cfg.ly // 2, cfg.ly + 1, (1,), generator=g).item())
    torch.randint(8, output_vocab(cfg), (n_t,), generator=g)
    torch.randint(8, output_vocab(cfg), (n_y,), generator=g)
    return n_y, torch.rand(n_y, generator=g) < 0.08


def test_a_core_arms_synthetic_tokens_reach_its_core_rows_and_its_pointers_start_after_them():
    from scmd.train.run import SyntheticSource

    src = SyntheticSource(V5_CORE, n_examples=64, seed=2)
    b = src(list(range(64)))
    tgt = b["target"][b["target_mask"]]
    assert ((tgt >= V5_CORE.vocab_size) & (tgt < V5_CORE.v_out)).any(), \
        "the core rows [V_tok, V_out) are written as tokens (the target has no pointers)"
    n_ptr = 0
    for i in range(64):
        n_y, ptr = _pointer_mask(2, i, V5_CORE)
        row = b["proof"][i, :n_y]
        assert (row[ptr] >= V5_CORE.v_out).all(), "every pointer is V_out + j"
        assert (row[~ptr] < V5_CORE.v_out).all(), "every other position is a token or a core row"
        n_ptr += int(ptr.sum())
    assert n_ptr > 0


def test_the_registered_v5e_smoke_tier_trains_on_synthetic_batches():
    """`tiny-v5e`'s model tier: its batches were refused by its own model before (no handles)."""
    from scmd.model.objective import MdlmObjective
    from scmd.model.scmd import Scmd
    from scmd.train.run import SyntheticSource

    cfg = TIERS["small_v5e"]
    b = SyntheticSource(cfg, n_examples=8, seed=0)([0, 1])
    _check_v5e_batch(cfg, b)
    torch.manual_seed(0)
    assert math.isfinite(float(MdlmObjective(p_tac=0.0, seed=0)(Scmd(cfg), b).loss_sum))


# ── the FLOP count ───────────────────────────────────────────────────────────────────────────────

def test_the_output_head_counts_a_core_arms_core_rows():
    from scmd.train.run import flops_per_example

    none, top = TIERS["pilot_v5e"], TIERS["pilot_v5e_top100"]
    a, b = flops_per_example(none), flops_per_example(top)
    assert b.out_head - a.out_head == pytest.approx(2.0 * top.d * top.n_core * top.ly)
    assert (a.enc_proj, a.enc_attn, a.dec_proj) == (b.enc_proj, b.enc_attn, b.dec_proj)
    for cfg in (none, top, V5_CORE):
        f = flops_per_example(cfg)
        assert f.out_head == pytest.approx(2.0 * cfg.d * output_vocab(cfg) * cfg.ly
                                           + 2.0 * cfg.d * cfg.d * (2 * cfg.ly + cfg.k_max)
                                           + 2.0 * cfg.ly * cfg.k_max * cfg.d)


# ── negate (P17's probe), ported ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("cfg", [V5, V5_CORE], ids=["none", "core5"])
def test_the_negation_probe_runs_on_a_v5e_tier_and_restores_the_model_bitwise(cfg):
    """P17's probe on a v5e model: the batch carries the handles and roles the model refuses to run
    without, the catalogue's primary arm moves the output, and the involution restores it."""
    from scmd.model import negate as N
    from scmd.model.scmd import Scmd

    b = N.probe_batch(cfg, n=8, seed=1)
    assert {"slot_handle", "premise_role"} <= set(b)
    real = b["premise_mask"]
    assert torch.equal(b["premise"][:, :, 0][real], cfg.index_base + b["slot_handle"][real])
    assert (b["proof"] < output_vocab(cfg) + cfg.k_max).all()
    # the pointer positions, replayed from the probe's own first draws: pointers are V_out + j
    g = torch.Generator().manual_seed(1)
    torch.randint(8, output_vocab(cfg), (8, cfg.lt), generator=g)
    torch.randint(8, output_vocab(cfg), (8, cfg.ly), generator=g)
    ptr = torch.rand(8, cfg.ly, generator=g) < 0.08
    assert ptr.any() and (b["proof"][ptr] >= output_vocab(cfg)).all()
    assert (b["proof"][~ptr] < output_vocab(cfg)).all()
    if cfg.n_core:
        assert ((b["target"] >= cfg.vocab_size) & (b["target"] < cfg.v_out)).any(), \
            "the core rows are drawn as tokens"
    assert (b["premise_role"][real] >= 2).all() and (b["premise_role"][~real] == 0).all()
    torch.manual_seed(0)
    m = Scmd(cfg).eval()
    with torch.no_grad():
        before = N._logits(m, b).clone()
    out = N.output_delta(m, N.CATALOGUE["enc0-ff-f1"], batch=b)
    assert out["rel_l2_all"] > N.IDENTITY_TOL and math.isfinite(out["rel_l2_pointer"])
    with torch.no_grad():
        assert torch.equal(N._logits(m, b), before), "the negation is undone bit for bit"


def test_output_delta_splits_the_blocks_at_v_out(monkeypatch):
    """A core arm's core rows are vocabulary: `output_delta`'s pointer block starts at `V_out`.
    A perturbation that moves ONLY the core rows must read as a vocabulary change and leave the
    pointer block at exactly 0 — split at `vocab_size`, the core rows would land in `pointer`."""
    from scmd.model import negate as N
    from scmd.model.scmd import Scmd

    torch.manual_seed(0)
    m = Scmd(V5_CORE).eval()
    b = N.probe_batch(V5_CORE, n=2, seed=3)
    with torch.no_grad():
        base = N._logits(m, b)
    moved = base.clone()
    moved[..., V5_CORE.vocab_size:V5_CORE.v_out] += 1.0
    calls = iter([base, moved])
    monkeypatch.setattr(N, "_logits", lambda model, batch: next(calls))
    monkeypatch.setattr(N, "apply_", lambda model, spec: None)
    out = N.output_delta(m, N.CATALOGUE["enc0-ff-f1"], batch=b)
    assert out["rel_l2_pointer"] == 0.0 and out["max_abs_pointer"] == 0.0
    assert out["rel_l2_vocab"] > 0.0 and out["max_abs_vocab"] == pytest.approx(1.0)


# ── the in-loop eval's t = 1 pointer metrics ─────────────────────────────────────────────────────

def test_the_in_loop_pointer_metrics_read_core_tokens_as_vocabulary():
    """`_add_ptr_t1` is handed `V_out`: a core token in the gold proof is not a pointer position,
    and a slot index is counted from `V_out`. Read at `vocab_size` (the old call), the core token
    would be scored as a pointer to slot 0."""
    from types import SimpleNamespace

    from scmd.eval.inloop import _add_ptr_t1
    from scmd.model.objective import CLASS_CONTENT, CLASS_POINTER

    v_tok, n_core, k = 10, 2, 4
    v_out = v_tok + n_core
    proof = torch.tensor([[3, v_tok + 1, v_out + 2, 5]])           # a token, a core token, slot 2
    flat = torch.full((4, v_out + k), -9.0)
    flat[2, v_out + 2] = 5.0                                        # predicts slot 2 at the pointer
    classes = torch.tensor([CLASS_CONTENT, CLASS_CONTENT, CLASS_POINTER, CLASS_CONTENT])
    spos = SimpleNamespace(classes=classes, flat=flat, gold=proof.reshape(-1))
    acc: dict = {}
    _add_ptr_t1(acc, spos, proof, v_out)
    assert acc == {"n": 1.0, "top1": 1.0, "slot_top1": 1.0, "isgold": 1.0}
