"""The `lean` tier for partial denoising states: real elaboration around real holes.

THE SOUNDNESS CONTROL IS THE REASON THIS FILE EXISTS, AND IT IS FREE
─────────────────────────────────────────────────────────────────────
`tests/fixtures/doom_predicate_prereg.json` names the falsification: draw states labelled
`doomed ∧ feedback_valid` and attempt completion; one verified completion refutes the family it
came from. Normally that needs a model. Here it does not — **a frame of a GOLD proof has a
completion that verifies by construction, namely the gold proof itself**, and `test_the_gold_proof_
oracle_is_one` is what certifies that. So masking a gold proof and labelling the frame is the
control, run with no checkpoint, no sampler and no GPU: every such frame MUST come back
`doomed = False`, and any that does not is an unsound family caught before a single campaign row is
written.

That control cannot prove the families sound — it can only refute them — which is exactly the
status the pre-registration claims for it.

The rest of this file checks the thing nobody has ever done in this project: that Lean, shown an
unfinished proof, hands back a goal state at the hole.
"""

from __future__ import annotations

import random
from pathlib import Path

import pytest

from scmd.common.paths import load_host_config
from scmd.common.schemas import MASK_ID
from scmd.lean.ambient import NameUniverse, dump_env_names
from scmd.lean.corpus import SessionCycler, prepare_targets, read_fixture
from scmd.lean.partial import (
    ELAB_IN_RESOLVED_TACTIC, INADMISSIBLE_PREFIX, classify, prefix_admissibility, verify_partial,
)
from scmd.lean.repl import LeanPaths, ReplSession
from scmd.lean.verify import Target, verify
from scmd.tok.hf import LeanTokenizer
from scmd.tok.render import render_partial

pytestmark = pytest.mark.lean

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "gold_oracle.jsonl"

#: Targets drawn for the control. Small on purpose — this is a guard that must run in every `lean`
#: session, not the campaign. The campaign's own control runs at the pre-registered n >= 200.
N_CONTROL_TARGETS = 12
#: Frames per target. Masks are seeded, so a failure names a reproducible frame.
N_FRAMES = 3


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
    return prepare_targets(read_fixture(FIXTURE), Path(cfg.lean.mathlib_root))


@pytest.fixture(scope="module")
def cycler(paths):
    with SessionCycler(paths, rss_gb=4.0) as c:
        yield c


@pytest.fixture(scope="module")
def tok():
    return LeanTokenizer.from_artifact("ms16k")


def _target(row: dict) -> Target:
    return Target(full_name=row["full_name"], source_name=row["source_name"],
                  module=row["module"], stmt_source=row["stmt_source"],
                  header=row["header"], prefix_source=row["prefix_source"],
                  opens=tuple(row["opens"]), value_sep=row.get("value_sep", " := "))


def _tactic_rows(gold: list[dict]) -> list[dict]:
    """Tactic proofs only: family A is defined on tactic mode, and 93%+ of real holes sit there."""
    return [r for r in gold if r["proof_source"].lstrip().startswith("by")]


def _plain_tactic_rows(gold: list[dict]) -> list[dict]:
    """…and a `:=` theorem rather than a structure INSTANCE.

    Measured the hard way: `Pi.faithfulSMul_at` has `value_sep = " "` and a `where` clause, so
    `Target.render` appends the proof into a field-instance position and `by\n  rfl` comes back as
    "`rfl` is not a field of structure `FaithfulSMul`" — a parse failure belonging to the TARGET,
    not to the frame. Fine for the negative control (a target nothing can label is still a target
    nothing falsely labels) and useless for the positive one."""
    return [r for r in _tactic_rows(gold) if r.get("value_sep", " := ").strip() == ":="]


def _frame(tok, proof: str, seed: int):
    """A gold proof with a random subset masked, plus everything `render_partial` needs."""
    ids = tok.encode(proof)
    rng = random.Random(seed)
    k = rng.randint(1, max(1, len(ids) // 2))
    masked = set(rng.sample(range(len(ids)), k))
    frame = [MASK_ID if i in masked else t for i, t in enumerate(ids)]
    return frame, [i in masked for i in range(len(ids))]


# ══ THE CONTROL ══════════════════════════════════════════════════════════════════════════════════
def test_no_frame_of_a_GOLD_proof_is_ever_labelled_doomed(cycler, gold, universe, tok):
    """The falsification control, run without a model.

    A frame of a gold proof has a verifying completion by construction — the gold proof. So a
    `doomed` label here is a FALSE POSITIVE and refutes the family that produced it. Every failure
    is reported with its reason and its seed so the frame can be rebuilt exactly.
    """
    rows = _tactic_rows(gold)[:N_CONTROL_TARGETS]
    assert len(rows) >= 8, f"only {len(rows)} tactic proofs in the fixture"
    bad: list[str] = []
    for row in rows:
        t = _target(row)
        for seed in range(N_FRAMES):
            frame, mask_at = _frame(tok, row["proof_source"], seed)
            try:
                r = render_partial(frame, [], tok.vocab_size, mask_at=mask_at, tokenizer=tok)
            except Exception:  # noqa: BLE001 — an unrenderable frame is not evidence either way
                continue
            cycler.fresh()
            _v, lab = verify_partial(
                r.source, r.prefix, t, row["deps"], session=cycler.session, cache=cycler.cache,
                universe=universe, prefix_end=r.prefix_end, n_holes_injected=len(r.holes),
                tactic_mode=r.source.lstrip().startswith("by"))
            if lab.doomed:
                bad.append(f"{row['full_name']} seed={seed} reason={lab.doom_reason} "
                           f"first_err={lab.first_error_char} prefix_end={r.prefix_end} "
                           f"outside={list(lab.outside_base_prefix)[:3]} "
                           f"prefix={r.prefix[-60:]!r}")
    assert not bad, (
        f"{len(bad)}/{len(rows) * N_FRAMES} frames of GOLD proofs were labelled doomed — each one "
        f"has a verifying completion, so a family is unsound:\n  " + "\n  ".join(bad[:10]))


# ══ THE GOAL STATE, WHICH IS THE POINT ═══════════════════════════════════════════════════════════
def test_lean_returns_a_GOAL_STATE_at_every_hole_it_reaches(cycler, gold, universe, tok):
    """The payload `verify()` has been discarding at `verify.py:515` since S3. GAP-M7-003.

    A masked gold proof elaborates around its holes and the REPL reports one `sorry` per hole with
    the goal standing at it — the richest training signal available here, and it costs no extra
    round trip because `all_tactics=True` was already being requested.
    """
    row = _tactic_rows(gold)[0]
    ids = tok.encode(row["proof_source"])
    mask_at = [i >= len(ids) - 2 for i in range(len(ids))]  # a trailing hole: the common shape
    frame = [MASK_ID if m else t for t, m in zip(ids, mask_at)]
    r = render_partial(frame, [], tok.vocab_size, mask_at=mask_at, tokenizer=tok)
    cycler.fresh()
    v, lab = verify_partial(r.source, r.prefix, _target(row), row["deps"],
                            session=cycler.session, cache=cycler.cache, universe=universe,
                            prefix_end=r.prefix_end, n_holes_injected=len(r.holes),
                            tactic_mode=True)
    assert v.holes, f"no hole reported for {r.source!r} (status={v.status}, errs={v.errors[:1]})"
    assert v.holes[0].goal.strip(), "a hole was reported with an empty goal"
    assert not lab.doomed


def test_a_verdict_now_carries_tactic_spans(cycler, gold, universe):
    """`all_tactics=True` was already being requested; `verify()` consumed `usedConstants` and threw
    the spans away. They are the boundary amendment 1 rests on, so they have to be real."""
    row = _tactic_rows(gold)[0]
    cycler.fresh()
    v = verify(row["proof_source"], _target(row), row["deps"],
               session=cycler.session, cache=cycler.cache, universe=universe)
    assert v.verified, f"the gold proof did not verify: {v.status} {list(v.errors)[:1]}"
    assert v.tactic_char_spans, "a verified tactic proof produced no spans"
    lo, hi = v.tactic_char_spans[0]
    assert 0 <= lo < hi <= len(row["proof_source"]), f"span {lo}:{hi} is not proof-relative"


def test_a_verdict_now_carries_error_POSITIONS(cycler, gold, universe):
    """The other half of GAP-M7-003, and the reason `scmd.eval.harness._localise` is redundant: the
    positions were always in the FIRST reply, which `verify()` discarded at `verify.py:515`."""
    row = _tactic_rows(gold)[0]
    cycler.fresh()
    v = verify("by\n  exact absurd_nonsense_xyz", _target(row), row["deps"],
               session=cycler.session, cache=cycler.cache, universe=universe, skip_stage1=True)
    assert v.diagnostics, "no structured diagnostics on a proof that certainly errors"
    placed = [d for d in v.diagnostics if d.severity == "error" and d.char >= 0]
    assert placed, f"no error carried a placeable position: {[d.data[:60] for d in v.diagnostics]}"
    assert v.first_error_char is not None and v.first_error_char >= 0


# ══ THE FAMILIES, EXHIBITED AGAINST REAL LEAN ════════════════════════════════════════════════════
def test_a_parse_failure_in_the_prefix_claims_NOTHING(cycler, gold, universe, tok):
    """Family B, WITHDRAWN by amendment 1. Kept as a test because the withdrawal is the finding:
    `by simp [in<HOLE>` is a prefix of a valid proof and is itself a syntax error, and a parse
    failure produces no tactic spans to localise anything against."""
    row = _tactic_rows(gold)[0]
    proof = "by\n  exact ( ( ( \n  rfl"
    ids = tok.encode(proof)
    mask_at = [i >= len(ids) - 1 for i in range(len(ids))]
    frame = [MASK_ID if m else t for t, m in zip(ids, mask_at)]
    r = render_partial(frame, [], tok.vocab_size, mask_at=mask_at, tokenizer=tok)
    cycler.fresh()
    v, lab = verify_partial(r.source, r.prefix, _target(row), row["deps"],
                            session=cycler.session, cache=cycler.cache, universe=universe,
                            prefix_end=r.prefix_end, n_holes_injected=len(r.holes),
                            tactic_mode=True)
    assert not lab.doomed, f"a parse failure was labelled doomed: {lab.doom_reason}"
    assert not lab.feedback_valid, f"{v.status} {list(v.errors)[:1]}"


def test_family_A_STILL_FIRES_on_real_lean(cycler, gold, universe, tok):
    """THE POSITIVE CONTROL, and it is as necessary as the negative one.

    Amendment 1 made the rule strictly stricter, and a predicate that never fires passes
    `test_no_frame_of_a_GOLD_proof_is_ever_labelled_doomed` trivially. So one frame must still be
    labelled: `rfl` on a goal it cannot close is a COMPLETE tactic, fully resolved, sitting before
    the hole — its span ends left of `prefix_end`, its text is in every completion, and the goal it
    runs on is fixed by the prefix. That is exactly what family A claims and it must survive."""
    row = _plain_tactic_rows(gold)[0]
    proof = "by\n  rfl\n  exact trivial"
    ids = tok.encode(proof)
    mask_at = [i >= len(ids) - 2 for i in range(len(ids))]
    frame = [MASK_ID if m else t for t, m in zip(ids, mask_at)]
    r = render_partial(frame, [], tok.vocab_size, mask_at=mask_at, tokenizer=tok)
    cycler.fresh()
    v, lab = verify_partial(r.source, r.prefix, _target(row), row["deps"],
                            session=cycler.session, cache=cycler.cache, universe=universe,
                            prefix_end=r.prefix_end, n_holes_injected=len(r.holes),
                            tactic_mode=True)
    assert lab.doomed and lab.doom_reason == ELAB_IN_RESOLVED_TACTIC, (
        f"family A did not fire: reason={lab.doom_reason} kind={lab.error_kind} "
        f"first_err={lab.first_error_char} prefix_end={r.prefix_end} "
        f"spans={v.tactic_char_spans} source={r.source!r} errs={list(v.errors)[:1]}")


def test_family_C_an_inadmissible_prefix_is_doom_with_no_repl(gold, universe):
    """The cheapest sound label: a library name in a resolved position is in every completion, and
    this family costs no REPL at all."""
    row = _tactic_rows(gold)[0]
    # `Finset.sum_comm` and NOT `Nat.add_comm`, and the difference is the whole ambient boundary:
    # `NameUniverse` carries `premise_prefixes = ("Mathlib.",)`, so a core or Batteries lemma is
    # AMBIENT and can never be `outside_base`. Measured: `Nat.add_comm` reads admissible here.
    prefix = "by\n  exact Finset.sum_comm"
    ok, outside = prefix_admissibility(prefix, _target(row), [], universe)
    assert not ok and "Finset.sum_comm" in outside
    lab = classify(_v_stub(), prefix_end=len(prefix), n_holes_injected=1, tactic_mode=True,
                   prefix_outside_base=outside)
    assert lab.doomed and lab.doom_reason == INADMISSIBLE_PREFIX


def test_an_injected_sorry_cannot_itself_make_a_prefix_inadmissible(gold, universe):
    """`sorry` is ambient, checked rather than assumed — otherwise every hole would manufacture the
    very `outside_base` family C reads."""
    row = _tactic_rows(gold)[0]
    ok, outside = prefix_admissibility("by\n  sorry", _target(row), [], universe)
    assert ok and not outside, f"`sorry` read as a premise: {outside}"


def _v_stub():
    from scmd.lean.verify import Verdict
    return Verdict(status="incorrect", admissible=True, correct=False)
