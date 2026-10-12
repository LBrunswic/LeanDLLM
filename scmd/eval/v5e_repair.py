"""X-073: flat Lean-feedback repair — remask the TAIL from a tactic boundary and re-denoise, round-batched.

WHAT THIS IS (`doc/tree-train/proposal-sampler-eval.md` §4a, arm F1; workload §4 X-073)
─────────────────────────────────────────────────────────────────────────────────────────
A decodable draw that kernel-mode verification rejected is repaired in rounds (`r = 4`, §6's and
`[S10]`'s `repair_rounds_max`). Each round, for every candidate still live:

  1. **Find the error.** A SYNTAX-MODE check of the proof text gives the first non-hole error's
     character offset and the proof's top-level tactic items (kernel mode returns only a detail).
  2. **Cut.** Take the item that holds the error, or the last one starting before it, and replace
     it and every later item by `refine ?_` — M4's `tac_tail` cut (0.9923 clean, goal correct in
     0.9953; proposal §4a).
  3. **Check the cut.** A syntax-mode check of `text[:item.start] + "refine ?_"` must report
     ONLY hole errors. If it does not, step back one item; with none left the candidate stops as
     `no-clean-prefix`.
  4. **Remask and re-denoise.** The item's start is mapped to a token index through the decoded
     text's per-id offset map (`decode2.decode_proof(offsets=True)`, `token_at_char`), every
     position from there to `Ly` is remasked (F1: the tail's LENGTH is free, which a nested span
     under `eos_mode = "cut"` would not be), and the incumbent sampler re-denoises it with the
     kept prefix fixed — `scmd.model.repair.RepairLoop._round`, whose bitwise locality check
     (nothing before the cut moves) and `stalled` stop carry over unchanged.
  5. **Verify** the new text in kernel mode; accepted ends the candidate.

THE LEAN SIDE IS INJECTED, AND ROUND-BATCHED
────────────────────────────────────────────
`verify_fn(requests) -> results` takes EVERY candidate's request of one phase at once (all syntax
checks of a round, then each back-off step, then all kernel checks), so the caller can make one
Lean call per module per phase — the proposal's "one Lean call per module per round". This module
never spawns anything (only M1 talks to Lean) and never learns a module name: a `CheckRequest`
carries the target key and the text, and the adapter (scmd-oracle `rowcheck` `"mode": "syntax"` /
kernel `v5e_verify`, `tools/measure/tree_goals.py` M4's `only_hole_errors`) maps Lean's positions
into the proof text's character offsets. Tests drive it with stubs only.

WHAT IT CANNOT DO, STATED
─────────────────────────
The model has no error or goal channel (S10's gap, `reports/gaps/S10.json`), so this is
prefix-conditioned RESAMPLING: its control is matched-compute fresh draws, and every record
carries the decoder rows it spent (`decoded_rows`) so the control can be matched. Items are
OUTERMOST only (the view's spans are outermost: 2.30x fewer than tactic records, proposal-view
§1.6), so an error inside `·`/`have … := by` cuts at its enclosing item. F2 (a nested span with
`<pad>` allowed inside) is not built.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

import torch
from torch import Tensor

from scmd.common.schemas import MASK_ID
from scmd.data.view.decode2 import token_at_char
from scmd.model.noise import Span
from scmd.model.repair import DEFAULT_ROUNDS, RepairLoop, RepairRecord

#: What replaces the cut item and everything after it (M4's `tac_tail` spelling).
REFINE_HOLE: Final[str] = "refine ?_"
MODES: Final[tuple[str, ...]] = ("syntax", "kernel")


class TailRepairError(ValueError):
    """A job or a verifier answer the driver cannot use."""


@dataclass(frozen=True)
class CheckRequest:
    """One proof text to check. `id` is unique within one `verify_fn` call."""

    id: str
    target: str
    text: str
    mode: str


@dataclass(frozen=True)
class CheckResult:
    """A verifier's answer, in the proof text's own CHARACTER coordinates.

    kernel mode: `ok` is accepted. syntax mode: `ok` is "no error at all", `only_hole_errors` is M4's
    strict reading (every error is a `?_` hole's), `error_pos` the first non-hole error's offset (or
    None), `items` the top-level tactic items' `[start, end)`. `status` is the verifier's own word
    (`timeout`, `parse_error`, …), recorded and never interpreted here.
    """

    ok: bool
    only_hole_errors: bool = False
    error_pos: int | None = None
    items: tuple[tuple[int, int], ...] = ()
    status: str = ""


VerifyFn = Callable[[Sequence[CheckRequest]], Sequence[CheckResult]]


@dataclass
class RepairJob:
    """One target's rejected draws and what re-denoising them needs.

    `ids` `(n, Ly)` are the draws' complete canvases (decodable, kernel-rejected). `batch_fn(k)` is
    the target's SAMPLING batch with `k` rows (`v5e_draw._batch_on`), `decode_fn(ids)` the view's
    decoder with offsets (`V5eSource.decode(..., offsets=True)` through `decode2.decode_proof`), and
    `sample_kwargs` what the incumbent's `sample` call takes — the target's `generator`, the l1
    `grammar`.
    """

    target: str
    draws: Sequence[int]
    ids: Tensor
    batch_fn: Callable[[int], Mapping[str, Any]]
    decode_fn: Callable[[Sequence[int]], Any]
    sample_kwargs: Mapping[str, Any] = field(default_factory=dict)


@dataclass
class TailRecord:
    """One candidate's repair history."""

    target: str
    draw: int
    verified: bool = False
    rounds: int = 0
    reason: str = ""
    #: per round: (item index, char offset, token index) of the accepted cut
    cuts: list[tuple[int, int, int]] = field(default_factory=list)
    backoffs: int = 0
    locality_ok: list[bool] = field(default_factory=list)
    texts: list[str] = field(default_factory=list)
    statuses: list[str] = field(default_factory=list)
    #: decoder rows the re-denoising spent on this candidate (its share of each round's batch)
    decoded_rows: int = 0


@dataclass
class TailRepairResult:
    records: list[TailRecord]
    #: `verify_fn` calls and requests per mode — the Lean cost, priced beside the GPU's
    calls: Counter = field(default_factory=Counter)
    requests: Counter = field(default_factory=Counter)

    def as_dict(self) -> dict[str, Any]:
        n = len(self.records)
        return {"n": n, "verified": sum(r.verified for r in self.records),
                "verified_frac": (sum(r.verified for r in self.records) / n) if n else 0.0,
                "reasons": dict(Counter(r.reason for r in self.records)),
                "rounds": dict(Counter(r.rounds for r in self.records)),
                "backoffs": sum(r.backoffs for r in self.records),
                "locality_exact": _frac([ok for r in self.records for ok in r.locality_ok]),
                "decoded_rows": sum(r.decoded_rows for r in self.records),
                "lean_calls": dict(self.calls), "lean_requests": dict(self.requests)}


def _frac(xs: Sequence[bool]) -> float:
    return (sum(xs) / len(xs)) if xs else 1.0


def cut_item(error_pos: int, items: Sequence[tuple[int, int]]) -> int | None:
    """The item that holds `error_pos`, else the last one starting at or before it, else None."""
    for i, (a, b) in enumerate(items):
        if a <= error_pos < b:
            return i
    before = [i for i, (a, _b) in enumerate(items) if a <= error_pos]
    return before[-1] if before else None


def cut_text(text: str, items: Sequence[tuple[int, int]], i: int, hole: str = REFINE_HOLE) -> str:
    """`text` with item `i` and every later item replaced by one `hole`: the prefix up to item `i`'s
    start (its indentation included), then the hole."""
    return text[: items[i][0]] + hole


class TailRepair:
    """The round loop (module docstring). One sampler, one injected verifier, `rounds` rounds."""

    def __init__(self, sampler: Any, *, rounds: int = DEFAULT_ROUNDS, hole: str = REFINE_HOLE,
                 mask_id: int = MASK_ID) -> None:
        if rounds < 0:
            raise TailRepairError(f"rounds must be >= 0, got {rounds}")
        self.loop = RepairLoop(sampler, rounds=rounds, mask_id=mask_id)
        self.rounds = int(rounds)
        self.hole = str(hole)
        self.mask_id = int(mask_id)

    # ── the Lean seam ─────────────────────────────────────────────────────────────────────────────
    def _check(self, verify_fn: VerifyFn, reqs: list[CheckRequest],
               res: TailRepairResult) -> list[CheckResult]:
        if not reqs:
            return []
        modes = {r.mode for r in reqs}
        if len(modes) != 1 or not modes <= set(MODES):
            raise TailRepairError(f"one phase, one mode: got {sorted(modes)}")
        out = list(verify_fn(reqs))
        if len(out) != len(reqs):
            raise TailRepairError(f"verify_fn answered {len(out)} of {len(reqs)} requests")
        res.calls[reqs[0].mode] += 1
        res.requests[reqs[0].mode] += len(reqs)
        return out

    # ── the loop ──────────────────────────────────────────────────────────────────────────────────
    def run(self, model: Any, jobs: Sequence[RepairJob], verify_fn: VerifyFn) -> TailRepairResult:
        res = TailRepairResult(records=[])
        state: list[dict[str, Any]] = []          # per candidate: job, row, ids, text, record
        for job in jobs:
            if job.ids.dim() != 2 or job.ids.shape[0] != len(job.draws):
                raise TailRepairError(f"{job.target}: ids {tuple(job.ids.shape)} for "
                                      f"{len(job.draws)} draws")
            if bool((job.ids == self.mask_id).any()):
                raise TailRepairError(f"{job.target}: a candidate still holds <mask>; repair "
                                      "starts from a complete draw")
            for row, draw in enumerate(job.draws):
                rec = TailRecord(target=job.target, draw=int(draw))
                ids = job.ids[row].clone()
                d = job.decode_fn(ids.tolist())
                state.append({"job": job, "ids": ids, "dec": d, "rec": rec})
                res.records.append(rec)
        live = list(range(len(state)))
        for _ in range(self.rounds):
            if not live:
                break
            live = self._round(model, state, live, verify_fn, res)
        for st in state:
            st["rec"].reason = st["rec"].reason or "rounds-exhausted"
        return res

    def _round(self, model: Any, state: list[dict[str, Any]], live: list[int],
               verify_fn: VerifyFn, res: TailRepairResult) -> list[int]:
        # 1. locate: one syntax call for every live candidate
        found = self._check(verify_fn, [CheckRequest(f"{i}:find", state[i]["job"].target,
                                                     state[i]["dec"].text, "syntax")
                                        for i in live], res)
        pending: dict[int, int] = {}
        for i, f in zip(live, found):
            rec = state[i]["rec"]
            rec.statuses.append(f.status)
            if f.error_pos is None:
                rec.reason = "syntax-clean" if f.ok else "no-error-position"
                continue
            k = cut_item(int(f.error_pos), f.items)
            if k is None:
                rec.reason = "error-before-items"
                continue
            state[i]["items"] = tuple(f.items)
            pending[i] = k
        # 2-3. cut, and back off one item at a time until the prefix is clean
        cut: dict[int, int] = {}
        while pending:
            order = sorted(pending)
            ans = self._check(verify_fn, [
                CheckRequest(f"{i}:cut{pending[i]}", state[i]["job"].target,
                             cut_text(state[i]["dec"].text, state[i]["items"], pending[i], self.hole),
                             "syntax") for i in order], res)
            for i, a in zip(order, ans):
                if a.only_hole_errors:
                    cut[i] = pending.pop(i)
                    continue
                state[i]["rec"].backoffs += 1
                pending[i] -= 1
                if pending[i] < 0:
                    del pending[i]
                    state[i]["rec"].reason = "no-clean-prefix"
        # 4. remask from the cut's token and re-denoise, one sampler call per target
        redone: list[int] = []
        by_job: dict[int, list[int]] = {}
        for i, k in cut.items():
            st = state[i]
            char = st["items"][k][0]
            spans = st["dec"].id_spans
            if spans is None:
                raise TailRepairError("decode_fn must decode with offsets (decode_proof(offsets=True))")
            tok = token_at_char(spans, char)
            ly = int(st["ids"].shape[0])
            if tok >= ly:
                # the item starts past every written token (it would be the `<eos>` position on a
                # full canvas): there is no tail to remask
                st["rec"].reason = "cut-outside-canvas"
                continue
            st["tok"] = tok
            st["rec"].cuts.append((k, int(char), int(tok)))
            by_job.setdefault(id(st["job"]), []).append(i)
        for members in by_job.values():
            job = state[members[0]]["job"]
            cur = torch.stack([state[i]["ids"] for i in members])
            ly = int(cur.shape[1])
            targets = {r: Span(state[i]["tok"], ly) for r, i in enumerate(members)}
            recs = [RepairRecord(example=r, verified=False) for r in range(len(members))]
            new, stalled = self.loop._round(model, job.batch_fn(len(members)), cur, targets, recs,
                                            **dict(job.sample_kwargs))
            spent = int(getattr(self.loop.last_sampled, "decoded_rows", 0) or 0)
            for r, i in enumerate(members):
                rec = state[i]["rec"]
                rec.rounds += 1
                rec.locality_ok.extend(recs[r].locality_ok)
                rec.decoded_rows += spent // len(members) + (r < spent % len(members))
                if r in stalled:
                    rec.reason = "stalled"
                    continue
                state[i]["ids"] = new[r].clone()
                try:
                    state[i]["dec"] = job.decode_fn(state[i]["ids"].tolist())
                except Exception as e:  # noqa: BLE001 — an undecodable repair is a recorded stop
                    rec.reason = f"decode-error: {type(e).__name__}"
                    continue
                rec.texts.append(state[i]["dec"].text)
                redone.append(i)
        # 5. one kernel call for every re-denoised candidate
        redone.sort()
        verdicts = self._check(verify_fn, [CheckRequest(f"{i}:kernel", state[i]["job"].target,
                                                        state[i]["dec"].text, "kernel")
                                           for i in redone], res)
        nxt = []
        for i, v in zip(redone, verdicts):
            rec = state[i]["rec"]
            rec.statuses.append(v.status)
            if v.ok:
                rec.verified, rec.reason = True, "verified"
            else:
                nxt.append(i)
        return nxt


__all__ = ["MODES", "REFINE_HOLE", "CheckRequest", "CheckResult", "RepairJob", "TailRecord",
           "TailRepair", "TailRepairError", "TailRepairResult", "VerifyFn", "cut_item", "cut_text"]
