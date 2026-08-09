"""§9's evaluation harness — the R4 layer: sample, render pointers to REAL names, verify.

WHAT THIS MODULE IS FOR, IN ONE SENTENCE
────────────────────────────────────────
R4 kills the project on verified pass@1 against a matched autoregressive baseline, and this is the
code path that produces that number: assemble -> sample `n` -> `render_proof` -> M1's two-stage
`verify` -> optional `RepairLoop` x 4 -> record. Everything here exists so that the number measures
the MODEL. `plan/P7-eval/caveats.md` §1 states the failure mode in the imperative: "If the gold-proof
oracle is not 1.000, you are measuring the harness."

WHICH LAYER THIS IS, AND WHICH ONE IT DELIBERATELY IS NOT
────────────────────────────────────────────────────────
`plan/plan.md`'s 2026-08-02 reorganisation splits `verify()` in two, and only one half blocks P8.

  * **The R4 layer — built here.** The model conditions on `corpus_v2` slots, whose names are
    RANDOMISED (`scmd.data.names`), and emits `[vocab ; K pointer]` ids. The harness decodes each
    pointer `V + k` to the **real constant name** occupying slot `k` (`Assembled.names`, not
    `Assembled.slot_names`) and verifies the resulting source in the target's TRUE prefix
    environment. That is the scope where S3's gold oracle already scores 1.000, and it needs no
    substrate decision from anybody.
  * **The substrate-appropriate layer — NOT built here.** `verify()` constructing rewritten targets,
    binder lists or minted preludes with the randomised names surviving into the verified text, the
    rewritten-gold oracle with GAP-M4-001's position-aware substitution. That waits on Track B's
    scope + substrate fork and is explicitly not an R4 precondition. Building it here would make
    every S15 figure conditional on a decision the maintainer has not taken.

The distinction is load-bearing rather than administrative: the randomised name is what the MODEL
reads, the real name is what LEAN reads, and `render_proof(ids, base_names, …)` already takes the
name list as a parameter precisely so those two can differ. `TargetSpec.base_names` is the Lean-side
list, and `TargetSpec.slot_names` is carried beside it only so a diagnostic can prove they differ.

THE VERIFIER IS INJECTED, AND THAT IS NOT A TESTING CONVENIENCE
──────────────────────────────────────────────────────────────
`plan/P4-model/objective.md` forbids M3 from importing M1; `repair.py` therefore takes a
`verify_fn`. M7 is the module where the two meet, and it is the only one that may. Keeping the
injection at THIS layer too buys three things:

  * The whole pipeline — sampling, rendering, pointer resolution, repair bookkeeping, pass@k — is
    exercised on a host with no REPL, which is where most of its bugs are.
  * The ablations can assert `deps_removed => admissible = False` on every candidate without a
    REPL, because admissibility is a set inclusion (`cites ⊆ B ∪ A`) and not an elaboration.
  * `lean_verifier` is a thin adapter with no logic of its own, so nothing in the scoring path can
    diverge from what M1 decides.

WHY A VERDICT CARRIES A POSITION AND WHY THE DEFAULT IS `None`
─────────────────────────────────────────────────────────────
§6's repair loop needs two things from a failure: WHERE Lean complained, and the tactic spans of the
candidate it complained about. Both are REPL products, and `scmd.lean.verify.Verdict` carries
NEITHER — it keeps `errors` as message strings (`str(m.get("data"))[:300]`), dropping the `pos` the
reply had, and it never returns the reply's `tactics`. `ReplResult.first_error_pos()` exists; the
verdict does not surface it.

So `ProofVerdict` has the fields, `lean_verifier` fills them only when asked (`localise=True`, which
costs one extra elaboration per FAILING candidate — stated because at 64,000 checks that is the
budget), and the default leaves them empty. A repair round with no position stops at
`no-error-position` and a repair round with no spans stops at `no-enclosing-span` — both are
`repair.py`'s documented degradations, both are counted per reason, and neither is a silent flat
curve. GAP-M7-003 records the one-field fix in M1 that would remove the extra elaboration.

`repair.py`'s contract is a TOKEN index into the `Ly` block; Lean reports a `(line, column)` in the
rendered source. That adapter is the caller's side of the seam by construction, and it lives in
`TokenLocaliser` below rather than in M3.

TWO PROTOCOLS, AND EVERY ROW SAYS WHICH ONE IT CAME FROM
───────────────────────────────────────────────────────
`plan/P7-eval/gates.md`: "The probe protocol (200 theorems, `n=4`, no repair, every 10 epochs) and
the full campaign (`n=64`, pool=16) are not comparable, and a row that does not say which it came
from will eventually be compared to one from the other." So `protocol` is a required field on every
row this module emits, and `EvalProtocol` refuses a `k` its own `n` cannot support — pass@8 from a
probe is not a smaller pass@8, it is an exception at the call site.

WHY `temperature = 0` IS REFUSED ABOVE `n = 1`
─────────────────────────────────────────────
`sample.py` says it in one line: "`n = 64` identical greedy samples would make pass@64 equal
pass@1". A greedy sampler is deterministic given the batch, so `c` is either 0 or `n` and every
pass@k collapses to pass@1 — a number that looks like a measurement of parallel search and is a
measurement of nothing. It is refused at construction rather than warned about, because the
resulting figure is plausible.
"""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Callable, Final, Iterable, Protocol as TypingProtocol

from scmd.common.schemas import K_MAX, PASSK_KS, PASSK_N
from scmd.eval.diagnostics import PremisePRF, micro_average, premise_prf
from scmd.eval.passk import mean_pass_at_k, pass_at_k

__all__ = [
    "Candidate",
    "EvalError",
    "EvalHarness",
    "EvalProtocol",
    "EvalResult",
    "FULL",
    "OracleResult",
    "OracleRow",
    "PROBE",
    "PROTOCOLS",
    "ProofVerdict",
    "TargetResult",
    "TargetSpec",
    "TokenLocaliser",
    "VerifyFn",
    "corrupt_proof",
    "gold_oracle",
    "lean_verifier",
    "pointer_names",
    "render_candidate",
    "specs_from_assembled",
]

#: What `scmd.train.metrics` demands on every `pass@k` row, restated here so the harness labels its
#: own rows with the same string the store will accept. Imported rather than duplicated would put
#: M5 on M7's import path for one constant; the two are pinned equal by
#: `test_the_harness_labels_rows_with_the_estimator_the_store_accepts`.
PASSK_ESTIMATOR: Final[str] = "chen2021codex"


class EvalError(ValueError):
    """An evaluation request that cannot be honoured, or one that would produce a misleading row."""


# ══ the protocol ═════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class EvalProtocol:
    """`n`, `k`, repair budget and pool size, as one named object that travels with every row.

    NOT a bag of keyword arguments. §9's two shapes differ in four numbers at once, and a row that
    reports three of them is a row someone completes from memory with the fourth. The name is on the
    row; `EvalResult.as_rows` refuses to emit without it.
    """

    name: str
    #: samples per target. §9 leaves `n` open; `schemas.PASSK_N` pins it at 64 for the full campaign.
    n: int
    #: the `k` this protocol's `n` can honestly support. §9 pins {1, 8, 32}.
    ks: tuple[int, ...]
    #: §6's `r = 4` for the full campaign, 0 for the probe — repair rounds multiply the REPL cost by
    #: up to five and the probe runs INSIDE a training run's duty cycle.
    repair_rounds: int
    #: REPL sessions. `plan/P1-lean/caveats.md` §2: the pool caps on RAM (`Pss`), not on cores.
    pool: int
    #: probe cadence in epochs; 0 for the full campaign, which runs once in the GPU gap.
    every_n_epochs: int = 0
    #: 0.0 is greedy. Refused above `n = 1` — see the module docstring.
    temperature: float = 0.7

    def __post_init__(self) -> None:
        if not self.name:
            raise EvalError("a protocol must be named; the name is what every row carries")
        if self.n < 1:
            raise EvalError(f"{self.name}: n must be >= 1, got {self.n}")
        if not self.ks:
            raise EvalError(f"{self.name}: no k values; pass@nothing is not a protocol")
        for k in self.ks:
            if k >= self.n:
                # The same rule `pass_at_k` enforces, taken at CONFIGURATION time rather than after
                # a 2.2-hour campaign has produced the samples. A probe that declares k = 8 at
                # n = 4 is a mistake worth catching before the GPU is spent, not after.
                raise EvalError(
                    f"{self.name}: pass@{k} needs n > k and this protocol has n = {self.n}. "
                    "[S14].n_gt_k_enforced is a variance argument, not a bookkeeping one: at n = k "
                    "each target contributes 0 or 1 and the benchmark mean is the highest-variance "
                    "unbiased estimate available. Raise n or drop k.")
        if self.repair_rounds < 0:
            raise EvalError(f"{self.name}: repair_rounds must be >= 0, got {self.repair_rounds}")
        if self.pool < 1:
            raise EvalError(f"{self.name}: pool must be >= 1, got {self.pool}")
        if self.n > 1 and self.temperature <= 0.0:
            raise EvalError(
                f"{self.name}: n = {self.n} at temperature 0 draws {self.n} IDENTICAL greedy "
                "samples, so c is 0 or n and every pass@k equals pass@1 — a number that reads as a "
                "measurement of parallel search and measures nothing. Set a temperature or set "
                "n = 1.")

    @property
    def max_k(self) -> int:
        return max(self.ks)

    def as_dict(self) -> dict[str, Any]:
        return {"protocol": self.name, "n": self.n, "ks": list(self.ks),
                "repair_rounds": self.repair_rounds, "pool": self.pool,
                "every_n_epochs": self.every_n_epochs, "temperature": self.temperature}


#: During training, inside the duty cycle. `plan/P7-eval/objective.md`'s table: 200 fixed theorems,
#: `n = 4`, no repair, EMA weights, every 10 epochs, pool 4. Only pass@1 is honest at n = 4.
PROBE: Final[EvalProtocol] = EvalProtocol(name="probe", n=4, ks=(1,), repair_rounds=0, pool=4,
                                          every_n_epochs=10)
#: In the gap, GPU idle. `n = 64`, pool 16, 2.2-18 h — inside §11 P3's "1 day eval".
FULL: Final[EvalProtocol] = EvalProtocol(name="full", n=PASSK_N, ks=PASSK_KS, repair_rounds=4,
                                         pool=16)
PROTOCOLS: Final[Mapping[str, EvalProtocol]] = {p.name: p for p in (PROBE, FULL)}


# ══ the seam ═════════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class TargetSpec:
    """One evaluation instance, as the harness needs it. Deliberately Lean-free in its types.

    `base_names[k]` is the REAL constant name in slot `k` — what a pointer renders as and what Lean
    resolves. `slot_names[k]` is the randomised name the MODEL read. Both are carried because the
    whole R4 layer rests on them being different, and a diagnostic that cannot see both cannot say
    so (`test_the_pointer_renders_the_real_name_not_the_one_the_model_read`).

    `context` is opaque here: it is whatever the injected verifier needs to build its `Target`
    (`stmt_source`, `header`, `module`, `prefix_source`, `opens`, `value_sep`). Typing it as M1's
    `Target` would put `scmd.lean` on this module's import path for a field the harness never reads.
    """

    decl: str
    base_names: tuple[str, ...]
    slot_names: tuple[str, ...] = ()
    #: the gold dependency set, for §9's premise precision/recall. A subset of `base_names`.
    gold_deps: tuple[str, ...] = ()
    context: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if len(self.base_names) > K_MAX:
            raise EvalError(
                f"{self.decl}: {len(self.base_names)} BASE slots against K_MAX = {K_MAX}. §5.3's "
                "pointer head has K_MAX logits, so a slot past it is one the model cannot select "
                "and the harness must not silently render.")
        if self.slot_names and len(self.slot_names) != len(self.base_names):
            raise EvalError(f"{self.decl}: {len(self.slot_names)} slot names for "
                            f"{len(self.base_names)} premises")
        missing = [d for d in self.gold_deps if d not in self.base_names]
        if missing:
            raise EvalError(
                f"{self.decl}: gold dependencies {missing[:3]} are not in BASE. §3's sufficiency "
                "guarantee is that a proof exists using only BASE + A; a gold dep outside BASE "
                "makes premise recall a measurement of the assembler rather than of the model.")


@dataclass(frozen=True)
class ProofVerdict:
    """What an injected verifier hands back. M1's `Verdict`, plus the two things repair needs.

    `verified` is `closed ∧ admissible ∧ axioms_ok` and is the ONLY field §9 may count as a success
    (M1's contract). `admissible` is reported separately and prominently because
    `correct ∧ ¬admissible` is the failure that silently inflates a score, and GAP-M2-009 withdrew
    the claim that any substrate makes stage 2 unnecessary.

    `error_char` and `tactic_spans` are **proof-relative** character offsets — offsets into the
    candidate the model produced, not into the text Lean elaborated. Lean reports a `(line, column)`
    in the RENDERED declaration, which `Target.render` builds by prepending the statement and any
    `set_option … in` wrapper, so a raw position is meaningless to anything that only has the proof.
    Rebasing belongs to whoever holds both strings — `lean_verifier` — and doing it there means the
    harness has exactly one coordinate system and the off-by-`len(statement)` is unreachable.
    `error_line`/`error_column` travel beside it unrebased, for a human reading a failure.
    All of them default empty — see the module docstring for why, and for what filling them costs.
    """

    verified: bool
    admissible: bool
    correct: bool
    status: str = ""
    outside_base: tuple[str, ...] = ()
    n_sorries: int = 0
    errors: tuple[str, ...] = ()
    axioms_ok: bool = True
    decided_at: str = ""
    elapsed_s: float = 0.0
    #: proof-relative character offset of the first error, or `None` if the verifier did not localise
    error_char: int | None = None
    error_line: int | None = None
    error_column: int | None = None
    #: proof-relative `(char_start, char_end, depth)` per tactic occurrence
    tactic_spans: tuple[tuple[int, int, int], ...] = ()

    @property
    def localised(self) -> bool:
        """Did the verifier say WHERE? `False` is the honest answer for a whole class of real
        failures — an axiom violation, a timeout, a stage-1 admissibility rejection — and it is
        also the answer whenever the verifier simply does not surface positions."""
        return self.error_char is not None

    @staticmethod
    def from_m1(verdict: Any, *, error_char: int | None = None, error_line: int | None = None,
                error_column: int | None = None,
                tactic_spans: Sequence[tuple[int, int, int]] = ()) -> ProofVerdict:
        """Adapt `scmd.lean.verify.Verdict`. Duck-typed, so M1 is not imported to read six fields."""
        return ProofVerdict(
            verified=bool(verdict.verified), admissible=bool(verdict.admissible),
            correct=bool(verdict.correct), status=str(getattr(verdict, "status", "")),
            outside_base=tuple(getattr(verdict, "outside_base", ()) or ()),
            n_sorries=int(getattr(verdict, "n_sorries", 0) or 0),
            errors=tuple(getattr(verdict, "errors", ()) or ()),
            axioms_ok=bool(getattr(verdict, "axioms_ok", True)),
            decided_at=str(getattr(verdict, "decided_at", "")),
            elapsed_s=float(getattr(verdict, "elapsed_s", 0.0) or 0.0),
            error_char=error_char, error_line=error_line, error_column=error_column,
            tactic_spans=tuple((int(a), int(b), int(d)) for a, b, d in tactic_spans))


class VerifyFn(TypingProtocol):
    """`verify(source, spec) -> ProofVerdict`. The whole Lean-facing surface of the harness."""

    def __call__(self, source: str, spec: TargetSpec) -> ProofVerdict: ...


def _attach_trajectory(cands: Sequence[Any], sampled: Any) -> None:
    """Copy `Sampled`'s per-position columns onto each candidate. Absent columns stay absent.

    A sampler is not required to report them — `_GoldSampler` substitutes the gold block and has no
    trajectory at all, and every stub in the suite predates them. Filling in zeros would be worse
    than leaving them empty: an all-`False` `argmax_was_pad` reads as "the model wanted content at
    every position", which is the exact opposite of what the pilot checkpoint measures (`<pad>` is
    the argmax at ~1.0 of masked tail positions), and it would flow straight into the taxonomy as a
    finding.
    """
    resolved = getattr(sampled, "resolved_at", None)
    argmax_pad = getattr(sampled, "argmax_was_pad", None)
    if resolved is None and argmax_pad is None:
        return
    for i, cand in enumerate(cands):
        if resolved is not None:
            cand.resolved_at = tuple(int(s) for s in resolved[i].tolist())
        if argmax_pad is not None:
            cand.argmax_was_pad = tuple(bool(b) for b in argmax_pad[i].tolist())


def _set_temperature(sampler: Any, temperature: float) -> None:
    """Put the protocol's temperature on a sampler, whatever shape it keeps it in, or REFUSE.

    Factored out of `_draw` because there are TWO samplers on this path and only one of them was
    ever reached. `EvalHarness.sampler` draws the candidates; `RepairLoop` builds its own in
    `__init__` and defaults it to `0.0`, so a campaign drew at 0.7 and then repaired greedily and
    deterministically — every round re-denoising to the same tokens, and §9's C3 yield curve flat
    for a reason having nothing to do with C3 (GAP-M7-004).

    The refusal branch is the older half of the lesson and is kept verbatim. `ArSampler` KEEPS ITS
    TEMPERATURE ON ITSELF rather than on a `cfg`, and until 2026-08-04 a `getattr(obj, "cfg", None)`
    guard simply skipped it: §9's matched AR arm drew `n` IDENTICAL greedy proofs and reported them
    as `n` samples — the exact failure `EvalProtocol.__post_init__` refuses at configuration,
    arriving through the one door that check does not cover. R4 compares against that arm. A sampler
    the protocol cannot reach is refused rather than drawn from, because a defensive `getattr` that
    SKIPS is indistinguishable from one that succeeded.
    """
    from dataclasses import replace as _replace

    cfg = getattr(sampler, "cfg", None)
    if cfg is not None:
        if getattr(cfg, "temperature", None) != temperature:
            sampler.cfg = _replace(cfg, temperature=temperature)
    elif hasattr(sampler, "temperature"):
        sampler.temperature = float(temperature)
    else:
        raise EvalError(
            f"{type(sampler).__name__} carries neither `cfg.temperature` nor `temperature`, so the "
            "protocol's temperature cannot reach it. A sampler whose temperature the protocol "
            "cannot set draws `n` identical candidates and reports them as `n` samples — refuse it "
            "here rather than let the number look drawn.")


# ══ rendering ════════════════════════════════════════════════════════════════════════════════════
def render_candidate(ids: Sequence[int], spec: TargetSpec, vocab_size: int, *,
                     tokenizer: Any) -> str:
    """Sampled ids -> Lean source, pointers resolved to the REAL constant names.

    A thin wrapper over `scmd.tok.render.render_proof` and deliberately nothing more: the pointer
    convention, the `<eos>` cut, the `<pad>` drop and the out-of-range refusal are S4's decisions
    and a second implementation of any of them would be a second convention.

    `base_names` and not `slot_names`. Passing the randomised name here is the single most damaging
    mistake available in this module — every candidate would elaborate against a name Lean has
    never heard of, pass@k would be 0.000 for every arm including the AR baseline, and the
    comparison would look like a legitimate double-zero.
    """
    from scmd.tok.render import render_proof

    return render_proof(ids, spec.base_names, vocab_size, tokenizer=tokenizer)


def pointer_names(ids: Iterable[int], spec: TargetSpec, vocab_size: int) -> list[str]:
    """The premises a candidate SELECTED, as real names. §9's premise-utilisation numerator.

    Pointer ids only. A premise the model spelled out as vocabulary tokens is not a selection — §5.3
    gives the pointer head exclusive rights to naming a `BASE` member, and counting a typed-out name
    as a selection would credit the vocabulary head with the pointer head's job.
    """
    out: list[str] = []
    for i in ids:
        if i >= vocab_size:
            k = int(i) - vocab_size
            if 0 <= k < len(spec.base_names):
                out.append(spec.base_names[k])
    return out


# ══ localisation: the char -> token adapter repair needs ═════════════════════════════════════════
class TokenLocaliser:
    """Turns a `ProofVerdict` into the token index and token spans `RepairLoop` takes.

    This is the caller's side of the M3/M1 seam. `repair.py`'s docstring: "`error_pos` is a TOKEN
    index into the `Ly` proof block, because that is the only coordinate M3 has. Characters are
    M1's, character<->token alignment is M4's, and doing either here would be a second
    implementation of something already measured."

    So both conversions go through M4's `align_spans`, which is the function
    `tok.span_alignment_frac_s5 = 0.996722` was measured on. The residue is real and is handled the
    way S5 handles it: a span whose ends do not land on token boundaries is still returned, and
    `repair.py` re-masks it in full. An error position that falls in no span produces `None` and the
    loop's `no-enclosing-span` stop — the documented degradation, not a fallback that re-masks
    everything.
    """

    def __init__(self, tokenizer: Any) -> None:
        self.tokenizer = tokenizer

    def _align(self, source: str, spans: Sequence[tuple[int, int]]) -> Any:
        from scmd.tok.align import align_spans

        return align_spans(source, [{"char_start": a, "char_end": b} for a, b in spans],
                           self.tokenizer)

    def spans(self, source: str, verdict: ProofVerdict) -> list[Any]:
        """`scmd.model.noise.Span`s over the proof block, or `[]` when the verdict carries none.

        A span whose character range falls outside the candidate is DROPPED rather than clamped.
        Clamping would move a boundary the REPL reported, and `repair.py`'s locality claim is that
        exactly the enclosing span is re-masked — a span silently widened to the block edge would
        satisfy the letter of that check while breaking what it means.
        """
        from scmd.model.noise import Span

        usable = [(a, b, d) for a, b, d in verdict.tactic_spans
                  if 0 <= a < b <= len(source)]
        if not usable:
            return []
        al = self._align(source, [(a, b) for a, b, _ in usable])
        out: list[Any] = []
        for s, (_a, _b, d) in zip(al.spans, usable):
            if s.tok_end > s.tok_start:
                out.append(Span(s.tok_start, s.tok_end, depth=d))
        return out

    def error_token(self, source: str, verdict: ProofVerdict) -> int | None:
        """The token index the verdict's proof-relative character offset lands on, or `None`.

        `None` is a first-class answer and produces `repair.py`'s `no-error-position` stop. It
        arrives two ways and both are real: the verifier localised nothing (an axiom violation, a
        stage-1 admissibility rejection, a timeout), or it reported a position outside the candidate
        — Lean can complain at the declaration header, which is TARGET's text and not the model's.
        Neither is a reason to re-mask the whole proof, which is the non-local edit C3 claims not to
        make, taken exactly where the position is least trustworthy.
        """
        char = verdict.error_char
        if char is None or not 0 <= char < len(source):
            return None
        al = self._align(source, ((char, char + 1),))
        return al.spans[0].tok_start if al.spans else None


# ══ results ══════════════════════════════════════════════════════════════════════════════════════
@dataclass
class Candidate:
    """One sample of one target, from ids to verdict, with the repair history attached."""

    index: int
    ids: tuple[int, ...]
    source: str
    verdict: ProofVerdict
    repair_rounds: int = 0
    repair_reason: str = ""
    #: `render_proof` refused these ids (an out-of-range pointer). Never a proof — an invariant
    #: failure — so it is recorded as its own state rather than counted as a wrong answer.
    render_error: str = ""
    #: The trajectory that produced `ids`, per position: which step finalised it, and whether the
    #: model's own argmax there was `<pad>`. Empty when the sampler does not report them (a stub, a
    #: gold control) — never fabricated, because a zeroed `argmax_was_pad` would read as "the model
    #: wanted content everywhere", which is the opposite of what the pilot measures.
    resolved_at: tuple[int, ...] = ()
    argmax_was_pad: tuple[bool, ...] = ()

    @property
    def verified(self) -> bool:
        return self.verdict.verified

    @property
    def inadmissible(self) -> bool:
        return not self.verdict.admissible

    @property
    def correct_but_inadmissible(self) -> bool:
        """The failure that silently inflates a score: the elaborator is happy and `BASE` was not
        honoured. §3's `B ∪ A` clause is the only thing that makes "verified pass@k" the task §9
        poses rather than an easier one."""
        return self.verdict.correct and not self.verdict.admissible


@dataclass
class TargetResult:
    """One target's `n` candidates. `c` is the count that reaches `pass_at_k`, and nothing else is."""

    decl: str
    protocol: str
    candidates: list[Candidate] = field(default_factory=list)
    gold_deps: tuple[str, ...] = ()

    @property
    def n(self) -> int:
        return len(self.candidates)

    @property
    def c(self) -> int:
        return sum(1 for x in self.candidates if x.verified)

    @property
    def n_inadmissible(self) -> int:
        return sum(1 for x in self.candidates if x.inadmissible)

    @property
    def n_correct_but_inadmissible(self) -> int:
        return sum(1 for x in self.candidates if x.correct_but_inadmissible)

    @property
    def n_render_errors(self) -> int:
        return sum(1 for x in self.candidates if x.render_error)

    def pass_at_k(self, k: int) -> float:
        return pass_at_k(self.n, self.c, k)

    def premise_prf(self, spec: TargetSpec, vocab_size: int) -> PremisePRF:
        """§9's premise utilisation over this target's VERIFIED candidates.

        Over verified ones only, and that is a choice worth stating: precision over every sample
        would average the selections of proofs that do not typecheck, which measures the sampler's
        marginal rather than the model's selection. When nothing verified, the first candidate is
        used so the target still contributes counts instead of silently leaving the micro-average.
        """
        pool = [x for x in self.candidates if x.verified] or self.candidates[:1]
        rows = [premise_prf(pointer_names(x.ids, spec, vocab_size), self.gold_deps) for x in pool]
        return micro_average(rows)


@dataclass
class EvalResult:
    """A campaign: every target's candidates, under one protocol, at one checkpoint.

    Everything gated or reported at `[S15]` is a property here rather than a number a caller
    assembles, so the definition lives in one place and the rows below cannot disagree with it.
    """

    protocol: EvalProtocol
    targets: list[TargetResult] = field(default_factory=list)
    wall_s: float = 0.0
    #: repair stop reason -> count, over every candidate that entered the loop. `plan/P7-eval`
    #: §9 wants a flat repair curve attributable rather than merely observed.
    repair_reasons: dict[str, int] = field(default_factory=dict)

    @property
    def n_targets(self) -> int:
        return len(self.targets)

    @property
    def n_candidates(self) -> int:
        return sum(t.n for t in self.targets)

    def pass_at_k(self, k: int) -> float:
        """`E_Problems[…]` — the mean over targets of each target's own estimate, per Codex (1).

        Raises through `pass_at_k` if `k >= n`, and the protocol has already refused that at
        construction. Two enforcement points for one rule, which is `plan/P7-eval/caveats.md` §2's
        "three enforcement points, deliberately".
        """
        if k not in self.protocol.ks:
            raise EvalError(
                f"pass@{k} was not declared by protocol {self.protocol.name!r} (ks="
                f"{list(self.protocol.ks)}). A k chosen after seeing the samples is a k chosen for "
                "its value.")
        if not self.targets:
            raise EvalError("pass@k over zero targets is not a number")
        return mean_pass_at_k([(t.n, t.c) for t in self.targets], k)

    @property
    def admissibility_rejection_rate(self) -> float:
        """§9's required companion to pass@k. GAP-M2-009 withdrew the claim that any substrate makes
        admissibility structural, so stage 2 is still rejecting candidates and how many is a fact
        about the task rather than a diagnostic about the verifier."""
        n = self.n_candidates
        return (sum(t.n_inadmissible for t in self.targets) / n) if n else 0.0

    @property
    def correct_but_inadmissible_rate(self) -> float:
        """The sharp half of the same number: candidates Lean accepted and `BASE` did not."""
        n = self.n_candidates
        return (sum(t.n_correct_but_inadmissible for t in self.targets) / n) if n else 0.0

    def premise_prf(self, specs: Mapping[str, TargetSpec], vocab_size: int) -> PremisePRF:
        return micro_average([t.premise_prf(specs[t.decl], vocab_size) for t in self.targets
                              if t.decl in specs])

    def as_rows(self) -> list[dict[str, Any]]:
        """The eval rows, each labelled with its protocol, its `n` and its estimator.

        `estimator` is `chen2021codex` on every pass@k row and there is no code path here that can
        write anything else: `pass_at_k_naive` returns a `NaiveEstimate` object, `pass_at_k` returns
        a float, and only the latter reaches this function. `[S15].naive_estimator_in_passk_rows`
        is 0 and `MetricStore.log_eval` refuses the other spelling one layer down.
        """
        rows: list[dict[str, Any]] = []
        for k in self.protocol.ks:
            rows.append({"metric": f"pass@{k}", "value": self.pass_at_k(k), "n": self.protocol.n,
                         "estimator": PASSK_ESTIMATOR, "protocol": self.protocol.name,
                         "n_targets": self.n_targets})
        rows.append({"metric": "admissibility_rejection_rate",
                     "value": self.admissibility_rejection_rate, "n": self.n_candidates,
                     "estimator": "", "protocol": self.protocol.name,
                     "n_targets": self.n_targets})
        rows.append({"metric": "correct_but_inadmissible_rate",
                     "value": self.correct_but_inadmissible_rate, "n": self.n_candidates,
                     "estimator": "", "protocol": self.protocol.name,
                     "n_targets": self.n_targets})
        return rows

    def as_dict(self) -> dict[str, Any]:
        return {"protocol": self.protocol.as_dict(), "n_targets": self.n_targets,
                "n_candidates": self.n_candidates,
                "pass_at_k": {str(k): self.pass_at_k(k) for k in self.protocol.ks}
                if self.targets else {},
                "admissibility_rejection_rate": self.admissibility_rejection_rate,
                "correct_but_inadmissible_rate": self.correct_but_inadmissible_rate,
                "repair_reasons": dict(sorted(self.repair_reasons.items())),
                "wall_s": round(self.wall_s, 3)}


# ══ the harness ══════════════════════════════════════════════════════════════════════════════════
class EvalHarness:
    """assemble -> sample n -> render -> verify -> repair x r -> record.

    The batch arrives already assembled and collated (`scmd.data.dataset.collate`), because §9's
    arms differ in the DATA and M2 owns that: an ablation-aware branch here would be the exact thing
    `scmd.data.ablate`'s docstring exists to forbid.

    Sampling is `n` SEQUENTIAL calls rather than one call on an `n`-fold replicated batch. The batch
    is `Lt + K·Lp = 5,248` encoder positions per example at the shipped geometry, so replicating it
    64 times multiplies the encoder's memory by 64 for a decoder loop that is already the cost; the
    sequential form also lets a run be cut short with `n` honestly smaller rather than with a
    truncated batch.
    """

    def __init__(self, sampler: Any, *, tokenizer: Any, vocab_size: int,
                 repair: Any = None, localiser: TokenLocaliser | None = None) -> None:
        self.sampler = sampler
        self.tokenizer = tokenizer
        self.vocab_size = int(vocab_size)
        self.repair = repair
        self.localiser = localiser

    # ── one draw ────────────────────────────────────────────────────────────────────────────────
    def _score(self, ids: Sequence[int], spec: TargetSpec, verify: VerifyFn,
               index: int) -> Candidate:
        from scmd.tok.render import PointerError

        try:
            source = render_candidate(ids, spec, self.vocab_size, tokenizer=self.tokenizer)
        except PointerError as exc:
            # §5.3 puts `-inf` on every pad slot's pointer logit, so this cannot happen unless the
            # mask or the slot shuffle is broken. Rendering it as an empty string would produce
            # `exact ` — broken Lean, rejected with a parse error — and the pass@k number would
            # then carry a masked infrastructure failure as a wrong proof.
            return Candidate(index=index, ids=tuple(int(i) for i in ids), source="",
                             verdict=ProofVerdict(verified=False, admissible=False, correct=False,
                                                  status="render-error", errors=(str(exc),)),
                             render_error=str(exc))
        return Candidate(index=index, ids=tuple(int(i) for i in ids), source=source,
                         verdict=verify(source, spec))

    # ── the campaign ────────────────────────────────────────────────────────────────────────────
    def run(self, model: Any, batch: Mapping[str, Any], specs: Sequence[TargetSpec],
            verify: VerifyFn, *, protocol: EvalProtocol = FULL,
            generator: Any = None) -> EvalResult:
        """`protocol.n` samples of every example in `batch`, verified and optionally repaired.

        `specs[b]` describes `batch`'s example `b`. The two are positional rather than joined by
        `decl` because the collate function is what produced both and a join would be an opportunity
        for them to disagree — the failure being a candidate scored against another target's `BASE`,
        which reads as a model that cannot select premises.

        A TEMPERED MULTI-DRAW WITHOUT A GENERATOR IS REFUSED (GAP-M7-005), the refuse-don't-default
        rule's third application after `__post_init__`'s temperature check and `_draw`'s sampler
        check. `_categorical(..., generator=None)` draws from the ambient CPU RNG: no seed is
        recorded anywhere, so the payload cannot be re-derived — and that is not hypothetical, it
        already happened. S16's committed 86/800 is gone from disk because an unseeded re-run
        overwrote its own artifact at a fixed stem, and the on-disk file now reads 83/800. Defaulting
        here would make every future pass@k a number nobody can check twice.

        The generator also decides WHERE the multinomial runs: `_categorical` routes the probability
        tensor to `generator.device`, so a CPU generator (or none) pulls a 6,144 x 16,448 softmax
        back across PCIe every step at ~1.7-2.0 s/call. Build it on the model's device.
        """
        b = int(batch["target"].shape[0])
        if len(specs) != b:
            raise EvalError(f"{len(specs)} specs for a batch of {b}. They are positional: a spec "
                            "joined to the wrong example scores a proof against another target's "
                            "BASE, which reads as a premise-selection failure.")
        if generator is None and protocol.temperature > 0.0 and protocol.n > 1:
            raise EvalError(
                f"{protocol.name}: n = {protocol.n} at temperature {protocol.temperature} with no "
                "`generator`. The draw would come from the ambient CPU RNG, so no seed is recorded "
                "and the result cannot be re-derived — S16's committed 86/800 is already "
                "unrecoverable for exactly this reason (GAP-M7-005). Pass a `torch.Generator` "
                "seeded from the run's `seed`, built on the MODEL's device so the multinomial does "
                "not run on the CPU.")
        # GAP-M7-004, and the ORDER of these two matters. The `repair is None` check must come
        # FIRST, because the test that pins it builds a harness with no repair loop and matches on
        # "repair" — and the ledger records that `d44f29c` shipped a spurious XPASS when
        # `pytest.raises(match="repair")` was satisfied by an unrelated refusal that happened to
        # interpolate `protocol.name = "repair-probe"`. A guard whose test can be satisfied by the
        # wrong guard is not a guard.
        if protocol.repair_rounds and self.repair is None:
            raise EvalError(
                f"{protocol.name}: repair_rounds = {protocol.repair_rounds} and this harness holds "
                "no `repair=`. Until now the rounds were SKIPPED SILENTLY, so §9's C3 repair-yield "
                "diagnostic had no producer and a protocol that asked for four rounds got zero "
                "without saying so — refuse-don't-default, the same rule `_draw` applies to a "
                "sampler whose temperature it cannot set (GAP-M7-004).")
        # AND THERE IS DELIBERATELY NO SECOND REFUSAL FOR A MISSING `localiser=`. That case looks
        # like the same defect and is not: without a localiser every candidate stops at
        # `no-error-position`, which `_repair` RECORDS in `repair_reasons` — so the loop's failure to
        # repair is attributable rather than silent, and
        # `test_a_verifier_that_localises_nothing_makes_the_repair_stop_named_rather_than_silent`
        # asserts exactly that as wanted behaviour. Refusing it would have broken two green tests
        # that document a real outcome, which is how this comment came to exist.
        t0 = time.perf_counter()
        results = [TargetResult(decl=s.decl, protocol=protocol.name, gold_deps=s.gold_deps)
                   for s in specs]
        reasons: dict[str, int] = {}

        for draw in range(protocol.n):
            sampled = self._draw(model, batch, protocol, generator)
            y = sampled.y
            cands = [self._score(y[i].tolist(), specs[i], verify, draw) for i in range(b)]
            # THE TRAJECTORY COLUMNS RIDE ON THE CANDIDATE, and they are attached AFTER `_score`
            # rather than passed into it, because `_repair` calls `_score` again with ids that came
            # from a different trajectory — a repaired candidate's `resolved_at` would be its
            # PRE-repair one, silently. Attaching here means a repaired candidate simply keeps the
            # draw's columns and says so by carrying `repair_rounds > 0` beside them.
            _attach_trajectory(cands, sampled)
            if protocol.repair_rounds:
                cands = self._repair(model, batch, y, specs, cands, verify, reasons)
            for i, cand in enumerate(cands):
                results[i].candidates.append(cand)

        return EvalResult(protocol=protocol, targets=results,
                          wall_s=time.perf_counter() - t0, repair_reasons=reasons)

    def _draw(self, model: Any, batch: Mapping[str, Any], protocol: EvalProtocol,
              generator: Any) -> Any:
        """One reverse trajectory for the whole batch, at the protocol's temperature.

        The sampler's own config is replaced rather than trusted: a `ConfidenceSampler` built with
        `temperature = 0.0` and handed to a protocol with `n = 64` would produce 64 identical
        samples, which is the failure `EvalProtocol.__post_init__` refuses at configuration. Both
        checks exist because the sampler and the protocol are configured in different places.
        """
        _set_temperature(self.sampler, protocol.temperature)
        # THE REPAIR LOOP BUILDS ITS OWN SAMPLER AND IT DEFAULTS TO 0.0 (`repair.py`'s
        # `RepairLoop.__init__`). Without this line a campaign draws its candidates at 0.7 and then
        # "repairs" them deterministically, so every repair round re-denoises to the same tokens and
        # the C3 yield curve is flat for a reason that has nothing to do with C3. Same rule as
        # above, applied to the second sampler nobody remembers exists (GAP-M7-004).
        inner = getattr(self.repair, "sampler", None)
        if inner is not None:
            _set_temperature(inner, protocol.temperature)
        # Returns the whole `Sampled`, not just `y`. It used to return `y` alone, and that is why
        # every committed candidate dump carries the ids and nothing about HOW they were reached —
        # the omission GAP-M3-005 is unable to resolve its own 194 without.
        return self.sampler.sample(model, batch, generator=generator)

    def _repair(self, model: Any, batch: Mapping[str, Any], y: Any, specs: Sequence[TargetSpec],
                cands: list[Candidate], verify: VerifyFn,
                reasons: dict[str, int]) -> list[Candidate]:
        """§6's loop, driven from the verdicts this draw produced.

        The token-space `verify_fn` M3 takes is built here and closes over the specs, so `repair.py`
        still never learns that Lean exists. Every re-verification goes through the SAME injected
        verifier as the first one — a repair round scored by a different verifier would make the
        repair curve a comparison between two definitions of success.
        """
        from scmd.model.repair import Verdict as TokenVerdict

        loc = self.localiser
        spans = [loc.spans(c.source, c.verdict) if (loc and c.source) else [] for c in cands]

        # The loop's first action is to verify the candidate it was handed — which this draw has
        # already verified, to get the spans above. Memoising on the id tuple makes that a lookup
        # rather than a second elaboration of the same proof against the same BASE. At `n = 64` with
        # `r = 4` it is one REPL call per candidate saved, i.e. a fifth of the repair arm's budget.
        #
        # Keyed by `(example, ids)` and not by `ids` alone. Two examples in one batch can decode to
        # the same token sequence — `by simp` is a whole proof — and their BASE sets are different,
        # so a shared key would score one target's proof against another's admissibility. That is
        # the same wrong-join failure `run` refuses positionally, arriving through a cache.
        seen: dict[tuple[int, tuple[int, ...]], Candidate] = {
            (i, c.ids): c for i, c in enumerate(cands)}

        def verify_fn(proof: Any, *, example: int) -> TokenVerdict:
            ids = tuple(int(i) for i in proof.tolist())
            cand = seen.get((example, ids))
            if cand is None:
                cand = self._score(ids, specs[example], verify, cands[example].index)
                seen[(example, ids)] = cand
            cands[example] = cand
            if cand.verified:
                return TokenVerdict(True)
            pos = loc.error_token(cand.source, cand.verdict) if (loc and cand.source) else None
            return TokenVerdict(False, pos, cand.verdict.status or "unverified")

        res = self.repair.run(model, batch, y, spans, verify_fn)
        for i, rec in enumerate(res.records):
            cands[i].repair_rounds = rec.rounds
            cands[i].repair_reason = rec.reason
            reasons[rec.reason] = reasons.get(rec.reason, 0) + 1
        return cands


# ══ the oracle ═══════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class OracleRow:
    """One `(TARGET, BASE, gold proof)` triple, as extracted. No rewriting, no substrate assembly.

    `plan/P7-eval/objective.md`, on the R4 layer: "The 200-fixture oracle for this layer runs on gold
    proofs AS EXTRACTED." The premise names ARE the BASE slot contents here, because the question is
    whether render -> verify is lossless, not whether a randomised name survives elaboration — that
    second question belongs to the deferred substrate layer.
    """

    spec: TargetSpec
    proof_source: str
    has_tactic_proof: bool = True
    #: The declaration's elaborator-reported constant set, where the fixture carries it. `None`
    #: (never an empty set) when the declaration had no tactic spans — the same convention as
    #: `scmd.data.build`, so the oracle exercises the SAME `dep_occurrences` configuration the
    #: corpus is built with rather than a strictly weaker one ([S15]'s configuration-difference
    #: clause in `config/gates.toml`).
    used_constants: tuple[str, ...] | None = None
    #: Deps M1 resolved ambiguously and could not confirm — left as written rather than
    #: rewritten, because Lean disambiguates an overload by elaboration and scope ranking is a
    #: coin flip there ([S15]).
    uncertain: tuple[str, ...] | None = None


@dataclass
class OracleResult:
    """`eval.gold_oracle_pass1`, per failure mode rather than as a bare count.

    Reported by mode because the modes mean opposite things: `inadmissible` says the dependency
    extraction missed a premise the proof names, `incorrect` says the environment or the rendering
    is wrong, and `render-mismatch` says the label round trip itself lost something. A rate of 0.99
    with every failure in one bucket is a single bug, and a bare rate hides that.
    """

    n: int = 0
    n_verified: int = 0
    #: the render half, checked WITHOUT Lean: the pointer-decoded source against `canonical_text`.
    n_render_exact: int = 0
    by_status: dict[str, int] = field(default_factory=dict)
    failures: list[dict[str, Any]] = field(default_factory=list)
    wall_s: float = 0.0

    @property
    def rate(self) -> float:
        return (self.n_verified / self.n) if self.n else 0.0

    @property
    def render_exact_frac(self) -> float:
        return (self.n_render_exact / self.n) if self.n else 0.0

    def as_dict(self) -> dict[str, Any]:
        return {"n": self.n, "n_verified": self.n_verified, "rate": self.rate,
                "n_render_exact": self.n_render_exact,
                "render_exact_frac": self.render_exact_frac,
                "by_status": dict(sorted(self.by_status.items())),
                "failures": self.failures[:15], "wall_s": round(self.wall_s, 1)}


def _gold_ids(row: OracleRow, tokenizer: Any, vocab_size: int) -> tuple[list[int], str]:
    """The gold proof as the model's own label alphabet, and the canonical text it renders back to.

    The whole point of routing the oracle through here rather than handing `proof_source` straight
    to `verify`: a gold proof that verifies as SOURCE proves nothing about the pointer machinery.
    This makes the oracle a joint assertion about `dep_occurrences`, `gold_labels`, `render_proof`
    and `verify` together, which is what "render -> verify is not silently rejecting valid proofs"
    means.

    `canonical_text` and not the raw source is the render target, and that is a fact about mathlib
    rather than a convenience: one premise gets one slot serving every occurrence, and mathlib
    writes the same premise two ways in one proof often enough (`Set.ext` beside a bare `ext`) that
    a label sequence cannot reproduce the source. S5 measured the canonical form at
    `render_exact_frac = 1.0` over the 135,672 blocks that carry a premise.
    """
    from scmd.tok.align import canonical_text, dep_occurrences, gold_labels

    deps = list(row.spec.base_names)
    slots = {d: i for i, d in enumerate(deps)}
    al = dep_occurrences(row.proof_source, deps, used_constants=row.used_constants,
                         stmt_source=row.spec.context.get("stmt_source", ""),
                         uncertain=row.uncertain)
    ids = gold_labels(row.proof_source, al.occurrences, slots, tokenizer, vocab_size,
                      base_names=deps)
    canon = canonical_text(row.proof_source, al.occurrences, deps, slots)
    return ids, canon


def gold_oracle(rows: Sequence[OracleRow], verify: VerifyFn, *, tokenizer: Any, vocab_size: int,
                corrupt: bool = False) -> OracleResult:
    """`[S15]`'s `do_not_proceed_if`, as a function. 1.000 on gold, 0.000 on corrupted gold.

    > "If gold proofs do not verify at 1.000, every pass@k number afterwards measures the harness
    > rather than the model. This is why it is `do_not_proceed_if` and not a threshold with a
    > tolerance." (`plan/P7-eval/objective.md`)

    `corrupt=True` runs the negative half through the SAME path. That matters more than it looks:
    an oracle that cannot fail is not evidence, and the cheapest way to build one is to make the
    verifier permissive, which a positive-only check cannot see.
    """
    out = OracleResult()
    t0 = time.perf_counter()
    for row in rows:
        out.n += 1
        try:
            ids, canon = _gold_ids(row, tokenizer, vocab_size)
            source = render_candidate(ids, row.spec, vocab_size, tokenizer=tokenizer)
        except Exception as exc:  # noqa: BLE001 — a label/render failure IS an oracle failure
            out.by_status["render-error"] = out.by_status.get("render-error", 0) + 1
            out.failures.append({"decl": row.spec.decl, "status": "render-error",
                                 "error": str(exc)[:200]})
            continue
        if source == canon:
            out.n_render_exact += 1
        else:
            out.failures.append({"decl": row.spec.decl, "status": "render-mismatch",
                                 "error": f"{source[:80]!r} != {canon[:80]!r}"})
        if corrupt:
            source = corrupt_proof(source, has_tactic_proof=row.has_tactic_proof)
        v = verify(source, row.spec)
        out.by_status[v.status or ("ok" if v.verified else "?")] = \
            out.by_status.get(v.status or ("ok" if v.verified else "?"), 0) + 1
        if v.verified:
            out.n_verified += 1
        else:
            out.failures.append({"decl": row.spec.decl, "status": v.status,
                                 "outside_base": list(v.outside_base)[:4],
                                 "errors": list(v.errors)[:1]})
    out.wall_s = time.perf_counter() - t0
    return out


#: A name that resolves to nothing in any mathlib environment. Long and ugly on purpose: a short
#: one could collide with a future declaration, and the corrupted-gold arm would then start
#: verifying and report the oracle as broken.
CORRUPTION: Final[str] = "scmd_absurd_nonsense_xyz_not_a_lemma"


def corrupt_proof(source: str, *, has_tactic_proof: bool = True) -> str:
    """A gold proof made wrong, in the way that exercises the verifier rather than the parser.

    A tactic proof gets an extra `exact <unknown>` line: it still PARSES, so the failure is an
    elaboration failure and not a syntax error, which is the failure a sampled proof actually makes.
    A term proof is wrapped so the same is true of it. Corrupting by truncation would fail at the
    parser and would leave "does the elaborator actually run" untested — the exact hole that makes
    a permissive verifier look like a working one.
    """
    if has_tactic_proof:
        return f"{source}\n  exact {CORRUPTION}"
    return f"({source} : _root_.{CORRUPTION})"


# ══ adapters ═════════════════════════════════════════════════════════════════════════════════════
def specs_from_assembled(assembled: Sequence[Any], contexts: Mapping[str, Mapping[str, Any]],
                         *, gold_deps: Mapping[str, Sequence[str]] | None = None
                         ) -> list[TargetSpec]:
    """`scmd.data.assemble.Assembled` -> `TargetSpec`, keeping the two name lists apart.

    `Assembled.names` is slot -> the REAL premise; `Assembled.slot_names` is slot -> the randomised
    name the model reads. Both are carried over. The comment on `Assembled.names` says why it exists
    at all: "evaluation has to decode a pointer back to a name Lean knows".
    """
    out: list[TargetSpec] = []
    for a in assembled:
        gold = tuple(gold_deps.get(a.decl, ())) if gold_deps is not None else \
            tuple(a.names[s] for s in a.slot_of)
        out.append(TargetSpec(decl=a.decl, base_names=tuple(a.names),
                              slot_names=tuple(a.slot_names), gold_deps=gold,
                              context=dict(contexts.get(a.decl, {}))))
    return out


def lean_verifier(*, session: Any, cache: Any, universe: Any, timeout_s: int = 300,
                  localise: bool = False) -> Callable[[str, TargetSpec], ProofVerdict]:
    """The one adapter to M1. Builds `Target` from the spec's context and calls `verify` — no logic.

    `localise=False` by default, and the reason is a price rather than a preference.
    `scmd.lean.verify.Verdict` carries no error position and no tactic spans (see the module
    docstring and GAP-M7-003), so recovering them means elaborating the candidate a SECOND time with
    `all_tactics=True` — one extra REPL round trip per FAILING candidate. Across a 64,000-sample
    campaign whose pass@1 is a few percent that is most of the budget `verify_per_s_min = 8.0`
    exists to protect, so it is opt-in and the repair arm reports `no-error-position` without it.
    """
    from scmd.lean.verify import Target, verify as m1_verify

    def _verify(source: str, spec: TargetSpec) -> ProofVerdict:
        ctx = spec.context
        target = Target(full_name=ctx["full_name"], source_name=ctx["source_name"],
                        module=ctx["module"], stmt_source=ctx["stmt_source"],
                        header=ctx.get("header", ""), prefix_source=ctx.get("prefix_source", ""),
                        opens=tuple(ctx.get("opens", ())),
                        value_sep=ctx.get("value_sep", " := "))
        v = m1_verify(source, target, list(spec.base_names), session=session, cache=cache,
                      universe=universe, timeout_s=timeout_s)
        if not localise or v.verified:
            return ProofVerdict.from_m1(v)
        return ProofVerdict.from_m1(v, **_localise(session, cache, target, source,
                                                   timeout_s=timeout_s))

    return _verify


def _localise(session: Any, cache: Any, target: Any, source: str, *,
              timeout_s: int) -> dict[str, Any]:
    """The second elaboration: recover the first error position and the candidate's tactic spans.

    `render` appends the candidate VERBATIM, so the proof is the last `len(source)` characters of
    the rendered declaration and rebasing is one subtraction. That is the whole reason this can be
    done here rather than inside M1 — but it costs a full extra elaboration, which is why
    `lean_verifier` makes it opt-in and GAP-M7-003 records the field M1 would have to carry for it
    to be free.

    `strict=False` on `tactic_spans`: the strict check is an oracle for OUR offset arithmetic
    against the REPL's own text, and it is the right default for a corpus pass over human proofs.
    Here the input is a sampled proof that may not parse at all, and raising would turn "the model
    wrote something odd" into an exception in the eval loop. A span the REPL and the source disagree
    about is simply not offered to the repair loop.
    """
    from scmd.lean.tactics import tactic_spans

    code = target.render(source)
    base = len(code) - len(source)
    reply = session.run(code, env=cache.env_for(target.header), all_tactics=True,
                        infotree="full", timeout_s=timeout_s)
    if not reply.ok:
        return {}
    pos = reply.first_error_pos()
    out: dict[str, Any] = {}
    if pos is not None:
        from scmd.lean.tactics import LineIndex, Pos

        char = LineIndex(code).offset(Pos(int(pos[0]), int(pos[1]))) - base
        out.update(error_char=(char if 0 <= char < len(source) else None),
                   error_line=int(pos[0]), error_column=int(pos[1]))
    spans = tactic_spans(reply.tactics, code, strict=False)
    out["tactic_spans"] = tuple((s.char_start - base, s.char_end - base, s.depth) for s in spans)
    return out
