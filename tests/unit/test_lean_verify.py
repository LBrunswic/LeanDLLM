"""The two-stage verifier, and the environment cache underneath it.

The verdict has two independent halves and the dangerous combination is `correct ∧ ¬admissible` — a
proof that typechecks by reaching past `BASE`. That is not a crash; it is a score that is quietly
too high, and §9's whole argument rests on it not happening. So most of what is below is about
admissibility rather than about correctness, which the elaborator decides on its own.

`EnvCache` is tested against a fake session because what can go wrong with it is bookkeeping: a
stale env id, an evicted entry silently returning the wrong environment, a failed header that gets
cached as if it had worked.
"""

from __future__ import annotations

import pytest

from scmd.lean.ambient import NameUniverse
from scmd.lean.env_cache import MATHLIB_LEAN_OPTIONS, EnvCache, declaration_context
from scmd.lean.repl import ReplOutcome, ReplResult
from scmd.lean.verify import (ERROR, INADMISSIBLE, INCORRECT, OK, SORRY, Target, admissibility,
                              strip_attributes, verify)

ROWS = [
    ("le_trans", "Mathlib.Order.Defs.PartialOrder", "t"),
    ("add_comm", "Mathlib.Algebra.Group.Defs", "t"),
    ("Finset.card_le_card", "Mathlib.Data.Finset.Card", "t"),
    ("Finset.card_pos", "Mathlib.Data.Finset.Card", "t"),
    ("Nat.le_add_right", "Init.Data.Nat.Basic", "t"),
    ("Nat", "Init.Prelude", "."),
]


@pytest.fixture
def u() -> NameUniverse:
    return NameUniverse.from_rows(ROWS)


@pytest.fixture
def target() -> Target:
    return Target(full_name="Finset.my_thm", source_name="my_thm", module="Mathlib.Data.Finset.X",
                  stmt_source="theorem my_thm (s t : Finset Nat) (h : s ⊆ t) : s.card ≤ t.card",
                  header="import Mathlib.Data.Finset.Card\n")


# ══ rendering ════════════════════════════════════════════════════════════════════════════════════
def test_render_renames_the_target_so_a_proof_cannot_cite_itself(target):
    code = target.render("by exact Finset.card_le_card h")
    assert "scmd_target" in code
    assert "my_thm" not in code
    assert code.endswith(":= by exact Finset.card_le_card h")


def test_render_re_emits_the_declaration_prefix(target):
    """S2 kept `prefix_source` for exactly this: a proof needing `set_option maxHeartbeats 400000 in`
    does not verify without it, and the failure looks like a bad proof rather than a lost string."""
    t = Target(**{**target.__dict__, "prefix_source": "set_option maxHeartbeats 400000 in"})
    code = t.render("by simp")
    assert code.startswith("set_option maxHeartbeats 400000 in\n")
    assert code.rstrip().endswith(":= by simp")


def test_render_leaves_the_statement_otherwise_byte_identical(target):
    code = target.render("by simp")
    stmt = code.split(" := ")[0]
    assert stmt == target.stmt_source.replace("my_thm", "scmd_target")


def test_render_re_emits_the_separator_the_source_used(target):
    """`:=` is not the only way a value attaches to a signature. An equation-compiler alternative and
    a structure-instance field end in `=>`, a piped value ends in `<|`, and inserting `:=` after any
    of them gives `=> := by …`, which Lean rejects as `unexpected token ':='`."""
    t = Target(**{**target.__dict__,
                  "stmt_source": "theorem my_thm : ∀ n, P n\n  | 0 => trivial\n  | n + 1 =>",
                  "value_sep": "\n    "})
    code = t.render("by simp")
    assert code.endswith("| n + 1 =>\n    by simp")
    assert " := " not in code


def test_render_strips_attributes_so_to_additive_cannot_break_the_rename(target):
    """`@[to_additive]` derives a name from the multiplicative one; `scmd_target` has none, so Lean
    errors with "the generated translated name equals the original name". 41 of 200 gold statements
    carry it, and an attribute says nothing about whether a proof is correct."""
    t = Target(**{**target.__dict__,
                  "stmt_source": "@[to_additive (attr := simp)]\n" + target.stmt_source})
    code = t.render("by simp")
    assert "to_additive" not in code
    assert code.startswith("theorem scmd_target")


def test_attribute_stripping_survives_a_doc_comment_inside_the_attribute():
    """`Mathlib/Algebra/Group/Action/Pi.lean` writes `@[to_additive /-- … -/]`. A non-nesting scan
    stops at the `]` inside the prose and leaves half an attribute behind."""
    s = strip_attributes("/-- outer -/\n@[to_additive /-- inner ] bracket -/]\nlemma f : True")
    assert s == "lemma f : True"


def test_attribute_stripping_leaves_an_unattributed_statement_alone():
    assert strip_attributes("theorem f : True") == "theorem f : True"


# ══ stage 1 admissibility ════════════════════════════════════════════════════════════════════════
def test_a_premise_outside_base_is_rejected(target, u):
    ok, outside = admissibility("by exact Finset.card_pos h", target, ["Finset.card_le_card"], u)
    assert not ok and outside == ("Finset.card_pos",)


def test_a_premise_inside_base_is_admitted(target, u):
    ok, outside = admissibility("by exact Finset.card_le_card h", target,
                                ["Finset.card_le_card"], u)
    assert ok and outside == ()


def test_ambient_constants_never_need_to_be_in_base(target, u):
    """`A` is free by §3's definition; requiring core lemmas in `BASE` would make K=64 meaningless."""
    ok, outside = admissibility("by exact Nat.le_add_right n k", target, [], u)
    assert ok and outside == ()


def test_local_hypotheses_are_not_library_references(target, u):
    ok, outside = admissibility("by\n  intro h\n  exact h", target, [], u)
    assert ok and outside == ()


def test_dot_notation_on_a_local_is_not_a_library_reference(target, u):
    """This MUST agree with `deps.py`, which excludes it from `BASE` — otherwise every gold proof
    using dot notation is scored inadmissible against its own gold `BASE`."""
    ok, outside = admissibility("by exact h.card_le_card", target, [], u)
    assert ok and outside == ()


def test_an_empty_base_rejects_any_premise(target, u):
    ok, outside = admissibility("by exact le_trans a b", target, [], u)
    assert not ok and outside == ("le_trans",)


def test_a_projection_on_a_term_is_not_a_library_reference(target, u):
    """`(f x).symm` is the same rule as `h.symm`, with a term where the local was. The parser emits
    no `ident` node; the lexer must not either, or a correct proof is rejected without a REPL."""
    ok, outside = admissibility("by exact (Finset.card_le_card h).symm", target,
                                ["Finset.card_le_card"], u)
    assert ok and outside == ()


def test_stage_1_defers_on_an_ambiguous_name_instead_of_guessing(u):
    """`pow_mem` inside `namespace Submonoid` matches two real constants. Stage 2 has the
    elaborator's `usedConstants` and knows which; stage 1 does not, so it must not reject.

    Measured: with the longest-prefix rule alone, stage 1 chose `Submonoid.pow_mem`, `deps.py` had
    recorded root `pow_mem`, and the human proof failed the oracle against its own gold `BASE`.
    """
    amb = NameUniverse.from_rows(ROWS + [("pow_mem", "Mathlib.Algebra.Group.Submonoid.Basic", "t"),
                                         ("Submonoid.pow_mem", "Mathlib.Algebra.Group.Sub", "t")])
    t = Target(full_name="Submonoid.my_thm", source_name="my_thm", module="Mathlib.Algebra.X",
               stmt_source="theorem my_thm : True", header="import Mathlib\n")
    ok, outside = admissibility("by exact pow_mem h _", t, ["pow_mem"], amb)
    assert ok and outside == (), "an ambiguous name must be left to the elaborator"


# ══ the five-case matrix ═════════════════════════════════════════════════════════════════════════
class FakeSession:
    """Returns a scripted reply. `infotree` is empty so `verify` falls back to its lexer."""

    def __init__(self, *, errors=(), sorries=(), ok=True, outcome=ReplOutcome.CLEAN):
        self._reply = ReplResult(
            ok=ok, outcome=(ReplOutcome.ERROR if errors else outcome),
            raw={"env": 1, "messages": list(errors), "sorries": list(sorries), "infotree": []})
        self.calls: list[str] = []

    def run(self, code, *, env=None, infotree=None, timeout_s=None, **kw):
        self.calls.append(code)
        return self._reply

    def header_env(self, header, *, timeout_s=None):
        return ReplResult(ok=True, outcome=ReplOutcome.CLEAN, raw={"env": 7, "messages": []})


def _cache(session):
    return EnvCache(session, max_envs=4)


def test_case_1_gold_proof_with_gold_base_verifies(target, u):
    s = FakeSession()
    v = verify("by exact Finset.card_le_card h", target, ["Finset.card_le_card"],
               session=s, cache=_cache(s), universe=u)
    assert v.status == OK and v.admissible and v.correct and v.verified


def test_case_2_a_proof_the_elaborator_rejects_is_incorrect(target, u):
    s = FakeSession(errors=[{"severity": "error", "data": "unsolved goals", "pos": {"line": 1}}])
    v = verify("by exact Finset.card_le_card h", target, ["Finset.card_le_card"],
               session=s, cache=_cache(s), universe=u)
    assert v.status == INCORRECT and v.admissible and not v.correct and not v.verified


def test_case_3_a_proof_citing_outside_base_is_inadmissible_without_the_repl(target, u):
    """The whole point of stage 1: no REPL call is made at all."""
    s = FakeSession()
    v = verify("by exact Finset.card_pos h", target, ["Finset.card_le_card"],
               session=s, cache=_cache(s), universe=u)
    assert v.status == INADMISSIBLE and not v.verified
    assert v.decided_at == "stage1"
    assert s.calls == []


def test_case_4_a_sorry_is_never_a_success(target, u):
    s = FakeSession(sorries=[{"pos": {"line": 1, "column": 0}, "goal": "s.card ≤ t.card"}])
    v = verify("by sorry", target, [], session=s, cache=_cache(s), universe=u)
    assert v.status == SORRY and v.n_sorries == 1 and not v.correct and not v.verified


def test_case_5_a_repl_failure_is_an_error_not_a_verdict(target, u):
    """A timeout is a fact about the infrastructure. Reporting it as `incorrect` would silently
    convert our own flakiness into a lower pass@k."""
    s = FakeSession(ok=False, outcome=ReplOutcome.TIMEOUT)
    v = verify("by exact Finset.card_le_card h", target, ["Finset.card_le_card"],
               session=s, cache=_cache(s), universe=u)
    assert v.status == ERROR and not v.verified


def test_stage1_changes_the_cost_of_a_verdict_and_never_its_content(target, u):
    """`skip_stage1` exists so this can be asserted rather than assumed."""
    for proof, base in [("by exact Finset.card_pos h", ["Finset.card_le_card"]),
                        ("by exact Finset.card_le_card h", ["Finset.card_le_card"]),
                        ("by exact le_trans a b", [])]:
        s1, s2 = FakeSession(), FakeSession()
        a = verify(proof, target, base, session=s1, cache=_cache(s1), universe=u)
        b = verify(proof, target, base, session=s2, cache=_cache(s2), universe=u,
                   skip_stage1=True)
        assert a.admissible == b.admissible, proof
        assert a.verified == b.verified, proof


def test_a_verdict_carries_the_names_that_justify_it(target, u):
    s = FakeSession()
    v = verify("by exact Finset.card_pos (le_trans a b)", target, [],
               session=s, cache=_cache(s), universe=u)
    assert set(v.outside_base) == {"Finset.card_pos", "le_trans"}


# ══ env_cache ════════════════════════════════════════════════════════════════════════════════════
_SRC = ("public import Mathlib.Data.Finset.Card\npublic import Mathlib.Order.Basic\n\n"
        "open Finset\n\nnamespace Foo\n\nvariable {α : Type*}\n\n"
        "theorem before : True := trivial\n\n"
        "theorem target : True := trivial\n")


def test_a_declarations_context_is_everything_above_it():
    ctx = declaration_context(_SRC, _SRC.index("theorem target"))
    assert "open Finset" in ctx and "namespace Foo" in ctx and "variable {α : Type*}" in ctx
    assert "theorem before" in ctx, "an earlier declaration may be a legitimate premise"
    assert "theorem target" not in ctx, "the target must never be in its own environment"


def test_the_context_carries_mathlibs_lean_options():
    """The REPL reads a file, not a lake target, so `leanOptions` are ours to re-apply. Without
    `autoImplicit false` an unknown identifier becomes a bound variable and a bad proof verifies."""
    ctx = declaration_context(_SRC, _SRC.index("theorem target"))
    assert MATHLIB_LEAN_OPTIONS in ctx


def test_the_options_go_after_the_last_import():
    """`set_option` before an `import` is a syntax error, and mathlib v4.31.0's module system writes
    `public import` — keying on the line's first token put the options above 4,763 of them."""
    ctx = declaration_context(_SRC, _SRC.index("theorem target"))
    assert ctx.index("Mathlib.Order.Basic") < ctx.index("set_option autoImplicit false")
    assert ctx.index("set_option autoImplicit false") < ctx.index("open Finset")


def test_a_declaration_at_the_top_of_a_file_still_gets_its_imports():
    src = "import Mathlib\n\ntheorem foo : True := trivial\n"
    ctx = declaration_context(src, src.index("theorem foo"))
    assert ctx.startswith("import Mathlib\n")
    assert MATHLIB_LEAN_OPTIONS in ctx and "theorem foo" not in ctx


class CountingSession:
    def __init__(self, *, fail_on=(), errors_on=()):
        self.n = 0
        self.headers: list[str] = []
        self._fail_on = set(fail_on)
        self._errors_on = set(errors_on)

    def header_env(self, header, *, timeout_s=None):
        self.headers.append(header)
        if header in self._fail_on:
            return ReplResult(ok=False, outcome=ReplOutcome.ERROR, raw={}, error="boom")
        if header in self._errors_on:
            return ReplResult(ok=True, outcome=ReplOutcome.CLEAN,
                              raw={"env": 1, "messages": [{"severity": "error", "data": "no import"}]})
        self.n += 1
        return ReplResult(ok=True, outcome=ReplOutcome.CLEAN, raw={"env": self.n, "messages": []})


def test_the_same_header_is_elaborated_once():
    s = CountingSession()
    c = EnvCache(s, max_envs=4)
    assert c.env_for("import Mathlib\n") == 1
    assert c.env_for("import Mathlib\n") == 1
    assert len(s.headers) == 1
    assert c.stats.hits == 1 and c.stats.misses == 1


def test_headers_differing_only_in_trailing_whitespace_are_one_environment():
    s = CountingSession()
    c = EnvCache(s, max_envs=4)
    assert c.env_for("import Mathlib   \nopen Nat\n") == c.env_for("import Mathlib\nopen Nat")
    assert len(s.headers) == 1


def test_different_headers_get_different_environments():
    s = CountingSession()
    c = EnvCache(s, max_envs=4)
    assert c.env_for("import A\n") != c.env_for("import B\n")


def test_eviction_is_least_recently_used_and_counted():
    s = CountingSession()
    c = EnvCache(s, max_envs=2)
    c.env_for("import A\n")
    c.env_for("import B\n")
    c.env_for("import A\n")            # A is now the most recent, so B is the eviction candidate
    c.env_for("import C\n")
    assert len(c) == 2
    assert c.stats.evictions == 1
    c.env_for("import B\n")            # rebuilt
    assert c.stats.misses == 4


def test_a_failed_header_raises_and_is_not_cached():
    """Caching a failure would verify every later candidate against a broken environment."""
    s = CountingSession(fail_on={"import Nope\n"})
    c = EnvCache(s, max_envs=4)
    with pytest.raises(RuntimeError, match="header env failed"):
        c.env_for("import Nope\n")
    assert len(c) == 0
    assert c.stats.failures == 1


def test_a_header_that_reports_errors_is_refused():
    """A partially elaborated environment turns a missing import into `the model wrote a bad proof`."""
    s = CountingSession(errors_on={"import Broken\n"})
    c = EnvCache(s, max_envs=4)
    with pytest.raises(RuntimeError, match="reported errors"):
        c.env_for("import Broken\n")
    assert len(c) == 0


def test_the_field_head_rule_is_on_and_the_three_conditions_that_turned_it_on_still_hold():
    """GAP-M1-006's repair is LIVE since S32, and what this pins is the WARRANT, not the boolean.

    The predecessor asserted `is False` and said: *"If this assertion ever fails, the flip happened
    — and the commit that did it owes GAP-M1-006 closed, GAP-RUNS-009's pre-flight re-run over the
    committed draw, and the floor re-derived."* All three were paid at S32; this is the same test
    turned around, and it keeps asserting the conditions rather than only the value, because a bare
    `is True` would let the reasons rot silently.

    The flip changes what any pass@k counts, so it was only ever safe between two corpora:

      1. R4 is RETIRED (2026-08-11), so there is no matched pair left to unmatch. The original pin
         was `[S17]`'s two-arms-one-verifier rule and its subject no longer exists.
      2. The successor condition — a post-S21 commit — is met; corpus_v3 froze at `fe2ef82`.
      3. corpus_v4 is the first corpus built under it, which is the moment at which it costs no
         comparison.

    Condition 1 is the one a later change could quietly break, so it is asserted from the gate file
    rather than trusted: if `[S17]`'s retirement block ever leaves `config/gates.toml`, this test
    goes red and the flip has to be re-argued.
    """
    import pathlib

    from scmd.lean import verify as V

    assert V.FIELD_HEAD_RULE is True
    gates = pathlib.Path(__file__).resolve().parents[2] / "config" / "gates.toml"
    assert "RETIRED AS MIS-SPECIFIED" in gates.read_text(), \
        ("`[S17]`'s retirement is condition 1 of three, and it is what makes flipping this rule "
         "free of a matched-pair cost. If the retirement is gone, so is the warrant.")


def test_the_field_head_span_finds_the_label_and_refuses_term_and_tactic_heads(monkeypatch):
    """The rule's own predicate, pinned independently of whether it is switched on.

    The keyword list is the part that was measured wrong first: without it the rule eats
    `let x := e` and `have h := e`, which read the shape's corpus rate as 16.63% against the
    corrected 11.22%. `where` in the statement is required — that condition is the difference
    between 14 rows and 371 rows of `deps_removed_floor`.
    """
    from scmd.lean import verify as V

    monkeypatch.setattr(V, "FIELD_HEAD_RULE", True)
    stmt = "instance foo : C Nat where\n  fld"
    assert V._field_head_span("fld f := f.le", stmt) == (0, 3)
    assert V._field_head_span("fld := f.le", stmt) == (0, 3)
    for term_or_tactic in ("let x := e", "have h := e", "by\n  exact h", "⟨fun x => x⟩",
                           "{ toFun := f }", "exact foo"):
        assert V._field_head_span(term_or_tactic, stmt) is None, term_or_tactic
    # A declaration that is not `where`-style never triggers it, however the proof reads.
    assert V._field_head_span("fld f := f.le", "theorem t : True") is None


def test_the_field_head_rule_admits_the_proof_it_was_written_for(u, monkeypatch):
    """With the rule ON, the mechanism GAP-RUNS-009's pre-flight measured is gone.

    This is the evidence that the inert switch is a working fix rather than a placeholder — the
    same assertion the xfail below makes against the shipped default.
    """
    from scmd.lean import verify as V

    monkeypatch.setattr(V, "FIELD_HEAD_RULE", True)
    t = Target(full_name="Finset.instMyClass", source_name="instMyClass",
               module="Mathlib.Data.Finset.X",
               stmt_source="instance instMyClass : MyClass Nat where\n  card_le_card",
               header="import Mathlib.Data.Finset.Card\n")
    ok, outside = admissibility("card_le_card f := f.le", t, [], u)
    assert ok and outside == (), f"the rule is on and stage 1 still challenged: {outside}"


def test_a_where_clause_field_head_is_not_a_term_reference(u):
    """GAP-M1-006, measured by the GAP-RUNS-009 pre-flight (2026-08-07, laptop, 67 targets).

    `deps_one` resolves atoms from the INFOTREE (`ident_atoms`, `kind == "TermInfo"`), and a field
    label produces no `TermInfo` node — so the extraction correctly returns `deps: []` here. Stage 1
    resolves atoms from the LEXER, where the label is just another identifier, so it challenges a
    name the proof never used as a term. `_resolve` is not the divergence — there is one resolver,
    deliberately; the ATOMS are. That is GAP-M4-001's mechanism at a third consumer.

    `_challengeable` is the site and it already does exactly this for the neighbouring case: a
    single word at a TACTIC head is deferred because "a keyword-position word is not justification",
    after three gold proofs scored inadmissible against their own BASE at [S15]. A field head is the
    same failure of justification — and it is NOT covered by `tactic_mode`, because a `where` field
    body is a term, so `_challengeable` returns every atom.

    `scmd.tok.align._is_binding_before_assign` does not cover it either: it anchors on `(`/`{`/`,`
    immediately before and `:=` immediately after, and a field head has neither (it opens the text,
    and its parameters sit between the name and the `:=`).

    WHY IT SURFACED ONLY NOW. The shape is 0.39% of the `parsed_pairs` population (720 rows) and
    **11.22% of the 14,025-block instance population (1,573 rows)** [m] hyperlolipop over the
    bit-exact $data copy — 29x — because a `theorem`'s proof is never a structure-field body. The
    pre-flight drew 33 `where`-statement targets and 2 failed, both this mechanism, against 34/34 on
    the non-`where` stratum.

    WRITTEN AND MEASURED 2026-08-07, INERT UNTIL S32, LIVE NOW. This test carried
    `xfail(strict=True)` for that whole period, which is the mechanism working: the flip turned it
    XPASS, the suite went red, and the ledger entry had to move in the same commit. The marker is
    removed here rather than the test — the assertion is the same one, and it is now a guard against
    regression instead of a record of a gap.

    The flip's three conditions and its price are in `verify.FIELD_HEAD_RULE`'s own comment and in
    `test_the_field_head_rule_is_on_and_the_three_conditions_that_turned_it_on_still_hold`. The
    short version: R4's retirement removed the matched pair this was pinned for, and corpus_v4 is
    the first corpus built under the rule, which is the only moment at which it costs no
    comparison. What follows is why the flip is cheap.

    Making stage 1 more
    permissive can only lower `deps_removed_floor` — a row whose only challengeable atom was its
    field head becomes admissible with an emptied `BASE` — which is why GAP-RUNS-008's corrected
    clause refuses that move blind. `tools/measure/field_head_floor.py` priced it over all 135,699
    eligible rows of corpus_v2: the shipped floor is **0.907582** (independently reproducing the
    0.9076 that clause recorded), and the rule as shipped here costs **14 rows -> 0.907479,
    Δ −0.000103**. The wider variant that keys only on the proof text costs 371 rows (Δ −0.002734)
    and fixes nothing extra, so `where` in the statement is REQUIRED — a measured condition, not a
    stylistic one. For scale, the non-theorem filter that clause refused moved 7,123 rows.

    `deps_removed_floor` is also NOT a `gates.toml` threshold — no such key exists. It is reported
    by the R4 gate as `floor_wiring` and the criterion behind it is prose in
    `plan/P7-eval/objective.md` ("`admissible = False` on **every** candidate"), which the shipped
    0.9076 already does not meet. An earlier edition of this docstring called it "R1's
    pre-registered bound"; that was wrong, and the correction matters because it is the difference
    between a threshold move and a reported figure moving in its fourth decimal.
    """
    t = Target(full_name="Finset.instMyClass", source_name="instMyClass",
               module="Mathlib.Data.Finset.X",
               stmt_source="instance instMyClass : MyClass Nat where\n  card_le_card",
               header="import Mathlib.Data.Finset.Card\n")
    # The `where` field body, exactly as S2 records it: `<field> <args> := <value>`. The value cites
    # nothing outside `BASE`; the only offending atom is the field LABEL that opens the text.
    ok, outside = admissibility("card_le_card f := f.le", t, [], u)
    assert ok and outside == (), f"stage 1 challenged the field label: {outside}"
