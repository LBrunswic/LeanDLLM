"""The `lean` tier for S15: the gold-proof oracle through the MODEL's own pointer alphabet.

`config/gates.toml` sets `gold_oracle_pass1 = 1.0` with no tolerance, and this is where that is
decided. It is a strictly larger claim than `[S3]`'s `verify.gold_oracle`, which hands
`proof_source` straight to `verify`:

    S3   proof_source                                      -> verify   "the deps support the proof"
    S15  proof_source -> dep_occurrences -> gold_labels
                      -> render_proof(base_names)          -> verify   "and the round trip is lossless"

If S15's number is below S3's, the loss is in M4's label machinery and not in the dependency
extraction, which is exactly the distinction a single oracle cannot make. The `cpu` tier already
measures the string half at 1.0 over all 200 (`eval.oracle_render_exact_frac`), so a failure here
localises to the elaborator.

WHICH LAYER THIS IS. The R4 layer: gold proofs AS EXTRACTED, verified in the target's true prefix
environment, pointers decoded to REAL constant names. No rewritten targets, no minted prelude, no
randomised name in the verified text — that is the substrate-appropriate layer, deferred behind
Track B and explicitly not an R4 precondition (`plan/plan.md`, 2026-08-02).

NOT RUN ON THE AUTHORING HOST. These were written against a REPL that was not available (node1 down,
laptop RAM insufficient for a 200-target pass). They carry no `skipif` — `conftest.py` deselects an
unselected tier and makes a selected tier with a missing dependency a session ERROR, which is the
whole point of the tier contract. Run them with `SCMD_TIERS=unit,cpu,lean`.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scmd.common.paths import load_host_config
from scmd.eval.gate import TOKENIZER_V, load_tokenizer
from scmd.eval.harness import (CORRUPTION, OracleRow, TargetSpec, corrupt_proof, gold_oracle,
                               lean_verifier)
from scmd.lean.ambient import NameUniverse, dump_env_names
from scmd.lean.corpus import SessionCycler, prepare_targets, read_fixture
from scmd.lean.env_cache import EnvCache
from scmd.lean.repl import LeanPaths, ReplSession

pytestmark = pytest.mark.lean

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "gold_oracle.jsonl"
REGRESSIONS = Path(__file__).resolve().parent.parent / "fixtures" / "oracle_regressions.jsonl"


@pytest.fixture(scope="module")
def cfg():
    return load_host_config()


@pytest.fixture(scope="module")
def paths(cfg):
    return LeanPaths.from_host(cfg)


@pytest.fixture(scope="module")
def universe(cfg, paths, tmp_path_factory) -> NameUniverse:
    """The name table, built here if `$data_root` has none — one `import Mathlib` and 6.7 s.

    Same construction as `test_int_lean_verify.py`'s, and for the same reason: the `lean` tier must
    not depend on a corpus pass having been run on this host, or `[S15]`'s `do_not_proceed_if`
    becomes unrunnable anywhere the extraction has not happened.
    """
    path = Path(cfg.data_root) / "lean" / "env_names_v1.tsv"
    if not path.is_file():
        path = tmp_path_factory.mktemp("names") / "env_names_v1.tsv"
        with ReplSession(paths) as s:
            r = s.import_mathlib()
            dump_env_names(s, r.env, path)
    return NameUniverse.load(path)


@pytest.fixture(scope="module")
def tokenizer():
    """Whichever backend this host has, through the same helper the measurement pass uses.

    node1 has no `tokenizers` by design, so a test that hardcoded `LeanTokenizer` would make the
    oracle unrunnable on the one machine that can afford to run it.
    """
    return load_tokenizer()


@pytest.fixture(scope="module")
def gold(cfg):
    """The committed triples with each `header` read from mathlib, via `prepare_targets`.

    Not a local copy of that function: the reported `eval.gold_oracle_pass1` comes from the same
    one, so a context this test built differently is a context the measurement never saw.
    """
    return prepare_targets(read_fixture(FIXTURE), Path(cfg.lean.mathlib_root))


def _spec(row) -> TargetSpec:
    return TargetSpec(
        decl=row["full_name"], base_names=tuple(row["deps"]), gold_deps=tuple(row["deps"]),
        context={"full_name": row["full_name"], "source_name": row["source_name"],
                 "module": row["module"], "stmt_source": row["stmt_source"],
                 "header": row["header"], "prefix_source": row.get("prefix_source", ""),
                 "opens": tuple(row.get("opens", ())), "value_sep": row.get("value_sep", " := ")})


def _rows(gold) -> list[OracleRow]:
    """Through `gate._oracle_rows`, never a local copy.

    A second construction here is precisely the defect [S15] spent itself on: this file built rows
    without `uncertain`, so the test path rewrote occurrences the measurement path left alone and
    the two disagreed by one target — a gate that read 1.000 and a suite that read 0.995 over the
    same fixture. One builder makes that unrepresentable.
    """
    from scmd.eval.gate import _oracle_rows

    return _oracle_rows(gold)


@pytest.fixture(scope="module")
def cycler(paths):
    """4 GB rather than the 6 GB default, for the reason S3 measured: one session cannot hold 54
    mathlib file prefixes, and an unbounded one reached 21.2 GB before the REPL closed its output
    stream — which reads as `header env failed (crash)` and has nothing to do with the proof."""
    with SessionCycler(paths, rss_gb=4.0) as c:
        yield c


def _verify(cycler, universe, **kw):
    def _f(source, spec):
        cycler.fresh()
        return lean_verifier(session=cycler.session, cache=cycler.cache, universe=universe,
                             **kw)(source, spec)
    return _f


# ══ THE ORACLE ═══════════════════════════════════════════════════════════════════════════════════
# GAP-M7-001 CLOSED: the xfail(strict) that recorded the 0.9850 measurement is removed in the same
# commit that repairs its three mechanisms — the tactic-keyword head guard in `dep_occurrences`
# (M4), the closure-existence re-resolution in the fixture builder (M1, the `Sigma.desc`
# misresolution), and `ident_atoms`' maximality guard (M1, the mid-identifier `TermInfo` range) —
# plus the configuration difference: every oracle path now passes the fixture's `used_constants`,
# so this measures the filter the corpus is built with.
def test_the_gold_proof_oracle_is_one_through_the_pointer_path(cycler, gold, universe, tokenizer,
                                                               gates):
    """`gold_oracle_pass1 = 1.0`, no tolerance. `[S15]`'s whole `do_not_proceed_if`.

    Reported per failure mode rather than as a bare count, because the modes mean opposite things:
    `inadmissible` says the dependency extraction missed a premise the proof names, `incorrect` says
    the environment or the rendering is wrong, and `render-mismatch` says the label round trip
    itself lost something. A rate of 0.99 with every failure in one bucket is a single bug.
    """
    want = float(gates["S15"]["thresholds"]["gold_oracle_pass1"])
    res = gold_oracle(_rows(gold), _verify(cycler, universe), tokenizer=tokenizer,
                      vocab_size=TOKENIZER_V)
    assert res.n >= 200, f"the oracle set is {res.n}, expected >= 200"
    assert res.render_exact_frac == 1.0, res.failures[:5]
    assert res.rate >= want, (
        f"gold-proof oracle {res.rate:.4f} over {res.n} targets; every pass@k number afterwards "
        f"measures the harness rather than the model. Modes: {res.by_status}\n  "
        + "\n  ".join(str(f) for f in res.failures[:15]))


def test_the_four_historic_defects_stay_repaired_on_their_original_targets(cycler, universe,
                                                                           tokenizer, cfg):
    """The gold-oracle DRAW is code-dependent — rows are the first `per_file` survivors of a
    pipeline that has moved since the Jul-31 fixture — so the four proofs the pointer path once
    broke are pinned in their own fixture, re-extracted with today's builder (GAP-TOK-001's
    pattern: the defect stays measurable instead of becoming a paragraph). One row per repaired
    mechanism: the tactic-keyword head (M4, `IsNonarchimedean.apply_sum_le`), the `Sigma.desc`
    misresolution (M1, `exists_lift_of_mono`), the mis-ranged `TermInfo` ident (M1,
    `linearIndependentAux`), and S5's case-alternative label (`exists_finsupp_...`). All four
    must verify through the model's own pointer alphabet — a failure here is one of [S15]'s
    three mechanisms regressing, by name."""
    rows = prepare_targets(read_fixture(REGRESSIONS), Path(cfg.lean.mathlib_root))
    assert len(rows) == 4, f"the regression fixture must carry exactly the four rows, got {len(rows)}"
    res = gold_oracle(_rows(rows), _verify(cycler, universe), tokenizer=tokenizer,
                      vocab_size=TOKENIZER_V)
    assert res.render_exact_frac == 1.0, res.failures
    assert res.rate == 1.0, res.failures


def test_a_corrupted_gold_proof_scores_zero_through_the_same_path(cycler, gold, universe,
                                                                  tokenizer, gates):
    """The oracle is only evidence if it can say no, and the cheapest way to break that is a
    permissive verifier — which the positive half cannot see. Corrupted by APPENDING an unknown
    `exact`, so the candidate still parses and the failure is an elaboration failure, which is the
    failure a sampled proof actually makes."""
    want = float(gates["S15"]["thresholds"]["corrupted_gold_pass1"])
    res = gold_oracle(_rows(gold)[:24], _verify(cycler, universe), tokenizer=tokenizer,
                      vocab_size=TOKENIZER_V, corrupt=True)
    assert res.n == 24
    assert res.rate <= want, f"{res.n_verified} corrupted proofs verified: {res.failures[:5]}"


def test_the_corruption_name_is_absent_from_the_pinned_environment(lean_session, universe):
    """If it ever became a real declaration the corrupted arm would start verifying, and that would
    be read as the oracle being broken rather than as the corruption being stale."""
    assert CORRUPTION not in universe
    assert lean_session.run(f"#check @{CORRUPTION}").errors


# ══ R1's floor, in its gated form ════════════════════════════════════════════════════════════════
def test_deps_removed_on_gold_is_inadmissible_on_every_candidate(cycler, gold, universe,
                                                                 tokenizer):
    """`plan/P7-eval/objective.md`'s exit criterion, at stage 2 where it is actually decidable.

    The `cpu` tier measures the stage-1 form at 0.9362 and reports it as such: stage 1 rejects only
    on names that resolved UNAMBIGUOUSLY and defers the rest to the elaborator, so nine of the 141
    eligible gold proofs survive it. Stage 2 has the infotree and `usedConstants`, so it has no such
    residue and the criterion is `1.0` over every eligible target.

    §3's `B ∪ A` clause is the only thing that makes "verified pass@k" the task §9 poses; without
    it a model citing the target itself would score.
    """
    from scmd.eval.ablations import deps_removed_floor

    rows = [r for r in _rows(gold) if r.spec.gold_deps][:40]
    sources = [r.proof_source for r in rows]
    out = deps_removed_floor([r.spec for r in rows], sources, _verify(cycler, universe))
    assert out.frac == 1.0, f"admissible against an emptied BASE: {out.offenders}"


def test_a_correct_proof_that_reaches_outside_base_is_refused_by_the_harnesss_verifier(
        cycler, gold, universe):
    """`correct ∧ ¬admissible` — the failure that silently inflates a score — surviving the
    adapter. M1 already asserts this; what is checked here is that `ProofVerdict.from_m1` does not
    lose it, because `verified` and `admissible` are separate fields for exactly this case."""
    row = next(r for r in gold if r["deps"])
    verify = _verify(cycler, universe)
    good = verify(row["proof_source"], _spec(row))
    assert good.verified and good.admissible, good

    stripped = TargetSpec(decl=row["full_name"], base_names=(), gold_deps=(),
                          context=_spec(row).context)
    bad = verify(row["proof_source"], stripped)
    assert bad.admissible is False and bad.verified is False
    assert bad.outside_base, "the verdict must carry the names that justify it"


# ══ the repair seam ══════════════════════════════════════════════════════════════════════════════
@pytest.mark.xfail(strict=True, reason=(
    "GAP-M7-003: `scmd.lean.verify.Verdict` carries neither the first error position nor the "
    "reply's tactic spans, and §6's repair loop needs both to know WHERE Lean complained. "
    "`ReplResult.first_error_pos()` already exists — `verify()` discards it. The honest fix is in "
    "M1 and was left there rather than worked around across the module contract; `strict` means "
    "plumbing it through turns this red and forces the gap to be closed in the same commit."))
def test_a_localising_verifier_reports_a_position_inside_the_candidate(cycler, gold, universe,
                                                                       tokenizer):
    """`lean_verifier(localise=True)` is what makes §6's repair loop drivable at all.

    `scmd.lean.verify.Verdict` carries neither the first error position nor the reply's tactic
    spans (GAP-M7-003), so recovering them costs a SECOND elaboration — which is why it is opt-in.
    What this asserts is the rebasing: the position must land inside the candidate, not inside the
    statement `Target.render` prepends before it, and the tactic spans must slice back to text the
    candidate actually contains.
    """
    from scmd.eval.harness import TokenLocaliser

    row = next(r for r in gold if r["has_tactic_proof"] and r["deps"])
    spec = _spec(row)
    bad = corrupt_proof(row["proof_source"], has_tactic_proof=True)
    cycler.fresh()
    v = lean_verifier(session=cycler.session, cache=cycler.cache, universe=universe,
                      localise=True)(bad, spec)
    assert not v.verified
    assert v.localised, "a proof with an unknown constant must localise"
    assert 0 <= v.error_char < len(bad)
    assert v.tactic_spans, "the reply's tactics did not survive the rebasing"
    for a, b, _d in v.tactic_spans:
        assert 0 <= a < b <= len(bad), (a, b, len(bad))

    idx = TokenLocaliser(tokenizer).error_token(bad, v)
    assert idx is not None and idx >= 0
    assert TokenLocaliser(tokenizer).spans(bad, v), "no token spans for the repair loop to pick from"


def test_the_default_verifier_localises_nothing_and_that_is_a_named_state(cycler, gold, universe):
    """The price is stated rather than paid by default: `localise=False` is one elaboration per
    candidate, `localise=True` is two per FAILING candidate, and across a 64,000-sample campaign
    that is most of the budget `verify_per_s_min = 8.0` protects. Without it the repair loop stops
    at `no-error-position`, which is `repair.py`'s documented degradation and is counted."""
    row = next(r for r in gold if r["has_tactic_proof"] and r["deps"])
    cycler.fresh()
    v = lean_verifier(session=cycler.session, cache=cycler.cache,
                      universe=universe)(corrupt_proof(row["proof_source"]), _spec(row))
    assert not v.verified and not v.localised and v.tactic_spans == ()


# ══ throughput ═══════════════════════════════════════════════════════════════════════════════════
def test_the_environment_cache_is_what_makes_a_second_verification_cheap(cycler, gold):
    """`verify_per_s_min = 8.0` is only reachable because consecutive targets share a header —
    13.78 s for `import Mathlib` against ~0.08 s reused (S1). The pool figure itself is node1's and
    is deliberately not taken from a single session (`scmd.eval.gate.verify_throughput` raises)."""
    cache = EnvCache(cycler.session, max_envs=4)
    header = gold[0]["header"]
    cache.env_for(header)
    assert cache.stats.misses == 1
    for _ in range(5):
        cache.env_for(header)
    assert cache.stats.hits == 5 and cache.stats.misses == 1
