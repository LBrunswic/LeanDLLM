"""The `lean` tier for S3: real elaboration, real environments, the gold-proof oracle.

`config/gates.toml` sets `gold_oracle_min = 1.0`, and this is where that is decided. The oracle is
the single most valuable test in M1 because it is a JOINT assertion: 200 human proofs, each given
only the dependency set this repo extracted for it, must verify. A miss in `deps.py`, a disagreement
between `deps.py` and `verify.py` about what a library reference is, a dropped `set_option … in`
prefix, or a `render` the elaborator rejects — any one of those and the number is below 1.0, and the
verdict says which.

Everything else here exists because it can only be checked against a real elaborator: that a false
goal is refused, that a `sorry` is visible, that a deliberately wrong `simp only` is rejected, that
reaching outside `BASE` is caught even when the proof is perfectly correct, and that a
`native_decide` proof — clean, error-free, `sorry`-free — is refused on its axioms.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scmd.common.paths import load_host_config
from scmd.lean.ambient import NameUniverse, dump_env_names
from scmd.lean.canon import canonicalise
from scmd.lean.corpus import SessionCycler, prepare_targets, read_fixture
from scmd.lean.env_cache import EnvCache
from scmd.lean.repl import LeanPaths, ReplSession
from scmd.lean.verify import AXIOMS, INADMISSIBLE, INCORRECT, SORRY, Target, verify

pytestmark = pytest.mark.lean

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "gold_oracle.jsonl"


@pytest.fixture(scope="module")
def cfg():
    return load_host_config()


@pytest.fixture(scope="module")
def paths(cfg):
    return LeanPaths.from_host(cfg)


@pytest.fixture(scope="module")
def universe(cfg, paths, tmp_path_factory) -> NameUniverse:
    """The name table. Built here if `$data_root` has none, because the `lean` tier must not depend
    on a corpus pass having been run on this host — it takes one `import Mathlib` and 6.7 s."""
    path = Path(cfg.data_root) / "lean" / "env_names_v1.tsv"
    if not path.is_file():
        path = tmp_path_factory.mktemp("names") / "env_names_v1.tsv"
        with ReplSession(paths) as s:
            r = s.import_mathlib()
            dump_env_names(s, r.env, path)
    return NameUniverse.load(path)


@pytest.fixture(scope="module")
def gold(cfg) -> list[dict]:
    """The committed triples, with each `header` read from mathlib and the set grouped by file.

    `prepare_targets` and not a local copy of it: the reported `verify.gold_oracle` figure comes from
    the same function, so a context this test builds differently is a context the measurement never
    saw.
    """
    return prepare_targets(read_fixture(FIXTURE), Path(cfg.lean.mathlib_root))


def _target(row: dict) -> Target:
    return Target(full_name=row["full_name"], source_name=row["source_name"],
                  module=row["module"], stmt_source=row["stmt_source"],
                  header=row["header"], prefix_source=row["prefix_source"],
                  opens=tuple(row["opens"]), value_sep=row.get("value_sep", " := "))


@pytest.fixture(scope="module")
def session(paths):
    with ReplSession(paths) as s:
        s.import_mathlib()
        yield s


@pytest.fixture(scope="module")
def cycler(paths):
    """The same `SessionCycler` the measurement command uses — one session cannot hold 54 mathlib
    file prefixes, and the test and the reported figure must fail the same way when it cannot.

    4 GB rather than the 6 GB default because the module-scoped `session` fixture is alive alongside
    it for the whole file. Measured on the 45 GB laptop: a single unbounded session reached 21.2 GB
    and the REPL closed its output stream mid-test, which reads as `header env failed (crash)` and
    has nothing to do with the proof being checked.
    """
    with SessionCycler(paths, rss_gb=4.0) as c:
        yield c


# ══ the environment ══════════════════════════════════════════════════════════════════════════════
def test_a_header_environment_does_not_contain_the_target(session, gold):
    """The substrate has to be leak-free or `BASE` is decorative: in a full-mathlib environment a
    sampled proof closes the goal by citing the target itself."""
    row = next(r for r in gold if not r["is_private"])
    cache = EnvCache(session, max_envs=4)
    env = cache.env_for(row["header"])
    reply = session.run(f"#check @{row['full_name']}", env=env)
    assert reply.errors, f"{row['full_name']} is visible in its own header environment"


def test_the_cache_makes_the_second_verification_cheap(session, gold):
    """13.78 s for `import Mathlib` vs ~0.08 s reused (S1). S15 asks for >= 8 verifications/s."""
    cache = EnvCache(session, max_envs=4)
    header = gold[0]["header"]
    cache.env_for(header)
    assert cache.stats.misses == 1
    for _ in range(5):
        cache.env_for(header)
    assert cache.stats.hits == 5 and cache.stats.misses == 1


# ══ THE ORACLE ═══════════════════════════════════════════════════════════════════════════════════
def test_the_gold_proof_oracle_is_one(cycler, gold, universe):
    """`gold_oracle_min = 1.0`. Every human proof verifies against its own extracted `BASE`.

    Reported per failure mode rather than as a bare count, because the two modes mean opposite
    things: `inadmissible` says `deps.py` missed a premise the proof names, `incorrect` says the
    environment or the rendering is wrong. A pass rate of 0.99 with all failures in one bucket is a
    single bug, and the message has to make that visible.
    """
    assert len(gold) >= 200, f"the oracle set is {len(gold)}, expected >= 200"
    failures: list[str] = []
    for row in gold:
        cycler.fresh()
        v = verify(row["proof_source"], _target(row), row["deps"],
                   session=cycler.session, cache=cycler.cache, universe=universe)
        if not v.verified:
            failures.append(f"{row['full_name']} [{v.status}] outside={list(v.outside_base)[:4]} "
                            f"errs={list(v.errors)[:1]}")
    rate = 1.0 - len(failures) / len(gold)
    assert not failures, (f"gold-proof oracle {rate:.4f} over {len(gold)} targets; "
                          f"{len(failures)} failed:\n  " + "\n  ".join(failures[:15]))


def test_the_oracle_set_covers_both_proof_styles(gold):
    """47.8% of mathlib proofs are term-mode (S3, measured). An oracle of only `by` proofs would
    leave the half of the corpus with no tactic spans untested."""
    n_term = sum(1 for r in gold if not r["has_tactic_proof"])
    assert 20 <= n_term <= len(gold) - 20, f"{n_term} term-mode of {len(gold)}"


# ══ the negative half: what must NOT verify ══════════════════════════════════════════════════════
def test_a_corrupted_gold_proof_does_not_verify(session, gold, universe):
    """The oracle is only evidence if it can fail. A proof that closes no matter what it says would
    make `pass@k` 1.0 for free."""
    cache = EnvCache(session, max_envs=4)
    checked = 0
    for row in gold:
        if not row["has_tactic_proof"] or checked >= 8:
            continue
        v = verify(row["proof_source"] + "\n  exact absurd_nonsense_xyz", _target(row),
                   row["deps"], session=session, cache=cache, universe=universe)
        assert not v.verified, row["full_name"]
        checked += 1
    assert checked == 8


def test_a_sorry_never_verifies(session, gold, universe):
    cache = EnvCache(session, max_envs=4)
    row = gold[0]
    v = verify("by sorry", _target(row), row["deps"],
               session=session, cache=cache, universe=universe)
    assert v.status == SORRY and not v.verified and v.n_sorries >= 1


def test_a_correct_proof_that_reaches_outside_base_is_refused(session, gold, universe):
    """`correct ∧ ¬admissible` — the failure that silently inflates a score.

    Same proof, same environment, `BASE` emptied. The elaborator is just as happy; the verifier
    must not be.
    """
    cache = EnvCache(session, max_envs=4)
    row = next(r for r in gold if r["deps"])
    good = verify(row["proof_source"], _target(row), row["deps"],
                  session=session, cache=cache, universe=universe)
    assert good.verified, f"{row['full_name']} should verify with its own deps: {good.as_dict()}"
    stripped = verify(row["proof_source"], _target(row), [],
                      session=session, cache=cache, universe=universe)
    assert stripped.status == INADMISSIBLE
    assert not stripped.verified
    assert set(stripped.outside_base) == set(row["deps"])


def test_a_false_goal_is_never_accepted(cycler, universe):
    """S1's selfcheck as a verifier-level assertion."""
    t = Target(full_name="X.false_thm", source_name="false_thm", module="Mathlib.X",
               stmt_source="theorem false_thm (x : Real) : 0 < |x|",
               header="import Mathlib\n")
    cycler.fresh()
    v = verify("by positivity", t, [], session=cycler.session, cache=cycler.cache,
               universe=universe)
    assert v.status == INCORRECT and not v.correct and not v.verified


def test_a_wrong_simp_only_rewrite_is_rejected(cycler, universe):
    """Plan item M1-L-15. Canonicalisation must not adopt a rewrite that does not close the goal."""
    t = Target(full_name="X.add_zero_thm", source_name="add_zero_thm", module="Mathlib.X",
               stmt_source="theorem add_zero_thm (n : Nat) : n + 0 = n",
               header="import Mathlib\n")
    cycler.fresh()
    v = verify("by simp only [Nat.succ_le_succ_iff]", t, ["Nat.succ_le_succ_iff"],
               session=cycler.session, cache=cycler.cache, universe=universe)
    assert not v.verified, "a simp only with the wrong lemma must not close the goal"


def test_a_native_decide_proof_is_correct_and_not_verified(cycler, universe):
    """The third conjunct, and the only escape hatch `correct` cannot see (WR-01).

    `native_decide` closes the goal by having the compiler assert the answer and the kernel take its
    word. The reply is clean — no error, no `sorry` — so `correct` is True and must be, or the test
    would be checking the wrong thing. Only `#print axioms` distinguishes it, and §9's "verified
    pass@k" is the number that inherits the hole if nothing does.

    What it actually cites at this pin is measured, not assumed: mathlib v4.31.0 emits a GENERATED
    per-declaration axiom, `scmd_target._native.native_decide.ax_1`, rather than naming
    `Lean.ofReduceBool` or `Lean.trustCompiler` directly. The check must not depend on which of those
    shapes Lean chooses — an allowlist of three names catches both, which is exactly why
    `AMBIENT_V1.axioms` is an allowlist and not a denylist.
    """
    t = Target(full_name="X.native_thm", source_name="native_thm", module="Mathlib.X",
               stmt_source="theorem native_thm : (List.range 200).length = 200",
               header="import Mathlib\n")
    cycler.fresh()
    v = verify("by native_decide", t, [], session=cycler.session, cache=cycler.cache,
               universe=universe)
    assert v.correct, f"the elaborator should accept it — that is the point: {v.as_dict()}"
    assert not v.axioms_ok and not v.verified, v.as_dict()
    assert v.status == AXIOMS
    assert v.extra_axioms, "the verdict must carry the axioms that justify it"
    assert any("native_decide" in a or "ofReduceBool" in a or "trustCompiler" in a
               for a in v.extra_axioms), v.extra_axioms


def test_an_ordinary_proof_rests_only_on_the_declared_axioms(cycler, universe):
    """The other half: the check must not reject the 200 gold proofs' worth of ordinary mathematics.

    `Classical.choice`, `propext` and `Quot.sound` are `AMBIENT_V1.axioms` precisely because mathlib
    rests on them everywhere; a check that flagged them would take the oracle to zero.
    """
    t = Target(full_name="X.ok_thm", source_name="ok_thm", module="Mathlib.X",
               stmt_source="theorem ok_thm (s : Finset ℕ) : s.card = s.card",
               header="import Mathlib\n")
    cycler.fresh()
    v = verify("by simp", t, [], session=cycler.session, cache=cycler.cache, universe=universe)
    assert v.axioms_ok and v.extra_axioms == (), v.as_dict()
    assert v.verified, v.as_dict()


# ══ canonicalisation against the real elaborator ═════════════════════════════════════════════════
def test_canonicalisation_makes_a_simp_proofs_premises_explicit(cycler, universe):
    """§3.1 mitigation 1, end to end: `by simp` carries no premise, `simp only [...]` carries them."""
    t = Target(full_name="X.canon_thm", source_name="canon_thm", module="Mathlib.X",
               stmt_source="theorem canon_thm (s : Finset ℕ) : s.card = s.card",
               header="import Mathlib\n")
    cycler.fresh()
    session, cache = cycler.session, cycler.cache
    r = canonicalise("by simp", target=t, session=session, cache=cache, universe=universe)
    # Either Lean suggests something we can confirm, or it does not — both are legitimate outcomes.
    # What must never happen is an acceptance the REPL did not confirm.
    if r.accepted:
        assert r.rewritten.startswith("by simp only")
        assert r.new_premises
        v = verify(r.rewritten, t, r.new_premises, session=session, cache=cache, universe=universe)
        assert v.verified, r.as_dict()
    else:
        assert r.reason in ("no-suggestion", "no-new-premises") or \
            r.reason.startswith("repl-rejected"), r.as_dict()


def test_canonicalisation_is_idempotent_against_the_real_elaborator(cycler, universe):
    t = Target(full_name="X.idem_thm", source_name="idem_thm", module="Mathlib.X",
               stmt_source="theorem idem_thm (n : ℕ) : n + 0 = n",
               header="import Mathlib\n")
    cycler.fresh()
    session, cache = cycler.session, cycler.cache
    first = canonicalise("by simp", target=t, session=session, cache=cache, universe=universe)
    if not first.accepted:
        pytest.skip(f"no rewrite to check idempotence on ({first.reason})")
    second = canonicalise(first.rewritten, target=t, session=session, cache=cache,
                          universe=universe)
    assert not second.accepted and second.reason == "not-automation"


# ══ the name table is a property of the pin, not of the host ═════════════════════════════════════
def test_the_name_table_matches_the_pinned_environment(universe):
    """536,783 rows measured on both hosts at mathlib `fabf563a` / repl `0cc6026`.

    A drift here means the mathlib checkout moved, which would invalidate every corpus figure in
    §3.2 and every dependency set S3 extracted.
    """
    d = universe.as_dict()
    assert d["n_public"] == 488820
    assert d["n_premises"] == 358640
    assert d["n_private"] == 45640
    assert d["n_theorems"] == 331573
