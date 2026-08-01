"""The `lean` tier for S5: does what comes out of the tokenizer still compile?

Everything else in M4 is a claim about strings, checked against strings. This file is the one place
the claim meets an elaborator, and it is the test GAP-TOK-001 needed and did not have: a proof that
survives `decode(encode(p))` as bytes still has to survive it as *Lean*, and a proof whose premises
have been rewritten to their resolved full names — which is what a pointer label renders back to,
and which changes 69% of mathlib proofs — has to survive that too.

The corpus-wide figures come from `python -m scmd.tok.cli s5-measure` over all 200 gold triples.
This file takes a small sample of the same fixture through the same functions, so a regression fails
in the suite rather than only in a measurement command someone has to remember to run.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scmd.common.paths import load_host_config
from scmd.lean.ambient import NameUniverse, dump_env_names
from scmd.lean.corpus import SessionCycler, prepare_targets, read_fixture
from scmd.lean.repl import LeanPaths, ReplSession
from scmd.lean.verify import Target, verify
from scmd.tok.align import canonical_text, dep_occurrences, gold_labels
from scmd.tok.artifacts import TRAINABLE
from scmd.tok.render import render_proof

pytestmark = pytest.mark.lean

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "gold_oracle.jsonl"
#: Enough to be a real check on a shared REPL without spending the tier's whole budget. The
#: population figure is `tok.repl_clean_frac` over all 200.
N_SAMPLE = 12


@pytest.fixture(scope="module")
def cfg():
    return load_host_config()


@pytest.fixture(scope="module")
def paths(cfg):
    return LeanPaths.from_host(cfg)


@pytest.fixture(scope="module")
def universe(cfg, paths, tmp_path_factory) -> NameUniverse:
    path = Path(cfg.data_root) / "lean" / "env_names_v1.tsv"
    if not path.is_file():
        path = tmp_path_factory.mktemp("names") / "env_names_v1.tsv"
        with ReplSession(paths) as s:
            r = s.import_mathlib()
            dump_env_names(s, r.env, path)
    return NameUniverse.load(path)


@pytest.fixture(scope="module")
def gold(cfg) -> list[dict]:
    """`prepare_targets`, not a local copy: the measurement uses it, so the context is the same."""
    return prepare_targets(read_fixture(FIXTURE), Path(cfg.lean.mathlib_root))[:N_SAMPLE]


@pytest.fixture(scope="module")
def cycler(paths):
    with SessionCycler(paths, rss_gb=4.0) as c:
        yield c


def _target(row: dict) -> Target:
    return Target(full_name=row["full_name"], source_name=row["source_name"],
                  module=row["module"], stmt_source=row["stmt_source"],
                  header=row["header"], prefix_source=row["prefix_source"],
                  opens=tuple(row["opens"]), value_sep=row.get("value_sep", " := "))


@pytest.fixture(scope="module", params=sorted(TRAINABLE))
def tok(request):
    from scmd.tok.hf import LeanTokenizer
    return LeanTokenizer.from_artifact(request.param)


def test_a_detokenised_proof_still_verifies(gold, cycler, universe, tok, fixture_sha):
    """The literal S5 criterion, and the one GAP-TOK-001 would have failed 200/200.

    S4 proved the round-trip is byte-exact over the whole corpus, so this cannot fail unless
    something upstream broke — which is exactly what a tripwire is for. It is cheap and it is the
    only test in the repo that would have gone red on the shipped legacy artifact.
    """
    fixture_sha(FIXTURE)
    for row in gold:
        cycler.fresh()
        detok = tok.decode(tok.encode(row["proof_source"]))
        assert detok == row["proof_source"], row["full_name"]
        v = verify(detok, _target(row), row["deps"], session=cycler.session,
                   cache=cycler.cache, universe=universe)
        assert v.verified, f"{row['full_name']}: {v.status} {list(v.errors)[:1]}"


def test_a_gold_label_sequence_renders_to_exactly_the_canonical_text(gold, cycler, universe, tok):
    """End to end: text -> occurrences -> pointer labels -> `render_proof`, byte for byte.

    The STRING property, which is S5's `tok.render_exact_frac = 1.0` on a sample and against the
    corpus in the measurement pass. Whether the canonical text then ELABORATES is a separate
    question with a separate answer — see the test below.
    """
    for row in gold:
        deps = list(row["deps"])
        if len(deps) > 64:
            continue
        occ = dep_occurrences(row["proof_source"], deps).occurrences
        slots = {d: i for i, d in enumerate(deps)}
        ids = gold_labels(row["proof_source"], occ, slots, tok, tok.vocab_size, base_names=deps)
        rendered = render_proof(ids, deps, tok.vocab_size, tokenizer=tok)
        assert rendered == canonical_text(row["proof_source"], occ, deps, slots), row["full_name"]


def test_expanding_a_premise_name_is_safe_because_the_filter_keeps_it_in_term_position(
        gold, cycler, universe):
    """GAP-M4-001's fix, asserted where it meets an elaborator.

    §5.3 gives a premise ONE slot, so a pointer renders one string — the resolved full name — and
    mathlib writes half its premise occurrences abbreviated. Fully-qualified names always resolve
    in TERM position, and only there: in

        induction hx using Submonoid.closure_induction with
        | one => use 0; simp

    `one` is a case-alternative LABEL, and rewriting it to `Submonoid.one` made Lean answer
    `Invalid alternative name` — 196/200 over the gold proofs before the fix. `dep_occurrences`
    now classifies syntactic position and excludes such occurrences (`non_term`, counted), so an
    occurrence chosen for rewriting is one the filter judged a term reference — and on this
    sample, every rewrite must verify. A failure here is either a filter defect or a member of
    the RECORDED residue joining the sample: `tok.repl_clean_canonical_frac` re-measured 197/200
    (`make tok-repl`, report-only), and the three residual failures — a tactic keyword matched
    into `using`-position, a resolved full name the declaration's own scope will not parse back,
    and a cheap-verifier stage-1 artifact — are characterised in reports/gaps/S5.json. None is in
    this 12-row sample; if a fixture regeneration ever pulls one in, this red is the record
    forcing its update, exactly as an xfail(strict) would.
    """
    n_changed = 0
    for row in gold:
        cycler.fresh()
        deps = list(row["deps"])
        occ = dep_occurrences(row["proof_source"], deps).occurrences
        canon = canonical_text(row["proof_source"], occ, deps,
                               {d: i for i, d in enumerate(deps)})
        v = verify(canon, _target(row), deps, session=cycler.session, cache=cycler.cache,
                   universe=universe)
        if canon == row["proof_source"]:
            assert v.verified, (f"{row['full_name']} was NOT rewritten and still failed: "
                                f"{v.status} {list(v.errors)[:1]}")
            continue
        n_changed += 1
        assert v.verified, (f"{row['full_name']}: a term-position rewrite broke the proof — the "
                            f"position filter is wrong: {v.status} {list(v.errors)[:1]}")
    assert n_changed >= 1, "a sample where nothing is rewritten would not be testing the rewrite"


def test_the_legacy_artifact_destroys_most_multi_line_proofs(gold, cycler, universe):
    """GAP-TOK-001 against a real elaborator, so the closure is not only a string comparison.

    Not "every" multi-line proof: `by\\n  constructor` flattens to `by constructor` and still
    elaborates, because not every newline in Lean is load-bearing. The claim GAP-TOK-001 makes is
    that the artifact cannot be relied on to emit compilable multi-line Lean, and a majority
    failing is what that looks like. Measured on this sample rather than asserted.
    """
    from tokenizers import Tokenizer

    from scmd.tok.artifacts import artifact_path
    leg = Tokenizer.from_file(str(artifact_path("legacy")))
    multi = [r for r in gold if "\n" in r["proof_source"]]
    assert len(multi) >= 3, "need multi-line proofs in the sample for this to mean anything"
    broken = 0
    for row in multi:
        cycler.fresh()
        flat = leg.decode(leg.encode(row["proof_source"]).ids)
        assert flat != row["proof_source"], "the layout must actually be destroyed"
        assert "\n" not in flat
        broken += not verify(flat, _target(row), row["deps"], session=cycler.session,
                             cache=cycler.cache, universe=universe).verified
    assert broken > len(multi) // 2, (
        f"only {broken}/{len(multi)} multi-line proofs broke under the legacy artifact — either it "
        "gained a decoder or this sample is unusually whitespace-insensitive")
