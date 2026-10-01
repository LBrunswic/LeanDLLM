"""The view's source layer (plan D-1): reference kinds come from what Lean recorded, never from text.

Hand-built occurrences in the shapes the v5d pilot's records carry (`occ` records as the reader's
`proof_refs_of` returns them), and a hand-built database through `FixtureLayer`.
"""
from __future__ import annotations

from scmd.data.view.source import (DENOTING, NON_DENOTING, FixtureLayer, Ref, TextWithRefs, check_refs,
                                   occurrence_kind, span_kind)


def occ(**kw):
    base = {"const": 7, "prov": "term", "kind": "ident", "original": True, "binder": False}
    return {**base, **kw}


def test_an_identifier_naming_its_constant_is_a_term_reference():
    assert occurrence_kind(occ(), "Nat.add_zero", "Nat.add_zero") == "term"
    assert occurrence_kind(occ(), "Nat.add_zero", "add_zero") == "term"           # an `open` shortens it
    assert occurrence_kind(occ(), "Nat.add_zero", "@Nat.add_zero") == "term"
    assert occurrence_kind(occ(), "Real.log", "Real.log.{u}") == "term"


def test_an_identifier_that_is_not_its_constants_name_came_through_an_alias():
    assert occurrence_kind(occ(), "Nat.add_zero", "plus_zero") == "alias"


def test_the_shapes_the_records_distinguish():
    assert occurrence_kind(occ(kind="Lean.Parser.Term.identProj"), "Eq.trans", "trans") == "field_notation"
    assert occurrence_kind(occ(kind="Lean.Parser.Term.dotIdent"), "Nat.succ", ".succ") == "leading_dot"
    assert occurrence_kind(occ(kind="termℂ"), "Complex", "ℂ") == "notation"
    assert occurrence_kind(occ(original=False), "Finset.sum", "∑ i, f i") == "notation"
    assert occurrence_kind(occ(prov="field"), "Foo.carrier", "carrier") == "label"
    assert occurrence_kind(occ(prov="option"), "maxHeartbeats", "maxHeartbeats") == "option"
    assert occurrence_kind(occ(prov="auxlocal"), "foo.go", "go") == "auxlocal"


def test_what_names_no_constant_is_not_a_reference():
    assert occurrence_kind({"fvar": "_uniq.5", "prov": "fvar", "kind": "ident", "original": True,
                            "binder": False}, None, "x₀") is None
    assert occurrence_kind(occ(binder=True), "foo", "foo") is None                  # a definition site
    assert occurrence_kind(occ(prov="docelab"), "foo", "foo") is None               # inside a docstring


def test_every_kind_is_classified_exactly_once():
    assert not DENOTING & NON_DENOTING
    assert {span_kind(k) for k in ("head", "head_abbrev")} == {"term"}
    assert span_kind("notation") == "notation" and span_kind("bvar") is None and span_kind("node") is None


def test_span_well_formedness_is_checked_on_denoting_spans():
    t = TextWithRefs("Nat.add_zero x₀", (Ref(0, 12, 3, "term"),))
    assert check_refs(t, known=[3]) == []
    assert check_refs(t, known=[4]) == ["unknown constant 3"]
    bad = TextWithRefs("f x", (Ref(0, 1, 1, "term"), Ref(0, 3, 2, "term"), Ref(2, 9, 3, "term")))
    msgs = check_refs(bad)
    assert any("outside" in m for m in msgs) and any("overlap" in m for m in msgs)
    # a notation span may hold denoting ones: `∑ i, f i` around `f`
    nested = TextWithRefs("∑ i, f i", (Ref(0, 8, 9, "notation"), Ref(5, 6, 3, "term")))
    assert check_refs(nested) == []


FIX = {
    "database_id": "d" * 64,
    "constants": {
        "1": {"name": "Mini.double_eq", "role": "premise", "sig": {"text": "(x₀ : ℕ) : double x₀ = 2 * x₀",
                                                                  "refs": [[11, 17, 2, "term"]]}},
        "2": {"name": "Mini.double", "role": "definition"},
        "5": {"name": "Mini.A.uses_premise", "role": "premise"},
    },
    "rows": [{"row": 0, "const_id": 5, "module": "Mini.Targets.A", "status": "ok",
              "statement": {"text": "(x₀ : ℕ) : double (x₀ + 1) = 2 * x₀ + 2", "refs": [[11, 17, 2, "term"]]},
              "proof": {"text": ":= by\n  rw [double_eq]; omega", "refs": [[12, 21, 1, "term"]]},
              "premises": [1], "references": [[1, "premise", 2], [2, "definition", 1]]},
             {"row": 1, "const_id": 6, "module": "Mini.Targets.A", "status": "not_written"}],
}


def test_a_fixture_database_yields_rows_with_their_depth1_constants():
    layer = FixtureLayer(FIX)
    rows = list(layer.rows())
    assert [r.status for r in rows] == ["ok", "not_written"]
    r = rows[0]
    assert r.proof.text[12:21] == "double_eq" and r.statement.text[11:17] == "double"
    assert r.depth1() == {1, 2}                         # what the TEXT denotes, statement and proof
    assert rows[1].proof is None and rows[1].depth1() == frozenset()
    assert layer.signature(1).text.startswith("(x₀ : ℕ)") and layer.signature(2) is None
    assert layer.constant(2).role == "definition"


def test_a_recursive_proof_does_not_put_its_own_theorem_in_depth1():
    doc = {**FIX, "rows": [dict(FIX["rows"][0], proof={"text": ":= uses_premise", "refs": [[3, 15, 5, "term"]]})]}
    assert next(FixtureLayer(doc).rows()).depth1() == {2}
