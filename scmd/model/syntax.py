"""Syntax-aware decoding, level 1 (X-063): the view decoder's HOLE GRAMMAR as a sampler constraint.

WHAT IS CONSTRAINED, AND ONLY THAT
──────────────────────────────────
A proof stream decodes (`scmd.tok.cst.decode.ids_to_symbols`, through `scmd.data.view.decode2`)
after it is cut at the first `<eos>` and `<pad>`/`<mask>` are dropped. Left to right, each id is
  * a NAME — a local's row, `⟨self⟩`, a core token whose constant the arm has, or a pointer to one
    of the example's real slots: a whole unit by itself, OR the filler of an open hole;
  * a TEMPLATE of arity `a` (every other token in `[n_special, V)`; `a` = the `P`s in its merge
    view, 0 for an ordinary token): legal only when no hole is open, and it opens `a` holes, filled
    by the next `a` non-dropped ids, each of which must be a NAME;
  * TRANSPARENT (`<pad>`): dropped before the parse, so it neither fills nor opens anything;
  * `<eos>`: the end. Legal only when no hole is open (otherwise "template … is short of a filler
    at the end");
  * BAD: every other special (`special id … inside a text`), `<mask>`, a core id the arm does not
    have, a pointer past the example's slots. Never legal.
The three [S43f] decode errors are exactly the three ways to break this: a non-name in an open
hole, the stream ending with a hole open, a special inside the text. Nothing else about Lean is
constrained here (that would be level 2+).

THE PARTIAL CANVAS — WHY THIS IS EXACT
──────────────────────────────────────
A masked diffusion sampler fills positions in any order, so whether position i is a hole depends
on ids to its left that may still be masked. The parse state is ONE integer: `s`, the number of
holes still open. Two facts make feasibility on a partial canvas cheap and exact:

  (1) MONOTONICITY. If the suffix from position j can be completed legally from state `s`, it can
      from `s-1`: run the same suffix; the first `s-1` names fill the holes, the `s`-th name is
      then a unit at state 0, and both runs are in state 0 from there on. So the set of states
      from which a suffix completes is DOWNWARD-CLOSED: `{0, …, b_j}`.
  (2) A NAME AT A MASKED POSITION IS ALWAYS THE MOST PERMISSIVE CHOICE for the prefix: it moves
      `s` to `max(s-1, 0)`, the smallest successor any id can produce.

So per row two scalar scans suffice (`scan`):
  * `m_i`, the SMALLEST open-hole count reachable at i over completions of the masked prefix
    (masked positions read as names; `<eos>` at a masked position is NOT used to escape — see the
    invariant below);
  * `b_i`, the LARGEST state from which positions i.. can be completed (masked positions may be
    anything legal): `b_L = 0`; a name or a mask adds one; `<pad>` adds nothing; a committed
    template or `<eos>` resets to 0.
Both have closed forms (cumulative sums, a running last-template index and a running next-stop
index), so they are a handful of `(B, Ly)` tensor ops, no Python loop over positions.

An id `v` at masked position i is LEGAL (`allowed`) iff some completion of the other masked
positions makes the whole stream decode with `v` there. With `bn = b_{i+1}`:
  NAME `max(m_i - 1, 0) <= bn`;  `<pad>` `m_i <= bn`;  `<eos>` `m_i == 0`;
  TEMPLATE `a`  `m_i == 0 and a <= bn`;  BAD never.
Positions right of the first committed `<eos>` are cut by the decoder and are left unconstrained.

INVARIANT ("good canvas"): the forward min-path (masked read as names) parses — every committed
template sits at `m = 0`, the canvas ends (or reaches its first committed `<eos>`) at `m = 0`.
The all-mask canvas is good. Committing one legal id keeps it good (the witness completion above
uses no masked `<eos>` before i, and by (1)/(2) the min-path dominates any witness). A NAME is
legal at every masked position of a good canvas, so no position's support is ever empty. A
complete good canvas IS a stream the decoder accepts. Hence: no completed canvas can raise any of
the three errors — PROVIDED commits are checked ONE AT A TIME.

A step commits several positions at once, and two positions each legal against the step's canvas
can be jointly illegal. `settle` therefore commits a step's takes sequentially, in rank order:
NAME commits first and all at once (a masked position already reads as a name in both scans, so a
name commit moves neither `m` nor `b` — provably order-free), then every other take one per row per
round, re-scanning before each and RE-DRAWING (from the same tempered, truncated distribution,
restricted to what is legal now; the argmax where the sampler committed the argmax) the rare take
that an earlier commit of the same step made illegal. The scans are vectorised over the batch, so
the number of rounds is the largest per-row count of non-name takes in the step.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Sequence

import torch
from torch import Tensor

#: id classes
NAME: Final[int] = 0
TRANSPARENT: Final[int] = 1
EOS: Final[int] = 2
TEMPLATE: Final[int] = 3
BAD: Final[int] = 4

MODES: Final[tuple[str, ...]] = ("off", "l1")


@dataclass
class ViewGrammar:
    """Per output id `[0, n_ids)`: its class and (for a template) its arity. Ids at or beyond
    `n_ids` are BAD. Built by the caller from the view's tokenizer and the example's layout
    (`scmd.eval.v5e_draw.view_grammar`); this module never imports a tokenizer (M3)."""

    kind: Tensor     # (n_ids,) long
    arity: Tensor    # (n_ids,) long, 0 off templates

    @classmethod
    def of(cls, kind: Sequence[int], arity: Sequence[int]) -> "ViewGrammar":
        k = torch.as_tensor(list(kind), dtype=torch.long)
        a = torch.as_tensor(list(arity), dtype=torch.long)
        if k.shape != a.shape:
            raise ValueError("kind and arity must have one entry per id")
        if bool(((a != 0) & (k != TEMPLATE)).any()):
            raise ValueError("only a template has an arity")
        return cls(k, a)

    def to(self, device: torch.device | str) -> "ViewGrammar":
        if self.kind.device == torch.device(device):
            return self
        return ViewGrammar(self.kind.to(device), self.arity.to(device))

    # ── ids → classes ──────────────────────────────────────────────────────────────────────────
    def _classes(self, n: int, device) -> tuple[Tensor, Tensor]:
        """`(kind, arity)` over ids `[0, n)`, ids past the table BAD."""
        g = self.to(device)
        m = g.kind.shape[0]
        if n <= m:
            return g.kind[:n], g.arity[:n]
        pad = n - m
        return (torch.cat([g.kind, torch.full((pad,), BAD, dtype=torch.long, device=device)]),
                torch.cat([g.arity, torch.zeros(pad, dtype=torch.long, device=device)]))

    def kind_of(self, y: Tensor) -> Tensor:
        g = self.to(y.device)
        n = g.kind.shape[0]
        inside = (y >= 0) & (y < n)
        return torch.where(inside, g.kind[y.clamp(0, n - 1)], torch.full_like(y, BAD))

    def arity_of(self, y: Tensor) -> Tensor:
        g = self.to(y.device)
        n = g.kind.shape[0]
        inside = (y >= 0) & (y < n)
        return torch.where(inside, g.arity[y.clamp(0, n - 1)], torch.zeros_like(y))

    # ── the two scans ──────────────────────────────────────────────────────────────────────────
    def scan(self, y: Tensor, masked: Tensor) -> tuple[Tensor, Tensor, Tensor]:
        """`(m, bnext, live)`, each `(B, Ly)`: the smallest reachable open-hole count at i, the
        largest state from which positions i+1.. complete, and whether i is left of (or at) the
        first committed `<eos>` (right of it the decoder never reads)."""
        b, L = y.shape
        dev = y.device
        k = self.kind_of(y)
        nm = masked | (k == NAME)                       # names, and masks read as names
        tmpl = ~masked & (k == TEMPLATE)
        eos = ~masked & (k == EOS)
        a = torch.where(tmpl, self.arity_of(y), torch.zeros_like(y))
        idx = torch.arange(L, device=dev).expand(b, L)
        c_in = nm.long().cumsum(dim=1)
        c_ex = c_in - nm.long()                         # names/masks strictly before i
        # forward: m_i = max(0, a_t + c_ex[t] - c_ex[i]), t the last template strictly before i
        key = torch.where(tmpl, a + c_ex, torch.zeros_like(a))
        last_incl = torch.where(tmpl, idx, torch.full_like(idx, -1)).cummax(dim=1).values
        last = torch.cat([torch.full((b, 1), -1, dtype=torch.long, device=dev), last_incl[:, :-1]], 1)
        key_at = key.gather(1, last.clamp(min=0))
        m = torch.where(last >= 0, (key_at - c_ex).clamp(min=0), torch.zeros_like(c_ex))
        # backward: b_j = #(names/masks in [j, stop_j)), stop_j the first template or <eos> at >= j
        stop_pos = torch.where(tmpl | eos, idx, torch.full_like(idx, L))
        stop = stop_pos.flip(1).cummin(dim=1).values.flip(1)
        p_ext = torch.cat([c_ex, c_in[:, -1:]], dim=1)  # p_ext[j] = names/masks in [0, j), j <= L
        bj = p_ext.gather(1, stop) - c_ex
        bnext = torch.cat([bj[:, 1:], torch.zeros((b, 1), dtype=torch.long, device=dev)], dim=1)
        first_eos = torch.where(eos, idx, torch.full_like(idx, L)).min(dim=1, keepdim=True).values
        live = idx <= first_eos
        return m, bnext, live

    def _ok(self, m: Tensor, bn: Tensor, n_ids: int) -> Tensor:
        """`(*m.shape, n_ids)` bool: the legality rule (module docstring) of every id at positions
        whose smallest reachable state is `m` and largest completable state `bn` (same shape)."""
        kind, ar = self._classes(n_ids, m.device)
        lead = (1,) * m.dim() + (-1,)
        m0 = (m == 0).unsqueeze(-1)
        ok_n = ((m - 1).clamp(min=0) <= bn).unsqueeze(-1)
        ok_t = (m <= bn).unsqueeze(-1)
        bn3 = bn.unsqueeze(-1)
        is_n = (kind == NAME).view(lead)
        is_t = (kind == TRANSPARENT).view(lead)
        is_e = (kind == EOS).view(lead)
        is_tm = (kind == TEMPLATE).view(lead)
        return (is_n & ok_n) | (is_t & ok_t) | (is_e & m0) | (is_tm & m0 & (ar.view(lead) <= bn3))

    def allowed(self, y: Tensor, masked: Tensor, n_ids: int) -> Tensor:
        """`(B, Ly, n_ids)` bool: True where the id is legal. Committed positions and positions
        right of the first committed `<eos>` are all-True (the caller masks masked positions only)."""
        m, bn, live = self.scan(y, masked)
        ok = self._ok(m, bn, n_ids)
        free = ~(masked & live)
        return ok | free.unsqueeze(-1)

    def allowed_at(self, y: Tensor, masked: Tensor, pos: Tensor, n_ids: int) -> Tensor:
        """`(B, n_ids)` bool: `allowed(y, masked, n_ids)[b, pos[b]]`, the same rule computed at one
        position per row only — what a caller that asks about one position needs (the code-tree
        sampler's escape leaves, `scmd.model.tree_sample`), without building `(B, Ly, n_ids)`."""
        m, bn, live = self.scan(y, masked)
        p = pos.unsqueeze(1)
        m, bn = m.gather(1, p)[:, 0], bn.gather(1, p)[:, 0]
        free = ~(masked.gather(1, p)[:, 0] & live.gather(1, p)[:, 0])
        return self._ok(m, bn, n_ids) | free.unsqueeze(-1)

    def legal_at(self, y: Tensor, masked: Tensor, pos: Tensor, tok: Tensor) -> Tensor:
        """`(B,)` bool: is `tok[b]` legal at masked position `pos[b]` of the current canvas."""
        m, bn, live = self.scan(y, masked)
        p = pos.unsqueeze(1)
        m, bn, live = m.gather(1, p)[:, 0], bn.gather(1, p)[:, 0], live.gather(1, p)[:, 0]
        k = self.kind_of(tok)
        a = self.arity_of(tok)
        ok = (((k == NAME) & ((m - 1).clamp(min=0) <= bn)) | ((k == TRANSPARENT) & (m <= bn))
              | ((k == EOS) & (m == 0)) | ((k == TEMPLATE) & (m == 0) & (a <= bn)))
        return ok | ~live

    # ── one step's commits ─────────────────────────────────────────────────────────────────────
    def settle(self, y: Tensor, masked: Tensor, take: Tensor, commit: Tensor, rank: Tensor, *,
               logits: Tensor, temperature: float, greedy_at: Tensor, top_k: int = 0,
               top_p: float | None = None, generator: torch.Generator | None = None,
               ptr_temperature: float | None = None, ptr_base: int = 0
               ) -> tuple[Tensor, int]:
        """`commit` with every take legal when the step's takes are committed one at a time in
        `rank` order (higher first); returns it and the number of takes re-drawn. `logits` are the
        step's (already grammar-masked against the step-start canvas); a re-draw restricts them to
        what is legal now, and is the argmax where `greedy_at`, else a tempered draw — tempered as
        the step's own draw is (`sample._temper`: `ptr_temperature` on ids `>= ptr_base` when set,
        WP-J; `None` is the plain `lg / temperature`, bitwise)."""
        from scmd.model.sample import _categorical, _temper, _truncate

        commit = commit.clone()
        names = take & (self.kind_of(commit) == NAME)
        cur = torch.where(names, commit, y)
        msk = masked & ~names
        pending = take & ~names
        redrawn = 0
        n_ids = logits.shape[-1]
        rows = torch.arange(y.shape[0], device=y.device)
        while bool(pending.any()):
            has = pending.any(dim=1)
            key = rank.masked_fill(~pending, float("-inf"))
            # a pending take with -inf rank (a forced fill) still goes, after the ranked ones
            key = torch.where(pending & torch.isinf(key) & (key < 0), torch.full_like(key, -1e30), key)
            pos = key.argmax(dim=1)
            tok = commit[rows, pos]
            bad = has & ~self.legal_at(cur, msk, pos, tok)
            if bool(bad.any()):
                ok = self.allowed(cur, msk, n_ids)[rows, pos]          # (B, n_ids)
                lg = logits[rows, pos].masked_fill(~ok, float("-inf"))
                g = lg.argmax(dim=-1)
                if temperature > 0.0:
                    d = _temper(lg, temperature, ptr_temperature, ptr_base)
                    if top_k or top_p is not None:
                        d = _truncate(d, top_k=top_k, top_p=top_p)
                    # the truncation can empty a row once its legal ids fall outside the nucleus;
                    # the legal argmax is then the draw
                    empty = ~torch.isfinite(d).any(dim=-1)
                    d = torch.where(empty.unsqueeze(-1), lg, d)
                    s = _categorical(d.unsqueeze(0), generator=generator)[0]
                    g = torch.where(greedy_at[rows, pos], g, s)
                tok = torch.where(bad, g, tok)
                redrawn += int(bad.sum())
            sel = torch.zeros_like(pending)
            sel[rows[has], pos[has]] = True
            commit = torch.where(sel, tok.unsqueeze(1).expand_as(commit), commit)
            cur = torch.where(sel, commit, cur)
            msk = msk & ~sel
            pending = pending & ~sel
        return commit, redrawn

    # ── the decoder's verdict on a complete stream (tests, and the smoke's own count) ───────────
    def accepts(self, ids: Sequence[int]) -> bool:
        """Whether a complete stream parses: the grammar above, read left to right."""
        kind = self.kind.tolist()
        ar = self.arity.tolist()
        s = 0
        for x in ids:
            k = kind[x] if 0 <= x < len(kind) else BAD
            if k == EOS:
                return s == 0
            if k == TRANSPARENT:
                continue
            if k == BAD:
                return False
            if k == NAME:
                s = max(s - 1, 0)
            elif s > 0:
                return False
            else:
                s = ar[x]
        return s == 0


__all__ = ["BAD", "EOS", "MODES", "NAME", "TEMPLATE", "TRANSPARENT", "ViewGrammar"]
