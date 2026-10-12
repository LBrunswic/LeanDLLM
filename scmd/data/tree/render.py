"""A tree with model leaf ids → position-free `Syntax` JSON for Lean's `tree_print` (D20, sampler §2).

The output is the format scmd-export's `syntaxOfJson` reads (`lean/scmd-export/ScmdExport/Verify.lean:49`,
copied into scmd-bench-tree's `TreeIn.lean` by the lean builder):

    ["node", <nameJson>, [kids]]     a node; nameJson = [["s", component] | ["n", k], …] (`nameOfJson`)
    ["atom", <val>]
    ["ident", <raw>, <nameJson>, []] no pre-resolutions (a parsed ident has none)
    ["missing"]

Kinds are written as NAME COMPONENTS, never as one `Name.toString` string, which does not round-trip
`«…»` (sampler §2); the components are `tree_print.name_parts`'s (ONE JSON PATH below). Lean receives exactly a `strip_paren` mutant: the Python side
re-inflates every stripped child (`hygieneInfo`, determined atoms, empty `optConfig`, determined
`null`s: `canon.reinflate`) and writes `⟨cdot-paren⟩` back as `Term.paren`; it does NOT write the
grouping parens, which Lean's parenthesizer restores.

TWO CONTRACT POINTS THE LEAN READER MUST HONOUR (`ESCAPE_KIND`):
* an ESCAPE (`⟨other/L⟩`, `⟨other/more⟩`) is written `["node", [["s","scmd"],["s","escape"]],
  [["atom", <category>], ["atom", <text>]]]`: the text is the escaped span's Lean source (the view's
  ids decoded, names written in), to be parsed in `<category>` (`term`, `tactic`, `conv`, or the
  slot key when the slot has no category). `<category>` `proof` is a ROOT escape: the whole proof
  text after the declaration's name, `:=` included;
* a `fieldIdx` (or other literal) whose leaf the view resolved to a constant (`.2` written as the
  projection, D5) is written as the plain `ident` that names it, which is what the flat path writes.

NAMES (`NameResolver`, `scmd.data.view.decode2`'s rule, field position known STRUCTURALLY): a constant
is written as its last component in field position — a `⟨dotted/k⟩` piece after the head, the FIELD
child of a `proj` / `dotIdent` / `pipeProj` (`FIELD_SLOTS`: that one slot, never the projected term
or a `pipeProj` argument), a resolved `fieldIdx` — and `⟨self⟩` always is; elsewhere it is
`_root_.<full name>`, or `<full name>` when `bare_resolver` says it resolves to itself in the
declaration's scope (`decode2.decode_proof`'s `bare`). Inside an escape the text decides, as
`decode2.decode_proof` does.

ONE JSON PATH (D20): `to_lean_json` IS `scmd.lean.tree_print.oracle_json`, the encoding the oracle's
reader is pinned to (`name_parts`, the inverse of `Name.toString`). Names and kinds are read as Lean
prints them, so `[anonymous]` (a re-inflated `hygieneInfo`) is the EMPTY name and an unescaped digit
component (`_private.….0.termZ`) is numeric. The two-path version this replaces wrote both as
one-component STRING names, which no re-parse is `structEq` to (eq_p 59/110 against 106/110 on the
same gold escape rows, tt/lean 6383356) and which names a private notation kind Lean does not have.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

from scmd.data.tree import vocab as VB
from scmd.data.tree.canon import CDOT_PAREN, CNode, CanonTables, reinflate
from scmd.data.tree.syntax import LITERAL_KINDS
from scmd.data.tree.types import LEAF_CONST, TreeVocab

ESCAPE_KIND = ("scmd", "escape")
#: the ONE slot of each projection kind that is in field position (Lean v4.31.0 and v4.33.1,
#: `src/lean/Lean/Parser/Term.lean`: `proj := trailing_parser checkNoWsBefore >> "." >> checkNoWsBefore
#: >> (fieldIdx <|> rawIdent)`, so `[term, ".", field]`; `dotIdent := "." >> checkNoWsBefore >>
#: rawIdent`, `[".", field]`; `pipeProj := " |>." >> checkNoWsBefore >> (fieldIdx <|> rawIdent) >>
#: optional explicitUnivSuffix >> many argument`, `[term, "|>.", field, univ?, args]`). Keyed by SLOT,
#: not by parent kind: the projected term (`proj#0`, `pipeProj#0`) and a `pipeProj` argument
#: (`pipeProj#4.k`) are ordinary term positions, and marking them field wrote `(Fin.le_castSucc_iff).2`
#: as `(le_castSucc_iff).2` — 10,225 constant leaves of the built sidecar (proj#0 10,084, pipeProj#0 13,
#: pipeProj#4.* 128; 18 holes in tt/lean's 110 gold escape rows).
FIELD_SLOTS = frozenset({"Lean.Parser.Term.proj#2", "Lean.Parser.Term.dotIdent#1",
                         "Lean.Parser.Term.pipeProj#2"})
#: the literal kind whose resolved leaf is a field (D5 `fieldIdx_proj`: `.2` resolved to `And.right`);
#: it is the only literal kind the built sidecar holds a constant leaf under (`fieldIdx#0`, 31,275)
FIELD_LITERAL = "fieldIdx"


class RenderError(ValueError):
    pass


@dataclass
class NameResolver:
    """A model id at a LEAF_CONST position → the Lean text of its name (`decode2`'s rule).

    `core[j]` is core token `V + j`'s constant, `slot_consts[j]` pointer `V_out + j`'s, `target`
    the declaration (`⟨self⟩`); `name_parts(c)` a constant's name components; `bare(full)` the
    declaration scope's `decode2.bare_resolver` (optional)."""

    vocab_size: int
    v_out: int
    self_id: int
    core: Sequence[int | None]
    slot_consts: Sequence[int]
    target: int
    name_parts: Callable[[int], tuple]
    bare: Callable[[str], bool] | None = None

    def const_of(self, x: int) -> tuple[int, str]:
        x = int(x)
        if x == self.self_id:
            return int(self.target), "self"
        if self.vocab_size <= x < self.v_out:
            c = self.core[x - self.vocab_size]
            if c is None:
                raise RenderError(f"core token {x} names no constant of this view")
            return int(c), "core"
        if self.v_out <= x < self.v_out + len(self.slot_consts):
            return int(self.slot_consts[x - self.v_out]), "pointer"
        raise RenderError(f"id {x} at a constant leaf is not a core token, a pointer or ⟨self⟩")

    def __call__(self, x: int, field: bool) -> str:
        from scmd.data.view.decode import display, user_parts
        c, how = self.const_of(x)
        parts = user_parts(self.name_parts(c))
        if how == "self" or field:
            return display(parts[-1:])
        full = display(parts)
        if self.bare is not None and self.bare(full):
            return full
        return "_root_." + full


def name_json(text: str) -> list:
    """A `Name.toString` as `nameJson` components: `scmd.lean.tree_print.name_parts`, the one reading
    (`[anonymous]` is the empty name, an unescaped digit component is numeric, `«…»` is one component).
    Imported at call time, so importing this module never loads `scmd.lean` (M3 imports `scmd.data.tree`
    and must never import M1: `tests/unit/test_model_repair.py`)."""
    from scmd.lean.tree_print import name_parts
    return name_parts(text)


# ── arrays → canonical nodes ───────────────────────────────────────────────────────────────────────


def _children(parent: Sequence[int]) -> list[list[int]]:
    kids: list[list[int]] = [[] for _ in parent]
    for v in range(1, len(parent)):
        kids[parent[v]].append(v)
    return kids


def _cnodes(cons, leaf_kind, leaf_val, parent, slot, vocab: TreeVocab) -> CNode:
    """The canonical tree (`canon.CNode`) a vocabulary tree stands for: `null/more` chunks joined,
    leaves and the escape / dotted / numeral constructors as leaf nodes (`@const`, `@token`,
    `@escape`, `@dotted`, `@num`) whose `rec` carries what `_leaf_json` needs."""
    kids = _children(parent)
    names = vocab.kinds
    keys = vocab.slot_keys

    def leafrec(v, parent_kind, piece=None, at=None):
        # `at`: the slot that decides field position — the leaf's own, or for a `⟨dotted/k⟩` piece
        # the dotted node's (its head is a field exactly when the whole identifier is one)
        if leaf_kind[v] == LEAF_CONST:
            field = ((at if at is not None else keys[slot[v]]) in FIELD_SLOTS
                     or parent_kind == FIELD_LITERAL or (piece is not None and piece > 0))
            return CNode("@const", keys[slot[v]], [], 0, (int(leaf_val[v]), field, parent_kind), None, None)
        return CNode("@token", keys[slot[v]], [], 0, (int(leaf_val[v]), parent_kind), None, None)

    def build(v, parent_kind):
        c = cons[v]
        if c < 0:
            return leafrec(v, parent_kind)
        name = names[c]
        key = keys[slot[v]]
        if name.startswith("⟨other/"):
            return CNode("@escape", key, [], 0, _flat_escape(v), None, None)
        if name.startswith("⟨dotted/"):
            return CNode("@dotted", key, [], 0, [leafrec(u, parent_kind, q, key) for q, u in enumerate(kids[v])],
                         None, None)
        if name.startswith("⟨num/"):
            return CNode("@num", key, [], 0, [int(leaf_val[u]) for u in kids[v]], None, None)
        if name.startswith("null/"):
            k, ks = _unchunk(v)
            return CNode(f"null/{k}", key, [build(u, parent_kind) for u in ks], 0, None, None, None)
        return CNode(name, key, [build(u, name if name != CDOT_PAREN else "Lean.Parser.Term.paren")
                                 for u in kids[v]], 0, None, None, None)

    def _unchunk(v):
        name = names[cons[v]]
        if name != VB.NULL_MORE:
            return int(name[5:]), list(kids[v])
        ks = list(kids[v])
        last = ks.pop()
        if cons[last] < 0 or not names[cons[last]].startswith("null/"):
            raise RenderError("a null/more chunk whose last child is not a list")
        k2, ks2 = _unchunk(last)
        return VB.NULL_CAP + k2, ks + ks2

    def _flat_escape(v):
        out = []
        for u in kids[v]:
            if cons[u] >= 0:
                out.extend(_flat_escape(u))
            else:
                out.append((int(leaf_kind[u]), int(leaf_val[u])))
        return out

    return build(0, None)


# ── leaves → JSON ──────────────────────────────────────────────────────────────────────────────────


def token_text(tok: Any, x: int) -> str:
    """One id's text on its own (a local, a syntax word, a numeral character)."""
    from scmd.tok.cst.symbols import symbol_text
    a = tok.alphabet
    if 0 <= x < len(a.keys) and x >= a.n_special and a.keys[x][0] in "xsn":
        return symbol_text(a.keys[x])
    try:
        return tok.decode([int(x)], [])
    except Exception as e:  # a template that needs fillers, a special, an id outside V
        raise RenderError(f"token {x} has no text of its own: {e}") from None


def escape_text(tok: Any, items: Sequence[tuple[int, int]], names: Callable[[int, bool], str]) -> str:
    """An escape's Lean text: its ids decoded, each constant named as `decode2.decode_proof` does
    (field position read off the text before it)."""
    from scmd.data.view.decode import FIELD_CLASSES, token_before_dot
    ids = [-1 if k == LEAF_CONST else int(v) for k, v in items]
    consts = [int(v) for k, v in items if k == LEAF_CONST]
    sent = tok.decode(ids, [chr(0xF0000 + q) for q in range(len(consts))])
    out, at = [], 0
    for q, x in enumerate(consts):
        p = sent.index(chr(0xF0000 + q), at)
        out.append(sent[at:p])
        # `decode2._name`: the last component after a dot that follows no term (`space`, `other`)
        # or follows a term (`FIELD_CLASSES`); the full name anywhere else
        cls = token_before_dot("".join(out))[0]
        out.append(names(x, cls in ("space", "other") or cls in FIELD_CLASSES))
        at = p + 1
    out.append(sent[at:])
    return "".join(out)


def slot_category(vocab: TreeVocab, key: str) -> str:
    cat = (vocab.grammar.get("slot_category") or {}).get(key)
    return cat or key


@dataclass
class _Ctx:
    vocab: TreeVocab
    tok: Any
    names: Callable[[int, bool], str]
    atoms_at: Mapping[str, Any]
    ident_slots: frozenset


def _leaf_json(n: CNode, cx: _Ctx) -> list:
    if n.cons == "@const":
        x, field, _ = n.rec
        t = cx.names(x, field)
        return ["ident", t, t]
    if n.cons == "@token":
        x, _ = n.rec
        t = token_text(cx.tok, x)
        if t in cx.atoms_at.get(n.slot, ()):
            return ["atom", t]
        if n.slot in cx.ident_slots:
            return ["ident", t, t]
        keys = cx.tok.alphabet.keys
        return ["atom", t] if (x < len(keys) and keys[x][0] == "s") else ["ident", t, t]
    if n.cons == "@num":
        return ["atom", "".join(token_text(cx.tok, x) for x in n.rec)]
    if n.cons == "@dotted":
        t = ".".join(_leaf_json(p, cx)[1] for p in n.rec)
        return ["ident", t, t]
    if n.cons == "@escape":
        key = n.slot
        cat = "proof" if key == "<root>#" else slot_category(cx.vocab, key)
        return ["escape", cat, escape_text(cx.tok, n.rec, cx.names)]
    raise RenderError(f"leaf {n.cons}")


def _fix_literals(t: list) -> list:
    """A literal node whose leaf is a resolved constant is the identifier itself (D5)."""
    if t[0] != "node":
        return t
    kids = [_fix_literals(c) for c in t[2]]
    if t[1] in LITERAL_KINDS and len(kids) == 1 and kids[0][0] == "ident":
        return kids[0]
    return ["node", t[1], kids]


_RT: dict[int, dict] = {}


def _render_tables(vocab: TreeVocab) -> dict:
    rt = _RT.get(id(vocab))
    if rt is None or rt["vocab"] is not vocab:
        g = vocab.grammar
        rt = {"vocab": vocab,
              "atoms_at": {k: frozenset(v) for k, v in (g.get("leaf_atoms") or {}).items()},
              "ident_slots": frozenset(g.get("leaf_ident_slots") or ())}
        _RT[id(vocab)] = rt
    return rt


def to_plain(tree: Any, vocab: TreeVocab, *, tok: Any, names: Callable[[int, bool], str],
             leaf_ids: Sequence[int] | None = None) -> list:
    """The re-inflated tree in PLAIN form: `["node", kind, kids]`, `["atom", v]`,
    `["ident", raw, val]`, `["escape", category, text]`. `tree` has `cons`, `leaf_kind`,
    `leaf_val`, `parent`, `slot` (a `TreeExample` or a canvas `PartialTree`); `leaf_ids`, when
    given, replaces `leaf_val` at the leaves (the assembler's model ids). `names(x, field)` writes a
    LEAF_CONST value `x` (a `NameResolver` for model ids)."""
    lv = list(tree.leaf_val) if leaf_ids is None else [
        int(leaf_ids[v]) if tree.cons[v] < 0 else 0 for v in range(len(tree.cons))]
    root = _cnodes(tree.cons, tree.leaf_kind, lv, tree.parent, tree.slot, vocab)
    tables: CanonTables = VB.tables_of(vocab)
    rt = _render_tables(vocab)
    cx = _Ctx(vocab, tok, names, rt["atoms_at"], rt["ident_slots"])
    return _fix_literals(reinflate(root, tables, lambda n: _leaf_json(n, cx)))


def to_lean_json(plain: list) -> list:
    """PLAIN form → `syntaxOfJson`'s format: `scmd.lean.tree_print.oracle_json`, the ONE path (module
    docstring). Kinds and identifier values are read with `name_parts`; an escape is
    `tree_print.escape(category, text)`, the shape `ESCAPE_KIND` names."""
    from scmd.lean.tree_print import oracle_json
    return oracle_json(plain)


def to_syntax_json(tree: Any, vocab: TreeVocab, *, tok: Any, names: Callable[[int, bool], str],
                   leaf_ids: Sequence[int] | None = None) -> list:
    """`to_plain` then `to_lean_json`: the request body of `tree_print` (sampler §2)."""
    return to_lean_json(to_plain(tree, vocab, tok=tok, names=names, leaf_ids=leaf_ids))


def plain_text(plain: list) -> str:
    """The leaves' text in order, space-separated (a cheap fingerprint for tests and ledgers)."""
    out: list[str] = []

    def go(t):
        if t[0] == "node":
            for c in t[2]:
                go(c)
        elif t[0] in ("atom", "ident"):
            out.append(t[1])
        elif t[0] == "escape":
            out.append(t[2])
    go(plain)
    return " ".join(out)

