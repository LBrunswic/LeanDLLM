"""§9's five arms: the name join, the acknowledgement, the drop arithmetic, and R1's floor.

The failure this file exists to exclude is a five-row ablation table in which one row is not what
its name says. That happens three ways and each has a test: an arm silently absent, two arms running
the same data condition, and a drop computed against a baseline that scored zero.
"""

from __future__ import annotations

import pytest

from scmd.common.schemas import ABLATIONS as SCHEMA_ARMS
from scmd.eval.ablations import (ARMS, AblationError, HEADLINE, WRAPPER_OF, arm, check_arm_names,
                                 deps_removed_floor, run_ablations)
from scmd.eval.harness import EvalHarness, EvalProtocol, ProofVerdict, TargetSpec

PROTOCOL = EvalProtocol(name="probe", n=2, ks=(1,), repair_rounds=0, pool=1, temperature=1.0)


# ══ the name join ════════════════════════════════════════════════════════════════════════════════
def test_the_arm_list_is_the_one_the_metric_store_validates_against():
    """`metrics.EvalKey` refuses an `ablation` outside `schemas.ABLATIONS`, so an arm invented here
    would be a row the store rejects at the END of a two-hour campaign."""
    assert ARMS == SCHEMA_ARMS
    assert len(ARMS) == 5 and HEADLINE in ARMS


def test_every_schema_arm_maps_to_a_real_wrapper_and_no_wrapper_is_orphaned():
    """Two spellings of one arm — the store's `names_opaque` and M2's `opaque_names` — is exactly how
    a scoreboard grows a sixth column. The join is written once and checked in both directions."""
    assert check_arm_names() == []


def test_the_headline_arm_maps_to_no_wrapper_and_that_is_a_value_not_a_missing_key():
    """`schemas.ABLATIONS` has five entries and `ablate.ABLATIONS` has four, and neither is wrong:
    the fifth arm is the corpus as shipped. A `dict.get` returning `None` for a TYPO would run
    `headline` five times and report five identical rows as a completed study."""
    assert WRAPPER_OF[HEADLINE] is None
    assert arm(HEADLINE) is None
    with pytest.raises(AblationError, match="unknown ablation arm"):
        arm("names_opaque_typo")


def test_deps_removed_cannot_be_built_without_saying_so_in_words():
    """`gates.toml`'s S6 `do_not_proceed_if` names the deps-removed builder being reachable by
    default. It is R1's control: a training run that enables it by accident learns to ignore the
    encoder, and every other number then means nothing."""
    from scmd.data.ablate import AblationError as M2Error

    with pytest.raises(M2Error):
        arm("deps_removed")
    assert arm("deps_removed", acknowledged=True) is not None


# ══ running the suite ════════════════════════════════════════════════════════════════════════════
def _stub_harness():
    return EvalHarness(sampler=_Sampler(), tokenizer=_Tok(), vocab_size=32)


class _Tok:
    def decode_codec(self, ids):
        return "".join(f"t{int(i)} " for i in ids)


class _Sampler:
    """Returns a fixed proof. The arms are supposed to differ in the DATA, so the sampler is held
    constant deliberately — anything the arms do differently has to arrive through `batch_for`."""

    class cfg:
        temperature = 1.0

    def sample(self, model, batch, generator=None):
        import torch

        from scmd.model.sample import Sampled

        y = torch.tensor([[10, 11]], dtype=torch.long)
        return Sampled(y=y, resolved_at=torch.zeros_like(y), steps_taken=1)


def _batch_for_all_identical(name, wrapper):
    import torch

    batch = {"target": torch.zeros(1, 2, dtype=torch.long)}
    return batch, [TargetSpec(decl="T", base_names=("a",), gold_deps=("a",))]


def _verify_ok(source, spec):
    return ProofVerdict(True, True, True, status="ok")


def _gen(seed: int = 0):
    """A seeded generator, because `EvalHarness.run` now refuses a tempered multi-draw without one
    (GAP-M7-005). `run_ablations` re-seeds it per arm, which is what keeps the five arms comparable
    — see its own comment: a shared ADVANCING generator would make five identical batches produce
    five different results."""
    import torch

    g = torch.Generator()
    g.manual_seed(seed)
    return g


class _DrawingSampler:
    """A sampler that actually CONSUMES the generator, which `_Sampler` deliberately does not.

    `_Sampler` returns a fixed proof, so it cannot see whether the arms shared a random stream — the
    invariant below would hold against it however `run_ablations` handled the RNG. This one draws,
    so five identical batches produce five identical proofs only if every arm started from the same
    generator state.
    """

    class cfg:
        temperature = 1.0

    def sample(self, model, batch, generator=None):
        import torch

        from scmd.model.sample import Sampled

        y = torch.randint(10, 12, (1, 2), generator=generator, dtype=torch.long)
        return Sampled(y=y, resolved_at=torch.zeros_like(y), steps_taken=1)


def test_every_arm_draws_from_the_same_random_stream_not_a_continuing_one():
    """A `torch.Generator` ADVANCES, so threading one through the arm loop gives arm 2 a different
    stream from arm 1 — and five arms handed byte-identical batches would return five different
    results with the difference reading as an ablation effect. `run_ablations` re-seeds per arm;
    this is the test that fails if it stops.

    Distinct from the invariant test below only in the sampler: that one holds the proof constant so
    it measures the DATA path, this one draws so it measures the RNG path. Both are needed, because
    a stub that ignores the generator cannot fail for the reason this test exists.
    """
    h = EvalHarness(_DrawingSampler(), tokenizer=_Tok(), vocab_size=32)
    suite = run_ablations(h, None, _verify_ok, batch_for=_batch_for_all_identical,
                          protocol=PROTOCOL, generator=_gen(), acknowledged=True)
    sources = {a: [c.source for c in suite.arms[a].result.targets[0].candidates]
               for a in suite.ran}
    first = sources[HEADLINE]
    differing = {a: s for a, s in sources.items() if s != first}
    assert not differing, (
        f"arms drew different proofs from identical batches: {differing} against {first}. The "
        "generator advanced across arms instead of being re-seeded, so §9's rel_drop would carry "
        "an RNG difference as an ablation effect.")


def test_the_arms_differ_only_in_what_batch_for_returns():
    """THE INVARIANT THE WHOLE DESIGN RESTS ON. `scmd.data.ablate`: "§9's arms differ in the DATA
    they see and in nothing else." Handing back the same batch for all five must produce five
    identical results — anything else means the harness or the model is ablation-aware."""
    suite = run_ablations(_stub_harness(), None, _verify_ok, batch_for=_batch_for_all_identical,
                          protocol=PROTOCOL, generator=_gen(), acknowledged=True)
    assert suite.complete and set(suite.ran) == set(ARMS)
    values = {a: suite.arms[a].pass_at_1 for a in suite.ran}
    assert len(set(values.values())) == 1, values
    assert all(suite.arms[a].rel_drop == 0.0 for a in suite.ran if a != HEADLINE)


def test_a_suite_without_the_headline_arm_is_refused():
    """Every other arm is reported as a drop against it. Four absolute numbers answer no §9
    question, and the arm most likely to be dropped for time is the one everything is relative to."""
    with pytest.raises(AblationError, match="must be in the arm list"):
        run_ablations(_stub_harness(), None, _verify_ok, batch_for=_batch_for_all_identical,
                      protocol=PROTOCOL, generator=_gen(), acknowledged=True, arms=("gold_only", "deps_removed"))


def test_deps_removed_is_not_silently_droppable_from_a_suite():
    """The mirror image of the S6 stop condition: a five-arm report that quietly contains four
    because the acknowledgement was forgotten. R1 decides whether the headline means anything."""
    with pytest.raises(AblationError, match="not silently droppable"):
        run_ablations(_stub_harness(), None, _verify_ok, batch_for=_batch_for_all_identical,
                      protocol=PROTOCOL, generator=_gen(), acknowledged=False)


def test_an_arm_outside_section_nines_five_is_refused():
    with pytest.raises(AblationError, match="not §9 arms"):
        run_ablations(_stub_harness(), None, _verify_ok, batch_for=_batch_for_all_identical,
                      protocol=PROTOCOL, generator=_gen(), acknowledged=True, arms=(HEADLINE, "paraphrase"))


def test_a_relative_drop_against_a_zero_baseline_is_undefined_rather_than_zero():
    """A model that solves nothing would otherwise look robust to every ablation: `(0 - 0) / 0`
    reported as 0.0 reads as "no change", which is the opposite of what it means."""
    def verify_none(source, spec):
        return ProofVerdict(False, True, False, status="incorrect")

    suite = run_ablations(_stub_harness(), None, verify_none, batch_for=_batch_for_all_identical,
                          protocol=PROTOCOL, generator=_gen(), acknowledged=True)
    assert suite.arms[HEADLINE].pass_at_1 == 0.0
    assert all(suite.arms[a].rel_drop is None for a in suite.ran if a != HEADLINE)


def test_the_drop_is_signed_because_the_opaque_names_arm_inverts_under_v1_2():
    """`plan/P7-eval/caveats.md` §7: randomised names are the DEFAULT, so the informative arm is
    REAL names and a large move in EITHER direction is name-surface sensitivity. An unsigned
    magnitude would erase which direction it moved."""
    calls = {"n": 0}

    def verify(source, spec):
        calls["n"] += 1
        # headline fails, every later arm passes — a NEGATIVE drop, i.e. the ablated arm doing better
        return ProofVerdict(calls["n"] > 2, True, calls["n"] > 2, status="ok")

    suite = run_ablations(_stub_harness(), None, verify, batch_for=_batch_for_all_identical,
                          protocol=PROTOCOL, generator=_gen(), acknowledged=True)
    assert suite.arms[HEADLINE].pass_at_1 == 0.0
    assert suite.arms["names_opaque"].pass_at_1 > 0.0


def test_the_suite_carries_one_protocol_for_every_arm():
    """Two arms evaluated at different `n` are two numbers that cannot be subtracted, which is the
    same reason every row names its protocol."""
    suite = run_ablations(_stub_harness(), None, _verify_ok, batch_for=_batch_for_all_identical,
                          protocol=PROTOCOL, generator=_gen(), acknowledged=True)
    assert {suite.arms[a].result.protocol.name for a in suite.ran} == {PROTOCOL.name}
    assert suite.as_dict()["protocol"]["protocol"] == PROTOCOL.name


# ══ R1's floor ═══════════════════════════════════════════════════════════════════════════════════
def _cites_base(source, spec):
    """§3's admissibility rule, with the premise universe closed over: `cites ⊆ BASE`."""
    named = [d for d in ("Nat.add_comm", "Nat.mul_comm") if d in source]
    outside = tuple(d for d in named if d not in spec.base_names)
    return ProofVerdict(verified=not outside, admissible=not outside, correct=True,
                        status="inadmissible" if outside else "ok", outside_base=outside)


def test_a_gold_proof_against_an_emptied_base_is_inadmissible():
    """`plan/P7-eval/objective.md`'s exit criterion, on the half that needs no elaborator. §3's
    `B ∪ A` clause is the only thing that makes "verified pass@k" the task §9 poses — `caveats.md`
    §5: "without stage 2 the metric measures a different task"."""
    specs = [TargetSpec(decl="A", base_names=("Nat.add_comm",), gold_deps=("Nat.add_comm",)),
             TargetSpec(decl="B", base_names=("Nat.mul_comm",), gold_deps=("Nat.mul_comm",))]
    out = deps_removed_floor(specs, ["exact Nat.add_comm", "exact Nat.mul_comm"], _cites_base)
    assert out.frac == 1.0 and out.n_eligible == 2 and out.offenders == []


def test_a_target_with_no_dependencies_is_counted_rather_than_scored():
    """25.8% of mathlib targets cite nothing (§3.1 [m]). A gold proof of one names no premise and is
    admissible against ANY base — counting it as a floor failure would report R1 broken on a fact
    about mathlib, and dropping it silently would hide that a quarter of the corpus cannot test R1
    at all."""
    specs = [TargetSpec(decl="A", base_names=("Nat.add_comm",), gold_deps=("Nat.add_comm",)),
             TargetSpec(decl="Z", base_names=(), gold_deps=())]
    out = deps_removed_floor(specs, ["exact Nat.add_comm", "rfl"], _cites_base)
    assert out.n == 2 and out.n_eligible == 1 and out.frac == 1.0
    assert out.as_dict()["n_no_deps"] == 1


def test_a_verifier_that_never_rejects_makes_the_floor_fail_and_names_the_offender():
    """The floor is evidence only if it can fail — the same reason the oracle has a negative half.
    A permissive verifier is the cheapest way to make every admissibility number meaningless."""
    specs = [TargetSpec(decl="A", base_names=("Nat.add_comm",), gold_deps=("Nat.add_comm",))]
    out = deps_removed_floor(specs, ["exact Nat.add_comm"],
                             lambda s, sp: ProofVerdict(True, True, True, status="ok"))
    assert out.frac == 0.0 and out.offenders == ["A"]


def test_the_floor_refuses_a_mismatched_proof_list():
    with pytest.raises(AblationError, match="against"):
        deps_removed_floor([TargetSpec(decl="A", base_names=("x",))], [], _cites_base)


# ══ the real wrappers, on real Example objects ═══════════════════════════════════════════════════
@pytest.mark.cpu_int
def test_each_wrapper_produces_a_distinct_data_condition_except_the_two_that_must_agree(tok16k):
    """`gold_only` is the identity at the pre-assembly layer by construction — distractors arrive at
    assembly — so it must equal `headline`, and the other three must not. Two arms that agree when
    they should not is a five-row table with two rows meaning one thing."""
    from scmd.eval.gate import ARM_V, _arm_examples, _signature

    examples = _arm_examples(tok16k)
    sigs = {}
    for name in ARMS:
        wrapper = arm(name, acknowledged=True)
        rows = [wrapper.apply(e, tokenizer=tok16k, vocab_size=ARM_V) if wrapper else e
                for e in examples]
        sigs[name] = _signature(rows)
    assert sigs["gold_only"] == sigs[HEADLINE]
    assert len({sigs[a] for a in ("deps_removed", "base_shuffled", "names_opaque")}) == 3
    assert sigs["deps_removed"] != sigs[HEADLINE]


@pytest.mark.cpu_int
def test_deps_removed_empties_base_and_puts_the_premise_back_into_the_proof(tok16k):
    """The wrapper's contract, checked here because R1's whole reading depends on it: the two arms
    stay comparable — same target, same proof — and differ only in whether BASE carries the
    premises. A pointer id with no slot would raise in `render_proof` instead."""
    from scmd.eval.gate import ARM_V, _arm_examples

    ex = _arm_examples(tok16k)[0]
    out = arm("deps_removed", acknowledged=True).apply(ex, tokenizer=tok16k, vocab_size=ARM_V)
    assert list(out.deps) == [] and list(out.premises) == []
    assert all(i < ARM_V for i in out.proof), "a pointer survived into a BASE-less example"
    assert len(out.proof) > len(ex.proof), "the premise text did not go back into the proof"


@pytest.fixture(scope="module")
def tok16k():
    from scmd.tok.hf import LeanTokenizer

    return LeanTokenizer.from_artifact("ms16k")
