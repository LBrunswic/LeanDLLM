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

EARLY EXIT (WP-P6, 2026-10-25; `DvSamplerConfig.early_exit`, OFF by default) is X-064's flat exit
(`scmd.model.sample.SamplerConfig.early_exit`) transcribed: a cost knob, never a behaviour knob.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import torch
from torch import Tensor

from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID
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
    #: WP-P6 (WP-P5 measured A6's sequential draw at ~4.5x l1seq's cost, ~119 card-h for mathlib x 160,
    #: because only the flat sampler had X-064's exit). End the loop once EVERY row is DONE: a committed
    #: `<eos>` with every position left of it committed. WHY NOTHING RECORDED CAN CHANGE — the flat
    #: argument (`SamplerConfig.early_exit`), point for point on this loop:
    #:   1. absorbing: `take ⊆ masked`, `settle` rewrites only takes, so a committed position is never
    #:      written again; the prefix and its `<eos>` are final at the exit, and no later commit can put
    #:      an `<eos>` left of it (everything there is committed);
    #:   2. every consumer cuts at the first `<eos>` (`decode2.decode_proof_dv`, and `v5e_draw`'s
    #:      `n_real`/`n_ptr`/`n_alloc` read `split_at_eos`), so only positions right of it — the only
    #:      ones later steps write — differ, and they are discarded. A proof pointer in the prefix names
    #:      a COMMITTED binder (D6), which is final too;
    #:   3. rows of one batch never read each other, and the exit waits for ALL of them.
    #: What does differ: `y` right of the cut (`<pad>` without a model call), `resolved_at` there,
    #: `steps_taken` — none of which a draw records.
    #: THE GENERATOR is left exactly where the full loop leaves it, so a target's later batches (one
    #: generator per target, `v5e_draw.draw_target_dv`) are identical too. At `temperature > 0` each
    #: remaining step's RNG use must be known without the model: at `steps >= Ly` the quota
    #: `ceil(remaining / steps_left)` takes exactly ONE position per row with anything masked (a masked
    #: position's confidence is finite and `<mask>` is never a choice), so the full loop runs
    #: `min(max_row_masked, steps - step)` more steps, each ONE `_categorical` draw over the same
    #: `(B·Ly, n_out)` float32 shape, and the l1 grammar's `settle` never re-draws there (every take is
    #: right of its row's committed `<eos>`, where `ViewGrammar.legal_at` is `~live`); those draws are
    #: replayed on a dummy of that shape (the kernel's consumption is a function of the shape). At
    #: `temperature == 0` no randomness is used and any `steps` is exact. Anything else — `temperature >
    #: 0` with `steps < Ly` — is REFUSED at `sample` (the canvas width is known only there), never
    #: allowed to drift the generator. A performance knob: `v5e_score.SAMPLER_PERF_KNOBS` keeps it out
    #: of the sampler signature. Proven bitwise by `tests/unit/test_model_dv_sample_early_exit.py`.
    early_exit: bool = False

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
    #: decoder calls the loop ran (`steps` at most). WP-P6's early exit is the only way it is short of
    #: the full loop's; none of these three is recorded by a draw.
    steps_taken: int = 0
    #: `DvSamplerConfig.early_exit` ended the loop; `burned_steps` categorical draws were replayed on a
    #: dummy so the generator stands where the full loop leaves it (0 at temperature 0).
    early_exited: bool = False
    burned_steps: int = 0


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
            if cfg.early_exit and cfg.temperature > 0.0 and cfg.steps < L:
                raise ValueError(
                    f"DvSampler early_exit at temperature {cfg.temperature} needs steps >= Ly (steps "
                    f"{cfg.steps}, Ly {L}): only at one take per row per step is the generator's "
                    "remaining consumption known without the model, and without it a target's later "
                    "batches would silently differ (DvSamplerConfig.early_exit)")
            y = torch.full((b, L), MASK_ID, dtype=torch.long, device=dev)
            resolved = torch.full((b, L), -1, dtype=torch.long, device=dev)
            g = dv_grammar(grammar, layout, entity_ids=entity_ids) if grammar is not None else None
            taken = burned = 0
            exited = False
            for s in range(cfg.steps):
                masked = y == MASK_ID
                if not bool(masked.any()):
                    break
                taken += 1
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
                masked = y == MASK_ID
                if cfg.early_exit and bool(masked.any()) and bool(_rows_done(y, masked).all()):
                    exited = True
                    if cfg.temperature > 0.0:
                        # the full loop's remaining steps, one take per row each (steps >= Ly)
                        burned = min(int(masked.sum(dim=1).max()), cfg.steps - s - 1)
                        gdev = torch.device("cpu") if generator is None else generator.device
                        dummy = torch.ones((b * L, int(logits.shape[-1])), dtype=torch.float32,
                                           device=gdev)
                        for _ in range(burned):
                            torch.multinomial(dummy, num_samples=1, generator=generator)
                    # everything still masked is right of its row's first committed <eos>: discarded
                    y = torch.where(masked, torch.full_like(y, PAD_ID), y)
                    resolved = torch.where(masked, torch.full_like(resolved, s), resolved)
                    break
        return DvSampled(y=y, resolved_at=resolved, layout=layout, steps_taken=taken,
                         early_exited=exited, burned_steps=burned)


def _rows_done(y: Tensor, masked: Tensor) -> Tensor:
    """`(B,)`: the row has a committed `<eos>` and every position left of the first one committed
    (`DvSamplerConfig.early_exit`)."""
    L = y.shape[1]
    idx = torch.arange(L, device=y.device).unsqueeze(0)
    first = torch.where(~masked & (y == EOS_ID), idx, torch.full_like(idx, L)).min(dim=1).values
    return (first < L) & ~(masked & (idx < first.unsqueeze(1))).any(dim=1)


def quota_for(remaining: int, steps_left: int) -> int:
    """The per-row commit count of one step (exposed for the test)."""
    return int(math.ceil(remaining / max(steps_left, 1)))


__all__ = ["DvSampled", "DvSampler", "DvSamplerConfig", "dv_grammar", "quota_for"]
