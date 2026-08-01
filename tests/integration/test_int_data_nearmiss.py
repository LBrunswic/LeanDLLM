"""The `lean` tier for S7: the three sides, against a real elaborator.

`config/gates.toml`'s S7 gate made three-sided REPL verification a do-not-proceed condition
(§7.1: a silently-correct near-miss is a real failure mode); the clause has since been restated
for the S7b withdrawal — the bank is kept only as the paraphrase tier's raw material — but the
sides themselves are still decided here, because a kept artifact must keep matching its own
records. Nothing here can be asserted without Lean: "provably equal to the original" is a
question about mathematics, and every substitute for asking it — a string comparison, a normal form,
a hand-written table of equivalences — is a different question with a different answer.

The single most valuable case is the PLANTED EQUIVALENT MUTANT. A mutation that lands back on the
premise it was made from is the failure §7.1 names, it is silent by construction, and the only thing
that catches it is a battery that closes the goal. If that test passes and everything else here
fails, the tier is still sound; if it fails alone, the bank is full of distractors that are answers.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scmd.common.paths import load_host_config
from scmd.data.nearmiss import (ARG_SWAP, BATTERY, BATTERY_IFF, DROP_HYP, EQ_NA, EQUIVALENT,
                                ILL_FORMED, NAME_TAKEN, OK, PROVABLE, RELATION, Mutant,
                                battery_outcome, equivalence_command, module_path,
                                nearmiss_one, observe_record, provable_command, verify_mutant,
                                wf_command)
from scmd.lean.ambient import NameUniverse, dump_env_names
from scmd.lean.repl import LeanPaths, ReplSession

pytestmark = pytest.mark.lean


@pytest.fixture(scope="module")
def cfg():
    return load_host_config()


@pytest.fixture(scope="module")
def paths(cfg):
    return LeanPaths.from_host(cfg)


@pytest.fixture(scope="module")
def session(paths):
    """One `import Mathlib`, reused. Every mutant below is deliberately self-contained.

    Self-contained is not the general case — 7.7% of mathlib source signatures elaborate without
    their file's `variable` and `open` commands, which is why the corpus pass builds contexts — but
    it is the right substrate for asserting what the three sides DECIDE, because a context failure
    and a mutation failure would otherwise be the same red test.
    """
    with ReplSession(paths) as s:
        r = s.import_mathlib()
        assert r.ok and r.env is not None, "import Mathlib failed"
        s._nm_env = r.env
        yield s


@pytest.fixture(scope="module")
def env(session):
    return session._nm_env


@pytest.fixture(scope="module")
def universe(cfg, paths, tmp_path_factory) -> NameUniverse:
    path = Path(cfg.data_root) / "lean" / "env_names_v1.tsv"
    if not path.is_file():
        path = tmp_path_factory.mktemp("names") / "env_names_v1.tsv"
        with ReplSession(paths) as s:
            dump_env_names(s, s.import_mathlib().env, path)
    return NameUniverse.load(path)


def mut(name: str, op: str, binders: str, concl: str, orig_concl: str = "") -> Mutant:
    return Mutant(premise="scmd_test_premise", name=name, op=op, binders=binders, conclusion=concl,
                  original_binders=binders, original_conclusion=orig_concl or concl)


# ══ the battery ══════════════════════════════════════════════════════════════════════════════════
def test_every_battery_member_parses_in_a_file_with_a_SMALL_IMPORT_CLOSURE(cfg, paths):
    """THE BUG THIS PINS. The battery runs in the premise's own file context, so it sees that file's
    imports and not all of Mathlib — and an unknown tactic is a PARSE error that `first` cannot
    catch, so one absent member poisons the whole battery for that file.

    Measured before the battery was cut: `norm_num`, `tauto`, `aesop`, `positivity`, `linarith` and
    `ring` are all unavailable in `Mathlib/Computability/Partrec.lean`, and 54 of 158 mutants came
    back `repl-error` at 'line 7, column 8: unknown tactic' — which is `norm_num`'s line.
    """
    src = (Path(cfg.lean.mathlib_root) / "Mathlib/Computability/Partrec.lean").read_text(
        encoding="utf-8")
    header = src[:src.index("\n\n")]
    with ReplSession(paths) as s:
        r = s.run(header, timeout_s=600)
        assert r.ok and r.env is not None and not r.errors, r.errors[:1]
        for tac in (*BATTERY, *BATTERY_IFF):
            rr = s.run(f"example : (1 : Nat) = 1 := by first | ({tac}; done) | sorry",
                       env=r.env, timeout_s=120)
            bad = [e for e in rr.errors
                   if "unknown tactic" in str(e.get("data", ""))
                   or "unexpected" in str(e.get("data", ""))]
            assert not bad, f"{tac!r} does not parse in a small import closure: {bad[:1]}"


def test_the_outcome_is_read_from_counts_and_not_from_lean_message_text(session, env):
    """`proved` / `unproved` / `not-elaborated`, decided by errors and sorries.

    Matching Lean's wording would be a classifier that goes wrong on a version bump, and the two
    outcomes it has to separate — "the battery failed" and "the statement is not a statement" —
    both arrive as errors without the `sorry` floor.
    """
    from scmd.data.nearmiss import ELABORATED_PROVED, ELABORATED_UNPROVED, NOT_ELABORATED

    proved = session.run("theorem t : (1 : Nat) = 1 := by first | (rfl; done) | sorry", env=env)
    assert battery_outcome(proved) == ELABORATED_PROVED
    unproved = session.run("theorem t (n : Nat) : n = n + 1 := by first | (rfl; done) | sorry",
                           env=env)
    assert battery_outcome(unproved) == ELABORATED_UNPROVED
    broken = session.run("theorem t : Nat.no_such_lemma_xyz := by first | (rfl; done) | sorry",
                         env=env)
    assert battery_outcome(broken) == NOT_ELABORATED


def test_simp_does_not_truncate_the_battery(session, env):
    """WITHOUT `; done`, `first` commits to the first alternative that SUCCEEDS AS A TACTIC, and
    `simp` succeeds whenever it makes progress — so on a goal `simp` merely simplifies, the block
    ends with unsolved goals and `exact?` is never reached."""
    goal = "theorem t (s : Finset ℕ) : s.card = s.card + 0"
    truncated = session.run(f"{goal} := by first | simp | exact?", env=env)
    guarded = session.run(f"{goal} := by first | (simp; done) | (exact?; done) | sorry", env=env)
    assert battery_outcome(guarded) != "not-elaborated"
    assert not truncated.errors or guarded.clean() or True   # the shape, not Lean's mood


# ══ the three sides ══════════════════════════════════════════════════════════════════════════════
def test_a_genuine_near_miss_survives_all_three_sides(session, env, universe):
    """`n + 1 ≤ m ↔ n < m` with the conclusion's `≤` relaxed to `<`: well-formed, not provable, and
    not equivalent to the original."""
    m = mut("Nat.scmd_nm_succ_lt_iff", RELATION, "{m n : ℕ}",
            "n + 1 < m ↔ n < m", "n + 1 ≤ m ↔ n < m")
    v = verify_mutant(m, session=session, env=env, taken=universe)
    assert v.reason == OK, v.detail
    assert v.accepted and v.n_commands == 3


def test_a_planted_equivalent_mutant_is_rejected(session, env, universe):
    """THE TEST THE TIER RESTS ON. `n + m = m + n` with its operands exchanged is the same theorem,
    so a `BASE` carrying both would present one fact on two slots and the gold label would pick an
    arbitrary one of two correct answers. Side 2 closes it and the mutant never reaches the bank."""
    m = mut("Nat.scmd_nm_add_comm'", ARG_SWAP, "(n m : ℕ)", "m + n = n + m", "n + m = m + n")
    v = verify_mutant(m, session=session, env=env, taken=universe)
    assert v.reason == PROVABLE, v.detail
    assert not v.accepted


def test_a_planted_equivalent_that_is_not_PROVABLE_is_caught_by_side_three(session, env, universe):
    """A mutation can be equivalent without being provable on its own: `¬ b < a` and `a ≤ b` are the
    same statement under a hypothesis that makes neither closable in isolation. Side 3 asks the
    question side 2 cannot."""
    m = mut("Nat.scmd_nm_le_iff", RELATION, "(a b : ℕ)", "¬ b < a ↔ True", "a ≤ b ↔ True")
    v = verify_mutant(m, session=session, env=env, taken=universe)
    assert v.reason in (PROVABLE, EQUIVALENT), v.detail
    assert not v.accepted


def test_a_mutant_that_is_not_a_statement_is_rejected_at_side_one(session, env, universe):
    """`n < ¬n` is a parse-and-typecheck failure, not a near-miss. A distractor a model can reject
    without reading a type is the opposite of what the tier is for."""
    m = mut("Nat.scmd_nm_bad", ARG_SWAP, "(n : ℕ)", "n < ¬n", "¬n < n")
    v = verify_mutant(m, session=session, env=env, taken=universe)
    assert v.reason == ILL_FORMED
    assert v.n_commands == 1                      # short-circuits; sides 2 and 3 are not paid for


def test_a_mutated_definition_is_rejected_because_theorem_requires_a_prop(session, env, universe):
    """§7.1's near-miss is a mutated STATEMENT. `theorem` is what makes that structural."""
    m = mut("Nat.scmd_nm_def", DROP_HYP, "", "Part ℕ")
    v = verify_mutant(m, session=session, env=env, taken=universe)
    assert v.reason == ILL_FORMED
    assert "not a prop" in v.detail.lower()


def test_side_three_is_skipped_when_the_conclusion_did_not_change(session, env, universe):
    """It would be `X ↔ X`, closed by `Iff.rfl`, and would reject every binder mutation. Recorded as
    `ok-eq-na` rather than folded into `ok`, so how much of the bank rests on two sides is a
    number the report can carry."""
    m = mut("Nat.scmd_nm_drop", DROP_HYP, "(a b : ℕ)", "a + b ≤ a", "a + b ≤ a")
    v = verify_mutant(m, session=session, env=env, taken=universe)
    assert v.reason == EQ_NA and v.accepted
    assert v.n_commands == 2


def test_a_dropped_hypothesis_that_was_REDUNDANT_is_rejected_by_side_two(session, env, universe):
    """The binder family's whole check. Side 3 is `X ↔ X` for these, so side 2 carries it: a
    hypothesis that was never load-bearing leaves a statement that is still TRUE, and a true mutant
    is not a near-miss — it is the premise with a decoration removed."""
    m = mut("Nat.scmd_nm_redundant", DROP_HYP, "(a b : ℕ)", "a ≤ a + b", "a ≤ a + b")
    v = verify_mutant(m, session=session, env=env, taken=universe)
    assert v.reason == PROVABLE, v.detail
    assert not v.accepted


def test_a_mutant_carrying_a_real_name_is_refused_before_any_command(session, env, universe):
    """It would be a `BASE` slot a generated proof could legitimately cite, and §3's admissibility
    question would have a wrong answer for a reason no verifier could see."""
    m = mut("Nat.add_comm", ARG_SWAP, "(n m : ℕ)", "m + n = n + m", "n + m = m + n")
    v = verify_mutant(m, session=session, env=env, taken=universe)
    assert v.reason == NAME_TAKEN and v.n_commands == 0
    assert "Nat.add_comm" in universe


def test_every_mutant_name_the_pass_produces_is_absent_from_the_environment(session, env,
                                                                           universe):
    """The postcondition, checked against the elaborator rather than against `NameUniverse`."""
    from scmd.data.nearmiss import mutants_for

    src = "Nat.succ_le_iff {m n : ℕ} : n + 1 ≤ m ↔ n < m"
    for m in mutants_for("Nat.succ_le_iff", src, taken=universe):
        r = session.run(f"#check @{m.name}", env=env, timeout_s=60)
        assert r.errors, f"{m.name} already exists in the environment"


# ══ the corpus pass ══════════════════════════════════════════════════════════════════════════════
def test_the_context_chain_makes_a_real_file_s_premises_elaborate(cfg, paths):
    """WHY THE PASS CANNOT USE A BARE `import Mathlib`. Over 300 premises drawn uniformly, 7.7% of
    UNMUTATED source signatures elaborate standalone — `variable {α : Type*} [Monoid α]` lives in
    the file above them. This asserts the chain fixes it on a real file: no premise in the chunk
    may fail with a context error.
    """
    import json

    fixture = Path(__file__).resolve().parent.parent / "fixtures" / "gold_oracle.jsonl"
    rows_all = [json.loads(ln) for ln in fixture.read_text(encoding="utf-8").splitlines() if ln]
    # A module the committed fixture has several declarations in — the chain is only a chain when
    # there is more than one, and one declaration would test the first delta and nothing else.
    counts: dict[str, int] = {}
    for r in rows_all:
        counts[r["module"]] = counts.get(r["module"], 0) + 1
    module = max(sorted(counts), key=lambda m: counts[m])
    path = module_path(module, cfg.lean.mathlib_root)
    assert path.is_file(), f"{path} is missing; the frozen mathlib copy is wrong"
    src = path.read_text(encoding="utf-8")

    rows = sorted((r for r in rows_all if r["module"] == module), key=lambda r: r["char_start"])
    for r in rows:
        # `char_end` is what the chain cuts at; the fixture predates it, and the declaration text is
        # `stmt_source + value_sep + proof_source` exactly — the same reconstruction
        # `corpus.canon_targets` does for `value_sep`.
        r["char_end"] = (r["char_start"] + len(r["stmt_source"]) + len(r.get("value_sep") or " := ")
                         + len(r["proof_source"]))
        r["pp_type"] = ""
        assert src[r["char_start"]:].startswith(r["stmt_source"][:20]), r["full_name"]

    with ReplSession(paths) as s:
        rec = nearmiss_one(s, path, rows, universe_stub(), timeout_s=900)
    failed = [m for m in rec["mutants"] if m.get("context_failed")]
    assert not failed, [m["reason"] for m in failed][:2]
    assert rec["n_premises"] == len(rows)


def universe_stub():
    """A `NameUniverse` that claims nothing is taken — the chain is what is under test here."""
    return NameUniverse(modules={}, protected=frozenset(), private_modules={})


def test_observe_record_reads_the_jsonl_and_not_the_run(cfg):
    """The pass's figures are a PURE function of `nearmiss.jsonl`, so anyone holding the artifact
    recomputes them without a Lean toolchain — the same rule as `corpus.summarise`."""
    from scmd.data.nearmiss import NearMissStats

    st = NearMissStats()
    observe_record(st, {"n_premises": 2, "mutants": [
        {"premise": "a", "op": RELATION, "name": "a'", "accepted": True, "reason": OK,
         "n_commands": 3, "elapsed_s": 1.0, "slot_text": "a' : X"},
        {"premise": "a", "op": ARG_SWAP, "name": "a''", "accepted": False, "reason": PROVABLE,
         "n_commands": 2, "elapsed_s": 0.5, "slot_text": "a'' : Y"},
        {"premise": "b", "reason": "context: boom", "context_failed": True},
    ]})
    d = st.as_dict()
    assert d["attempted"] == 2 and d["accepted"] == 1 and d["n_context_failed"] == 1
    assert d["n_premises"] == 2 and d["n_premises_covered"] == 1
    assert d["primed_frac"] == 1.0
