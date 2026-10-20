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
| an ANNOTATION payload of `%mdata`: a KVMap whose every entry is `[name, "bool", true/false]` with a one-component name (`[[[["s","noindex"]],"bool",true]]`, `_inaccessible`, `borrowed`, …) | `s` + payload | annotation word | the elaborator's term annotations (Lean's option keys, never a constant); an open class at the word floor, like D6's words |
| any other `%mdata` payload, `%str`'s literal | — | refused, `literal_unsupported` | such a payload can spell a constant (`_patWithRef` carries syntax idents) and a string literal can be a name; prints refuse literals the same way (Q8) |

Anything else (a constant written by name rather than as a hole, `%n` escapes, which canonical names
never need) refuses the stream under `term_symbol_unsupported`. Every refusal is a `SymbolRefusal`
with a reason, so the view counts it as it counts a print's.

A TERM STREAM SPELLS NO CONSTANT. Its rows are keywords, brackets, `_`, canonical binder and universe
names, digits and annotation payloads, whose only words are annotation keys (the certification checks
that no key is a constant's name); the only names are holes. Every other literal, the one place a
name could be written, is refused.

THE TEXT OF A TERM STREAM is its symbols joined by single spaces (the stand-in's convention, and what
`term.SExpr.parse` reads after a split on spaces); `decode_term` returns the symbols themselves.
"""
from __future__ import annotations

import json
import re
from typing import Any, Final, Sequence

from scmd.tok.cst.symbols import (HOLE, LOCAL, LOCAL_CAP, LOCAL_OVERFLOW, NUMERAL, SYNTAX, UNIVERSE,
                                  Symbols, SymbolRefusal, local_index)

#: A term keyword's key class.
TERM: Final[str] = "t"
#: The view's companion markers (`scmd.data.view.build2.EQN`, `CTOR`): rows by construction, since no
#: fit text holds them before the view that writes them exists.
MARKERS: Final[tuple[str, ...]] = ("%eqn", "%ctor")
#: Keywords whose next symbol is a literal payload: `%str`'s is refused, `%mdata`'s is admitted only
#: as an annotation (`annotation_keys`).
LITERAL_HEADS: Final[frozenset[str]] = frozenset({"%mdata", "%str"})
#: The word class of an admitted `%mdata` payload (open, at the word floor: `fit.OPEN_WORDS`).
ANNOTATION: Final[str] = "annotation"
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


def annotation_keys(payload: str) -> tuple[str, ...] | None:
    """The keys of an ANNOTATION payload, or None: the view writes a `%mdata` node's KVMap as JSON
    (`[[name, type, value], …]`, a name as `[[kind, part], …]`); an annotation is a KVMap whose every
    entry is a boolean under a one-component string name (`noindex`, `_inaccessible`, `borrowed`)."""
    try:
        d = json.loads(payload)
    except ValueError:
        return None
    if not isinstance(d, list) or not d:
        return None
    keys = []
    for e in d:
        if not (isinstance(e, list) and len(e) == 3 and e[1] == "bool" and isinstance(e[2], bool)):
            return None
        nm = e[0]
        if not (isinstance(nm, list) and len(nm) == 1 and isinstance(nm[0], list) and len(nm[0]) == 2
                and nm[0][0] == "s" and isinstance(nm[0][1], str)):
            return None
        keys.append(nm[0][1])
    return tuple(keys)


def _hole_const(x: Any) -> int | None:
    """A hole's constant id: the view's `Hole(c)`, or the string `P` a census reads (`-1`)."""
    c = getattr(x, "const_id", None)
    if c is not None:
        return int(c)
    return -1 if x == HOLE else None


def symbolise_term(symbols: Sequence[Any], *, local_cap: int | None = LOCAL_CAP) -> Symbols:
    """A term-family stream (`term.SExpr.render`'s output) as cst2k symbols. Raises `SymbolRefusal`.
    `local_cap=None`: A6's dynamic locals (no per-text cap; the binder names stay in the keys)."""
    keys: list[str] = []
    holes: list[tuple[int, int]] = []
    hole_text: list[str] = []
    word_class: dict[int, str] = {}
    prev_num = False
    payload_at = -1
    for pos, x in enumerate(symbols):
        if pos == payload_at:                     # the payload after `%mdata`
            if not isinstance(x, str) or annotation_keys(x) is None:
                raise SymbolRefusal(LITERAL_UNSUPPORTED, pos, "an mdata payload that is not an annotation")
            word_class[len(keys)] = ANNOTATION
            keys.append(SYNTAX + x)
            prev_num = False
            continue
        c = _hole_const(x)
        if c is not None:
            holes.append((len(keys), c))
            hole_text.append(HOLE)
            keys.append(HOLE)
            prev_num = False
            continue
        if not isinstance(x, str) or not x:
            raise SymbolRefusal(TERM_SYMBOL_UNSUPPORTED, pos, repr(x)[:40])
        if x == "%str":
            raise SymbolRefusal(LITERAL_UNSUPPORTED, pos, x)
        if x == "%mdata":
            payload_at = pos + 1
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
            if local_cap is not None and local_index(x) >= local_cap:
                raise SymbolRefusal(LOCAL_OVERFLOW, pos, x)
            keys.append(LOCAL + x)
        elif _UNIV.fullmatch(x):
            word_class[len(keys)] = UNIVERSE
            keys.append(SYNTAX + x)
        else:
            raise SymbolRefusal(TERM_SYMBOL_UNSUPPORTED, pos, x[:40])
        prev_num = num
    return Symbols(keys, holes, hole_text, word_class, [])


_BINDER_HEADS: Final[frozenset[str]] = frozenset({"%pi", "%lam"})
_SUBS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def fold_binders(symbols: Sequence[Any], cap: int = LOCAL_CAP) -> list[Any]:
    """Per-scope binder numbering (the maintainer's ruling A, 2026-10-05): a binder named `xᵢ`/`hᵢ`
    with `i >= cap` is renamed to the smallest index of its kind that no binder IN SCOPE uses, and
    every variable reference (`%v name [%^ k]`) is re-pointed, its shadow count recomputed. A name
    only has to be unique among the binders in scope, so a statement that numbers all its binders
    past 64 (the term family numbers every binder of the statement) fits Q11's cap with the same
    kernel term: the stream parses back to the same alpha digest, binder names being erased.

    Binders under the cap keep their names, so the header binders a proof refers to never move and a
    stream with no over-cap binder comes back unchanged (the same list). A stream this walk cannot
    read (it is the view's own grammar, so that would be a defect) is returned unchanged, and the
    tokenizer then refuses it as before (`local_overflow`)."""
    syms = list(symbols)
    if not any(isinstance(x, str) and _BINDER.fullmatch(x) and local_index(x) >= cap for x in syms):
        return syms if isinstance(symbols, list) else list(symbols)
    try:
        return _fold(syms, cap)
    except (IndexError, ValueError, KeyError):
        return syms


def _fold(syms: list, cap: int) -> list:
    out: list = []
    active: list[list[str]] = []        # in-scope binders, innermost last: [original, new]
    frames: list[list] = []             # [kind, children done, binder or None, activated]
    n = len(syms)

    def new_name(orig: str) -> str:
        if not _BINDER.fullmatch(orig) or local_index(orig) < cap:
            return orig
        used = {local_index(b[1]) for b in active if b[1][:1] == orig[0] and _BINDER.fullmatch(b[1])}
        i = 0
        while i in used:
            i += 1
        return orig[0] + str(i).translate(_SUBS) if i < cap else orig

    def child_done() -> None:
        if not frames:
            return
        fr = frames[-1]
        fr[1] += 1
        need = 1 if fr[0] == "bind" else 2 if fr[0] == "let" else None
        if need is not None and fr[1] == need and not fr[3]:
            active.append(fr[2])
            fr[3] = True

    i = 0
    while i < n:
        x = syms[i]
        if not isinstance(x, str):                  # a hole
            out.append(x)
            child_done()
            i += 1
            continue
        if x == "(":
            head = syms[i + 1]
            if head in _BINDER_HEADS:
                b = [syms[i + 3], new_name(syms[i + 3])]
                out += ["(", head, syms[i + 2], b[1]]
                frames.append(["bind", 0, b, False])
                i += 4
            elif head == "%let":
                b = [syms[i + 2], new_name(syms[i + 2])]
                out += ["(", head, b[1]]
                frames.append(["let", 0, b, False])
                i += 3
            elif head == "%mdata":
                out += ["(", head, syms[i + 2]]
                frames.append(["other", 0, None, False])
                i += 3
            elif head == "%proj":
                out += ["(", head, syms[i + 2], syms[i + 3]]
                frames.append(["other", 0, None, False])
                i += 4
            elif head in ("%sort", "%univ"):
                out += ["(", head]
                frames.append(["other", 0, None, False])
                i += 2
            else:
                out.append("(")
                frames.append(["other", 0, None, False])
                i += 1
            continue
        if x == ")":
            fr = frames.pop()
            if fr[3]:
                active.pop()
            out.append(")")
            child_done()
            i += 1
            continue
        if x in ("%=",):
            out += [x, syms[i + 1]]
            i += 2
            continue
        if x == "%^=":
            out += [x, syms[i + 1]]
            child_done()
            i += 2
            continue
        if x == "%v":
            name = syms[i + 1]
            k, step = 0, 2
            if i + 2 < n and syms[i + 2] == "%^":
                k, step = int(syms[i + 3]), 4
            seen, t = -1, None
            for d in range(len(active) - 1, -1, -1):
                if active[d][0] == name:
                    seen += 1
                    if seen == k:
                        t = d
                        break
            if t is None:
                raise ValueError(f"unbound variable {name!r}")
            nn = active[t][1]
            k2 = sum(1 for b in active[t + 1:] if b[1] == nn)
            out += ["%v", nn] + (["%^", str(k2)] if k2 else [])
            child_done()
            i += step
            continue
        if x in ("%nat", "%str"):
            out += [x, syms[i + 1]]
            child_done()
            i += 2
            continue
        if x in ("%colon", "%nd0", "%nd1") or (frames and frames[-1][0] == "other" and x.startswith("%l")):
            out.append(x)                             # markers, and level symbols inside a sort/univ
            i += 1
            continue
        out.append(x)
        child_done()
        i += 1
    if frames:
        raise ValueError("unbalanced stream")
    return out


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


__all__ = ["fold_binders", "ANNOTATION", "annotation_keys", "TERM", "MARKERS", "TERM_REFUSALS", "LITERAL_UNSUPPORTED", "TERM_SYMBOL_UNSUPPORTED",
           "ADJACENT_NUMERALS", "symbolise_term", "keys_to_term", "census_parts"]
