"""Symbols to ids: the base alphabet, T2L templates, and the pure-Python BPE that the HF path must
match id for id (proposal §4.8, §6; design §3).

THE MERGE VIEW
──────────────
A symbol stream is merged as a string of one character per symbol (TT's recipe, TTtool:256-284):
every base symbol is one Supplementary-PUA character, and every NAME is the ASCII `P`, a constant's
hole and a local alike (one hole type, Q21's default). A merged token is therefore a TEMPLATE whose
`P`s are holes, and the names that fill them are the tokens that follow it, left to right (§5, Q15):
- a constant's filler is a hole id (`HOLE_ID` here; assembly writes its pointer, core token, index
  token or `⟨self⟩`, design §4);
- a local's filler is its index row, which is in V.
A `P` no merge absorbed is just its filler. So a name always costs exactly one token, and the
syntax around it is shared by every name a template ever held.

T2L (TT:26-31): before merging, the stream is cut so that two names never share a token (a `P` next
to a `P`, `f x`, is isolated) and nothing merges across a line break (each layout symbol is its own
piece, so every line starts on a token boundary, which span masking needs, TT:73-76).

`HOLE_ID` (-1) is out of every table on purpose: an id stream nobody assembled cannot be embedded.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Final, Mapping, Sequence

from scmd.tok.cst.symbols import HOLE, LAYOUT, LOCAL, Symbols, dyn_local_key

PUA_BASE: Final[int] = 0xF0000
NAME_CHAR: Final[str] = "P"
#: A constant's position in an encoded stream, until assembly fills it (design §3, §4).
HOLE_ID: Final[int] = -1
#: The longest token, in symbols (TT's `max_token_length`).
MAX_TOKEN_LENGTH: Final[int] = 16


class EncodeRefusal(ValueError):
    """A symbol the base alphabet does not hold: the text is refused under `reason` (Article 6)."""

    def __init__(self, reason: str, key: str, detail: str = ""):
        super().__init__(f"{reason}: {key!r}" + (f" ({detail})" if detail else ""))
        self.reason = reason
        self.key = key
        self.detail = detail


#: Why a symbol is missing, by class (`encode` refuses with these).
UNSEEN_TOKEN: Final[str] = "unseen_token"
UNDECLARED_WORD: Final[str] = "undeclared_word"
UNSEEN_LOCAL: Final[str] = "unseen_local"
UNSEEN_NUMERAL: Final[str] = "unseen_numeral"
UNSEEN_SYMBOL: Final[str] = "unseen_symbol"


@dataclass
class Alphabet:
    """The base symbols in id order: the specials first (ids 0-7), then every base symbol. `char`
    is each symbol's merge-view character (a PUA character; `P` for a local)."""

    keys: list[str]
    n_special: int
    id_of: dict[str, int] = field(init=False)
    char: list[str] = field(init=False)
    key_of_char: dict[str, str] = field(init=False)

    def __post_init__(self) -> None:
        self.id_of = {k: i for i, k in enumerate(self.keys)}
        if len(self.id_of) != len(self.keys):
            raise ValueError("duplicate base symbols")
        self.char = []
        for i, k in enumerate(self.keys):
            if i < self.n_special:
                self.char.append("")
            elif k[0] == LOCAL:
                self.char.append(NAME_CHAR)
            else:
                self.char.append(chr(PUA_BASE + i))
        self.key_of_char = {c: self.keys[i] for i, c in enumerate(self.char) if c and c != NAME_CHAR}

    def __len__(self) -> int:
        return len(self.keys)

    @property
    def layout_chars(self) -> str:
        return "".join(c for k, c in zip(self.keys, self.char) if k[0] == LAYOUT)

    def merge_alphabet(self) -> list[str]:
        """The characters BPE starts from: every non-name base symbol, and `P`."""
        return sorted({c for c in self.char[self.n_special:] if c}) + ([] if NAME_CHAR in self.char else [NAME_CHAR])


#: Symbols a piece never shares with a neighbour besides the line breaks: the tactic separators.
#: `ext; rfl` and `rw [h]; exact h` put a tactic boundary on each side of them.
ISOLATE_KEYS: Final[tuple[str, ...]] = ("s;", "s<;>")
#: Symbols that END a piece: what follows `by` is a tactic's first word, so no token may hold `by`
#: and that word (`(by simp)`, `:= by simp [P]`). `:= by` stays one token: the cut is after `by`.
CUT_AFTER_KEYS: Final[tuple[str, ...]] = ("sby",)


def _chars(alphabet: Alphabet, keys: Sequence[str]) -> str:
    return "".join(alphabet.char[alphabet.id_of[k]] for k in keys if k in alphabet.id_of)


def isolated_chars(alphabet: Alphabet) -> str:
    return alphabet.layout_chars + _chars(alphabet, ISOLATE_KEYS)


def cut_after_chars(alphabet: Alphabet) -> str:
    return _chars(alphabet, CUT_AFTER_KEYS)


def split_pattern(alphabet: Alphabet) -> str:
    """T2L's pre-tokenizer pattern (TTtool:262-266), isolated: a name next to a name, every line
    break and every tactic separator is a piece of its own. The HF path stores it as the first
    `Split(behavior="isolated")` of its pre-tokenizer sequence."""
    iso = "".join(re.escape(c) for c in isolated_chars(alphabet))
    return f"{NAME_CHAR}(?={NAME_CHAR})|(?<={NAME_CHAR}){NAME_CHAR}" + (f"|[{iso}]" if iso else "")


def cut_pattern(alphabet: Alphabet) -> str:
    """The second split, `merged_with_previous`: a piece ends after each `CUT_AFTER_KEYS` symbol."""
    cut = "".join(re.escape(c) for c in cut_after_chars(alphabet))
    return f"[{cut}]" if cut else ""


def pre_tokenize(view: str, isolated: frozenset[str], cut_after: frozenset[str] = frozenset()) -> list[str]:
    """The two splits in plain Python (the pure path), equal to the HF sequence by construction: a
    character is a piece of its own if it is `isolated`, or a `P` with a `P` on either side; and a
    piece ends after each `cut_after` character."""
    out: list[str] = []
    start = 0
    n = len(view)
    for i, c in enumerate(view):
        alone = c in isolated or (c == NAME_CHAR and ((i > 0 and view[i - 1] == NAME_CHAR)
                                                      or (i + 1 < n and view[i + 1] == NAME_CHAR)))
        if alone:
            if start < i:
                out.append(view[start:i])
            out.append(c)
            start = i + 1
        elif c in cut_after:
            out.append(view[start:i + 1])
            start = i + 1
    if start < n:
        out.append(view[start:])
    return out


class Merges:
    """A merge table: `pairs[r]` is the `r`-th merge, `(left, right)` as merge-view strings."""

    def __init__(self, pairs: Sequence[tuple[str, str]]):
        self.pairs = [tuple(p) for p in pairs]
        self.rank = {p: r for r, p in enumerate(self.pairs)}
        self.tokens = [a + b for a, b in self.pairs]
        if len(set(self.tokens)) != len(self.tokens):
            raise ValueError("two merges make the same token")
        self._cache: dict[str, tuple[str, ...]] = {}

    def __len__(self) -> int:
        return len(self.pairs)

    def apply(self, word: str) -> tuple[str, ...]:
        """BPE on one piece: repeatedly merge the lowest-ranked adjacent pair, leftmost first (the
        HF `BPE` model's order; `scmd.tok.pure` uses the same loop)."""
        hit = self._cache.get(word)
        if hit is not None:
            return hit
        syms = list(word)
        rank = self.rank
        while len(syms) > 1:
            best, best_rank = -1, None
            for i in range(len(syms) - 1):
                r = rank.get((syms[i], syms[i + 1]))
                if r is not None and (best_rank is None or r < best_rank):
                    best, best_rank = i, r
            if best < 0:
                break
            syms[best:best + 2] = [syms[best] + syms[best + 1]]
        out = tuple(syms)
        if len(self._cache) < 1_000_000:
            self._cache[word] = out
        return out


#: Word classes no row may stand for, whatever its string: a `where`/`let rec` helper's name is a
#: definition the proof makes (fit.NEVER_WORDS), even where the same string is a row of another class.
NEVER_ENCODED: Final[frozenset[str]] = frozenset({"auxlocal"})


def merge_view(sym: Symbols, alphabet: Alphabet, word_class: Mapping[int, str] | None = None, *,
               dynamic_locals: bool = False) -> tuple[str, list[int]]:
    """The merge-view string of `sym`, and per character its filler id (`HOLE_ID` for a constant,
    the row for a local) or -2 for a symbol that is not a name. Refuses a symbol outside the base,
    and a word of a class no row stands for (`NEVER_ENCODED`).

    `dynamic_locals` (A6, `cst2k_v6dv`): every local is filled with its KIND's placeholder row
    (`symbols.dyn_local_key`), whatever its name, and `NEVER_ENCODED` is empty: a `where` helper is a
    local of kind constant there (V-4), so no word class is refused for what it names."""
    chars: list[str] = []
    fill: list[int] = []
    wc = sym.word_class if word_class is None else word_class
    never = frozenset() if dynamic_locals else NEVER_ENCODED
    for i, k in enumerate(sym.keys):
        if k == HOLE:
            chars.append(NAME_CHAR)
            fill.append(HOLE_ID)
            continue
        if dynamic_locals and k[0] == LOCAL:
            k = dyn_local_key(k[1:])
        j = alphabet.id_of.get(k)
        if j is None or wc.get(i) in never:
            raise EncodeRefusal(_missing_reason(k, i, wc), k, wc.get(i, ""))
        chars.append(alphabet.char[j])
        fill.append(j if k[0] == LOCAL else -2)
    return "".join(chars), fill


def _missing_reason(k: str, i: int, wc: Mapping[int, str]) -> str:
    c = k[0]
    if c == LOCAL:
        return UNSEEN_LOCAL
    if c == "n":
        return UNSEEN_NUMERAL
    if c == "s":
        return UNDECLARED_WORD if i in wc else UNSEEN_TOKEN
    return UNSEEN_SYMBOL


def encode_view(view: str, fill: Sequence[int], alphabet: Alphabet, merges: Merges | None,
                token_id: Mapping[str, int]) -> tuple[list[int], list[str]]:
    """The id stream of a merge view: each token's id, each name's filler after the token that holds
    it (a lone `P` is its filler alone). Also returns the token strings (`P` for a filler)."""
    ids: list[int] = []
    toks: list[str] = []
    pos = 0
    for piece in pre_tokenize(view, frozenset(isolated_chars(alphabet)), frozenset(cut_after_chars(alphabet))):
        parts = merges.apply(piece) if merges is not None else tuple(piece)
        for t in parts:
            if t != NAME_CHAR:
                ids.append(token_id[t])
                toks.append(t)
            for c in t:
                if c == NAME_CHAR:
                    ids.append(fill[pos])
                    toks.append(NAME_CHAR)
                pos += 1
    return ids, toks


def merge_parts(view: str, alphabet: Alphabet, merges: Merges | None) -> list[str]:
    """The merge-view tokens of `view` (a lone name is the token `P`): what the HF path's
    `encode(view).tokens` must equal, token for token (the parity gate)."""
    out: list[str] = []
    for piece in pre_tokenize(view, frozenset(isolated_chars(alphabet)), frozenset(cut_after_chars(alphabet))):
        out.extend(merges.apply(piece) if merges is not None else tuple(piece))
    return out


def unit_ranges(parts: Sequence[str]) -> list[tuple[int, int]]:
    """Each merge-view token's `[start, end)` in symbol indices: a template's range holds the
    names that fill it."""
    out, pos = [], 0
    for t in parts:
        out.append((pos, pos + len(t)))
        pos += len(t)
    return out


def holes_of(ids: Sequence[int], toks: Sequence[str], sym: Symbols) -> list[tuple[int, int]]:
    """`[(position in ids, const_id)]` for each constant, in order (design §3)."""
    out = []
    consts = iter(c for _i, c in sym.holes)
    for p, (i, t) in enumerate(zip(ids, toks)):
        if t == NAME_CHAR and i == HOLE_ID:
            out.append((p, next(consts)))
    return out


def is_name_id(i: int, V: int, self_id: int | None) -> bool:
    """An id a template's hole may be filled with: a constant's (outside V, or the unassembled
    `HOLE_ID`), `⟨self⟩`, or a local's row (the caller checks rows)."""
    return i < 0 or i >= V or (self_id is not None and i == self_id)

