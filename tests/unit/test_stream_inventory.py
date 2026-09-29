"""The pure pieces of `tools/measure/stream_inventory.py`: suffix splitting, labels, layout, coverage.

The pass itself reads corpus_v5c on node1 and is not run here. What is pinned is every rule whose
error would move a reported count without raising: where a reference's suffix starts, which
position makes a name a label rather than a local, and how a coverage count breaks ties.
"""

from __future__ import annotations

import importlib.util
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/measure"))
_spec = importlib.util.spec_from_file_location("stream_inventory",
                                               ROOT / "tools/measure/stream_inventory.py")
si = importlib.util.module_from_spec(_spec)
sys.modules["stream_inventory"] = si
_spec.loader.exec_module(si)


def _lex(text: str, spec: list[tuple[str, str]]) -> list[tuple[str, str, int, int]]:
    """Lexemes with offsets, found left to right in `text` (a hand lexer for the tests)."""
    out, i = [], 0
    for kind, t in spec:
        s = text.index(t, i)
        out.append((kind, t, s, s + len(t)))
        i = s + len(t)
    return out


def test_pieces_after_a_reference_start_at_its_end():
    t = "exact mul_eq_zero.mp h"
    s = t.index("mul")
    e = s + len("mul_eq_zero.mp")
    assert si.pieces_after(t, s, e, s + len("mul_eq_zero")) == [("mp", s + 12)]
    # A reference covering the whole identifier leaves nothing, and a cut inside a piece is refused.
    assert si.pieces_after(t, s, e, e) == []
    assert si.pieces_after(t, s, e, s + 3) == []


def test_indent_widths_are_the_layout_symbols():
    t = "by\n  intro x\n    exact x"
    lex = _lex(t, [("tok", "by"), ("kw", "intro"), ("ident", "x"), ("kw", "exact"), ("ident", "x")])
    assert si.indent_widths(t, lex) == [2, 4]
    assert si.tt_units(lex, 2) == 7


def test_coverage_counts_most_frequent_first():
    c = Counter({"symm": 50, "le": 30, "mp": 15, "trans": 5})
    assert si.coverage(c, (0.5, 0.8, 0.95, 1.0)) == {"0.5": 1, "0.8": 2, "0.95": 3, "1": 4}
    assert si.coverage(Counter(), (0.9,)) == {"0.9": 0}


def test_suffixes_after_a_reference_a_local_and_a_term():
    t = "exact (mul_eq_zero.mp h).resolve_left h0.symm"
    lex = _lex(t, [("kw", "exact"), ("tok", "("), ("ident", "mul_eq_zero.mp"), ("ident", "h"),
                   ("tok", ")"), ("tok", "."), ("ident", "resolve_left"), ("ident", "h0.symm")])
    s = t.index("mul")
    refs = {s: ("mul_eq_zero", s + 11, 1), s + 12: ("Iff.mp", s + 14, 0)}
    ev = list(si.classify(t, lex, refs, deps=frozenset({"mul_eq_zero"})))
    assert ev[0] == ("ref", "mul_eq_zero", "base")
    assert ev[1] == ("suffix", "mp", "ref", "Iff.mp", False)
    assert ("local", "h") in ev and ("local", "h0") in ev
    assert ("suffix", "resolve_left", "term", None, False) in ev
    assert ("suffix", "symm", "local", None, False) in ev


def test_leading_dot_identifier_is_a_suffix_with_no_head():
    t = "exact .inl h"
    lex = _lex(t, [("kw", "exact"), ("tok", "."), ("ident", "inl"), ("ident", "h")])
    ev = list(si.classify(t, lex, {}))
    assert ev[0] == ("suffix", "inl", "lead", None, False)


def test_labels_by_position():
    t = "induction n with\n  | succ n ih => exact foo (motive := x) { toFun := f }\n  | zero => rfl"
    lex = _lex(t, [("kw", "induction"), ("ident", "n"), ("tok", "with"), ("tok", "|"),
                   ("ident", "succ"), ("ident", "n"), ("ident", "ih"), ("tok", "=>"),
                   ("kw", "exact"), ("ident", "foo"), ("tok", "("), ("ident", "motive"),
                   ("tok", ":="), ("ident", "x"), ("tok", ")"), ("tok", "{"), ("ident", "toFun"),
                   ("tok", ":="), ("ident", "f"), ("tok", "}"), ("tok", "|"), ("ident", "zero"),
                   ("tok", "=>"), ("kw", "rfl")])
    succ = t.index("succ")
    ev = list(si.classify(t, lex, {succ: ("Nat.succ", succ + 4, 0)}))
    labels = [(e[1], e[2]) for e in ev if e[0] == "label"]
    assert labels == [("succ", "alt_resolved"), ("motive", "named_arg"), ("toFun", "field"),
                      ("zero", "alt_unresolved")]
    # A resolved label carries its constant, so the pass can price making it a slot.
    assert ("label", "succ", "alt_resolved", "Nat.succ", False) in ev
    # The binders after a constructor stay locals.
    assert ("local", "ih") in ev


def test_rcases_alternatives_and_arithmetic_patterns_are_not_labels():
    t = "rcases h with h | h\n  exact h"
    lex = _lex(t, [("kw", "rcases"), ("ident", "h"), ("tok", "with"), ("ident", "h"), ("tok", "|"),
                   ("ident", "h"), ("kw", "exact"), ("ident", "h")])
    assert not [e for e in si.classify(t, lex, {}) if e[0] == "label"]
    t2 = "match n with\n  | n + 1 => rfl"
    lex2 = _lex(t2, [("tok", "match"), ("ident", "n"), ("tok", "with"), ("tok", "|"), ("ident", "n"),
                     ("tok", "+"), ("num", "1"), ("tok", "=>"), ("kw", "rfl")])
    assert not [e for e in si.classify(t2, lex2, {}) if e[0] == "label"]


def test_have_binders_are_not_field_labels():
    t = "have h := foo\n  exact h"
    lex = _lex(t, [("tok", "have"), ("ident", "h"), ("tok", ":="), ("ident", "foo"), ("kw", "exact"),
                   ("ident", "h")])
    assert not [e for e in si.classify(t, lex, {}) if e[0] == "label"]


def test_numeric_projection_and_root_prefix():
    t = "exact h.1 _root_.Foo.bar"
    lex = _lex(t, [("kw", "exact"), ("ident", "h"), ("tok", "."), ("num", "1"),
                   ("ident", "_root_.Foo.bar")])
    foo = t.index("Foo")
    ev = list(si.classify(t, lex, {foo: ("Foo.bar", foo + 7, 1)}, deps=frozenset({"Foo.bar"})))
    assert ("numproj", "1") in ev
    assert ("ref", "Foo.bar", "base") in ev
    # An `.ilean` reference may also start at `_root_` itself; either way the name is ONE reference.
    root = t.index("_root_")
    ev2 = list(si.classify(t, lex, {root: ("Foo.bar", root + 14, 1)}, deps=frozenset({"Foo.bar"})))
    assert ("ref", "Foo.bar", "base") in ev2
    assert ("local", "_root_") not in ev2 and not [e for e in ev2 if e[0] == "suffix"]


def test_self_and_ambient_references_are_told_apart():
    t = "exact foo inferInstance"
    lex = _lex(t, [("kw", "exact"), ("ident", "foo"), ("ident", "inferInstance")])
    a, b = t.index("foo"), t.index("infer")
    ev = list(si.classify(t, lex, {a: ("foo", a + 3, 1), b: ("inferInstance", b + 13, 1)}, own="foo"))
    assert ev == [("ref", "foo", "self"), ("ref", "inferInstance", "ambient")]
