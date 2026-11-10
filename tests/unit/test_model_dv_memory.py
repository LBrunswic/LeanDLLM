"""A packed DV tier's slot pass runs over REAL tokens (`scmd.model.dv._SlotTokens`, 2026-11-10).

The grid path it replaces built `(B·K, Lp, d)` fp32 tensors whatever the token count — on A6's
view (349 entries per example at the median, 632 at p99, A0's token count) that made the encoder's
activation peak 2.0x A0's on a median micro-batch and 3.25x on the worst, and its in-loop eval
chunk unfittable. Asserted here, on seeded synthetic batches that carry every channel the slot pass
reads (widths from 1 to `Lp` and padded entries, stubs, repeated local binders, constant uses of
other entries):

  * the token path equals the grid path it replaced — memory (real positions, in the same order,
    the same mask), pooled keys, target states, binder and kind masks — values and parameter
    gradients, to float reordering (the mean pool and the stub sums reduce over a width group, not
    `Lp`); the grid path is kept below as the reference, verbatim;
  * nothing the backward keeps is grid-sized: no saved tensor holds `B·K·Lp·d` elements or more.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import PAD_ID  # noqa: E402
from scmd.model import dv as DV  # noqa: E402
from scmd.model.layers import lengths_to_mask, masked_mean  # noqa: E402
from scmd.model.scmd import TIERS, Scmd  # noqa: E402

#: a packed DV tier at test width: SMALL_V6_DV's geometry (Lp 256, so every width group 16…256 can
#: occur) at d 32 and a short target
TIER = replace(TIERS["small_v6_dv"], d=32, h=2, lt=64)


def _batch(seed: int, *, b: int = 3, k: int = 24) -> dict:
    g = torch.Generator().manual_seed(seed)
    x = DV.dv_calibration_batch(TIER, g, b=b, k=k)
    lp = TIER.lp
    lens = torch.randint(1, lp + 1, (b, k), generator=g)
    short = torch.rand(b, k, generator=g) < 0.5
    lens = torch.where(short, torch.randint(1, 20, (b, k), generator=g), lens)
    real = torch.rand(b, k, generator=g) < 0.85
    real[:, 0] = True
    lens = torch.where(real, lens, torch.zeros_like(lens))
    x["premise_len"], x["premise_mask"] = lens, real
    x["entry_stub"] = (torch.rand(b, k, generator=g) < 0.3) & real
    pk, pd, pe, pf, pr = x["p_kind"], x["p_decl"], x["p_entry"], x["p_first"], x["premise"]
    for bi in range(b):
        for e in range(k):
            n = int(lens[bi, e])
            if n == 0:
                pk[bi, e].zero_(); pd[bi, e].zero_(); pe[bi, e].fill_(-1); pf[bi, e].fill_(-1)
                continue
            seen: dict[tuple[int, int], int] = {}
            for j in range(1, n):
                r = float(torch.rand(1, generator=g))
                if r < 0.15:                         # a local binder, declared or used again
                    kind = 1 + int(torch.randint(0, 2, (1,), generator=g))
                    key = (kind, int(torch.randint(0, 3, (1,), generator=g)))
                    first = seen.setdefault(key, j)
                    pk[bi, e, j], pd[bi, e, j], pe[bi, e, j], pf[bi, e, j] = kind, first == j, -1, first
                    pr[bi, e, j] = PAD_ID
                elif r < 0.45:                       # a constant use of a real entry
                    tgt = int(torch.randint(0, k, (1,), generator=g))
                    if not bool(real[bi, tgt]):
                        continue
                    first = seen.setdefault((3, tgt), j)
                    pk[bi, e, j], pd[bi, e, j], pe[bi, e, j], pf[bi, e, j] = 3, False, tgt, first
                    pr[bi, e, j] = PAD_ID
    return x


def _grid_encode(model, batch):
    """The packed path as it was before `_SlotTokens` (dv.py at gen1b 31f1991), verbatim but for
    the shared helpers, kept as this test's reference."""
    se, dvm, slot_in = model.encoder, model.dv, model.ptr.ptr_in
    premise, plen, pmask = batch["premise"], batch["premise_len"], batch["premise_mask"]
    target, tmask = batch["target"], batch["target_mask"]
    stub = batch["entry_stub"].to(torch.bool) & pmask
    b, k, lp = premise.shape
    lt = target.shape[1]
    d = se.d
    tok_mask = lengths_to_mask(plen, lp) & pmask.unsqueeze(-1)
    flat_mask = tok_mask.reshape(b * k, lp)
    pk, pd = batch["p_kind"].reshape(b * k, lp), batch["p_decl"].to(torch.bool).reshape(b * k, lp)
    pe, pf = batch["p_entry"].reshape(b * k, lp), batch["p_first"].reshape(b * k, lp)
    tk, td = batch["t_kind"], batch["t_decl"].to(torch.bool)
    te, tf = batch["t_entry"], batch["t_first"]
    p_ids = premise.reshape(b * k, lp)
    p_ent = pk > 0
    static = se.emb(torch.where(p_ent, torch.full_like(p_ids, PAD_ID), p_ids))
    roles = se._slot_roles(batch.get("premise_role"), b * k)
    pos_p = se.pos_enc(torch.arange(lp))
    xb = torch.where(p_ent.unsqueeze(-1), dvm.entity_input(pk, pd, static.dtype), static)
    xb = xb + pos_p + roles
    xp = DV._stream_input(xb, pk, pd, pe, pf, dvm.unknown.to(xb.dtype))
    xp = se._packed_slot_pass(xp, flat_mask, plen.reshape(b * k))
    pooled = masked_mean(xp, flat_mask, dim=1).view(b, k, d)
    xm = xp.view(b, k * lp, d)
    mem_tok_mask = flat_mask.view(b, k * lp)
    pe_m = pe.view(b, k * lp)
    is_use_m = (pk.view(b, k * lp) > 0) & ~pd.view(b, k * lp) & (pe_m >= 0) & mem_tok_mask
    e_m = pe_m.clamp(min=0)
    ment_m = is_use_m & stub.gather(1, e_m)
    s_sum = torch.zeros(b, k, d).scatter_add(1, e_m.unsqueeze(-1).expand(b, k * lp, d),
                                             xm * ment_m.unsqueeze(-1).to(xm.dtype))
    s_cnt = torch.zeros(b, k).scatter_add(1, e_m, ment_m.to(xm.dtype))
    has_slot = stub & (s_cnt > 0)
    pooled_enc = torch.where(has_slot.unsqueeze(-1), s_sum / s_cnt.clamp(min=1.0).unsqueeze(-1), pooled)
    vec_enc = torch.where((stub & ~has_slot).unsqueeze(-1), dvm.unknown.to(xm.dtype), slot_in(pooled_enc))
    t_ent = tk > 0
    tstatic = se._embed(torch.where(t_ent, torch.full_like(target, PAD_ID), target))
    tpos = se.pos_enc(torch.arange(lt))
    tb = torch.where(t_ent.unsqueeze(-1), dvm.entity_input(tk, td, tstatic.dtype), tstatic)
    tb = tb + tpos + se._target_role()
    t_content = DV._gather_rows(vec_enc, te.clamp(min=0))
    xt = DV._stream_input(tb, tk, td, te, tf, t_content)
    for layer in se.layers:
        xt = layer(xt, key_padding_mask=tmask)
    xt = se.final_norm(xt)
    t_use = t_ent & ~td & (te >= 0) & tmask
    e_t = te.clamp(min=0)
    ment_t = t_use & stub.gather(1, e_t)
    s_sum = s_sum.scatter_add(1, e_t.unsqueeze(-1).expand(b, lt, d), xt * ment_t.unsqueeze(-1).to(xt.dtype))
    s_cnt = s_cnt.scatter_add(1, e_t, ment_t.to(xt.dtype))
    pooled_final = torch.where((stub & (s_cnt > 0)).unsqueeze(-1), s_sum / s_cnt.clamp(min=1.0).unsqueeze(-1), pooled)
    vec = slot_in(pooled_final)
    const_m = (pk.view(b, k * lp) > 0) & (pe_m >= 0) & mem_tok_mask
    xm = torch.where(const_m.unsqueeze(-1), xm + DV._gather_rows(vec, e_m), xm)
    xm, mem_tok_mask = se._compact_memory(xm, mem_tok_mask)
    return {"mem": torch.cat([xt, xm], dim=1), "mem_mask": torch.cat([tmask, mem_tok_mask], dim=1),
            "pooled": pooled_final, "xt": xt}


def _new(model, batch):
    e = DV.dv_encode(model, batch)
    return {"mem": e.enc.mem, "mem_mask": e.enc.mem_mask, "pooled": e.enc.pooled, "xt": e.target_states}


def _model(seed=0):
    torch.manual_seed(seed)
    return Scmd(TIER).train()


def _scalar(out, seed):
    g = torch.Generator().manual_seed(seed)
    m = out["mem"][out["mem_mask"]]
    return ((m * torch.randn(m.shape, generator=g)).sum() + (out["pooled"] * torch.randn(out["pooled"].shape, generator=g)).sum()
            + (out["xt"] * torch.randn(out["xt"].shape, generator=g)).sum())


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_the_token_path_is_the_grid_path(seed):
    torch.set_num_threads(1)
    batch = _batch(seed)
    lens = batch["premise_len"][batch["premise_mask"]]
    groups = {w for w in (16, 32, 64, 128, 256) if bool(((lens <= w) & (lens > (0 if w == 16 else w // 2))).any())}
    assert {16, 256} <= groups, groups                  # the narrowest and the widest group both occur
    model = _model(seed)
    a, b = _grid_encode(model, batch), _new(model, batch)
    assert torch.equal(a["mem_mask"], b["mem_mask"])
    assert a["mem"].shape == b["mem"].shape
    real = a["mem_mask"]
    torch.testing.assert_close(b["mem"][real], a["mem"][real], rtol=1e-5, atol=1e-6)
    torch.testing.assert_close(b["pooled"], a["pooled"], rtol=1e-5, atol=1e-6)
    torch.testing.assert_close(b["xt"], a["xt"], rtol=1e-5, atol=1e-6)
    # gradients, every parameter
    ga = torch.autograd.grad(_scalar(a, seed), [p for p in model.parameters()], allow_unused=True)
    gb = torch.autograd.grad(_scalar(_new(model, batch), seed), [p for p in model.parameters()], allow_unused=True)
    for (name, _), x, y in zip(model.named_parameters(), ga, gb):
        assert (x is None) == (y is None), name
        if x is not None:
            # a gradient is a sum over every position that reads the parameter (pos_enc's runs to
            # ~10^3): held to its own scale, 1e-5 of the tensor's largest entry — measured ~3e-7,
            # i.e. a couple of fp32 ulps of the sum, which is float reordering and nothing else
            assert (x - y).abs().max() <= 1e-5 * x.abs().max() + 1e-12, name


def test_nothing_the_backward_keeps_is_grid_sized():
    """No saved tensor is laid out on the grid — `(B·K, Lp, ·)` or `(B, K·Lp, ·)` — whatever its
    token count; the reference path keeps several, so the check is live."""
    torch.set_num_threads(1)
    batch = _batch(5, b=4, k=48)
    b, k, lp = batch["premise"].shape
    model = _model()

    def kept(fn) -> list[tuple[int, ...]]:
        out: list[tuple[int, ...]] = []

        def pack(t):
            if t.dim() >= 2 and (tuple(t.shape[:2]) in {(b * k, lp), (b, k * lp)}):
                out.append(tuple(t.shape))
            return t

        with torch.autograd.graph.saved_tensors_hooks(pack, lambda t: t):
            fn(model, batch)
        return out

    assert not kept(DV.dv_encode), "a grid-laid tensor is kept for the backward"
    assert kept(_grid_encode), "the reference path keeps one — the check is live"
