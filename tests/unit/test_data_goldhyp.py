"""GAP-M2-008's harness: the string transforms and the classifier, asserted without Lean.

The measurement's verdicts come from a live REPL; what CAN be checked here is everything between
the fixture row and the string the REPL is handed — because a harness defect at that layer would be
charged to the substrate, and attribution is the whole point of the taxonomy. The classifier is
pinned against the probe fixture's RECORDED error strings rather than against hand-written
imitations: `K-hypothesis-universes-are-rigid` is the exact message shape the gated class exists to
count, and a probe reply is the one string Lean is known to have produced.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.data.goldhyp import (
    BINDER_PREFIX,
    CLASS_DEF_PREMISE,
    CLASS_HARNESS,
    CLASS_INSTANCE,
    CLASS_OTHER,
    CLASS_RW_MOTIVE,
    CLASS_UNIVERSE,
    CONTROL_ARM,
    MAIN_ARM,
    SHARED_ARM,
    SKIP_CONTROL_INELIGIBLE,
    SKIP_NO_KEYWORD,
    SKIP_NO_RENDERING,
    SKIP_ZERO_DEP,
    GoldHypStats,
    build_case,
    classify_errors,
    control_eligible,
    goldhyp_measurements,
    insert_binders,
    observe_record,
    observe_result,
    stratified_sample,
    summarise,
)
from scmd.lean.hypo import HypRendering

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


# ── the classifier, pinned to recorded strings ───────────────────────────────────────────────────

def test_the_gated_class_matches_the_probes_own_recorded_error():
    """The universe-rigidity message as Lean actually printed it, read from the probe fixture."""
    replies = json.loads((FIXTURES / "lean_probes" / "replies.json").read_text(encoding="utf-8"))
    obs = replies["observations"]["K-hypothesis-universes-are-rigid"]
    msgs = [m["data"] for m in obs["messages"] if m.get("severity") == "error"]
    assert msgs, "the probe fixture no longer records an error for the rigidity probe"
    assert classify_errors(msgs) == CLASS_UNIVERSE


def test_explicit_universe_messages_are_the_gated_class():
    assert classify_errors(["stuck at solving universe constraint u_1 =?= max u_2 u_3"]) \
        == CLASS_UNIVERSE
    assert classify_errors(["universe level metavariable in declaration"]) == CLASS_UNIVERSE


def test_a_parse_error_is_the_harness_and_beats_every_other_marker():
    """A parse error means Lean never elaborated anything, so nothing else in the message set is
    evidence — S7's lesson that a parse error poisons the whole declaration."""
    assert classify_errors(["unexpected token 'from'; expected '_' or identifier"]) == CLASS_HARNESS
    assert classify_errors(["unexpected token ':='; expected term",
                            "stuck at solving universe constraint"]) == CLASS_HARNESS
    assert classify_errors(["invalid binder name `Foo.bar`, it must be atomic"]) == CLASS_HARNESS


def test_rw_pattern_failure_is_not_the_instance_class():
    """`did not find instance of the pattern` contains the substring "instance" and is a rewrite
    failure; a classifier keyed on the bare substring would misfile the whole rw class."""
    assert classify_errors(["tactic 'rewrite' failed, did not find instance of the pattern "
                            "in the target expression"]) == CLASS_RW_MOTIVE
    assert classify_errors(["failed to synthesize Fintype α"]) == CLASS_INSTANCE
    assert classify_errors(["motive is not type correct"]) == CLASS_RW_MOTIVE


def test_over_inclusion_goes_toward_the_gated_class_and_nowhere_else():
    """`of sort` in a mismatch classifies universe (the pre-registered direction); a mismatch
    without it stays in the form class."""
    assert classify_errors(["Type mismatch\n  x\nhas type\n  A\nof sort `Type u` but is expected "
                            "to have type\n  B\nof sort `Type 1`"]) == CLASS_UNIVERSE
    assert classify_errors(["Type mismatch\n  x\nhas type\n  Nat\nbut is expected to have type\n"
                            "  Int"]) == CLASS_RW_MOTIVE


def test_a_renumbered_universe_named_in_the_message_is_the_gated_class():
    """The shakeout measured `Eq.{su_0_0 + 1}` mismatches landing in the rw class: a message
    naming a renumbered slot universe is rigidity whatever tactic surfaced it. Widened
    2026-08-02, in the pre-registered over-inclusion direction and no other."""
    assert classify_errors(["Type mismatch scmd_p0 ?m.13 has type Eq.{su_0_0 + 1} (associator "
                            "?m.13) but is expected to have type Eq.{u_1 + 1}"]) == CLASS_UNIVERSE
    assert classify_errors(["Application type mismatch: The argument scmd_p0 ?m.86 has type "
                            "Membership.mem.{su_0_0, su_0_0} (closure s) x"]) == CLASS_UNIVERSE
    # `su_` inside an ordinary word is not a slot universe
    assert classify_errors(["Tactic `rewrite` failed: su_prose is not a thing"]) == CLASS_RW_MOTIVE


def test_a_def_premise_bound_as_a_hypothesis_is_its_own_class():
    """21 of the shakeout's 36 `other` failures: `simp [scmd_p0]` where the slot holds a DEF's
    type — an opaque variable has no definition to unfold. Class added 2026-08-02, post-hoc and
    report-only; the gated class is not widened by it."""
    assert classify_errors(["Invalid argument: Variable `scmd_p0` is not a proposition or "
                            "let-declaration"]) == CLASS_DEF_PREMISE


def test_unknown_identifier_is_ours_and_the_rest_is_other():
    assert classify_errors(["unknown identifier 'scmd_p3'"]) == CLASS_HARNESS
    assert classify_errors(["The rfl tactic failed."]) == CLASS_OTHER
    # S7's lesson arriving here: an unknown tactic is a PARSE failure and poisons the block —
    # and in this scope the S3 oracle proved the unmodified proof parses, so it is always ours
    assert classify_errors(["line 7, column 8: unknown tactic"]) == CLASS_HARNESS
    assert classify_errors(["Tactic `apply` failed: could not unify the conclusion of "
                            "`scmd_p0 ?m.280` with the goal f x"]) == CLASS_RW_MOTIVE


# ── binder insertion ─────────────────────────────────────────────────────────────────────────────

def test_binders_land_after_the_name_and_before_its_own():
    out = insert_binders("theorem Foo.bar (x : Nat) : x = x", "(scmd_p0 : True)")
    assert out == "theorem Foo.bar (scmd_p0 : True) (x : Nat) : x = x"
    out = insert_binders("lemma baz : True", "(scmd_p0 : True)")
    assert out == "lemma baz (scmd_p0 : True) : True"


def test_attributes_and_docstrings_are_stripped_before_the_scan():
    """A doc comment may contain the word `theorem` in prose; the scan must never key on it."""
    out = insert_binders("/-- a theorem about `foo` -/\n@[simp]\ntheorem foo : True",
                         "(scmd_p0 : True)")
    assert out == "theorem foo (scmd_p0 : True) : True"


def test_an_explicit_universe_annotation_is_part_of_the_head():
    """`theorem foo.{u}` attaches `{` to the name's dot; binders inside the annotation would be a
    parse error charged to the substrate."""
    out = insert_binders("theorem foo.{u} (α : Type u) : α = α", "(scmd_p0 : True)")
    assert out == "theorem foo.{u} (scmd_p0 : True) (α : Type u) : α = α"


def test_non_theorem_declarations_are_declined_not_mangled():
    assert insert_binders("def foo : Nat := 3", "(scmd_p0 : True)") is None
    assert insert_binders("instance : Inhabited Nat := ⟨0⟩", "(scmd_p0 : True)") is None


# ── the control arm's eligibility rule ───────────────────────────────────────────────────────────

def test_control_arm_requires_atomic_names_because_a_dotted_binder_is_illegal():
    assert control_eligible(["add_comm", "le_rfl"])
    assert not control_eligible(["Nat.add_comm"])
    assert not control_eligible([])


# ── building a case ──────────────────────────────────────────────────────────────────────────────

def _bank(**types: str) -> dict[str, HypRendering]:
    return {n: HypRendering(name=n, rung="root", hyp_type=t) for n, t in types.items()}


def _row(**over):
    row = {
        "full_name": "Foo.target", "source_name": "Foo.target", "module": "Mathlib.Foo",
        "stmt_source": "theorem Foo.target (x : Nat) : x + 0 = x",
        "proof_source": "by rw [Nat.add_zero]", "prefix_source": "", "opens": [],
        "value_sep": " := ", "deps": ["Nat.add_zero"], "char_start": 0,
    }
    row.update(over)
    return row


def test_zero_deps_and_missing_renderings_are_skips_not_cases():
    case, skip = build_case(_row(deps=[]), _bank())
    assert case is None and skip == SKIP_ZERO_DEP
    case, skip = build_case(_row(), _bank())
    assert case is None and skip == SKIP_NO_RENDERING
    case, skip = build_case(_row(stmt_source="def Foo.target : Nat := 3"),
                            _bank(**{"Nat.add_zero": "∀ (n : ℕ), n + 0 = n"}))
    assert case is None and skip == SKIP_NO_KEYWORD


def test_the_main_arm_builds_the_substrate_declaration():
    bank = _bank(**{"Nat.add_zero": "∀ (n : ℕ), n + 0 = n"})
    case, skip = build_case(_row(), bank)
    assert skip == "" and case is not None and case.arm == MAIN_ARM
    # the slot binder, ahead of the target's own, under the neutral name
    assert f"({BINDER_PREFIX}0 : ∀ (n : ℕ), n + 0 = n) (x : Nat)" in case.code
    # the occurrence is rewritten to the slot's name
    assert f"by rw [{BINDER_PREFIX}0]" in case.code
    assert "Nat.add_zero" not in case.code.split(" := ", 1)[1]
    # `Target.render`'s name swap ran, keeping the written namespace prefix
    assert "theorem Foo.scmd_target" in case.code
    assert case.n_deps == 1 and case.n_occurrences == 1


def test_universes_are_renumbered_per_slot_and_declared_ahead():
    bank = _bank(a="∀ {α : Type u_1}, α = α", b="∀ {β : Type u_1}, β = β")
    case, skip = build_case(_row(deps=["a", "b"], proof_source="by exact a.trans b"), bank)
    assert skip == "" and case is not None
    head = case.code.splitlines()[0]
    assert head.startswith("universe ") and "su_0_0" in head and "su_1_0" in head
    assert "Type su_0_0" in case.code and "Type su_1_0" in case.code
    assert "Type u_1" not in case.code


def test_the_shared_arm_keeps_printed_universes_and_lets_them_identify():
    """The 2026-08-02 diagnostic: no renumbering, so two slots printed `Type u_1` share one
    universe — the identification the main arm's assembly forbids and a gold application needs."""
    bank = _bank(a="∀ {α : Type u_1}, α = α", b="∀ {β : Type u_1}, β = β")
    case, skip = build_case(_row(deps=["a", "b"], proof_source="by exact a.trans b"), bank,
                            arm=SHARED_ARM)
    assert skip == "" and case is not None and case.arm == SHARED_ARM
    assert case.code.splitlines()[0] == "universe u_1"
    assert "su_" not in case.code
    assert case.code.count("Type u_1") == 2
    # occurrences are still rewritten — shared differs from main in universes ONLY
    assert f"{BINDER_PREFIX}1" in case.code


def test_the_control_arm_binds_real_names_and_leaves_the_proof_alone():
    bank = _bank(add_comm="∀ (n : ℕ), n + 0 = n")
    row = _row(deps=["add_comm"], proof_source="by exact add_comm x")
    case, skip = build_case(row, bank, arm=CONTROL_ARM)
    assert skip == "" and case is not None and case.arm == CONTROL_ARM
    assert "(add_comm : ∀ (n : ℕ), n + 0 = n)" in case.code
    assert case.code.rstrip().endswith("by exact add_comm x")
    assert case.n_occurrences == 0
    case, skip = build_case(_row(), bank | _bank(**{"Nat.add_zero": "True"}), arm=CONTROL_ARM)
    assert case is None and skip == SKIP_CONTROL_INELIGIBLE


def test_an_ambiguous_suffix_is_left_in_its_original_spelling():
    """Two deps sharing a suffix: the abbreviated occurrence stays as written and resolves to the
    global — a conservative non-substitution, never a wrong one."""
    bank = _bank(**{"Foo.mem": "True", "Bar.mem": "True"})
    row = _row(deps=["Foo.mem", "Bar.mem"], proof_source="by exact mem")
    case, skip = build_case(row, bank)
    assert skip == "" and case is not None
    assert case.code.rstrip().endswith("by exact mem")
    assert case.n_ambiguous == 1


def test_a_marker_in_a_bank_type_raises_rather_than_reaching_the_repl():
    """`render_premise(style=HYP)` is the route, so its marker guard is this pass's too."""
    bank = _bank(**{"Nat.add_zero": "∀ (n : ℕ), n + 0 = n ⟨1, ⋯⟩"})
    with pytest.raises(ValueError):
        build_case(_row(), bank)


# ── stats and measurements ───────────────────────────────────────────────────────────────────────

def _results():
    return [
        {"full_name": "a", "arm": MAIN_ARM, "ok": True, "n_deps": 2},
        {"full_name": "b", "arm": MAIN_ARM, "ok": False, "class": CLASS_UNIVERSE,
         "detail": "stuck at solving universe constraint"},
        {"full_name": "c", "arm": MAIN_ARM, "ok": False, "class": CLASS_RW_MOTIVE,
         "detail": "did not find instance of the pattern"},
        {"full_name": "d", "arm": MAIN_ARM, "skip": SKIP_ZERO_DEP, "n_deps": 0},
        {"full_name": "e", "arm": MAIN_ARM, "skip": SKIP_NO_RENDERING, "n_deps": 3},
        {"full_name": "f", "arm": MAIN_ARM, "context_failed": True, "detail": "why"},
        {"full_name": "a", "arm": CONTROL_ARM, "ok": True, "n_deps": 2},
        {"full_name": "b", "arm": CONTROL_ARM, "skip": SKIP_CONTROL_INELIGIBLE},
        {"full_name": "a", "arm": SHARED_ARM, "ok": True, "n_deps": 2},
        {"full_name": "b", "arm": SHARED_ARM, "ok": False, "class": CLASS_RW_MOTIVE,
         "detail": "did not find an occurrence of the pattern"},
    ]


def test_denominator_discipline_context_failures_and_skips_stay_outside():
    st = GoldHypStats()
    observe_record(st, {"results": _results()})
    assert st.n_attempted == 3 and st.n_ok == 1 and st.n_failed == 2
    assert st.gold_elab_frac == round(1 / 3, 6)
    assert st.universe_frac == round(1 / 3, 6)
    assert st.n_context_failed == 1
    assert st.skips == {SKIP_ZERO_DEP: 1, SKIP_NO_RENDERING: 1}
    assert st.n_control == 1 and st.n_control_ok == 1
    assert st.n_shared == 2 and st.n_shared_ok == 1
    assert st.shared_ok_frac == 0.5
    # a diagnostic-arm row is not a main-arm row, and a control-arm skip is neither
    assert st.n_rows == 6


def test_summarise_folds_the_artifact_alone(tmp_path):
    p = tmp_path / "goldhyp.jsonl"
    p.write_text(json.dumps({"module": "M#0", "results": _results()}) + "\n"
                 + "not json\n"
                 + json.dumps({"module": "M#1", "results": [
                     {"full_name": "g", "arm": MAIN_ARM, "ok": True, "n_deps": 1}]}) + "\n",
                 encoding="utf-8")
    st = summarise(p)
    assert st.n_attempted == 4 and st.n_ok == 2


def test_the_measurement_rows_carry_the_pre_registered_keys_and_can_fail(gates):
    th = gates["S7b"]["thresholds"]
    st = GoldHypStats()
    for res in _results():
        observe_result(st, res)
    ms = {m["key"]: m for m in goldhyp_measurements(st, th, host="unit")}
    # the two gated rows fail on these numbers — 1/3 elaborated, 1/3 universe-classified
    assert ms["hyp.gold_elab_frac"]["verdict"] == "fail"
    assert ms["hyp.gold_elab_frac"]["target"] == float(th["hyp_gold_elab_frac_min"])
    assert ms["hyp.gold_universe_frac"]["verdict"] == "fail"
    assert ms["hyp.gold_universe_frac"]["target"] == float(th["hyp_gold_universe_frac_max"])
    # report-only rows are visible and never fail
    for key in ("hyp.gold_fail_rw_motive", "hyp.gold_fail_instance", "hyp.gold_fail_harness",
                "hyp.gold_fail_def_premise", "hyp.gold_fail_other",
                "hyp.gold_excluded_no_rendering", "hyp.gold_control_real_names",
                "hyp.gold_shared_universes"):
        assert ms[key]["verdict"] == "pass" and ms[key]["target"] == "report-only"
    # and a clean pass passes both gates
    ok = GoldHypStats(n_rows=100, n_attempted=100, n_ok=100)
    ms2 = {m["key"]: m for m in goldhyp_measurements(ok, th)}
    assert ms2["hyp.gold_elab_frac"]["verdict"] == "pass"
    assert ms2["hyp.gold_universe_frac"]["verdict"] == "pass"


def test_the_stratified_sample_is_deterministic_and_respects_strata():
    bank = _bank(mono="∀ (n : ℕ), n = n", poly="∀ {α : Type u_1}, α = α")
    targets = {"Mathlib.A": [_row(full_name=f"A.t{i}", deps=["mono"]) for i in range(10)],
               "Mathlib.B": [_row(full_name=f"B.t{i}", deps=["poly", "mono"])
                             for i in range(10)]}
    s1 = stratified_sample(targets, bank, 6, seed=0)
    s2 = stratified_sample(targets, bank, 6, seed=0)
    assert {r["full_name"] for v in s1.values() for r in v} \
        == {r["full_name"] for v in s2.values() for r in v}
    picked = [r for v in s1.values() for r in v]
    assert any(len(r["deps"]) == 1 for r in picked)     # the mono stratum is represented
    assert any(len(r["deps"]) == 2 for r in picked)     # and the poly one


# ── the committed fixture, end to end through the builder (no Lean) ──────────────────────────────

@pytest.mark.cpu_int
def test_every_gold_oracle_row_with_deps_builds_a_case_under_a_synthetic_bank():
    """All 200 oracle rows through the exact builder the REPL run will use, with a bank that
    renders every dep as `True` — the string layer must never be the reason a row fails, because
    a builder defect at scale would be charged to the substrate."""
    rows = [json.loads(ln) for ln in
            (FIXTURES / "gold_oracle.jsonl").read_text(encoding="utf-8").splitlines() if ln]
    assert len(rows) == 200
    bank = {d: HypRendering(name=d, rung="root", hyp_type="True")
            for r in rows for d in r["deps"]}
    n_built = n_zero = n_control = 0
    for row in rows:
        case, skip = build_case(row, bank)
        if skip == SKIP_ZERO_DEP:
            n_zero += 1
            continue
        assert case is not None, (row["full_name"], skip)
        n_built += 1
        deps = list(dict.fromkeys(row["deps"]))
        # one binder per dep, asserted by binder SYNTAX — the proof half legitimately writes
        # `(scmd_p30.2 <| …` after substitution, so a bare prefix count would overcount
        for i in range(len(deps)):
            assert f"({BINDER_PREFIX}{i} : True)" in case.code, (row["full_name"], i)
        assert "scmd_target" in case.code, row["full_name"]
        ctl, _cskip = build_case(row, bank, arm=CONTROL_ARM)
        if ctl is not None:
            n_control += 1
            assert row["proof_source"] in ctl.code
    assert n_zero == 59 and n_built == 141
    assert n_control >= 5    # the atomic-deps subpopulation exists in the fixture
