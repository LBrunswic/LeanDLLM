"""A6's tokenizer (`cst2k_v6dv`, X-083 phase 2, the handoff's step 3): no local is a row.

On the synthetic census of `test_tok_cst_tokenizer`: the dynamic base rule replaces the 64+64
canonical rows, `this` and the machine locals by three placeholder rows (term, hyp, helper) and
admits `auxlocal`; the static rule is byte-identical to before (its card carries no new key); a dynamic
tokenizer encodes every local as its kind's row with no per-text cap, keeps the NAMES in the symbols
(the view resolves binders from them before they are dropped), places an inserted declaration token
(V-3's anonymous `this`) at width 0, and turns a `where` helper into a local of kind constant (V-4);
`name_positions` lands a local on its own filler under any merge.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import test_tok_cst_tokenizer as TT
from scmd.tok.artifacts import CARD_FILE
from scmd.tok.cst.encode import EncodeRefusal
from scmd.tok.cst.fit import BaseRule, base_symbols, canonical_locals
from scmd.tok.cst.lex import TokenTable
from scmd.tok.cst.symbols import (DYN_LOCAL_KEYS, LOCAL, SymbolRefusal, dyn_local_key, render, symbolise)
from scmd.tok.cst.term import symbolise_term
from scmd.tok.cst.tokenizer import SYMBOLS_FILE, TOKENS_FILE, Cst2k, tokenizer_id_of


def _dyn_artifact(d: Path, *, merges=None) -> Cst2k:
    keys, cls_of = base_symbols(TT._census(TT.TEXTS), BaseRule.dynamic(word_floor=1))
    d.mkdir(parents=True, exist_ok=True)
    (d / TOKENS_FILE).write_text(json.dumps({"global": TT.GLOBAL + ["have"], "scoped": {}, "lean_githash": "t"}))
    (d / SYMBOLS_FILE).write_text(json.dumps({"n_special": 8, "keys": keys,
                                              "classes": [cls_of[k] for k in keys]}, ensure_ascii=False))
    card = {"key": "cst2k", "stage": "base", "V": None,
            "rule": BaseRule.dynamic(word_floor=1).as_dict()}
    if merges is not None:
        (d / "tokenizer.json").write_text(json.dumps({"model": {"merges": [list(m) for m in merges]}}))
        card["stage"], card["V"] = "fitted", len(keys) + len(merges)
    files = {n: (d / n).read_bytes() for n in (SYMBOLS_FILE, TOKENS_FILE, "tokenizer.json") if (d / n).is_file()}
    card["tokenizer_id"] = tokenizer_id_of(card, files)
    (d / CARD_FILE).write_text(json.dumps(card))
    return Cst2k.load(d) if merges is not None else Cst2k.base(d)


def test_the_dynamic_rule_has_three_placeholder_rows_and_the_static_one_is_unchanged():
    cen = TT._census(TT.TEXTS)
    st, st_cls = base_symbols(cen, BaseRule(word_floor=1))
    dy, dy_cls = base_symbols(cen, BaseRule.dynamic(word_floor=1))
    loc = [LOCAL + x for x in canonical_locals()] + [LOCAL + "this"]
    assert set(loc) <= set(st) and not set(loc) & set(dy)
    assert [k for k in dy if dy_cls[k] == "local_placeholder"] == list(DYN_LOCAL_KEYS)
    assert len(st) - len(dy) == len(loc) - len(DYN_LOCAL_KEYS)
    # the static rule's card is the one every committed artifact carries (no new key, same id)
    assert "dynamic_locals" not in BaseRule(word_floor=20).as_dict()
    assert BaseRule.dynamic().as_dict()["dynamic_locals"] and "auxlocal" not in BaseRule.dynamic().never_words
    assert dyn_local_key("x₃") == "xx" and dyn_local_key("h₀") == dyn_local_key("this") == "xh"
    assert dyn_local_key("inst_scmdb0") == "xx" and dyn_local_key("a") == "xa"


def test_a_dynamic_tokenizer_encodes_locals_by_kind_with_no_cap(tmp_path):
    tok = _dyn_artifact(tmp_path / "d")
    assert tok.dynamic_locals and not TT._write_artifact(tmp_path / "s").dynamic_locals
    row = {k: tok.alphabet.id_of[k] for k in DYN_LOCAL_KEYS}
    for text, refs, locs, tac, kind in TT.TEXTS:
        sym = tok.symbolise(text, refs, locs, tactics=tac, kind=kind)
        ids, _holes = tok.encode(sym)
        # the names stay in the symbols (the view resolves binders from them) …
        names = [k[1:] for k in sym.keys if k[0] == LOCAL]
        assert names and all(n in ("x₀", "x₁", "h₀") for n in names)
        # … and every local is its kind's row in the ids
        got = [i for i in ids if i in row.values()]
        assert got == [row[dyn_local_key(n)] for n in names]
    big = "(x₉₉ : ℕ) : x₉₉ = x₉₉"
    with pytest.raises(SymbolRefusal, match="local_overflow"):
        symbolise(big, (), ["x₉₉"], matcher=TokenTable(TT.GLOBAL).matcher())
    ids, _ = tok.encode(tok.symbolise(big, (), ["x₉₉"]))
    assert ids.count(row["xx"]) == 3
    # the term family: no cap either, names kept
    t = symbolise_term(["(", "%pi", "%d", "x₉₉", "_", "x₉₉", ")"], local_cap=None)
    assert t.keys[3] == "xx₉₉"
    with pytest.raises(SymbolRefusal):
        symbolise_term(["(", "%pi", "%d", "x₉₉", "_", "x₉₉", ")"])


def test_name_positions_land_on_the_fillers_under_a_template(tmp_path):
    base = _dyn_artifact(tmp_path / "b")
    lp = base.alphabet.char[base.alphabet.id_of["s("]]
    tok = _dyn_artifact(tmp_path / "m", merges=[(lp, "P")])
    for t in TT.TEXTS:
        sym = tok.symbolise(t[0], t[1], t[2], tactics=t[3], kind=t[4])
        ids, holes = tok.encode(sym)
        at = tok.name_positions(sym)
        names = [i for i, k in enumerate(sym.keys) if k[0] == LOCAL or k == "P"]
        assert sorted(at) == names
        for i, p in at.items():
            want = -1 if sym.keys[i] == "P" else tok.alphabet.id_of[dyn_local_key(sym.keys[i][1:])]
            assert ids[p] == want
    sym = tok.symbolise(*TT.TEXTS[0][:3])
    ids, _ = tok.encode(sym)
    assert ids[0] == base.V and tok.name_positions(sym)[1] == 1      # `(P` then the local's filler


def test_an_inserted_declaration_token_sits_at_width_zero_at_its_anchor(tmp_path):
    tok = _dyn_artifact(tmp_path / "d")
    text = "(x₀ : ℕ) : x₀ + 0 = x₀"
    colon = text.index(":", 5)                          # the header colon, as an anchor `[s, s]`
    sym = tok.symbolise(text, (), ["x₀"], inserts=[(colon, "xthis")])
    j = sym.keys.index(LOCAL + "this")
    assert sym.offs[j] == (colon, colon) and sym.keys[j + 1] == "s:"
    assert render(sym.keys, []).replace(" ", "") == text[:colon].replace(" ", "") + "this" + text[colon:].replace(" ", "")
    ids, _ = tok.encode(sym)
    assert tok.alphabet.id_of["xh"] in ids
    # an insertion is A6's only: the static tokenizer refuses it, and one off the text is a bug
    with pytest.raises(ValueError, match="A6"):
        TT._write_artifact(tmp_path / "s").symbolise(text, (), ["x₀"], inserts=[(colon, "xthis")])
    with pytest.raises(ValueError, match="outside"):
        tok.symbolise(text, (), ["x₀"], inserts=[(len(text) + 1, "xthis")])
    # at the end of the text, after its trailing whitespace
    sym = tok.symbolise(text + " ", (), ["x₀"], inserts=[(len(text) + 1, "xthis")])
    assert sym.keys[-1] == LOCAL + "this"


def test_a_where_helper_is_a_local_of_kind_constant_under_dynamic_locals(tmp_path):
    tok = _dyn_artifact(tmp_path / "d")
    stat = TT._write_artifact(tmp_path / "s")
    text = "(x₀ : ℕ) : go x₀ = x₀"
    span = TT._at(text, "go")
    refs = [(*span, -1, "auxlocal")]
    with pytest.raises(EncodeRefusal):
        stat.encode(stat.symbolise(text, refs, ["x₀"]))
    sym = tok.symbolise(text, refs, ["x₀"])
    assert LOCAL + "a" in sym.keys and sym.offs[sym.keys.index(LOCAL + "a")] == span
    ids, _ = tok.encode(sym)
    assert tok.alphabet.id_of["xa"] in ids


def test_a_colon_less_suffices_gets_its_declaration_and_colon_and_an_insertion_is_ordered(tmp_path):
    tok = _dyn_artifact(tmp_path / "d")
    text = "(x₀ : ℕ) : x₀ = x₀"
    at = text.index("x₀", 9)                             # the anchor is the type: `suffices ⟨d⟩ : x₀ = x₀`
    sym = tok.symbolise(text, (), ["x₀"], inserts=[(at, "xthis"), (at, "s:")])
    j = sym.keys.index("xthis")
    assert sym.keys[j + 1] == "s:" and sym.offs[j] == sym.offs[j + 1] == (at, at)
    with pytest.raises(ValueError, match="local or a syntax"):
        tok.symbolise(text, (), ["x₀"], inserts=[(at, "P")])


def test_a_this_keyword_token_marked_as_a_local_is_the_hypothesis_under_dynamic_locals(tmp_path):
    """`this` lexes as Lean's keyword token in some positions (`simp_rw [this]`): under dynamic locals
    a span the caller marks as a local (V-3's sidecar) is the hypothesis; static locals keep the token."""
    tok = _dyn_artifact(tmp_path / "d")
    tt = TokenTable(TT.GLOBAL + ["this"])
    text = "(x₀ : ℕ) : this"
    at = text.index("this")
    stat = symbolise(text, (), ["x₀", (at, at + 4, "this")], matcher=tt.matcher())
    dyn = symbolise(text, (), ["x₀", (at, at + 4, "this")], matcher=tt.matcher(), local_cap=None, aux_as_local=True)
    assert stat.keys[-1] == "sthis" and dyn.keys[-1] == "xthis"
    assert symbolise(text, (), ["x₀"], matcher=tt.matcher(), aux_as_local=True).keys[-1] == "sthis"


def test_a_marked_this_is_a_local_even_where_a_tactic_record_starts_on_it():
    """`simp_rw [this]`: a rule record starts on the `this` identifier, which the static rule reads as
    a tactic head; under dynamic locals a `this` the caller marks (V-3) is the hypothesis."""
    tt = TokenTable(TT.GLOBAL)
    text = ":= by\n  exact this"
    at = text.index("this")
    tac = [(text.index("exact"), len(text), "Lean.Parser.Tactic.exact"), (at, at + 4, "rule")]
    locs = [(at, at + 4, "this")]
    stat = symbolise(text, (), locs, matcher=tt.matcher(), tactics=tac)
    dyn = symbolise(text, (), locs, matcher=tt.matcher(), tactics=tac, local_cap=None, aux_as_local=True)
    assert stat.keys[-1] == "sthis" and dyn.keys[-1] == "xthis"
