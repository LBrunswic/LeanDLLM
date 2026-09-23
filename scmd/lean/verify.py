"""The two-stage verifier: is a candidate proof ADMISSIBLE, and is it CORRECT? (§3, §9)

§3 defines a solution as Lean proof source `π` such that `theorem τ := π` typechecks in `A ∪ B`,
"with every library reference in `π` drawn from `B ∪ A`". Those are two separate claims and they
fail differently, so they are measured separately:

  * ADMISSIBLE — every library name written in `π` is in `BASE` or in the ambient theory. This is
    the claim §9's "verified pass@k" rests on. A proof that typechecks by reaching past `BASE` into
    the other 358,639 Mathlib premises has not solved the task §3 poses; it has solved an easier one.
  * CORRECT — the elaborator accepts it, with no errors and no `sorry`.
  * AXIOMS_OK — `#print axioms` reports nothing outside `AMBIENT_V1.axioms`.

A verdict needs all three; the M1 contract writes it `closed ∧ admissible ∧ axioms_ok`.
`correct ∧ ¬admissible` is the interesting failure and the one that silently inflates a score, which
is why it is a named field rather than an exception.

WHY THE AXIOM CHECK IS NOT REDUNDANT WITH `sorry`
─────────────────────────────────────────────────
`sorryAx` is already caught by `n_sorries`, so the obvious hole is shut without it. `native_decide`
is not: it elaborates cleanly, reports no error, leaves no `sorry`, and closes the goal through
`Lean.ofReduceBool` and `Lean.trustCompiler` — the compiler asserts the answer and the kernel takes
its word. Nothing in the reply distinguishes it from a real proof, and a model that learned to emit
it would score on §9's "verified pass@k" without proving anything. `#print axioms` is the only thing
that sees it, which is why the allowed set is DATA on `AMBIENT_V1` with a digest.

THE TWO STAGES, AND WHICH ONE IS ALLOWED TO BE WRONG
───────────────────────────────────────────────────
Stage 1 is a pure-Python pre-filter: lex `π`, resolve what it names, reject if something outside
`B ∪ A` is cited. It costs microseconds and needs no REPL.
Stage 2 runs the REPL and is authoritative for BOTH claims — the reply carries an infotree, so
admissibility is re-derived from the parser's own `ident` nodes and the elaborator's own `isBinder`
rather than from stage 1's lexer.

The asymmetry is the whole design: stage 1 may *fail to reject*, never *wrongly reject*. A missed
rejection costs one REPL call, because stage 2 then makes the call properly; a wrong rejection is a
false verdict that no later stage ever revisits. Three things make the cheap stage safe in that one
direction, and the gold-proof oracle found all three by scoring human proofs inadmissible against
their own extracted `BASE`:

  * `deps.local_binders` OVER-collects binder names, so a library name it mistakes for a local is
    simply not challenged here.
  * `Atom.dot_on_term` keeps the lexer in step with the parser. `(f x).symm` writes no library name —
    the constant arrives through the term's type — and the parser emits no `ident` node for it, but a
    plain lexer emits `symm`, which resolves to a real root premise.
  * Stage 1 rejects only on names that resolved UNAMBIGUOUSLY. It has no `usedConstants` yet, so for
    a token matching several constants it would be guessing where stage 2 will know: `pow_mem`
    written inside `namespace Submonoid` is root `pow_mem` to the elaborator and `Submonoid.pow_mem`
    to the longest-prefix rule.

Both stages call `deps.resolve_deps` and nothing else, so the rule is written once rather than kept
in step by care. S15's ">= 8 verifications/s at 16 workers" is what stage 1 buys; nothing about the
reported score depends on it.

WHY `sorry` NEEDS ITS OWN CHECK
───────────────────────────────
`ReplResult.clean()` already refuses a reply carrying sorries, and S1's selfcheck asserts a `sorry`
hole is visible. It is re-checked here because a `sorry` proof is the single highest-value cheat
available to a model trained on proof source, and `n_sorries` travels in the verdict so a campaign
can report how often it was attempted rather than only that it failed.

DOT NOTATION ON A LOCAL IS NOT A LIBRARY REFERENCE, AND THAT MUST MATCH `deps.py`
────────────────────────────────────────────────────────────────────────────────
`hp.le` reaches `LT.lt.le` through `hp`'s type, not by naming it. `scmd.lean.deps` excludes that from
the dependency set (§3.1(a), Appendix A4), so `BASE` does not contain `LT.lt.le` — and if this module
counted `hp.le` as a library reference, every gold proof using dot notation would be scored
inadmissible against its own gold `BASE`. The two modules must make the same call, and they do:
both route through `deps.resolve_deps`, so the rule is written once. Measured on a 14-file sample,
that is 8.6% of the kernel-confirmed premises, and the gold-proof oracle is what holds the pair
honest — if the two ever disagree, it drops below 1.0. (That sample's list was never recorded.
Re-derived corpus-wide from the committed artifacts — `tools/measure/dot_on_local_rate.py`, fixture
`tests/fixtures/dot_on_local_rate.json` — the rate is 16,630 / 3,389,082 = 0.49% of kernel-confirmed
premise constants, and no candidate denominator reaches 8.6%; the corpus-wide figure supersedes it.)

The same rule has to hold when the receiver is a TERM rather than a local — `(apply_update … j).symm`
reaches `Eq.symm` through the term's type, exactly as `hp.le` does through `hp`'s. `deps.py` gets
that from the parser for free (no `ident` node) and `Atom.dot_on_term` gets it for the lexer.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Any, Final, Iterable, Sequence

from scmd.lean.ambient import NameUniverse
from scmd.lean.deps import (Atom, Scopes, ident_atoms, is_tactic_head, lean_atoms,
                            local_binders, namespace_of,
                            parse_opens)
from scmd.lean.tactics import LineIndex, Pos, SpanError, tactic_spans

#: What a verdict can be, in the order a campaign cares about.
OK = "ok"
INADMISSIBLE = "inadmissible"
AXIOMS = "axioms"
INCORRECT = "incorrect"
SORRY = "sorry"
ERROR = "error"


def strip_attributes(stmt: str) -> str:
    """Drop leading `@[...]` attribute blocks and doc comments from a declaration's signature.

    WHY THIS IS NOT COSMETIC
    ────────────────────────
    An attribute registers a declaration in one of the library's tables; it says nothing about
    whether a proof is correct, and §3's task is `theorem τ := π` typechecking. Two of them actively
    break re-elaboration, and both are common:

      * `@[to_additive]` DERIVES an additive name from the multiplicative one. `Target.render` renames
        the declaration to `scmd_target`, which has no multiplicative form, so the derived name equals
        the original and Lean errors out — "the generated translated name equals the original name
        `Pi.scmd_target`". Measured on the oracle set: 41 of 200 statements carry `to_additive`.
      * `@[simp]` on a rewritten target adds it to the simp set of everything elaborated afterwards in
        that session, which is a cross-target leak in a cache built to prevent exactly that.

    A sampled proof never carries an attribute either, so stripping also makes the gold path and the
    model path render identically. 95 of 200 gold statements carry at least one.

    Bracket-matched rather than regex'd because an attribute can span lines and contain a doc comment:
    `Mathlib/Algebra/Group/Action/Pi.lean` has `@[to_additive /-- … `Π i, α i` … -/]`, whose `]` is
    inside prose a non-nesting scan stops at.
    """
    s = stmt
    while True:
        i = 0
        while i < len(s) and s[i].isspace():
            i += 1
        if s.startswith("/--", i):
            j = s.find("-/", i + 3)
            if j < 0:
                return s
            s = s[j + 2:]
            continue
        if not s.startswith("@[", i):
            return s.lstrip()
        depth, k, n = 0, i + 1, len(s)
        while k < n:
            c = s[k]
            if c == '"':
                k += 1
                while k < n and s[k] != '"':
                    k += 2 if s[k] == "\\" else 1
            elif s.startswith("/-", k):
                end = s.find("-/", k + 2)
                k = (end + 1) if end >= 0 else n
            elif c == "[":
                depth += 1
            elif c == "]":
                depth -= 1
                if depth == 0:
                    s = s[k + 1:]
                    break
            k += 1
        else:
            return s.lstrip()


@dataclass(frozen=True)
class Target:
    """The theorem being proved, as the verifier needs it."""

    full_name: str
    source_name: str
    module: str
    #: The signature, `:=` stripped — `Decl.stmt_source`.
    stmt_source: str
    #: The file's source above this declaration, establishing the environment it was written
    #: in. See `env_cache.declaration_context`.
    header: str = ""
    #: `set_option … in` / `open … in` wrapping this declaration. MUST be re-emitted (S2).
    prefix_source: str = ""
    #: What separates the signature from the value in the source — `Decl.value_sep`. Usually ` := `,
    #: but `=>` for an equation-compiler alternative or a structure field and `<|` for a piped value.
    value_sep: str = " := "
    opens: tuple[str, ...] = ()

    def scopes(self) -> Scopes:
        return Scopes(namespace=namespace_of(self.full_name, self.source_name),
                      opens=tuple(self.opens) + parse_opens(self.prefix_source),
                      module=self.module)

    def render(self, proof: str) -> str:
        """The exact source the REPL is asked to elaborate.

        The declaration's LAST name component is replaced by `scmd_target`, and any namespace written
        into the name is kept. In a header environment the real name is not taken, so this is not
        about collisions — it is about `BASE`-shuffle and opaque-name ablations (§9) meaning the same
        thing here as they do there, and about a proof being unable to close its goal by citing the
        theorem it is proving.

        KEEPING THE WRITTEN PREFIX IS NOT COSMETIC
        ──────────────────────────────────────────
        Lean opens the namespace a dotted declaration name introduces, for the body of that
        declaration: `theorem Foo.b : True := a` resolves `a` to `Foo.a`, while `theorem b2` does not.
        So renaming `Height.iSup_fun_eq_max` to a bare `scmd_target` moves the proof out of namespace
        `Height`, and its `exact (max_eq_iSup ..).symm` stops resolving — measured, 5 of 200 gold
        proofs failed that way with `Unknown identifier`, in files that have no `namespace` command at
        all. `Height.scmd_target` keeps the scope and still cannot be cited by the proof.
        """
        prefix = (self.prefix_source.strip() + "\n") if self.prefix_source.strip() else ""
        stmt = strip_attributes(self.stmt_source).strip()
        # `stmt_source` starts at the declaration keyword; swap the LAST name component for a fixed
        # one, keeping any namespace the name itself introduces.
        for kw in ("theorem", "lemma"):
            token = kw + " "
            i = stmt.find(token)
            if i >= 0:
                j = i + len(token)
                k = j
                while k < len(stmt) and not stmt[k].isspace() and stmt[k] not in "(:{[":
                    k += 1
                head, _, last = stmt[j:k].rpartition(".")
                stmt = stmt[:j] + (f"{head}.scmd_target" if last and head else "scmd_target") + stmt[k:]
                break
        # RE-EMIT THE SEPARATOR THE SOURCE USED, which is not always `:=` — see `Decl.value_sep`.
        # A hardcoded ` := ` corrupts every declaration whose value sits under `=>` or `<|`, and the
        # corruption reads as `unexpected token ':='; expected term`, i.e. as a bad proof.
        return f"{prefix}{stmt}{self.value_sep}{proof}"


#: How much of a Lean message body `diagnostics` keeps.
#:
#: `errors`'s own bound is 300 and it stays 300, because it is what every committed verdict JSONL
#: was written with. But 300 truncates mid-sentence on exactly the messages that carry information:
#: `unsolved goals` prints the goal state, which is routinely longer than that. A partial-state
#: campaign reads those bodies, so the structured copy keeps more of them.
MAX_MESSAGE_CHARS: Final[int] = 2000


@dataclass(frozen=True)
class LeanDiagnostic:
    """One Lean message, with the position `errors` throws away. GAP-M7-003.

    `char` is PROOF-relative — offsets into the candidate, not into the rendered declaration —
    because every consumer compares it against something in the candidate's own coordinates (a
    hole, a tactic span, a token). It is -1 when Lean reported a position the rendered source
    cannot place, which happens and must not be confused with offset 0.
    """

    severity: str
    line: int
    column: int
    #: -1 when Lean reported no `endPos`. `Message.endPos` is `Option Pos` in the pinned REPL.
    end_line: int
    end_column: int
    char: int
    data: str

    def as_dict(self) -> dict[str, Any]:
        return {"severity": self.severity, "line": self.line, "column": self.column,
                "end_line": self.end_line, "end_column": self.end_column, "char": self.char,
                "data": self.data}


@dataclass(frozen=True)
class LeanHole:
    """A `sorry` the elaborator REACHED, and the goal state standing at it.

    The richest thing a partial-state check returns, and it costs nothing: `verify()` already reads
    `len(reply.sorries)` and discards the payload. `proof_state` is the REPL's own handle — a later
    `ProofStep` can run a tactic at exactly this state, within the same session.

    NOTE `len(holes)` IS A LOWER BOUND ON THE HOLES RENDERED. The pinned REPL drops a term-mode
    `sorry` with no expected type, and `pos`/`endPos` are omitted from the JSON when the line is 0.
    A caller that injected `n` holes and got back fewer has learned something (most often that the
    block failed to parse), not suffered an error.
    """

    line: int
    column: int
    end_line: int
    end_column: int
    char: int
    goal: str
    proof_state: int | None

    def as_dict(self) -> dict[str, Any]:
        return {"line": self.line, "column": self.column, "end_line": self.end_line,
                "end_column": self.end_column, "char": self.char, "goal": self.goal,
                "proof_state": self.proof_state}


@dataclass(frozen=True)
class Verdict:
    """Both §3 claims, plus what it took to decide them."""

    status: str
    admissible: bool
    correct: bool
    #: Library names written in the candidate that are premises but NOT in `BASE`. The evidence
    #: behind `admissible = False`, and empty whenever it is True.
    outside_base: tuple[str, ...] = ()
    n_sorries: int = 0
    errors: tuple[str, ...] = ()
    #: `#print axioms` came back inside `AMBIENT_V1.axioms`. The third §3 conjunct.
    axioms_ok: bool = True
    #: The axioms the proof rests on that `AMBIENT_V1.axioms` does not allow. Evidence for the above.
    extra_axioms: tuple[str, ...] = ()
    #: `stage1` when rejected without the REPL, `stage2` otherwise. Only a speed statistic.
    decided_at: str = "stage2"
    elapsed_s: float = 0.0
    #: GAP-M7-003. Every message the REPL returned, positions kept. Empty on a stage-1 rejection
    #: and on an infrastructure failure, because in neither case did Lean produce diagnostics.
    diagnostics: tuple[LeanDiagnostic, ...] = ()
    #: Every `sorry` the elaborator reached, with its goal state.
    holes: tuple[LeanHole, ...] = ()
    #: `(char_start, char_end)` per tactic, PROOF-relative. Free: `all_tactics=True` is already
    #: requested, and `reply.tactics` is already consumed for `usedConstants`.
    tactic_char_spans: tuple[tuple[int, int], ...] = ()

    @property
    def verified(self) -> bool:
        """The only thing §9 may count as a success: `closed ∧ admissible ∧ axioms_ok` (M1 contract).

        `correct` is the `closed` half — the elaborator accepted it with no errors and no `sorry`.
        `axioms_ok` is not implied by it: `native_decide` elaborates cleanly, reports no error and
        leaves no `sorry`, and discharges the goal through `Lean.ofReduceBool` and
        `Lean.trustCompiler` instead of through the kernel. Only `#print axioms` sees that.
        """
        return self.admissible and self.correct and self.axioms_ok

    @property
    def n_errors(self) -> int:
        """Error-severity diagnostics. NOT `len(errors)` — that tuple is also used for
        infrastructure failures, which are ours rather than the candidate's."""
        return sum(1 for d in self.diagnostics if d.severity == "error")

    @property
    def first_error_char(self) -> int | None:
        """Proof-relative offset of the first placeable error, in Lean's own order.

        `None` when there is no error or none could be placed. The doom predicate compares this
        against a hole position, so an unplaceable error must read as "no evidence" rather than as
        offset 0 — which is why -1 is filtered here instead of being passed on.
        """
        for d in self.diagnostics:
            if d.severity == "error" and d.char >= 0:
                return d.char
        return None

    def as_dict(self) -> dict[str, Any]:
        return {"status": self.status, "admissible": self.admissible, "correct": self.correct,
                "axioms_ok": self.axioms_ok, "extra_axioms": list(self.extra_axioms),
                "verified": self.verified, "outside_base": list(self.outside_base),
                "n_sorries": self.n_sorries, "errors": list(self.errors)[:3],
                "decided_at": self.decided_at, "elapsed_s": round(self.elapsed_s, 4)}


def _resolve(atoms: Sequence[Atom], target: Target, universe: NameUniverse,
             binders: Iterable[str], used_constants: Iterable[str] = ()) -> Any:
    """Premises a candidate NAMES, decided by `deps.resolve_deps` and nothing else.

    THE ONE RESOLVER, AND WHY A SECOND ONE IS A BUG BY CONSTRUCTION
    ──────────────────────────────────────────────────────────────
    An earlier version of this walked the atoms itself, calling `resolve` per token. It looked
    equivalent and was not: `resolve_deps` passes the elaborator's own `usedConstants` as `prefer`,
    so an ambiguous token resolves to the constant Lean actually used, while this loop resolved by
    the longest-namespace-prefix rule alone. Measured on the gold set, `pow_mem` written inside
    `namespace Submonoid` became `Submonoid.pow_mem` here and root `pow_mem` in `deps.py`, and the
    human proof was reported inadmissible against its own extracted `BASE` — a disagreement about
    naming dressed up as a missing premise. Two resolvers cannot be kept in step by care; there is
    one now, and this is a thin wrapper over it.
    """
    from scmd.lean.deps import resolve_deps

    return resolve_deps(full_name=target.full_name, source_name=target.source_name,
                        module=target.module, atoms=atoms, universe=universe, opens=target.opens,
                        prefix_source=target.prefix_source, used_constants=used_constants,
                        extra_binders=binders)


def _is_tactic_mode(proof: str) -> bool:
    """Is this candidate a TACTIC block? Only there can a word stand in tactic-head position."""
    return proof.lstrip().startswith("by")


#: GAP-M1-006's repair. `True` defers a `where`-clause field head; **it is ON since S32**.
#:
#: WHY IT WAS OFF, kept because the reasoning was right and its premise is what expired. `admissibility`
#: decides `admissible`, so a change here changes what pass@1 counts, and `[S17]`'s two arms had to
#: be scored under ONE verifier or the comparison would measure the rule as well as the model. The
#: SCMD arm's pass@1 was in flight when the repair landed (2026-08-07), so flipping then would have
#: unmatched the pair in exactly the way `plan/P8-gate/caveats.md` §20 forbids for samplers.
#:
#: WHY IT IS ON NOW. Three conditions, all met and each checkable:
#:   1. **R4 IS RETIRED** (executive decision 2026-08-11, `config/gates.toml` pre-registration row
#:      16). There is no matched pair left to unmatch: the campaign was cancelled mid-flight and the
#:      gate claims nothing. That is the premise above expiring, and the ledger records it.
#:   2. The successor condition — "a post-S21 commit" — is met: corpus_v3 froze at `fe2ef82`/`1113108`.
#:   3. corpus_v4 IS THE FIRST CORPUS BUILT UNDER IT. Turning it on between two corpora is the only
#:      moment at which it costs no comparison, and `deps_v4` needs it: GAP-RUNS-009's pre-flight
#:      refuses at 0.9637 and 4 of its 7 failures are this mechanism.
#:
#: WHAT IT COSTS, RE-MEASURED at S32 rather than quoted (`tools/measure/field_head_floor.py`, all
#: 135,699 eligible rows of corpus_v2, 44 s): `deps_removed_floor` 0.907582 -> 0.907479, **14 rows,
#: Δ −0.000103** — reproducing 2026-08-07's figure to the digit. The variant keying only on the
#: proof text costs 371 rows (Δ −0.002734) and fixes nothing extra, which is why `_field_head_span`
#: requires `where` in the STATEMENT. `deps_removed_floor` is not a `gates.toml` threshold; no such
#: key exists. For scale, the non-theorem filter GAP-RUNS-008 refused moved 7,123 rows.
#:
#: AND IT DOES NOT REACH 1.000 ALONE, which the escalation document expected and the run refuted:
#: the pre-flight goes 0.9637 -> **0.9845**, not to 1.0, because a third mechanism (leading-dot
#: resolution against the expected type) accounts for 2 of the 7 and has no repair. That residue is
#: handled by SCREENING the population rather than by another rule — `doc/deps-v4-escalation.md`
#: §12.3 and the S32 gold-oracle screen.
FIELD_HEAD_RULE: bool = True

#: An identifier that OPENS the proof text and is followed, after optional parameters, by `:=` —
#: the head of a `where`-clause FIELD DEFINITION, which is a binding occurrence and not a citation.
_FIELD_HEAD = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_'!?]*)(?:[ \t]+[^:=\n][^\n]*?)?[ \t]*:=")

#: Words that open a TERM or a TACTIC and merely happen to be followed by `:=`. Without them the
#: rule eats `let x := e` and `have h := e`; measured, that mistake tripled the shape's apparent
#: corpus rate (16.63% against the corrected 11.22% on the instance population).
_FIELD_HEAD_KEYWORDS: frozenset[str] = frozenset({
    "let", "have", "show", "suffices", "fun", "by", "calc", "match", "if", "then", "else", "do",
    "open", "set", "obtain", "rcases", "rintro", "refine", "exact", "intro", "intros", "apply",
    "simp", "cases", "induction", "conv", "with", "where", "return", "try", "first", "repeat",
})


def _field_head_span(proof: str, stmt_source: str) -> tuple[int, int] | None:
    """`(start, end)` of the field LABEL this stage must not challenge, or None. GAP-M1-006.

    `where` in the statement is REQUIRED, and that condition is measured rather than stylistic: it
    is the difference between 559 rows carrying the shape and 1,337, and between 14 rows losing
    R1's floor and 371 (`tools/measure/field_head_floor.py`). Both observed failures are inside the
    narrow set, so the wider rule buys nothing and costs 27x more floor.
    """
    if not FIELD_HEAD_RULE or "where" not in stmt_source:
        return None
    m = _FIELD_HEAD.match(proof)
    if m is None or m.group(1) in _FIELD_HEAD_KEYWORDS:
        return None
    return m.start(1), m.end(1)


def _challengeable(atoms: Sequence[Atom], text: str, *, tactic_mode: bool,
                   stmt_source: str = "") -> list[Atom]:
    """The atoms this verifier is willing to REJECT on. Never a rewrite — only a challenge.

    A `where`-clause FIELD HEAD is deferred for the same reason as a tactic head, and it is the
    same leak a third time (GAP-M1-006, found by GAP-RUNS-009's pre-flight). In a `where`-style
    declaration S2 records the field body as the proof, so `proof_source` opens
    `<field> <args> := <value>` — and the label is a binder, not a citation. `deps_one` already
    agrees: it resolves atoms from the INFOTREE, where a field label produces no `TermInfo` node,
    so the extracted `deps` are empty and correct while this stage challenged the label and scored
    gold proofs inadmissible against their own `BASE`. There is one resolver by design, so the
    divergence was never in `_resolve` — it was in which ATOMS reach it.

    `stmt_source` defaults to empty so a caller that has no statement gets today's behaviour rather
    than a silent widening; `admissibility` always passes it.

    NOT MIRRORED IN `scmd.tok.align` YET, deliberately: `_is_binding_before_assign` misses the same
    shape (it anchors on `(`/`{`/`,` before and `:=` immediately after), but `dep_occurrences`
    builds POINTER LABELS, so changing it changes the corpus — it rides GAP-RUNS-009's Phase 2
    rebuild, not this commit.

    A single word at a tactic head is deferred: `trans ⨅ (y), …` lexes an atom that resolves
    unambiguously to the root premise `trans`, and rejecting on it scored three GOLD proofs
    inadmissible against their own BASE ([S15]). S3's rule for this stage is that it may only
    reject what it can justify, and a keyword-position word is not justification.

    `tactic_mode` is what keeps that from eating the other side, and it was measured too: the whole
    proof of `Finset.lcm_dvd` is `lcm_dvd_iff.2`, a TERM whose single atom sits at offset 0 — a
    "head" by any positional test — and deferring it left the candidate citing nothing, so an
    EMPTIED base looked admissible and R1's floor broke. A term proof has no tactic head, so the
    defer does not apply to one. Dotted atoms are exempt in both modes: a tactic head is never a
    dotted name.
    """
    head = _field_head_span(text, stmt_source)
    keep = list(atoms) if not tactic_mode else [
        a for a in atoms
        if "." in a.text or not is_tactic_head(text, a.char_start, paren_heads=False)]
    if head is None:
        return keep
    lo, hi = head
    return [a for a in keep if not (a.char_start == lo and a.char_end == hi)]


def admissibility(proof: str, target: Target, base: Iterable[str],
                  universe: NameUniverse) -> tuple[bool, tuple[str, ...]]:
    """STAGE 1. Cheap, no REPL, and allowed to be wrong only by being too permissive.

    Returns `(admissible, outside_base)`.

    THE TWO WAYS THIS STAGE USED TO REJECT WHAT IT COULD NOT JUSTIFY
    ───────────────────────────────────────────────────────────────
    The module docstring's asymmetry — over-collecting binders makes stage 1 *fail to reject*, never
    *wrongly reject* — was true of binders and false of everything else. The gold oracle found both
    leaks, each as a human proof reported inadmissible against its own extracted `BASE`:

      * `(apply_update … j).symm`. The lexer emitted `symm`, which resolves to a real root premise;
        the parser emits no `ident` node there at all, because the constant arrives through the
        preceding term's type. Fixed in the lexer (`Atom.dot_on_term`), so the two agree at the
        token level rather than being reconciled here.
      * `pow_mem` written inside `namespace Submonoid`. Stage 2 has the elaborator's `usedConstants`
        and resolves it to root `pow_mem`; stage 1 has no elaboration yet, so the longest-prefix rule
        gives `Submonoid.pow_mem`. Both name real constants and neither rule is wrong — the token is
        genuinely ambiguous without the elaborator.

    So stage 1 now rejects only on names that resolved UNAMBIGUOUSLY. Everything else is deferred to
    stage 2, at a cost of one REPL call, which is the trade the whole design is built on.

    A third leak of the same class, found by [S15]'s re-measurement: a single word AT A TACTIC
    HEAD. `trans ⨅ (y), …` lexes an atom `trans`, which resolves — unambiguously! — to the root
    premise `trans`, and stage 1 rejected three gold proofs for citing a constant they never
    reference: the word is the TACTIC. Ambiguity was the wrong lens; the atom is not ambiguous,
    it is not a term at all, and stage 1 cannot know which without parsing. Deferred by position
    (`is_tactic_head`), dotted atoms exempt — a tactic head is never a dotted name.
    """
    binders = local_binders(target.stmt_source, proof)
    atoms = _challengeable(lean_atoms(proof), proof, tactic_mode=_is_tactic_mode(proof),
                           stmt_source=target.stmt_source)
    r = _resolve(atoms, target, universe, binders)
    outside = tuple(sorted((set(r.deps) - set(r.ambiguous)) - set(base)))
    return (not outside), outside


#: What `#print axioms X` prints when a declaration rests on nothing at all.
_NO_AXIOMS = "does not depend on any axioms"


def _axioms_ok(session: Any, target: Target, env: int | None, universe: NameUniverse, *,
               timeout_s: int) -> tuple[bool, tuple[str, ...]]:
    """`#print axioms` on the rendered target, parsed against `AMBIENT_V1.axioms`.

    `env` is the REPLY's env, not the header env. The header environment is the one the declaration
    was elaborated *against* and does not contain it; asking there gets `unknown identifier` and —
    because an unusable reply is deliberately non-committal — a silent pass. Measured: with the
    header env passed by mistake, the `native_decide` test reported `axioms_ok = True` in 0.18 s,
    which is the check not running rather than the check succeeding.

    A failure to ASK is not a failure of the proof, and the two must not be conflated — an unusable
    reply returns `(True, ())` and leaves the verdict to the other two conjuncts, because reporting a
    correct admissible proof as axiom-violating on a REPL hiccup would be a false negative in the
    direction that costs the score. The `native_decide` test in the lean tier is what proves the
    check actually fires.
    """
    from scmd.lean.ambient import AMBIENT_V1

    del universe
    if env is None:
        return True, ()
    name = _rendered_name(target)
    reply = session.run(f"#print axioms {name}", env=env, timeout_s=timeout_s)
    if not reply.ok or reply.errors:
        return True, ()
    text = " ".join(str(m.get("data") or "") for m in reply.messages)
    if not text.strip():
        return True, ()
    if _NO_AXIOMS in text:
        return True, ()
    head, _, listed = text.partition("depends on axioms:")
    del head
    found = [tok.strip().strip(".,[]") for tok in listed.replace("\n", " ").split(",")]
    extra = tuple(sorted({f for f in found if f and f not in AMBIENT_V1.axioms}))
    return (not extra), extra


def _rendered_name(target: Target) -> str:
    """The name `Target.render` gives the declaration: the written name with its last part swapped."""
    head, _, last = target.source_name.rpartition(".")
    return f"{head}.scmd_target" if last and head else "scmd_target"


def _char(idx: LineIndex, d: dict[str, Any], proof_start: int, key: str) -> int:
    """A REPL `Pos` -> a PROOF-relative offset, or -1 if it cannot be placed.

    -1 and not `None`, and not a raise: a message whose position the rendered source cannot resolve
    is a fact about a candidate that broke the parser, which is the common case here and not an
    error in us. `SpanError` is caught for the same reason `decode` does not raise on garbage.
    """
    pos = d.get(key)
    if not isinstance(pos, dict) or "line" not in pos:
        return -1
    try:
        return idx.offset(Pos.from_json(pos)) - proof_start
    except (SpanError, ValueError, KeyError, TypeError):
        return -1


def _diagnostics(reply: Any, idx: LineIndex, proof_start: int) -> tuple[LeanDiagnostic, ...]:
    """Every message, positions kept. GAP-M7-003's first half.

    Over ALL messages rather than `reply.errors`, because a partial state's warnings are
    informative — an unused-variable warning is how a hypothesis-style slot that the proof ignored
    announces itself — and filtering here would make that unrecoverable downstream.
    """
    return tuple(
        LeanDiagnostic(
            severity=str(m.get("severity", "error")),
            line=int((m.get("pos") or {}).get("line", -1)),
            column=int((m.get("pos") or {}).get("column", -1)),
            end_line=int((m.get("endPos") or {}).get("line", -1)),
            end_column=int((m.get("endPos") or {}).get("column", -1)),
            char=_char(idx, m, proof_start, "pos"),
            data=str(m.get("data"))[:MAX_MESSAGE_CHARS],
        )
        for m in reply.messages)


def _holes(reply: Any, idx: LineIndex, proof_start: int) -> tuple[LeanHole, ...]:
    """Every reached `sorry` with its goal state. GAP-M7-003's second half, and the expensive
    information this whole change exists to stop discarding."""
    return tuple(
        LeanHole(
            line=int((s_.get("pos") or {}).get("line", -1)),
            column=int((s_.get("pos") or {}).get("column", -1)),
            end_line=int((s_.get("endPos") or {}).get("line", -1)),
            end_column=int((s_.get("endPos") or {}).get("column", -1)),
            char=_char(idx, s_, proof_start, "pos"),
            goal=str(s_.get("goal", ""))[:MAX_MESSAGE_CHARS],
            proof_state=(int(s_["proofState"]) if s_.get("proofState") is not None else None),
        )
        for s_ in reply.sorries)


def verify(proof: str, target: Target, base: Sequence[str], *, session: Any, cache: Any,
           universe: NameUniverse, timeout_s: int = 300,
           skip_stage1: bool = False, check_axioms: bool = True) -> Verdict:
    """Both stages. `cache` is an `EnvCache` bound to `session`.

    A stage-1 rejection returns without touching the REPL. Everything else is decided by the
    elaborator, including a second, authoritative admissibility check taken from the infotree — so
    `skip_stage1=True` changes the cost of a verdict and never its content, which is what
    `test_stage1_never_changes_a_verdict` asserts over the fixture set.
    """
    t0 = time.perf_counter()
    base_set = list(dict.fromkeys(base))

    if not skip_stage1:
        ok, outside = admissibility(proof, target, base_set, universe)
        if not ok:
            return Verdict(status=INADMISSIBLE, admissible=False, correct=False,
                           outside_base=outside, decided_at="stage1",
                           elapsed_s=time.perf_counter() - t0)

    code = target.render(proof)
    try:
        env = cache.env_for(target.header)
    except Exception as exc:  # noqa: BLE001 — a broken header is ours, not the candidate's
        return Verdict(status=ERROR, admissible=False, correct=False,
                       errors=(f"header env: {exc}",), elapsed_s=time.perf_counter() - t0)

    # `all_tactics=True` for `usedConstants`: that is what lets stage 2 resolve an ambiguous token to
    # the constant the elaborator actually used, exactly as `deps.py` does when it extracts `BASE`.
    reply = session.run(code, env=env, all_tactics=True, infotree="full", timeout_s=timeout_s)
    if not reply.ok:
        return Verdict(status=ERROR, admissible=False, correct=False,
                       errors=(f"{reply.outcome.value}: {(reply.error or '')[:200]}",),
                       elapsed_s=time.perf_counter() - t0)

    n_sorries = len(reply.sorries)
    errs = tuple(str(m.get("data"))[:300] for m in reply.errors)
    correct = bool(reply.clean())

    # THE THIRD CONJUNCT. One extra command, and only when there is something to check: a proof the
    # elaborator rejected has no axioms to report, and asking would spend a REPL round trip per
    # failed sample across a 64,000-sample campaign.
    axioms_ok, extra = True, ()
    if correct and not n_sorries and check_axioms:
        axioms_ok, extra = _axioms_ok(session, target, reply.env, universe, timeout_s=timeout_s)

    # STAGE 2's admissibility, from the parser rather than from the lexer, over THE PROOF ONLY.
    #
    # `render` appends the candidate verbatim, so the proof is the last `len(proof)` characters and
    # the statement and any `set_option … in` prefix sit before it. Both come from TARGET, not from
    # the candidate, so nothing the candidate controls is outside this window.
    #
    # An earlier version took the whole rendered text and subtracted the names the LEXER found in
    # `stmt_source`. That is the same asymmetry `local_binders` is documented as safe against in one
    # direction only, pointed the other way: `cited` came from the elaborator, `stmt_cited` from an
    # over-collecting scan, so every name the scan wrongly called a binder survived the subtraction
    # and landed in `outside_base`. Measured, it scored the oracle at 0.065 with `AlexDisc.coe_of`
    # (`:= rfl`, no deps) reported as citing `TopologicalSpace` and `AlexandrovDiscrete` — both from
    # its own instance binders. Comparing one source against itself removes the class entirely.
    proof_start = len(code) - len(proof)
    idx = LineIndex(code)
    used = {c for t in reply.tactics for c in (t.get("usedConstants") or ())}
    atoms, _n_macro = ident_atoms(reply.infotree, code, idx,
                                  char_start=proof_start, char_end=len(code))
    # A single-word atom AT A TACTIC HEAD is deferred, and the asymmetry with extraction is
    # deliberate. [S15]'s re-measurement caught the shape: elaborating a declaration in isolation
    # emits `TermInfo` ident nodes the whole-file elaboration does not — `trans ⨅ (y), …` produced
    # a node for the TACTIC word `trans`, which resolves to the root premise `trans` and rejected
    # a gold proof for citing a constant its extraction never saw. S3's rule for this stage is
    # that it may only reject what it can justify, and a keyword-position atom that only ONE
    # elaboration context reports is not justification. Extraction keeps such atoms (an extra
    # BASE entry is harmless); the verifier defers on them (a phantom `outside_base` kills a
    # correct proof). Dotted atoms are exempt — a tactic head is never a dotted name.
    atoms = _challengeable(atoms, code, tactic_mode=_is_tactic_mode(proof))
    if atoms:
        # The statement's binders are in scope inside the proof but are not in the proof's own atom
        # window, so the elaborator has to name them here too — `theorem foo (map_mul : …) := map_mul`
        # cites nothing, and only `isBinder` over the statement range can say so.
        stmt_atoms, _ = ident_atoms(reply.infotree, code, idx, char_start=0, char_end=proof_start)
        cited = set(_resolve(atoms, target, universe,
                             {a.text for a in stmt_atoms if a.is_binder}, used).deps)
    else:
        # No infotree (a candidate that does not parse at all elaborates nothing). Fall back to the
        # lexer so a syntactically broken proof cannot be reported admissible by default.
        fallback = _challengeable(lean_atoms(proof), proof,
                                  tactic_mode=_is_tactic_mode(proof))
        cited = set(_resolve(fallback, target, universe,
                             local_binders(target.stmt_source, proof), used).deps)
    outside = tuple(sorted(cited - set(base_set)))
    admissible = not outside

    if not admissible:
        status = INADMISSIBLE
    elif n_sorries:
        status = SORRY
    elif not axioms_ok:
        status = AXIOMS
    elif correct:
        status = OK
    else:
        status = INCORRECT
    # GAP-M7-003: `idx` and `proof_start` are already built above for the admissibility window, and
    # `reply` already carries every position, goal and tactic span because `all_tactics=True` and
    # `infotree="full"` were already requested. None of this costs a second REPL round trip — which
    # is the whole finding: `scmd.eval.harness._localise` re-issues the IDENTICAL command to
    # recover a subset of it.
    try:
        spans = tuple((t.char_start - proof_start, t.char_end - proof_start)
                      for t in tactic_spans(reply.tactics, code, index=idx, strict=False))
    except (SpanError, ValueError, KeyError, TypeError):
        spans = ()
    return Verdict(status=status, admissible=admissible, correct=correct and not n_sorries,
                   axioms_ok=axioms_ok, extra_axioms=extra,
                   outside_base=outside, n_sorries=n_sorries, errors=errs,
                   diagnostics=_diagnostics(reply, idx, proof_start),
                   holes=_holes(reply, idx, proof_start),
                   tactic_char_spans=spans,
                   elapsed_s=time.perf_counter() - t0)
