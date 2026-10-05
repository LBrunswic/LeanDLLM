"""The term family in cst2k's symbols (its O1): a kernel-term S-expression as base symbols, and back.

A row whose L0 print is not faithful is served as its kernel statement, written by the view as a
`dag_backref` S-expression (`scmd.data.view.term`): a list of symbol strings, with a `Hole` wherever a
constant stands. There is no Lean text to lex, so this module maps each symbol to cst2k's classes
directly, and the inverse reads the same list back.

WHAT EACH TERM SYMBOL BECOMES
─────────────────────────────
| term symbol | key | class | why |
|---|---|---|---|
| a `Hole(c)` | `P` | hole | a constant: assembly fills it (design §4), exactly as in a print |
| `%v`, `%pi`, `%lp`, `%colon`, …, and the view's companion markers `%eqn`/`%ctor` | `t` + symbol | term keyword | the S-expression's structure; a closed class, every keyword the fit text uses is a row, and the two markers are rows by construction |
| `(`, `)` | `s(`, `s)` | token | the print family's own rows |
| `_` (a binder no print names) | `s_` | token | Lean's hole token, already a row |
| `x₀…`, `h₀…` (canonical binder names) | `x` + name | local | Article 4's rows, the print family's; an index of 64 or more refuses (`local_overflow`, Q11) |
| `u₀…` (universe parameters, renamed `uᵢ`) | `s` + name | universe word | the print family's universe class (`su₀` is already one of its words); open, at the word floor |
| a numeral (a backref label, a `%nat`, a projection index, a de Bruijn rank) | `n` + digit, per digit | numeral | cst2k spells numerals digit by digit; the term grammar never puts two numerals side by side, so a run of digits is one numeral (checked: `adjacent_numerals` refuses) |
| `%mdata`'s payload, `%str`'s literal | — | refused, `literal_unsupported` | a payload is JSON that can spell a constant (`_patWithRef` carries syntax idents) and a string literal can be a name; prints refuse literals the same way (Q8) |

Anything else (a constant written by name rather than as a hole, `%n` escapes, which canonical names
never need) refuses the stream under `term_symbol_unsupported`. Every refusal is a `SymbolRefusal`
with a reason, so the view counts it as it counts a print's.

A TERM STREAM SPELLS NO CONSTANT. Its rows are keywords, brackets, `_`, canonical binder and universe
names, and digits; the only names are holes. Literals, the one place a name could be written, are
refused.

THE TEXT OF A TERM STREAM is its symbols joined by single spaces (the stand-in's convention, and what
`term.SExpr.parse` reads after a split on spaces); `decode_term` returns the symbols themselves.
"""
from __future__ import annotations

import re
from typing import Any, Final, Sequence

from scmd.tok.cst.symbols import (HOLE, LOCAL, LOCAL_CAP, LOCAL_OVERFLOW, NUMERAL, SYNTAX, UNIVERSE,
                                  Symbols, SymbolRefusal, local_index)

#: A term keyword's key class.
TERM: Final[str] = "t"
#: The view's companion markers (`scmd.data.view.build2.EQN`, `CTOR`): rows by construction, since no
#: fit text holds them before the view that writes them exists.
MARKERS: Final[tuple[str, ...]] = ("%eqn", "%ctor")
#: Keywords whose next symbol is a literal payload (refused).
LITERAL_HEADS: Final[frozenset[str]] = frozenset({"%mdata", "%str"})
BRACKETS: Final[frozenset[str]] = frozenset({"(", ")"})
HIDDEN: Final[str] = "_"

LITERAL_UNSUPPORTED: Final[str] = "literal_unsupported"
TERM_SYMBOL_UNSUPPORTED: Final[str] = "term_symbol_unsupported"
ADJACENT_NUMERALS: Final[str] = "adjacent_numerals"
TERM_REFUSALS: Final[tuple[str, ...]] = (LITERAL_UNSUPPORTED, TERM_SYMBOL_UNSUPPORTED, ADJACENT_NUMERALS,
                                         LOCAL_OVERFLOW)

_BINDER: Final[re.Pattern[str]] = re.compile(r"[xh][₀₁₂₃₄₅₆₇₈₉]+")
_UNIV: Final[re.Pattern[str]] = re.compile(r"u[₀₁₂₃₄₅₆₇₈₉]+")
_NUM: Final[re.Pattern[str]] = re.compile(r"[0-9]+")


def _hole_const(x: Any) -> int | None:
    """A hole's constant id: the view's `Hole(c)`, or the string `P` a census reads (`-1`)."""
    c = getattr(x, "const_id", None)
    if c is not None:
        return int(c)
    return -1 if x == HOLE else None


def symbolise_term(symbols: Sequence[Any]) -> Symbols:
    """A term-family stream (`term.SExpr.render`'s output) as cst2k symbols. Raises `SymbolRefusal`."""
    keys: list[str] = []
    holes: list[tuple[int, int]] = []
    hole_text: list[str] = []
    word_class: dict[int, str] = {}
    prev_num = False
    for pos, x in enumerate(symbols):
        c = _hole_const(x)
        if c is not None:
            holes.append((len(keys), c))
            hole_text.append(HOLE)
            keys.append(HOLE)
            prev_num = False
            continue
        if not isinstance(x, str) or not x:
            raise SymbolRefusal(TERM_SYMBOL_UNSUPPORTED, pos, repr(x)[:40])
        if x in LITERAL_HEADS:
            raise SymbolRefusal(LITERAL_UNSUPPORTED, pos, x)
        num = bool(_NUM.fullmatch(x))
        if num:
            if prev_num:
                raise SymbolRefusal(ADJACENT_NUMERALS, pos, x)
            keys.extend(NUMERAL + d for d in x)
        elif x.startswith("%"):
            if x == "%n":
                raise SymbolRefusal(TERM_SYMBOL_UNSUPPORTED, pos, "an escaped content symbol")
            keys.append(TERM + x)
        elif x in BRACKETS or x == HIDDEN:
            keys.append(SYNTAX + x)
        elif _BINDER.fullmatch(x):
            if local_index(x) >= LOCAL_CAP:
                raise SymbolRefusal(LOCAL_OVERFLOW, pos, x)
            keys.append(LOCAL + x)
        elif _UNIV.fullmatch(x):
            word_class[len(keys)] = UNIVERSE
            keys.append(SYNTAX + x)
        else:
            raise SymbolRefusal(TERM_SYMBOL_UNSUPPORTED, pos, x[:40])
        prev_num = num
    return Symbols(keys, holes, hole_text, word_class, [])


def keys_to_term(keys: Sequence[str]) -> list[str]:
    """The inverse on keys: each hole is `P`, a run of digits is one numeral."""
    out: list[str] = []
    prev_num = False
    for k in keys:
        c = k[0]
        if k == HOLE:
            out.append(HOLE)
            prev_num = False
            continue
        if c == NUMERAL:
            if prev_num:
                out[-1] += k[1:]
            else:
                out.append(k[1:])
            prev_num = True
            continue
        prev_num = False
        if c in (TERM, SYNTAX, LOCAL):
            out.append(k[1:])
        else:
            raise ValueError(f"{k!r} is not a term-family symbol")
    return out


def census_parts(sym: Symbols) -> dict[str, list[str]]:
    """What a census records of one term stream (`fit.Census.add`): syntax tokens, words by class,
    locals, numeral characters, and term keywords."""
    words: dict[str, list[str]] = {}
    for i, cls in sym.word_class.items():
        words.setdefault(cls, []).append(sym.keys[i][1:])
    return {"S": sorted({k[1:] for i, k in enumerate(sym.keys) if k[0] == SYNTAX and i not in sym.word_class}),
            "W": {c: sorted(set(v)) for c, v in words.items()},
            "X": sorted({k[1:] for k in sym.keys if k[0] == LOCAL}),
            "num": sorted({k[1:] for k in sym.keys if k[0] == NUMERAL}),
            "T": sorted({k[1:] for k in sym.keys if k[0] == TERM})}


__all__ = ["TERM", "MARKERS", "TERM_REFUSALS", "LITERAL_UNSUPPORTED", "TERM_SYMBOL_UNSUPPORTED",
           "ADJACENT_NUMERALS", "symbolise_term", "keys_to_term", "census_parts"]
