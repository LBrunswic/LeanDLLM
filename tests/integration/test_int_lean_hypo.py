"""The `lean` tier for S7b: is a rendered premise really a binder type, and really THE binder type?

`config/gates.toml`'s S7b block makes it a do-not-proceed condition that "the rendering accepted for
a slot is not DEFEQ to the premise it claims to present, which is the failure a parse-only check
cannot see". This is where that is decided, and it cannot be decided anywhere else: "means the same
thing" is a question about Lean's definitional equality, and every substitute for asking it — a
string comparison, a token count, a regex — answers a different question.

The single most valuable case is `test_the_check_rejects_a_type_that_is_not_this_premises_type`.
Every other test here would still pass if `render_one` accepted any well-formed type at all, and a
`BASE` slot presenting a well-formed type that is not the premise is a slot the model is asked to
select on and the verifier will reject — the whole instance silently unprovable.
"""

from __future__ import annotations

import pytest

from scmd.common.paths import load_host_config
from scmd.lean.hypo import (HYP_BASE_OPTIONS, RUNGS, build_envs, drop_instance_names, joint_scope,
                            probe_command, render_chunk, render_one, universe_vars, _first_type)
from scmd.lean.repl import LeanPaths, ReplSession

pytestmark = pytest.mark.lean

#: Chosen so no two come from the same mathlib file — the joint check is about K FILES, not K names.
SPREAD = ["Nat.succ_le_iff", "mul_comm", "Finset.sum_congr", "List.map",
          "MeasureTheory.integral_add", "Set.mem_setOf_eq", "Polynomial.degree_mul"]


@pytest.fixture(scope="module")
def cfg():
    return load_host_config()


@pytest.fixture(scope="module")
def session(cfg):
    with ReplSession(LeanPaths.from_host(cfg)) as s:
        yield s


@pytest.fixture(scope="module")
def envs(session):
    e = build_envs(session)
    assert set(e) == set(RUNGS), f"a rung's option block did not apply: {sorted(set(RUNGS) - set(e))}"
    return e


# ── the claim the module rests on ────────────────────────────────────────────────────────────────

def test_the_root_scope_is_what_makes_a_printed_type_re_parse(session, envs):
    """S2 printed each type inside its own module's open namespaces, so `MeasureTheory.Lp` came out
    as `Lp` and resolves to nothing in a bare scope. Re-printing in the root scope is not a
    formatting choice — it is the fix, and `pp.fullNames` is not needed for it."""
    env = envs["root"]
    r = session.run("#check @MeasureTheory.Lp", env=env, timeout_s=120)
    ty = _first_type(r, "MeasureTheory.Lp")
    assert ty, "no #check reply"
    assert "MeasureTheory.Lp" in ty or "Lp" not in ty.split()
    got = session.run(probe_command(ty, "MeasureTheory.Lp"), env=env, timeout_s=120)
    assert got.ok and not got.errors, got.errors[:1]


def test_the_check_rejects_a_type_that_is_not_this_premises_type(session, envs):
    """The load-bearing test. `Nat.succ_le_iff`'s type is well-formed; it is not `mul_comm`'s."""
    env = envs["root"]
    ty = _first_type(session.run("#check @Nat.succ_le_iff", env=env, timeout_s=120),
                     "Nat.succ_le_iff")
    assert ty
    ok = session.run(probe_command(ty, "Nat.succ_le_iff"), env=env, timeout_s=120)
    assert ok.ok and not ok.errors
    bad = session.run(probe_command(ty, "mul_comm"), env=env, timeout_s=120)
    assert bad.errors, "a parse-only check would have accepted this"


def test_noncomputable_is_load_bearing_because_a_premise_may_be_a_def(session, envs):
    """A plain `example` COMPILES its body. 9 of the first 200 sampled premises failed on that
    alone — "consider marking it as 'noncomputable'" says nothing about the rendering."""
    env = envs["root"]
    name = "Polynomial.Chebyshev.C"
    ty = _first_type(session.run(f"#check @{name}", env=env, timeout_s=120), name)
    assert ty
    # The same command minus the modifier — universes still bound, so the only difference measured
    # is the one under test.
    plain = session.run(probe_command(ty, name).replace("noncomputable example", "example", 1),
                        env=env, timeout_s=120)
    assert plain.errors and "noncomputable" in str(plain.errors[0].get("data", ""))
    assert session.run(probe_command(ty, name), env=env, timeout_s=120).ok


# ── the ladder ───────────────────────────────────────────────────────────────────────────────────

def test_every_spread_premise_renders_and_the_first_rung_carries_most(session, envs):
    got = {n: render_one(session, envs, n)[0] for n in SPREAD}
    missing = [n for n, r in got.items() if r is None]
    assert not missing, missing
    assert sum(r.rung == "root" for r in got.values()) >= len(SPREAD) - 2


def test_a_rendering_that_needed_a_later_rung_still_elaborates(session, envs):
    """`FiniteDimensional.exists_is_basis_integral` prints `∃ s b, …` with the binder types omitted;
    they are not inferable once the statement stands alone, which is what `pp.funBinderTypes` fixes.
    Whichever rung wins, the accepted string must survive a fresh elaboration."""
    name = "FiniteDimensional.exists_is_basis_integral"
    r, err = render_one(session, envs, name)
    assert r is not None, err
    again = session.run(probe_command(r.hyp_type, name), env=envs[r.rung], timeout_s=120)
    assert again.ok and not again.errors, again.errors[:1]


def test_dropping_instance_names_does_not_change_what_elaborates(session, envs):
    """`[inst : C α]` and `[C α]` are the same binder. Measured over 107 premises with instance
    binders, the outcome changed for none — asserted here so a future option change cannot make it
    quietly false."""
    env = envs["root"]
    name = "Finset.sum_congr"
    ty = _first_type(session.run(f"#check @{name}", env=env, timeout_s=120), name)
    assert "[inst" in ty
    compact = drop_instance_names(ty)
    assert compact != ty
    assert session.run(probe_command(compact, name), env=env, timeout_s=120).ok


def test_an_accepted_rendering_never_carries_an_elision_or_a_dagger(session, envs):
    """`✝` is an inaccessible name and a DELIMITED `⋯` is an elided term. `render_premise` raises on
    both; nothing the ladder accepts should ever reach it."""
    from scmd.data.premise import HYP, render_premise

    rec = render_chunk(session, SPREAD, envs=envs)
    for row in rec["rows"]:
        render_premise("p", row["hyp_type"], style=HYP)


# ── K premises, one scope ────────────────────────────────────────────────────────────────────────

def test_k_premises_from_k_files_elaborate_in_one_scope(session, envs):
    """The check no earlier stage had to make: S7's bank needed one premise well-formed in its own
    file's context, hypothesis-style needs K from K different files well-formed in one."""
    rows = [render_one(session, envs, n)[0] for n in SPREAD]
    assert all(rows)
    base = session.run(HYP_BASE_OPTIONS, env=envs["root"], timeout_s=120)
    env = base.env or envs["root"]
    r = session.run(joint_scope([x.hyp_type for x in rows]), env=env, timeout_s=600)
    assert r.ok and not r.errors, r.errors[:1]


def test_two_slots_printing_the_same_universe_name_stay_two_universes(session, envs):
    """`renumber_universes` is a claim about Lean, not a fact about strings. Both of these print
    `Type u_1`; sharing one `universe u_1` would identify them, and the scope must not."""
    a = _first_type(session.run("#check @List.map", env=envs["root"], timeout_s=120), "List.map")
    b = _first_type(session.run("#check @Set.image", env=envs["root"], timeout_s=120), "Set.image")
    assert universe_vars(a) and universe_vars(b)
    src = joint_scope([a, b])
    assert "su_0_0" in src and "su_1_0" in src
    base = session.run(HYP_BASE_OPTIONS, env=envs["root"], timeout_s=120)
    r = session.run(src, env=(base.env or envs["root"]), timeout_s=600)
    assert r.ok and not r.errors, r.errors[:1]
