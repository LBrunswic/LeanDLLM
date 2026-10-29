"""A STAND-IN for the cst2k tokenizer, implementing the interface the v5e view builder calls
(`doc/v5e-view-design-2026-10-04.md` §3), until `corpus/v5e-tok` delivers `scmd/tok/cst/`.

It is NOT cst2k and certifies nothing (Article 13(a)2): it exists so the builder, the shard and the
assembly run end to end and can be measured. What it shares with cst2k is the CONTRACT:

    tok = StandinTokenizer.base()              # cst2k: Cst2k.load(card_dir) / Cst2k.base()
    sym = tok.symbolise(text, refs, locals)    # a reference is a HOLE carrying its constant id
    sym = tok.symbolise_term(symbols)          # a term-family stream, already symbols (see below)
    ids, holes = tok.encode(sym)               # ids in [0, V), HOLE_ID at each hole position;
                                               # holes = [(position, const_id)], in order
    text = tok.decode(ids, filled)             # the inverse; `filled[k]` is the k-th hole's text

What it does, and what cst2k does instead:
- **Base symbols, one id each** (cst2k's `base()` before its merges are fit). Its inventory is OPEN:
  every new symbol is interned while the view is built, then frozen and saved beside the shard. So
  `<unk>` cannot occur while building (a frozen stand-in maps an unseen symbol to `<unk>`), and V is
  the corpus's own symbol count, not cst2k's pre-registered 2,048 (V rule, design §3).
- **Lexing** is a character-class split, not Lean's lexer with the declaration's token table: an
  identifier run is one symbol, a digit is one symbol (cst2k's numeral characters), a newline with
  its indentation is one layout symbol, a run of spaces inside a line is one symbol (byte-exact
  spacing, plan Phase 5), and any other character is one symbol. cst2k reads Lean's own token table.
- **Locals** are lexed as identifiers (a canonical `x₀` is one symbol); the `locals` spans are
  checked to be canonical (`xᵢ`, `hᵢ`, `uᵢ`) or the database's machine name for a hidden argument a
  print shows (`x_scmdbₖ`, which its canonical-locals check accepts). cst2k's local indices cover
  the first three; `x_scmdbₖ` is an open question for it.
- **Term streams** (the term family, `scmd.data.view.term`) arrive as symbols with holes; they are
  interned as they are. cst2k must offer the same entry (`symbolise_term`) or an equivalent: a
  term-family stream has no Lean text to lex.

`decode` concatenates a text stream's symbols (every character is in exactly one symbol, so it is the
exact inverse) and joins a term stream's with spaces.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Sequence

from scmd.data.view.term import Hole

SPECIALS: tuple[str, ...] = ("<pad>", "<mask>", "<target>", "<base>", "<premise>", "<proof>",
                             "<eos>", "<unk>")
SELF = "⟨self⟩"
#: The position marker `encode` writes where a hole stands; assembly overwrites every one.
HOLE_ID = -1
FORMAT = "scmd-standin-tokenizer/1"


class SymboliseError(ValueError):
    """A text the tokenizer refuses, with a named reason (cst2k's `LexRefusal`)."""

    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"{reason}: {detail}")
        self.reason = reason


@dataclass
class Symbols:
    """A stream of base symbols: strings, and `Hole`s where a constant stands."""

    items: list
    #: per item, its `[start, end)` in the source text's code points (text streams only)
    offsets: list[tuple[int, int]] | None = None
    family: str = "text"


def _letterlike(v: int) -> bool:
    return ((0x3B1 <= v <= 0x3C9 and v != 0x3BB) or (0x391 <= v <= 0x3A9 and v not in (0x3A0, 0x3A3))
            or 0x3CA <= v <= 0x3FB or 0x1F00 <= v <= 0x1FFE or 0x2100 <= v <= 0x214F
            or 0x1D49C <= v <= 0x1D59F or (0xC0 <= v <= 0xFF and v not in (0xD7, 0xF7))
            or 0x100 <= v <= 0x17F)


def _idfirst(c: str) -> bool:
    return "a" <= c <= "z" or "A" <= c <= "Z" or c == "_" or _letterlike(ord(c))


def _idrest(c: str) -> bool:
    v = ord(c)
    return (_idfirst(c) or "0" <= c <= "9" or c in "'!?" or 0x2080 <= v <= 0x2089
            or 0x2090 <= v <= 0x209C or 0x1D62 <= v <= 0x1D6A or v == 0x2C7C)


def lex(text: str, start: int = 0, end: int | None = None) -> Iterable[tuple[int, int]]:
    """The stand-in's lexemes of `text[start:end]` as `[s, e)` spans."""
    end = len(text) if end is None else end
    i = start
    while i < end:
        c = text[i]
        if c == "\n":
            j = i + 1
            while j < end and text[j] == " ":
                j += 1
            yield i, j
            i = j
        elif c == " ":
            j = i + 1
            while j < end and text[j] == " ":
                j += 1
            yield i, j
            i = j
        elif c == "«":
            j = text.find("»", i + 1, end)
            j = end if j < 0 else j + 1
            yield i, j
            i = j
        elif _idfirst(c):
            j = i + 1
            while j < end and _idrest(text[j]):
                j += 1
            yield i, j
            i = j
        else:
            yield i, i + 1
            i += 1


_HOLE_KINDS = frozenset({"term", "field_notation", "leading_dot", "alias", "head", "head_abbrev"})


def _cuts(text: str, refs: Sequence[Any]) -> list[tuple[int, int, int]]:
    """`(start, end, const_id)` cuts from references given as cuts, 4-tuples or `Ref`s."""
    from scmd.data.view.build import _disjoint, written_span
    from scmd.data.view.source import Ref
    out, spans = [], []
    for r in refs:
        if hasattr(r, "start"):
            spans.append(Ref(int(r.start), int(r.end), int(r.const_id), str(r.kind)))
        elif len(r) == 4:
            spans.append(Ref(int(r[0]), int(r[1]), int(r[2]), str(r[3])))
        else:
            out.append((int(r[0]), int(r[1]), int(r[2])))
    out += [(*written_span(text, x), x.const_id) for x in spans if x.kind in _HOLE_KINDS]
    return _disjoint(out)


class StandinTokenizer:
    """The stand-in (module docstring). `frozen` = no new symbol may be interned."""

    name = "standin-base"

    def __init__(self, symbols: Sequence[str] = (), *, frozen: bool = False):
        self._sym: list[str] = list(SPECIALS) + [SELF]
        self._id: dict[str, int] = {s: i for i, s in enumerate(self._sym)}
        for s in symbols:
            if s not in self._id:
                self._id[s] = len(self._sym)
                self._sym.append(s)
        self.frozen = frozen

    # ---- the cst2k entry points ------------------------------------------------------------------
    @classmethod
    def base(cls) -> "StandinTokenizer":
        return cls()

    @classmethod
    def load(cls, card_dir: str | Path) -> "StandinTokenizer":
        doc = json.loads((Path(card_dir) / "standin.json").read_text(encoding="utf-8"))
        if doc.get("format") != FORMAT:
            raise ValueError(f"{card_dir}: not a stand-in inventory ({doc.get('format')!r})")
        tok = cls(doc["symbols"][len(SPECIALS) + 1:], frozen=True)
        if tok.tokenizer_id != doc["tokenizer_id"]:
            raise ValueError(f"{card_dir}: the inventory does not hash to its recorded tokenizer_id")
        return tok

    def save(self, card_dir: str | Path) -> Path:
        d = Path(card_dir)
        d.mkdir(parents=True, exist_ok=True)
        p = d / "standin.json"
        p.write_text(json.dumps({"format": FORMAT, "tokenizer_id": self.tokenizer_id,
                                 "vocab_size": self.vocab_size, "symbols": self._sym},
                                ensure_ascii=False) + "\n", encoding="utf-8")
        return p

    def freeze(self) -> "StandinTokenizer":
        self.frozen = True
        return self

    @property
    def vocab_size(self) -> int:
        return len(self._sym)

    @property
    def tokenizer_id(self) -> str:
        h = hashlib.sha256(FORMAT.encode() + b"\0")
        for s in self._sym:
            h.update(s.encode("utf-8") + b"\0")
        return h.hexdigest()

    def token_to_id(self, s: str) -> int | None:
        return self._id.get(s)

    def id_to_symbol(self, i: int) -> str:
        return self._sym[i]

    @property
    def self_id(self) -> int:
        return self._id[SELF]

    @property
    def unk_id(self) -> int:
        return self._id["<unk>"]

    def symbolise(self, text: str, refs: Sequence[Any] = (), locals_: Sequence[Any] | None = (), *,
                  scopes: Any = (), tactics: Any = None, kind: str = "print") -> Symbols:
        """Text with each DENOTING reference a hole, called as cst2k is (`scmd.tok.cst.tokenizer.
        Cst2k.symbolise`): `refs` are `(start, end, const_id)` cuts, or `(start, end, const_id, kind)`
        spans / the view's `Ref`s of every kind, of which the denoting ones (and a render's
        `head`/`head_abbrev`) become holes, trimmed to the name (`build.written_span`), outermost
        first; `locals_` are `(start, end)` / `(start, end, name)` occurrences or bound names.
        `scopes`, `tactics` and `kind` are cst2k's lexing inputs, which this lexer does not read."""
        if "\t" in text or "\r" in text:
            raise SymboliseError("whitespace_unsupported", "a tab or a carriage return")
        for x in locals_ or ():
            if isinstance(x, str):
                continue
            nm = text[x[0]:x[1]]
            if not (nm[:1] in ("x", "h", "u") and nm[1:] and all("₀" <= c <= "₉" for c in nm[1:])) \
                    and not (nm.startswith("x_scmdb") and nm[7:].isdigit()):
                raise SymboliseError("noncanonical_local", nm)
        refs = _cuts(text, refs)
        items: list = []
        offs: list[tuple[int, int]] = []
        pos = 0
        for s, e, c in sorted(refs):
            if s < pos or not 0 <= s < e <= len(text):
                raise SymboliseError("bad_reference", f"[{s}, {e}) after {pos} in {len(text)}")
            for a, b in lex(text, pos, s):
                items.append(text[a:b])
                offs.append((a, b))
            items.append(Hole(int(c)))
            offs.append((s, e))
            pos = e
        for a, b in lex(text, pos):
            items.append(text[a:b])
            offs.append((a, b))
        return Symbols(items, offs, "text")

    def symbolise_term(self, symbols: Sequence[Any]) -> Symbols:
        return Symbols(list(symbols), None, "term")

    def encode(self, sym: Symbols) -> tuple[list[int], list[tuple[int, int]]]:
        ids: list[int] = []
        holes: list[tuple[int, int]] = []
        for x in sym.items:
            if isinstance(x, Hole):
                holes.append((len(ids), x.const_id))
                ids.append(HOLE_ID)
                continue
            i = self._id.get(x)
            if i is None:
                if self.frozen:
                    i = self._id["<unk>"]
                else:
                    i = self._id[x] = len(self._sym)
                    self._sym.append(x)
            ids.append(i)
        return ids, holes

    def decode_spans(self, ids: Sequence[int], filled: Sequence[str] = ()
                     ) -> tuple[str, list[tuple[int, int] | None]]:
        """`decode(ids, filled)` (text family) and each id's `[start, end)` in it: one symbol per
        id, so the spans are the running lengths."""
        spans: list[tuple[int, int] | None] = []
        at = 0
        k = 0
        for i in ids:
            if int(i) == HOLE_ID:
                piece = filled[k] if k < len(filled) else "⟨?⟩"
                k += 1
            else:
                piece = self._sym[int(i)]
            spans.append((at, at + len(piece)))
            at += len(piece)
        return self.decode(ids, filled), spans

    def decode(self, ids: Sequence[int], filled: Sequence[str] = (), *, family: str = "text") -> str:
        out: list[str] = []
        k = 0
        for i in ids:
            if int(i) == HOLE_ID:
                out.append(filled[k] if k < len(filled) else "⟨?⟩")
                k += 1
            else:
                out.append(self._sym[int(i)])
        return ("" if family == "text" else " ").join(out)
