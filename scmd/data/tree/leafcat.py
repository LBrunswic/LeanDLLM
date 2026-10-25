"""Leaf categories: which model ids a LEAF may take at each slot, so that the sampler's legality mask
and the renderer (`scmd.data.tree.render`) agree BY CONSTRUCTION (smoke 20261012T230113Z: 42 of 64
`ok` trees refused by `render.to_plain`, workload §5 Step 6).

WHY D10 IS NOT ENOUGH
─────────────────────
D10's mask (`canvas.legal_mask` with `tree_sample.id_classes`) admits, at any slot whose
`allowed_leaf` holds LEAF_TOKEN, EVERY cst2k id in `[n_special, V)` but `⟨self⟩`: 2,551 ids, of which
398 are TEMPLATES (a merge view with `P` holes: `render.token_text` refuses them, "template N is short
of a filler"), 245 are multi-symbol MERGES, 65 are layout breaks and 26 are term-stream symbols. The
gold never puts any of those at a leaf: over the built sidecar's 1,074,544 TOKEN leaves every id is
ONE base symbol (`tests/unit/test_tree_leafcat_measure.py`). The renderer writes a leaf by its slot
(`render._leaf_json`): an atom when its text is one of the slot's `leaf_atoms`, an identifier at a
`leaf_ident_slots` slot, the pieces of a `⟨dotted/k⟩` joined by `.`, the characters of a `⟨num/k⟩`
concatenated, an escape's ids decoded as one flat cst2k stream.

THE CATEGORIES (one per slot, `CATEGORY_KINDS`)
───────────────────────────────────────────────
Over BASE symbols only (`x < len(alphabet)`, specials and `⟨self⟩` excluded — `⟨self⟩` is CONST):
* `numeral` (`⟨num⟩#0`): the numeral characters (`n…` keys). No CONST.
* `field`   (`⟨dotted⟩#0`, `⟨dotted⟩#1`): an identifier piece — a local, or an identifier-shaped
            syntax word (`lex.is_identifier_shaped`); CONST (a constant piece) allowed.
* `atom`    (a slot in `leaf_atoms` and not in `leaf_ident_slots`): a syntax word whose text is one of
            the slot's atoms. No CONST: the renderer would write a constant there as an identifier
            where the grammar holds a fixed keyword. 62 atom slots of the built sidecar hold only
            atoms NO base symbol spells (scoped notation tokens: `αₗ`, `[T;T⁻¹]`, `config`): no leaf
            can stand there (`leaf_possible`), and the sampler's budget knows it (`min_sizes`).
* `name`    (every other ordinary slot): a local, an identifier-shaped syntax word, or one of the
            slot's atoms (a slot in both tables: `group#0` holds `:` and `|` as atoms); CONST allowed.
* `escape`  (`⟨other⟩#0`): the whole flat stream — every id in `[n_special, V)` but `⟨self⟩`, merges
            and templates included, as the flat path emits them; CONST allowed. A static set cannot
            say whether an escape decodes (a template needs `arity` names after it), so the sampler
            also applies `scmd.model.syntax.ViewGrammar`'s l1 hole grammar across the escape node's
            chained leaves (`TreeSampler`, "ESCAPES").
Nothing about a slot's `allowed_leaf` (D10) is widened: a category only REMOVES ids. The gold is the
check, not the source: the rule is the tokenizer's classes and the vocabulary's own `leaf_atoms` /
`leaf_ident_slots` tables, and the measure test asserts it forbids 0 gold leaves of the full sidecar.

This module imports no torch; `tables()` returns numpy arrays `canvas.legal_tables` takes.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final, Sequence

from scmd.data.tree import vocab as VB
from scmd.data.tree.types import TreeVocab

FORMAT: Final[str] = "scmd-tree-leafcat/1"
CATEGORY_KINDS: Final[tuple[str, ...]] = ("numeral", "field", "atom", "name", "escape")


class LeafCatError(ValueError):
    pass


@dataclass(frozen=True)
class LeafCats:
    """`slot_cat[s]` indexes `cats`; `cat_token[c]` the base ids a TOKEN leaf may take (over
    `[0, V)`), `cat_const[c]` whether a CONST leaf (core, `⟨self⟩`, pointer) may stand there."""

    kinds: tuple[str, ...]                    # per category: one of CATEGORY_KINDS
    atoms: tuple[tuple[str, ...], ...]        # per category: the atom texts it adds
    cat_token: tuple[frozenset[int], ...]
    cat_const: tuple[bool, ...]
    slot_cat: tuple[int, ...]
    vocab_size: int
    escape_slot: int

    @property
    def n_cats(self) -> int:
        return len(self.kinds)

    def token_ok(self, slot: int, x: int) -> bool:
        return int(x) in self.cat_token[self.slot_cat[int(slot)]]

    def const_ok(self, slot: int) -> bool:
        return self.cat_const[self.slot_cat[int(slot)]]

    def leaf_possible(self, vocab: TreeVocab) -> tuple[bool, ...]:
        """Per slot: can a leaf stand there at all, after D10 AND the category — a TOKEN leaf with a
        non-empty id set, or a CONST leaf (`⟨self⟩` is always a CONST-class id). `tree_sample.min_sizes`
        reads it, so the budget never counts on a leaf the mask forbids."""
        from scmd.data.tree.types import LEAF_CONST, LEAF_TOKEN
        return tuple(bool((LEAF_TOKEN in vocab.allowed_leaf[s] and self.cat_token[c])
                          or (LEAF_CONST in vocab.allowed_leaf[s] and self.cat_const[c]))
                     for s, c in enumerate(self.slot_cat))

    def tables(self, v_out: int) -> dict[str, Any]:
        """numpy `leaf_cat (n_slots,) int64`, `cat_token (n_cats, v_out) bool` (False at and past
        `V`: CONST-class ids are `cat_const`'s), `cat_const (n_cats,) bool`."""
        import numpy as np
        if v_out < self.vocab_size:
            raise LeafCatError(f"v_out {v_out} < V {self.vocab_size}")
        tok = np.zeros((self.n_cats, int(v_out)), dtype=bool)
        for c, ids in enumerate(self.cat_token):
            if ids:
                tok[c, np.fromiter(ids, dtype=np.int64)] = True
        return {"leaf_cat": np.asarray(self.slot_cat, dtype=np.int64), "cat_token": tok,
                "cat_const": np.asarray(self.cat_const, dtype=bool)}

    def summary(self) -> dict[str, Any]:
        import collections
        by = collections.Counter(self.kinds[c] for c in self.slot_cat)
        return {"format": FORMAT, "n_cats": self.n_cats, "slots_by_kind": dict(sorted(by.items())),
                "ids_by_kind": {k: max((len(self.cat_token[c]) for c in range(self.n_cats)
                                        if self.kinds[c] == k), default=0) for k in CATEGORY_KINDS}}


def base_classes(tok: Any) -> dict[str, list[int]]:
    """The base symbols of a cst2k tokenizer by what a leaf can do with them: `local`, `word`
    (identifier-shaped syntax), `syntax` (every `s…` symbol), `numeral`, `flat` (every id in
    `[n_special, V)` but `⟨self⟩`). Needs `tok.alphabet` (a `Cst2k`)."""
    from scmd.tok.cst.lex import is_identifier_shaped
    from scmd.tok.cst.symbols import LOCAL, NUMERAL, SYNTAX, symbol_text

    a = getattr(tok, "alphabet", None)
    if a is None:
        raise LeafCatError("leaf categories need a cst2k tokenizer (an `alphabet`)")
    self_id = int(tok.self_id)
    out: dict[str, list[int]] = {"local": [], "word": [], "syntax": [], "numeral": []}
    for x in range(int(a.n_special), len(a.keys)):
        if x == self_id:
            continue
        k = a.keys[x]
        if k[0] == LOCAL:
            out["local"].append(x)
        elif k[0] == NUMERAL:
            out["numeral"].append(x)
        elif k[0] == SYNTAX:
            out["syntax"].append(x)
            if is_identifier_shaped(symbol_text(k)):
                out["word"].append(x)
    out["flat"] = [x for x in range(int(a.n_special), int(tok.V)) if x != self_id]
    return out


def leaf_categories(vocab: TreeVocab, tok: Any) -> LeafCats:
    """The categories of every slot of `vocab` under tokenizer `tok` (module docstring)."""
    from scmd.tok.cst.symbols import symbol_text

    bc = base_classes(tok)
    a = tok.alphabet
    by_text: dict[str, list[int]] = {}
    for x in bc["syntax"]:
        by_text.setdefault(symbol_text(a.keys[x]), []).append(x)
    g = vocab.grammar or {}
    atoms_at = {k: tuple(sorted(v)) for k, v in (g.get("leaf_atoms") or {}).items()}
    ident = frozenset(g.get("leaf_ident_slots") or ())
    names = frozenset(bc["local"]) | frozenset(bc["word"])
    cats: dict[tuple[str, tuple[str, ...]], int] = {}
    kinds: list[str] = []
    atoms: list[tuple[str, ...]] = []
    cat_token: list[frozenset[int]] = []
    cat_const: list[bool] = []

    def cat(kind: str, at: tuple[str, ...] = ()) -> int:
        key = (kind, at)
        c = cats.get(key)
        if c is not None:
            return c
        at_ids = frozenset(x for t in at for x in by_text.get(t, ()))
        if kind == "numeral":
            ids, const = frozenset(bc["numeral"]), False
        elif kind == "field":
            ids, const = names, True
        elif kind == "atom":
            ids, const = at_ids, False
        elif kind == "name":
            ids, const = names | at_ids, True
        elif kind == "escape":
            ids, const = frozenset(bc["flat"]), True
        else:  # pragma: no cover
            raise LeafCatError(kind)
        c = cats[key] = len(kinds)
        kinds.append(kind)
        atoms.append(at)
        cat_token.append(ids)
        cat_const.append(const)
        return c

    slot_cat: list[int] = []
    esc = -1
    for s, key in enumerate(vocab.slot_keys):
        if key == VB.NUM_DIGIT:
            slot_cat.append(cat("numeral"))
        elif key in (VB.DOT_HEAD, VB.DOT_TAIL):
            slot_cat.append(cat("field"))
        elif key == VB.ESC_TOK:
            esc = s
            slot_cat.append(cat("escape"))
        elif key in atoms_at and key not in ident:
            slot_cat.append(cat("atom", atoms_at[key]))
        else:
            slot_cat.append(cat("name", atoms_at.get(key, ())))
    if esc < 0:
        raise LeafCatError(f"the vocabulary has no escape slot {VB.ESC_TOK!r}")
    return LeafCats(kinds=tuple(kinds), atoms=tuple(atoms), cat_token=tuple(cat_token),
                    cat_const=tuple(cat_const), slot_cat=tuple(slot_cat), vocab_size=int(tok.V),
                    escape_slot=esc)


def forbidden_leaves(lc: LeafCats, slot: Sequence[int], leaf_kind: Sequence[int],
                     leaf_val: Sequence[int]) -> dict[str, int]:
    """Gold leaves the categories forbid, counted by category kind and leaf kind (numpy arrays or
    sequences over a tree's or a whole sidecar's nodes; `leaf_val` a TOKEN leaf's cst2k id — a CONST
    leaf's value is not read)."""
    import numpy as np
    from scmd.data.tree.types import LEAF_CONST, LEAF_TOKEN

    sl = np.asarray(slot, dtype=np.int64)
    lk = np.asarray(leaf_kind)
    lv = np.asarray(leaf_val, dtype=np.int64)
    t = lc.tables(lc.vocab_size)
    cat = t["leaf_cat"][sl]
    out: dict[str, int] = {}
    tm = lk == LEAF_TOKEN
    v_ok = (lv >= 0) & (lv < lc.vocab_size)
    tok_ok = np.zeros(len(sl), dtype=bool)
    tok_ok[tm & v_ok] = t["cat_token"][cat[tm & v_ok], lv[tm & v_ok]]
    cm = lk == LEAF_CONST
    con_ok = t["cat_const"][cat]
    for k_name, m, ok in (("token", tm, tok_ok), ("const", cm, con_ok)):
        bad = m & ~ok
        for c in np.unique(cat[bad]).tolist():
            key = f"{k_name}@{lc.kinds[int(c)]}"
            out[key] = out.get(key, 0) + int((bad & (cat == c)).sum())
        out[f"{k_name}_leaves"] = int(m.sum())
        out[f"{k_name}_forbidden"] = int(bad.sum())
    return out


def view_tokenizer(shard: Any) -> tuple[Any, str]:
    """The tokenizer the view was encoded with — the one the leaf categories are read from — and
    where it was found. The manifest names the artifact by ABSOLUTE path (a build's worktree, which
    may be gone); when that path is missing, this repo's committed cst2k cards (`cst2k*` under
    `ARTIFACT_ROOT`, the default first — a v6 view's is `cst2k_v6`) are tried, and one is used IF its
    re-derived `tokenizer_id` is the one the view was encoded with — the identical check
    `Shard2.tokenizer` makes, never the artifact's name — and refused (`LeafCatError`) when none is.

    ONE resolver for training and sampling (D27): `scmd.train.tree.TreeSource` calls it directly and
    `scmd.eval.v5e_draw.view_tokenizer` (the draw path's) delegates here, so the two sides read their
    categories off the same tokenizer object by the same rule. It lives in M2 because M5 may not
    import M7."""
    from pathlib import Path

    t = shard.manifest.get("tokenizer") or {}
    art = t.get("artifact")
    if t.get("name") != "cst2k" or (art and Path(art, "CARD.json").is_file()):
        return shard.tokenizer(), str(art or "the view's own")
    from scmd.tok.artifacts import ARTIFACT_ROOT, CARD_FILE, TOKENIZER_FILE
    from scmd.tok.cst.tokenizer import DEFAULT_DIR, Cst2k

    base = t.get("stage") == "base"
    seen = []
    for d in sorted(ARTIFACT_ROOT.glob("cst2k*"), key=lambda p: (p != DEFAULT_DIR, p.name)):
        if not (d / CARD_FILE).is_file() or not (base or (d / TOKENIZER_FILE).is_file()):
            seen.append(f"{d.name}: no {'merges' if (d / CARD_FILE).is_file() else 'card'}")
            continue
        tok = (Cst2k.base if base else Cst2k.load)(d)
        if tok.tokenizer_id == t.get("tokenizer_id"):
            return tok, f"{d} (the manifest's {art} is missing; tokenizer_id matches)"
        seen.append(f"{d.name}: {tok.tokenizer_id[:16]}")
    raise LeafCatError(f"the view was encoded with cst2k {str(t.get('tokenizer_id'))[:16]} at "
                       f"{art} (missing); this repo's cards are {'; '.join(seen)}")


__all__ = ["CATEGORY_KINDS", "FORMAT", "LeafCatError", "LeafCats", "base_classes",
           "forbidden_leaves", "leaf_categories", "view_tokenizer"]
