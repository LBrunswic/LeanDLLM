"""§7.1's `near-miss` tier, on the side that needs no Lean: parsing, mutation, and naming.

The REPL half — the three sides, and the planted equivalent mutant that must be rejected — is
`tests/integration/test_int_data_nearmiss.py`, because "provably equal to the original" is a
question only an elaborator can answer. What is asserted here is everything that decides WHICH
question gets asked: where a signature is cut, what a mutation is allowed to move, and what the
mutant is called.
"""

from __future__ import annotations

import pytest

from scmd.data.nearmiss import (ARG_SWAP, CONVERSE, DROP_HYP, EQ_NA, OFF_BY_ONE, OK,
                                OPERAND_SUB, PROVABLE, RELATION, STRENGTHEN_HYP, WEAKEN_HYP,
                                Mutant, NearMissStats, NearMissVerdict, _swap_operands,
                                binder_spans, equivalence_command, mutant_name, mutants_for,
                                per_example_availability, provable_command, split_signature,
                                wf_command)

SUCC_LE = "Nat.succ_le_iff {m n : ℕ} : n + 1 ≤ m ↔ n < m"
SUM_LE = ("Finset.sum_le_sum {s : Finset ι} {f g : ι → M} (h : ∀ i ∈ s, f i ≤ g i) : "
          "∑ i ∈ s, f i ≤ ∑ i ∈ s, g i")
DIV_LT = "div_lt_div_of_pos_left (ha : 0 < a) (hc : 0 < c) (h : c < b) : a / b < a / c"
UNION_SUB = "Set.union_subset {s t r : Set α} (hs : s ⊆ r) (ht : t ⊆ r) : s ∪ t ⊆ r"


def ops(rendered: str, name: str, **kw) -> dict[str, Mutant]:
    """First mutant per operator. `max_per_op` is 2, so an operator can fire more than once."""
    out: dict[str, Mutant] = {}
    for m in mutants_for(name, rendered, **kw):
        out.setdefault(m.op, m)
    return out


# ── the signature ────────────────────────────────────────────────────────────────────────────────

def test_the_cut_is_the_first_top_level_colon_and_binders_write_their_own():
    """Every binder writes a colon inside brackets; the type may write any number after the cut."""
    assert split_signature("{m n : ℕ} : n + 1 ≤ m") == ("{m n : ℕ}", "n + 1 ≤ m")
    assert split_signature("(f : α → β) : ∀ x : α, f x = f x") == \
        ("(f : α → β)", "∀ x : α, f x = f x")
    assert split_signature(": True") == ("", "True")


def test_a_signature_with_no_top_level_colon_yields_no_binders():
    """An inferred type. Nothing is mutated from it and side 1 would drop it anyway."""
    assert split_signature("Nat.succ") == ("", "Nat.succ")


def test_binder_spans_are_the_bracket_groups_in_order():
    got = [t for _, _, t in binder_spans("{s : Finset ι} {f g : ι → M} (h : ∀ i ∈ s, f i ≤ g i)")]
    assert got == ["{s : Finset ι}", "{f g : ι → M}", "(h : ∀ i ∈ s, f i ≤ g i)"]


# ── the four operators §7.1 names ────────────────────────────────────────────────────────────────

def test_the_relation_swap_moves_the_conclusion_and_leaves_the_binders_alone():
    m = ops(SUCC_LE, "Nat.succ_le_iff")[RELATION]
    assert m.conclusion == "n + 1 < m ↔ n < m"
    assert m.binders == "{m n : ℕ}"
    assert m.conclusion_changed


def test_the_argument_swap_is_local_and_does_not_re_associate_the_spine():
    """In `a ≤ b ↔ c < d` the swap is around one relation, not across the `↔`."""
    assert _swap_operands("n + 1 ≤ m ↔ n < m") == "n + 1 ≤ m ↔ m < n"
    assert _swap_operands("a ∈ s → f a ≤ g a") == "a ∈ s → g a ≤ f a"


def test_a_swap_never_leaves_two_tokens_touching():
    """`a ↔ b < c` swapped must not come back as `a ↔c < b`: `↔c` is one identifier."""
    for src in ("n + 1 ≤ m ↔ n < m", "p ∧ a ≤ b", "a ≤ b → c ≤ d"):
        out = _swap_operands(src)
        assert "↔" not in out.replace("↔ ", "") or " ↔ " in out
        assert "  " not in out


def test_a_swap_that_would_cross_a_binder_is_refused_rather_than_proposed():
    """`∑ i ∈ s, f i ≤ ∑ i ∈ s, g i` has a comma that belongs to the big operator, not to the spine.

    Swapping across it produces `∑ i ∈ s,∑ i ∈ s ≤ f i, g i`, which is not a statement. Side 1 would
    reject it; refusing to propose it keeps `arg_swap`'s reported yield a measure of the operator.
    """
    assert _swap_operands("∑ i ∈ s, f i ≤ ∑ i ∈ s, g i") == ""
    assert ARG_SWAP not in ops(SUM_LE, "Finset.sum_le_sum")


def test_a_swap_around_a_negation_is_refused():
    """`¬n < n` swapped by text is `n < ¬n`, which is a parse error rather than a near-miss."""
    assert _swap_operands("¬n < n") == ""


def test_dropping_a_hypothesis_removes_one_binder_and_keeps_the_conclusion():
    m = ops(DIV_LT, "div_lt_div_of_pos_left")[DROP_HYP]
    assert m.binders == "(hc : 0 < c) (h : c < b)"
    assert m.conclusion == "a / b < a / c"
    assert not m.conclusion_changed


def test_a_dropped_binder_leaves_no_double_space_because_the_result_is_slot_text():
    """A mutant a model could recognise without reading anything is not a near-miss."""
    m = ops(UNION_SUB, "Set.union_subset")[DROP_HYP]
    assert "  " not in m.slot_text
    assert m.binders == "{s t r : Set α} (ht : t ⊆ r)"


def test_only_propositional_binders_are_droppable():
    """`(n : ℕ)` is not a hypothesis; dropping it would make the statement not elaborate at all."""
    assert DROP_HYP not in ops("Nat.foo (n : ℕ) : n ≤ n", "Nat.foo")
    assert DROP_HYP in ops("Nat.foo (n : ℕ) (h : 0 < n) : n ≤ n", "Nat.foo")


def test_weakening_relaxes_a_hypothesis_and_leaves_the_conclusion_alone():
    m = ops(DIV_LT, "div_lt_div_of_pos_left")[WEAKEN_HYP]
    assert m.binders.startswith("(ha : 0 ≤ a)")
    assert m.conclusion == "a / b < a / c"
    assert not m.conclusion_changed


def test_a_mutation_that_changes_nothing_is_not_proposed():
    """`add_comm` has no order relation, so `relation` has nothing to move."""
    assert RELATION not in ops("Nat.add_comm (n m : ℕ) : n + m = m + n", "Nat.add_comm")


# ── the name ─────────────────────────────────────────────────────────────────────────────────────

def test_the_conclusion_operators_rename_by_mathlibs_own_convention():
    assert mutant_name("Nat.succ_le_iff", RELATION) == "Nat.succ_lt_iff"
    assert mutant_name("Nat.succ_le_iff", ARG_SWAP) == "Nat.succ_ge_iff"


def test_the_hypothesis_operators_rename_after_the_of_and_never_by_the_conclusion():
    """A `weaken_hypothesis` mutant renamed by its CONCLUSION would carry `le` in the name and `<`
    in the type — a mismatch present in no real mathlib lemma, and therefore a free classifier for
    'this slot is the fake one'. The tier would look right and test nothing."""
    assert mutant_name("div_lt_div_of_pos_left", WEAKEN_HYP) == "div_lt_div_of_nonneg_left"
    assert mutant_name("div_lt_div_of_pos_left", DROP_HYP) == "div_lt_div_left"


def test_a_taken_name_is_primed_until_it_is_free():
    """A mutant carrying a real name is a `BASE` slot a generated proof could legitimately cite,
    and §3's admissibility question would then have a wrong answer no verifier could see."""
    taken = {"Nat.succ_lt_iff", "Nat.succ_lt_iff'"}
    assert mutant_name("Nat.succ_le_iff", RELATION, taken=taken) == "Nat.succ_lt_iff''"


def test_a_mutant_is_never_called_what_it_was_made_from():
    """`arg_swap` on `=` has no convention to rename by, so the fallback must still move the name."""
    assert mutant_name("Nat.add_comm", ARG_SWAP) == "Nat.add_comm'"
    assert mutant_name("Nat.add_comm", ARG_SWAP, taken={"Nat.add_comm'"}) == "Nat.add_comm''"


def test_every_mutant_of_a_real_premise_gets_a_free_name(taken={"div_lt_div_of_nonneg_left"}):
    names = [m.name for m in mutants_for("div_lt_div_of_pos_left", DIV_LT, taken=taken)]
    assert len(names) == len(set(names))
    assert not (set(names) & set(taken))


def test_two_firings_of_one_operator_do_not_share_a_name():
    """`max_per_op` is 2, and both firings rename by the same rule. A `BASE` carrying both would
    otherwise present one name on two slots."""
    src = "foo (h1 : 0 < a) (h2 : 0 < b) : a ≤ b ∧ b ≤ a"
    ms = mutants_for("foo", src)
    assert len([m for m in ms if m.op == DROP_HYP]) == 2
    assert len({m.name for m in ms}) == len(ms)


def test_an_off_by_one_moves_a_literal_and_keeps_the_name():
    """No mathlib convention maps `succ_le_iff` to its off-by-one, so the name falls back."""
    ms = mutants_for("Nat.foo", "Nat.foo (n : ℕ) : n + 1 ≤ 2 * n", ops=(OFF_BY_ONE,))
    assert [m.conclusion for m in ms] == ["n + 2 ≤ 2 * n", "n + 1 ≤ 3 * n"]
    assert [m.name for m in ms] == ["Nat.foo'", "Nat.foo''"]


def test_a_numeral_inside_an_identifier_is_not_a_literal():
    """`h₀` is a binder name and `Fin2` is a type; neither is an off-by-one candidate."""
    assert OFF_BY_ONE not in {m.op for m in mutants_for("foo", "foo (x : Fin2) : P x")}


def test_the_converse_exchanges_a_hypothesis_with_the_conclusion():
    """`(h : P) : Q` becomes `(h : Q) : P`. The binder keeps its NAME, so the mutant reads like a
    lemma someone wrote and only the two propositions change places."""
    m = ops("Nat.le_of_lt {n m : ℕ} (h : n < m) : n ≤ m", "Nat.le_of_lt")[CONVERSE]
    assert m.binders == "{n m : ℕ} (h : n ≤ m)"
    assert m.conclusion == "n < m"
    assert m.name == "Nat.lt_of_le"          # `_of_` is mathlib's implication marker, reversed


def test_an_operand_substitution_stays_inside_one_binder_group():
    """`{a b c : ℕ}` declares three variables of ONE type, so `a ≤ b` -> `a ≤ c` is well-typed by
    construction. Substituting across groups produces a type error, which side 1 would charge to the
    mutation — a fact about the generator rather than about mathlib."""
    ms = mutants_for("foo", "foo {a b : ℕ} {s : Set α} : a ≤ b", ops=(OPERAND_SUB,))
    assert {m.conclusion for m in ms} == {"b ≤ b", "a ≤ a"}


def test_a_variable_the_conclusion_never_mentions_is_not_substituted_from():
    """Rewriting it would change nothing and burn a candidate slot."""
    ms = mutants_for("foo", "foo {a b c : ℕ} : a ≤ a", ops=(OPERAND_SUB,))
    assert all("b" in m.conclusion or "c" in m.conclusion for m in ms)


# ── the disambiguation ladder ────────────────────────────────────────────────────────────────────

def test_a_busy_premise_does_not_produce_a_cascade_of_primes():
    """`Set.union_subset''''''''` is what an unbounded prime loop produces once an operator fires
    twice on a premise with several hypotheses — and a slot named that is one a model classifies as
    synthetic without reading a character of its type. Each ladder rung appears in mathlib itself."""
    ms = mutants_for("Set.union_subset", UNION_SUB, taken={"Set.union_subset"})
    assert len(ms) >= 8
    assert len({m.name for m in ms}) == len(ms)
    assert not any(m.name.endswith("'''") for m in ms), [m.name for m in ms]


def test_the_ladder_still_falls_back_to_primes_when_it_is_exhausted():
    """Correctness before plausibility: a free name is the hard requirement, a natural-looking one
    is the preference."""
    from scmd.data.nearmiss import DISAMBIGUATORS

    taken = {f"foo{s}" for s in DISAMBIGUATORS}
    assert mutant_name("foo", DROP_HYP, taken=taken) == "foo'''"


def test_strengthening_is_the_mirror_of_weakening_and_both_are_offered():
    """A family predicted to yield poorly is measured rather than omitted — §7.1 asks for the
    per-operator yield, and 'we did not try it' is not a yield."""
    assert ops("foo (h : a ≤ b) : P a", "foo")[STRENGTHEN_HYP].binders == "(h : a < b)"
    assert ops("foo (h : a < b) : P a", "foo")[WEAKEN_HYP].binders == "(h : a ≤ b)"


# ── the commands the three sides send ────────────────────────────────────────────────────────────

def test_side_one_uses_theorem_so_the_conclusion_must_also_be_a_prop():
    m = ops(SUCC_LE, "Nat.succ_le_iff")[RELATION]
    assert wf_command(m) == "theorem scmd_nm_wf {m n : ℕ} : n + 1 < m ↔ n < m := sorry"


def test_every_battery_alternative_is_all_or_nothing_and_the_floor_is_sorry():
    """Without `; done`, `first` commits to `simp` whenever it merely simplifies, and the expensive
    members of the battery are never reached. Without the floor, 'unproved' and 'did not elaborate'
    are the same reply."""
    cmd = provable_command(ops(SUCC_LE, "Nat.succ_le_iff")[RELATION])
    assert cmd.count("; done)") >= 6
    assert cmd.rstrip().endswith("| sorry")
    assert "maxHeartbeats" in cmd


def test_side_three_poses_the_equivalence_under_the_originals_binders():
    m = ops(SUCC_LE, "Nat.succ_le_iff")[RELATION]
    cmd = equivalence_command(m)
    assert "{m n : ℕ} : (n + 1 < m ↔ n < m) ↔ (n + 1 ≤ m ↔ n < m)" in cmd


def test_side_three_is_not_posed_when_the_conclusion_did_not_change():
    """It would be `X ↔ X`, provable by `Iff.rfl`, and would reject every binder mutation."""
    for op in (DROP_HYP, WEAKEN_HYP):
        assert not ops(DIV_LT, "div_lt_div_of_pos_left")[op].conclusion_changed


# ── what the report says ─────────────────────────────────────────────────────────────────────────

def test_stats_split_by_operator_because_one_yield_hides_a_dead_family():
    st = NearMissStats()
    mm = ops(DIV_LT, "div_lt_div_of_pos_left")
    st.observe(NearMissVerdict(mutant=mm[RELATION], reason=OK, n_commands=3))
    st.observe(NearMissVerdict(mutant=mm[DROP_HYP], reason=EQ_NA, n_commands=2))
    st.observe(NearMissVerdict(mutant=mm[WEAKEN_HYP], reason=PROVABLE, n_commands=2))
    d = st.as_dict()
    assert d["attempted"] == 3 and d["accepted"] == 2
    assert d["reject_frac"] == pytest.approx(1 / 3, abs=1e-4)
    assert d["by_op"][WEAKEN_HYP]["yield"] == 0.0
    assert d["by_op"][RELATION]["yield"] == 1.0
    assert d["by_reason"][PROVABLE] == 1


def test_eq_na_is_an_accepting_reason_and_is_counted_separately():
    """Two sides rather than three is a fact about the bank, not a rounding of `ok`."""
    m = ops(DIV_LT, "div_lt_div_of_pos_left")[DROP_HYP]
    assert NearMissVerdict(mutant=m, reason=EQ_NA).accepted
    assert not NearMissVerdict(mutant=m, reason=PROVABLE).accepted


def test_per_example_availability_counts_the_examples_that_have_no_dependencies():
    """A near-miss is a mutation of a true dependency, so an example with none has none however
    large the bank grows — and 25.8% of mathlib theorems have none [m]. Excluding them would report
    the availability of a corpus that does not exist."""
    bank = {"p1": ["a", "b"], "p2": ["c"]}
    deps = {"t1": ["p1", "p2"], "t2": ["p1"], "t3": [], "t4": ["unknown"]}
    got = per_example_availability(deps, bank)
    assert got["n_examples"] == 4
    assert got["mean"] == pytest.approx(5 / 4)
    assert got["zero_dep_frac"] == 0.25
    assert got["frac_with_none"] == 0.5                 # t3 has no deps, t4's dep has no mutants
    assert got["mean_with_deps"] == pytest.approx(5 / 3, abs=1e-4)


# ── the WR-41 contract: every artifact row carries a terminal reason code ────────────────────────

def test_the_reason_code_set_is_closed_and_the_accepting_codes_are_inside_it():
    from scmd.data.nearmiss import (ACCEPTING, CONTEXT_FAILED, EQUIVALENT, ILL_FORMED, NAME_TAKEN,
                                    REASON_CODES, REPL_ERROR)
    assert REASON_CODES == {OK, EQ_NA, ILL_FORMED, PROVABLE, EQUIVALENT, NAME_TAKEN, REPL_ERROR,
                            CONTEXT_FAILED}
    assert ACCEPTING < REASON_CODES
    assert CONTEXT_FAILED not in ACCEPTING


def test_terminal_reason_grandfathers_exactly_the_two_legacy_shapes_and_raises_on_payloads():
    """The shipped bank's 941 context rows carry `context: <raw payload>` and its exception path
    wrote `repl-error: <ExcName>` (0 rows). Those re-derive; anything else raises, so an outcome
    the histogram cannot name is a red test instead of a silent exclusion — WR-41's 225,012
    published candidates were quietly a 225,953-row artifact."""
    from scmd.data.nearmiss import CONTEXT_FAILED, REASON_CODES, REPL_ERROR, terminal_reason
    for code in REASON_CODES:
        assert terminal_reason(code) == code
    assert terminal_reason(
        "context: [{'severity': 'error', 'data': 'unexpected identifier; expected command'}]"
    ) == CONTEXT_FAILED
    assert terminal_reason("repl-error: TimeoutError") == REPL_ERROR
    with pytest.raises(ValueError, match="unclassifiable"):
        terminal_reason("unexpected identifier; expected command")
    with pytest.raises(ValueError, match="unclassifiable"):
        terminal_reason("")


def test_a_verdict_cannot_carry_a_payload_as_its_reason():
    """`reason` is a code and prose goes in `detail` — asserted at construction, so a future
    driver cannot reintroduce the unlabelled bucket through the typed path."""
    m = ops(SUCC_LE, "Nat.succ_le_iff")[RELATION]
    with pytest.raises(AssertionError):
        NearMissVerdict(mutant=m, reason="context: boom")


def test_observe_record_classifies_coded_and_legacy_context_rows_alike_and_raises_on_junk():
    """The pass's figures are a pure function of the JSONL, so the classification must hold for
    the shipped bank's legacy rows AND for rows a fixed driver writes — and refuse anything else."""
    from scmd.data.nearmiss import CONTEXT_FAILED, NearMissStats, observe_record
    st = NearMissStats()
    observe_record(st, {"n_premises": 3, "mutants": [
        {"premise": "a", "op": RELATION, "name": "a'", "accepted": True, "reason": OK,
         "n_commands": 3, "elapsed_s": 1.0, "slot_text": "a' : X"},
        {"premise": "b", "reason": "context: boom", "context_failed": True},
        {"premise": "c", "reason": CONTEXT_FAILED, "detail": "boom", "context_failed": True},
    ]})
    d = st.as_dict()
    assert d["attempted"] == 1 and d["n_context_failed"] == 2
    assert d["n_rows"] == 3, "the artifact's full row count, beside the candidate denominator"
    assert CONTEXT_FAILED not in d["by_reason"], "context rows sit beside, not among, candidates"
    with pytest.raises(ValueError, match="unclassifiable"):
        observe_record(NearMissStats(), {"n_premises": 1, "mutants": [
            {"premise": "d", "reason": "unexpected identifier; expected command"}]})
