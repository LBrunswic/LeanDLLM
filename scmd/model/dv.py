"""A6's dynamic vocabulary — the MODEL half (X-083 phase 2; rulings R5–R7, R13, R14).

Everything here is reached only through `ScmdConfig.dv = True`. With the switch off (every tier
registered before A6) no module of this file is built, no parameter is drawn and no op runs
(`tests/unit/test_model_dv_inert.py` pins that against a golden taken before the switch existed).

WHAT A D-ID IS TO THE MODEL (R6 = Q2 (b), the maintainer, 2026-10-20)
────────────────────────────────────────────────────────────────────
A D-id is a LABEL of the serialisation (`scmd.data.view.allocate`), never an input and never an
output. There is no per-id row and no `|D|`-sized table: `dynamic_size` (R7, provisionally 2,048)
is a data contract the collate checks (`k <= |D|`, D7), and it shapes no parameter.

INPUT. An entity occurrence reads

    pos + role + KIND[kind] + is_decl · DECL + anchor

where `KIND` (4 rows: term, hyp, constant, type — D1's attribute) and `DECL` (one vector) are the
only learned DV inputs, and `anchor` is WHERE the entity is declared (P-5):

  * a constant shown by an entry (an entry's head, R5: the 500 core constants too): the entry's
    pooled encoder vector, through the pointer head's `ptr_in` — exactly what a resolved pointer
    adds in every earlier tier (fix 4), and what `core_shown`/`anchor = "late"` add at a constant
    token after the slot pass;
  * an R13 STUB (a head-only entry): the mean encoder state over its MENTIONS in the shown entries
    and the target (P-5, "the constant applied to x₀ in slot 3 and to h₁ in slot 7"), since a stub
    has no statement to pool;
  * a local: its binder's state — the encoder's final state at the binder for a statement binder
    read by the decoder; for a binder in the SAME stream (an entry body, the target, the proof) the
    binder position's layer-0 state at input, plus (proof only) a mid-stack copy of its contextual
    state (`dv_bind_layer`, see `DvModule`);
  * a declaration not yet known (a constant use inside the slot pass, before any pooled vector
    exists; a decoder use whose binder is still masked, which R14 makes impossible in training and
    D6 forbids at sampling): the learned `UNKNOWN` vector.

Inside an encoder pass, where another entry's pooled vector does not exist yet, IDENTITY across
the occurrences of one entity comes from its first occurrence in the stream: every later occurrence
adds the layer-0 state of the first (for a local that is its binder, D3). That is the binder rule
applied to constants, positions only — permutation-safe, and no id number.

OUTPUT. At a proof position the model scores ONE joint softmax over

    [ static vocabulary V_out | the K entries | the Lt target positions | the Ly proof positions | allocate × 4 kinds ]

(`DvLayout`): a static token, a POINTER at a declaration (an entry's head, a target binder, an
earlier proof binder), or ALLOCATE (a new declaration of a kind — Q8's first option: its number is
derived after decoding by `allocate` itself). No count, no id number, is ever shown (Q10). The
target and proof blocks are pointers at POSITIONS, keyed by those positions' states; only binder
positions are admissible there. The entry block is the pointer head's bilinear score against the
pooled keys, so a permutation of the entries permutes that block and nothing else ([S9] restated
on "entries with their anchors", `doc/v6-dv-design-2026-10-20.md` §3).

THE BATCH (built by `scmd.train.dv.collate_dv` from a `scmd.data.view.dv_example.DvExample`)
───────────────────────────────────────────────────────────────────────────────────────────
Encoder side, `K` entries of width `Lp` and a target of width `Lt`:

  `premise` (B, K, Lp), `premise_len`, `premise_mask` (B, K) — the entries, each its head first
  `entry_stub` (B, K) bool — R13's head-only entries
  `p_kind` (B, K, Lp) int64 — 0 a syntax token, 1..4 the entity kind (`dv_example.KIND_CODE`)
  `p_decl` (B, K, Lp) bool — the occurrence declares its entity (a head, a binder)
  `p_entry` (B, K, Lp) int64 — for a CONSTANT occurrence, the entry declaring it (−1 otherwise)
  `p_first` (B, K, Lp) int64 — for any entity occurrence, the position (in its own entry) of the
             entity's first occurrence there; a local's is its binder (−1 for a syntax token)
  `target`, `target_mask`, `t_kind`, `t_decl`, `t_entry`, `t_first` — the same for the target

Decoder side: `proof` (B, Ly) — the gold proof in the JOINT column space of `DvLayout` (a static
token id, or a pointer column, or an allocate column) — `couple_of` (B, Ly) (R14: for a proof use
of a PROOF declaration, the declaration's proof position; −1 elsewhere), and optionally `spans`.

Static token ids at entity positions are ignored (the collate writes `<pad>`): an entity's input is
its anchor, never a row.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final, Mapping

import torch
from torch import Tensor, nn

from scmd.common.schemas import MASK_ID, PAD_ID
from scmd.model.layers import lengths_to_mask, masked_mean

#: `scmd.data.view.dv_example.KIND_CODE`: plain 0, then the four entity kinds (D1). Literals, not an
#: import: M3 does not import M2 (the role table's rule in `encoder.py`).
KIND_PLAIN: Final[int] = 0
DV_KINDS: Final[tuple[str, ...]] = ("term", "hyp", "constant", "type")
N_DV_KINDS: Final[int] = len(DV_KINDS)
#: kind codes of a LOCAL (a binder's entity); a target pointer may only name one of these.
LOCAL_KIND_CODES: Final[tuple[int, ...]] = (1, 2)
#: The encoder-side batch keys a DV model reads, beyond the five every model reads.
ENC_KEYS: Final[tuple[str, ...]] = ("entry_stub", "t_kind", "t_decl", "t_entry", "t_first",
                                    "p_kind", "p_decl", "p_entry", "p_first")
NEG_INF: Final[float] = float("-inf")


class DvError(ValueError):
    """A DV batch that does not meet the contract above."""


@dataclass(frozen=True)
class DvLayout:
    """One batch's joint output columns: `[V_out | K | Lt | Ly | 4]` (module docstring).

    Per batch, because `K`, `Lt` and `Ly` are the batch's tensor widths: the collate writes the gold
    proof in these columns and `Scmd.dv_layout` rebuilds the same object from the batch's shapes.
    """

    v_out: int
    k: int
    lt: int
    ly: int

    @property
    def entry_base(self) -> int:
        return self.v_out

    @property
    def target_base(self) -> int:
        return self.v_out + self.k

    @property
    def proof_base(self) -> int:
        return self.target_base + self.lt

    @property
    def alloc_base(self) -> int:
        return self.proof_base + self.ly

    @property
    def n_out(self) -> int:
        return self.alloc_base + N_DV_KINDS

    def alloc(self, kind_code: int) -> int:
        """The ALLOCATE column of an entity kind (1..4)."""
        if not 1 <= int(kind_code) <= N_DV_KINDS:
            raise DvError(f"kind code {kind_code}: an allocation is one of {DV_KINDS}")
        return self.alloc_base + int(kind_code) - 1

    def classes(self, y: Tensor) -> dict[str, Tensor]:
        """Masks of `y` (joint columns) by block: `static`, `entry`, `target`, `proof`, `alloc`.
        `<mask>` is static here; callers that need it separate it."""
        return {"static": y < self.v_out,
                "entry": (y >= self.entry_base) & (y < self.target_base),
                "target": (y >= self.target_base) & (y < self.proof_base),
                "proof": (y >= self.proof_base) & (y < self.alloc_base),
                "alloc": (y >= self.alloc_base) & (y < self.n_out)}

    def is_pointer(self, y: Tensor) -> Tensor:
        """A pointer at a declaration (entry, target binder or proof binder) — not an allocation."""
        return (y >= self.entry_base) & (y < self.alloc_base)


@dataclass(frozen=True)
class DvEncoded:
    """`Encoded` plus what the DV decoder reads: the target's final states (the anchors and keys of
    statement binders), which target positions are binders, and each entry's head kind and each
    target position's kind (a pointer read back as an input takes its declaration's kind)."""

    enc: Any
    target_states: Tensor       # (B, Lt, d)
    target_binder: Tensor       # (B, Lt) bool
    entry_kind: Tensor          # (B, K) int64, 0 for a padded entry
    target_kind: Tensor         # (B, Lt) int64

    @property
    def pooled(self) -> Tensor:
        return self.enc.pooled

    @property
    def slot_mask(self) -> Tensor:
        return self.enc.slot_mask


class DvModule(nn.Module):
    """The DV parameters, and nothing with a `|D|`, `K` or id axis (R6).

    * `kind` (4 x d), `decl` (d) — R6's kind embedding and is-declaration flag;
    * `unknown` (d) — the anchor of a declaration not yet known;
    * `alloc` (d -> 4, with bias) — the four ALLOCATE logits;
    * `proof_k` (d x d) — the key projection of a proof binder's final decoder state (the entry and
      target blocks reuse the pointer head's `ptr_k`, whose input is the encoder's final-normed
      space; decoder states live in another space, so they get their own projection);
    * `bind` (d x d, ZERO at init; only when `dv_bind_layer > 0`) — the mid-stack binder copy.

    THE BINDER-ANCHOR LAYER (`ScmdConfig.dv_bind_layer`, design note §10's open question). A proof
    local is used AFTER its binder, and what it should read is what the binder BOUND — the
    hypothesis `intro h` introduced, which the binder position only knows once it has attended to its
    tactic and, through cross-attention, to the goal. That exists only partway up the stack. So:
      (1) at the INPUT a use reads the binder's layer-0 state (`pos[q] + KIND + DECL`): identity —
          two uses of one binder share it, two binders differ — available before any layer runs;
      (2) at the input of decoder layer `L* = dv_bind_layer` every use with a visible binder adds
          `bind(x_{L*}[binder])`, the binder's state after `L*` layers: content.
    `L* = n_dec // 2` in every registered DV tier: the binder has had half the stack to form a
    contextual state and the use has the other half to act on it. The two ends are each worse in a
    stated way: `L* = 0` is identity only (the input copy already gives that), and the last layer
    leaves no layer for the use to exploit what it copied. Copying at EVERY layer would cost `n_dec`
    gathers and `n_dec · d²` parameters for a mechanism whose value is unmeasured. `bind` starts at
    zero, so at init the model is the identity-only one and training decides how much to copy.
    This is NEW DESIGN, not a port: the layer is a pre-registrable knob, not a measured optimum.
    """

    def __init__(self, d: int, *, bind: bool) -> None:
        super().__init__()
        self.kind = nn.Embedding(N_DV_KINDS, d)
        self.decl = nn.Parameter(torch.zeros(d))
        self.unknown = nn.Parameter(torch.zeros(d))
        self.alloc = nn.Linear(d, N_DV_KINDS)
        self.proof_k = nn.Linear(d, d, bias=False)
        self.bind = nn.Linear(d, d, bias=False) if bind else None

    @staticmethod
    def expected_params(d: int, *, bind: bool) -> int:
        return N_DV_KINDS * d + 2 * d + (d * N_DV_KINDS + N_DV_KINDS) + d * d + (d * d if bind else 0)

    def init_(self, gen: torch.Generator, std: float) -> None:
        """N(0, std) on every DV tensor from `gen` in sorted-name order, `bind` and the allocate bias
        at zero. Called once, after the shared init (`Scmd._build_dv`)."""
        with torch.no_grad():
            for name, p in sorted(self.named_parameters(), key=lambda kv: kv[0]):
                if name.startswith("bind.") or name == "alloc.bias":
                    p.zero_()
                else:
                    p.normal_(0.0, std, generator=gen)

    def entity_input(self, kind: Tensor, decl: Tensor, dtype: torch.dtype) -> Tensor:
        """`KIND[kind] + is_decl · DECL` at every position, `(…, d)`; meaningful only where
        `kind > 0` (the caller selects)."""
        return self.kind((kind - 1).clamp(min=0)) + decl.unsqueeze(-1).to(dtype) * self.decl


def check_enc_batch(batch: Mapping[str, Any]) -> None:
    """Presence and shape of the DV encoder keys — Python-level facts, never a device read."""
    missing = [k for k in ("target", "target_mask", "premise", "premise_len", "premise_mask",
                           *ENC_KEYS) if k not in batch]
    if missing:
        raise DvError(f"a DV batch needs {missing}: an A6 model without its entity channels trains "
                      "and is not the arm (GAP-M3-001's rule: nothing here takes a default)")
    b, k, lp = batch["premise"].shape
    lt = batch["target"].shape[1]
    for name in ("entry_stub", "premise_len", "premise_mask"):
        if tuple(batch[name].shape) != (b, k):
            raise DvError(f"{name} is {tuple(batch[name].shape)}, the batch has {(b, k)} entries")
    for name in ("p_kind", "p_decl", "p_entry", "p_first"):
        if tuple(batch[name].shape) != (b, k, lp):
            raise DvError(f"{name} is {tuple(batch[name].shape)}, premise is {(b, k, lp)}")
    for name in ("t_kind", "t_decl", "t_entry", "t_first", "target_mask"):
        if tuple(batch[name].shape) != (b, lt):
            raise DvError(f"{name} is {tuple(batch[name].shape)}, target is {(b, lt)}")


def _gather_rows(x: Tensor, idx: Tensor) -> Tensor:
    """`x[b, idx[b, …]]` for `x` (B, N, d) and `idx` (B, …) long (clamped by the caller).

    AN `index_select` OVER THE FLATTENED ROWS, NOT A `torch.gather` (2026-11-10). The forward is the
    same copy of the same rows, byte for byte; what differs is what autograd keeps. `gather`'s
    backward is defined on its INPUT (`gather_backward(grad, self, …)` saves `self`), and in
    `_stream_input` that input is the whole slot-pass grid `(B·K, W, d)` in fp32 — 1.45 GB of an A6
    median micro-batch held to the backward for a copy (`/data/scmd/scratch/v6/science/a6-vram`).
    `index_select` saves the index and the input's SIZE. The gradient is the same sum over the same
    duplicate rows (`index_add_` for `scatter_add_`), in a summation order that may differ — which on
    CUDA it already did run to run, both being atomic adds (`test_model_dv_memory.py`)."""
    b, n, d = x.shape
    flat = idx.reshape(b, -1)
    off = (torch.arange(b, device=x.device) * n).unsqueeze(1)
    out = x.reshape(b * n, d).index_select(0, (flat + off).reshape(-1))
    return out.view(*idx.shape, d)


def _stream_input(base: Tensor, kind: Tensor, decl: Tensor, entry: Tensor, first: Tensor,
                  content: Tensor | None) -> Tensor:
    """One encoder stream's DV input, `(N, L, d)`: `base` (static row or KIND + DECL, plus position
    and role), plus — at a non-first occurrence — the layer-0 state of the entity's first occurrence
    in the stream (identity), plus `content` at every constant USE (`entry >= 0`, not a head)."""
    n, l = kind.shape
    at = torch.arange(l, device=kind.device).expand(n, l)
    ent = kind > 0
    later = ent & (first >= 0) & (first != at)
    ident = _gather_rows(base, first.clamp(min=0))
    x = torch.where(later.unsqueeze(-1), base + ident, base)
    if content is not None:
        use = ent & (entry >= 0) & ~decl
        x = torch.where(use.unsqueeze(-1), x + content, x)
    return x


class _SlotTokens:
    """A packed tier's slot pass (`ScmdConfig.slot_pack`, every A6 tier) over the entries' REAL
    tokens, in `(row, position)` order — and never over the `(B·K, Lp, d)` grid.

    WHY (2026-11-10, measured on node1's CPU, `/data/scmd/scratch/v6/science/a6-vram`). A6's
    entries are many and short: 349 per example at the median and 632 at p99 against A0's cap of
    128, with A0's TOKEN count (p99 12,775 vs 12,454 per example). The grid this pass used to build
    is `B · K · Lp · d` fp32 whatever the tokens are — 1.45 GB per tensor on a median 8-row
    micro-batch, 3.31 GB on the worst seen — and the pass held several at once (the static
    embedding, the stream input, the packed pass's input and output, the late-anchored memory), so
    the encoder's activation peak was 2.0x A0's on a median micro-batch and 3.25x on the worst, and
    the in-loop eval's 32-row chunk (~10.9 GB per grid tensor) could not fit any card. Here every
    tensor is `(N_real, d)` or a width group's own `(n, w, d)` — ~16x smaller on the median batch.

    WHAT IS THE SAME AND WHAT IS NOT. Every REAL token's input is the grid path's value, computed by
    the same operations on the same operands in the same order (static row or KIND + DECL, then
    `+ pos + role`, then identity and UNKNOWN — `_stream_input` read per token), and each width
    group runs the same layers on the same rows with the same key mask. What differs is what sits
    in the positions no real token reads: a slot's padding inside its width group, and the
    compacted memory's tail, are ZERO here where the grid path left whatever its grid held there.
    Both are masked as keys everywhere (`key_padding_mask`, the cross-attention's `mem_mask`), so
    they meet a real position only as `0 · v`. The mean pool and the stub sums reduce the same
    values over a different length (a width group, not `Lp`), so they agree to float reordering,
    not bit for bit; `tests/unit/test_model_dv_memory.py` holds the two paths to each other, values
    and gradients, and holds this one to its size.
    """

    def __init__(self, *, y: Tensor, pooled: Tensor, r_idx: Tensor, j_idx: Tensor, pk: Tensor,
                 pd: Tensor, pe: Tensor, b: int, k: int, lp: int) -> None:
        self.y, self.pooled, self.r_idx, self.j_idx = y, pooled, r_idx, j_idx
        self.pk, self.pd, self.pe = pk, pd, pe
        self.b, self.k, self.lp = b, k, lp
        self.b_t = torch.div(r_idx, k, rounding_mode="floor")

    @classmethod
    def run(cls, se: Any, dvm: Any, p_ids: Tensor, pk: Tensor, pd: Tensor, pe: Tensor, pf: Tensor,
            flat_mask: Tensor, lens: Tensor, roles: Tensor, pos_p: Tensor, *, b: int,
            k: int) -> "_SlotTokens":
        n_rows, lp = flat_mask.shape
        d = se.d
        r_idx, j_idx = flat_mask.nonzero(as_tuple=True)          # row-major: (row, position)
        fp = r_idx * lp + j_idx
        pk_t, pd_t = pk.reshape(-1).index_select(0, fp), pd.reshape(-1).index_select(0, fp)
        pe_t, pf_t = pe.reshape(-1).index_select(0, fp), pf.reshape(-1).index_select(0, fp)
        ids_t = p_ids.reshape(-1).index_select(0, fp)
        ent_t = pk_t > 0
        static_t = se.emb(torch.where(ent_t, torch.full_like(ids_t, PAD_ID), ids_t))
        x_t = torch.where(ent_t.unsqueeze(-1), dvm.entity_input(pk_t, pd_t, static_t.dtype), static_t)
        role_t = roles if roles.dim() == 1 else roles.reshape(n_rows, d).index_select(0, r_idx)
        x_t = x_t + pos_p.index_select(0, j_idx) + role_t
        # `_stream_input`, per token: identity from the entity's first occurrence in the same entry
        n = int(r_idx.shape[0])
        tok_of = torch.full((n_rows * lp,), -1, dtype=torch.long, device=fp.device)
        tok_of[fp] = torch.arange(n, device=fp.device)
        later = ent_t & (pf_t >= 0) & (pf_t != j_idx)
        src = tok_of.index_select(0, r_idx * lp + pf_t.clamp(min=0)).clamp(min=0)
        x_t = torch.where(later.unsqueeze(-1), x_t + x_t.index_select(0, src), x_t)
        use = ent_t & (pe_t >= 0) & ~pd_t
        x_t = torch.where(use.unsqueeze(-1), x_t + dvm.unknown.to(x_t.dtype), x_t)
        # `SetEncoder._packed_slot_pass`'s width groups, each filled from its rows' tokens
        y = torch.zeros(n, d, dtype=x_t.dtype, device=x_t.device)
        pooled = torch.zeros(n_rows, d, dtype=x_t.dtype, device=x_t.device)
        len_t = lens.index_select(0, r_idx)
        rank = torch.full((n_rows,), -1, dtype=torch.long, device=fp.device)
        widths, w = [], 16
        while True:
            widths.append(min(w, lp))
            if w >= lp:
                break
            w *= 2
        lo = 0
        for w in widths:
            sel = ((lens > lo) & (lens <= w)).nonzero(as_tuple=True)[0]
            lo_w, lo = lo, w
            if sel.numel() == 0:
                continue
            rank[sel] = torch.arange(sel.numel(), device=fp.device)
            tsel = ((len_t > lo_w) & (len_t <= w)).nonzero(as_tuple=True)[0]
            slot = rank.index_select(0, r_idx.index_select(0, tsel)) * w + j_idx.index_select(0, tsel)
            xg = torch.zeros(sel.numel() * w, d, dtype=x_t.dtype, device=x_t.device).index_copy(
                0, slot, x_t.index_select(0, tsel)).view(sel.numel(), w, d)
            m = lengths_to_mask(lens.index_select(0, sel), w)
            for layer in se.layers:
                xg = layer(xg, key_padding_mask=m)
            xg = se.final_norm(xg)
            pooled = pooled.index_copy(0, sel, masked_mean(xg, m, dim=1))
            y = y.index_copy(0, tsel, xg.reshape(-1, d).index_select(0, slot))
        return cls(y=y, pooled=pooled, r_idx=r_idx, j_idx=j_idx, pk=pk_t, pd=pd_t, pe=pe_t,
                   b=b, k=k, lp=lp)

    def stub_sums(self, stub: Tensor) -> tuple[Tensor, Tensor]:
        """P-5's mention sums over the slot pass, `(B, K, d)` and `(B, K)`: each real USE of a stub
        entry (a constant token that is not its declaration) adds its state to that entry's row."""
        e_t = self.pe.clamp(min=0)
        row = self.b_t * self.k + e_t
        ment = (self.pk > 0) & ~self.pd & (self.pe >= 0) & stub.reshape(-1).index_select(0, row)
        keep = ment.nonzero(as_tuple=True)[0]
        d = self.y.shape[-1]
        s_sum = torch.zeros(self.b * self.k, d, dtype=self.y.dtype, device=self.y.device).index_add(
            0, row.index_select(0, keep), self.y.index_select(0, keep))
        s_cnt = torch.zeros(self.b * self.k, dtype=self.y.dtype, device=self.y.device).index_add(
            0, row.index_select(0, keep), torch.ones(keep.numel(), dtype=self.y.dtype, device=self.y.device))
        return s_sum.view(self.b, self.k, d), s_cnt.view(self.b, self.k)

    def memory(self, vec: Tensor, *, multiple: int = 128) -> tuple[Tensor, Tensor]:
        """The late-anchored slot memory and its mask, as `SetEncoder._compact_memory` lays it out:
        each example's real tokens in order, padded to the batch's longest rounded up to `multiple`
        (or, when that is not shorter than `K · Lp`, the uncompacted `K · Lp` layout)."""
        b, k, lp = self.b, self.k, self.lp
        d = self.y.shape[-1]
        const = (self.pk > 0) & (self.pe >= 0)
        anchor = vec.reshape(b * k, d).index_select(0, self.b_t * k + self.pe.clamp(min=0))
        y = torch.where(const.unsqueeze(-1), self.y + anchor, self.y)
        n_full = k * lp
        count = torch.bincount(self.b_t, minlength=b)
        m = int(count.max().item()) if n_full and y.shape[0] else 0
        m = max(multiple, -(-m // multiple) * multiple)
        if m >= n_full:
            m, pos = n_full, (self.r_idx - self.b_t * k) * lp + self.j_idx
        else:
            first = torch.cumsum(count, 0) - count
            pos = torch.arange(y.shape[0], device=y.device) - first.index_select(0, self.b_t)
        xm = torch.zeros(b * m, d, dtype=y.dtype, device=y.device).index_copy(
            0, self.b_t * m + pos, y).view(b, m, d)
        mask = torch.zeros(b * m, dtype=torch.bool, device=y.device)
        mask[self.b_t * m + pos] = True
        return xm, mask.view(b, m)


def dv_encode(model: Any, batch: Mapping[str, Any]) -> DvEncoded:
    """The A6 encoder: one slot pass over the entries, the stub anchors (P-5), the target pass,
    the late anchors in the slot memory. Uses the model's own encoder stack, tables and `ptr_in`."""
    check_enc_batch(batch)
    se, dvm, slot_in = model.encoder, model.dv, model.ptr.ptr_in
    premise, plen, pmask = batch["premise"], batch["premise_len"], batch["premise_mask"]
    target, tmask = batch["target"], batch["target_mask"]
    stub = batch["entry_stub"].to(torch.bool) & pmask
    b, k, lp = premise.shape
    lt = target.shape[1]
    d = se.d
    if lp != se.lp and not (se.slot_pack and lp <= se.lp):
        raise DvError(f"entry width {lp} != Lp {se.lp}")
    if lt > se.pos_enc.num_embeddings:
        raise DvError(f"target is {lt} positions, pos_enc holds {se.pos_enc.num_embeddings}")
    if bool(((plen > 0) != pmask).any()):
        raise DvError("premise_mask disagrees with premise_len > 0: a real entry with no tokens "
                      "pools to the padding vector (fix 2)")
    role = batch.get("premise_role")
    if bool(se.n_roles) != (role is not None):
        raise DvError(f"premise_role {'missing' if role is None else 'given'} for an encoder with "
                      f"n_roles={se.n_roles}: a channel the model silently ignores (or lacks) is a "
                      "mislabeled arm")
    tok_mask = lengths_to_mask(plen, lp) & pmask.unsqueeze(-1)
    flat_mask = tok_mask.reshape(b * k, lp)
    pk, pd = batch["p_kind"].reshape(b * k, lp), batch["p_decl"].to(torch.bool).reshape(b * k, lp)
    pe, pf = batch["p_entry"].reshape(b * k, lp), batch["p_first"].reshape(b * k, lp)
    tk, td = batch["t_kind"], batch["t_decl"].to(torch.bool)
    te, tf = batch["t_entry"], batch["t_first"]

    # ── the slot pass: identity in-stream, UNKNOWN at every constant use (no pooled vector yet) ──
    p_ids = premise.reshape(b * k, lp)
    roles = se._slot_roles(role, b * k)
    pos_p = se.pos_enc(torch.arange(lp, device=premise.device))
    toks: _SlotTokens | None = None
    if se.slot_pack:
        # THE PACKED TIERS (every A6 tier) RUN THE SLOT PASS OVER REAL TOKENS ONLY — see
        # `_SlotTokens`: nothing of the `(B·K, Lp, d)` grid is ever built.
        toks = _SlotTokens.run(se, dvm, p_ids, pk, pd, pe, pf, flat_mask, plen.reshape(b * k),
                               roles, pos_p, b=b, k=k)
        pooled = toks.pooled.view(b, k, d)
        s_sum, s_cnt = toks.stub_sums(stub)
    else:
        p_ent = pk > 0
        static = se.emb(torch.where(p_ent, torch.full_like(p_ids, PAD_ID), p_ids))
        xb = torch.where(p_ent.unsqueeze(-1), dvm.entity_input(pk, pd, static.dtype), static)
        xb = xb + pos_p + roles
        xp = _stream_input(xb, pk, pd, pe, pf, dvm.unknown.to(xb.dtype))
        for layer in se.layers:
            xp = layer(xp, key_padding_mask=flat_mask)
        xp = se.final_norm(xp)
        pooled = masked_mean(xp, flat_mask, dim=1).view(b, k, d)
        xm = xp.view(b, k * lp, d)
        mem_tok_mask = flat_mask.view(b, k * lp)

        # ── P-5: a stub's anchor is the mean state over its mentions ─────────────────────────────
        pe_m = pe.view(b, k * lp)
        is_use_m = (pk.view(b, k * lp) > 0) & ~pd.view(b, k * lp) & (pe_m >= 0) & mem_tok_mask
        e_m = pe_m.clamp(min=0)
        ment_m = is_use_m & stub.gather(1, e_m)
        s_sum = torch.zeros(b, k, d, dtype=xm.dtype, device=xm.device).scatter_add(
            1, e_m.unsqueeze(-1).expand(b, k * lp, d), xm * ment_m.unsqueeze(-1).to(xm.dtype))
        s_cnt = torch.zeros(b, k, dtype=xm.dtype, device=xm.device).scatter_add(
            1, e_m, ment_m.to(xm.dtype))
    has_slot = stub & (s_cnt > 0)
    pooled_enc = torch.where(has_slot.unsqueeze(-1),
                             s_sum / s_cnt.clamp(min=1.0).unsqueeze(-1), pooled)
    # A stub with no mention in any entry (named only by the target) has no content yet: UNKNOWN.
    vec_enc = torch.where((stub & ~has_slot).unsqueeze(-1), dvm.unknown.to(pooled.dtype),
                          slot_in(pooled_enc))

    # ── the target pass: entry anchors are known now ─────────────────────────────────────────────
    t_ent = tk > 0
    tstatic = se._embed(torch.where(t_ent, torch.full_like(target, PAD_ID), target))
    tpos = se.pos_enc(torch.arange(lt, device=target.device))
    tb = torch.where(t_ent.unsqueeze(-1), dvm.entity_input(tk, td, tstatic.dtype), tstatic)
    tb = tb + tpos + se._target_role()
    t_content = _gather_rows(vec_enc, te.clamp(min=0))
    xt = _stream_input(tb, tk, td, te, tf, t_content)
    for layer in se.layers:
        xt = layer(xt, key_padding_mask=tmask)
    xt = se.final_norm(xt)

    # ── the final stub vectors (mentions in the entries AND the target), the late memory anchors ──
    t_use = t_ent & ~td & (te >= 0) & tmask
    e_t = te.clamp(min=0)
    ment_t = t_use & stub.gather(1, e_t)
    s_sum = s_sum.scatter_add(1, e_t.unsqueeze(-1).expand(b, lt, d),
                              xt * ment_t.unsqueeze(-1).to(xt.dtype))
    s_cnt = s_cnt.scatter_add(1, e_t, ment_t.to(xt.dtype))
    pooled_final = torch.where((stub & (s_cnt > 0)).unsqueeze(-1),
                               s_sum / s_cnt.clamp(min=1.0).unsqueeze(-1), pooled)
    vec = slot_in(pooled_final)
    if toks is not None:
        xm, mem_tok_mask = toks.memory(vec)
    else:
        const_m = (pk.view(b, k * lp) > 0) & (pe_m >= 0) & mem_tok_mask
        xm = torch.where(const_m.unsqueeze(-1), xm + _gather_rows(vec, e_m), xm)
    mem = torch.cat([xt, xm], dim=1)
    mem_mask = torch.cat([tmask, mem_tok_mask], dim=1)
    from scmd.model.encoder import Encoded
    enc = Encoded(mem=mem, mem_mask=mem_mask, pooled=pooled_final, slot_mask=pmask)
    binder = td & tmask & ((tk == LOCAL_KIND_CODES[0]) | (tk == LOCAL_KIND_CODES[1]))
    entry_kind = torch.where(pmask, batch["p_kind"][:, :, 0], torch.zeros_like(pmask, dtype=torch.long))
    return DvEncoded(enc=enc, target_states=xt, target_binder=binder, entry_kind=entry_kind,
                     target_kind=tk)


def proof_inputs(y: Tensor, layout: DvLayout, denc: DvEncoded) -> dict[str, Tensor]:
    """A canvas in joint columns -> what the decoder reads at each position.

    `live` (not `<mask>`), `tok` (the static id to embed: the id itself, or `<pad>` at an entity),
    `kind` / `decl` (0 / False off entities), `use` (a pointer), and the pointer's block and index.
    A proof pointer takes its binder's kind from the binder's own (allocate) column; a binder that is
    still masked gives kind 1 and no anchor (`binder_live` False) — the case R14 excludes in training
    and D6 at sampling, handled rather than assumed."""
    live = y != MASK_ID
    c = layout.classes(y)
    ent = live & ~c["static"]
    tok = torch.where(ent, torch.full_like(y, PAD_ID), y)
    k, lt, ly = layout.k, layout.lt, layout.ly
    j = (y - layout.entry_base).clamp(0, max(k - 1, 0))
    p = (y - layout.target_base).clamp(0, max(lt - 1, 0))
    q = (y - layout.proof_base).clamp(0, max(ly - 1, 0))
    alloc_kind = (y - layout.alloc_base + 1).clamp(1, N_DV_KINDS)
    is_alloc = live & c["alloc"]
    col_q = y.gather(1, q)
    binder_live = (col_q != MASK_ID) & layout.classes(col_q)["alloc"]
    kind_q = torch.where(binder_live, (col_q - layout.alloc_base + 1).clamp(1, N_DV_KINDS),
                         torch.ones_like(y))
    kind = torch.zeros_like(y)
    if k:
        kind = torch.where(live & c["entry"], denc.entry_kind.gather(1, j), kind)
    kind = torch.where(live & c["target"], denc.target_kind.gather(1, p), kind)
    kind = torch.where(live & c["proof"], kind_q, kind)
    kind = torch.where(is_alloc, alloc_kind, kind)
    return {"live": live, "tok": tok, "kind": kind, "decl": is_alloc,
            "in_e": live & c["entry"], "in_t": live & c["target"], "in_p": live & c["proof"],
            "j": j, "p": p, "q": q, "binder_live": binder_live}


def proof_candidates(y: Tensor, layout: DvLayout, *, resolved_only: bool) -> Tensor:
    """`(B, Ly, Ly)` bool: may position `t` point at proof position `q`?

    Always `q < t` (a local is used after its binder). In TRAINING (`resolved_only = False`) `q` is
    either a committed declaration or still masked: R14 masks a declaration with all its uses, so a
    masked use's gold binder is itself masked, and the pointer must be able to name it. At SAMPLING
    (`resolved_only = True`, D6) only a committed declaration — a use is unmasked after its binder."""
    b, ly = y.shape
    idx = torch.arange(ly, device=y.device)
    causal = idx.unsqueeze(0) < idx.unsqueeze(1)                     # [t, q]: q < t
    decl = (y != MASK_ID) & layout.classes(y)["alloc"]
    ok = decl if resolved_only else (decl | (y == MASK_ID))
    return causal.unsqueeze(0) & ok.unsqueeze(1)


@torch.compiler.disable
def _block_mask_eager(mem_mask: Tensor, q_len: int) -> Any:
    """The cross-attention `BlockMask` for a canvas of `q_len`, built EAGERLY even when called from a
    compiled decode: dynamo breaks the graph here instead of tracing the build. Traced, Inductor fused
    the mask's construction into the flex-attention kernel of the same graph, and that fused kernel
    touched illegal memory on the card (A6's second pre-flight, 2026-11-10; compile AND flex together,
    each alone clean). The mask itself is the same function of `mem_mask` either way."""
    from scmd.model.layers import cross_attention_block_mask

    return cross_attention_block_mask(mem_mask, q_len=int(q_len))


def dv_hidden(model: Any, denc: DvEncoded, y: Tensor) -> tuple[Tensor, DvLayout]:
    """The decoder's final-normed state `(B, Ly, d)` over a canvas in joint columns, and the batch's
    `DvLayout`: everything `dv_decode` computes before its output heads. Split out so R9's DV solve
    (`dv_r9_calibrate`) reads the same hidden state the logits are computed from."""
    cfg, se, dvm, ptr = model.cfg, model.encoder, model.dv, model.ptr
    b, ly = y.shape
    if ly > cfg.ly:
        raise DvError(f"proof block is {ly} positions but Ly is {cfg.ly}")
    enc = denc.enc
    k, lt = int(enc.pooled.shape[1]), int(denc.target_states.shape[1])
    layout = DvLayout(cfg.v_out, k, lt, ly)
    f = proof_inputs(y, layout, denc)
    static = se.emb(f["tok"])
    xb = torch.where((f["kind"] > 0).unsqueeze(-1),
                     dvm.entity_input(f["kind"], f["decl"], static.dtype), static)
    xb = xb + model.pos_dec(torch.arange(ly, device=y.device))
    x = xb
    if k:
        a_e = _gather_rows(ptr.ptr_in(enc.pooled), f["j"])
        x = torch.where(f["in_e"].unsqueeze(-1), x + a_e, x)
    a_t = _gather_rows(ptr.ptr_in(denc.target_states), f["p"])
    x = torch.where(f["in_t"].unsqueeze(-1), x + a_t, x)
    a_p = torch.where(f["binder_live"].unsqueeze(-1), _gather_rows(xb, f["q"]),
                      dvm.unknown.to(xb.dtype))
    x = torch.where(f["in_p"].unsqueeze(-1), x + a_p, x)
    bm = enc.mem_block_mask
    if bm is not None and int(bm.shape[-2]) != ly:
        # a canvas the encode did not build the mask for (R9's short calibration canvas; a sampler
        # called with its own `ly`): rebuilt OUTSIDE any compiled graph (`_block_mask_eager`)
        bm = _block_mask_eager(enc.mem_mask, ly)
    copy = f["in_p"] & f["binder_live"]
    for i, layer in enumerate(model.dec):
        if dvm.bind is not None and i == cfg.dv_bind_layer:
            x = torch.where(copy.unsqueeze(-1), x + dvm.bind(_gather_rows(x, f["q"])), x)
        x = layer(x, mem=enc.mem, mem_mask=enc.mem_mask, mem_block_mask=bm)
    return model.nf(x), layout


def dv_head_blocks(model: Any, denc: DvEncoded, y: Tensor, h: Tensor) -> dict[str, Tensor]:
    """The five output blocks of `dv_decode` from the decoder state `h`: `vocab` (`<mask>` at
    -inf), `entry`, `target` (non-binders at -inf), `proof` (the TRAINING candidate rule) and
    `alloc`. Their concatenation in that order is the joint `[V_out | K | Lt | Ly | 4]` row."""
    cfg, se, dvm, ptr = model.cfg, model.encoder, model.dv, model.ptr
    enc = denc.enc
    layout = DvLayout(cfg.v_out, int(enc.pooled.shape[1]), int(denc.target_states.shape[1]),
                      int(y.shape[1]))
    vocab = torch.nn.functional.linear(h, se.emb.weight)
    forbidden = torch.zeros(vocab.shape[-1], dtype=torch.bool, device=vocab.device)
    forbidden[MASK_ID] = True
    vocab = vocab.masked_fill(forbidden, NEG_INF)
    qh = ptr.ptr_q(h)
    scale = cfg.d ** -0.5
    ent = ptr.logits(h, enc.pooled, enc.slot_mask)
    tgt = torch.einsum("btd,bpd->btp", qh, ptr.ptr_k(denc.target_states)) * scale + ptr.balance
    tgt = tgt.masked_fill(~denc.target_binder.unsqueeze(1), NEG_INF)
    prf = torch.einsum("btd,bqd->btq", qh, dvm.proof_k(h)) * scale + ptr.balance
    prf = prf.masked_fill(~proof_candidates(y, layout, resolved_only=False), NEG_INF)
    alloc = dvm.alloc(h)
    return {"vocab": vocab, "entry": ent, "target": tgt, "proof": prf, "alloc": alloc}


def dv_decode(model: Any, denc: DvEncoded, y: Tensor) -> Tensor:
    """`DvEncoded` + `(B, Ly)` canvas in joint columns -> `(B, Ly, n_out)` logits (training rule for
    the proof block; `dv_sampling_mask` narrows it to D6's)."""
    h, _layout = dv_hidden(model, denc, y)
    blk = dv_head_blocks(model, denc, y, h)
    return torch.cat([blk["vocab"], blk["entry"], blk["target"], blk["proof"], blk["alloc"]], dim=-1)


def dv_sampling_mask(logits: Tensor, y: Tensor, layout: DvLayout) -> Tensor:
    """D6 at decode time: a pointer at a proof position is admissible only once that position is a
    COMMITTED declaration (the training rule also admits a masked one, `proof_candidates`). Entry and
    target pointers are always resolved; ALLOCATE is always admissible."""
    ok = proof_candidates(y, layout, resolved_only=True)
    blk = logits[..., layout.proof_base:layout.alloc_base].masked_fill(~ok, NEG_INF)
    return torch.cat([logits[..., :layout.proof_base], blk, logits[..., layout.alloc_base:]], -1)


def couple_of_from_proof(y0: Tensor, layout: DvLayout) -> Tensor:
    """R14's pairs from a gold proof in joint columns: `(B, Ly)`, the binder position of every proof
    use of a PROOF declaration, −1 elsewhere. The collate ships the same tensor as `couple_of`
    (from `DvExample.couple`); this derives it so a test can check the two agree."""
    is_p = (y0 >= layout.proof_base) & (y0 < layout.alloc_base)
    return torch.where(is_p, y0 - layout.proof_base, torch.full_like(y0, -1))


# ══ R9 restated over the declaration count (WP-E3; design note §10, "restate R9") ══════════════
def dv_exchangeable_mass(v_out: int, n_decl: Tensor | int) -> Tensor | float:
    """R9's exchangeable point under A6: `D / (V_out + D + 4)`, where `D` is the number of
    declarations a position can point at and `4` the ALLOCATE columns. The DV analogue of
    `heads.exchangeable_pointer_mass`'s `K / (V + K)`: if the `V_out + D + 4` logits were
    interchangeable, the pointer block would hold this much of the mass."""
    if isinstance(n_decl, Tensor):
        return n_decl.to(torch.float64) / (float(v_out) + n_decl.to(torch.float64) + N_DV_KINDS)
    return float(n_decl) / float(v_out + int(n_decl) + N_DV_KINDS)


def dv_calibration_batch(cfg: Any, gen: torch.Generator, *, b: int | None = None,
                         k: int | None = None) -> dict[str, Tensor]:
    """A seeded SYNTHETIC A6 batch for R9's construction-time solve, shaped as `collate_dv` ships one:
    `b` examples (`r9_cal_examples`) of `k` real entries (default `k_max`) at the shipped `Lp` and
    `Lt`, every entry opening with its head's declaration; a target with statement binders (half
    `hyp`, half `term`), one use of each and one constant use per entry; no proof (the canvas is
    the caller's, all `<mask>`). Statements are uniform static ids in `[N_SPECIAL, V_out)`, as the
    non-DV calibration's are. A run re-solves on REAL examples before training
    (`scmd.train.run.build_runner`): this batch is what a model built anywhere else (a test, a
    smoke, an eval load before its checkpoint is read) is calibrated against."""
    from scmd.common.schemas import N_SPECIAL

    b = int(b if b is not None else cfg.r9_cal_examples)
    k = int(k if k is not None else cfg.k_max)
    lp, lt = int(cfg.lp), int(cfg.lt)
    lo, hi = N_SPECIAL, int(cfg.v_out)

    def ids(*shape: int) -> Tensor:
        return torch.randint(lo, hi, shape, generator=gen, dtype=torch.long)

    lens = torch.randint(max(1, lp // 2), lp + 1, (b, k), generator=gen).to(torch.long)
    premise = ids(b, k, lp)
    premise[:, :, 0] = PAD_ID
    p_kind = torch.zeros(b, k, lp, dtype=torch.long)
    p_kind[:, :, 0] = 3
    p_decl = torch.zeros(b, k, lp, dtype=torch.bool)
    p_decl[:, :, 0] = True
    p_entry = torch.full((b, k, lp), -1, dtype=torch.long)
    p_entry[:, :, 0] = torch.arange(k).expand(b, k)
    p_first = torch.full((b, k, lp), -1, dtype=torch.long)
    p_first[:, :, 0] = 0
    target = ids(b, lt)
    t_kind = torch.zeros(b, lt, dtype=torch.long)
    t_decl = torch.zeros(b, lt, dtype=torch.bool)
    t_entry = torch.full((b, lt), -1, dtype=torch.long)
    t_first = torch.full((b, lt), -1, dtype=torch.long)
    n_bind = max(1, min(8, lt // 8))
    for j in range(n_bind):
        p_b, p_u = 2 * j + 1, 2 * n_bind + 2 * j + 1
        kd = 2 if j % 2 == 0 else 1
        t_kind[:, p_b], t_decl[:, p_b], t_first[:, p_b] = kd, True, p_b
        if p_u < lt:
            t_kind[:, p_u], t_first[:, p_u] = kd, p_b
    start = 4 * n_bind + 2
    for j in range(min(k, max(0, lt - start))):
        p = start + j
        t_kind[:, p], t_entry[:, p], t_first[:, p] = 3, j, p
    target = torch.where(t_kind > 0, torch.full_like(target, PAD_ID), target)
    return {"premise": premise, "premise_len": lens, "premise_mask": torch.ones(b, k, dtype=torch.bool),
            "entry_stub": torch.zeros(b, k, dtype=torch.bool), "p_kind": p_kind, "p_decl": p_decl,
            "p_entry": p_entry, "p_first": p_first, "target": target,
            "target_mask": torch.ones(b, lt, dtype=torch.bool), "t_kind": t_kind, "t_decl": t_decl,
            "t_entry": t_entry, "t_first": t_first}


def dv_r9_calibrate(model: Any, batch: Mapping[str, Any], *, ly: int,
                    source: str = "synthetic") -> dict[str, float]:
    """R9 RESTATED OVER THE DECLARATION COUNT (A6): solve `(ptr_q` scale, `balance)` so that at
    t = 1 — the canvas all `<mask>`, where every reverse trajectory starts — the POINTER BLOCK's
    mass is the exchangeable share `D / (V_out + D + 4)` and its argmax rate the same share
    (`r9_target_ratio`, `r9_target_argmax_ratio` times it, as the non-DV solve takes them).

    WHAT A DECLARATION IS HERE. At t = 1 under D6 (`dv_sampling_mask`) no proof position is a
    committed declaration, so the pointer block a position can use is exactly the example's ENTRIES
    and its STATEMENT BINDERS: `D` is counted per example, and the target is the positions' mean
    share. The training rule also admits a still-masked earlier proof position (R14); those columns
    are left out of the solve (they are not a declaration at t = 1 in the sampler) and share its
    scale, since every pointer block reads `ptr_q` and `balance`.

    WHY. The pointer logit is a product of four `N(0, init_std)` maps; at the shipped 0.02 the DV
    pointer sits at chance (WP-E2-model's smoke finding), the saddle the shipped tiers leave through
    the non-DV R9's `ptr_q` rescale. Same solver (`heads.r9_calibrate`, `absent_ok`: a column a
    position cannot point at is `-inf`, which adds nothing at any scale), same two knobs.

    Mutates `model.ptr.ptr_q.weight` and `model.ptr.balance` (both under `no_grad`); runs the model
    in `eval()` and restores its mode, so no dropout draw consumes the global RNG. Returns the record
    `Scmd.r9_calibration` carries."""
    from scmd.model.heads import r9_calibrate

    cfg, ptr = model.cfg, model.ptr
    was = bool(model.training)
    model.eval()
    try:
        with torch.no_grad():
            ptr.balance.zero_()
            denc = model.encode_dv(batch)
            b = int(batch["premise"].shape[0])
            dev = batch["premise"].device
            y = torch.full((b, int(ly)), MASK_ID, dtype=torch.long, device=dev)
            h, layout = dv_hidden(model, denc, y)
            blk = dv_head_blocks(model, denc, y, h)
            nonptr = torch.cat([blk["vocab"], blk["alloc"]], dim=-1)
            ptrl = torch.cat([blk["entry"], blk["target"]], dim=-1)
            n_decl = (denc.slot_mask.sum(1) + denc.target_binder.sum(1)).to(torch.long)   # (B,)
            keep = n_decl > 0
            if not bool(keep.any()):
                raise DvError("R9 (DV): no example of the calibration batch has a declaration")
            exch_pos = dv_exchangeable_mass(cfg.v_out, n_decl)[keep]
            exch = float(exch_pos.mean())
            nonptr, ptrl = nonptr[keep], ptrl[keep]

            def mass(np_: Tensor, pl: Tensor) -> tuple[float, float]:
                joint = torch.cat([np_, pl], dim=-1).float()
                pr = torch.softmax(joint, dim=-1)[..., np_.shape[-1]:].sum(-1)
                am = (joint.argmax(-1) >= np_.shape[-1]).double().mean()
                return float(pr.mean()), float(am)

            before, _ = mass(nonptr, ptrl)
            sol = r9_calibrate(nonptr, ptrl, target_mass=cfg.r9_target_ratio * exch,
                               target_argmax=cfg.r9_target_argmax_ratio * exch, absent_ok=True)
            ptr.ptr_q.weight.mul_(sol.spread_scale)
            ptr.balance.fill_(sol.balance)
            lg = dv_sampling_mask(dv_decode(model, denc, y), y, layout).float()[keep]
            pm = torch.softmax(lg, dim=-1)[..., layout.entry_base:layout.alloc_base].sum(-1)
            am = layout.is_pointer(lg.argmax(-1)).double().mean()
            after, argmax = float(pm.mean()), float(am)
    finally:
        model.train(was)
    return {"scale": float(sol.spread_scale), "balance": float(sol.balance),
            "bracketed": float(sol.bracketed), "cal_edge_density": 0.0, "cal_sig_frac": 0.0,
            "mass_before": before, "mass_after": after, "argmax_rate": argmax,
            "target_mass": cfg.r9_target_ratio * exch, "target_argmax": cfg.r9_target_argmax_ratio * exch,
            "cal_k": float(denc.slot_mask.sum(1).double().mean()),
            "cal_positions": float(int(keep.sum()) * int(ly)), "exchangeable_mass": exch,
            "dv_decl_mean": float(n_decl[keep].double().mean()), "dv_skipped": 0.0,
            "dv_source_real": 1.0 if source == "real" else 0.0}


__all__ = ["DV_KINDS", "ENC_KEYS", "KIND_PLAIN", "LOCAL_KIND_CODES", "N_DV_KINDS", "DvEncoded",
           "DvError", "DvLayout", "DvModule", "check_enc_batch", "couple_of_from_proof",
           "dv_calibration_batch", "dv_decode", "dv_encode", "dv_exchangeable_mass", "dv_head_blocks",
           "dv_hidden", "dv_r9_calibrate", "dv_sampling_mask", "proof_candidates", "proof_inputs"]
