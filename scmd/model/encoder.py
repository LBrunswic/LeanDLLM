"""§5.1's set encoder: one weight-shared stack, applied to the TARGET and to each `BASE` slot alone.

THE STRUCTURAL CLAIM, AND WHY THE SHAPE IS THE PROOF
────────────────────────────────────────────────────
§5.1 says the architecture is permutation-invariant in `BASE`. That is not a property this module
achieves by adding a symmetriser — it is a property of a `reshape`. Premises are folded into the
batch (`(B, K, Lp) -> (B·K, Lp)`), the encoder stack runs, and nothing inside it can see another
slot. Order therefore cannot enter, and the only residual disagreement between two orderings is
floating-point reduction order in the decoder's cross-attention sum — which is why the gate is
`1e-12` in fp64 rather than `0`, and why bf16 is restated as *joint-argmax agreement* instead of
being dropped (`plan/P4-model/caveats.md` §2).

`chen2024premiseorder` is the reason this is worth paying for: LLM provers lose accuracy when the
same premises arrive in a different order, and §9's shuffled-`BASE` ablation is supposed to measure
*zero* effect for SCMD. It can only measure zero if zero is structural.

WHAT MAKES A SLOT REAL, IN THREE PLACES THAT MUST AGREE
───────────────────────────────────────────────────────
`scmd.data.dataset.collate` ships `premise_len` (int per slot) *beside* `premise_mask` (bool per
slot) because a masked mean needs the count and recomputing it from the mask is the kind of thing
that silently disagrees. This module uses both and CHECKS they agree: a slot marked real with zero
tokens would pool to the zero vector and be indistinguishable from padding, which is the failure
GAP-M3-001 describes arriving through the front door instead.

The three consumers of "real", all fixed here:

  * the encoder's own self-attention over a slot's `Lp` positions — `key_padding_mask` from
    `premise_len`, so a 31-token premise does not attend to 49 `<pad>`;
  * the pooled pointer key — `masked_mean` over the same mask, empty slots exactly zero (fix 2);
  * the decoder's cross-attention memory — `mem_mask` over `[Lt ; K·Lp]`, so a padded slot
    contributes nothing to any proof position (fix 1).

WHY THE MEMORY IS `[TARGET ; PREMISES]` AND NOT A POOLED SUMMARY
────────────────────────────────────────────────────────────────
§5.3: "the only route to the right slot is through the type". Cross-attention sees every premise
TOKEN, not a per-slot summary; the pooled vector exists only as the pointer head's key. A memory of
`K` pooled vectors would be cheaper and would make the pointer head's job into a nearest-neighbour
lookup over a representation the decoder never reads — the model would then be selecting over
summaries, and §9's premise-precision numbers would be about the summariser.

The cost is stated because it is the dominant term in the whole design: `Lt + K·Lp` is
`128 + 64·80 = 5,248` cross-attention keys per example at the `Lp` S8b froze (`schemas.LP`), up from
2,176 at the `Lp = 32` §5.4's throughput table was measured against. That is why the four
throughput/VRAM keys in `[S9.thresholds]` are marked stale by construction.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import torch
from torch import Tensor, nn

from scmd.common.schemas import PREMISE_ID
from scmd.model.layers import EncoderLayer, lengths_to_mask, masked_mean


@dataclass(frozen=True)
class Encoded:
    """What the decoder and the pointer head need, and nothing else.

    Kept as a dataclass rather than a tuple because `mem` and `mem_mask` must travel together —
    every bug this module exists to prevent is a `mem` that reached an attention call without its
    mask, and a tuple invites `mem, _ = encode(...)`.
    """

    #: `(B, Lt + K·Lp, d)` — the TARGET's tokens followed by every slot's tokens, in slot order.
    mem: Tensor
    #: `(B, Lt + K·Lp)` bool, `True == real key`.
    mem_mask: Tensor
    #: `(B, K, d)` — the masked-mean pointer key per slot. Exactly zero for a padded slot.
    #: `(B, K, 2d)` under `ScmdConfig.dual_key`, the two halves being `[text ; signature]`; a padded
    #: slot is exactly zero in BOTH halves, which is what keeps "zero pooled means absent" true.
    pooled: Tensor
    #: `(B, K)` bool — which slots exist for this example. The pointer head turns `False` into `-inf`.
    slot_mask: Tensor
    #: The optional FlexAttention `BlockMask` over `mem_mask`, or `None` for the dense kernel path.
    #: A THIRD view of the same fact, and it travels here for the same reason `mem_mask` does: the
    #: one bug this dataclass exists to prevent is a `mem` reaching an attention call without the
    #: mask that goes with it. `Scmd.encode` fills it when `perf.flex_cross_attention` is on, which
    #: is once per encode — once per training step, and once per repair loop rather than once per
    #: denoising step. Typed `Any` because `torch.nn.attention.flex_attention.BlockMask` does not
    #: exist before torch 2.5 and this module must import on the bare interpreter.
    mem_block_mask: Any | None = None

    @property
    def batch(self) -> int:
        return int(self.mem.shape[0])

    @property
    def k(self) -> int:
        return int(self.pooled.shape[1])


class SetEncoder(nn.Module):
    """The shared encoder stack, the shared positional table, and the two-valued segment embedding.

    ONE stack for both roles, as in the skeleton, distinguished by `seg`: the TARGET is a statement
    and so is every premise, and giving them separate stacks would double the encoder's parameters
    to express a distinction one embedding already makes.

    `pos_enc` is shared across the TARGET and the premises (fix 5), sized `max(Lt, Lp)`. Sharing is
    the invariance-preserving choice: a *premise-index* positional embedding — the natural thing to
    add if one forgets what the module is for — gives O(1) relative error on the permutation test,
    which is five orders above the fp32 tolerance and is exactly what that tolerance discriminates.
    A *within-premise* position table is fine and necessary; a *per-slot* one is not, and
    `Scmd.k_axis_offenders` refuses any parameter with a `K`-sized axis so the mistake cannot be made
    silently (`plan/P4-model/caveats.md` §3: it is invisible until `K` changes).
    """

    def __init__(self, *, vocab_size: int, d: int, h: int, n_layers: int, lt: int, lp: int,
                 final_norm: bool = True, sig_split_id: int | None = None,
                 null_channel: bool = False, target_pointers: bool = False) -> None:
        super().__init__()
        #: corpus_v5c: embed `V + slot` target ids through the pointer head (`ScmdConfig`).
        self.target_pointers = bool(target_pointers)
        self.d, self.lt, self.lp = d, lt, lp
        #: `None` is the shipped model, bit for bit — no extra parameter, no extra tensor op, and
        #: `pooled` stays `(B, K, d)`. An id splits every slot there and pools the halves apart.
        self.sig_split_id = sig_split_id
        #: The attribution control: split at a marker that is treated as never present, so stream A
        #: is the flat masked mean and stream B is `no_sig` everywhere. See `ScmdConfig`.
        self.null_channel = bool(null_channel)
        self.emb = nn.Embedding(vocab_size, d)
        self.pos_enc = nn.Embedding(max(lt, lp), d)
        self.seg = nn.Embedding(2, d)          # 0 = TARGET, 1 = BASE premise
        self.layers = nn.ModuleList([EncoderLayer(d, h) for _ in range(n_layers)])
        # Disclosed deviation from the skeleton (2·d parameters). Pre-norm stacks leave their output
        # unnormalised; the decoder can absorb that through its own pre-norms, but the POOLED vector
        # is the pointer head's key and its scale would otherwise be a function of `n_layers`. That
        # would make fix 6's init band a property of encoder depth rather than of the head.
        self.final_norm = nn.LayerNorm(d) if final_norm else nn.Identity()
        if sig_split_id is not None:
            #: THE SECOND HALF OF A SLOT WHOSE SUFFIX WAS TRUNCATED AWAY. Measured over every
            #: shipped sig shard: 0.9694 of slots carry the marker, and the 3.06% that do not are
            #: EXACTLY the slots whose text alone reached the 72-token budget — survival is 1.0000
            #: below it, and the missing set is identical across the d8/tele/cdepth families, so it
            #: cannot confound one channel against another.
            #:
            #: WHY A LEARNED CONSTANT AND NOT ZERO. `masked_mean` returns exactly zero for an empty
            #: group, and zero is what a PADDED slot pools to — the fix-2 ambiguity, one layer down
            #: and in half the vector. Worse, `ptr_k` SUMS the two halves, so "no suffix" and "no
            #: slot" would arrive at the head as the same input, and the model would learn
            #: `B == 0 => the text was long`: a LENGTH signal delivered through the channel that is
            #: supposed to carry STRUCTURE, which is the confound the null-channel arm exists to
            #: catch. One `d`-vector costs 512 parameters at pilot width and is nameable in a report.
            self.no_sig = nn.Parameter(torch.zeros(d))

    def forward(self, target: Tensor, target_mask: Tensor, premise: Tensor,
                premise_len: Tensor, premise_mask: Tensor,
                target_ptr_embed: Callable[[Tensor, Tensor], Tensor] | None = None) -> Encoded:
        """`(B, Lt)`, `(B, Lt)`, `(B, K, Lp)`, `(B, K)`, `(B, K)` -> `Encoded`.

        Every argument is required. `target_mask` and `premise_mask` are bool with `True == real`;
        `premise_len` is the token count per slot and must be positive exactly where `premise_mask`
        is `True`.

        TARGET POINTERS (corpus_v5c, ruling 2, 2026-09-26). A target id `>= vocab_size` names BASE
        slot `id - vocab_size`, as in the proof. It is embedded exactly as the decoder embeds a proof
        pointer — `emb(PREMISE_ID) + target_ptr_embed(pooled, slot)`, the pointer head's
        `input_embedding`, a GATHER and so permutation-safe — from THIS encoder's `pooled`, i.e.
        before any slot refiner (which reads the target summary, so the post-refiner vector would be
        a cycle). That needs the premises pooled first, so the premise stack now runs to completion
        before the target stack: the two were always separate calls through the same layers and never
        exchanged anything, so the reorder changes no value. A pointer past `K` or a pointer with no
        embedding to take is REFUSED, never clamped: `split_ptr_in_ids`' clamp is right for a decoder
        position the mask discards and wrong for an input the encoder reads.

        THE SWITCH IS STATIC (`target_pointers`, set at construction), and the VALUE checks are not
        here: a data-dependent test would be a GPU->CPU sync plus a branch, i.e. a graph break under
        the adopted `torch.compile`. `scmd.data.dataset.collate(vocab_size=...)` refuses, on the CPU,
        a target pointer past its OWN example's `K` (not merely the batch's), and the run guard
        refuses a model whose switch disagrees with the shard manifest.
        """
        b, k, lp = premise.shape
        if premise_len.shape != (b, k) or premise_mask.shape != (b, k):
            raise ValueError(
                f"premise is {tuple(premise.shape)} but premise_len is "
                f"{tuple(premise_len.shape)} and premise_mask is {tuple(premise_mask.shape)}"
            )
        if target_mask.shape != target.shape:
            raise ValueError(f"target {tuple(target.shape)} vs mask {tuple(target_mask.shape)}")
        if lp != self.lp:
            raise ValueError(f"premise slot width {lp} != Lp {self.lp}")
        tok_mask = lengths_to_mask(premise_len, lp) & premise_mask.unsqueeze(-1)
        sep_at: Tensor | None = None
        bad = (premise_len > 0) != premise_mask
        if self.sig_split_id is not None:
            # THE FIRST-OCCURRENCE INDEX, WITHOUT A LOOP AND WITHOUT A BRANCH. `cumsum == 0` is True
            # exactly on the tokens BEFORE the first marker, so its row-sum IS that index — and it
            # is `lp` when there is no marker at all, which makes the truncated-suffix fallback
            # arrive for free (`pos < lp` is every real token, `pos > lp` is none) instead of as a
            # second `where`. Every shape here is static, so dynamo traces the whole block and the
            # only graph break in this method stays the deliberate one below.
            if self.null_channel:
                # THE CONTROL: the marker is not looked for. `sep_at = lp` is the same value the
                # first-occurrence index takes when no marker exists, so this reuses the fallback
                # path exactly rather than adding a second one — every slot's stream A is the whole
                # slot and every stream B is `no_sig`.
                sep_at = torch.full((b, k), lp, dtype=torch.long, device=premise.device)
            else:
                is_sep = (premise == self.sig_split_id) & tok_mask
                sep_at = (is_sep.to(torch.int32).cumsum(dim=2) == 0).sum(dim=2)
            # A slot whose marker is its FIRST token has an empty TEXT half, which pools to exactly
            # zero — the padding signature again. Folded into the SAME reduction as the fix-2 check
            # so the sync count does not change.
            bad = bad | ((sep_at == 0) & premise_mask)
        if bool(bad.any()):
            # THIS LINE IS A GRAPH BREAK UNDER `torch.compile`, AND IT IS LEFT IN. `bool(...)` on a
            # device tensor is a data-dependent Python branch: dynamo cannot trace it, so it splits
            # `Scmd.encode`'s graph here and the call syncs the stream. It was already a sync in the
            # eager path — the cost is not new, only newly visible in dynamo's log — and the guard is
            # load-bearing (see below). If node1's `[S16]` run shows the break costing real time, the
            # honest fixes are to hoist the check into `scmd.data.dataset.collate`, where the batch is
            # built once and on the CPU, or to make it a debug-mode assertion; NOT to delete it.
            #
            # A slot marked real with zero tokens pools to the zero vector, which is exactly what a
            # PADDED slot pools to — so the two become indistinguishable downstream and the pointer
            # head is asked to select between a premise and an absence. `scmd.data.assemble` raises
            # on a distractor with no tokens for the same reason; this is the same invariant checked
            # where the tensors are, because a hand-built batch never goes through `assemble`.
            if bool(((premise_len > 0) != premise_mask).any()):
                raise ValueError(
                    "premise_mask disagrees with premise_len > 0. A real slot with no tokens is "
                    "indistinguishable from padding once pooled; fix the batch, not the mask."
                )
            # We are already on the raising path, so the extra sync costs nothing.
            raise ValueError(
                f"a real slot begins with the split token (id {self.sig_split_id}), so its TEXT "
                "half is empty and pools to exactly zero — the same vector a padded slot pools to. "
                "A sig suffix is appended after the rest and can never be first; a batch where it "
                "is names the wrong `sig_split_id` or the wrong tokenizer."
            )

        if target.shape[1] > self.pos_enc.num_embeddings:
            raise ValueError(
                f"target is {target.shape[1]} tokens but pos_enc holds "
                f"{self.pos_enc.num_embeddings} (max(Lt, Lp)); §5.2 sizes Lt at {self.lt}"
            )
        vocab = self.emb.num_embeddings
        if self.target_pointers and target_ptr_embed is None:
            raise ValueError(
                "this encoder was built with target_pointers=True and no target_ptr_embed was "
                "given — a target-pointer shard needs the pointer head's input embedding")
        pos_p = torch.arange(lp, device=premise.device)
        xp = (self.emb(premise.reshape(b * k, lp))
              + self.pos_enc(pos_p) + self.seg.weight[1])

        flat_tok_mask = tok_mask.reshape(b * k, lp)
        for layer in self.layers:
            # The premise pass is a SEPARATE call on a tensor whose batch axis is `B·K`: nothing in
            # the layer can see across slots, so slot order cannot enter. That is §5.1, and it is a
            # property of this reshape rather than of any symmetrisation.
            xp = layer(xp, key_padding_mask=flat_tok_mask)
        xp = self.final_norm(xp)

        if sep_at is None:
            pooled = masked_mean(xp, flat_tok_mask, dim=1).view(b, k, self.d)
        else:
            flat_sep = sep_at.reshape(b * k, 1)
            at = torch.arange(lp, device=premise.device).unsqueeze(0)
            # The marker itself is in NEITHER half. Averaging it into one side would make that
            # side's mean a function of the other side's existence, which is the dilution this
            # readout exists to remove, reintroduced at one token.
            text = masked_mean(xp, flat_tok_mask & (at < flat_sep), dim=1)
            sig_mask = flat_tok_mask & (at > flat_sep)
            sig = masked_mean(xp, sig_mask, dim=1)
            sig = torch.where(sig_mask.any(dim=1, keepdim=True), sig, self.no_sig.to(sig.dtype))
            # THE PAD CONTRACT, RESTATED OVER THE CONCATENATED VECTOR. `text` is already exactly
            # zero for a padded slot because `masked_mean` says so; `no_sig` would not be, so it is
            # masked back. `SlotGraphRefiner` re-multiplies by `keep` for the same reason.
            live = flat_tok_mask.any(dim=1, keepdim=True).to(sig.dtype)
            pooled = torch.cat([text, sig * live], dim=-1).view(b, k, 2 * self.d)
        pos = torch.arange(target.shape[1], device=target.device)
        if self.target_pointers:
            # Taken unconditionally when the switch is on — no sync, no branch on the data. A
            # position holding an ordinary token gathers slot 0 and multiplies it by zero.
            is_ptr = target >= vocab
            tok = torch.where(is_ptr, torch.full_like(target, PREMISE_ID), target)
            slot = torch.where(is_ptr, target - vocab, torch.zeros_like(target))
            xt = self.emb(tok) + is_ptr.unsqueeze(-1).to(xp.dtype) * target_ptr_embed(pooled, slot)
        else:
            xt = self.emb(target)
        xt = xt + self.pos_enc(pos) + self.seg.weight[0]
        for layer in self.layers:
            xt = layer(xt, key_padding_mask=target_mask)
        xt = self.final_norm(xt)
        mem = torch.cat([xt, xp.view(b, k * lp, self.d)], dim=1)
        mem_mask = torch.cat([target_mask, flat_tok_mask.view(b, k * lp)], dim=1)
        return Encoded(mem=mem, mem_mask=mem_mask, pooled=pooled, slot_mask=premise_mask)
