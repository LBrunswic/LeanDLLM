"""The R4 pipeline: protocol, render, verdict, repair seam, pass@k.

Every test here is named after the failure it excludes, and the failures are the ones that would
produce a PLAUSIBLE number rather than an exception. A harness that raises is a harness someone
fixes; a harness that scores a proof against the wrong target's BASE, or renders the randomised
name Lean has never heard of, or reports a probe's pass@1 beside a full campaign's, produces a
table that reads correctly and is wrong.
"""

from __future__ import annotations

import pytest

from scmd.common.schemas import K_MAX, PASSK_KS, PASSK_N
from scmd.eval.harness import (CORRUPTION, FULL, PROBE, PROTOCOLS, Candidate, EvalError,
                               EvalHarness, EvalProtocol, OracleRow, ProofVerdict, TargetSpec,
                               TokenLocaliser, corrupt_proof, gold_oracle, pointer_names,
                               render_candidate)

V = 16384


class _Tok:
    """A decoder over a toy id space. `render_proof` needs `decode_codec` and nothing else.

    Deliberately not the real artifact: these tests are about the harness's own logic, they run in
    the `unit` tier's 90 s budget, and loading a 16k-merge BPE per test would spend that budget on
    a component S4/S5 already pin. The tests that DO need the shipped tokenizer are marked `cpu_int`
    below and say so.
    """

    WORDS = {10: "exact", 11: " ", 12: "h", 13: "\n  ", 14: "simp", 15: "["}

    def decode_codec(self, ids):
        return "".join(self.WORDS.get(int(i), "?") for i in ids)


def _spec(decl="Scmd.t", base=("Nat.add_comm", "Nat.mul_comm"), gold=("Nat.add_comm",), **kw):
    return TargetSpec(decl=decl, base_names=tuple(base), gold_deps=tuple(gold), **kw)


def _gen(seed: int = 0):
    """A seeded CPU generator, because `run` now REFUSES a tempered multi-draw without one.

    GAP-M7-005's contract reaches these tests rather than only the CLI, which is the point: every
    caller that draws more than once above temperature 0 has to say which stream it drew from. CPU
    is right here — there is no model and no device to match — while the run path builds it on the
    model's device so `_categorical` does not pull the softmax back across PCIe.
    """
    import torch

    g = torch.Generator()
    g.manual_seed(seed)
    return g


# ══ the protocol ═════════════════════════════════════════════════════════════════════════════════
def test_the_two_shipped_protocols_are_the_ones_the_plan_pins():
    """§9's `n` is pinned at 64 with `k in {1, 8, 32}`, and the probe is `n = 4` with no repair.

    A protocol whose numbers drift from the plan's table is how two figures from different shapes
    end up in one column.
    """
    assert FULL.n == PASSK_N and FULL.ks == PASSK_KS and FULL.repair_rounds == 4
    assert PROBE.n == 4 and PROBE.ks == (1,) and PROBE.repair_rounds == 0
    assert PROBE.every_n_epochs == 10 and PROBE.pool == 4 and FULL.pool == 16
    assert set(PROTOCOLS) == {"probe", "full"}


def test_a_probe_cannot_declare_a_k_its_n_cannot_support():
    """pass@8 at n=4 is not a smaller pass@8. `pass_at_k` raises on it, and so does the protocol —
    at configuration time, before the GPU is spent producing samples nobody can use."""
    with pytest.raises(EvalError, match="needs n > k"):
        EvalProtocol(name="bad", n=4, ks=(1, 8), repair_rounds=0, pool=1, temperature=1.0)


def test_a_greedy_protocol_above_one_sample_is_refused():
    """64 identical greedy draws make pass@64 equal pass@1 — a number that reads as a measurement
    of parallel search and measures nothing. `sample.py` names the failure; this refuses it."""
    with pytest.raises(EvalError, match="IDENTICAL greedy"):
        EvalProtocol(name="greedy", n=64, ks=(1,), repair_rounds=0, pool=1, temperature=0.0)


def test_a_protocol_with_no_k_is_refused():
    with pytest.raises(EvalError, match="no k values"):
        EvalProtocol(name="empty", n=8, ks=(), repair_rounds=0, pool=1, temperature=1.0)


def test_every_emitted_row_names_its_protocol():
    """`plan/P7-eval/gates.md`: a row that does not say which protocol produced it will eventually
    be compared to one from the other. The label is on the row, not in a caption."""
    res = _result(PROBE, [(4, 1), (4, 4), (4, 0)])
    rows = res.as_rows()
    assert rows and all(r["protocol"] == "probe" for r in rows)
    assert all(r["n"] for r in rows if r["metric"].startswith("pass@"))


def test_the_harness_labels_rows_with_the_estimator_the_store_accepts():
    """`metrics.log_eval` refuses a pass@k row whose estimator is not exactly `chen2021codex`. The
    constant is declared in two modules that do not import each other, so it is pinned here rather
    than kept equal by care."""
    from scmd.train.metrics import PASSK_ESTIMATOR as STORE

    from scmd.eval.harness import PASSK_ESTIMATOR as HARNESS

    assert HARNESS == STORE
    rows = _result(PROBE, [(4, 2)]).as_rows()
    assert all(r["estimator"] == STORE for r in rows if r["metric"].startswith("pass@"))


def test_a_k_the_protocol_never_declared_cannot_be_asked_for_after_the_fact():
    """A `k` chosen after seeing the samples is a `k` chosen for its value — WR-20's move, applied
    to the one number the project is quoted on."""
    res = _result(PROBE, [(4, 2)])
    with pytest.raises(EvalError, match="not declared by protocol"):
        res.pass_at_k(2)


def _result(protocol, ns_cs):
    from scmd.eval.harness import EvalResult, TargetResult

    targets = []
    for i, (n, c) in enumerate(ns_cs):
        t = TargetResult(decl=f"T{i}", protocol=protocol.name)
        for j in range(n):
            t.candidates.append(Candidate(
                index=j, ids=(10,), source="exact h",
                verdict=ProofVerdict(verified=j < c, admissible=True, correct=j < c,
                                     status="ok" if j < c else "incorrect")))
        targets.append(t)
    return EvalResult(protocol=protocol, targets=targets)


# ══ the spec ═════════════════════════════════════════════════════════════════════════════════════
def test_a_gold_dependency_outside_base_is_refused():
    """§3's sufficiency guarantee is that a proof exists using only BASE + A. A gold dep the
    assembler failed to place would make premise recall a measurement of the assembler."""
    with pytest.raises(EvalError, match="sufficiency guarantee"):
        TargetSpec(decl="T", base_names=("a",), gold_deps=("b",))


def test_more_base_slots_than_the_pointer_head_has_logits_is_refused():
    with pytest.raises(EvalError, match="K_MAX"):
        TargetSpec(decl="T", base_names=tuple(f"p{i}" for i in range(K_MAX + 1)))


def test_the_pointer_renders_the_real_name_not_the_one_the_model_read():
    """THE R4 LAYER, IN ONE ASSERTION. The model conditions on randomised slot names and Lean
    resolves real constants; `render_proof(base_names=…)` is where the two are joined. Passing the
    randomised name would make every arm score 0.000 against a name Lean has never heard of, and a
    double zero reads as a legitimate comparison."""
    spec = _spec(slot_names=("scmdFooBar", "scmdBazQux"))
    src = render_candidate([10, 11, V + 0], spec, V, tokenizer=_Tok())
    assert "Nat.add_comm" in src and "scmdFooBar" not in src


def test_an_out_of_range_pointer_is_recorded_as_an_invariant_failure_not_a_wrong_proof():
    """§5.3 puts `-inf` on every pad slot, so this cannot happen unless the mask or the shuffle is
    broken. Rendering it as text would charge an infrastructure failure to the model's pass@k."""
    h = EvalHarness(sampler=None, tokenizer=_Tok(), vocab_size=V)
    cand = h._score([V + 9], _spec(), lambda s, sp: ProofVerdict(True, True, True), 0)
    assert cand.render_error and cand.verdict.status == "render-error"
    assert not cand.verified


def test_only_pointer_ids_count_as_a_premise_selection():
    """§5.3 gives the pointer head exclusive rights to naming a BASE member. A premise spelled out
    as vocabulary tokens is the vocabulary head doing the pointer head's job, and counting it would
    credit §9's premise precision to the wrong mechanism."""
    spec = _spec()
    assert pointer_names([10, V + 1, 11], spec, V) == ["Nat.mul_comm"]
    assert pointer_names([10, 11, 12], spec, V) == []


# ══ verdicts ═════════════════════════════════════════════════════════════════════════════════════
def test_correct_but_inadmissible_is_its_own_state():
    """The failure that silently inflates a score: Lean accepts the proof and BASE was not honoured.
    GAP-M2-009 withdrew the claim that any substrate makes admissibility structural."""
    c = Candidate(index=0, ids=(), source="",
                  verdict=ProofVerdict(verified=False, admissible=False, correct=True,
                                       status="inadmissible", outside_base=("Nat.foo",)))
    assert c.correct_but_inadmissible and c.inadmissible and not c.verified


def test_the_admissibility_rejection_rate_is_reported_beside_pass_at_k():
    """§9 requires it and `plan/P7-eval/gates.md` calls it a fact about the task rather than a
    diagnostic. A result object that could produce pass@k without it would let a report omit it."""
    from scmd.eval.harness import EvalResult, TargetResult

    t = TargetResult(decl="T", protocol="probe")
    for j in range(4):
        t.candidates.append(Candidate(
            index=j, ids=(), source="",
            verdict=ProofVerdict(verified=False, admissible=j >= 2, correct=True,
                                 status="inadmissible" if j < 2 else "incorrect")))
    res = EvalResult(protocol=PROBE, targets=[t])
    assert res.admissibility_rejection_rate == 0.5
    assert res.correct_but_inadmissible_rate == 0.5
    keys = {r["metric"] for r in res.as_rows()}
    assert "admissibility_rejection_rate" in keys


def test_a_verdict_that_localises_nothing_is_not_an_error_state():
    """An axiom violation, a stage-1 rejection and a timeout all fail without a position, and so
    does every verdict from a verifier built with `localise=False`. `None` has to be a first-class
    answer or the repair loop's documented degradation becomes an exception."""
    assert not ProofVerdict(False, False, False).localised
    assert ProofVerdict(False, False, False, error_char=3).localised


def test_from_m1_reads_a_verdict_without_importing_m1():
    """The adapter is duck-typed on purpose: `scmd.eval.harness` must import on a host with no Lean
    toolchain, and a type annotation naming `scmd.lean.verify.Verdict` would put it on the path."""
    class _V:
        verified, admissible, correct = False, False, True
        status, outside_base, n_sorries = "inadmissible", ("X",), 0
        errors, axioms_ok, decided_at, elapsed_s = ("boom",), True, "stage1", 0.5

    v = ProofVerdict.from_m1(_V(), error_char=7)
    assert v.status == "inadmissible" and v.outside_base == ("X",) and v.error_char == 7
    assert v.decided_at == "stage1" and not v.verified


# ══ localisation ═════════════════════════════════════════════════════════════════════════════════
@pytest.mark.cpu_int
def test_the_localiser_maps_a_character_offset_onto_the_token_that_covers_it(tok16k):
    """`repair.py` takes a TOKEN index; Lean reports characters. The conversion goes through M4's
    `align_spans`, which is the function `tok.span_alignment_frac_s5` was measured on — a second
    implementation here would be a second alignment nobody measured."""
    src = "by\n  rw [h]\n  exact trivial"
    loc = TokenLocaliser(tok16k)
    at = src.index("exact")
    idx = loc.error_token(src, ProofVerdict(False, True, False, error_char=at))
    ids = tok16k.encode(src)
    assert idx is not None and 0 <= idx < len(ids)
    assert "exact" in tok16k.decode_codec(ids[idx:idx + 2])


@pytest.mark.cpu_int
def test_a_position_outside_the_candidate_produces_no_token_rather_than_a_plausible_one(tok16k):
    """Lean can complain at the declaration header, which is TARGET's text. Clamping that to token 0
    would re-mask the first tactic for an error that is not in the proof at all."""
    loc = TokenLocaliser(tok16k)
    src = "by simp"
    assert loc.error_token(src, ProofVerdict(False, True, False, error_char=999)) is None
    assert loc.error_token(src, ProofVerdict(False, True, False, error_char=None)) is None


@pytest.mark.cpu_int
def test_a_span_outside_the_candidate_is_dropped_not_clamped(tok16k):
    """C3's locality claim is that EXACTLY the enclosing span is re-masked. A span widened to the
    block edge would satisfy the letter of `repair_locality_exact` and break what it means."""
    loc = TokenLocaliser(tok16k)
    src = "by simp"
    v = ProofVerdict(False, True, False, tactic_spans=((3, 7, 0), (100, 200, 0), (5, 5, 0)))
    spans = loc.spans(src, v)
    assert len(spans) == 1 and spans[0].end > spans[0].start


def test_no_spans_means_no_spans_rather_than_the_whole_proof():
    """`repair.py`'s `no-enclosing-span` stop exists so the loop never re-masks everything, and it
    is reached by an EMPTY span list — the state a verifier built without `localise` produces."""
    assert TokenLocaliser(_Tok()).spans("by simp", ProofVerdict(False, True, False)) == []


# ══ the oracle ═══════════════════════════════════════════════════════════════════════════════════
@pytest.mark.cpu_int
def test_the_oracle_round_trips_every_committed_gold_proof_through_the_pointer_alphabet(
        tok16k, gold_rows, fixture_sha):
    """The half of `[S15]`'s `do_not_proceed_if` that needs no elaborator, over the real fixtures.

    `dep_occurrences -> gold_labels -> render_proof` must reproduce `canonical_text` exactly. If it
    does not, the oracle fails for a reason that has nothing to do with Lean, and finding that out
    on node1 after a REPL pass would be the expensive way round.
    """
    from scmd.eval.gate import render_roundtrip

    fixture_sha("tests/fixtures/gold_oracle.jsonl")
    out = render_roundtrip(gold_rows, tokenizer=tok16k, vocab_size=V)
    assert out["n"] == 200
    assert out["frac"] == 1.0, out["failures"]


@pytest.mark.cpu_int
def test_the_oracle_can_fail_and_the_negative_half_is_what_proves_it(tok16k, gold_rows):
    """An oracle that cannot say no is not evidence, and the cheapest way to build one is a
    permissive verifier. This drives the same path with a verifier that refuses the corruption and
    asserts the corrupted rate is 0.0 while the clean rate is 1.0."""
    rows = [OracleRow(spec=TargetSpec(decl=r["full_name"], base_names=tuple(r["deps"]),
                                      gold_deps=tuple(r["deps"])),
                      proof_source=r["proof_source"],
                      has_tactic_proof=bool(r["has_tactic_proof"]))
            for r in gold_rows[:20]]

    def verify(source, spec):
        bad = CORRUPTION in source
        return ProofVerdict(verified=not bad, admissible=True, correct=not bad,
                            status="incorrect" if bad else "ok")

    clean = gold_oracle(rows, verify, tokenizer=tok16k, vocab_size=V)
    dirty = gold_oracle(rows, verify, tokenizer=tok16k, vocab_size=V, corrupt=True)
    assert clean.rate == 1.0 and clean.render_exact_frac == 1.0
    assert dirty.rate == 0.0
    assert dirty.n == clean.n == 20


def test_a_corrupted_proof_still_parses_so_the_failure_is_an_elaboration_failure():
    """Corrupting by truncation would fail at the parser and leave "does the elaborator actually
    run" untested — the exact hole that makes a permissive verifier look like a working one."""
    tactic = corrupt_proof("by\n  simp", has_tactic_proof=True)
    term = corrupt_proof("rfl", has_tactic_proof=False)
    assert tactic.startswith("by\n  simp") and tactic.rstrip().endswith(CORRUPTION)
    assert CORRUPTION in term and term.startswith("(rfl")


def test_the_corruption_name_is_long_enough_not_to_collide_with_a_future_declaration():
    """A short one could become a real name, and the corrupted arm would start verifying — which
    would be reported as the oracle being broken rather than as the corruption being stale."""
    assert len(CORRUPTION) > 20 and CORRUPTION.startswith("scmd_")


# ══ the run loop ═════════════════════════════════════════════════════════════════════════════════
def test_specs_and_the_batch_are_joined_positionally_and_a_mismatch_raises():
    """A spec joined to the wrong example scores a proof against another target's BASE, which reads
    as a premise-selection failure rather than as a wiring bug."""
    import torch

    h = EvalHarness(sampler=None, tokenizer=_Tok(), vocab_size=V)
    batch = {"target": torch.zeros(3, 4, dtype=torch.long)}
    with pytest.raises(EvalError, match="positional"):
        h.run(None, batch, [_spec()], lambda s, sp: ProofVerdict(True, True, True),
              protocol=PROBE)


def test_specs_from_assembled_keeps_the_two_name_lists_apart():
    """`Assembled.names` is what Lean resolves; `Assembled.slot_names` is what the model read. A
    conversion that collapsed them would silently make the harness render the wrong one."""
    from scmd.eval.harness import specs_from_assembled

    class _A:
        decl = "Scmd.t"
        names = ["Nat.add_comm", "Nat.mul_comm"]
        slot_names = ["scmdAlpha", "scmdBeta"]
        slot_of = [0]

    specs = specs_from_assembled([_A()], {"Scmd.t": {"module": "M"}})
    assert specs[0].base_names == ("Nat.add_comm", "Nat.mul_comm")
    assert specs[0].slot_names == ("scmdAlpha", "scmdBeta")
    assert specs[0].gold_deps == ("Nat.add_comm",)
    assert specs[0].context["module"] == "M"


# ══ end to end: sample -> render -> verify -> repair -> record ═══════════════════════════════════
LY, LT, LP, KK, TV = 8, 4, 4, 2, 32


class _Cfg:
    causal, ly, vocab_size, k_max = False, LY, TV, KK


class _Wants:
    """Predicts a fixed gold inside a hole and leaves resolved positions alone.

    The same instrument `s10_gate.repair_locality` uses and for the same reason: a real `Scmd` at
    random init predicts arbitrary tokens outside the hole, so a locality pass would be luck, and a
    stub that simply agreed with the surviving proof would satisfy locality without carry-over
    having done anything.
    """

    def __init__(self, gold):
        self.cfg = _Cfg()
        self.gold = gold

    def encode(self, *a, **k):
        return None

    def decode(self, enc, y, **k):
        import torch

        from scmd.common.schemas import MASK_ID

        lg = torch.full((int(y.shape[0]), LY, TV + KK), -8.0)
        lg[..., MASK_ID] = float("-inf")
        for i in range(int(y.shape[0])):
            for j in range(LY):
                lg[i, j, int(self.gold[i, j]) if int(y[i, j]) == MASK_ID else int(y[i, j])] = 9.0
        return lg


def _e2e_batch(b, gold):
    import torch

    return {"target": torch.full((b, LT), 9, dtype=torch.long),
            "target_mask": torch.ones(b, LT, dtype=torch.bool),
            "premise": torch.full((b, KK, LP), 9, dtype=torch.long),
            "premise_len": torch.full((b, KK), LP),
            "premise_mask": torch.ones(b, KK, dtype=torch.bool),
            "proof": gold}


def test_the_pipeline_records_one_candidate_per_draw_per_target():
    """assemble -> sample n -> render -> verify -> record, with `n` honestly equal to the draws.

    `c` is the count that reaches `pass_at_k` and nothing else is, so a draw that produced a render
    error or an inadmissible verdict must still be one of the `n`.
    """
    import torch

    from scmd.model.sample import ConfidenceSampler, SamplerConfig

    torch.manual_seed(0)
    gold = torch.randint(10, TV, (2, LY))
    h = EvalHarness(ConfidenceSampler(SamplerConfig(steps=2)), tokenizer=_Tok(), vocab_size=TV)
    protocol = EvalProtocol(name="probe", n=3, ks=(1,), repair_rounds=0, pool=1, temperature=1.0)
    seen = []

    def verify(source, spec):
        seen.append((spec.decl, source))
        return ProofVerdict(verified=len(seen) % 2 == 0, admissible=True,
                            correct=len(seen) % 2 == 0, status="ok")

    res = h.run(_Wants(gold), _e2e_batch(2, gold), [_spec("A"), _spec("B")], verify,
                protocol=protocol, generator=_gen())
    assert res.n_targets == 2 and res.n_candidates == 6
    assert all(t.n == 3 for t in res.targets)
    assert {d for d, _ in seen} == {"A", "B"}
    assert 0.0 <= res.pass_at_k(1) <= 1.0


def test_the_repair_loop_is_driven_through_the_injected_verifier_and_stays_local():
    """C3, through the harness: the verifier names a position, the enclosing span is re-masked, and
    every other position comes back bitwise unchanged. The seam is `TokenLocaliser` — M3 still never
    learns that Lean exists, and M1 still returns characters."""
    import torch

    from scmd.model.repair import RepairLoop
    from scmd.model.sample import ConfidenceSampler, SamplerConfig

    torch.manual_seed(0)
    gold = torch.randint(10, TV, (1, LY))

    class _Loc:
        """Spans and a position in TOKEN space directly — the harness's own adapter is exercised in
        the alignment tests above; here the question is whether the loop is wired to it at all."""

        def spans(self, source, verdict):
            from scmd.model.noise import Span

            return [Span(0, 4), Span(4, LY)]

        def error_token(self, source, verdict):
            return verdict.error_char

    def verify(source, spec):
        # Always fails, and always says WHERE — inside the second span. What is being asserted is
        # that the loop got past `no-error-position` and past `no-enclosing-span`, i.e. that the
        # localiser is wired to both of `repair.py`'s inputs.
        return ProofVerdict(False, True, False, status="incorrect", error_char=5)

    h = EvalHarness(ConfidenceSampler(SamplerConfig(steps=2)), tokenizer=_Tok(), vocab_size=TV,
                    repair=RepairLoop(ConfidenceSampler(SamplerConfig(steps=2)), rounds=2),
                    localiser=_Loc())
    protocol = EvalProtocol(name="full", n=2, ks=(1,), repair_rounds=2, pool=1, temperature=1.0)
    res = h.run(_Wants(gold), _e2e_batch(1, gold), [_spec("A")], verify, protocol=protocol,
                generator=_gen())
    assert res.repair_reasons, "the loop recorded no stop reason at all"
    assert "no-error-position" not in res.repair_reasons, res.repair_reasons
    assert "no-enclosing-span" not in res.repair_reasons, res.repair_reasons
    assert sum(res.repair_reasons.values()) == 2, res.repair_reasons


def test_a_verifier_that_localises_nothing_makes_the_repair_stop_named_rather_than_silent():
    """The default `lean_verifier` carries no position (GAP-M7-003), so every repair round would
    otherwise end in a flat curve with no attribution. `no-error-position` is the recorded reason,
    and a flat curve at S15 has to be attributable rather than merely observed."""
    import torch

    from scmd.model.repair import RepairLoop
    from scmd.model.sample import ConfidenceSampler, SamplerConfig

    torch.manual_seed(0)
    gold = torch.randint(10, TV, (1, LY))
    h = EvalHarness(ConfidenceSampler(SamplerConfig(steps=2)), tokenizer=_Tok(), vocab_size=TV,
                    repair=RepairLoop(ConfidenceSampler(SamplerConfig(steps=2)), rounds=2))
    protocol = EvalProtocol(name="full", n=2, ks=(1,), repair_rounds=2, pool=1, temperature=1.0)
    res = h.run(_Wants(gold), _e2e_batch(1, gold), [_spec("A")],
                lambda s, sp: ProofVerdict(False, True, False, status="incorrect"),
                protocol=protocol, generator=_gen())
    assert res.repair_reasons == {"no-error-position": 2}


def test_two_examples_decoding_to_the_same_proof_are_not_scored_against_one_base():
    """`by simp` is a whole proof, so two targets in one batch can decode identically. The repair
    loop memoises verdicts to avoid re-elaborating what this draw already verified; keying that
    cache on the ids alone would score one target's proof against another's BASE."""
    import torch

    from scmd.model.repair import RepairLoop
    from scmd.model.sample import ConfidenceSampler, SamplerConfig

    torch.manual_seed(0)
    gold = torch.randint(10, TV, (1, LY)).expand(2, LY).contiguous()
    seen = []

    def verify(source, spec):
        seen.append(spec.decl)
        return ProofVerdict(True, True, True, status="ok")

    h = EvalHarness(ConfidenceSampler(SamplerConfig(steps=2)), tokenizer=_Tok(), vocab_size=TV,
                    repair=RepairLoop(ConfidenceSampler(SamplerConfig(steps=2)), rounds=1))
    protocol = EvalProtocol(name="full", n=2, ks=(1,), repair_rounds=1, pool=1, temperature=1.0)
    h.run(_Wants(gold), _e2e_batch(2, gold), [_spec("A"), _spec("B", base=("Nat.foo",), gold=())],
          verify, protocol=protocol, generator=_gen())
    assert set(seen) == {"A", "B"}, f"a cached verdict crossed targets: {seen}"


# ══ the import surface ═══════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("module", ["scmd.eval.harness", "scmd.eval.ablations"])
def test_importing_the_harness_pulls_in_neither_lean_nor_a_tensor_library(module):
    """M7 is where M1 and M3 meet, and the meeting has to happen at CALL time rather than at import.

    Two things depend on it. `scmd.eval.gate`'s CPU rows — the render round trip, the estimator
    hygiene, R1's stage-1 floor — must run on a host with no Lean toolchain, which is where S15 was
    built. And `scmd.eval.harness` is imported by the probe protocol inside a training run, where
    dragging in a REPL module at import is a surprise nobody budgeted for.

    So `scmd.lean`, torch and the tokenizer backends are all function-local, and this asserts it in
    a FRESH interpreter — pytest has already imported torch in-process, so `sys.modules` here would
    say nothing at all.
    """
    import json
    import subprocess
    import sys
    from pathlib import Path

    code = (f"import {module}, sys, json\n"
            "print(json.dumps(sorted({m.split('.')[0] for m in sys.modules} | "
            "{m for m in sys.modules if m.startswith('scmd.')})))\n")
    proc = subprocess.run([sys.executable, "-c", code], cwd=str(Path(__file__).parents[2]),
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr
    got = set(json.loads(proc.stdout.strip().splitlines()[-1]))
    leaked = sorted(got & {"torch", "numpy", "tokenizers"})
    leaked += sorted(m for m in got if m.startswith("scmd.lean") or m.startswith("scmd.model"))
    assert not leaked, f"{module} pulled in {leaked} at import time"


# ══ fixtures ═════════════════════════════════════════════════════════════════════════════════════
@pytest.fixture(scope="module")
def tok16k():
    from scmd.tok.hf import LeanTokenizer

    return LeanTokenizer.from_artifact("ms16k")


@pytest.fixture(scope="module")
def gold_rows(repo):
    import json

    path = repo / "tests" / "fixtures" / "gold_oracle.jsonl"
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


# ── the protocol's temperature must reach every sampler, not only the one with a `cfg` ───────────
class _RecordingSampler:
    """A sampler that reports the temperature it was actually asked for."""

    def __init__(self, *, has_cfg: bool) -> None:
        from dataclasses import dataclass as _dc

        self.seen: list[float] = []
        if has_cfg:
            from scmd.model.sample import SamplerConfig

            self.cfg = SamplerConfig(steps=2, temperature=0.0)
        else:
            self.temperature = 0.0                      # `ArSampler`'s shape

    def sample(self, model, batch, *, generator=None):
        import torch

        from scmd.model.sample import Sampled

        t = self.cfg.temperature if hasattr(self, "cfg") else self.temperature
        self.seen.append(float(t))
        b = int(batch["target"].shape[0])
        y = torch.zeros(b, LY, dtype=torch.long)
        return Sampled(y=y, resolved_at=torch.zeros(b, LY, dtype=torch.long), steps_taken=1,
                       would_revise=0, forced=0)


@pytest.mark.parametrize("has_cfg", [True, False])
def test_the_protocols_temperature_reaches_a_sampler_that_keeps_it_on_itself(has_cfg):
    """`ArSampler` carries `self.temperature`, not `self.cfg` — and `_draw` used to skip it.

    Its default is 0.0, so §9's matched AR arm drew `n` IDENTICAL greedy proofs and reported them as
    `n` samples: pass@k that is really pass@1 repeated, on the arm R4 compares SCMD against. It is
    the precise failure `EvalProtocol.__post_init__` refuses at configuration, reaching the run
    through the one door that check does not cover. Parametrised over both sampler shapes so the
    fix cannot regress for either.
    """
    import torch

    from scmd.eval.harness import EvalProtocol

    proto = EvalProtocol(name="temp-probe", n=3, ks=(1,), repair_rounds=0, pool=1,
                         temperature=0.8)
    s = _RecordingSampler(has_cfg=has_cfg)
    h = EvalHarness(s, tokenizer=_Tok(), vocab_size=V)
    batch = {"target": torch.zeros(2, 4, dtype=torch.long),
             "premise_mask": torch.ones(2, 1, dtype=torch.bool)}
    h.run(None, batch, [_spec(), _spec()], lambda src, sp: ProofVerdict(True, True, True),
          protocol=proto, generator=_gen())
    assert s.seen, "the sampler was never called"
    assert set(s.seen) == {0.8}, f"drew at {sorted(set(s.seen))} rather than the protocol's 0.8"


def test_a_sampler_whose_temperature_cannot_be_set_is_refused_rather_than_drawn_from():
    """Silence is the failure mode here: a sampler the protocol cannot reach produces `n` identical
    candidates and nothing in the numbers says so. Refuse it where it is noticed."""
    import torch

    class _Opaque:
        def sample(self, model, batch, *, generator=None):  # pragma: no cover - must not run
            raise AssertionError("should have been refused before sampling")

    h = EvalHarness(_Opaque(), tokenizer=_Tok(), vocab_size=V)
    batch = {"target": torch.zeros(1, 4, dtype=torch.long),
             "premise_mask": torch.ones(1, 1, dtype=torch.bool)}
    with pytest.raises(EvalError, match="temperature"):
        h.run(None, batch, [_spec()], lambda src, sp: ProofVerdict(True, True, True),
              protocol=PROBE)


# ── GAP-M7-004 / GAP-M7-005: the FULL campaign's silent doors, pinned red until they refuse ──────
class _InertRepair:
    """A repair loop the harness can hold: its own sampler (T = 0 by default, like the real
    `RepairLoop()`), and a `.run` that changes nothing so only the WIRING is under test."""

    def __init__(self) -> None:
        from scmd.model.sample import SamplerConfig

        class _S:
            cfg = SamplerConfig(steps=2, temperature=0.0)

        self.sampler = _S()

    def run(self, model, batch, y, spans, verify_fn):
        class _R:
            records = []

        return _R()


def _repair_protocol():
    from scmd.eval.harness import EvalProtocol

    return EvalProtocol(name="repair-probe", n=2, ks=(1,), repair_rounds=4, pool=1,
                        temperature=0.8)


def test_a_protocol_that_asks_for_repair_is_refused_when_no_repair_loop_is_wired():
    """GAP-M7-004's first half, CLOSED 2026-08-09. This was `xfail(strict)` until the guard landed.

    `harness.py`'s guard used to read `if protocol.repair_rounds and self.repair is not None` — a
    protocol asking for 4 repair rounds against a harness holding none ran zero rounds and said
    nothing. FULL carries `repair_rounds = 4` and the CLI path constructs the harness with no
    `repair=` at all, so §9's C3 repair-yield diagnostic would silently never be measured. The
    headline was safe by pre-registration (`repair_rounds_headline = 0`); the DIAGNOSTIC was the
    silent loss. Same failure family as the `_draw` refusal above: a door the config check does
    not cover.

    NOTE what is NOT refused, because it looks like the same defect and is not: a harness with a
    repair loop and no `localiser=`. Every candidate then stops at `no-error-position`, which
    `repair_reasons` RECORDS —
    `test_a_verifier_that_localises_nothing_makes_the_repair_stop_named_rather_than_silent` asserts
    that as wanted behaviour. Attributable is not silent, and only silent is refused here.
    """
    import torch

    h = EvalHarness(_RecordingSampler(has_cfg=True), tokenizer=_Tok(), vocab_size=V)
    batch = {"target": torch.zeros(1, 4, dtype=torch.long),
             "premise_mask": torch.ones(1, 1, dtype=torch.bool)}
    # THE GENERATOR IS LOAD-BEARING HERE, and not for the reason it is everywhere else. Without it
    # GAP-M7-005's refusal fires first and its message interpolates `protocol.name` — which is
    # "repair-probe" — so `match="repair"` matches, the test XPASSes and GAP-M7-004 reads as fixed
    # when nothing about repair changed. Passing one takes that door out of the way so this test
    # measures the guard it is named after.
    with pytest.raises(EvalError, match="repair"):
        h.run(None, batch, [_spec()], lambda src, sp: ProofVerdict(True, True, True),
              protocol=_repair_protocol(), generator=_gen())


def test_the_protocols_temperature_reaches_the_repair_loops_sampler_too():
    """GAP-M7-004's second half, CLOSED 2026-08-09. Also `xfail(strict)` until `_set_temperature`.

    `RepairLoop()` builds its own `ConfidenceSampler()` at `temperature = 0.0` (`repair.py`), and
    nothing on the run path touched it: a campaign drawing candidates at 0.7 would repair them at
    0.0, so `[S17]`'s repair-yield diagnostic would measure a deterministic re-run and call it
    repair. The contract: whatever `_draw` does to `self.sampler`, it does to `self.repair.sampler`
    — or refuses the pair.

    THE GENERATOR IS LOAD-BEARING AND WAS MISSING WHILE THIS WAS AN XFAIL, which is a small lesson
    about strict-xfail bookkeeping: at `temperature = 0.8, n = 2` with no generator, GAP-M7-005's
    refusal fires first and the test would keep failing for a reason that has nothing to do with
    the thing it is named after. An xfail hides which of two defects it is currently observing, so
    the two must be separated in the commit that closes either.
    """
    import torch

    rep = _InertRepair()
    h = EvalHarness(_RecordingSampler(has_cfg=True), tokenizer=_Tok(), vocab_size=V, repair=rep)
    batch = {"target": torch.zeros(1, 4, dtype=torch.long),
             "premise_mask": torch.ones(1, 1, dtype=torch.bool)}
    h.run(None, batch, [_spec()], lambda src, sp: ProofVerdict(True, True, True),
          protocol=_repair_protocol(), generator=_gen())
    assert rep.sampler.cfg.temperature == pytest.approx(0.8), (
        f"repair sampler still at {rep.sampler.cfg.temperature}; candidates would be drawn at "
        "0.8 and repaired greedily at 0.0")


def test_a_tempered_multi_draw_with_no_generator_is_refused_rather_than_unreproducible():
    """`_categorical(..., generator=None)` draws from the global CPU RNG: no seed is recorded
    anywhere, so the payload cannot be re-derived (S16's committed pass@1 already met exactly this
    — the artifact was re-taken and 86/800 is gone from disk), and the multinomial runs on the CPU
    whatever device the model is on (~1.7–2.0 s/call at the probe shape; ~80× that volume at
    FULL). The refuse-don't-default rule, third application. NOTE for the fixing commit: the two
    green tests above call `run` with no generator at `temperature = 0.8` and must gain one in the
    same commit, and `[S17.thresholds].pass1_payload_records_seed` is the payload half of the same
    contract.
    """
    import torch

    from scmd.eval.harness import EvalProtocol

    proto = EvalProtocol(name="unseeded-probe", n=3, ks=(1,), repair_rounds=0, pool=1,
                         temperature=0.7)
    h = EvalHarness(_RecordingSampler(has_cfg=True), tokenizer=_Tok(), vocab_size=V)
    batch = {"target": torch.zeros(1, 4, dtype=torch.long),
             "premise_mask": torch.ones(1, 1, dtype=torch.bool)}
    with pytest.raises(EvalError, match="generator|seed"):
        h.run(None, batch, [_spec()], lambda src, sp: ProofVerdict(True, True, True),
              protocol=proto)
