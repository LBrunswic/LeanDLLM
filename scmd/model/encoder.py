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
from typing import Any, Callable, Final

import torch
from torch import Tensor, nn

from scmd.common.schemas import PREMISE_ID
from scmd.model.layers import EncoderLayer, lengths_to_mask, masked_mean
from scmd.model.slot_graph import check_mode, mention_adjacency

# ══ corpus v5e: the role table's fixed rows, and the anchoring modes ═════════════════════════════
#: With `ScmdConfig.n_roles > 0` the segment embedding becomes a ROLE table and these rows are
#: fixed. A padded slot carries `ROLE_PAD` (it is masked everywhere, so the row is never read into
#: an output, but the lookup must be valid); the target stream reads `ROLE_TARGET`; a real slot's
#: `premise_role` is its ROW KIND in `[ROLE_FIRST_KIND, n_roles)` — theorem, definition, structure,
#: constructor, instance, equation, … — and never its gold / distractor / context status, which
#: would be a gold tell. The data side owns the enumeration of kinds — the v5e view's nine take
#: 2..10, a table agreed on 2026-10-04 (`scmd.model.scmd.V5E_N_ROLES`); the model owns these three.
#: Literals rather than a `scmd.common.schemas` import because the collate that writes them must
#: stay torch-free and `scmd.data` does not import `scmd.model`; the data side mirrors them.
ROLE_PAD: Final[int] = 0
ROLE_TARGET: Final[int] = 1
ROLE_FIRST_KIND: Final[int] = 2
#: `"none"`: an index token reads `IDX[h]` alone. `"late"`: the handle table anchors it after the
#: slot pass (`SetEncoder`'s docstring). Late is the only anchoring there is: an EARLY one would
#: need a slot's pooled vector before the slot pass that produces it.
ANCHORS: Final[tuple[str, ...]] = ("none", "late")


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
    #: corpus v5e. `(B, K)` int64, each slot's own handle `h` (−1 for padding), carried to the
    #: decoder because a proof pointer read as an input adds `IDX[slot_handle[b, j]]`. `None` when
    #: the model has no index tokens.
    slot_handle: Tensor | None = None
    #: corpus v5e diagnostics, `(B,)` int64 device tensors — reading them is the caller's sync, so
    #: nothing here costs the training step one. `n_unanchored`: the DISTINCT handles an example
    #: mentions (in its target or in a real slot's tokens) that no real slot carries — constants
    #: named but not shown, each of which read `U`. `n_overflow`: the `<c>` positions it reads.
    #: `None` when the model has no index tokens.
    n_unanchored: Tensor | None = None
    n_overflow: Tensor | None = None
    #: corpus v5e, `core_shown` only: `(B, K)` int64, the CORE id a real slot opens with (the slot
    #: shows that core constant), −1 for every other slot. The decoder reads it to anchor a core
    #: token it is fed to the slot showing its constant. `None` when the switch is off.
    slot_core: Tensor | None = None
    #: V-C3a (`ScmdConfig.slot_graph`), diagnostics only: `(B, K, K)` bool, the mention graph the
    #: slot-graph block read — `slot_adj[b, i, j]` is "slot i's live tokens name slot j's constant"
    #: (`scmd.model.slot_graph.mention_adjacency`). Nothing downstream reads it; it travels so a probe
    #: and a test can check the graph the model saw. `None` when the switch is off.
    slot_adj: Tensor | None = None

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

    CORPUS V5E: A RANGE-SPLIT INPUT, ROLES, AND INDEX TOKENS (`doc/v5e-model-2026-10-04.md`)
    ─────────────────────────────────────────────────────────────────────────────────────────
    Every switch below is STATIC, set at construction from `ScmdConfig`, and at its default the
    module is the pre-v5e one bit for bit — the same parameters, and the same ops in the same order
    (`tests/unit/test_model_v5e_defaults.py`). Under `torch.compile` none of them is a graph break.

      * `n_core` rows follow the tokenizer's `V_tok` rows inside `emb`, which is the tied output
        table, so a core constant is written and read through one row.
      * `index_pool = H > 0` adds `index`, a READ-ONLY table of `H + 1` rows: `IDX[0..H-1]` for the
        index tokens `η_h` (ids `index_base + h`) and the last row for `<c>` (the overflow index).
        It sits outside the tied table, so nothing can be written through it. `_embed` is the
        range split: ids below `V_out` read `emb`, ids at or above `index_base` read `index`, and a
        pointer id in between is legal only as a target pointer — anywhere else it reaches `emb`
        out of range and raises, which is the loud failure an off-by-one upstream deserves.
      * `n_roles > 0` turns `seg` into the ROLE table (`ROLE_PAD`, `ROLE_TARGET`, then the slot row
        kinds), read per slot from the batch's `premise_role`.

    LATE ANCHORING (`anchor = "late"`). An index token says "this constant" without saying which
    slot, if any, shows it; anchoring says it. After the slot pass, the HANDLE TABLE gives handle
    `h` the vector `T[b, h] = ptr_in(pooled[b, j])` of the slot `j` whose handle it is — the same
    projection a pointer read as an input goes through — and a handle no slot carries gets the
    learned `U` instead (the constant is named but not shown). Write `A[b, h]` for that anchor.
    Then:

      * the slot pass itself can only read `IDX[h]`: no pooled vector exists before it runs;
      * the pooled pointer keys are taken from that first pass, so a slot's own handle token can
        never feed `pooled_j` back into `pooled_j`;
      * `A` is added to the SLOT MEMORY at every index-token position, after pooling, so the
        decoder's cross-attention reads anchored slot memory;
      * the target stack runs after the slot pass and embeds `η_h` as `IDX[h] + A[b, h]` directly.

    `<c>` reads its own row and is never anchored: it stands for no particular constant. The
    anchor is computed as a one-hot match of each position's handle against `slot_handle` and a
    `bmm` with `ptr_in(pooled)` — no scatter and no data-dependent shape, so it is deterministic
    under `use_deterministic_algorithms` and traces whole under `torch.compile`. The slots' handles
    must be DISTINCT within an example (the data side's injection); a duplicate would sum two
    slots into one anchor, and nothing here can see it without a sync — the collate checks it.

    V-C3a's SLOT GRAPH (`slot_graph`, WP-S2). With the switch on, `forward` takes `slot_refine`
    (`Scmd.mgraph`, a `scmd.model.slot_graph.SlotMentionBias`) and applies it AFTER pooling and
    BEFORE the handle table is built: the mention graph is the anchoring match itself, reduced over
    each slot's live positions (the core-token match OR'd in under `core_shown`), and the refined
    `pooled` is what `ptr_in` turns into the anchors, what the pointer head scores against and what
    the decoder's `pointer_input` / `core_input` read. Off (the default), no op is added anywhere.
    """

    def __init__(self, *, vocab_size: int, d: int, h: int, n_layers: int, lt: int, lp: int,
                 final_norm: bool = True, sig_split_id: int | None = None,
                 null_channel: bool = False, target_pointers: bool = False,
                 n_core: int = 0, k_max: int = 0, index_pool: int = 0, n_roles: int = 0,
                 anchor: str = "none", slot_pack: bool = False, pool_own: bool = False,
                 core_shown: bool = False, slot_graph: str = "none") -> None:
        super().__init__()
        #: V-C3a (`ScmdConfig.slot_graph`): static, a Python string, so `forward`'s branch on it is
        #: no graph break. The block itself is the caller's (`slot_refine`), as `ptr_in` is.
        self.slot_graph = check_mode(slot_graph)
        if slot_graph != "none" and not (index_pool and anchor == "late"):
            raise ValueError(f"slot_graph={slot_graph!r} reads late anchoring's own index-token "
                             "match: it needs index_pool > 0 and anchor='late'")
        #: corpus v5e geometry (`ScmdConfig.slot_pack` / `pool_own`). Both off is the shipped
        #: encoder, bit for bit: neither adds a parameter, and off they add no tensor op.
        self.slot_pack, self.pool_own = bool(slot_pack), bool(pool_own)
        #: corpus_v5c: embed `V + slot` target ids through the pointer head (`ScmdConfig`).
        self.target_pointers = bool(target_pointers)
        self.d, self.lt, self.lp = d, lt, lp
        #: corpus v5e, all static. `vocab_size` is the TOKENIZER's `V_tok`; the tied table is
        #: `V_out = V_tok + n_core` rows; index ids start at `V_out + k_max` whatever a batch's `K`.
        if anchor not in ANCHORS:
            raise ValueError(f"anchor {anchor!r} must be one of {ANCHORS}")
        if anchor != "none" and not index_pool:
            raise ValueError(f"anchor={anchor!r} needs index tokens to anchor (index_pool > 0)")
        if index_pool and k_max < 1:
            raise ValueError("index_pool > 0 needs k_max: index ids start at V_out + k_max")
        self.n_core, self.k_max = int(n_core), int(k_max)
        self.index_pool, self.n_roles, self.anchor = int(index_pool), int(n_roles), anchor
        self.v_out = vocab_size + self.n_core
        self.index_base = self.v_out + self.k_max
        #: `ScmdConfig.core_shown`: anchor CORE-token positions to the slot showing their constant.
        #: Off, no tensor op is added anywhere (the shipped encoder, bit for bit).
        if core_shown and not (self.n_core and anchor == "late"):
            raise ValueError("core_shown needs a named core (n_core > 0) and anchor='late'")
        self.core_shown, self.vocab_tok = bool(core_shown), int(vocab_size)
        #: `None` is the shipped model, bit for bit — no extra parameter, no extra tensor op, and
        #: `pooled` stays `(B, K, d)`. An id splits every slot there and pools the halves apart.
        self.sig_split_id = sig_split_id
        #: The attribution control: split at a marker that is treated as never present, so stream A
        #: is the flat masked mean and stream B is `no_sig` everywhere. See `ScmdConfig`.
        self.null_channel = bool(null_channel)
        self.emb = nn.Embedding(self.v_out, d)
        self.pos_enc = nn.Embedding(max(lt, lp), d)
        #: 0 = TARGET, 1 = BASE premise; or, under `n_roles`, the role table (`ROLE_*` above).
        self.seg = nn.Embedding(self.n_roles or 2, d)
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
        if self.index_pool:
            #: `IDX[0..H-1]`, then `<c>`. Registered LAST, so a pre-v5e module's `state_dict` order
            #: is untouched; the seeded draw walks names in sorted order, so placement here cannot
            #: move anyone else's numbers either way.
            self.index = nn.Embedding(self.index_pool + 1, d)
        if self.anchor == "late":
            #: `U`, the anchor of a handle no slot carries. One `d`-vector, zero at init (as
            #: `no_sig`): an unanchored index token starts as `IDX[h]` alone and learns what "named
            #: but not shown" should add. 1-D, so the seeded draw does not touch it.
            self.unanchored = nn.Parameter(torch.zeros(d))

    # ── corpus v5e: the range split, the roles and the handle's own row ─────────────────────────
    def _embed(self, ids: Tensor) -> Tensor:
        """Any id tensor -> `(..., d)`: `emb` below `V_out`, `index` from `index_base` on.

        Without index tokens this IS `self.emb(ids)`, the pre-v5e lookup. With them, two lookups
        and a `where`: no branch, no sync. Ids past `<c>` index `index` out of range and pointer ids
        reach `emb` out of range — both raise, neither is clamped into a plausible row.
        """
        if not self.index_pool:
            return self.emb(ids)
        ix = ids - self.index_base
        is_ix = ix >= 0
        tok = torch.where(is_ix, torch.zeros_like(ids), ids)
        return torch.where(is_ix.unsqueeze(-1), self.index(ix.clamp(min=0)), self.emb(tok))

    def _slot_roles(self, premise_role: Tensor | None, n: int) -> Tensor:
        """The term every slot token adds: `seg[1]` (today), or `seg[premise_role]` per slot."""
        if not self.n_roles:
            return self.seg.weight[1]
        assert premise_role is not None        # checked in `forward`, before any compute
        return self.seg(premise_role.reshape(n)).unsqueeze(1)

    def _target_role(self) -> Tensor:
        return self.seg.weight[ROLE_TARGET if self.n_roles else 0]

    def handle_embedding(self, slot_handle: Tensor, slot: Tensor) -> Tensor:
        """`IDX[slot_handle[b, slot[b, t]]]`, `(B, T, d)` — what a POINTER read as an input adds.

        A pointer names slot `j`; the slot's own handle names the same constant inside every view
        that mentions it. Adding the handle's row is what lets a proof pointer and an index token
        for the same constant meet in one vector space. A gather, so slot-permutation-safe; the
        clamp only serves positions the caller multiplies by zero (a padded slot's −1).
        """
        h = slot_handle.gather(1, slot)
        e = self.index(h.clamp(min=0))
        if self.core_shown:
            # A slot showing a CORE constant has no handle (−1): it opens with its core token. A
            # pointer to it reads no index row — its core token's anchor carries the content.
            e = e * (h >= 0).unsqueeze(-1).to(e.dtype)
        return e

    def slot_core_ids(self, premise: Tensor, premise_mask: Tensor) -> Tensor:
        """`(B, K)`: the core id a REAL slot opens with, −1 for every other slot (`core_shown`)."""
        head = premise[:, :, 0]
        is_core = premise_mask & (head >= self.vocab_tok) & (head < self.v_out)
        return torch.where(is_core, head, torch.full_like(head, -1))

    def _anchor_core(self, x: Tensor, ids: Tensor, slot_core: Tensor, vec: Tensor,
                     live: Tensor | None = None) -> Tensor:
        """`x + vec[b, j]` at every (live) CORE-token position whose constant slot `j` shows, `x`
        elsewhere — bit for bit, through `torch.where`. The one-hot match is against `slot_core`
        (−1 where no core constant is shown), so a core token with no slot keeps its row alone, and
        a non-core position compares as −2, which no slot carries. Same `bmm` as `_anchor`."""
        is_core = (ids >= self.vocab_tok) & (ids < self.v_out)
        if live is not None:
            is_core = is_core & live
        q = torch.where(is_core, ids, torch.full_like(ids, -2))
        match = q.unsqueeze(-1) == slot_core.unsqueeze(1)
        hit = match.any(-1)
        a = torch.bmm(match.to(vec.dtype), vec)
        return torch.where(hit.unsqueeze(-1), x + a, x)

    def _core_match(self, ids: Tensor, slot_core: Tensor) -> Tensor:
        """`(B, L, K)` bool: position `p` holds the CORE id slot `j` opens with (`core_shown`).
        `_anchor_core`'s one-hot, restated without the liveness mask (`mention_adjacency` applies
        it): a non-core position compares as −2 and a slot showing no core constant carries −1."""
        is_core = (ids >= self.vocab_tok) & (ids < self.v_out)
        q = torch.where(is_core, ids, torch.full_like(ids, -2))
        return q.unsqueeze(-1) == slot_core.unsqueeze(1)

    def _mention_graph(self, at_t: tuple[Tensor, Tensor, Tensor, Tensor],
                       at_p: tuple[Tensor, Tensor, Tensor, Tensor], target: Tensor,
                       target_mask: Tensor, flat_premise: Tensor, mem_tok_mask: Tensor,
                       premise: Tensor, premise_mask: Tensor) -> tuple[Tensor, Tensor]:
        """V-C3a's graph `(A, T)` (`scmd.model.slot_graph.mention_adjacency`) from the SAME index
        match late anchoring routes vectors by (`_index_positions`' third output), with the core
        match OR'd in under `core_shown`: an edge `i -> j` is exactly a position of slot `i` that
        anchoring would hand slot `j`'s vector."""
        match_p, match_t = at_p[2], at_t[2]
        if self.core_shown:
            slot_core = self.slot_core_ids(premise, premise_mask)
            match_p = match_p | self._core_match(flat_premise, slot_core)
            match_t = match_t | self._core_match(target, slot_core)
        return mention_adjacency(match_p, mem_tok_mask, premise_mask, match_t, target_mask)

    def _index_positions(self, ids: Tensor, shown: Tensor) -> tuple[Tensor, Tensor, Tensor,
                                                                     Tensor]:
        """For `(B, L)` ids against the REAL slots' handles `shown` `(B, K)` (−1 where padded):
        `(ix, is_ref, match, anchored)` — the handle offset, "is an index token" (not `<c>`), the
        `(B, L, K)` one-hot "slot j shows this constant", and its row-wise `any`. Comparisons only:
        a non-index position compares as −2, which no handle and no padded slot (−1) can equal."""
        ix = ids - self.index_base
        is_ref = (ix >= 0) & (ix < self.index_pool)
        h = torch.where(is_ref, ix, torch.full_like(ix, -2))
        match = h.unsqueeze(-1) == shown.unsqueeze(1)
        return ix, is_ref, match, match.any(-1)

    def _anchor(self, x: Tensor, pos: tuple[Tensor, Tensor, Tensor, Tensor], vec: Tensor,
                live: Tensor | None = None) -> Tensor:
        """`x + A[b, h]` at every (live) index-token position of `x` `(B, L, d)`, `x` elsewhere.

        `A` is `vec[b, j]` — `ptr_in(pooled[b, j])` — for the slot `j` showing the constant, read
        as `match @ vec`, which is exactly that row because `match` is one-hot; and `U` where no
        slot does. `torch.where`, not a multiply-add, so a position that is not an index token
        keeps `x` bit for bit."""
        _, is_ref, match, anchored = pos
        if live is not None:
            is_ref = is_ref & live
        a = torch.bmm(match.to(vec.dtype), vec)
        a = torch.where(anchored.unsqueeze(-1), a, self.unanchored)
        return torch.where(is_ref.unsqueeze(-1), x + a, x)

    def _index_counts(self, streams: list[tuple[tuple[Tensor, Tensor, Tensor, Tensor], Tensor]]
                      ) -> tuple[Tensor, Tensor]:
        """`(n_unanchored, n_overflow)`, both `(B,)`, over `(positions, live)` streams.

        Distinct unanchored handles without a scatter or a data-dependent shape: every live
        unanchored position keeps its handle and every other position becomes `H` (which no handle
        is); a sort brings equal handles together, and a handle is counted at its first position.
        """
        hh = self.index_pool
        ix = torch.cat([p[0] for p, _ in streams], dim=1)
        live = torch.cat([lv for _, lv in streams], dim=1)
        unanchored = torch.cat([p[1] & ~p[3] for p, _ in streams], dim=1) & live
        s = torch.sort(torch.where(unanchored, ix, torch.full_like(ix, hh)), dim=1).values
        first = torch.cat([torch.ones_like(s[:, :1], dtype=torch.bool), s[:, 1:] != s[:, :-1]],
                          dim=1)
        return (first & (s < hh)).sum(dim=1), ((ix == hh) & live).sum(dim=1)

    def _packed_slot_pass(self, xp: Tensor, mask: Tensor, lens: Tensor) -> Tensor:
        """`slot_pack`'s encoder pass: `(B·K, Lp, d)` in, the same shape out, but each slot is run
        only over its first `w` positions, `w` the power of two (16 … Lp) that holds its length.

        A slot's real tokens are a prefix and attend only to real keys (`key_padding_mask`), so
        cutting its padding changes no real position's value beyond float reordering — what
        `test_model_v5e_geometry.py` checks against the padded pass. Padded slots (length 0) are
        never computed and come out exactly zero; their positions are masked everywhere downstream.
        The grouping is data-dependent (one sync per width), which is the price of computing ~15%
        of a `K x 256` canvas instead of all of it.
        """
        out = torch.zeros_like(xp)
        lp = xp.shape[1]
        widths, w = [], 16
        while True:
            widths.append(min(w, lp))
            if w >= lp:
                break
            w *= 2
        lo = 0
        for w in widths:
            sel = ((lens > lo) & (lens <= w)).nonzero(as_tuple=True)[0]
            lo = w
            if sel.numel() == 0:
                continue
            # cut to the width BEFORE selecting: `index_select(…)[:, :w]` copies every selected slot
            # at the full `Lp` and keeps that copy alive under the slice (the first layer saves its
            # input) — on an A6 micro-batch the 16-wide group alone pinned ~1.2 GB this way. The same
            # rows, the same values; `sel` is unique, so the backward is the same exact scatter.
            x = xp[:, :w].index_select(0, sel)
            m = mask[:, :w].index_select(0, sel)
            for layer in self.layers:
                x = layer(x, key_padding_mask=m)
            x = self.final_norm(x)
            out = out.index_put((sel,), torch.nn.functional.pad(x, (0, 0, 0, lp - w)))
        return out

    @staticmethod
    def _compact_memory(xm: Tensor, mask: Tensor, *, multiple: int = 128) -> tuple[Tensor, Tensor]:
        """`slot_pack`'s memory: keep each example's REAL slot tokens, in order, padded to the
        batch's longest (rounded up to `multiple`, a FlexAttention block, so a handful of lengths
        recur). Real tokens keep their relative order; nothing reads a memory position by index
        except the target prefix, which is not touched."""
        b, n, d = xm.shape
        m = int(mask.sum(dim=1).max().item()) if n else 0
        m = max(multiple, -(-m // multiple) * multiple)
        if m >= n:
            return xm, mask
        order = torch.argsort((~mask).to(torch.int8), dim=1, stable=True)[:, :m]
        # an `index_select` over the flattened rows rather than `torch.gather`: the same copy, but
        # `gather` saves its whole INPUT for the backward — the `(B, K·Lp, d)` fp32 memory, 1.45 GB
        # of an A6 median micro-batch — where `index_select` saves the index and a size. `order` is
        # a permutation's prefix (unique), so the backward is the same exact scatter.
        flat = (order + (torch.arange(b, device=xm.device) * n).unsqueeze(1)).reshape(-1)
        xm = xm.reshape(b * n, d).index_select(0, flat).view(b, m, d)
        return xm, torch.gather(mask, 1, order)

    def forward(self, target: Tensor, target_mask: Tensor, premise: Tensor,
                premise_len: Tensor, premise_mask: Tensor,
                target_ptr_embed: Callable[[Tensor, Tensor], Tensor] | None = None, *,
                slot_handle: Tensor | None = None,
                premise_role: Tensor | None = None,
                slot_in: Callable[[Tensor], Tensor] | None = None,
                premise_own_len: Tensor | None = None,
                slot_refine: Callable[[Tensor, Tensor, Tensor, Tensor], Tensor] | None = None
                ) -> Encoded:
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

        CORPUS V5E. `slot_handle` (`(B, K)` int64, each slot's own handle, −1 for padding) is
        required exactly when the encoder has index tokens, and `premise_role` (`(B, K)` int64,
        `ROLE_PAD` for padding) exactly when it has a role table. Both refusals run both ways and
        are on PRESENCE and SHAPE only — Python-level facts, never a value read off the device. The
        value contract (a handle per real slot, distinct within an example, inside `[0, H)`; a
        role inside `[ROLE_FIRST_KIND, n_roles)`) is the collate's to check on the CPU, as the
        target-pointer range already is. With index tokens a target pointer also adds its slot's
        handle row, exactly as a proof pointer does in the decoder. `slot_in` is the pointer head's
        `ptr_in` projection, which late anchoring builds the handle table with (the class
        docstring); the encoder owns no copy of it, so there is one projection for "this slot, read
        as an input" whichever stream reads it.
        """
        b, k, lp = premise.shape
        if premise_len.shape != (b, k) or premise_mask.shape != (b, k):
            raise ValueError(
                f"premise is {tuple(premise.shape)} but premise_len is "
                f"{tuple(premise_len.shape)} and premise_mask is {tuple(premise_mask.shape)}"
            )
        if target_mask.shape != target.shape:
            raise ValueError(f"target {tuple(target.shape)} vs mask {tuple(target_mask.shape)}")
        if lp != self.lp and not (self.slot_pack and lp <= self.lp):
            # A packed encoder reads slots of ANY width up to Lp: a length-bucketed batch trims its
            # premise axis to its own longest slot, and only real tokens are computed either way.
            raise ValueError(f"premise slot width {lp} != Lp {self.lp}")
        if self.pool_own and premise_own_len is None:
            raise ValueError("pool_own pools each slot's OWN statement and needs premise_own_len; "
                             "a batch without it would pool the companions in and report the arm")
        if not self.pool_own and premise_own_len is not None:
            raise ValueError("premise_own_len given to an encoder without pool_own: a model that "
                             "silently ignores the channel is a mislabeled arm")
        for name, given, needed in (("slot_handle", slot_handle, bool(self.index_pool)),
                                    ("premise_role", premise_role, bool(self.n_roles))):
            if needed and given is None:
                raise ValueError(
                    f"this encoder reads {name} (index_pool={self.index_pool}, "
                    f"n_roles={self.n_roles}) and none was given: a v5e model without its handles "
                    "or roles trains and is not the pre-registered arm (GAP-M3-001's rule: nothing "
                    "here takes a default)")
            if not needed and given is not None:
                raise ValueError(
                    f"this encoder has no use for {name} (index_pool={self.index_pool}, "
                    f"n_roles={self.n_roles}) and was given one — the batch was collated for a v5e "
                    "arm, and a model that silently ignores the channel is a mislabeled arm")
            if given is not None and tuple(given.shape) != (b, k):
                raise ValueError(f"{name} is {tuple(given.shape)} but the batch has {(b, k)} slots")
        if self.anchor == "late" and slot_in is None:
            raise ValueError("anchor='late' builds the handle table through the pointer head's "
                             "ptr_in, and no slot_in was given")
        if self.slot_graph != "none" and slot_refine is None:
            raise ValueError(f"this encoder was built with slot_graph={self.slot_graph!r} and no "
                             "slot_refine was given: a V-C3a model encoding without its block is the "
                             "A0 arm wearing V-C3a's name (GAP-M3-001's rule: nothing takes a default)")
        if self.slot_graph == "none" and slot_refine is not None:
            raise ValueError("slot_refine given to an encoder built with slot_graph='none': a model "
                             "that silently ignores the block is a mislabeled arm")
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
        if self.index_pool or self.n_roles:
            xp = (self._embed(premise.reshape(b * k, lp))
                  + self.pos_enc(pos_p) + self._slot_roles(premise_role, b * k))
        else:
            xp = (self.emb(premise.reshape(b * k, lp))
                  + self.pos_enc(pos_p) + self.seg.weight[1])

        flat_tok_mask = tok_mask.reshape(b * k, lp)
        if self.slot_pack:
            xp = self._packed_slot_pass(xp, flat_tok_mask, premise_len.reshape(b * k))
        else:
            for layer in self.layers:
                # The premise pass is a SEPARATE call on a tensor whose batch axis is `B·K`: nothing
                # in the layer can see across slots, so slot order cannot enter. That is §5.1, and
                # it is a property of this reshape rather than of any symmetrisation.
                xp = layer(xp, key_padding_mask=flat_tok_mask)
            xp = self.final_norm(xp)

        if sep_at is None and self.pool_own:
            # The pointer key reads the slot's OWN statement (its handle and own view); companions
            # still reach the decoder's memory below. `min` keeps the mask inside the real tokens.
            own = torch.minimum(premise_own_len, premise_len)
            own_mask = lengths_to_mask(own, lp) & premise_mask.unsqueeze(-1)
            pooled = masked_mean(xp, own_mask.reshape(b * k, lp), dim=1).view(b, k, self.d)
        elif sep_at is None:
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
            if self.index_pool:
                # Index ids sit above the pointer range; they are read by `_embed`, not as pointers.
                is_ptr = is_ptr & (target < self.index_base)
            tok = torch.where(is_ptr, torch.full_like(target, PREMISE_ID), target)
            slot = torch.where(is_ptr, target - vocab, torch.zeros_like(target))
            ptr = target_ptr_embed(pooled, slot)
            if self.index_pool:
                assert slot_handle is not None       # checked above, before any compute
                ptr = ptr + self.handle_embedding(slot_handle, slot)
            xt = self._embed(tok) + is_ptr.unsqueeze(-1).to(xp.dtype) * ptr
        else:
            xt = self._embed(target)
        xm = xp.view(b, k * lp, self.d)
        mem_tok_mask = flat_tok_mask.view(b, k * lp)
        n_unanchored = n_overflow = None
        slot_core = None
        slot_adj = None
        if self.index_pool:
            # Which index-token positions name a SHOWN constant. A padded slot's handle is masked
            # to −1 here whatever the batch wrote, so padding can never anchor anything.
            assert slot_handle is not None           # checked above, before any compute
            shown = torch.where(premise_mask, slot_handle, torch.full_like(slot_handle, -1))
            at_t = self._index_positions(target, shown)
            at_p = self._index_positions(premise.reshape(b, k * lp), shown)
            if self.anchor == "late":
                # The handle table, read through the slot pass's own pooled keys (never a
                # refiner's: that reads the target summary, and the target reads these anchors).
                assert slot_in is not None           # checked above, before any compute
                if self.slot_graph != "none":
                    # V-C3a: the mention-graph block, after pooling and before the handle table,
                    # so the anchors, the pointer key and the decoder's pointer / core inputs all
                    # read the refined keys. It reads ids and pooled vectors only — never the
                    # target's encoder states, which are computed from these anchors below.
                    assert slot_refine is not None   # checked above, before any compute
                    slot_adj, slot_tmen = self._mention_graph(
                        at_t, at_p, target, target_mask, premise.reshape(b, k * lp),
                        mem_tok_mask, premise, premise_mask)
                    pooled = slot_refine(pooled, premise_mask, slot_adj, slot_tmen)
                vec = slot_in(pooled)
                xt = self._anchor(xt, at_t, vec)
                xm = self._anchor(xm, at_p, vec, live=mem_tok_mask)
                if self.core_shown:
                    slot_core = self.slot_core_ids(premise, premise_mask)
                    xt = self._anchor_core(xt, target, slot_core, vec)
                    xm = self._anchor_core(xm, premise.reshape(b, k * lp), slot_core, vec,
                                           live=mem_tok_mask)
            n_unanchored, n_overflow = self._index_counts([(at_t, target_mask),
                                                           (at_p, mem_tok_mask)])
        xt = xt + self.pos_enc(pos) + self._target_role()
        for layer in self.layers:
            xt = layer(xt, key_padding_mask=target_mask)
        xt = self.final_norm(xt)
        if self.slot_pack:
            xm, mem_tok_mask = self._compact_memory(xm, mem_tok_mask)
        mem = torch.cat([xt, xm], dim=1)
        mem_mask = torch.cat([target_mask, mem_tok_mask], dim=1)
        return Encoded(mem=mem, mem_mask=mem_mask, pooled=pooled, slot_mask=premise_mask,
                       slot_handle=slot_handle, n_unanchored=n_unanchored,
                       n_overflow=n_overflow, slot_core=slot_core, slot_adj=slot_adj)
