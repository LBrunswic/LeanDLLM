"""How a `BASE` slot is written — and the one style that refuses to write a slot it cannot verify.

`HYP` carries a binder type that `scmd.lean.hypo` has already had Lean confirm, so by the time a
string reaches `render_premise` the hard question is answered. What is left is the cheap guard, and
it is worth keeping precisely because it should never fire: a `⋯` reaching a slot would fail at
VERIFICATION time, thousands of examples after it was introduced. That is GAP-TOK-001's shape — a
lossy transform that stays silent until something downstream needs what it dropped.
"""

from __future__ import annotations

import pytest

from scmd.data.premise import FLAT, HYP, RAW, SEP, SOURCE, STYLES, render_premise

HYPTY = "∀ {ι : Type u_1} {M : Type u_2} [AddCommMonoid M] {f : ι → M},\n  f = f"


def test_hyp_is_a_style_and_flattens_the_printers_wrapping():
    assert HYP in STYLES
    out = render_premise("Finset.sum_congr", HYPTY, style=HYP)
    assert out.startswith("Finset.sum_congr" + SEP)
    assert "\n" not in out


def test_hyp_refuses_a_delimited_elision():
    """`⋯` is what `pp.proofs`/`pp.deepTerms` print for a term they gave up on, and it stands
    where a term would — delimited by a bracket, a comma or a space."""
    for ty in ("∀ (h : p), ⟨1, ⋯⟩ = x", "Foo ⋯ bar", "f (⋯)"):
        with pytest.raises(ValueError, match="elided term"):
            render_premise("Foo.bar", ty, style=HYP)


def test_hyp_refuses_an_inaccessible_name():
    """`✝` marks a name Lean will not accept as an identifier — `_proof_101✝`, `inst✝`."""
    with pytest.raises(ValueError, match="inaccessible name"):
        render_premise("Foo.bar", "∀ (h : _proof_101✝), True", style=HYP)


def test_the_ellipsis_inside_mathlibs_own_notation_is_not_an_elision():
    """`∫⋯∫⁻_s, f ∂μ` is mathlib's iterated lower integral. 15 of 109,370 accepted renderings carry
    it, and all 15 re-elaborate as their own premise's type — so the CHARACTER is not the signal.
    The gated threshold `hyp_unparseable_max = 0` did not move; the detector was wrong."""
    ty = ("∀ {δ : Type u_1} (f : (δ → ℝ) → ENNReal) (s : Finset δ), "
          "(∫⋯∫⁻_s, f ∂μ) x = (∫⋯∫⁻_s, f ∂μ) y")
    assert render_premise("MeasureTheory.lmarginal_congr", ty, style=HYP).endswith(ty)


def test_hyp_refuses_an_empty_type():
    with pytest.raises(ValueError, match="empty hypothesis type"):
        render_premise("Foo.bar", "   ", style=HYP)


def test_the_guard_does_not_fire_on_ordinary_mathlib_notation():
    """The markers are Lean's own, not characters mathlib uses. `∀ ⦃x⦄` and `⟨a, b⟩` must pass."""
    for ty in ("∀ ⦃x : α⦄, p x", "∃ a b, ⟨a, b⟩ = c", "s ⊆ t → s ∪ t = t", "x ∣ y ↔ y % x = 0"):
        assert render_premise("Foo.bar", ty, style=HYP).endswith(ty)


def test_an_unknown_style_is_a_hard_error_not_a_fallback():
    with pytest.raises(ValueError, match="unknown premise style"):
        render_premise("Foo.bar", "ℕ", style="binder")


def test_the_other_styles_are_untouched_by_the_new_one():
    """`SOURCE` deletes a leading token and `FLAT` does not — the distinction GAP-M2-001 turns on."""
    assert render_premise("A.b", "x", style=FLAT) == "A.b : x"
    assert render_premise("A.b", "x\n  y", style=RAW) == "A.b : x\n  y"
    assert render_premise("A.b", "", style=SOURCE,
                          stmt_source="theorem c (n : ℕ) : n = n") == "A.b (n : ℕ) : n = n"


# ══ the signature channel's three families ═══════════════════════════════════════════════════════
# `premise_sig_suffix` had no unit test until S33 added the third family. These pin the two
# existing families as much as the new one: `d8` and `tele` render shards that are already built,
# so a change to either is a change to a corpus_id that exists on disk.

def test_the_five_families_are_the_pre_registered_ones():
    from scmd.data.premise import SIG_FAMILIES
    assert SIG_FAMILIES == ("d8", "tele", "cdepth", "cdepthground", "cdepthrand")


def test_d8_renders_the_conclusion_path_alone_and_tele_appends_the_binders():
    from scmd.data.premise import premise_sig_suffix
    row = {"conclusion_keys": ["Eq/3", "*", "Nat/0"],
           "binder_keys": [["Nat/0"], ["LE.le/4", "*"]]}
    assert premise_sig_suffix(row, family="d8") == " <sig> Eq/3 * Nat/0"
    assert premise_sig_suffix(row, family="tele") == " <sig> Eq/3 * Nat/0 Nat/0 LE.le/4 *"


def test_cdepth_reads_its_own_field_and_never_the_discrtree_one():
    from scmd.data.premise import premise_sig_suffix
    row = {"cdepth_keys": ["Eq/3", "Polynomial.degree/3", "*", "*"]}
    assert premise_sig_suffix(row, family="cdepth") == " <sig> Eq/3 Polynomial.degree/3 * *"


def test_a_cdepth_render_of_a_discrtree_row_raises_rather_than_silently_training_the_control():
    """The failure mode this refuses is the expensive one.

    A cdepth arm pointed at `sigkeys_v1` would find no `cdepth_keys`, render the empty string for
    every slot, and train for 1.6 days as a bit-for-bit copy of the control — a null result that
    looks like a measurement. GAP-RUNS-016 is the same shape and cost 3.96 days.
    """
    from scmd.data.premise import premise_sig_suffix
    with pytest.raises(KeyError, match="cdepth_keys"):
        premise_sig_suffix({"conclusion_keys": ["Eq/3"]}, family="cdepth")


def test_an_absent_row_is_empty_for_every_family_and_an_unknown_family_raises():
    from scmd.data.premise import SIG_FAMILIES, premise_sig_suffix
    for fam in SIG_FAMILIES:
        assert premise_sig_suffix(None, family=fam) == ""
        assert premise_sig_suffix({}, family=fam) == ""
    with pytest.raises(ValueError, match="unknown sig family"):
        premise_sig_suffix({"conclusion_keys": ["Eq/3"]}, family="khop")


def test_the_cdepth_bank_is_a_sibling_artifact_not_a_field_of_the_frozen_one():
    """`sigatoms.py` cites sigkeys_v1's sha and every d8/tele shard manifest names those bytes."""
    from scmd.data.cli import sigkeys_path_for
    assert sigkeys_path_for("/root").name == "sigkeys.jsonl"
    assert sigkeys_path_for("/root").parent.name == "sigkeys_v1"
    assert sigkeys_path_for("/root", "d8").parent.name == "sigkeys_v1"
    assert sigkeys_path_for("/root", "tele").parent.name == "sigkeys_v1"
    assert sigkeys_path_for("/root", "cdepth").parent.name == "sigkeys_cdepth_v1"
    assert sigkeys_path_for("/root", "cdepthrand").parent.name == "sigkeys_cdepth_v1"


# ── the matched broken control ───────────────────────────────────────────────────────────────────

ROW = {"name": "Polynomial.degree_mul",
       "cdepth_keys": ["Eq/3", "Polynomial.degree/3", "HMul.hMul/6", "*", "*",
                       "HAdd.hAdd/6", "Polynomial.degree/3", "*", "Polynomial.degree/3", "*"],
       "const_pool": ["Eq/3", "Polynomial.degree/3", "HMul.hMul/6", "HAdd.hAdd/6",
                      "Polynomial/2", "WithBot/1", "Nat/0", "CommSemiring/1"]}


def test_the_control_preserves_the_skeleton_and_the_atom_count_exactly():
    """Structure, length and star positions are the matched part; only the constants move."""
    from scmd.data.premise import premise_sig_suffix
    real = premise_sig_suffix(ROW, family="cdepth").split()
    ctrl = premise_sig_suffix(ROW, family="cdepthrand").split()
    assert len(real) == len(ctrl)
    assert [a for a in real if a in {"*", "?", ">", "#", "v", "j"}] == \
           [a for a in ctrl if a in {"*", "?", ">", "#", "v", "j"}]
    assert [i for i, a in enumerate(real) if a == "*"] == [i for i, a in enumerate(ctrl) if a == "*"]


def test_the_control_draws_only_from_the_declarations_own_constants():
    from scmd.data.premise import premise_sig_suffix
    ctrl = premise_sig_suffix(ROW, family="cdepthrand").split()[1:]   # drop <sig>
    for atom in ctrl:
        assert atom in {"*", "?", ">", "#", "v", "j"} or atom in ROW["const_pool"]


def test_the_control_is_a_pure_function_of_the_artifact():
    """Seeded by the declaration name: same bytes, same corpus, on any host in any year."""
    from scmd.data.premise import premise_sig_suffix
    assert premise_sig_suffix(ROW, family="cdepthrand") == premise_sig_suffix(ROW, family="cdepthrand")
    other = dict(ROW, name="Polynomial.degree_add")
    assert premise_sig_suffix(other, family="cdepthrand") != premise_sig_suffix(ROW, family="cdepthrand")


def test_the_control_actually_moves_the_constants():
    """A control identical to its arm measures nothing. Over the row's own atoms it must differ."""
    from scmd.data.premise import premise_sig_suffix
    assert premise_sig_suffix(ROW, family="cdepthrand") != premise_sig_suffix(ROW, family="cdepth")


def test_a_control_row_without_a_name_raises_rather_than_drawing_unreproducibly():
    from scmd.data.premise import premise_sig_suffix
    with pytest.raises(KeyError, match="name"):
        premise_sig_suffix({k: v for k, v in ROW.items() if k != "name"}, family="cdepthrand")


def test_the_ground_rendering_stars_exactly_the_atoms_outside_the_frozen_splice():
    """`cdepthground` names only the frozen ground vocabulary; the tail becomes `*`.

    The two renderings are screened against each other ([S33]'s promotion rule), so what is pinned
    here is that they differ in exactly this way and in no other: same length, same structural
    positions, and every surviving const atom is one `sigatoms` actually carries.
    """
    from scmd.data.premise import premise_sig_suffix
    from scmd.tok.sigatoms import SIG_HEAD_ATOMS

    ground = frozenset(SIG_HEAD_ATOMS)
    row = {"name": "Polynomial.degree_mul",
           "cdepth_keys": ["Eq/3", "Polynomial.degree/3", "*", "HMul.hMul/6", "*"]}
    plain = premise_sig_suffix(row, family="cdepth").split()[1:]
    starred = premise_sig_suffix(row, family="cdepthground").split()[1:]
    assert len(plain) == len(starred)
    assert "Eq/3" in ground and "Polynomial.degree/3" not in ground   # the case the row exercises
    assert starred == ["Eq/3", "*", "*", "HMul.hMul/6", "*"]
    for atom in starred:
        assert atom in ground or atom in {"*", "?", ">", "#", "v", "j"}


# ══ from_source_with_map (corpus_v5c: statement references carried into the TARGET) ══════════════


@pytest.mark.parametrize("name, stmt", [
    ("Foo.bar", "@[simp]\ntheorem bar (x : 𝔛)\n    (h : x = y) : f x = g y"),
    ("P.q", "/-- doc with `f x` inside -/\nprivate theorem q : ∀ n, n = n"),
    ("A.b", "lemma b"),
    ("A.c", "theorem c {α : Type*} [Monoid α] : (1 : α) = 1"),
])
def test_the_map_reproduces_from_source_and_places_every_kept_character(name, stmt):
    from scmd.data.premise import _from_source, from_source_with_map
    text, m = from_source_with_map(name, stmt)
    assert text == _from_source(name, stmt)
    for i, j in enumerate(m[:-1]):
        if j >= 0:
            assert text[j] == stmt[i]


def test_the_attribute_the_keyword_and_the_written_name_are_unmapped():
    from scmd.data.premise import from_source_with_map
    stmt = "@[to_additive foo]\ntheorem bar (x : 𝔛) : x = x"
    _t, m = from_source_with_map("Baz.bar", stmt)
    assert m[stmt.index("foo")] == -1 and m[stmt.index("theorem")] == -1
    assert m[stmt.index("bar")] == -1
    assert m[stmt.index("(x")] >= 0
