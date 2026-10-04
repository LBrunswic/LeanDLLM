"""The view's source layer (plan D-1): reference kinds come from what Lean recorded, never from text.

Hand-built occurrences in the shapes the v5d pilot's records carry (`occ` records as the reader's
`proof_refs_of` returns them), and a hand-built database through `FixtureLayer`.
"""
from __future__ import annotations

from scmd.data.view.source import (DENOTING, NON_DENOTING, FixtureLayer, Ref, TextWithRefs, case_label_spans,
                                   check_refs, occurrence_kind, span_kind)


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
    # an identifier Lean records no reference for, resolved by Lean's resolver (GAP-M2-036): a term
    assert occurrence_kind(occ(prov="syntax"), "Polynomial.coeff_monomial", "coeff_monomial") == "term"


def test_a_case_alternatives_name_is_a_label_found_by_its_tactic_span():
    """The gold oracle's first pilot failure (2026-10-01): `| single_add … =>` decoded as
    `| _root_.Finsupp.single_add … =>`, and Lean answered "Invalid alternative name". `induction`
    records the constant `Finsupp.single_add` at the name for go-to-definition. Each alternative's
    `| … =>` is one `null`-kind tactic span (Lean's `evalAlt`), and a rewrite's rule list, also
    `null`, is not an alternative."""
    proof = ":= by\n  induction x₃ using Finsupp.induction with\n  | zero => simp\n  | single_add x₄ x₅ x₃ _ _ h₀ =>\n    rw [map_add, h₀]"
    a1, a2 = proof.index("| zero"), proof.index("| single_add")
    lhs = [(a1, proof.index("=>", a1) + 2, "null"), (a2, proof.index("=>", a2) + 2, "null")]
    rules = (proof.index("map_add"), proof.index("h₀]") + 2, "null")
    spans = case_label_spans(proof, [*lhs, rules, (0, len(proof), "Lean.Parser.Term.byTactic")])
    assert spans == [(a, b) for a, b, _ in lhs]
    s = proof.index("single_add")
    inside = any(a <= s and s + len("single_add") <= b for a, b in spans)
    assert occurrence_kind(occ(), "Finsupp.single_add", "single_add", case_label=inside) == "label"
    m = proof.index("map_add")
    assert not any(a <= m < b for a, b in spans)
    assert occurrence_kind(occ(), "map_add", "map_add", case_label=False) == "term"


def test_a_tactic_configuration_option_is_an_option_and_a_negated_term_is_not():
    """The oracle's second pilot failure: `simp +contextual` records `Lean.Meta.Simp.Config.contextual`
    at `contextual`, and `+_root_.Lean.Meta.Simp.Config.contextual` is no configuration item."""
    c = "Lean.Meta.Simp.Config.contextual"
    assert occurrence_kind(occ(), c, "contextual", before=" +", after=" [lt") == "option"
    assert occurrence_kind(occ(), c, "contextual", before=" -", after="\n  ") == "option"
    assert occurrence_kind(occ(), c, "contextual", before=" (", after=" := true)") == "option"
    # a projection written as a term after a minus sign, or with its namespace, is a term
    assert occurrence_kind(occ(), "Prod.fst", "Prod.fst", before=" -", after=" x") == "term"
    assert occurrence_kind(occ(), "Prod.fst", "fst", before="a-", after=" x") == "term"
    assert occurrence_kind(occ(), "Prod.fst", "fst", before=" (", after=" x)") == "term"


#: VIEW-19 (the v5d-mathlibonly review, 2026-10-03): `_is_config_option` read a simp erasure and a
#: negation as a tactic option whenever the occurrence's text was the constant's last component, and
#: wrote 433 real constants as text (280 erasures, 153 negations). In 22 emitted rows the constant
#: is one the kernel proof term uses, so BASE lost it. The review's examples, as
#: `(constant, text, two characters before, four after)`:
VIEW19 = [
    ("Finset.cons_eq_insert", "cons_eq_insert", "[-", ", ad"),        # simp [-cons_eq_insert, add_assoc]
    ("AddChar.neg_apply", "neg_apply", "[-", ", ne"),                 # simp [-neg_apply, neg_apply']
    ("MvPolynomial.monomial_mul", "monomial_mul", " -", ",\n  "),     # an erasure after a line break
    ("Polynomial.X", "X", "(-", ")"),                                 # x₂.comp (-X)
    ("Complex.I", "I", " -", " := "),                                 # (z : ℂ) ≠ -I := by
    ("ZSpan.floor", "floor", "⟨-", " x₃ "),                           # refine ⟨-floor x₃ x₄, ?_, …⟩
    ("Inner.inner", "inner", "(-", " ℝ v"),                           # 𝐞 (-inner ℝ v x)
    ("WeierstrassCurve.Jacobian.Y_sub_Y_add_Y_sub_negY", "Y_sub_Y_add_Y_sub_negY", " -", " h₁ "),
]

#: Genuine configuration items, one per `*Config` structure the review counted among the 890 real
#: options (Simp.Config 712, ApplyConfig 48, DecideConfig 42, DSimp.Config 30, Push.Config 29,
#: Grind.Config 20, LinarithConfig 3, Rewrite.Config 3, DepRewrite.Config 2, BacktrackConfig 1).
CONFIG_OPTIONS = [
    ("Lean.Meta.Simp.Config.contextual", "contextual", " +", " [lt"),
    ("Lean.Meta.Simp.Config.zeta", "zeta", " -", " [h₀"),
    ("Lean.Meta.ApplyConfig.allowSynthFailures", "allowSynthFailures", " +", " h₀\n"),
    ("Lean.Parser.Tactic.DecideConfig.kernel", "kernel", " +", "\n  "),
    ("Lean.Meta.DSimp.Config.zeta", "zeta", " -", " only"),
    ("Mathlib.Tactic.Push.Config.distrib", "distrib", " +", " at "),
    ("Lean.Grind.Config.ring", "ring", " -", "\n  "),
    ("Mathlib.Tactic.Linarith.LinarithConfig.splitNe", "splitNe", " (", " := t"),
    ("Lean.Meta.Rewrite.Config.occs", "occs", " (", " := ."),
    ("Mathlib.Tactic.DepRewrite.Config.motive", "motive", " +", " [h₀"),
    ("Lean.Meta.Tactic.Backtrack.BacktrackConfig.maxDepth", "maxDepth", " (", " := 6"),
]


def test_a_simp_erasure_and_a_negation_denote_their_constant_and_only_a_config_field_is_an_option():
    """An option is a field of the tactic's configuration structure, a `*Config` one, and nothing
    else: the shape `-name` alone is also a simp erasure and a negation, which denote."""
    for name, text, before, after in VIEW19:
        assert occurrence_kind(occ(), name, text, before=before, after=after) == "term", name
    # the negative control: every real configuration item stays an option
    for name, text, before, after in CONFIG_OPTIONS:
        assert occurrence_kind(occ(), name, text, before=before, after=after) == "option", name
    # a name in a `*Config` namespace written anywhere else is still a term
    assert occurrence_kind(occ(), "Lean.Meta.Simp.Config.zeta", "zeta", before="a ", after=" b") == "term"


def test_an_erased_or_negated_constant_is_a_denoting_reference_in_the_rows_depth1():
    """VIEW-19's sufficiency break, through the layer: `Q.comp (-X)` and `simp [-foo]` left
    `Polynomial.X` and the erased lemma out of the row's depth-1 set, so out of BASE. The configuration
    option of the same proof stays non-denoting."""
    from types import SimpleNamespace

    from scmd.data.view.source import DbRow, ScmdbTextLayer
    proof = ":= by\n  simp +contextual [-neg_apply, h₀]\n  exact x₁.comp (-X)"
    layer = ScmdbTextLayer.__new__(ScmdbTextLayer)
    layer._names = {1: "Lean.Meta.Simp.Config.contextual", 2: "AddChar.neg_apply", 3: "Polynomial.X"}
    layer.db = SimpleNamespace()
    recs = []
    for c, t in ((1, "contextual"), (2, "neg_apply"), (3, "X")):
        s = proof.rindex(t)
        recs.append({"t": "occ", "const": c, "s": s, "e": s + len(t), "prov": "term", "kind": "ident",
                     "original": True, "binder": False, "macro": ""})
    got, _ = layer._proof({"proof": proof}, recs)
    assert {r.const_id: r.kind for r in got.refs} == {1: "option", 2: "term", 3: "term"}
    row = DbRow(row=0, const_id=9, module="M", status="ok", statement=None, proof=got, premises=(),
                references=())
    assert row.depth1() == {2, 3}


def test_what_names_no_constant_is_not_a_reference():
    assert occurrence_kind({"fvar": "_uniq.5", "prov": "fvar", "kind": "ident", "original": True,
                            "binder": False}, None, "x₀") is None
    assert occurrence_kind(occ(binder=True), "foo", "foo") is None                  # a definition site
    assert occurrence_kind(occ(prov="docelab"), "foo", "foo") is None               # inside a docstring


def test_an_option_no_constant_declares_is_not_a_reference():
    """scmd-bench records an option's name with `const: null` when the database holds no constant
    that declares it. v5d-mathlibonly has 10,922: Mathlib's `set_option
    backward.isDefEq.respectTransparency false in` inside proofs. The view's first build over full
    Mathlib crashed on one (2026-10-03); a constant the same proof does name is still a reference."""
    from types import SimpleNamespace
    from scmd.data.view.source import ScmdbTextLayer
    proof = ":= by\n  set_option backward.isDefEq.respectTransparency false in\n  exact Nat.le_refl _"
    a = proof.index("backward")
    b = a + len("backward.isDefEq.respectTransparency")
    c = proof.index("Nat.le_refl")
    layer = ScmdbTextLayer.__new__(ScmdbTextLayer)
    layer._names = {3: "Nat.le_refl"}
    layer.db = SimpleNamespace()
    recs = [{"t": "occ", "const": None, "name": [["s", "backward"], ["s", "isDefEq"], ["s", "respectTransparency"]],
             "s": a, "e": b, "prov": "option", "kind": "ident", "original": True, "binder": False, "macro": ""},
            {"t": "occ", "const": 3, "s": c, "e": c + len("Nat.le_refl"), "prov": "term", "kind": "ident",
             "original": True, "binder": False, "macro": ""}]
    got, _ = layer._proof({"proof": proof}, recs)
    assert [(r.start, r.end, r.const_id, r.kind) for r in got.refs] == [(c, c + len("Nat.le_refl"), 3, "term")]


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


def test_a_constant_spelled_by_a_written_out_notation_is_counted_and_nothing_else_is():
    """`local notation "q" => Fintype.card K`, written out as `(Fintype.card x₀)`: Lean records
    `Fintype.card` through the module's private macro, as an identifier node spanning the whole
    expansion (the compliance subset's `FiniteField.roots_X_pow_card_sub_X`)."""
    from types import SimpleNamespace
    from scmd.data.view.source import ScmdbTextLayer
    proof = ":= by\n  have : (X ^ (Fintype.card x₀) - X) ≠ 0 := q_ne"
    a = proof.index("(Fintype")
    b = proof.index(")", a) + 1
    region_use = (100, 101)                                # `q` in the source region (absolute)

    class Al:
        holes = [(region_use[0] - 90, region_use[1] - 90), (3, 5)]
        def pos(self, x):
            return {10: a, 11: b}.get(x, x)

    layer = ScmdbTextLayer.__new__(ScmdbTextLayer)
    layer.db = SimpleNamespace(proof_alignment=lambda t: (Al(), 90, 200, {"notation": {7: [region_use]}}, {"cmd": 7}))
    occ = lambda **kw: {"t": "occ", "const": 1, "s": a, "e": b, "original": False, "kind": "ident",
                        "macro": "_private.M.0.termQ", **kw}
    recs = [occ(), occ(kind="Lean.Parser.Term.app"), occ(original=True), occ(macro="Polynomial.«term_[X]»"),
            occ(s=0, e=2), {"t": "tactic", "s": 0, "e": 3, "kind": "x"}]
    assert layer._written_out({}, recs) == 1
    # the row check's own reference to `Fintype.card` inside the expansion gives it a span of its own,
    # and a reference to another constant there does not
    name = (a + 1, a + 1 + len("Fintype.card"))
    row_ref = {"t": "occ", "const": 1, "s": name[0], "e": name[1], "original": True, "kind": "ident",
               "prov": "term", "macro": "", "row": True}
    assert layer._written_out({}, recs + [row_ref]) == 0
    assert layer._written_out({}, recs + [{**row_ref, "const": 2}]) == 1
