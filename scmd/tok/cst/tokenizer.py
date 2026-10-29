"""`Cst2k`: the constitutional syntax tokenizer, as the v5e view and the model call it (design §3).

    tok = Cst2k.load(card_dir)                 # V, the base symbols, the merges, the arity table
    sym = tok.symbolise(text, refs, locals)    # Lean's lexer + classification; a constant is a HOLE
    ids, holes = tok.encode(sym)               # ids in [0, V), HOLE_ID at each constant;
                                               # holes = [(position, const_id)], filled at assembly
    text = tok.decode(ids, filled)             # the inverse; `filled` names each name slot
    sym = tok.symbolise_term(symbols)          # a kernel-term S-expression (the term family, O1)
    syms = tok.decode_term(ids, fills)         # its inverse: the term symbols, holes filled in order

`Cst2k.base()` is the same tokenizer before the merges are fit: one id per base symbol. The view
builds on it end to end (`build --stage symbols`); the merges are then fit on the train split's
symbol streams and the view is re-encoded (`--stage encode`). A base symbol keeps its id through the
fit (merges are appended after it), so a stream encoded by `base()` stays a valid stream of the
fitted tokenizer's base ids.

THE ARTIFACT (`scmd/tok/artifacts/cst2k/`)
──────────────────────────────────────────
- `symbols.json`: the base symbols in id order (specials 0-7 first) and each one's class;
- `tokens.json`: Lean's token table (`scmd-probe tokens`), so lexing travels with the artifact;
- `tokenizer.json`: the HF BPE fit (merges over the merge view); absent before the fit;
- `CARD.json`: how it was made, the `fit_text` record (Article 13), and `tokenizer_id`, which is a
  digest of the card (minus the id itself) and the three files above, re-derived at load.

V IS OUTSIDE NOTHING ELSE. Ids `[0, V)` are this vocabulary: the specials, layout, numeral
characters, syntax, local indices, `⟨self⟩` and the declared ambient rows. Pointers, core tokens,
index tokens and `⟨c⟩` are the view's and the model's (design §4); this module writes `HOLE_ID` where
one goes and reads any id outside `[0, V)` back as a name slot.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, Iterable, Mapping, Sequence

from scmd.common.schemas import SPECIAL_TOKENS
from scmd.tok.artifacts import ARTIFACT_ROOT, CARD_FILE, TOKENIZER_FILE
from scmd.tok.cst.decode import decode as _decode
from scmd.tok.cst.decode import ids_to_symbols
from scmd.tok.cst.encode import (HOLE_ID, NAME_CHAR, Alphabet, EncodeRefusal, Merges, encode_view,
                                 holes_of, merge_view)
from scmd.tok.cst.lex import TokenTable
from scmd.tok.cst.symbols import Symbols, symbolise
from scmd.tok.cst.term import keys_to_term
from scmd.tok.cst.term import symbolise_term as _symbolise_term

KEY: Final[str] = "cst2k"
DEFAULT_DIR: Final[Path] = ARTIFACT_ROOT / KEY
SYMBOLS_FILE: Final[str] = "symbols.json"
TOKENS_FILE: Final[str] = "tokens.json"
#: The row `⟨self⟩` (Q7): a recursive proof's own theorem; assembly writes it, decode names it.
SELF_KEY: Final[str] = "⟨self⟩"
#: The pre-registered V rule (plan, Phase 5): 2,048, or 2,560 if the base exceeds 1,536 rows.
V_SMALL, V_LARGE, BASE_LIMIT = 2048, 2560, 1536


def v_rule(n_base: int) -> int:
    return V_SMALL if n_base <= BASE_LIMIT else V_LARGE


def _canon(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def tokenizer_id_of(card: Mapping[str, Any], files: Mapping[str, bytes]) -> str:
    """sha256 over the card without its own id, then each artifact file by name."""
    h = hashlib.sha256()
    h.update(_canon({k: v for k, v in card.items() if k != "tokenizer_id"}))
    for name in sorted(files):
        h.update(name.encode() + b"\0" + hashlib.sha256(files[name]).digest())
    return h.hexdigest()


@dataclass
class Cst2k:
    alphabet: Alphabet
    table: TokenTable
    merges: Merges | None
    card: dict[str, Any] = field(default_factory=dict)
    #: id -> merge-view string, for every id in [0, V)
    token_view: list[str] = field(init=False)
    token_id: dict[str, int] = field(init=False)

    def __post_init__(self) -> None:
        self.token_view = list(self.alphabet.char)
        for i, k in enumerate(self.alphabet.keys):
            if k[0] == "x":
                self.token_view[i] = NAME_CHAR
        self.token_id = {c: i for i, c in enumerate(self.alphabet.char)
                         if c and c != NAME_CHAR}
        if self.merges is not None:
            for t in self.merges.tokens:
                self.token_id[t] = len(self.token_view)
                self.token_view.append(t)

    # ── construction ───────────────────────────────────────────────────────────────────────────
    @classmethod
    def load(cls, card_dir: str | Path = DEFAULT_DIR, *, verify: bool = True) -> "Cst2k":
        """The fitted tokenizer. Refuses an artifact whose `tokenizer_id` does not re-derive."""
        d = Path(card_dir)
        if not (d / TOKENIZER_FILE).is_file():
            raise FileNotFoundError(f"{d / TOKENIZER_FILE}: no merges yet; use Cst2k.base() before the fit")
        return cls._from_dir(d, merges=True, verify=verify)

    @classmethod
    def base(cls, card_dir: str | Path = DEFAULT_DIR, *, verify: bool = True) -> "Cst2k":
        """The base tokenizer: one id per base symbol, no merges (design §3)."""
        return cls._from_dir(Path(card_dir), merges=False, verify=verify)

    @classmethod
    def _from_dir(cls, d: Path, *, merges: bool, verify: bool) -> "Cst2k":
        card = json.loads((d / CARD_FILE).read_text(encoding="utf-8"))
        files = {n: (d / n).read_bytes() for n in (SYMBOLS_FILE, TOKENS_FILE, TOKENIZER_FILE)
                 if (d / n).is_file()}
        if verify:
            got = tokenizer_id_of(card, files)
            if card.get("tokenizer_id") != got:
                raise ValueError(f"{d}: tokenizer_id {card.get('tokenizer_id')} does not re-derive ({got})")
        sy = json.loads(files[SYMBOLS_FILE])
        alphabet = Alphabet(list(sy["keys"]), int(sy["n_special"]))
        if alphabet.keys[:len(SPECIAL_TOKENS)] != list(SPECIAL_TOKENS):
            raise ValueError("the specials are not at ids 0-7")
        table = TokenTable.load(d / TOKENS_FILE)
        m = None
        if merges:
            m = Merges(merges_of(json.loads(files[TOKENIZER_FILE])))
        if not merges and card.get("stage") == "fitted":
            # the BASE of a fitted artifact: the same symbols and token table, no merges. It is the
            # tokenizer the fitted card names as its base (`base_tokenizer_id`), so it presents that
            # id and stage `base`: a view built on it is the base view, whatever artifact it came from
            card = {**card, "stage": "base", "tokenizer_id": card.get("base_tokenizer_id"),
                    "V": None, "base_of": card.get("tokenizer_id")}
        tok = cls(alphabet, table, m, card)
        if merges and card.get("V") is not None and tok.V != card["V"]:
            raise ValueError(f"{d}: {tok.V} ids, the card says V = {card['V']}")
        return tok

    # ── the interface (design §3) ──────────────────────────────────────────────────────────────
    @property
    def V(self) -> int:
        return len(self.token_view)

    @property
    def dynamic_locals(self) -> bool:
        """A6's tokenizer (`cst2k_v6dv`, X-083 phase 2): no local is a row; a local encodes as its
        kind's placeholder row (`symbols.DYN_LOCAL_KEYS`), with no per-text cap, and a `where` helper
        (`auxlocal`) is a local of kind constant. Set by the base rule the card records."""
        return bool((self.card.get("rule") or {}).get("dynamic_locals", False))

    @property
    def tokenizer_id(self) -> str:
        return str(self.card.get("tokenizer_id", ""))

    @property
    def self_id(self) -> int:
        return self.alphabet.id_of[SELF_KEY]

    def ambient_id(self, name: str) -> int:
        """The row of a declared ambient constant (Article 2); none in the v5e-mathlibonly release."""
        return self.alphabet.id_of["a" + name]

    def arity(self, i: int) -> int:
        """How many names follow token `i` as its fillers (Q15)."""
        if i < len(self.alphabet) and self.alphabet.keys[i][0] == "x":
            return 0
        return self.token_view[i].count(NAME_CHAR)

    def symbolise(self, text: str, refs: Iterable[Any] = (), locals: Iterable[Any] | None = None, *,
                  scopes: Iterable[str] = (), tactics: Sequence[tuple[int, int, str]] | None = None,
                  kind: str = "print", inserts: Sequence[tuple[int, str]] = ()) -> Symbols:
        """Lean's lexer with the global token table plus the scoped tokens of `scopes`, then each
        lexeme classified (`scmd.tok.cst.symbols`). `refs` are the text's reference spans `(start,
        end, const_id, kind)` (or the view's `Ref`), `locals` its binder table's view: `(start, end,
        name)` occurrences and/or the names it binds.

        `kind` is `"print"` for a render (a target or a slot: printed in the root scope, so `scopes`
        is empty, and a scoped notation word the print holds is read as notation, since a print's
        locals are all in its binder table) or `"proof"` (pass the namespaces the declaration opens
        and its tactic records `(start, end, syntax kind)`; an unexplained identifier there refuses,
        because a proof's binder table can miss a local the rename did not reach).
        Raises `SymbolRefusal`."""
        if kind not in ("print", "proof"):
            raise ValueError(f"kind must be 'print' or 'proof', not {kind!r}")
        words = self.table.scoped_words() if kind == "print" else frozenset()
        dyn = {"local_cap": None, "aux_as_local": True, "inserts": inserts} if self.dynamic_locals else {}
        if inserts and not self.dynamic_locals:
            raise ValueError("an inserted declaration token (V-3) is A6's: this tokenizer has static locals")
        return symbolise(text, refs, locals, matcher=self.table.matcher(scopes), tactics=tactics,
                         notation_words=words, **dyn)

    def symbolise_term(self, symbols: Sequence[Any]) -> Symbols:
        """A term-family stream (the view's kernel-term S-expression: symbol strings, a `Hole` where a
        constant stands) as base symbols (`scmd.tok.cst.term`). Raises `SymbolRefusal` (literals,
        a 65th binder of a kind, a symbol of no class), never spells a name."""
        return _symbolise_term(symbols, local_cap=None) if self.dynamic_locals else _symbolise_term(symbols)

    def decode_term(self, ids: Sequence[int], fills: Sequence[Any] | None = None) -> list[Any]:
        """The term symbols `ids` encode: `P` at each name slot, or the next of `fills` when given
        (a `Hole`, a name). The inverse of `encode(symbolise_term(s))` up to the holes' fillers."""
        keys, slots = ids_to_symbols(ids, self.alphabet, self.token_view, self.self_id)
        out = keys_to_term(keys)
        if fills is not None:
            fills = list(fills)
            if len(fills) != len(slots):
                raise ValueError(f"{len(fills)} fills for {len(slots)} name slots")
            it = iter(fills)
            out = [next(it) if x == "P" else x for x in out]
        return out

    def term_text(self, ids: Sequence[int], filled: Sequence[str]) -> str:
        """A term stream's text: its symbols joined by single spaces, each name slot written by
        `filled` in order."""
        return " ".join(str(x) for x in self.decode_term(ids, filled))

    def merge_view(self, sym: Symbols) -> str:
        """`sym` as the merges see it: one character per base symbol, `P` per name. A file of these,
        one text per line over the train split, is the fit text (`fit.fit_artifact`)."""
        return merge_view(sym, self.alphabet, dynamic_locals=self.dynamic_locals)[0]

    def encode(self, sym: Symbols) -> tuple[list[int], list[tuple[int, int]]]:
        """`(ids, holes)`: ids in `[0, V)` with `HOLE_ID` at each constant, and `holes = [(position,
        const_id)]`. Raises `EncodeRefusal` for a symbol outside the base (Article 6, never `<unk>`)."""
        view, fill = merge_view(sym, self.alphabet, dynamic_locals=self.dynamic_locals)
        ids, toks = encode_view(view, fill, self.alphabet, self.merges, self.token_id)
        return ids, holes_of(ids, toks, sym)

    def name_positions(self, sym: Symbols) -> dict[int, int]:
        """For every NAME symbol of `sym` (a hole or a local: a `P` of the merge view), the position of
        its filler in `encode(sym)`'s ids. Exact under any merges (a filler follows its template), so a
        link to a local symbol lands on the local's own id and never on a template (A6's links)."""
        view, fill = merge_view(sym, self.alphabet, dynamic_locals=self.dynamic_locals)
        _ids, toks = encode_view(view, fill, self.alphabet, self.merges, self.token_id)
        at = [q for q, t in enumerate(toks) if t == NAME_CHAR]
        names = [i for i, c in enumerate(view) if c == NAME_CHAR]
        if len(at) != len(names):
            raise RuntimeError(f"{len(names)} names, {len(at)} fillers")
        return dict(zip(names, at))

    def id_offsets(self, sym: Symbols) -> list[tuple[int, int]]:
        """Each id of `encode(sym)` as a `[start, end)` range of `sym`'s text (code points), so a text
        span (a tactic's) maps onto ids (the view's `token_ranges`). A token covers its symbols, from
        the first one's start to the last one's end. A template's fillers follow it and belong to it:
        each is `[end - 1, end)` of its template, so starts and ends stay non-decreasing and a span
        that holds the template holds its names. A lone name is its own symbol's range. Base ids
        (no merges) are the symbols' own ranges."""
        if not sym.offs:
            raise ValueError("id_offsets needs a text's symbols (a term stream has no text offsets)")
        view, fill = merge_view(sym, self.alphabet, dynamic_locals=self.dynamic_locals)
        _ids, toks = encode_view(view, fill, self.alphabet, self.merges, self.token_id)
        out: list[tuple[int, int]] = []
        pos = 0                     # the next symbol a token starts at
        owed = 0                    # fillers still owed to the last template
        end = 0                     # that template's end
        for t in toks:
            if t == NAME_CHAR and owed:
                out.append((end - 1, end))
                owed -= 1
                continue
            if t == NAME_CHAR:      # a lone name: its own symbol
                out.append(tuple(sym.offs[pos]))
                pos += 1
                continue
            a0, b0 = sym.offs[pos][0], sym.offs[pos + len(t) - 1][1]
            end = max(a0 + 1, b0)
            out.append((a0, end))
            owed = t.count(NAME_CHAR)
            pos += len(t)
        return out

    def decode(self, ids: Sequence[int], filled: Sequence[str] | Mapping[int, str], *,
               strip_specials: bool = True) -> str:
        """The text of `ids`; `filled` names each name slot (a constant's position: `HOLE_ID`, an
        id outside V, or `⟨self⟩`), in order or by position. With `strip_specials`, `<pad>` is
        skipped and `<eos>` ends the text; any other special raises."""
        kw = {}
        if strip_specials:
            kw = {"special_stop": SPECIAL_TOKENS.index("<eos>"),
                  "special_skip": frozenset({SPECIAL_TOKENS.index("<pad>")})}
        return _decode(ids, filled, self.alphabet, self.token_view, self.self_id, **kw)

    def decode_spans(self, ids: Sequence[int], filled: Sequence[str]
                     ) -> tuple[str, list[tuple[int, int] | None]]:
        """`decode`'s text with `strip_specials`, and each id's `[start, end)` in it (`None` for an
        id that writes nothing): the per-id offset map a tactic-boundary repair cuts with
        (`scmd.data.view.decode2.decode_proof(offsets=True)`)."""
        from scmd.tok.cst.decode import decode_spans
        return decode_spans(ids, filled, self.alphabet, self.token_view, self.self_id,
                            special_stop=SPECIAL_TOKENS.index("<eos>"),
                            special_skip=frozenset({SPECIAL_TOKENS.index("<pad>")}))

    def name_slots(self, ids: Sequence[int]) -> list[int]:
        """Where in `ids` the names go, in order: what `decode`'s `filled` must cover."""
        return ids_to_symbols(ids, self.alphabet, self.token_view, self.self_id)[1]


def merges_of(doc: Mapping[str, Any]) -> list[tuple[str, str]]:
    """The merge list of an HF `tokenizer.json` (both serialisations: `"a b"` and `["a", "b"]`)."""
    out = []
    for m in doc["model"]["merges"]:
        if isinstance(m, str):
            a, b = m.split(" ")
        else:
            a, b = m
        out.append((a, b))
    return out


__all__ = ["Cst2k", "EncodeRefusal", "HOLE_ID", "KEY", "DEFAULT_DIR", "SELF_KEY", "v_rule",
           "tokenizer_id_of"]
