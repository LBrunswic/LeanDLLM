"""A6's sampler (X-083 phase 2): confidence-ordered unmasking over the joint DV columns.

What it draws at a masked proof position is one of `scmd.model.dv.DvLayout`'s columns — a syntax
token, a POINTER at a declaration (an entry's head, a target binder, an earlier COMMITTED proof
binder) or ALLOCATE of a kind. It never draws a D-id NUMBER: R6 keeps the number out of the model,
and Q8's first option derives it after decoding — `scmd.data.view.decode2.decode_proof_dv` runs
`scmd.data.view.allocate.allocate` over the decoded example (M3 does not import M2, so the
numbering is the data side's, as the producer's is).

THE CONSTRAINTS, IN THE ORDER THEY APPLY
────────────────────────────────────────
1. D6 (`scmd.model.dv.dv_sampling_mask`): a pointer at a proof position is admissible only once that
   position is a COMMITTED declaration; the training rule also admits a masked one (R14 masks a
   declaration with its uses, so the gold of a masked use may be a masked binder). The step's takes
   are chosen against the step-START canvas, so a use is never committed in the same step as the
   binder it names — D6 holds across simultaneous commits by construction.
2. The l1 hole grammar (`scmd.model.syntax.ViewGrammar`, optional), MAPPED (`dv_grammar`): the
   static NAME ids that are entity placeholders (a local's kind row, a constant's hole) become BAD —
   an A6 entity is a D-id, never a static row — and every DV column (entry, target, proof, allocate)
   is a NAME. `⟨self⟩` stays a static NAME (design note P-1). The grammar's `settle` commits a
   step's non-name takes one at a time, as `ConfidenceSampler` does.
3. Carry-over: a committed position is never revisited (only masked positions are drawn).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import torch
from torch import Tensor

from scmd.common.schemas import MASK_ID
from scmd.model.dv import DvLayout, dv_sampling_mask

NEG_INF = float("-inf")


def dv_grammar(static: Any, layout: DvLayout, *, entity_ids: Sequence[int] = ()) -> Any:
    """The l1 grammar over A6's joint columns (module docstring, constraint 2). `static` is the
    view's `ViewGrammar` over `[0, V_out)` (ids past its table are BAD there too)."""
    from scmd.model.syntax import BAD, NAME, ViewGrammar

    kind = torch.full((layout.n_out,), BAD, dtype=torch.long)
    arity = torch.zeros(layout.n_out, dtype=torch.long)
    m = min(int(static.kind.shape[0]), layout.v_out)
    kind[:m] = static.kind[:m].cpu()
    arity[:m] = static.arity[:m].cpu()
    for x in entity_ids:
        if 0 <= int(x) < layout.v_out:
            kind[int(x)] = BAD
            arity[int(x)] = 0
    kind[layout.v_out:] = NAME
    return ViewGrammar(kind, arity)


@dataclass(frozen=True)
class DvSamplerConfig:
    steps: int = 32
    #: 0: the argmax at every take (and its probability as the confidence); > 0: a tempered draw.
    temperature: float = 0.0

    def __post_init__(self) -> None:
        if self.steps < 1:
            raise ValueError(f"steps must be >= 1, got {self.steps}")
        if self.temperature < 0.0:
            raise ValueError(f"temperature must be >= 0, got {self.temperature}")


@dataclass(frozen=True)
class DvSampled:
    #: `(B, Ly)` joint columns, no `<mask>` left (unless `steps` ran out, which the quota prevents).
    y: Tensor
    #: `(B, Ly)` the step each position was committed at.
    resolved_at: Tensor
    layout: DvLayout


class DvSampler:
    """`sample(model, batch)`: `steps` rounds, each committing `ceil(remaining / steps_left)` masked
    positions per row in order of the model's confidence. `model` needs only `encode_dv`,
    `decode_dv` and `dv_layout` (a stub with those three is enough — the end-to-end test's)."""

    def __init__(self, cfg: DvSamplerConfig | None = None) -> None:
        self.cfg = cfg or DvSamplerConfig()

    def sample(self, model: Any, batch: Mapping[str, Any], *, ly: int | None = None,
               grammar: Any = None, entity_ids: Sequence[int] = (),
               generator: torch.Generator | None = None) -> DvSampled:
        from scmd.model.sample import _categorical

        cfg = self.cfg
        with torch.no_grad():
            denc = model.encode_dv(batch)
            b = int(batch["premise"].shape[0])
            L = int(ly if ly is not None else batch["proof"].shape[1])
            layout = model.dv_layout(denc, L)
            dev = batch["premise"].device
            y = torch.full((b, L), MASK_ID, dtype=torch.long, device=dev)
            resolved = torch.full((b, L), -1, dtype=torch.long, device=dev)
            g = dv_grammar(grammar, layout, entity_ids=entity_ids) if grammar is not None else None
            for s in range(cfg.steps):
                masked = y == MASK_ID
                if not bool(masked.any()):
                    break
                logits = model.decode_dv(denc, y).float()
                logits = dv_sampling_mask(logits, y, layout)
                if g is not None:
                    logits = logits.masked_fill(~g.allowed(y, masked, layout.n_out), NEG_INF)
                probs = torch.softmax(logits, dim=-1)
                if cfg.temperature > 0.0:
                    choice = _categorical(logits / cfg.temperature, generator=generator)
                else:
                    choice = logits.argmax(-1)
                conf = probs.gather(-1, choice.unsqueeze(-1)).squeeze(-1)
                conf = conf.masked_fill(~masked, NEG_INF)
                left = cfg.steps - s
                quota = torch.ceil(masked.sum(1).double() / left).long()
                order = conf.argsort(dim=1, descending=True)
                rank_of = torch.empty_like(order)
                rank_of.scatter_(1, order, torch.arange(L, device=dev).expand(b, L))
                take = masked & (rank_of < quota.unsqueeze(1))
                if g is not None:
                    choice, _ = g.settle(y, masked, take, choice, conf, logits=logits,
                                         temperature=cfg.temperature,
                                         greedy_at=torch.full_like(take, cfg.temperature == 0.0),
                                         generator=generator)
                y = torch.where(take, choice, y)
                resolved = torch.where(take, torch.full_like(resolved, s), resolved)
        return DvSampled(y=y, resolved_at=resolved, layout=layout)


def quota_for(remaining: int, steps_left: int) -> int:
    """The per-row commit count of one step (exposed for the test)."""
    return int(math.ceil(remaining / max(steps_left, 1)))


__all__ = ["DvSampled", "DvSampler", "DvSamplerConfig", "dv_grammar", "quota_for"]
