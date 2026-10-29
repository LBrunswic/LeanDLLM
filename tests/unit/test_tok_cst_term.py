"""cst2k's term family (its O1, `scmd.tok.cst.term`): a kernel-term S-expression symbolises, encodes,
comes back symbol for symbol, and spells no constant; every refusal is named.

The streams are written as the view's `term.SExpr.render` writes them (`scmd.data.view.term`), with a
`Hole(c)` wherever a constant stands. The artifact is synthetic, built here from a census of these
streams plus one print, so the term classes sit beside the print family's rows as in the real base.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.data.view.term import Hole
from scmd.tok.artifacts import CARD_FILE, TOKENIZER_FILE
from scmd.tok.cst.encode import HOLE_ID, EncodeRefusal, merge_view
from scmd.tok.cst.fit import BaseRule, Census, base_symbols
from scmd.tok.cst.symbols import LOCAL, SymbolRefusal
from scmd.tok.cst.term import (ADJACENT_NUMERALS, LITERAL_UNSUPPORTED, MARKERS, TERM,
                               TERM_SYMBOL_UNSUPPORTED, annotation_keys, census_parts, keys_to_term,
                               symbolise_term)
from scmd.tok.cst.tokenizer import SYMBOLS_FILE, TOKENS_FILE, Cst2k, tokenizer_id_of

GLOBAL = ["(", ")", ":", "→", "_", "Type"]

# `∀ {α : Sort u₀} (x₀ : α), @Eq α x₀ x₀` with a shared subterm, a universe and a projection
T1 = ["(", "%pi", "%i", "x₀", "(", "%sort", "%lp", "u₀", ")", "(", "%pi", "%d", "x₁", "%v", "x₀",
      "%colon", "(", "(", "%univ", Hole(5), "%lp", "u₀", ")", "%v", "x₀",
      "%=", "12", "(", Hole(7), "%v", "x₁", ")", "%^=", "12", ")", ")", ")"]
T2 = ["%colon", "(", "%pi", "%c", "_", "(", Hole(3), "%v", "x₀", ")", "(", "%proj", Hole(9), "0",
      "(", "%v", "h₀", "%^", "1", ")", ")", ")", "%nat", "1024"]
NOINDEX = '[[[["s","noindex"]],"bool",true]]'
# an equation lemma's pattern: an `_inaccessible` annotation, and a `noindex` one
T3 = ["%colon", "(", "%mdata", '[[[["s","_inaccessible"]],"bool",true]]', "(", Hole(4), "%v", "x₀", ")", ")",
      "(", "%mdata", NOINDEX, Hole(2), ")"]
STREAMS = [T1, T2, T3]


def _artifact(d: Path, *, merges=None) -> Cst2k:
    from scmd.tok.cst.lex import TokenTable
    from scmd.tok.cst.symbols import symbolise
    cen = Census()
    for t in STREAMS:
        p = census_parts(symbolise_term(t))
        cen.add(p["S"], p["W"], p["X"], p["num"], p["T"])
    s = symbolise("(x₀ : Type) → x₀", [], ["x₀"], matcher=TokenTable(GLOBAL).matcher())
    cen.add([k[1:] for k in s.keys if k[0] == "s"], {}, [k[1:] for k in s.keys if k[0] == LOCAL], [])
    keys, cls_of = base_symbols(cen, BaseRule(word_floor=1))
    d.mkdir(parents=True, exist_ok=True)
    (d / TOKENS_FILE).write_text(json.dumps({"global": GLOBAL, "scoped": {}, "lean_githash": "test"}))
    (d / SYMBOLS_FILE).write_text(json.dumps({"n_special": 8, "keys": keys,
                                              "classes": [cls_of[k] for k in keys]}, ensure_ascii=False))
    card = {"key": "cst2k", "stage": "base", "V": None}
    if merges is not None:
        (d / TOKENIZER_FILE).write_text(json.dumps({"model": {"merges": [list(m) for m in merges]}},
                                                   ensure_ascii=False))
        card["stage"], card["V"] = "fitted", len(keys) + len(merges)
    files = {n: (d / n).read_bytes() for n in (SYMBOLS_FILE, TOKENS_FILE, TOKENIZER_FILE) if (d / n).is_file()}
    card["tokenizer_id"] = tokenizer_id_of(card, files)
    (d / CARD_FILE).write_text(json.dumps(card))
    return Cst2k.load(d) if merges is not None else Cst2k.base(d)


@pytest.fixture()
def tok(tmp_path) -> Cst2k:
    return _artifact(tmp_path / "cst2k")


def _holes(stream) -> list[Hole]:
    return [x for x in stream if isinstance(x, Hole)]


@pytest.mark.parametrize("stream", STREAMS)
def test_a_term_stream_encodes_and_decodes_symbol_for_symbol(tok, stream):
    sym = tok.symbolise_term(stream)
    ids, holes = tok.encode(sym)
    assert [c for _p, c in holes] == [h.const_id for h in _holes(stream)]
    assert [ids[p] for p, _c in holes] == [HOLE_ID] * len(holes)
    assert all(0 <= i < tok.V or i == HOLE_ID for i in ids)
    assert tok.decode_term(ids, _holes(stream)) == stream
    names = [f"C{h.const_id}" for h in _holes(stream)]
    it = iter(names)
    assert tok.term_text(ids, names) == " ".join(next(it) if isinstance(x, Hole) else x for x in stream)


def test_a_numeral_is_spelled_digit_by_digit_and_read_back_whole(tok):
    sym = tok.symbolise_term(T2)
    assert [k for k in sym.keys if k[0] == "n"][-4:] == ["n1", "n0", "n2", "n4"]
    assert "1024" in keys_to_term(sym.keys)


def test_term_symbols_take_the_print_familys_rows_where_they_exist(tok):
    sym = tok.symbolise_term(T1)
    assert "s(" in sym.keys and "s)" in sym.keys          # brackets: Lean's tokens
    assert "xx₀" in sym.keys and "xx₁" in sym.keys        # binders: Article 4's local rows
    assert "su₀" in sym.keys                              # universes: the universe word class
    assert sym.word_class[sym.keys.index("su₀")] == "universe"
    assert {k for k in sym.keys if k[0] == TERM} >= {"t%pi", "t%colon", "t%univ"}


def test_the_companion_markers_are_rows_by_construction(tok):
    for m in MARKERS:
        ids, holes = tok.encode(tok.symbolise_term([m]))
        assert len(ids) == 1 and not holes and tok.alphabet.keys[ids[0]] == TERM + m


def test_a_term_stream_spells_no_constant(tok):
    """Its symbols are keywords, brackets, `_`, canonical names and digits; a name is only a hole."""
    for stream in STREAMS:
        sym = tok.symbolise_term(stream)
        for k in sym.keys:
            assert k == "P" or k[0] in (TERM, "n", "x") or k in ("s(", "s)", "s_") or \
                (k[0] == "s" and sym.word_class.get(sym.keys.index(k)) in ("universe", "annotation")), k


def test_an_annotation_payload_is_one_word_of_its_class_and_any_other_payload_refuses():
    sym = symbolise_term(T3)
    i = sym.keys.index("s" + NOINDEX)
    assert sym.word_class[i] == "annotation"
    assert annotation_keys(NOINDEX) == ("noindex",)
    for bad in ('[[[["s","_patWithRef"]],"syntax",["ident","Prod",[["s","Prod"]],[]]]]',
                '[[[["s","a"],["s","b"]],"bool",true]]', '[[[["s","k"]],"nat",3]]', "[]", "not json"):
        assert annotation_keys(bad) is None
        with pytest.raises(SymbolRefusal) as e:
            symbolise_term(["(", "%mdata", bad, Hole(1), ")"])
        assert e.value.reason == LITERAL_UNSUPPORTED


@pytest.mark.parametrize("bad, reason", [
    (["(", "%mdata", "[[[[\"s\",\"_patWithRef\"]],\"syntax\",[\"ident\",\"Prod\",[[\"s\",\"Prod\"]],[]]]]]",
      Hole(1), ")"], LITERAL_UNSUPPORTED),
    (["%str", "\"Nat.add\""], LITERAL_UNSUPPORTED),
    (["(", "%lam", "%d", "x₆₄", Hole(1), ")"], "local_overflow"),
    (["(", "Nat.add", ")"], TERM_SYMBOL_UNSUPPORTED),          # a constant by name, not a hole
    (["%n", "%v"], TERM_SYMBOL_UNSUPPORTED),
    (["%nat", "1", "2"], ADJACENT_NUMERALS),
])
def test_what_a_term_stream_cannot_carry_is_refused_by_name(bad, reason):
    with pytest.raises(SymbolRefusal) as e:
        symbolise_term(bad)
    assert e.value.reason == reason


def test_a_keyword_outside_the_base_is_refused_never_unk(tok):
    sym = tok.symbolise_term(["%colon", "(", "%let", "x₀", Hole(1), Hole(2), Hole(3), "%nd0", ")"])
    with pytest.raises(EncodeRefusal) as e:
        tok.encode(sym)
    assert e.value.reason == "unseen_symbol" and e.value.key == "t%let"


def test_the_term_family_round_trips_through_merges(tmp_path):
    """A merged token may hold term keywords and holes (a template); the stream still decodes back."""
    base = _artifact(tmp_path / "base")
    views = [merge_view(base.symbolise_term(t), base.alphabet)[0] for t in STREAMS]
    ch = {k: base.alphabet.char[base.alphabet.id_of[k]] for k in ("s(", "t%pi", "t%v", "t%lp", "su₀")}
    merges = [(ch["s("], ch["t%pi"]), (ch["t%v"], "P"), (ch["t%lp"], ch["su₀"])]
    tok = _artifact(tmp_path / "fitted", merges=merges)
    for t, v in zip(STREAMS, views):
        sym = tok.symbolise_term(t)
        ids, holes = tok.encode(sym)
        assert tok.decode_term(ids, _holes(t)) == t
        assert len(ids) < len(sym.keys) or t is T3          # T3 holds none of the three merges
        assert tok.merge_view(sym) == v


def test_id_offsets_give_each_merged_token_its_text_and_each_template_its_names(tmp_path):
    """`Cst2k.id_offsets`: one `[start, end)` per id of `encode(sym)`, non-decreasing, a template's
    names inside its range, so `build2.token_ranges` maps a tactic span onto merged ids."""
    from scmd.data.view.build2 import token_ranges
    from scmd.tok.cst.lex import TokenTable
    from scmd.tok.cst.symbols import symbolise
    base = _artifact(tmp_path / "base")
    text = "(x₀ : Type) → x₀"
    s0 = symbolise(text, [], ["x₀"], matcher=TokenTable(GLOBAL).matcher())
    ch = base.alphabet.char
    i = base.alphabet.id_of
    merges = [(ch[i["s("]], "P"), (ch[i["s("]] + "P", ch[i["_"]])]
    tok = _artifact(tmp_path / "fitted", merges=merges)
    sym = tok.symbolise(text, [], ["x₀"])
    ids, _h = tok.encode(sym)
    offs = tok.id_offsets(sym)
    assert len(offs) == len(ids) < len(s0.keys)
    assert all(a <= b for a, b in offs)
    assert [a for a, _ in offs] == sorted(a for a, _ in offs) and [b for _, b in offs] == sorted(b for _, b in offs)
    assert offs[0] == (0, 4) and offs[1] == (3, 4)          # `(x₀␣` holds `x₀`: its filler is inside it
    assert token_ranges(offs, [(0, 4)]) == [(0, 2)]          # a span over `(x₀␣` takes the template and its name
    assert tok.id_offsets(s0) and len(base.id_offsets(s0)) == len(s0.keys)


# ── per-scope binder numbering (ruling A, 2026-10-05) ─────────────────────────────────────────────

def _x(i: int) -> str:
    return "x" + str(i).translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"))


def _alpha(stream) -> bytes:
    from scmd.data.view.term import SExpr, Store
    st = Store(None)
    r = SExpr().parse(stream, st, name_of_hole=lambda c: f"C{c}")
    return st.alpha(r)


def _chain(names, body):
    """`(%lam %d n₁ C0 (%lam %d n₂ C0 … body))`."""
    out = []
    for nm in names:
        out += ["(", "%lam", "%d", nm, Hole(0)]
    return out + body + [")"] * len(names)


def test_fold_renames_only_over_cap_binders_and_keeps_the_kernel_term():
    from scmd.tok.cst.term import fold_binders
    a = _chain([_x(i) for i in range(2, 40)], ["%v", _x(39)])
    b = _chain([_x(i) for i in range(40, 80)], ["(", Hole(1), "%v", _x(79), "%v", _x(41), ")"])
    t = ["(", "%pi", "%i", _x(0), Hole(2), "(", "%pi", "%d", _x(1), Hole(3), "%colon",
         "(", Hole(4)] + a + b + [")", ")", ")"]
    with pytest.raises(SymbolRefusal):
        symbolise_term(t)
    f = fold_binders(t)
    assert _alpha(f) == _alpha(t)
    assert all(not (isinstance(s, str) and s[:1] in "xh" and s[1:] and local_index_ok(s) >= 64) for s in f)
    assert f[:10] == t[:10]                                    # the header binders keep their names
    symbolise_term(f)                                          # under the cap: encodes
    assert fold_binders(T1) == T1 and fold_binders(T2) == T2   # nothing over the cap: unchanged


def local_index_ok(s: str) -> int:
    from scmd.tok.cst.symbols import local_index
    try:
        return local_index(s)
    except ValueError:
        return -1


def test_fold_recomputes_shadowing_when_a_renamed_binder_meets_a_kept_one():
    """`x₇₀` becomes `x₁` (the smallest index free in its scope), and an inner binder that kept the
    name `x₁` then shadows it: a reference to the outer one must read `%v x₁ %^ 1`."""
    from scmd.tok.cst.term import fold_binders
    t = ["(", "%pi", "%d", _x(0), Hole(0),
         "(", "%lam", "%d", _x(70), Hole(0), "(", "%lam", "%d", _x(1), Hole(0),
         "(", Hole(5), "%v", _x(70), "%v", _x(1), "%v", _x(0), ")", ")", ")", ")"]
    f = fold_binders(t)
    assert "%^" in f and _x(70) not in f
    assert _alpha(f) == _alpha(t)
