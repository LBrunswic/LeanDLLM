"""Source-level dependency resolution — §3.1's definition (a), §7 step 3.

WHICH DEPENDENCIES, AND WHY THE ANSWER IS NOT `usedConstants`
────────────────────────────────────────────────────────────
§3.1 fixes the task on **source-level premises**: the identifiers *written in the proof text*, not
the kernel-level closure of the elaborated term. The model emits source, so `BASE` must be exactly
what makes that source writable. The kernel closure would fill `BASE` with hundreds of constants the
human proof never names — `exact le_trans hab (Nat.le_succ b)` reports nine used constants for two
written names, and a `simp` reports sixteen for zero.

So the pipeline is: **tokens from the parser, names from the environment.** Same division of labour
as S2 (`extract.py`: parser for boundaries, elaborator for names), for the same reason — each side is
asked only what it is authoritative about.

WHY THE INFOTREE CANNOT SHORT-CIRCUIT THIS, MEASURED
────────────────────────────────────────────────────
The obvious hope is that `infotree: "full"` already carries the resolved name for each written
identifier. It does not. A `TermInfo` node for the token `succ_le_of_lt` under `open Nat` carries
`expr = "@succ_le_of_lt"`: the pretty-printer re-abbreviates the constant under the *same* `open`
context the source was written in, so it hands back the token we started with. Worse, notation is
re-applied — `Nat` prints as `ℕ`, `s.card` prints as `#s` under `open Finset` — so `expr` is not even
reliably a name. Full names would need `pp.fullNames true` in every elaboration context, i.e. a
corpus pass with injected options.

What the infotree *is* authoritative about, and what this module takes from it:

  * WHICH source spans are identifiers — no lexer edge cases, no comment or string-literal handling;
  * `isBinder`, which is the local-hypothesis set exactly.

That second one is the whole of Appendix A4's defect. The v1 measurement resolved source identifiers
by regex against a declared-name set and picked up local hypotheses and dot-notation projections as
premises (`f`, `trans_le` in the sampled examples). `isBinder` comes from the elaborator and settles
it, which is why `config/gates.toml` can pre-register `local_hyps_in_deps_max = 0` as a hard zero
rather than as an aspiration.

RESOLUTION IS LEAN'S OWN RULE, RUN AGAINST LEAN'S OWN NAME TABLE
───────────────────────────────────────────────────────────────
For a token `t` written in a declaration whose full name is `N.foo`, with `open`s `O₁ … Oₙ`:

    1. `_root_.t`                     -> `t`, no further search (the explicit escape)
    2. `P.t` for each prefix `P` of `N`, LONGEST FIRST      (the enclosing namespace wins)
    3. `Oᵢ.t` for each opened namespace, most recent first  (`protected` names are NOT eligible)
    4. `t`                                                  (root)

and the first candidate that names a constant wins. `scmd.lean.ambient.NameUniverse` is the table;
the namespace `N` is not reconstructed by tracking `namespace`/`section`/`end` — which S2 measured to
be impossible, because `end` produces no `CommandInfo` node — but taken exactly, as `full_name` minus
`source_name`.

Step 3's `protected` exclusion is load-bearing and easy to miss: `Nat.add_comm` is protected, so
under `open Nat` the token `add_comm` resolves to the ROOT `add_comm` in
`Mathlib.Algebra.Group.Defs`, not to `Nat.add_comm`. Both exist, both are plausible, and a resolver
without the flag silently picks the wrong one. 39,919 public names are affected.

THE LEXER MATCHES THE PARSER, AND THAT IS MEASURED, NOT ASSERTED
───────────────────────────────────────────────────────────────
`verify.py`'s cheap stage has to read identifiers out of a *generated* proof string, where there is
no infotree yet, so a lexer is unavoidable. Its character classes are Lean 4's `isIdFirst`,
`isIdRest`, `isLetterLike` and `isSubScriptAlnum` transcribed exactly — note `Char.isAlpha` is
ASCII-only in Lean, so a Unicode-wide `str.isalpha()` would accept identifiers the parser rejects.

The validation is the whole 536,783-row name table: lexing each name must yield that name and
nothing else. Measured: **536,782 of 536,783**. The single exception is
`Field.Emb.Cardinal.termĒ`, which `notation "Ē" => …` *generates* via `Name.str`; `Ē` (U+0112) is in
none of Lean's letter-like ranges, so the name can be stored but could only be *written* as
`«termĒ»`. That is the parser's behaviour, so the lexer reproducing it is correct.

`local_binders()` is a heuristic and is documented as one. It is never load-bearing: the corpus pass
takes binders from `isBinder`, and `verify.py` uses the heuristic only as a *conservative
accelerator* — over-collecting binders can only cost an early rejection, never grant an admission,
because stage 2 re-derives admissibility from the parser. See `verify.py` for why that asymmetry is
the one that matters.
"""

from __future__ import annotations

from bisect import bisect_right as _bisect_right
from dataclasses import dataclass
from time import monotonic
from typing import Any, Final, Iterable, Iterator, Sequence

from scmd.lean.ambient import NON_IDENTIFIER_TOKENS, NameUniverse
from scmd.lean.tactics import LineIndex, Pos

# ══ Lean 4 identifier character classes ══════════════════════════════════════════════════════════
# Transcribed from `Lean/Data/Name.lean` and `Lean/Util/…` at v4.31.0. Ranges, not a category test:
# `Char.isAlpha` is ASCII-only in Lean, and `isLetterLike` is an explicit whitelist that excludes
# lambda (0x3bb), Pi (0x3a0) and Sigma (0x3a3) precisely because they are notation.

_LETTERLIKE_RANGES: Final[tuple[tuple[int, int], ...]] = (
    (0x3B1, 0x3C9),      # lower greek
    (0x391, 0x3A9),      # upper greek
    (0x3CA, 0x3FB),      # accented greek
    (0x1F00, 0x1FFE),    # polytonic greek
    (0x2100, 0x214F),    # letterlike symbols — ℕ ℝ ℤ ℚ ℂ
    (0x1D49C, 0x1D59F),  # script / double-struck / fraktur latin
    (0xAC00, 0xD7A3),    # hangul syllables
    (0x4E00, 0x9FFF),    # CJK unified ideographs
    (0x1100, 0x11FF),    # hangul jamo
)
_LETTERLIKE_EXCLUDED: Final[frozenset[int]] = frozenset({0x3BB, 0x3A0, 0x3A3})  # λ, Π, Σ
_SUBSCRIPT_RANGES: Final[tuple[tuple[int, int], ...]] = (
    (0x2080, 0x2089), (0x2090, 0x209C), (0x1D62, 0x1D6A),
)


def is_letter_like(ch: str) -> bool:
    o = ord(ch)
    if o in _LETTERLIKE_EXCLUDED:
        return False
    return any(lo <= o <= hi for lo, hi in _LETTERLIKE_RANGES)


def is_subscript_alnum(ch: str) -> bool:
    o = ord(ch)
    return any(lo <= o <= hi for lo, hi in _SUBSCRIPT_RANGES)


def _ascii_alpha(ch: str) -> bool:
    return ("a" <= ch <= "z") or ("A" <= ch <= "Z")


def is_id_first(ch: str) -> bool:
    return _ascii_alpha(ch) or ch == "_" or is_letter_like(ch)


def is_id_rest(ch: str) -> bool:
    return (_ascii_alpha(ch) or ch.isdigit() or ch in "_'!?"
            or is_subscript_alnum(ch) or is_letter_like(ch))


#: What `quotedCharCoreFn` accepts after a backslash, and how many characters each form spends
#: BEYOND the backslash. Transcribed from `Lean/Parser/Basic.lean:657-674` at v4.31.0:
#: `isQuotableCharDefault` is `\\ \" \' r n t` (1 char), `x` takes two hex digits and `u` four. The
#: string-only newline gap is absent because `charLitFnAux` calls `quotedCharFn`, which passes
#: `inString := false`.
_CHAR_ESCAPES: Final[dict[str, int]] = {
    "\\": 1, '"': 1, "'": 1, "r": 1, "n": 1, "t": 1, "x": 3, "u": 5,
}


def _char_literal_end(src: str, i: int) -> int:
    """Index just past the Lean char literal opening at `src[i] == "'"`, or -1 if none opens there.

    THE AMBIGUITY, AND WHY IT IS NOT ONE AT A TOKEN START
    ────────────────────────────────────────────────────
    `'` is `isIdRest`, so an apostrophe in Lean is far more often the tail of a NAME (`foo'`,
    `Set.union_subset''`) than the head of a literal. Lean resolves it by POSITION, not by
    lookahead: `tokenFnAux` (`Lean/Parser/Basic.lean:1027-1035`) only reaches its char-literal
    branch at a token start, and inside `identFnAux` the same character is swallowed by
    `takeWhileFn isIdRest`. This lexer has the same structure — its identifier branch consumes
    trailing primes — so every `'` that reaches the outer loop is already at a token start, and the
    `is_id_rest` guard below is belt-and-braces for the one shape that structure does not cover: a
    prime after a digit run, which our loop steps over character by character. That is ONE
    DELIBERATE DIVERGENCE from `tokenFnAux`, which would open a literal at `2'a'` — and it is
    inert: deleting the guard and diffing both lexers over all 19,787 mathlib + batteries +
    acquired-source `.lean` files changes **0 files** (`[m]` node1 2026-08-12).

    `''` is Lean's own exception, written into the same branch as `curr == '\\'' && c.getNext i !=
    '\\''`, and it is carried for fidelity rather than because the common shape needs it: `f '' s`
    is `Set.image`, which mathlib writes constantly, but requiring a closing quote already rejects
    it (the character after the pair is a space). The input where the exception changes the answer
    is `'''`, which Lean reads as the `''` token followed by a prime.

    The body is `charLitFnAux` (`:704-716`) exactly: one character, or a backslash escape, then a
    closing `'` is REQUIRED. Requiring the closer is what makes a false positive cheap — an
    apostrophe that opens nothing (`⁻¹'`, prose in a `--` line the comment branch already ate)
    returns -1 and the caller falls through to its one-character step.
    """
    n = len(src)
    if i and is_id_rest(src[i - 1]):
        return -1
    if src[i + 1:i + 2] == "'":
        return -1
    j = i + 1
    if j >= n:
        return -1
    if src[j] == "\\":
        width = _CHAR_ESCAPES.get(src[j + 1:j + 2], 0)
        if not width:
            return -1
        j += 1 + width
    else:
        j += 1
    return j + 1 if src[j:j + 1] == "'" else -1


@dataclass(frozen=True)
class Atom:
    """One identifier written in the source, with its offset into that source."""

    text: str
    char_start: int
    is_binder: bool = False
    #: This token was reached by `.` applied to something that is not an identifier — `(f x).symm`,
    #: `⟨a, b⟩.1.le`, or a leading-dot constructor `.intro`. No library name is WRITTEN there: the
    #: constant arrives through the preceding term's type or through the expected type, exactly as in
    #: the `h.symm`-on-a-local case §3.1(a) excludes. The parser agrees — it emits no `ident` node for
    #: these — so only the lexer ever sets this, and only to stay in step with the parser.
    dot_on_term: bool = False

    @property
    def char_end(self) -> int:
        return self.char_start + len(self.text)


class ScannerStalled(RuntimeError):
    """`lean_atoms` failed to advance, or outran its budget. A defect here, not in the input.

    Raised rather than returned because there is no partial answer worth having: a dep set built
    from a truncated atom list is silently short, and silently short is what the corpus cannot
    tolerate. The message carries the offset and a window, which is what turns a 13-CPU-hour hang
    into a two-character reproduction.
    """


#: Outer-loop iterations between wall-clock checks.
#:
#: A stride is only safe if a runaway necessarily racks up iterations, and here it does: this loop
#: advances at least one character per iteration, so an input of length L yields at most L
#: iterations, while the most expensive branch (`src.find("»", i)` over the remainder) is itself
#: O(L). Total work is therefore bounded by L², and any L large enough for the quadratic term to
#: hurt is an L large enough to cross this stride many times. There is no "few iterations, each
#: enormous" shape to miss.
#:
#: 4096 rather than 65536 so the argument above does not have to hold for every branch a future
#: edit adds. Measured cost of `monotonic()` is 56 ns, so this is ~14 ps per character — against a
#: `deps_v3b` pass that takes 99 minutes.
_BUDGET_STRIDE = 1 << 12

#: Seconds one call to `lean_atoms` may take. The whole 8,344-file `deps_v3b` pass lexes in minutes,
#: and the largest single file in mathlib is 75 KB — so a scan that has spent this long on ONE
#: declaration is not slow, it is wrong. Generous by three orders of magnitude on purpose: this is a
#: backstop for the class, not a performance bound anyone should tune against.
LEAN_ATOMS_BUDGET_S = 30.0


def lean_atoms(src: str, *, budget_s: float = LEAN_ATOMS_BUDGET_S) -> list[Atom]:
    """Every identifier token in `src`, in order. String and CHAR literals and COMMENTS are skipped.

    TWO WATCHDOGS, AND THE CHEAP ONE IS THE IMPORTANT ONE
    ────────────────────────────────────────────────────
    `ce20015` cost 13 CPU-hours on a single 29.6 KB file because one branch of this scanner could
    take a decision without advancing `i`, and the outer loop re-read the same character forever.
    That bug is fixed at its site. What is added here is the invariant the bug violated, checked
    rather than argued: **every outer iteration must strictly advance `i`.** It is one integer
    comparison, it catches the entire class rather than the one instance, and unlike a timer it is
    deterministic — the same input fails the same way on every host.

    The budget is the second line, for inputs that advance but do so quadratically: `«` scans ahead
    to the next `»`, so a run of unmatched openers before one distant closer is O(n²) while
    advancing one character at a time. The progress invariant cannot see that; a clock can. It is
    checked every `_BUDGET_STRIDE` iterations so the clock costs nothing.

    Neither fires on any input in the corpus. They exist because the 77-source sweep will lex Lean
    that mathlib's 8,169 files never contained, and the failure mode this replaces is a job that
    never finishes and never says why.

    Comments are skipped in place rather than by pre-stripping, so the returned offsets still refer
    to the string the caller passed.

    Skipping them is not tidiness. Lean prose routinely contains Lean: the proof of
    `LSeries.LSeriesSummable_logMul_and_hasDerivAt` opens with
    `-- The L-series of \\`f\\` is summable at some real \\`x < re s\\`.`, and under that file's
    `open Complex` the word `re` in that sentence resolves to the real premise `Complex.re`. The
    elaborator never sees it, so the verifier's cheap stage rejected a correct human proof for a
    premise that exists only in a comment — the last of the six defects the gold-proof oracle found.

    Lean's block comments NEST, which a depth counter handles and a `find("-/")` does not.

    CHAR LITERALS ARE SKIPPED BECAUSE ONE OF THEM CAN DESYNCHRONISE THE STRING SKIPPER
    ─────────────────────────────────────────────────────────────────────────────────
    A `'"'` used to be read as three ordinary characters, so its quote OPENED the string branch:
    everything up to the next real `"` was eaten as a string, and every real string after it was
    read as code, until the count re-synced. `lean_atoms('''\\'"\\' foo « bar''')` returned ZERO
    atoms — GAP-M1-007, filed at S21c and fixed here. It is a CORRECTNESS defect, not a tidiness
    one: a `sorry` after such a literal is invisible to every consumer of this lexer, and
    `[S21].emitted_sorry_count_max = 0` is a hard gate.

    The affected set was measured before the fix landed, as this gap's entry demanded
    (`tools/measure/char_literal_audit.py`, `[m]` node1 2026-08-12, baseline `b147973`). deps_v3b's
    own population — 8,169 mathlib + 175 batteries files — moves 18 files and **0 of its 184,187
    declarations**: every changed file is a tactic/linter/meta module contributing no declaration,
    except `Mathlib.Tactic.Sat.FromLRAT`, whose one changed block is `def parseLRAT` and not one of
    its 14. So the artifact stays internally consistent and needs no re-resolve. mathlib is not
    literally free of the shape — 4 files carry 6 quote-bearing literals — it is free of it
    ANYWHERE THE CORPUS READS. The acquired corpus_v3 sources are parser- and tactic-heavy and are
    where it bites: 47 files and 155 declaration blocks over 11,443 files, concentrated in
    verso-manual (81), Regex (28) and Curve25519Dalek (17).

    The second, quieter half is every ORDINARY literal: the old lexer stepped over the opening
    quote and read the content as an identifier the closing quote extended, so `'\\n'` emitted the
    phantom atom `n'`. That is 15 of mathlib's 16 changed files.
    """
    out: list[Atom] = []
    i, n = 0, len(src)
    lit_end = -1  # index just past the LAST skipped char literal — read by the dot rule below
    last, spin, t0 = -1, 0, monotonic()
    while i < n:
        if i <= last:
            raise ScannerStalled(
                f"lean_atoms made no progress at offset {i} (char {src[i]!r}) — every branch of a "
                f"scanner must advance. Window: {src[max(0, i - 40):i + 40]!r}")
        last = i
        spin += 1
        if not spin % _BUDGET_STRIDE and monotonic() - t0 > budget_s:
            raise ScannerStalled(
                f"lean_atoms exceeded {budget_s}s at offset {i} of {n} after {spin} iterations — "
                f"advancing, but not in any useful time. Window: "
                f"{src[max(0, i - 40):i + 40]!r}")
        c = src[i]
        if c == '"':
            i += 1
            while i < n and src[i] != '"':
                i += 2 if src[i] == "\\" else 1
            i += 1
            continue
        if c == "'":
            end = _char_literal_end(src, i)
            if end > 0:
                i = lit_end = end
                continue
            # Not a literal — an apostrophe standing on its own (`f ⁻¹' s`, the second `'` of an
            # unclosed pair). Fall through to the one-character step, which is what it did before.
        if src.startswith("--", i):
            j = src.find("\n", i)
            i = n if j < 0 else j + 1
            continue
        if src.startswith("/-", i):
            depth, i = 0, i
            while i < n:
                if src.startswith("/-", i):
                    depth += 1
                    i += 2
                elif src.startswith("-/", i):
                    depth -= 1
                    i += 2
                    if depth == 0:
                        break
                else:
                    i += 1
            continue
        if c == "«" or is_id_first(c):
            start = i
            while True:
                if i < n and src[i] == "«":
                    j = src.find("»", i)
                    if j < 0:
                        # A lone `«` with no closer anywhere ahead. `break` alone left `i == start`,
                        # the emit guard below skipped, and the OUTER loop re-read the same
                        # character forever — 13 CPU-hours on `Mathlib.Tactic.Linter.Style`, the
                        # one file in 8,344 whose guillemets are unbalanced (3 `«`, 2 `»`). Step
                        # over it: the token cannot be an identifier, and a scanner's every branch
                        # must advance. Inert on every input that ever terminated, by construction.
                        if i == start:
                            i += 1
                        break
                    i = j + 1
                elif i < n and is_id_first(src[i]):
                    i += 1
                    while i < n and is_id_rest(src[i]):
                        i += 1
                else:
                    break
                # A dot continues the name only when another component follows, so the numeric
                # projection `h.1` and a sentence-final `foo.` both stop here.
                if i + 1 < n and src[i] == "." and (is_id_first(src[i + 1]) or src[i + 1] == "«"):
                    i += 1
                    continue
                break
            if i > start:
                # `.symm` in `(f x).symm` is generalised field notation, not a written name. The
                # parser emits no `ident` node for it; without this the lexer emits `symm`, which
                # resolves to the real root premise `symm` and makes a correct proof inadmissible
                # against its own gold `BASE` — measured on 5 of 200 oracle targets.
                #
                # A NUMERIC PROJECTION is the same case one hop later, and the docstring's own
                # example (`⟨a, b⟩.1.le`) was not what the first rule implemented: in `hx.2.trans`
                # the char before the dot is `2`, which is `is_id_rest`, so the dot read as
                # name-joining — but the NAME stopped at `.2` (a digit cannot start a component),
                # so everything after it arrives through the term. Measured at [S15]: the phantom
                # root-premise citation `trans`, and `differentiableAt` after `.1.` rewritten into
                # an invalid field. A digit RUN whose left end is a `.` (or the string start) is a
                # projection; a run attached to an identifier (`bar2.`) still joins.
                # THE CHAR-LITERAL HALF OF THE SAME RULE. After a STRING literal `before` is `"`,
                # which is not `is_id_rest`, so `"abc".length` reads as a dot-on-term for free.
                # After a CHAR literal `before` is its closing `'`, which IS `is_id_rest` — the
                # positional test alone reads `'a'.toNat` as name-joining and emits `toNat` as a
                # written premise citation (a real root name). The literal's recorded end breaks
                # the tie: a dot sitting exactly where a skipped literal ended is field notation
                # on that literal, same routing as the string case.
                prev = src[start - 1] if start else ""
                dot = False
                if prev == ".":
                    if start - 1 == lit_end:                 # `.` immediately after a char literal
                        dot = True
                    else:
                        j = start - 2
                        while j >= 0 and src[j].isascii() and src[j].isdigit():
                            j -= 1
                        if j == start - 2:                   # no digit run: the original rule
                            before = src[j] if j >= 0 else ""
                            dot = not (is_id_rest(before) or before == "»")
                        else:                                # digit run: projection iff `.`-led
                            dot = j < 0 or src[j] == "."
                out.append(Atom(src[start:i], start, dot_on_term=dot))
            continue
        i += 1
    return out


#: Words that can directly precede a tactic on the SAME line — `by`, the flow keywords, and the
#: combinators that take a tactic argument bare. `exact`/`refine`/`apply` are deliberately absent:
#: what follows them is a TERM, and `exact ext h` is a real premise reference.
_TACTIC_HEAD_WORDS: Final[frozenset[str]] = frozenset({
    "by", "then", "else", "do", "try", "repeat", "repeat'", "iterate",
    "all_goals", "any_goals", "focus",
})


def is_tactic_head(text: str, start: int, *, paren_heads: bool = True) -> bool:
    """Does `text[start:...]` stand where a TACTIC begins?

    Lexical, and its bias is chosen PER CALLER through `paren_heads`, because the two callers pay
    for mistakes in opposite coins. M4's rewrite guard withholds a REWRITE: a false positive costs
    one counted pointer, a false negative is an unknown-tactic parse error — so it keeps `(` and
    `{` as heads (`(induction s; simp)` is a real tactic shape). The verifier withholds a
    REJECTION: there a `(`-head would let `exact Finset.card_pos (le_trans a b)` cite past BASE
    unchallenged, so it passes `paren_heads=False` and defers only on the strong markers — line
    start, `;`, `<;>`, `·`, `=>`, an alternative `|`, a combinator word — the positions the
    measured gold-proof rejections actually came from. The `|` predecessor excludes `<|`/`||`,
    exactly as the alternative-label scan does — `exact comp <| congr x` is a term pipeline, not
    an alternative.
    """
    i = start - 1
    while i >= 0 and text[i] in " \t":
        i -= 1
    if i >= 0 and text[i] == "@":
        # `@` is transparent: `| @cons b N ihN =>` is a pattern whose label hides behind it
        # (measured at [S15]: stage 1 resolved that `cons` to `Multiset.cons` and rejected a gold
        # proof), while `exact @foo` keeps `exact` as the decider exactly as without the `@`.
        return is_tactic_head(text, i, paren_heads=paren_heads)
    if i < 0 or text[i] == "\n":
        return True                       # first token of the proof, or of its line
    c = text[i]
    if c in ";·":
        return True
    if c in "({":
        return paren_heads
    if c == "|":
        return not (i > 0 and text[i - 1] in "|<")
    if c == ">":
        return text[i - 2:i + 1] == "<;>" or text[i - 1:i + 1] == "=>"
    if is_id_rest(c):
        j = i
        while j >= 0 and is_id_rest(text[j]):
            j -= 1
        return text[j + 1:i + 1] in _TACTIC_HEAD_WORDS
    return False


# ══ resolution ═══════════════════════════════════════════════════════════════════════════════════

_ROOT_PREFIX: Final[str] = "_root_."


@dataclass(frozen=True)
class Scopes:
    """The name-resolution context of one declaration, taken exactly rather than reconstructed."""

    namespace: str                       # `full_name` minus `.source_name`
    opens: tuple[str, ...] = ()          # file-level `open`s plus this declaration's own prefix
    module: str = ""                     # for private-name visibility

    @property
    def namespace_prefixes(self) -> tuple[str, ...]:
        """`A.B.C` -> `("A.B.C", "A.B", "A")`. Longest first: the enclosing namespace wins."""
        if not self.namespace:
            return ()
        parts = self.namespace.split(".")
        return tuple(".".join(parts[:i]) for i in range(len(parts), 0, -1))


def namespace_of(full_name: str, source_name: str = "") -> str:
    """The namespace in force inside a declaration's body: `full_name` minus its LAST component.

    Exact, because `full_name` is the elaborator's. `theorem foo` inside `namespace Nat` and
    `theorem Nat.foo` at the root both give `"Nat"`, and that is not an approximation of the second
    case — Lean opens the namespace a dotted declaration NAME introduces, for the body of that
    declaration.

    Measured against the REPL at `0cc6026`, which is the only reason this is written this way:

        theorem Foo.a : True := trivial
        theorem Foo.b : True := a          -- CLEAN: `a` resolves to `Foo.a`
        theorem b2    : True := a          -- Unknown identifier `a`
        theorem Foo.Bar.c : True := a      -- CLEAN: the prefix walk reaches `Foo.a`

    An earlier version returned `full_name` minus `source_name`, on the reasoning that
    `theorem Nat.foo` is "not *inside* `Nat`". The gold-proof oracle refuted it:
    `Mathlib/NumberTheory/Height/MvPolynomial.lean` writes `private lemma Height.iSup_fun_eq_max`
    with no `namespace Height` anywhere in the file, and its proof cites bare `max_eq_iSup`, which is
    `Height.max_eq_iSup` and resolves no other way.

    `source_name` is accepted and ignored, so existing callers keep working; it is what the old rule
    needed and the new rule does not.
    """
    del source_name
    head, _, last = full_name.rpartition(".")
    return head if last else ""


def parse_opens(prefix_source: str) -> tuple[str, ...]:
    """`open`ed namespaces named in a declaration's own `open … in` / `set_option … in` prefix.

    `open scoped X` is deliberately included. It does not bring `X`'s *names* into scope, only its
    scoped notation and instances, so including it can only ADD a resolution candidate that Lean
    would not have offered. That direction is safe here because a candidate is only accepted when it
    names a real constant AND, corpus-wide, is cross-checked against the elaborator's own
    `usedConstants`; the opposite error — missing an `open` — would silently drop real premises.
    """
    out: list[str] = []
    for line in prefix_source.splitlines():
        s = line.strip()
        if not s.startswith("open "):
            continue
        body = s[len("open "):]
        if body.startswith("scoped "):
            body = body[len("scoped "):]
        # `open Foo Bar in`, `open Foo.Bar`, `open Foo in theorem …` — stop at `in`, and stop at a
        # `(` because `open Foo (a b)` imports only the listed names.
        for tok in body.replace("(", " ( ").split():
            if tok in ("in", "("):
                break
            out.append(tok)
    return tuple(out)


@dataclass(frozen=True)
class Resolution:
    """How one written token resolved. `via` is the rule that fired, for auditing."""

    token: str
    name: str
    via: str                             # root | namespace | open | explicit | private
    n_candidates: int = 1


def resolve(token: str, scopes: Scopes, universe: NameUniverse, *,
            prefer: frozenset[str] = frozenset(),
            blocked: frozenset[str] = frozenset()) -> Resolution | None:
    """Lean's name resolution for one written token. `None` when nothing in the environment matches.

    `prefer` is the elaborator's own answer where we have it (the union of `usedConstants` over the
    declaration's tactic spans). It never invents a resolution — it only decides between candidates
    that all name real constants, which is exactly the case where the file-level `open` list is an
    over-approximation and Lean had a smaller one in scope.

    `blocked` are names bound locally; a candidate whose head component is one of them is refused,
    which is what stops `sq.le` from resolving through a local called `sq`.

    A dotted token that does not resolve whole falls back to its longest resolving PREFIX, because
    `Finset.val_le_iff.mpr` is a written reference to `Finset.val_le_iff` with `Iff.mp` applied by
    dot notation. Measured on `Mathlib/Data/Finset/Card.lean`, the un-prefixed resolver lost
    `val_le_iff.mpr`, `card_attach.symm` and `nonempty_iff_ne_empty.symm` this way. The fallback is
    deliberately not extended to `s.attach`, where `s` is a local: no constant is written there, the
    name arrives through `s`'s type, and Appendix A4 names exactly that as the v1 extractor's
    over-count.
    """
    if token.startswith(_ROOT_PREFIX):
        bare = token[len(_ROOT_PREFIX):]
        if bare in universe:
            return Resolution(token, bare, "explicit")
        return None

    if token.split(".", 1)[0] in blocked:
        return None

    candidates: list[tuple[str, str]] = []
    for p in scopes.namespace_prefixes:
        candidates.append((f"{p}.{token}", "namespace"))
    for o in reversed(scopes.opens):
        candidates.append((f"{o}.{token}", "open"))
    candidates.append((token, "root"))
    # An `open` target is ITSELF resolved relative to the enclosing namespace: `open Limits`
    # inside `namespace CategoryTheory` opens `CategoryTheory.Limits`, and a resolver offering
    # only root `Limits.…` cannot reach what that file's proofs actually cite ([S15] failure 2:
    # `Sigma.desc` under `open Limits` means `CategoryTheory.Limits.Sigma.desc` in the file, while
    # the import-Mathlib dump also holds `CategoryTheory.Sigma.desc`, which the namespace rule
    # ranks first — `prefer`, the elaborator's own answer, is what disambiguates).
    #
    # Ranked LAST, below root, and the rank is a measured decision, not a style choice. Offered in
    # open-rank position, these candidates flipped 19 of 200 regenerated-fixture rows' deps and
    # broke admissibility on rows where the two sides' `prefer` differ in reach — extraction's
    # comes from the source's tactic spans, stage 2's from the candidate's own elaboration, and a
    # capture that only ONE side's `prefer` overrides puts the citation outside BASE
    # (`DerivedCategory.Q`, `Complex.reCLM` — measured 2026-08-03). Ranked last, a relative-open
    # candidate wins only when nothing else names a constant (pure added reach, identical on both
    # sides) or when `prefer` selects it (the elaborator's answer, identical on both sides by
    # construction). Resolving the open target exactly would need the namespace TABLE, not the
    # constant table — this is the over-approximation that cannot outrank the table it extends.
    for o in reversed(scopes.opens):
        for p in scopes.namespace_prefixes:
            candidates.append((f"{p}.{o}.{token}", "open"))

    hits: list[tuple[str, str]] = []
    for name, via in candidates:
        if name in universe:
            # `open` does not bring a `protected` name into scope. Reaching it through the
            # enclosing namespace or by writing it out in full is still fine.
            if via == "open" and universe.is_protected(name):
                continue
            hits.append((name, via))
        elif scopes.module and universe.private_modules.get(name) == scopes.module:
            hits.append((name, "private"))

    if not hits:
        if "." in token:
            head, _, _ = token.rpartition(".")
            inner = resolve(head, scopes, universe, prefer=prefer, blocked=blocked)
            if inner is not None:
                return Resolution(token, inner.name, "prefix", inner.n_candidates)
        return None
    for name, via in hits:
        if name in prefer:
            return Resolution(token, name, via, len(hits))
    name, via = hits[0]
    return Resolution(token, name, via, len(hits))


# ══ local binders ════════════════════════════════════════════════════════════════════════════════

#: Tokens after which the following identifiers are BINDING occurrences.
_BINDING_HEADS: Final[frozenset[str]] = frozenset({
    "fun", "intro", "intros", "rintro", "obtain", "have", "let", "set", "suffices", "next",
    "case", "∀", "∃", "λ", "Σ", "Π", "with", "generalizing", "rcases", "∑", "∏", "⨆", "⨅",
})
#: Characters that end a binder group.
_BINDER_STOP: Final[frozenset[str]] = frozenset({",", "=", ":", "⟩", ")", "}", "]", "|"})


def local_binders(stmt_source: str, proof_source: str | None, *,
                  stop_at_colon: bool = False) -> frozenset[str]:
    """Names bound locally, by a deliberately over-collecting scan. NEVER load-bearing.

    The corpus pass takes binders from the infotree's `isBinder`, which is the elaborator's answer.
    This exists for `verify.py`'s cheap stage, where a *generated* proof has no infotree yet, and
    there over-collection is the safe direction: it can only cost an early rejection, never grant an
    admission, because stage 2 re-derives admissibility from the parser.

    Sized by measurement rather than by ambition: the environment declares **no single-letter
    root-level Mathlib name at all**, and of the common local names only `sq` and `abs` resolve to a
    premise. So the cases this must catch are few, and the ones it misses are visible.

    `stop_at_colon` NARROWS the step-2 scan, and the default is False for a reason that is
    a property of `verify.py` rather than a preference. Stage 1 there *may fail to reject,
    never wrongly reject* (`scmd/lean/verify.py:34`), and over-collection is one of the
    three things that buy it that asymmetry: a library name mistaken for a local is simply
    not challenged. Narrowing the set moves in the FORBIDDEN direction there — a local no
    longer recognised becomes a challenged atom and a wrong rejection stage 2 never
    revisits. So the narrow scan is opt-in and only `scmd.tok.align` opts in, where the
    trade runs the other way: align has no stage 2, and an over-collected name costs a
    pointer label permanently, in a frozen array (GAP-M4-002).

    What it changes: step 2 stops at a bare `:` as well as at `:=`. `have key :
    Nat.succ_pos n := Nat.succ_pos n` otherwise swallows the TYPE and collects
    `Nat.succ_pos` as a binder. `:=` behaves identically under both settings — it stops at
    the same index either way — so the only occurrences affected are bare-colon ones.
    `_BINDER_STOP` already contained `:` and had no reader; this is the rule it described.
    """
    names: set[str] = set()

    # 1. Statement binder groups: the names inside a top-level `(…)`, `{…}`, `[…]`, `⦃…⦄` up to that
    #    group's `:`. `theorem foo (n k : Nat) (h : 0 < n) : …` binds n, k and h.
    for a, b in _top_level_groups(stmt_source):
        group = stmt_source[a:b]
        head = group.split(":", 1)[0] if ":" in group else group
        names.update(t.text for t in lean_atoms(head))

    # 2. Binding heads in either half: `fun x y =>`, `intro a b`, `obtain ⟨p, q⟩`, `have h :`, …
    for text in (stmt_source, proof_source or ""):
        for a in lean_atoms(text):
            if a.text not in _BINDING_HEADS:
                continue
            # A comma ENDS a quantifier's binder group (`∀ x, …`) but SEPARATES an anonymous
            # constructor pattern (`obtain ⟨p, q⟩`), where stopping at it drops every name after
            # the first.
            stops_at_comma = a.text in ("∀", "∃", "Σ", "Π", "∑", "∏", "⨆", "⨅")
            stop = len(text)
            for k in range(a.char_end, len(text)):
                if (text.startswith("=>", k) or text.startswith("↦", k)
                        or text.startswith(":=", k) or text[k] in ";\n"
                        or (stop_at_colon and text[k] == ":")
                        or (stops_at_comma and text[k] == ",")):
                    stop = k
                    break
            names.update(t.text for t in lean_atoms(text[a.char_end:stop])
                         if t.text not in NON_IDENTIFIER_TOKENS)

    names.discard("")
    return frozenset(names)


_OPEN_BRACKETS: Final[str] = "({[⦃"
_CLOSE_BRACKETS: Final[str] = ")}]⦄"


def _top_level_groups(src: str) -> Iterator[tuple[int, int]]:
    """Spans strictly inside each depth-1 bracket group, so nested groups are not yielded twice."""
    depth, start = 0, -1
    for i, ch in enumerate(src):
        if ch in _OPEN_BRACKETS:
            depth += 1
            if depth == 1:
                start = i + 1
        elif ch in _CLOSE_BRACKETS:
            if depth == 1 and start >= 0:
                yield (start, i)
            depth = max(0, depth - 1)


# ══ the dependency set of one declaration ════════════════════════════════════════════════════════


@dataclass(frozen=True)
class DepResolution:
    """The §3.1(a) dependency set of one theorem, plus everything needed to audit it."""

    full_name: str
    module: str
    #: The premises. This is `BASE`'s gold content and what `|deps|` counts.
    deps: tuple[str, ...] = ()
    #: Resolved, but part of `A` (§3) — free to the model, never a premise.
    ambient: tuple[str, ...] = ()
    #: Written tokens that named nothing in the environment: local hypotheses, binders, `this`,
    #: dot-notation on a local, tactic configuration atoms.
    unresolved: tuple[str, ...] = ()
    #: Deps the elaborator's own `usedConstants` confirms. The over-count detector of plan M1-C-05.
    confirmed: tuple[str, ...] = ()
    #: Deps NOT in `usedConstants`. Expected to be non-empty and legitimate: a `simp [foo]` argument
    #: that never fires is written, must be in `BASE` for the gold proof to elaborate, and leaves no
    #: trace in the proof term.
    unconfirmed: tuple[str, ...] = ()
    #: Binder names seen, so a corpus pass can assert `deps ∩ binders = ∅`.
    binders: tuple[str, ...] = ()
    #: Binder-named tokens that WOULD have resolved to a premise had `isBinder` been ignored. This
    #: is Appendix A4's over-count, counted rather than described: each one is a local hypothesis the
    #: v1 regex extractor would have put into `BASE`. `config/gates.toml` pre-registers
    #: `local_hyps_in_deps_max = 0`; this is the number that makes the zero mean something.
    shadowed: tuple[str, ...] = ()
    #: `x.foo` where `x` is a local — generalised field notation, which reaches a constant through
    #: the local's TYPE rather than by naming it. Excluded by §3.1(a) and by Appendix A4, counted
    #: here because it is the other half of the v1 over-count and the size of it is a finding.
    dot_on_local: tuple[str, ...] = ()
    #: Deps whose token matched more than one constant, so the winner came from `prefer` or from the
    #: longest-prefix tie-break rather than from an unambiguous match. `verify.py`'s stage 1 has no
    #: `usedConstants` and therefore no `prefer`, so it must not REJECT on one of these — it would be
    #: rejecting a name it resolved differently than the elaborator will.
    ambiguous: tuple[str, ...] = ()
    n_atoms: int = 0
    n_ambiguous: int = 0

    @property
    def n_deps(self) -> int:
        return len(self.deps)

    def as_dict(self) -> dict[str, Any]:
        return {"full_name": self.full_name, "module": self.module, "deps": list(self.deps),
                "n_deps": len(self.deps), "n_ambient": len(self.ambient),
                "n_unresolved": len(self.unresolved), "n_confirmed": len(self.confirmed),
                "n_unconfirmed": len(self.unconfirmed), "n_atoms": self.n_atoms,
                "n_ambiguous": self.n_ambiguous, "n_binders": len(self.binders),
                # The NAMES, not just the count: an occurrence whose resolution was a
                # coin flip must not be rewritten, and the only module that can know which
                # those are is this one ([S15], `E-open-ambiguity-is-resolved-by-elaboration`).
                "ambiguous": list(self.ambiguous),
                "unconfirmed": list(self.unconfirmed),
                "shadowed": list(self.shadowed), "n_dot_on_local": len(self.dot_on_local)}


def resolve_deps(*, full_name: str, source_name: str, module: str, atoms: Sequence[Atom],
                 universe: NameUniverse, opens: Sequence[str] = (),
                 prefix_source: str = "", used_constants: Iterable[str] = (),
                 extra_binders: Iterable[str] = ()) -> DepResolution:
    """Resolve one declaration's written identifiers into premises, ambient facts and locals.

    `atoms` carries `is_binder` when it came from the infotree, which is the authoritative source.
    A binder's name shadows any global of the same name for the whole declaration — measured, the
    only common collisions are `sq` and `abs`, but `local_hyps_in_deps_max = 0` is a hard gate.

    `extra_binders` names locals that are in scope but NOT in `atoms`, which happens whenever the
    atom window is the proof alone: the statement's own binders bind inside it. `verify.py` passes
    the elaborator's `isBinder` names over the statement range; its stage 1, which has no infotree,
    passes `local_binders`. Both only ever add to the blocked set, so this parameter can make a
    result more permissive and never less — the direction the module docstring requires.
    """
    scopes = Scopes(namespace=namespace_of(full_name, source_name),
                    opens=tuple(opens) + parse_opens(prefix_source),
                    module=module)
    prefer = frozenset(used_constants)

    binders = {a.text for a in atoms if a.is_binder} | set(extra_binders)
    deps: dict[str, None] = {}
    ambient: dict[str, None] = {}
    unresolved: dict[str, None] = {}
    shadowed: dict[str, None] = {}
    n_ambiguous = 0

    blocked = frozenset(binders)
    dot_on_local: dict[str, None] = {}
    ambiguous: dict[str, None] = {}

    for a in atoms:
        tok = a.text
        if tok in NON_IDENTIFIER_TOKENS:
            continue
        if a.dot_on_term:
            dot_on_local[tok] = None
            continue
        if a.is_binder or tok in binders:
            # A local shadows any global of the same name. Resolve it anyway, purely to count how
            # often ignoring that would have manufactured a premise — Appendix A4's defect, measured.
            r = resolve(tok, scopes, universe, prefer=prefer)
            if r is not None and universe.is_premise(r.name):
                shadowed[tok] = None
            continue
        if "." in tok and tok.split(".", 1)[0] in binders:
            # `s.attach`, `h.symm`: generalised field notation on a LOCAL. No constant is written —
            # the name is reached through the local's type — so §3.1(a) excludes it, and Appendix A4
            # names it as one of the two things the v1 regex over-counted. Counted, not silent.
            dot_on_local[tok] = None
            continue
        r = resolve(tok, scopes, universe, prefer=prefer, blocked=blocked)
        if r is None:
            unresolved[tok] = None
            continue
        if r.n_candidates > 1:
            n_ambiguous += 1
            ambiguous[r.name] = None
        if universe.is_premise(r.name):
            deps[r.name] = None
        else:
            ambient[r.name] = None

    confirmed = tuple(d for d in deps if d in prefer)
    unconfirmed = tuple(d for d in deps if d not in prefer)
    return DepResolution(
        full_name=full_name, module=module,
        deps=tuple(deps), ambient=tuple(ambient), unresolved=tuple(unresolved),
        confirmed=confirmed, unconfirmed=unconfirmed, binders=tuple(sorted(binders)),
        shadowed=tuple(sorted(shadowed)), dot_on_local=tuple(sorted(dot_on_local)),
        ambiguous=tuple(sorted(ambiguous)),
        n_atoms=len(atoms), n_ambiguous=n_ambiguous,
    )


# ══ identifier tokens from an infotree ═══════════════════════════════════════════════════════════


def ident_atoms(nodes: Sequence[dict[str, Any]], source: str, index: LineIndex, *,
                char_start: int, char_end: int,
                max_depth: int = 60) -> tuple[list[Atom], int]:
    """`TermInfo` `ident` nodes inside `[char_start, char_end)`, SNAPPED to the lexer's atoms.
    Returns `(atoms, n_macro_dropped)`.

    THE DIVISION OF AUTHORITY, LEARNED THE EXPENSIVE WAY AT [S15]
    ────────────────────────────────────────────────────────────
    A node's `stx.kind` describes the syntax AFTER macro expansion while its `range` points at the
    surface syntax that produced it, and [S15]'s re-measurements established that the range is
    trustworthy about WHERE a term reference happened and untrustworthy about its EXTENT — in both
    directions at once:

      * a range can be a FRAGMENT of the written identifier — one character inside
        `Profinite.NobelingProof.isClosed_proj`, whose slice `e` lexes cleanly and resolves to a
        real premise the source never writes (the original failure 3);
      * a fragment can also be the ONLY node a citation gets — `cast_ne_zero` reported without its
        `Nat.` component, `Q` without its `.map` — so REJECTING non-aligned ranges silently drops
        real deps and re-breaks the oracle from the recall side (measured: `Nat.cast_ne_zero`,
        `DerivedCategory.Q` vanished from BASE and stage 2 rejected their own gold proofs);
      * and a range can cover a whole macro expansion — `Iff` over `((a ↔ b) ↔ c) ↔ …`,
        `Iff.intro` over an entire `⟨…⟩` proof body — where NO identifier is written at all.

    So the rule is neither accept-as-is nor reject: the LEXER is the authority on what identifier
    is written at a position, and the node only attests that a term reference happened there. A
    node whose range falls inside exactly one lexer atom SNAPS to that atom — full text, the
    atom's own `dot_on_term` flag (`(hf y hy).trans` stays generalised field notation, exactly as
    the lexer path says) — and a node whose range spans no atom or more than one is the macro
    artefact, dropped and counted. §3.1(a) is preserved by construction: every emitted atom IS an
    identifier the source writes.

    `isBinder` is trusted only when the range matches the atom EXACTLY: a mis-ranged node's flag
    describes the pretty-printed entity, not the surface atom, and one wrongly-marked binder
    poisons every occurrence of that name via the shadow set.

    Duplicates are real (one node per elaboration attempt) and dedup is by the SNAPPED span, so
    several fragments of one atom emit it once. Ordering follows the source, not the tree.
    """
    lex = [t for t in lean_atoms(source) if char_start <= t.char_start and t.char_end <= char_end]
    starts = [t.char_start for t in lex]
    out: list[Atom] = []
    seen: set[tuple[int, int, bool]] = set()
    n_macro = 0

    def walk(ns: Sequence[dict[str, Any]], depth: int) -> None:
        nonlocal n_macro
        if depth > max_depth:
            return
        for n in ns:
            node = n.get("node") or {}
            stx = node.get("stx") or {}
            if str(n.get("kind")) == "TermInfo" and str(stx.get("kind")) == "ident":
                rng = stx.get("range") or {}
                st, fi = rng.get("start"), rng.get("finish")
                if st and fi:
                    try:
                        a = index.offset(Pos(int(st["line"]), int(st["column"])))
                        b = index.offset(Pos(int(fi["line"]), int(fi["column"])))
                    except Exception:  # noqa: BLE001 — a node we cannot place is not fatal
                        a = b = -1
                    if 0 <= a < b and char_start <= a and b <= char_end:
                        i = _bisect_right(starts, a) - 1
                        t = lex[i] if i >= 0 else None
                        if t is None or a < t.char_start or b > t.char_end:
                            n_macro += 1
                            continue
                        exact = (a == t.char_start and b == t.char_end)
                        key = (t.char_start, t.char_end,
                               exact and bool(node.get("isBinder")))
                        if key in seen:
                            continue
                        seen.add(key)
                        out.append(Atom(t.text, t.char_start,
                                        exact and bool(node.get("isBinder")),
                                        dot_on_term=t.dot_on_term))
            walk(n.get("children") or (), depth + 1)

    walk(nodes, 0)
    out.sort(key=lambda x: (x.char_start, x.text))
    return out, n_macro
