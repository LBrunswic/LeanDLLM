"""X-064: the decoder for a batch whose rows all share ONE encoding — the draw's shape.

`scmd.eval.v5e_draw` replicates one assembled example across the batch, so every row's `mem`
(`TARGET ; BASE`, up to 1,024 + 128·256 = 33,792 positions) is the same tensor. `Scmd.decode` still
re-projects that memory into each layer's cross-attention keys and values for every row at every
denoising step — at the pilot geometry about half of a step's FLOPs — and builds a dense
`(B, 1, Ly, S)` attention mask per layer.

`SharedMemDecoder(model, enc)` computes each decoder layer's cross-attention K/V ONCE, from row 0,
and folds the batch into the query axis (`(1, h, B·Ly, dh)` queries against `(1, h, S, dh)` keys),
with a `(1, 1, 1, S)` mask. That is the same function — attention is independent per query, and
the rows' memories are identical (checked bitwise at construction; anything else is refused) — but
it is NOT the same kernel launch, so it is not promised bitwise: `decode(y)` is compared against
`model.decode(enc, y)` before use (`doc/seq-early-exit.md`). Self-attention, the MLP, the pointer
head and the output constraints are the model's own modules, called as `Scmd.decode` calls them.

M3: never imports `scmd.lean`. Eager only: refused with a flex `BlockMask` or a causal decoder.
"""
from __future__ import annotations

from typing import Any

import torch
import torch.nn.functional as F
from torch import Tensor


class SharedMemError(ValueError):
    pass


class SharedMemDecoder:
    def __init__(self, model: Any, enc: Any) -> None:
        from scmd.model.layers import _sdpa_mask

        if getattr(enc, "mem_block_mask", None) is not None:
            raise SharedMemError("shared-memory decoding is the dense path; a flex BlockMask is set")
        if getattr(model.cfg, "causal", False):
            raise SharedMemError("shared-memory decoding is for the diffusion decoder")
        mem, mm = enc.mem, enc.mem_mask
        if not (bool((mem == mem[:1]).all()) and bool((mm == mm[:1]).all())):
            raise SharedMemError("the batch's rows do not share one encoding (bitwise)")
        self.model, self.enc = model, enc
        m0 = mem[:1]
        s = m0.shape[1]
        self.mask, alive = _sdpa_mask(mm[:1], causal=False, q_len=1, k_len=s, device=m0.device)
        self.alive = None if alive is None else bool(alive[0])
        self.kv = []
        with torch.no_grad():
            for layer in model.dec:
                att = layer.cross_att
                c = m0.shape[-1]
                k, v = att.kv(m0).split(c, dim=2)
                dh = c // att.h
                self.kv.append((k.view(1, s, att.h, dh).transpose(1, 2).contiguous(),
                                v.view(1, s, att.h, dh).transpose(1, 2).contiguous()))

    def _cross(self, att: Any, x: Tensor, k: Tensor, v: Tensor) -> Tensor:
        b, t, c = x.shape
        h, dh = att.h, c // att.h
        q = att.q(x).view(b, t, h, dh).permute(2, 0, 1, 3).reshape(1, h, b * t, dh)
        y = F.scaled_dot_product_attention(q, k, v, attn_mask=self.mask)
        y = att.o(y.reshape(h, b, t, dh).permute(1, 2, 0, 3).reshape(b, t, c))
        if self.alive is False:
            y = y * 0.0
        return y

    def decode(self, enc: Any, y_noisy: Tensor) -> Tensor:
        """`model.decode(enc, y_noisy)` for an `enc` whose rows are this decoder's encoding (all of
        them, or a row subset under `compact` — the per-row fields are read from `enc`)."""
        from scmd.model.heads import apply_output_constraints, gated_output

        m = self.model
        x = m.decoder_input(enc, y_noisy)
        for layer, (k, v) in zip(m.dec, self.kv):
            x = x + layer.drop(layer.self_att(layer.n1(x), key_padding_mask=None))
            x = x + layer.drop(self._cross(layer.cross_att, layer.n2(x), k, v))
            x = x + layer.drop(layer.ff(layer.n3(x)))
        x = m.nf(x)
        vocab_logits = F.linear(x, m.encoder.emb.weight)
        ptr_logits = m.ptr.logits(x, enc.pooled, enc.slot_mask)
        if m.ptr.gate is not None:
            return gated_output(vocab_logits, ptr_logits, m.ptr.gate(x))
        return apply_output_constraints(vocab_logits, ptr_logits)


__all__ = ["SharedMemDecoder", "SharedMemError"]
