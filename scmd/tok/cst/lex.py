"""Lean 4's lexer, ported from the pinned toolchain: what `cst2k` cuts a text into before it decides
what each piece is (tokenizer proposal §4.4).

THE SOURCE OF TRUTH
───────────────────
Every rule here is a line of Lean v4.33.1 (githash `819816b2`, the toolchain the v5e database was
built with), and each function names the definition it ports:
- identifier characters: `Init/Meta/Defs.lean:97-142` (`isLetterLike`, `isSubScriptAlnum`,
  `isIdFirst`, `isIdRest`, `«`/`»`). v4.33.1 widened `isLetterLike` to Latin-1 and Latin
  Extended-A letters and `isSubScriptAlnum` to U+2C7C; the older prototypes in this repo predate it;
- whitespace and comments: `Lean/Parser/Basic.lean:563-585` (`whitespace`);
- numbers: `:817-919` (`takeDigitsFn`, `decimalNumberFn`, `binNumberFn`, `octalNumberFn`,
  `hexNumberFn`, `numberFnAux`), and a field index `:1977-1985` (`fieldIdxFn`);
- identifiers against tokens: `:921-1013` (`isIdCont`, `isToken`, `mkIdResult`, `identFnAux`);
- the dispatch: `:1027-1055` (`tokenFnAux`).

The rules were checked unchanged in v4.34.0 (githash `293d5d0c`, the v6a release's toolchain):
`Defs.lean` is identical and the `Basic.lean` ranges above are identical but for `:947`, where
`mkTokenAndFixPos`'s forbidden-token test reads the parser context's `forbiddenTks` instead of
`forbiddenTk?` — a context this port does not carry at either version; `fieldIdxFn` is
`:2016-2024` there.

The token table is Lean's own (`scmd-probe tokens`), and each artifact carries the one dumped at
its own toolchain's githash: `cst2k`'s from `import Mathlib` at v4.33.1 (`819816b2`, scmd-bench
4b5e7cf), `cst2k_v6`'s from `Mathlib` plus the v6a FLT/NS modules at v4.34.0 (`293d5d0c`) — the
GLOBAL table, and per namespace the SCOPED tokens an `open` of it activates. A text is lexed with
the global table plus the scoped sets its caller says are open (`TokenTable.matcher`). A render is
printed in the root scope, so its set is empty.

WHAT IS NOT LEAN'S, AND WHY
───────────────────────────
- Lean lexes on demand, inside the parser. Two parsers read characters the token function would
  read otherwise: `fieldIdx` (`h.2.1`: digits only, after a projection `.`) and `rawIdent` (an
  identifier after that `.`, read without the keyword check). The first is reproduced
  (`FIELD_IDX`), because the token function would read `2.1` as one scientific literal; the second
  differs only for a projection named like a keyword, and is not.
- Where Lean would stop with "unexpected token" (a character no token of the table starts and no
  identifier can start), the lexer emits that one character as a `CHAR` lexeme instead of failing.
  It happens only when the table is not the text's own (a local notation, or a scope the caller
  did not open), and `symbols` counts it.
- Everything the database's texts must not contain is a `LexRefusal` with a named reason
  (Article 6): a comment (Article 13: the texts are comment-free, so one is a defect upstream), a
  string, character, raw-string or name literal (`literal_unsupported`, proposal §4.7, Q8), a tab
  or a carriage return (`whitespace_unsupported`: Lean rejects both), an unterminated `«`, and a
  numeral Lean itself would reject (`lex_error`).

Offsets are CODE POINTS, as everywhere in the database; `isToken`'s comparison is in UTF-8 bytes,
as Lean's is (`utf8ByteSize ≥ byteDistance`).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Final, Iterable, Mapping, Sequence

# ══ characters (Init/Meta/Defs.lean:97-142, Init/Data/Char/Basic.lean:97-150) ══════════════════════


def is_letter_like(c: str) -> bool:
    """`isLetterLike` (Defs.lean:101-109)."""
    v = ord(c)
    return ((0x3B1 <= v <= 0x3C9 and v != 0x3BB)                    # lower greek, but lambda
            or (0x391 <= v <= 0x3A9 and v != 0x3A0 and v != 0x3A3)  # upper greek, but Pi and Sigma
            or (0x3CA <= v <= 0x3FB)                                # Coptic letters
            or (0x1F00 <= v <= 0x1FFE)                              # polytonic Greek
            or (0x2100 <= v <= 0x214F)                              # letter-like block
            or (0x1D49C <= v <= 0x1D59F)                            # script, double-struck, Fraktur
            or (0x00C0 <= v <= 0x00FF and v != 0x00D7 and v != 0x00F7)  # Latin-1 but × and ÷
            or (0x0100 <= v <= 0x017F))                             # Latin Extended-A


def is_numeric_subscript(c: str) -> bool:
    """`isNumericSubscript` (Defs.lean:111-112): `₀`…`₉`."""
    return 0x2080 <= ord(c) <= 0x2089


def is_sub_script_alnum(c: str) -> bool:
    """`isSubScriptAlnum` (Defs.lean:114-118)."""
    v = ord(c)
    return (0x2080 <= v <= 0x2089 or 0x2090 <= v <= 0x209C or 0x1D62 <= v <= 0x1D6A
            or v == 0x2C7C)


def _ascii_alpha(c: str) -> bool:
    """`Char.isAlpha`: ASCII letters only (Char/Basic.lean:121)."""
    return ("a" <= c <= "z") or ("A" <= c <= "Z")


def _ascii_digit(c: str) -> bool:
    """`Char.isDigit`: ASCII digits only (Char/Basic.lean:129)."""
    return "0" <= c <= "9"


def is_id_first(c: str) -> bool:
    """`isIdFirst` (Defs.lean:120-121)."""
    return _ascii_alpha(c) or c == "_" or is_letter_like(c)


def is_id_rest(c: str) -> bool:
    """`isIdRest` (Defs.lean:133-134)."""
    return (_ascii_alpha(c) or _ascii_digit(c) or c in "_'!?" or is_letter_like(c)
            or is_sub_script_alnum(c))


ID_BEGIN_ESCAPE: Final[str] = "«"
ID_END_ESCAPE: Final[str] = "»"


def is_identifier_shaped(s: str) -> bool:
    """A string Lean's identifier scan would read whole as one undotted part: an identifier start,
    then identifier characters. The tokens of this shape (`fun`, `by`, `at`, `ℕ`) are KEYWORDS, and
    a space between two such lexemes is one the lexer needs (`symbols`, the forced space)."""
    return bool(s) and is_id_first(s[0]) and all(is_id_rest(c) for c in s[1:])


# ══ lexemes ═══════════════════════════════════════════════════════════════════════════════════════

#: A token of the table (keyword or symbol).
TOKEN: Final[str] = "token"
#: An identifier: undotted or dotted, escaped parts allowed. `pieces` gives each part's span.
IDENT: Final[str] = "ident"
#: A numeric or scientific literal (`numberFnAux`).
NUM: Final[str] = "num"
#: A projection's index (`h.2`): digits, read by `fieldIdx` after a `.` with no space before it.
FIELD_IDX: Final[str] = "field_idx"
#: One character no token starts and no identifier can start (see the module docstring).
CHAR: Final[str] = "char"

LEXEME_KINDS: Final[tuple[str, ...]] = (TOKEN, IDENT, NUM, FIELD_IDX, CHAR)

#: Refusal reasons (Article 6: a row this lexer cannot represent is refused under a named reason).
COMMENT: Final[str] = "comment"
LITERAL: Final[str] = "literal_unsupported"
WHITESPACE: Final[str] = "whitespace_unsupported"
ESCAPE: Final[str] = "unterminated_escape"
LEX_ERROR: Final[str] = "lex_error"
REFUSALS: Final[tuple[str, ...]] = (COMMENT, LITERAL, WHITESPACE, ESCAPE, LEX_ERROR)


class LexRefusal(ValueError):
    """The text holds something cst2k does not represent. `reason` is one of `REFUSALS`."""

    def __init__(self, reason: str, pos: int, detail: str = ""):
        super().__init__(f"{reason} at {pos}" + (f": {detail}" if detail else ""))
        self.reason = reason
        self.pos = pos


@dataclass(frozen=True, slots=True)
class Lexeme:
    kind: str
    start: int
    end: int
    #: IDENT only: each dotted part's `[start, end)`, guillemets included; the dots lie between.
    pieces: tuple[tuple[int, int], ...] = ()


# ══ the token table ═══════════════════════════════════════════════════════════════════════════════


class Matcher:
    """Longest-prefix match over one token set (Lean's trie `matchPrefix`)."""

    __slots__ = ("_by_first", "tokens")

    def __init__(self, tokens: Iterable[str]):
        self.tokens: frozenset[str] = frozenset(t for t in tokens if t)
        by: dict[str, list[str]] = {}
        for t in self.tokens:
            by.setdefault(t[0], []).append(t)
        self._by_first = {c: tuple(sorted(v, key=lambda t: (-len(t), t))) for c, v in by.items()}

    def match(self, text: str, i: int) -> str | None:
        """The longest token that `text[i:]` starts with, or None."""
        for t in self._by_first.get(text[i], ()):
            if text.startswith(t, i):
                return t
        return None


class TokenTable:
    """Lean's token table for one environment: the global tokens, and the scoped tokens of each
    namespace, which an `open` (or a `namespace`) of that namespace activates."""

    def __init__(self, global_tokens: Iterable[str], scoped: Mapping[str, Iterable[str]] | None = None,
                 *, lean_githash: str = "", source: str = ""):
        self.global_tokens: frozenset[str] = frozenset(global_tokens)
        self.scoped: dict[str, frozenset[str]] = {ns: frozenset(v) for ns, v in (scoped or {}).items()}
        self.lean_githash = lean_githash
        self.source = source
        self._global = Matcher(self.global_tokens)

    @classmethod
    def load(cls, path: str | Path) -> "TokenTable":
        """`scmd-probe tokens`' JSON: `{"global": [...], "scoped": {ns: [...]}, "lean_githash"}`."""
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(d["global"], d.get("scoped") or {}, lean_githash=d.get("lean_githash", ""),
                   source=str(path))

    def matcher(self, namespaces: Iterable[str] = ()) -> Matcher:
        """The matcher for the global table, the scoped tokens of `namespaces` (those the dump does
        not know contribute nothing), and every `notation_fronts` token."""
        key = frozenset(ns for ns in namespaces if ns in self.scoped)
        return self._cached(key)

    @lru_cache(maxsize=512)
    def _cached(self, key: frozenset[str]) -> Matcher:
        toks = set(self.global_tokens) | self.notation_fronts()
        for ns in key:
            toks |= self.scoped[ns]
        return Matcher(toks)

    @lru_cache(maxsize=1)
    def notation_fronts(self) -> frozenset[str]:
        """Scoped tokens that begin like an identifier and are not one (`MDiffAt[`, `𝓝[`, `C(`,
        `ℝ≥0`). They are on in every scope. The delaborator prints scoped notation in a render, whose
        root scope does not hold it (GAP-M2-037's `notation_front`), and without its token the front
        lexes as an identifier no reference explains. No identifier can be read as one of these: an
        identifier stops where the token goes on, and the token is the longer match."""
        return frozenset(t for t in self.scoped_only() if is_id_first(t[0]) and not is_identifier_shaped(t))

    @lru_cache(maxsize=1)
    def scoped_words(self) -> frozenset[str]:
        """Scoped tokens shaped like an identifier (`𝓝`, `π`, `AffineSpace`, `α_`): in a scope that
        does not open them they lex as identifiers, and `symbols` reads one that no reference or
        local explains as notation."""
        return frozenset(t for t in self.scoped_only() if is_identifier_shaped(t))

    def scoped_only(self) -> frozenset[str]:
        """Every token that some namespace's scope adds and the global table lacks."""
        out: set[str] = set()
        for v in self.scoped.values():
            out |= v
        return frozenset(out - self.global_tokens)

    def __hash__(self) -> int:              # lru_cache on a method keys on `self`
        return id(self)


# ══ the lexer ═════════════════════════════════════════════════════════════════════════════════════


def _byte_len(s: str) -> int:
    return len(s.encode("utf-8"))


def _skip_whitespace(text: str, i: int) -> int:
    """`whitespace` (Basic.lean:563-585), minus what it would skip and this corpus must not hold."""
    n = len(text)
    while i < n:
        c = text[i]
        if c == " " or c == "\n":
            i += 1
        elif c == "\t" or c == "\r":
            raise LexRefusal(WHITESPACE, i, repr(c))
        elif c == "-" and text.startswith("--", i):
            raise LexRefusal(COMMENT, i, "line comment")
        elif c == "/" and text.startswith("/-", i):
            # `/--` and `/-!` are doc-comment TOKENS to Lean, and comments to Article 13 all the same
            raise LexRefusal(COMMENT, i, "block or doc comment")
        else:
            return i
    return i


def _take_digits(text: str, i: int, is_digit, need_digit: bool) -> int:
    """`takeDigitsFn` (Basic.lean:817-829): `many ('_'* digit+)`; a `_` must be followed by a digit."""
    n = len(text)
    while True:
        if i >= n:
            if need_digit:
                raise LexRefusal(LEX_ERROR, i, "digit expected")
            return i
        c = text[i]
        if c == "_":
            need_digit = True
            i += 1
        elif is_digit(c):
            need_digit = False
            i += 1
        elif need_digit:
            raise LexRefusal(LEX_ERROR, i, "digit expected")
        else:
            return i


def _get(text: str, i: int) -> str:
    """`String.get` past the end returns `default`, which is `'A'`; reproduced where Lean reads it."""
    return text[i] if i < len(text) else "A"


def _number(text: str, i: int) -> int:
    """`numberFnAux` (Basic.lean:900-919) from a digit at `i`; returns the literal's end."""
    if text[i] == "0":
        nxt = _get(text, i + 1)
        if nxt in "bB":
            return _take_digits(text, i + 2, lambda c: c in "01", True)
        if nxt in "oO":
            return _take_digits(text, i + 2, lambda c: "0" <= c <= "7", True)
        if nxt in "xX":
            return _take_digits(text, i + 2, lambda c: _ascii_digit(c) or "a" <= c <= "f"
                                or "A" <= c <= "F", True)
        return _decimal(text, i + 1)
    return _decimal(text, i + 1)


def _decimal(text: str, i: int) -> int:
    """`decimalNumberFn` (Basic.lean:831-882), entered after the first digit."""
    n = len(text)
    i = _take_digits(text, i, _ascii_digit, False)
    if i >= n:
        return i
    c = text[i]
    if c == "." and i + 1 < n and text[i + 1] == ".":
        return i                                         # `2..5`: a range, not a decimal point
    if c not in ".eE":
        return i
    bare = False
    if c == ".":                                         # parseOptDot
        if _ascii_digit(_get(text, i + 1)):
            i = _take_digits(text, i + 1, _ascii_digit, False)
        else:
            i += 1
            bare = True
    if i >= n:                                           # parseOptExp
        return i
    c = text[i]
    if c in "eE":
        j = i + 1
        if _get(text, j) in "+-":
            j += 1
        if not _ascii_digit(_get(text, j)):
            raise LexRefusal(LEX_ERROR, j, "missing exponent digits in scientific literal")
        return _take_digits(text, j, _ascii_digit, False)
    if bare and (is_id_first(c) or c == ID_BEGIN_ESCAPE):
        raise LexRefusal(LEX_ERROR, i, "identifier after a decimal point")
    return i


def _is_id_cont(text: str, i: int) -> bool:
    """`isIdCont` (Basic.lean:921-932)."""
    if i >= len(text) or text[i] != ".":
        return False
    if i + 1 >= len(text):
        return False
    c = text[i + 1]
    return is_id_first(c) or c == ID_BEGIN_ESCAPE


def _is_raw_str_start(text: str, i: int) -> bool:
    """`isRawStrLitStart` (Basic.lean:736-748), `i` just after the `r`."""
    while i < len(text) and text[i] == "#":
        i += 1
    return i < len(text) and text[i] == '"'


def _ident(text: str, i: int) -> tuple[int, tuple[tuple[int, int], ...]] | None:
    """`identFnAux`'s scan (Basic.lean:975-1010) from `i`: the identifier's end and its parts, or None
    when no identifier starts at `i` (then the token, if any, is the lexeme)."""
    pieces: list[tuple[int, int]] = []
    n = len(text)
    while True:
        if i >= n:
            if not pieces:
                return None
            raise LexRefusal(LEX_ERROR, i, "identifier part expected")
        c = text[i]
        if c == ID_BEGIN_ESCAPE:
            j = text.find(ID_END_ESCAPE, i + 1)
            if j < 0:
                raise LexRefusal(ESCAPE, i)
            end = j + 1
        elif is_id_first(c):
            end = i + 1
            while end < n and is_id_rest(text[end]):
                end += 1
        else:
            if not pieces:
                return None
            raise LexRefusal(LEX_ERROR, i, "identifier part expected")   # unreachable: isIdCont
        pieces.append((i, end))
        if _is_id_cont(text, end):
            i = end + 1
            continue
        return end, tuple(pieces)


def lex(text: str, matcher: Matcher) -> list[Lexeme]:
    """Every lexeme of `text`, in order, under the token set `matcher`. Whitespace is not a lexeme:
    it is what lies between two (and before the first, and after the last). Raises `LexRefusal`."""
    out: list[Lexeme] = []
    n = len(text)
    i = _skip_whitespace(text, 0)
    while i < n:
        c = text[i]
        prev = out[-1] if out else None
        if c == '"':
            raise LexRefusal(LITERAL, i, "string literal")
        if c == "'" and _get(text, i + 1) != "'":
            raise LexRefusal(LITERAL, i, "character literal")
        if _ascii_digit(c):
            if prev is not None and prev.kind == TOKEN and prev.end == i and (
                    (text[prev.start:i] == "." and prev.start > 0 and not text[prev.start - 1].isspace())
                    or text[prev.start:i] == "|>."):
                # `fieldIdx` (Basic.lean:1977-1985): the projection parser's index after `.`, and the
                # pipeline projection's after `|>.` (`e |>.2`)
                j = i + 1
                while j < n and _ascii_digit(text[j]):
                    j += 1
                out.append(Lexeme(FIELD_IDX, i, j))
            else:
                j = _number(text, i)
                out.append(Lexeme(NUM, i, j))
            i = _skip_whitespace(text, j)
            continue
        if c == "`" and (is_id_first(_get(text, i + 1)) or _get(text, i + 1) == ID_BEGIN_ESCAPE):
            raise LexRefusal(LITERAL, i, "name literal")
        if c == "r" and _is_raw_str_start(text, i + 1):
            raise LexRefusal(LITERAL, i, "raw string literal")
        tk = matcher.match(text, i)
        idr = _ident(text, i)
        if idr is not None:
            end, pieces = idr
            if tk is not None and _byte_len(tk) >= _byte_len(text[i:end]):
                out.append(Lexeme(TOKEN, i, i + len(tk)))      # `isToken`: a keyword wins a tie
                i = _skip_whitespace(text, i + len(tk))
            else:
                out.append(Lexeme(IDENT, i, end, pieces))
                i = _skip_whitespace(text, end)
            continue
        if tk is None:
            out.append(Lexeme(CHAR, i, i + 1))
            i = _skip_whitespace(text, i + 1)
            continue
        out.append(Lexeme(TOKEN, i, i + len(tk)))
        i = _skip_whitespace(text, i + len(tk))
    return out


def lexeme_text(text: str, lx: Lexeme) -> str:
    return text[lx.start:lx.end]


def gaps(text: str, lexemes: Sequence[Lexeme]) -> list[str]:
    """The whitespace before each lexeme, and after the last: `len(lexemes) + 1` strings whose
    interleaving with the lexemes' texts is `text` exactly."""
    out, prev = [], 0
    for lx in lexemes:
        out.append(text[prev:lx.start])
        prev = lx.end
    out.append(text[prev:])
    return out
