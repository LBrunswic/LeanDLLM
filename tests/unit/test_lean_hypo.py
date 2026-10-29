"""S7b's hypothesis rendering: the string transforms, asserted on the function.

GAP-M2-006 exists because a rendering was assumed rather than measured, so the parts of it that can
be checked without a Lean toolchain are checked here rather than inferred from the pass that reports
the coverage figure. Two of these are soundness properties and not conveniences:

  * a universe rename must not touch a TERM variable that happens to be spelled `u`, and
  * the probe command must be a DEFEQ check, because a rendering that parses and means something
    else is exactly the failure hypothesis-style verification cannot tolerate.

The live coverage figure is the `lean` tier's business (`tests/integration/test_int_lean_hypo.py`).
"""

from __future__ import annotations

import json

import pytest

from scmd.lean.hypo import (HYP_BASE_OPTIONS, HypRendering, HypStats, LADDER, LEVEL_RUNGS, RUNGS,
                            drop_instance_names, joint_scope, load_bank, observe_record,
                            probe_command, rename_universes, renumber_universes, summarise_bank,
                            universe_vars, _check_reply, _first_type)

PI = "∀ {ι : Type u_1} {M : Type u_2} [inst : AddCommMonoid M] {f : ι → M}, f = f"


# ── universes ────────────────────────────────────────────────────────────────────────────────────

def test_universe_vars_reads_positions_not_identifiers():
    assert universe_vars(PI) == ["u_1", "u_2"]


def test_a_term_variable_called_u_is_not_a_universe():
    """`∀ {u v : ℕ}, u + v = v + u` mentions no universe, and a word-boundary rename would eat it."""
    assert universe_vars("∀ {u v : ℕ}, u + v = v + u") == []
    assert "universe" not in probe_command("∀ {u v : ℕ}, u + v = v + u", "Nat.add_comm")


def test_level_operators_are_not_variables():
    assert universe_vars("Type (max u v) → Sort (imax u w)") == ["u", "v", "w"]


def test_dot_brace_application_syntax_is_matched():
    """The 43.5% figure GAP-M2-006 reported was a FLOOR because this alternative was missing."""
    assert universe_vars("CategoryTheory.Category.{v_1, u_1} C") == ["u_1", "v_1"]


def test_the_sort_former_must_be_a_whole_identifier():
    """`Sort` inside `pqr.SortedLE` and `Type` inside `TypeCat.ofHom` are not sort formers. Without
    the boundary the rename produced `pqr.Sortsu_7_0` and `Typesu_7_0.ofHom` — 331 of 109,344 real
    renderings, and the joint-scope gate is what caught it."""
    for ty in ("pqr.SortedLE → x", "TypeCat.ofHom ⇑f", "l.SortedGE", "α.TypeVec n"):
        assert universe_vars(ty) == [], ty
        assert renumber_universes(ty, 7)[0] == ty, ty


def test_a_level_expression_may_nest_parentheses():
    """`Type (max (max u_2 u_3) u_1)` is `Action`'s real type. A `[^()]*` blob stops at the first
    inner `)`, which left three universes undeclared in the `universe` line — 49 renderings."""
    assert universe_vars("Type (max (max u_2 u_3) u_1)") == ["u_1", "u_2", "u_3"]
    assert universe_vars("Type (max (u_1 + 1) u_2 u_3)") == ["u_1", "u_2", "u_3"]
    out, _ = renumber_universes("Type (max (max u_2 u_3) u_1)", 7)
    assert out == "Type (max (max su_7_1 su_7_2) su_7_0)"


def test_a_term_variable_may_be_spelled_like_a_universe_and_is_still_left_alone():
    """`WeierstrassCurve.VariableChange.mk.inj` binds `{u_1 : Rˣ}` beside `Type u_1`. Only the
    second is a level, and a name-based rename would rewrite both."""
    ty = "∀ {R : Type u_1} {u_1 : Rˣ}, u_1 = u_1"
    out, names = renumber_universes(ty, 0)
    assert names == ["su_0_0"]
    assert out == "∀ {R : Type su_0_0} {u_1 : Rˣ}, u_1 = u_1"


def test_rename_touches_universe_positions_only():
    out = rename_universes("∀ {u : ℕ} {α : Type u}, u = u", {"u": "su_0_0"})
    assert out == "∀ {u : ℕ} {α : Type su_0_0}, u = u"


def test_renumber_is_per_slot_and_prefixed():
    a, ua = renumber_universes(PI, 3)
    assert ua == ["su_3_0", "su_3_1"]
    assert "Type su_3_0" in a and "u_1" not in a


def test_renumber_prefix_avoids_mathlib_universe_names():
    """mathlib declares `universe u v w`; a fresh name spelled `u` would re-create the collision."""
    _out, names = renumber_universes("Type u_1", 0)
    assert names == ["su_0_0"]


# ── instance binders ─────────────────────────────────────────────────────────────────────────────

def test_instance_names_are_dropped_but_the_binder_is_kept():
    assert drop_instance_names(PI) == (
        "∀ {ι : Type u_1} {M : Type u_2} [AddCommMonoid M] {f : ι → M}, f = f")


def test_numbered_instance_names_too():
    assert drop_instance_names("[inst_12 : Foo α]") == "[Foo α]"


def test_a_non_instance_bracket_is_left_alone():
    assert drop_instance_names("List.get [a, b] i") == "List.get [a, b] i"


# ── the probe ────────────────────────────────────────────────────────────────────────────────────

def test_probe_with_a_name_is_a_defeq_check():
    cmd = probe_command("∀ (n : ℕ), n = n", "Nat.refl_eq")
    assert cmd == "noncomputable example : ∀ (n : ℕ), n = n := @Nat.refl_eq"


def test_probe_is_noncomputable_because_a_premise_may_be_a_def():
    """9 of the first 200 sampled are `def`s, and a plain `example` COMPILES its body."""
    assert probe_command("ℕ", "foo").startswith("noncomputable example")


def test_probe_binds_the_universes_the_type_mentions():
    cmd = probe_command(PI, "Foo.bar")
    assert cmd.splitlines()[0] == "universe u_1 u_2"


def test_probe_without_a_name_is_the_weak_wellformedness_check():
    assert probe_command("ℕ") == "example (scmd_h : ℕ) : True := trivial"


# ── the joint scope ──────────────────────────────────────────────────────────────────────────────

def test_joint_scope_gives_each_slot_its_own_universes():
    """Two slots both printed `Type u_1` and mean different universes. One `universe u_1` would
    identify them silently, which is a specialisation the target's proof may not survive."""
    out = joint_scope(["∀ {α : Type u_1}, α = α", "∀ {β : Type u_1}, β = β"])
    assert out.splitlines()[0] == "universe su_0_0 su_1_0"
    assert "Type su_0_0" in out and "Type su_1_0" in out


def test_joint_scope_binds_every_slot():
    out = joint_scope([f"Type u_{i}" for i in range(5)])
    assert all(f"(scmd_p{i} : " in out for i in range(5))
    assert out.rstrip().endswith("True := trivial")


def test_joint_scope_with_no_universes_emits_no_universe_line():
    assert joint_scope(["ℕ"]).startswith("theorem scmd_joint")


# ── the option ladder ────────────────────────────────────────────────────────────────────────────

def test_the_ladder_is_ordered_cheapest_first_and_ends_at_explicit():
    """The five printings come first and in their measured order; corpus_v5c's explicit-level rungs
    are APPENDED, so no rendering an earlier rung accepted can move to a level rung."""
    assert RUNGS[0] == "root"
    base = [r for r in RUNGS if r not in LEVEL_RUNGS]
    assert base == ["root", "fix", "analyze", "analyzeI", "explicit"]
    assert RUNGS[:5] == tuple(base) and set(RUNGS[5:]) == LEVEL_RUNGS
    assert len(set(RUNGS)) == len(RUNGS)


def test_each_level_rung_repeats_a_base_rungs_printing():
    opts = dict(LADDER)
    assert opts["rootL"] == opts["root"] and opts["fixL"] == opts["fix"]
    assert opts["explicitL"] == opts["explicit"]


def test_the_level_probe_instantiates_and_declares_every_level():
    """`Small.{u_1, u_2} : Type u_2 → Prop` — `u_1` occurs only in the body, so `@Small` leaves a
    level metavariable; the probe names both levels and declares both, including the one the type
    never mentions."""
    out = probe_command("Type u_2 → Prop", "Small", levels=("u_1", "u_2"))
    assert out.splitlines()[0] == "universe u_2 u_1"
    assert out.endswith("noncomputable example : Type u_2 → Prop := @Small.{u_1, u_2}")


def test_without_levels_the_probe_is_unchanged():
    assert probe_command("Type u_2 → Prop", "Small") == \
        "universe u_2\nnoncomputable example : Type u_2 → Prop := @Small"


def test_elisions_are_off_in_every_rung():
    """`pp.proofs`/`pp.deepTerms` default to FALSE and print `⋯`, which is a parse error."""
    assert "set_option pp.proofs true" in HYP_BASE_OPTIONS
    assert "set_option pp.deepTerms true" in HYP_BASE_OPTIONS


def test_sanitize_names_is_not_in_the_base_set_because_it_was_measured_to_do_nothing():
    """It changed coverage by nothing over 400 premises — 397 either way, the same three failures.
    `pp.sanitizeNames false` prints `w.21` where the default prints `w✝`, and a dotted numeric
    suffix is a qualified name, not a local binder: neither round-trips."""
    assert "sanitizeNames" not in HYP_BASE_OPTIONS
    assert not any("sanitizeNames" in extra for _name, extra in LADDER)


def test_binder_types_omitted_from_an_exists_are_restored():
    """Inferable in the goal they came from; nothing to infer from once the statement stands alone."""
    assert "set_option pp.funBinderTypes true" in HYP_BASE_OPTIONS


def test_each_rung_after_root_actually_adds_options():
    for name, extra in LADDER[1:]:
        if name in LEVEL_RUNGS:
            continue          # a level rung changes the PROBE, not the printing
        assert extra.strip(), name


# ── the #check reply ─────────────────────────────────────────────────────────────────────────────

class _R:
    def __init__(self, messages):
        self.messages = messages


def test_a_deprecation_warning_before_the_type_does_not_hide_it():
    """Reading `messages[0]` would report the deprecation as the failure and drop the type."""
    r = _R([{"data": "`Foo.bar` has been deprecated: use `Foo.baz`"},
            {"data": "@Foo.bar : ∀ (n : ℕ), n = n"}])
    assert _first_type(r, "Foo.bar") == "∀ (n : ℕ), n = n"


def test_a_head_carrying_its_universe_levels_is_still_this_premises_head():
    """`Cardinal.{u_1} : Type (u_1 + 1)` — when a level cannot be inferred from the type, Lean
    prints it on the head and drops the `@`. Refusing that cost 47 of 110,181 cited premises,
    recorded as 'not in the environment' when they were nothing of the kind."""
    r = _R([{"data": "Cardinal.{u_1} : Type (u_1 + 1)"}])
    assert _first_type(r, "Cardinal") == "Type (u_1 + 1)"
    r2 = _R([{"data": "Cardinal.lift.{u_1, u_2} : Cardinal.{u_2} → Cardinal.{max u_2 u_1}"}])
    assert _first_type(r2, "Cardinal.lift") == "Cardinal.{u_2} → Cardinal.{max u_2 u_1}"


def test_a_levelled_head_for_another_name_is_still_refused():
    assert _first_type(_R([{"data": "Other.{u_1} : Type u_1"}]), "Cardinal") == ""


def test_a_reply_for_another_name_is_not_accepted():
    r = _R([{"data": "@Other.thing : ℕ"}])
    assert _first_type(r, "Foo.bar") == ""


def test_an_exported_constant_answering_under_its_alias_is_accepted():
    """corpus_v5c pass 2: `#check @MeasureTheory.MeasureSpace.volume` answers `@MeasureTheory.volume`
    and `Lean.Meta.MetaM` answers `Lean.MetaM` — 111 names, 4,479 rows, recorded as 'no #check
    reply' although Lean had answered."""
    r = _R([{"data": "@MeasureTheory.volume : {α : Type u_1} → [self : MeasureTheory.MeasureSpace "
                     "α] → MeasureTheory.Measure α"}])
    assert _first_type(r, "MeasureTheory.MeasureSpace.volume").startswith("{α : Type u_1}")
    assert _first_type(_R([{"data": "Lean.MetaM : Type → Type"}]), "Lean.Meta.MetaM") == \
        "Type → Type"


def test_the_head_levels_are_returned_and_only_when_they_are_names():
    assert _check_reply(_R([{"data": "Rep.{u_1, u_2, u_3} : (k : Type u_2) → Type u_3"}]),
                        "Rep") == ("(k : Type u_2) → Type u_3", ("u_1", "u_2", "u_3"))
    assert _check_reply(_R([{"data": "@Foo.bar : ℕ"}]), "Foo.bar") == ("ℕ", ())
    assert _check_reply(_R([{"data": "Foo.{max u v} : Type"}]), "Foo") == ("Type", ())


def test_no_reply_at_all_is_the_empty_string():
    assert _first_type(_R([]), "Foo.bar") == ""


# ── the artifact ─────────────────────────────────────────────────────────────────────────────────

REC = {
    "module": "c00000",
    "n_requested": 4,
    "rows": [{"name": "A", "rung": "root", "hyp_type": "ℕ", "universes": [], "compact": True},
             {"name": "B", "rung": "root", "hyp_type": "ℤ", "universes": [], "compact": False},
             {"name": "C", "rung": "explicit", "hyp_type": "ℚ", "universes": ["u_1"],
              "compact": False}],
    "failed": [{"name": "D", "error": "unexpected token; expected ')'"}],
}


def test_stats_fold_from_the_record_alone():
    st = HypStats()
    observe_record(st, REC)
    assert (st.n_requested, st.n_rendered, st.n_failed) == (4, 3, 1)
    assert st.by_rung == {"root": 2, "explicit": 1}
    assert st.standalone_frac == 0.75
    assert st.compact_frac == pytest.approx(1 / 3, abs=1e-6)


def test_a_missing_check_reply_is_counted_apart_from_a_rejection():
    """"the name is not in the environment" and "the rendering did not elaborate" are different
    facts about the premise universe, and GAP-M2-001's population is the first kind."""
    st = HypStats()
    observe_record(st, {"n_requested": 2, "rows": [],
                        "failed": [{"name": "X", "error": "no #check reply"},
                                   {"name": "Y", "error": "boom"}]})
    assert (st.n_no_check, st.n_failed) == (1, 1)


def test_summarise_and_load_are_pure_functions_of_the_jsonl(tmp_path):
    p = tmp_path / "hypo.jsonl"
    p.write_text(json.dumps(REC) + "\n" + json.dumps(REC) + "\n", encoding="utf-8")
    st = summarise_bank(p)
    assert (st.n_requested, st.n_rendered) == (8, 6)
    bank = load_bank(p)
    assert set(bank) == {"A", "B", "C"}
    assert bank["C"] == HypRendering("C", "explicit", "ℚ", ("u_1",), False)


def test_a_truncated_final_line_is_dropped_not_parsed(tmp_path):
    p = tmp_path / "hypo.jsonl"
    p.write_text(json.dumps(REC) + "\n" + json.dumps(REC)[:40], encoding="utf-8")
    assert summarise_bank(p).n_requested == 4
