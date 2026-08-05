"""One reverse trajectory, recorded position by position, so the denoising path can be LOOKED at.

WHAT THIS PRODUCES AND WHY IT IS A FILE RATHER THAN A LIVE VIEW
──────────────────────────────────────────────────────────────
A `denoise-trace` artifact: one JSON holding, for a handful of real corpus targets at one
checkpoint, every position's finalisation step, its confidence, the token that landed there, the
gold token that should have, and — when a REPL was available — what Lean said about the whole
thing. `scmd.report.denoise` renders it; nothing else reads it.

It is a FILE because producing it is expensive in a way that viewing it is not. `ShardSource
.from_host` walks the 707 MB `records.jsonl` to rebuild the premise universe, and the Lean pass
imports mathlib per session. Both are minutes. Rendering is milliseconds, and the whole point of a
visualisation is that you look at it repeatedly — so the expensive half runs once, writes an
artifact with its own provenance, and the cheap half is a pure function of that artifact.

THE FRAMES ARE NOT STORED, BECAUSE THEY ARE NOT DATA
────────────────────────────────────────────────────
The obvious schema is `steps * Ly` tokens — every frame of the animation, written out. That is
32x the size for zero information, because §6's reverse process is ABSORBING: `ConfidenceSampler`
only ever writes to positions that are still masked, and `carry_over_unmask` states the same
constraint on the distribution rather than leaving it to the loop. So

    frame(s)[i] = y[i]  if 0 < resolved_at[i] <= s  else <mask>

is exact, and `Sampled.resolved_at` is the whole animation. What the trajectory genuinely cannot
reconstruct is WHY a position won its slot when it did — that is `confidence_at`, and it is why
`sample(trace=True)` exists at all.

THE THREE VIEWS THIS FEEDS, AND THE FIELD EACH ONE NEEDS
────────────────────────────────────────────────────────
  * **the denoising path** (LLaDA-style) — `tokens[].step` replayed against `tokens[].text`, with
    `tokens[].conf` as the intensity. Confidence is what §6 ORDERS by, so an animation that shows
    only the order and not the confidence shows the effect and hides the cause.
  * **the mask sequence across examples** — `tokens[].step` as a heatmap, one row per example. This
    is the view R10 is visible in: a `<pad>` cascade is a diagonal eaten from the right, and one
    example doing it while its neighbours do not is exactly what a batch-summed counter hides.
  * **gold versus denoised** — `tokens[].id` against `tokens[].gold`, position-wise. Position-wise
    is not an approximation here: both blocks are `Ly` long in the same coordinate system, which is
    a property of masked diffusion that the AR arm does not share.

WHY THE VERIFIER IS INJECTED HERE TOO
─────────────────────────────────────
Same seam as `EvalHarness`, for the same reason and one more: this module must import on a host
with no REPL, because the renderer's tests run everywhere and a trace with `verify=None` is a
legitimate artifact — it just has no `verdict`. `scmd.eval.cli` supplies `lean_verifier`; nothing
here knows Lean exists.

WHAT A ROW IS NOT
─────────────────
Not a measurement. Nothing here can satisfy a `required_measurement`, no figure it prints is `[m]`,
and it draws whatever targets it is pointed at rather than a pre-registered set — `[S16]`'s
`pass1_probe_targets` exists for the gated question and this is not it. The artifact stamps its
host, checkpoint and sampler config so that a picture taken from it can never be quoted as a rate.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID

#: Artifact schema version. Bumped when a field changes meaning; `scmd.report.denoise` refuses a
#: version it does not know rather than rendering a field it is guessing at.
SCHEMA: Final[int] = 1

#: How many targets a trace defaults to. Small deliberately: the artifact is read by a human eye,
#: and a heatmap of 200 rows is a texture rather than a diagnostic.
DEFAULT_TARGETS: Final[int] = 8


class TraceError(ValueError):
    """A trace request that cannot be honoured."""


@dataclass(frozen=True)
class TokenCell:
    """One position of one draw. The unit all three views are built from.

    `step` is `resolved_at`: the denoising step this position was finalised at. `conf` is the
    confidence it carried AT THAT MOMENT, not at the end — the end has no confidence, because
    carry-over has collapsed the distribution onto the observed id by then.
    """

    pos: int
    id: int
    text: str
    step: int
    conf: float
    gold: int
    gold_text: str
    #: slot index when this position is a pointer (`id >= V`), else `None`.
    slot: int | None = None
    gold_slot: int | None = None

    @property
    def match(self) -> bool:
        return self.id == self.gold

    def as_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {"p": self.pos, "i": self.id, "t": self.text, "s": self.step,
                             "c": round(self.conf, 5), "g": self.gold, "gt": self.gold_text}
        if self.slot is not None:
            d["k"] = self.slot
        if self.gold_slot is not None:
            d["gk"] = self.gold_slot
        return d


@dataclass
class ExampleTrace:
    """One target, one draw: the trajectory, both proofs as source, and Lean's answer."""

    decl: str
    draw: int
    k: int
    tokens: list[TokenCell] = field(default_factory=list)
    steps_taken: int = 0
    #: per-step `StepRecord.as_dict()`, narrowed to THIS example's column.
    steps: list[dict[str, Any]] = field(default_factory=list)
    pred_source: str = ""
    gold_source: str = ""
    render_error: str = ""
    verdict: dict[str, Any] | None = None
    #: slot -> the real premise name, so a pointer can be read as the constant Lean sees.
    base_names: list[str] = field(default_factory=list)
    slot_names: list[str] = field(default_factory=list)
    tiers: list[str] = field(default_factory=list)
    gold_slots: list[int] = field(default_factory=list)

    # ── the summary the renderer prints beside each example ─────────────────────────────────────
    @property
    def would_revise(self) -> int:
        """Carry-over disagreements over THIS example's trajectory.

        Summed from the per-step column and NOT copied from `Sampled.would_revise`, which is a batch
        AND trajectory total. The first version copied it, and the page then reported 13,612
        disagreements against a 384-token proof — a number six times larger than the block it was
        printed beside, which is the only reason it was noticed.
        """
        return sum(int(r.get("revise", 0)) for r in self.steps)

    @property
    def forced(self) -> int:
        """Positions finalised only because nothing was rankable, for THIS example. Same rule."""
        return sum(int(r.get("forced", 0)) for r in self.steps)

    @property
    def gold_len(self) -> int:
        """The gold proof's LIVE REGION: the positions `render_proof` would keep.

        **THE CORPUS DOES NOT WRITE `<eos>`.** `EOS_ID` is defined in `schemas.py` and no module
        under `scmd/data/` ever emits it: a shard's proof block is the proof followed by `<pad>` to
        `Ly`, and `render_proof` drops `<pad>` through its `DROPPED` set rather than cutting at a
        terminator. `split_at_eos` is therefore a no-op on every real example, and the first version
        of this property — "everything before the first `<eos>`" — fell through to the whole 384-token
        block on all six targets of the first real trace. That is exactly the artifact the
        `n_match` docstring warns about, arriving through the terminator instead of through the
        scoring window.

        So the region is the prefix up to the last token `render_proof` keeps. `<eos>` is still
        honoured where it appears, because the MODEL can emit one even though the corpus never
        taught it to.
        """
        return _live_len([c.gold for c in self.tokens])

    @property
    def pred_len(self) -> int:
        """The candidate's live region, by the same rule. Equal to `Ly` means the model never
        terminated — at 19 epochs that is the common case and it is a finding, not a bug."""
        return _live_len([c.id for c in self.tokens])

    @property
    def n_match(self) -> int:
        """Position-wise agreement over the GOLD live region.

        Over the gold region and not over the whole block: `Ly` is 384 and a mean proof is a small
        fraction of it, so agreement over all positions is dominated by both sides emitting `<pad>`
        and reads ~0.95 for a model that has learned nothing but the tail.
        """
        n = self.gold_len
        return sum(1 for c in self.tokens[:n] if c.match)

    @property
    def token_acc(self) -> float:
        n = self.gold_len
        return (self.n_match / n) if n else 0.0

    @property
    def pred_slots(self) -> list[int]:
        return sorted({c.slot for c in self.tokens[:self.pred_len] if c.slot is not None})

    def as_dict(self) -> dict[str, Any]:
        return {
            "decl": self.decl, "draw": self.draw, "k": self.k,
            "tokens": [c.as_dict() for c in self.tokens],
            "steps_taken": self.steps_taken, "would_revise": self.would_revise,
            "forced": self.forced, "steps": self.steps,
            "pred_source": self.pred_source, "gold_source": self.gold_source,
            "render_error": self.render_error, "verdict": self.verdict,
            "base_names": self.base_names, "slot_names": self.slot_names, "tiers": self.tiers,
            "gold_slots": self.gold_slots,
            "gold_len": self.gold_len, "pred_len": self.pred_len,
            "n_match": self.n_match, "token_acc": self.token_acc,
            "pred_slots": self.pred_slots,
        }


def _live_len(ids: Sequence[int]) -> int:
    """Length of the prefix `render_proof` would keep: cut at `<eos>`, else past the last non-pad.

    `DROPPED` is `{PAD_ID, MASK_ID}` in `scmd.tok.render`, and this mirrors it rather than importing
    it — `scmd.tok.render` pulls the tokenizer stack in, and this module is imported by tests that
    run without it. The two are pinned together by
    `test_the_live_region_matches_what_render_proof_keeps`.
    """
    for i, t in enumerate(ids):
        if t == EOS_ID:
            return i
    for i in range(len(ids) - 1, -1, -1):
        if ids[i] not in (PAD_ID, MASK_ID):
            return i + 1
    return 0


def token_text(tid: int, base_names: Sequence[str], vocab_size: int, *, tokenizer: Any) -> str:
    """One id -> something readable. Pointers read as the REAL constant, never the randomised name.

    The renderer shows what LEAN would see, which is `base_names[k]` — `slot_names[k]` is what the
    MODEL read and is carried separately on the example. Showing the randomised name here would make
    every pointer look like a hallucinated identifier (`scmd_lemma_17`), which is the single most
    misleading thing this file could do.
    """
    if tid >= vocab_size:
        k = tid - vocab_size
        name = base_names[k] if 0 <= k < len(base_names) else "?"
        return f"⟦{k}:{name}⟧"
    return tokenizer.id_to_token(tid)


def trace_batch(model: Any, batch: Mapping[str, Any], specs: Sequence[Any],
                assembled: Sequence[Any], *, sampler: Any, tokenizer: Any, vocab_size: int,
                draw: int = 0, generator: Any = None,
                verify: Callable[[str, Any], Any] | None = None) -> list[ExampleTrace]:
    """One traced draw over a collated batch. `specs[b]` and `assembled[b]` describe example `b`.

    Positional, exactly as `EvalHarness.run` is positional, and for the reason its docstring gives:
    a spec joined to the wrong example scores a proof against another target's `BASE`. Here the
    consequence is milder but more confusing — a pointer would render as a premise the model never
    saw — so the same rule applies.
    """
    from scmd.eval.harness import render_candidate
    from scmd.tok.render import PointerError, render_proof

    b = int(batch["target"].shape[0])
    if len(specs) != b or len(assembled) != b:
        raise TraceError(f"{len(specs)} specs and {len(assembled)} assembled rows for a batch of "
                         f"{b}; all three are positional")

    out = sampler.sample(model, batch, generator=generator, trace=True)
    if out.confidence_at is None:
        raise TraceError(
            f"{type(sampler).__name__}.sample ignored `trace=True` and returned no "
            "`confidence_at`. The animation would still draw — `resolved_at` is enough for the "
            "frames — but every cell would report confidence 0.0, which reads as a model with no "
            "opinion rather than as a missing field.")
    gold = batch["proof"]
    conf = out.confidence_at
    traces: list[ExampleTrace] = []
    for i in range(b):
        spec, a = specs[i], assembled[i]
        names = list(spec.base_names)
        ids = [int(v) for v in out.y[i].tolist()]
        g_ids = [int(v) for v in gold[i].tolist()]
        steps_i = [int(v) for v in out.resolved_at[i].tolist()]
        confs_i = [float(v) for v in conf[i].tolist()]
        cells = [
            TokenCell(pos=p, id=ids[p], text=token_text(ids[p], names, vocab_size,
                                                        tokenizer=tokenizer),
                      step=steps_i[p], conf=confs_i[p], gold=g_ids[p],
                      gold_text=token_text(g_ids[p], names, vocab_size, tokenizer=tokenizer),
                      slot=(ids[p] - vocab_size) if ids[p] >= vocab_size else None,
                      gold_slot=(g_ids[p] - vocab_size) if g_ids[p] >= vocab_size else None)
            for p in range(len(ids))]

        et = ExampleTrace(decl=spec.decl, draw=draw, k=int(getattr(a, "k", len(names))),
                          tokens=cells, steps_taken=out.steps_taken,
                          base_names=names, slot_names=list(spec.slot_names),
                          tiers=list(getattr(a, "tiers", [])),
                          gold_slots=sorted(set(getattr(a, "slot_of", []))),
                          steps=[{"step": r.step, "taken": r.taken[i],
                                  "pad_blocked": r.pad_blocked[i], "remaining": r.remaining[i],
                                  "mean_conf": round(r.mean_conf[i], 6),
                                  "unrankable": bool(r.unrankable[i]),
                                  "revise": r.revise[i] if r.revise else 0,
                                  "forced": r.forced[i] if r.forced else 0} for r in out.trace])
        try:
            et.pred_source = render_candidate(ids, spec, vocab_size, tokenizer=tokenizer)
        except PointerError as exc:
            et.render_error = str(exc)
        try:
            et.gold_source = render_proof(g_ids, names, vocab_size, tokenizer=tokenizer)
        except PointerError as exc:                                   # pragma: no cover — gold ids
            et.gold_source = f"<gold render failed: {exc}>"
        if verify is not None and not et.render_error:
            v = verify(et.pred_source, spec)
            et.verdict = _verdict_dict(v)
        traces.append(et)
    return traces


def _verdict_dict(v: Any) -> dict[str, Any]:
    """`ProofVerdict` -> JSON. Errors are kept WHOLE and in order.

    Lean's first message is the one that names the position; the rest are usually consequences of
    it. Truncating the list to the first would hide the `unknown identifier` that follows a bad
    pointer, and truncating each message would cut exactly the `expected … got …` tail that says
    what the model got wrong. `scmd.lean.verify` already caps each message at 300 characters.
    """
    return {"verified": bool(v.verified), "admissible": bool(v.admissible),
            "correct": bool(v.correct), "status": str(v.status),
            "outside_base": list(v.outside_base), "n_sorries": int(v.n_sorries),
            "errors": list(v.errors), "axioms_ok": bool(v.axioms_ok),
            "elapsed_s": round(float(v.elapsed_s), 3),
            "error_line": v.error_line, "error_column": v.error_column,
            "error_char": v.error_char}


def build_artifact(traces: Sequence[ExampleTrace], *, meta: Mapping[str, Any]) -> dict[str, Any]:
    """The JSON `scmd.report.denoise` reads. `meta` is provenance and is not optional.

    A picture of a denoising path with no checkpoint step on it is a picture that will be compared
    with another one taken 40,000 steps later. The stamp is what makes that comparison possible
    instead of merely tempting.
    """
    required = ("run_id", "step", "host", "arm", "tier", "sampler")
    missing = [k for k in required if k not in meta]
    if missing:
        raise TraceError(f"trace artifact is missing provenance {missing}. Every field here is "
                         "what stops a frame from being quoted as a measurement.")
    return {"schema": SCHEMA, "kind": "denoise-trace",
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "mask_id": MASK_ID, "pad_id": PAD_ID, "eos_id": EOS_ID,
            **dict(meta),
            "n_examples": len(traces),
            "examples": [t.as_dict() for t in traces]}


__all__ = ["DEFAULT_TARGETS", "SCHEMA", "ExampleTrace", "TokenCell", "TraceError",
           "build_artifact", "token_text", "trace_batch"]
