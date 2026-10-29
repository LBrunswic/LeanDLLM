"""Token↔character alignment: tactic spans for masking, premise occurrences for pointers.

TWO ALIGNMENTS, AND THEY ARE NOT THE SAME PROBLEM
─────────────────────────────────────────────────
**Tactic spans** (§6's masking granularity) start at a word boundary essentially always — a tactic
begins a line or follows `<;>`, `·`, `;`. So they mostly land on token boundaries already, and
`align_spans` measures how often "mostly" is, because the residue has to fall back to plain token
masking and be *counted* rather than silently masked wrong.

**Premise occurrences** (§5.3's pointers) do not. `simp only [Set.mem_setOf]` tokenises as
`▁[Set.mem` + `_setOf]` — the name shares its first token with the bracket and its last with the
closing one. There is no token subsequence that is the premise. So a pointer label cannot be made
by *substituting* into a tokenisation; the proof has to be tokenised in SEGMENTS around the
occurrences, which is what `gold_labels` does. Measured on the corpus, that is the common case and
not an edge one, so a design that assumed substitution would have failed on most proofs.

WHAT `base_names[k]` HOLDS, AND WHY IT IS THE WRITTEN TOKEN
───────────────────────────────────────────────────────────
`render_proof` splices `base_names[k]` verbatim, so for the render to reproduce the source it must
be the text that was *written*: `mem_setOf` where the source wrote `mem_setOf` under an `open Set`,
not the resolved `Set.mem_setOf`. The two differ often enough to matter and the rate is reported
(`tok.dep_written_full_frac`), because §5.3 presents BASE slots by full name and S6 has to decide
whether the model emits the written form or the resolved one. S5 measures the size of that choice;
it does not make it.

WHAT THIS MODULE REFUSES TO DECIDE
──────────────────────────────────
Which atom resolved to which premise is M1's judgement, made against the real environment. Redoing
it here from a name table would be a second resolver that can disagree with the first. So
`dep_occurrences` does the only thing a text module honestly can — it matches a written atom to a
dep when the dep IS that atom or ends with `.` + that atom — and it reports every atom that matches
two or more deps as ambiguous rather than picking one. On the corpus that residue is small and it
is a count, not a silence.

AN IDENTIFIER IS NOT ALWAYS A TERM (GAP-M4-001)
───────────────────────────────────────────────
A fully-qualified name always resolves in TERM position, and only there. In

    induction hx using Submonoid.closure_induction with
    | one => use 0; simp

`one` is a case-alternative LABEL: rewriting it to `Submonoid.one` makes Lean answer `Invalid
alternative name`. Structure-instance fields and named arguments (`(h := …)`) have the same shape.
A tactic keyword AT A TACTIC HEAD is the cheapest case of the same defect: a dep is matched by any
dotted suffix, so `Finset.induction` is matched by the bare word `induction` — and `induction`
heading a tactic is the TACTIC, not a term. Rewritten, `induction s using Finset.induction with`
becomes `Finset.induction s using ...`, and an unknown tactic is a PARSE error no `first`
combinator can catch (S7's lesson; `[S15]`'s failure 1 of 3). The guard is
`scmd.lean.ambient.NON_IDENTIFIER_TOKENS` — the set `resolve_deps` already skips — AND the head
position, never membership alone: `ext` and `congr` are tactic keywords that are ALSO the written
form of real premises in term position (`exact ext h` beside `refine Set.ext ?_` is this module's
own documented-common shape), and demoting those would break §5.3's canonicalisation corpus-wide.
`is_tactic_head` (scmd.lean.deps) decides lexically — start of line, or directly after `;`/`<;>`/`·`/`=>`/an
alternative `|`/`(`/`{`/a tactic-combinator word — and its conservative direction is to DEMOTE
(an unrewritten occurrence is elaboration-safe; a keyword rewritten into tactic-head position is a
parse error). Measured over the fixture `[S15]` fired on (2026-08-03): 602 occurrences, exactly 1
keyword-shaped, and it is the one at a head — the guard's collateral there was zero, and
corpus-wide it is a count (`non_term`), never a silence. That target is pinned in
`tests/fixtures/oracle_regressions.jsonl` — the gold-oracle draw is code-dependent, the defect
exemplars are not allowed to be.

So `dep_occurrences` now classifies each matched atom's syntactic position, with three signals in
strictly descending authority:

  1. `term_spans` — offsets of identifiers the ELABORATOR saw in term position, when a pass that
     emits them exists (`ident_atoms` in `scmd.lean.deps` selects on `kind == "TermInfo"`, which
     IS the test — a case label produces no `TermInfo` node — but `DepResolution.as_dict()` emits
     no offsets today, so this parameter is the slot the future pass plugs into).
  2. lexically pattern-position (directly after `|`, reaching `=>` through pattern-shaped text) or
     binding-position (before `:=`, after `(`/`{`/`,`): NOT an occurrence — unless `used_constants`
     rescues a `|`-pattern (below).
  3. `used_constants` — the elaborator's per-declaration constant set, a weak per-declaration
     signal: a case label is NEVER in it, while a constructor written in a match pattern
     (`| succ n =>` for `Nat.succ`) always is and expands legally. So where it is supplied, a
     lexically pattern-position atom whose dep the elaborator did consume is kept.

The excluded residue is returned as `non_term` — counted, never silent — and NOT rewritten, which
is always elaboration-safe: the unrewritten text is the text that already elaborated.
"""

from __future__ import annotations

import re

from dataclasses import dataclass, field
from typing import Any, Final, Iterable, Mapping, Protocol, Sequence

from scmd.tok.codec import CODEC, LEAD, LayoutCodec


class AlignError(ValueError):
    """A span or occurrence cannot be placed — offsets outside the text, or overlapping."""


class _Encoder(Protocol):
    def encode_codec(self, codec_text: str) -> list[int]: ...
    def encode_codec_with_offsets(
            self, codec_text: str) -> tuple[list[int], list[tuple[int, int]]]: ...


@dataclass(frozen=True)
class TokenSpan:
    """A character range and the tokens covering it."""

    char_start: int
    char_end: int
    tok_start: int          # inclusive
    tok_end: int            # exclusive
    #: both ends land on token boundaries, so the span can be masked exactly (§6). A leading space
    #: absorbed into the first token still counts: `▁rw` starting one character early is the
    #: boundary, not a miss.
    exact: bool
    kind: str = ""
    text: str = ""

    @property
    def n_tokens(self) -> int:
        return self.tok_end - self.tok_start


@dataclass
class SpanAlignment:
    """The per-declaration result plus the counts the S5 gate reads."""

    spans: list[TokenSpan]
    n_tokens: int

    @property
    def n(self) -> int:
        return len(self.spans)

    @property
    def n_exact(self) -> int:
        return sum(1 for s in self.spans if s.exact)

    @property
    def frac(self) -> float:
        return self.n_exact / self.n if self.n else 1.0

    @property
    def inexact(self) -> list[TokenSpan]:
        """The residue. §6 masks these by token rather than by span, and S5 counts them."""
        return [s for s in self.spans if not s.exact]

    @property
    def n_separable(self) -> int:
        """Spans whose covering token range touches no other span's.

        The weaker property, and the one §6's granularity actually rests on. A tactic that shares
        its last token with a following `;` can still be masked in full — the `;` goes with it and
        no other tactic is disturbed. A tactic that shares a token with its SIBLING cannot: masking
        one would partially mask the other, and "either masked in full or kept intact" fails.

        Reported beside `frac` rather than instead of it, because `frac` is what `gates.toml`
        pre-registered and a measurement does not get to choose its own definition after the fact.
        """
        ordered = sorted(self.spans, key=lambda s: (s.tok_start, s.tok_end))
        bad: set[int] = set()
        for i in range(len(ordered) - 1):
            if ordered[i].tok_end > ordered[i + 1].tok_start:
                bad.add(i)
                bad.add(i + 1)
        return len(ordered) - len(bad)


def _field(span: Any, key: str, default: Any) -> Any:
    """Read one field off a `TacticSpan` or off a raw `records.jsonl` dict.

    Both shapes reach here: the corpus pass streams dicts and would otherwise construct 1.8M
    dataclasses to read two integers each, and the tests use M1's own objects so that what the
    measurement computes and what the suite computes are the same function. The test asserting the
    two agree is `test_a_span_record_and_a_tactic_span_object_align_identically`.
    """
    if isinstance(span, dict):
        return span.get(key, default)
    return getattr(span, key, default)


def _content_start(codec: str, at: int) -> int:
    """A token beginning with the Metaspace space starts its CONTENT one character later.

    `▁rw` occupies `[14, 17)` of ` rw`, and the tactic starts at 15. Treating that as a miss would
    report almost every span as unaligned, since almost every pre-token carries the space before it.
    """
    return at + 1 if codec[at:at + 1] == " " else at


def align_spans(text: str, spans: Sequence[Any], tokenizer: _Encoder, *,
                base_offset: int = 0, codec: LayoutCodec = CODEC) -> SpanAlignment:
    """Place `spans` (M1 `TacticSpan`s, or anything with `char_start`/`char_end`) on token indices.

    `base_offset` is where `text` starts in the file the spans were resolved against — for a proof
    that is `decl.char_end - len(proof_source)`, which `test_the_proof_is_located_by_its_own_length`
    pins against the corpus.
    """
    enc, pm = codec.encode_with_map(text)
    ids, offs = tokenizer.encode_codec_with_offsets(enc)
    starts = [a for a, _ in offs]
    ends = [b for _, b in offs]
    out: list[TokenSpan] = []
    for s in spans:
        cs = int(_field(s, "char_start", 0)) - base_offset
        ce = int(_field(s, "char_end", 0)) - base_offset
        if not (0 <= cs <= ce <= len(text)):
            raise AlignError(f"span [{cs}, {ce}) outside a {len(text)}-character text; a wrong "
                             "base_offset places every span and reports none of them wrong")
        lo, hi = pm.to_codec(cs), pm.to_codec(ce)
        first = _bisect_right(ends, lo)          # first token whose end is > lo
        last = _bisect_left(starts, hi)          # one past the last token whose start is < hi
        if last <= first:                        # a zero-width span, or one inside a single token
            last = min(first + 1, len(ids))
        exact = (first < len(offs)
                 and _content_start(enc, starts[first]) == lo
                 and ends[last - 1] == hi)
        out.append(TokenSpan(char_start=cs, char_end=ce, tok_start=first, tok_end=last,
                             exact=exact, kind=str(_field(s, "kind", "") or ""), text=text[cs:ce]))
    return SpanAlignment(spans=out, n_tokens=len(ids))


def _bisect_right(seq: Sequence[int], x: int) -> int:
    lo, hi = 0, len(seq)
    while lo < hi:
        mid = (lo + hi) // 2
        if seq[mid] > x:
            hi = mid
        else:
            lo = mid + 1
    return lo


def _bisect_left(seq: Sequence[int], x: int) -> int:
    lo, hi = 0, len(seq)
    while lo < hi:
        mid = (lo + hi) // 2
        if seq[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo


# ══ premise occurrences ══════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class DepOccurrence:
    """One place a premise is named in the proof text."""

    dep: str                # the resolved full name — the BASE slot's identity
    written: str            # the token as the source spells it; what `render_proof` must emit
    char_start: int
    char_end: int

    @property
    def is_full_name(self) -> bool:
        return self.written == self.dep


@dataclass
class DepAlignment:
    occurrences: list[DepOccurrence]
    #: atoms matching two or more deps. Not resolved here — see the module docstring.
    ambiguous: list[str]
    #: deps named by no atom at all. Expected and non-zero: canonicalisation adds premises to a
    #: `simp only [...]` list, and `usedConstants` can confirm a dep whose token the lexer skipped.
    unwritten: list[str]
    #: matched atoms EXCLUDED for syntactic position (GAP-M4-001): case-alternative labels, named
    #: arguments, structure-instance fields. Counted, never silent — and never rewritten, because
    #: expanding one is what broke 4 of the 200 gold proofs (`Invalid alternative name`).
    non_term: list[DepOccurrence] = field(default_factory=list)
    #: Of `non_term`, the ones the UNCERTAIN rule demoted — kept separately because `non_term`
    #: mixes three causes (position, local binder, uncertainty) and a caller counting "what
    #: uncertainty cost" by filtering `non_term` on the dep name would also collect the other two
    #: wherever they land on the same dep. Reported by the corpus build as
    #: `n_uncertain_left_as_written`.
    n_uncertain: int = 0
    #: `pointer_rules="v2"` (corpus_v5c, 2026-09-25): occurrences recovered from `@_root_.X` and
    #: from generalised field notation on a constant (`Subgroup.mem_comap.mp`). Counted so the rule
    #: can be seen to run; zero under `"v1"` by construction.
    n_root_prefix: int = 0
    n_projection_prefix: int = 0
    #: v3: occurrences decided by the elaborator's reference; references to a constant that is NOT
    #: a dep (the exact outside-BASE residual, or ambient — measured with no lexer); and pointed
    #: occurrences [S15]'s uncertainty rule would have left written.
    n_resolved_pointed: int = 0
    n_resolved_not_in_deps: int = 0
    n_resolved_overrode_uncertain: int = 0
    #: `n_resolved_not_in_deps` split by WHY the constant is not a dep (corpus_v5c, C7). The deps rule
    #: (`scmd.data.ilean_deps.decl_deps`) excludes exactly `ambient` (a member of `A`), `self` (the
    #: declaration or its own auxiliary), case `label`s and `cont` pieces (after a `.`, which the
    #: lexer can mistake for an atom start after `⁻¹` or a combining accent), so on a build from
    #: that rule every other reference is a dep and `other` must be 0. A non-zero `other` is a deps record that is not this
    #: row's own; the 2026-09-27 mini gate's 15 unclassified references were that shape.
    resolved_not_in_deps_by_class: dict[str, int] = field(default_factory=dict)

    @property
    def n_full(self) -> int:
        return sum(1 for o in self.occurrences if o.is_full_name)


#: The label rules `dep_occurrences` can run. `"v1"` is every corpus built before 2026-09-25 and stays
#: the default, so a published corpus rebuilds label for label. `"v2"` adds two recoveries, both
#: measured on corpus_v5b's mini audit, where 23% of rows wrote a BASE premise with no pointer:
#:
#:   * `@_root_.X` — the suffix map is keyed by names, and `_root_.X` is never a suffix of one. Every
#:     FLT theorem shim writes `@_root_.P2MW….solution`, so all 29,078 shims had their ONLY premise
#:     spelled out. The occurrence covers `X` alone; `_root_.` stays as written text, so the
#:     canonical proof still says `_root_.` and means exactly what it meant.
#:   * generalised field notation on a CONSTANT — `Subgroup.mem_comap.mp`, `mul_eq_zero.mp`,
#:     `continuous_const.mul` lex as ONE dotted atom that matches no dep. The occurrence covers the
#:     constant prefix; the projection stays text. It fires only when the elaborator's own
#:     `used_constants` charges the prefix's dep and NOT the whole dotted name — the text alone
#:     cannot tell `Subgroup.mem_comap.mp` (a projection) from `Finset.card_le_card` (a constant in
#:     namespace `Finset`, which must never become a pointer to a dep called `Finset`) — and never
#:     on a local's field (`h.symm`), whose head is a binder. No spans => no rule: the conservative
#:     direction, the one v1 already takes everywhere.
#:
#: `build --pointer-rules v2` folds `labels = "dep_indexed_v2"` into `corpus_id`: the rule changes
#: labels, so it is corpus identity.
POINTER_RULES: Final[tuple[str, ...]] = ("v1", "v2", "v3")
#: `"v3"` (2026-09-25, corpus-master's approved design) = v2 plus the ELABORATOR's resolution where it
#: exists: `resolved_refs` maps proof-relative codepoint `(start, end)` to the constant Lean resolved
#: there (`scmd.lean.ilean`, from the build's `.ilean` files; M1 writes it, M4 only reads it). For an
#: atom whose FIRST character starts a resolved reference, that reference decides — a dep gets its
#: pointer whatever the suffix map or [S15]'s uncertainty rule would have said (the rule exists
#: because the text cannot settle an ambiguous resolution; here Lean already did), a non-dep gets
#: none. Only the position guards survive, because they are about REWRITING safety, not identity:
#: a case label or a named argument's name half is never rewritten. Only the first piece of a dotted
#: atom is pointable — `hab.le` resolving `le` to `LT.lt.le` is field notation on a local and a full
#: name there would not parse. Where no reference starts at the atom, the v2 text rules decide.
_ROOT: Final[str] = "_root_."
_PRIVATE_MANGLED = re.compile(r"^_private\.(?:.*?\.)?0\.(.+)$")


def _demangle(name: str) -> str:
    m = _PRIVATE_MANGLED.match(name)
    return m.group(1) if m else name


#: How far past a candidate alternative label the pattern scan may look for `=>`. An alternative's
#: pattern is its label plus binders; anything longer than this is not one.
_PATTERN_SCAN_MAX = 160

#: Punctuation a case pattern may contain between its label and its `=>`: whitespace (patterns
#: wrap), grouping, anonymous constructors, type ascription, `@`, and the dot of a dotted
#: constructor. Every other character ends the scan — which is what keeps `{x | x < 5}` and
#: `first | simp | exact h` out, since `<`, `[` and a second `|` all terminate it.
_PATTERN_CHARS = frozenset(" \t\n()⟨⟩,:@_.«»")


def _is_alternative_label(text: str, start: int, end: int) -> bool:
    """Is `text[start:end]` the head of a match/induction alternative — after `|`, before `=>`?

    Only the atom DIRECTLY after the `|` is a candidate: binders after it never suffix-match a
    qualified dep, and keeping the blast radius one atom wide means a mistaken flag costs one
    unrewritten occurrence, never a broken proof. `||`, `<|` and `<|>` are operators, not
    alternatives, and are excluded by the character before the bar.
    """
    i = start - 1
    while i >= 0 and text[i] in " \t\n":
        i -= 1
    if i < 0 or text[i] != "|":
        return False
    if i > 0 and text[i - 1] in "|<":
        return False
    from scmd.lean.deps import is_id_first, is_id_rest

    j = end
    limit = min(len(text), end + _PATTERN_SCAN_MAX)
    while j < limit:
        if text.startswith("=>", j):
            return True
        c = text[j]
        if c in _PATTERN_CHARS or is_id_first(c) or is_id_rest(c):
            j += 1
            continue
        return False
    return False


def _is_binding_before_assign(text: str, start: int, end: int) -> bool:
    """Is `text[start:end]` the NAME half of `name := value` in an argument or field position?

    `(h := proof)` names a parameter, `{ toFun := f, … }` names a field: neither is a term
    reference, and both are anchored the same way — `(`/`{`/`,` before, `:=` after. `let x := e`
    and `have h := e` do not match (an identifier precedes them), and that is correct: those bind
    fresh LOCAL names, which the dep matcher cannot hit with a qualified dep's suffix any more
    often than any other binder, and the existing behaviour for them is pinned by the corpus.
    """
    i = start - 1
    while i >= 0 and text[i] in " \t\n":
        i -= 1
    if i < 0 or text[i] not in "({,":
        return False
    j = end
    while j < len(text) and text[j] in " \t":
        j += 1
    return text.startswith(":=", j)


#: How the binder branch treats an atom whose text is in the locally-bound set.
#:
#:   * `"all"` demotes every one of them. What corpus_v1/v2/v3 were built with.
#:   * `"dotted"` keeps the pointer when the occurrence is written with a DOT. This is not a
#:     heuristic: a Lean local binder is a single identifier and can never be a dotted path, so a
#:     dotted occurrence provably does not name a local and the demotion provably costs a label
#:     and protects against nothing. `doc/corpus-review-2026-08-19.md` §5 measured 1,221 such slots
#:     on corpus_v3 and called them "provably wrong"; this is the rule that stops making them.
#:   * `"abbreviated"` keeps the pointer whenever the occurrence is spelled as the dep's own full
#:     name — the test the `unsure` branch above applies. IT IS WIDER THAN `"dotted"` AND IT IS NOT
#:     PROVABLY SAFE, which is the thing to read before choosing it. For a dep whose full name has
#:     no dot at all, `a.text == hits[0]` is satisfied by a bare identifier, and a bare identifier
#:     is exactly what a local binder looks like: `local_binders`' own docstring records that of
#:     the common local names `sq` and `abs` DO resolve to a premise. So on undotted deps the rule
#:     cannot distinguish a shadowing local from an over-collected premise, and it resolves the
#:     ambiguity toward keeping the pointer. Priced by `tools/measure/binder_rule_price.py`:
#:     on corpus_v2 it recovers 11,567 slots of which only 3,472 are dotted, so ~8,095 rest on an
#:     assumption rather than on the argument above.
#:
#: See `BINDER_RULE` for which is live.
BINDER_RULES: Final[tuple[str, ...]] = ("all", "dotted", "abbreviated")

#: The live policy pair. Kept as module constants rather than call-site defaults so that flipping
#: them is one commit touching one place, and so that a measurement pass can price the alternative
#: without editing a branch — the "land it inert first" discipline `[S9.thresholds]` records. This
#: pair landed INERT at `("all", False)` one commit before it moved here, and
#: `tools/measure/binder_rule_price.py` reproduced corpus_v3's SHIPPED `unpointed_gold_frac`
#: 0.142533 at 0.142588 under the inert setting, which is what makes the deltas below readable.
#:
#: WHY THIS PAIR AND NOT A WIDER ONE. Both members are provable rather than fitted. A dotted
#: occurrence is not a local binder because a binder is one identifier; and stopping the step-2
#: scan at a bare `:` stops `have key : Nat.succ_pos n := …` from collecting the TYPE's names as
#: binders, which is a mis-scan and not a policy. `"abbreviated"` recovers more (corpus_v3:
#: 27,202 vs 22,991) and is NOT adopted, because ~74% of what it adds rests on the assumption that
#: an undotted occurrence equal to its dep's full name is never a shadowing local — which
#: `local_binders`' own docstring contradicts by naming `sq` and `abs`.
#:
#: MEASURED, `tools/measure/binder_rule_price.py`, both shards' emitted rows [m] node1 2026-08-22:
#:
#:   corpus_v2  ("all", False) 44,661 = 0.103974  ->  ("dotted", True) 31,710 = 0.073823
#:   corpus_v3  ("all", False) 87,991 = 0.142588  ->  ("dotted", True) 65,000 = 0.105332
#:
#: i.e. 22,991 gold citations on corpus_v3 that were presented and supervised by nothing.
#:
#: WHAT IT COSTS, stated rather than discovered later: a rebuild's label arrays MOVE, so a v2-input
#: rebuild will not reproduce corpus_v2's `proof.u16`. That identity was ALREADY failing before
#: this change (`doc/corpus-review-2026-08-19.md` §5's corollary; GAP-M2-017), so this makes an
#: already-red row red for a second, disclosed reason rather than breaking a green one. No
#: committed shard changes — corpus_v1/v2/v3 are frozen bytes on disk and nothing here rewrites
#: them.
BINDER_RULE: Final[str] = "dotted"
BINDER_STOP_AT_COLON: Final[bool] = True


def dep_occurrences(proof_source: str, deps: Iterable[str], *,
                    used_constants: Iterable[str] | None = None,
                    term_spans: Iterable[tuple[int, int]] | None = None,
                    stmt_source: str = "",
                    uncertain: Iterable[str] | None = None,
                    binder_rule: str | None = None,
                    binder_stop_at_colon: bool | None = None,
                    pointer_rules: str = "v1",
                    resolved_refs: Mapping[tuple[int, int], str] | None = None,
                    ambient: frozenset[str] = frozenset(),
                    own: str = "",
                    ref_flags: Mapping[tuple[int, int], str] | None = None) -> DepAlignment:
    """Where each dep is written AS A TERM. Textual, deliberately — see the module docstring.

    Uses M1's `lean_atoms`, so comments, string literals and dot-notation on a term are handled by
    the same lexer that produced the deps in the first place rather than by a second regex here.

    `used_constants` is the union of the declaration's elaborator-reported constants where records
    carry it (S2's `spans[].used_constants`); `term_spans` is the authoritative offset set a future
    infotree pass emits. Both default to absent, under which the lexical position filter alone
    decides — the conservative direction, since an unrewritten occurrence is always
    elaboration-safe (GAP-M4-001).

    `stmt_source` feeds `local_binders`: an atom that names a LOCAL is a term reference to the
    local, not to the premise its text suffix-matches — `theorem ext' (h : f.f = g.f) : f = g :=
    Hom.ext h` cites its own hypothesis, and rewriting `h` to `Hom.h` (the dep the suffix
    matches) hands Lean the structure PROJECTION where the proof meant the binder ([S15]'s
    re-run measured it as `Application type mismatch`). `local_binders` deliberately
    over-collects, and here that is the safe direction twice over: a demoted occurrence is
    unrewritten (elaboration-safe) and counted (`non_term`), never silent. Passed as the
    statement text because statement binders bind inside the proof and the proof's own text
    cannot reveal them.

    `uncertain` are deps M1 resolved AMBIGUOUSLY and could not confirm — the token named two real
    constants and `usedConstants` settled neither, so the winner came from scope ranking. Lean does
    not resolve an overload that way: it elaborates the alternatives and keeps what typechecks
    (`E-open-ambiguity-is-resolved-by-elaboration`), so scope ranking is a coin flip there.
    Measured at [S15]: under `open ENNReal`, `sub_right_inj` was rewritten to
    `ENNReal.sub_right_inj` and the gold proof stopped elaborating, while the same ranking is
    RIGHT for `Finset.lcm_dvd_iff` two rows away — no heuristic separates them. So an uncertain
    occurrence is left as written, which is elaboration-safe by construction: that text already
    elaborated.

    Reach, re-derived from the COMMITTED fixture rather than quoted from the run that motivated the
    rule: **6 of 557 occurrences, over the 7 of 200 declarations whose row carries
    `deps_uncertain`**. An earlier edition of this line read "3 of 930", which is neither — 930 was
    a differently-generated fixture, and 3 counted only the genuinely multi-candidate subset while
    the shipped rule fires on `hits[0] in unsure`, a strictly wider set. Both halves of the figure
    move with the draw ([S15]: the gold-oracle draw is code-dependent), so it is stated against the
    bytes in the tree and is re-derivable with no Lean.
    """
    from scmd.lean.ambient import NON_IDENTIFIER_TOKENS
    from scmd.lean.deps import is_tactic_head, lean_atoms, local_binders

    by_suffix: dict[str, list[str]] = {}
    for d in deps:
        by_suffix.setdefault(d, []).append(d)
        parts = d.split(".")
        for i in range(1, len(parts)):
            by_suffix.setdefault(".".join(parts[i:]), []).append(d)

    used = frozenset(used_constants) if used_constants is not None else None
    spans_ok = {(a, b) for a, b in term_spans} if term_spans is not None else None
    rule = BINDER_RULE if binder_rule is None else binder_rule
    if rule not in BINDER_RULES:
        raise ValueError(f"binder_rule must be one of {BINDER_RULES}, got {rule!r}")
    at_colon = BINDER_STOP_AT_COLON if binder_stop_at_colon is None \
        else binder_stop_at_colon
    binders = local_binders(stmt_source, proof_source, stop_at_colon=at_colon) \
        if stmt_source else frozenset()
    unsure = frozenset(uncertain) if uncertain is not None else frozenset()

    occ: list[DepOccurrence] = []
    non_term: list[DepOccurrence] = []
    ambiguous: list[str] = []
    n_uncertain = 0
    seen: set[str] = set()
    if pointer_rules not in POINTER_RULES:
        raise ValueError(f"pointer_rules must be one of {POINTER_RULES}, got {pointer_rules!r}")
    v2 = pointer_rules in ("v2", "v3")
    v3 = pointer_rules == "v3"
    if v3 and resolved_refs is None:
        raise ValueError("pointer_rules='v3' needs resolved_refs (the elaborator's references)")
    used_dm = frozenset(_demangle(c) for c in used) if (v2 and used is not None) else None
    n_root = n_proj = 0
    n_res_pointed = n_res_not_dep = n_res_overrode = 0
    not_dep_by_cls: dict[str, int] = {}
    by_start: dict[int, tuple[int, str]] = {}
    if v3:
        for (rs, re_), c in resolved_refs.items():
            by_start.setdefault(rs, (re_, c))
    dep_set = frozenset(x for v in by_suffix.values() for x in v) if v3 else frozenset()
    for a in lean_atoms(proof_source):
        if a.dot_on_term:
            continue
        ref = by_start.get(a.char_start) if v3 else None
        ref_start = a.char_start
        if ref is None and v3 and a.text.startswith("@"):
            ref = by_start.get(a.char_start + 1)
            ref_start = a.char_start + 1
        if ref is not None:
            re_, const = ref
            rs = a.char_start
            if proof_source.startswith("_root_.", rs):
                rs += len("_root_.")
            if const not in dep_set:
                n_res_not_dep += 1
                flag = (ref_flags or {}).get((ref_start, re_))
                cls = (flag if flag in ("cont", "label")
                       else "ambient" if const in ambient
                       else "self" if own and (const == own or const.startswith(own + "."))
                       else "label" if (_is_alternative_label(proof_source, rs, re_)
                                        or _is_binding_before_assign(proof_source, rs, re_))
                       else "other")
                not_dep_by_cls[cls] = not_dep_by_cls.get(cls, 0) + 1
                continue
            n_res_pointed += 1
            n_res_overrode += const in unsure
            o = DepOccurrence(dep=const, written=proof_source[rs:re_], char_start=rs, char_end=re_)
            if (_is_alternative_label(proof_source, rs, re_)
                    or _is_binding_before_assign(proof_source, rs, re_)):
                non_term.append(o)
                continue
            occ.append(o)
            seen.add(const)
            continue
        # `txt` / `s0` / `e0` are the part of the atom an occurrence would cover. Under v1 they are
        # the atom; v2 may narrow them (see `POINTER_RULES`) and every filter below reads them.
        txt, s0, e0 = a.text, a.char_start, a.char_end
        hits = by_suffix.get(txt)
        rescued = ""
        if not hits and v2 and txt.startswith(_ROOT) and len(txt) > len(_ROOT):
            txt, s0 = txt[len(_ROOT):], s0 + len(_ROOT)
            hits = by_suffix.get(txt)
            rescued = "root" if hits else ""
        if not hits and v2 and used_dm is not None and "." in txt \
                and txt.split(".", 1)[0] not in binders:
            parts = txt.split(".")
            for k in range(len(parts) - 1, 0, -1):
                pre = ".".join(parts[:k])
                cand = by_suffix.get(pre)
                if not cand:
                    continue
                d = cand[0]
                whole = d + txt[len(pre):]
                if (len(set(cand)) == 1 and d in used_dm and whole not in used_dm
                        and txt not in used_dm):
                    txt, e0, hits = pre, s0 + len(pre), cand
                    rescued = "projection"
                break
        if not hits:
            continue
        if rescued == "root":
            n_root += 1
        elif rescued == "projection":
            n_proj += 1
        if txt in NON_IDENTIFIER_TOKENS and is_tactic_head(proof_source, a.char_start):
            # A keyword-shaped atom HEADING a tactic is the tactic, however many deps its text
            # suffix-matches — rewriting it is an unknown-tactic PARSE error ([S15] failure 1).
            # Decided before the ambiguity count so it cannot pollute `ambiguous` either, and
            # never rewritten — the unrewritten text already elaborated. Position is required:
            # the same words in term position (`exact ext h`) are real references and keep
            # their pointers.
            non_term.append(DepOccurrence(dep=sorted(set(hits))[0], written=txt,
                                          char_start=s0, char_end=e0))
            continue
        if hits[0] in unsure and txt != hits[0]:
            n_uncertain += 1
            # An ambiguous, unconfirmed resolution. Only the ABBREVIATED occurrence is demoted:
            # a fully-written name is what it says regardless of what the token would resolve to,
            # so rewriting it is the identity and cannot change the proof's meaning.
            non_term.append(DepOccurrence(dep=hits[0], written=txt,
                                          char_start=s0, char_end=e0))
            continue
        if txt in binders and not (
                (rule == "dotted" and "." in txt)
                or (rule == "abbreviated" and txt == hits[0])):
            # The atom names a LOCAL — the statement's or the proof's own binder — so it refers
            # to the binder wherever it stands, and rewriting it substitutes a constant for a
            # variable. Demoted before the ambiguity count for the same reason the keyword is.
            #
            # THE CARVE-OUTS live in the condition above and are documented at `BINDER_RULES`.
            # The one-line version: over-collection is safe in `verify.py`, which has a stage 2
            # that re-derives admissibility from the parser; there is NO stage 2 here, so an
            # over-collected name costs a pointer label permanently, in a frozen array
            # (GAP-M4-002). That is why this branch and `verify.py`'s want different rules, and
            # why `local_binders(stop_at_colon=...)` is opt-in rather than a global fix.
            non_term.append(DepOccurrence(dep=sorted(set(hits))[0], written=txt,
                                          char_start=s0, char_end=e0))
            continue
        if len(set(hits)) > 1:
            ambiguous.append(txt)
            continue
        o = DepOccurrence(dep=hits[0], written=txt,
                          char_start=s0, char_end=e0)
        if spans_ok is not None:
            in_term = (s0, e0) in spans_ok
        elif _is_alternative_label(proof_source, s0, e0):
            # A case-alternative LABEL is never in `usedConstants`; a constructor written in a
            # match pattern always is, and expands legally. Without the signal, skip both — the
            # conservative direction.
            in_term = used is not None and o.dep in used
        elif _is_binding_before_assign(proof_source, s0, e0):
            # A named argument's or field's NAME half. `usedConstants` cannot rescue this shape:
            # the function or structure being applied puts its own constants there whether or not
            # this token refers to anything.
            in_term = False
        else:
            in_term = True
        if in_term:
            occ.append(o)
            seen.add(o.dep)
        else:
            non_term.append(o)
    return DepAlignment(occurrences=occ, ambiguous=ambiguous,
                        unwritten=[d for d in deps if d not in seen], non_term=non_term,
                        n_uncertain=n_uncertain, n_root_prefix=n_root,
                        n_projection_prefix=n_proj, n_resolved_pointed=n_res_pointed,
                        n_resolved_not_in_deps=n_res_not_dep,
                        n_resolved_overrode_uncertain=n_res_overrode,
                        resolved_not_in_deps_by_class=not_dep_by_cls)


# ══ gold labels ══════════════════════════════════════════════════════════════════════════════════

def canonical_text(text: str, occurrences: Sequence[DepOccurrence], base_names: Sequence[str],
                   slots: dict[str, int]) -> str:
    """The proof with every premise occurrence written as its slot's name. The model's target.

    §5.3 gives a premise ONE slot serving every occurrence, so a pointer renders one string — and
    mathlib writes the same premise two ways in the same proof often enough that this is not a
    corner: `Set.ext` beside a bare `ext`, `IsPreconnected.subset_closure` beside `subset_closure`.
    A label sequence therefore cannot reproduce the raw source, and it does not have to: the plan's
    criterion is that it reproduces the CANONICALISED source, which is this.

    Measured over the corpus, this rewrites the 50.7% of premise occurrences that are written in
    abbreviated form (`tok.dep_written_full_frac`). Fully-qualified names always resolve in Lean, so
    the canonical text elaborates wherever the original did — which S5's `lean` tier checks rather
    than assumes.
    """
    out: list[str] = []
    at = 0
    for o in sorted(occurrences, key=lambda x: x.char_start):
        slot = slots.get(o.dep)
        if slot is None or o.char_start < at:
            continue
        out.append(text[at:o.char_start])
        out.append(base_names[slot])
        at = o.char_end
    out.append(text[at:])
    return "".join(out)


def encode_continuation(tokenizer: Any, text: str, *, codec: LayoutCodec = CODEC) -> list[int]:
    """Encode `text` as a CONTINUATION of something already encoded, not as a fragment of its own.

    `tokenizer.encode` applies the codec, and the codec prepends a LEAD space to every fragment —
    deliberately, because every statement and proof in this corpus starts at position 0 and without
    it each one pays the unmerged bare form of its first word (S4: worth 2.74% of the corpus's
    tokens). A continuation is the one case where that is wrong: the LEAD would insert a space that
    is not in the text.

    S8b's use is the slot rendering. A slot is `<name><rest>` with the name randomised per example
    (`scmd.data.names`), so `rest` is cached per premise and the name is prepended per slot:

        pool.tokens[j] + encode_continuation(tok, premise_rest(...))

    That concatenation is token-EXACT — equal to `encode(name + rest)` id for id — because the
    Metaspace pre-tokenizer opens a new pre-token at every space, `rest` begins with one, and a
    name contains none, so no BPE merge can cross the join. Pinned by
    `test_the_name_and_the_rest_tokenise_as_the_whole`. This is `gold_labels`' technique — cut the
    codec string, encode the pieces — applied one layer over.
    """
    encoded = codec.encode(text)
    if not encoded.startswith(LEAD):
        raise AlignError(f"codec output does not start with the LEAD space: {encoded[:8]!r}")
    return list(tokenizer.encode_codec(encoded[len(LEAD):]))


def _occurrence_cuts(text: str, occurrences: Sequence[DepOccurrence], slots: dict[str, int],
                     base_names: Sequence[str], *, codec: LayoutCodec = CODEC):
    """`(canon, enc, pm, cuts, applied)` — the ONE definition of the cut/shift arithmetic.

    Factored from `gold_labels` verbatim (S25), because the spans mapping needs the same
    relocation the label build performs: replacing an occurrence shifts every later offset, and a
    second derivation of that shift would drift from this one under the next canonicalisation
    change (WR-21's class — two readers of one artifact, versions apart).

      cuts    : `[(codec_lo, codec_hi, slot)]` per APPLIED occurrence, canonical-codec coords.
      applied : `[(char_start, char_end, shift_before, slot)]` per applied occurrence, in
                ORIGINAL-text coordinates plus the cumulative shift of every earlier substitution
                — what maps an original-text offset into canonical-text coordinates. Exactly the
                occurrences that produce pointer tokens: the skip rule (`slot is None or
                char_start < at`) is `canonical_text`'s own, applied here to the same sort.
    """
    canon = canonical_text(text, occurrences, base_names, slots)
    enc, pm = codec.encode_with_map(canon)

    cuts: list[tuple[int, int, int]] = []
    applied: list[tuple[int, int, int, int]] = []
    shift = 0
    at = 0
    for o in sorted(occurrences, key=lambda x: x.char_start):
        slot = slots.get(o.dep)
        if slot is None or o.char_start < at:
            continue
        start = o.char_start + shift
        end = start + len(base_names[slot])
        cuts.append((pm.to_codec(start), pm.to_codec(end), slot))
        applied.append((o.char_start, o.char_end, shift, slot))
        shift += len(base_names[slot]) - (o.char_end - o.char_start)
        at = o.char_end
    for (a, b, _), (c, _d, _) in zip(cuts, cuts[1:]):
        if b > c:
            raise AlignError(f"overlapping premise occurrences at codec [{a}, {b}) and [{c}, ...)")
    return canon, enc, pm, cuts, applied


def _emit_labels(enc: str, cuts: Sequence[tuple[int, int, int]], tokenizer: _Encoder,
                 vocab_size: int, base_names: Sequence[str], *,
                 with_offsets: bool) -> tuple[list[int], list[tuple[int, int]]]:
    """The emission loop: segments encoded independently, `vocab_size + slot` in each gap.

    One loop for both callers — `gold_labels` (ids only) and `gold_labels_with_spans` (ids plus
    each token's codec range, a pointer token owning its occurrence's range). The offsets branch
    is inside the loop rather than a second loop, so the two callers cannot emit different ids.
    """
    ids: list[int] = []
    offs: list[tuple[int, int]] = []
    pos = 0
    for lo, hi, slot in cuts:
        if lo > pos:
            if with_offsets:
                seg_ids, seg_offs = tokenizer.encode_codec_with_offsets(enc[pos:lo])
                ids.extend(seg_ids)
                offs.extend((pos + a, pos + b) for a, b in seg_offs)
            else:
                ids.extend(tokenizer.encode_codec(enc[pos:lo]))
        if enc[lo:hi] != base_names[slot]:
            raise AlignError(f"slot {slot} maps to codec {enc[lo:hi]!r}, expected "
                             f"{base_names[slot]!r} — the offset shift is wrong")
        ids.append(vocab_size + slot)
        if with_offsets:
            offs.append((lo, hi))
        pos = hi
    if pos < len(enc):
        if with_offsets:
            seg_ids, seg_offs = tokenizer.encode_codec_with_offsets(enc[pos:])
            ids.extend(seg_ids)
            offs.extend((pos + a, pos + b) for a, b in seg_offs)
        else:
            ids.extend(tokenizer.encode_codec(enc[pos:]))
    return ids, offs


def gold_labels(text: str, occurrences: Sequence[DepOccurrence], slots: dict[str, int],
                tokenizer: _Encoder, vocab_size: int, *, base_names: Sequence[str],
                codec: LayoutCodec = CODEC) -> list[int]:
    """The label sequence a model is trained to emit, over the CANONICAL text.

    Built by SEGMENTS, not by substitution: the canonical string is cut at each occurrence, the
    pieces between are encoded independently, and `vocab_size + slot` goes in the gap. That is
    forced by the tokenisation — a premise inside `simp only [...]` shares its first token with the
    bracket and its last with the closing one, so there is no token subsequence to replace — and it
    is also what makes the render exact by construction: every piece is a codec substring that
    `decode_codec` returns verbatim.

    Since S25 this is a thin caller of `_occurrence_cuts` + `_emit_labels`; byte-identity of its
    output across that refactor is guarded here by the suite and, at corpus scale, by
    `[S25].v2_array_identity` — the v2-input rebuild re-deriving corpus_v2's five arrays sha-equal.
    """
    _canon, enc, _pm, cuts, _applied = _occurrence_cuts(text, occurrences, slots, base_names,
                                                        codec=codec)
    ids, _offs = _emit_labels(enc, cuts, tokenizer, vocab_size, base_names, with_offsets=False)
    return ids


@dataclass(frozen=True)
class LabelSpans:
    """Tactic spans over the FINAL label sequence, plus the counts `[S25]` gates.

    `pairs` are `[tok_start, tok_end)` indices into the sequence `gold_labels_with_spans`
    returned beside them — the sequence `corrupt` masks — sorted by `(start, end)`, overlaps
    allowed (S5's separability question; `noise.atomic_units` merges and counts them at train
    time, and `tactic_atomic_frac` is defined over ORIGINAL spans, so nothing merges here).
    """

    pairs: list[tuple[int, int]]
    n: int                          #: spans offered for mapping
    n_exact: int                    #: both ends on token boundaries (`align_spans`' rule)
    n_boundary_in_occurrence: int   #: a tactic boundary strictly inside an applied occurrence —
                                    #: counted and snapped outward, gated at 0 ([S25])
    n_map_error: int                #: spans whose mapping raised; the example ships without them,
                                    #: and the count is gated at 0 so a firing is loud


def _map_boundary(p: int, applied: Sequence[tuple[int, int, int, int]],
                  base_names: Sequence[str], side: str) -> tuple[int, bool]:
    """An ORIGINAL-text offset into canonical-text coordinates, through the applied shifts.

    A boundary strictly inside an applied occurrence "cannot happen" — a premise is named WITHIN
    one tactic — so it is snapped OUTWARD (span start to the occurrence's canonical start, span
    end to its canonical end: the whole pointer token stays inside the span) and reported, never
    silent. `p == char_start` and `p == char_end` are ordinary boundaries, not degenerate.
    """
    shift = 0
    for ocs, oce, _before, slot in applied:
        if oce <= p:
            shift += len(base_names[slot]) - (oce - ocs)
        elif ocs < p < oce:
            start_c = ocs + shift
            return (start_c if side == "start" else start_c + len(base_names[slot])), True
        else:
            break
    return p + shift, False


def gold_labels_with_spans(text: str, occurrences: Sequence[DepOccurrence],
                           slots: dict[str, int], tokenizer: _Encoder, vocab_size: int, *,
                           base_names: Sequence[str], tactic_spans: Sequence[Any],
                           codec: LayoutCodec = CODEC) -> tuple[list[int], LabelSpans]:
    """`gold_labels` plus each tactic span's `[tok_start, tok_end)` over the FINAL sequence.

    The coordinate problem this solves (GAP-M5-007's mapping half): `align_spans` places spans on
    the PLAIN tokenization, but the shard's `proof` is this function's segment construction —
    canonical text, cut at occurrences, pointer ids in the gaps — so plain indices do not index
    it. The mapping reuses the SAME cut/shift arithmetic the labels are built from
    (`_occurrence_cuts`), records per-token codec offsets during the SAME emission loop
    (`_emit_labels`), and bisects each span boundary with `align_spans`' own rule, so the labels
    and their spans cannot disagree about where a token came from.

    `tactic_spans` must be the ANTICHAIN, already rebased to `text`'s coordinates (the caller
    subtracts `proof_offset`; `scmd.tok.corpus` has both helpers). A span whose mapping raises is
    dropped and counted — the example still ships, and `[S25]` gates the count at zero.
    """
    _canon, enc, pm, cuts, applied = _occurrence_cuts(text, occurrences, slots, base_names,
                                                      codec=codec)
    ids, tok_offs = _emit_labels(enc, cuts, tokenizer, vocab_size, base_names, with_offsets=True)
    starts = [a for a, _ in tok_offs]
    ends = [b for _, b in tok_offs]

    pairs: list[tuple[int, int]] = []
    n_exact = n_bio = n_err = 0
    for s in tactic_spans:
        try:
            cs = int(_field(s, "char_start", 0))
            ce = int(_field(s, "char_end", 0))
            if not (0 <= cs <= ce <= len(text)):
                raise AlignError(f"span [{cs}, {ce}) outside a {len(text)}-character text; a "
                                 "wrong rebase places every span and reports none of them wrong")
            cs_c, bio_s = _map_boundary(cs, applied, base_names, "start")
            ce_c, bio_e = _map_boundary(ce, applied, base_names, "end")
            n_bio += int(bio_s) + int(bio_e)
            lo, hi = pm.to_codec(cs_c), pm.to_codec(ce_c)
            first = _bisect_right(ends, lo)          # first token whose end is > lo
            last = _bisect_left(starts, hi)          # one past the last token starting < hi
            if last <= first:                        # zero-width, or inside a single token
                last = min(first + 1, len(ids))
            if last <= first:
                raise AlignError("span mapped to an empty token range — past the sequence end")
            exact = (first < len(tok_offs)
                     and _content_start(enc, starts[first]) == lo
                     and ends[last - 1] == hi)
            pairs.append((first, last))
            n_exact += int(exact)
        except Exception:
            n_err += 1
    pairs.sort()
    return ids, LabelSpans(pairs=pairs, n=len(tactic_spans), n_exact=n_exact,
                           n_boundary_in_occurrence=n_bio, n_map_error=n_err)
