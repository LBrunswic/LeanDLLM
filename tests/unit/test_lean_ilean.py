"""`scmd.lean.ilean` — the elaborator's per-occurrence resolution, and the unit conversions that make
it land on the right characters. The non-BMP case is the one that matters: this corpus writes `𝔛`,
`𝓞`, `𝔸`, each two UTF-16 code units and one codepoint, so a column read in the wrong unit lands
one character late for every such letter before it on the line."""
from __future__ import annotations

import hashlib
import json

from scmd.lean import ilean


def test_a_non_bmp_letter_is_two_utf16_units_and_one_codepoint():
    line = "  have h : 𝔛 = 𝔛 := foo"
    col16 = ilean.cp_to_utf16(line, line.index("foo"))
    assert col16 == line.index("foo") + 2            # two 𝔛 before it, one extra unit each
    assert ilean.utf16_to_cp(line, col16) == line.index("foo")


def test_privates_are_demangled_to_the_user_name():
    assert ilean.demangle("_private.Mathlib.X.Y.0.Foo.bar") == "Foo.bar"
    assert ilean.demangle("Foo.bar") == "Foo.bar"


def test_written_matches_accepts_suffixes_and_root_and_refuses_notation():
    assert ilean.written_matches("coe_inj", "Subtype.coe_inj")
    assert ilean.written_matches("@_root_.P.solution", "P.solution")
    assert not ilean.written_matches("ℕ", "Nat")
    assert not ilean.written_matches("1", "Prod.fst")


def _ilean(tmp_path, usages, decls=None):
    key = lambda c: json.dumps({"c": {"m": "M", "n": c}}, separators=(",", ":"))
    refs = {}
    for (l0, c0, l1, c1), c in usages:
        refs.setdefault(key(c), {"definition": None, "usages": []})["usages"].append([l0, c0, l1, c1])
    p = tmp_path / "M.ilean"
    p.write_text(json.dumps({"version": 5, "module": "M", "directImports": [],
                             "decls": decls or {}, "references": refs}))
    return p


def test_module_decl_refs_rebases_to_the_proof_and_drops_notation(tmp_path):
    text = "theorem t : 𝔛 = 𝔛 := by\n  exact Subtype.coe_inj.symm ℕ\n"
    proof = "by\n  exact Subtype.coe_inj.symm ℕ"
    char_end = text.index(proof) + len(proof)
    l1 = text.split("\n")[1]
    c = l1.index("Subtype")
    usages = [((1, c, 1, c + 15), "Subtype.coe_inj"), ((1, c + 16, 1, c + 20), "Iff.symm"),
              ((1, l1.index("ℕ"), 1, l1.index("ℕ") + 1), "Nat"),
              ((0, 12, 0, 14), "Other.outside")]            # in the statement: not the proof
    _decls, us = ilean.read_ilean(_ilean(tmp_path, usages))
    rec = {"module": "M", "decls": [{"full_name": "t", "module": "M", "proof_source": proof,
                                     "char_end": char_end}],
           "source_sha256": hashlib.sha256(text.encode()).hexdigest()}
    out, st = ilean.module_decl_refs(rec, text, us)
    refs = out[0].refs
    assert [(proof[s:e], k) for s, e, k in refs] == [("Subtype.coe_inj", "Subtype.coe_inj"),
                                                     ("symm", "Iff.symm")]
    assert st["text_mismatch"] == 1 and st["proof_mislocated"] == 0


def test_a_statement_line_with_non_bmp_letters_does_not_shift_the_proof(tmp_path):
    text = "theorem t (x : 𝔸) : x = x := by\n  exact foo 𝔛 bar\n"
    proof = "by\n  exact foo 𝔛 bar"
    line = text.split("\n")[1]
    c16 = ilean.cp_to_utf16(line, line.index("bar"))
    _d, us = ilean.read_ilean(_ilean(tmp_path, [((1, c16, 1, c16 + 3), "Q.bar")]))
    rec = {"module": "M", "decls": [{"full_name": "t", "proof_source": proof,
                                     "char_end": text.index(proof) + len(proof)}]}
    out, _ = ilean.module_decl_refs(rec, text, us)
    s, e, k = out[0].refs[0]
    assert proof[s:e] == "bar" and k == "Q.bar"


def test_statement_references_come_back_in_statement_coordinates(tmp_path):
    stmt = "@[simp]\ntheorem t (x : 𝔸) : Foo.bar x = x"
    proof = "by simp"
    text = stmt + " := " + proof + "\n"
    c16 = ilean.cp_to_utf16(text, text.index("Foo.bar"))
    _d, us = ilean.read_ilean(_ilean(tmp_path, [((0, 0, 0, 0), "Nope"),
                                                ((1, c16 - len("@[simp]\n"), 1,
                                                  c16 - len("@[simp]\n") + 7), "Foo.bar")]))
    rec = {"module": "M", "decls": [{"full_name": "t", "proof_source": proof, "stmt_source": stmt,
                                     "char_end": text.index(proof) + len(proof)}]}
    out, st = ilean.module_decl_refs(rec, text, us)
    (s, e, k), = out[0].stmt_refs
    assert stmt[s:e] == "Foo.bar" and k == "Foo.bar" and st["stmt_located"] == 1
