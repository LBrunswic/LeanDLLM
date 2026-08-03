"""R10's `<pad>` rule against a deliberately over-confident stub, carry-over, and the overfit gate.

WHY THE STUB IS BUILT THE WAY IT IS
───────────────────────────────────
`plan/P4-model/caveats.md` §4: "The S10 test uses a **deliberate stub** that is over-confident on
`<pad>` — do not weaken it to a natural checkpoint, because a natural checkpoint may simply not
exhibit the failure."

But an over-confident-on-`<pad>` stub is not enough on its own either. R10's failure is a CASCADE:
LLaDA's truncation happens because a `<pad>` finalised at position `i` enters the context and makes
`<pad>` at `i−1` *more* confident, so the proof is eaten from the right. A stub whose predictions
did not depend on the trajectory would decode identically with the rule on or off, and the test
would pass for both — which is worse than no test. So `PadCascade` reads `y_noisy`: it predicts
`<pad>` at any position adjacent to an already-resolved `<pad>`, and the gold token everywhere else.

With the rule OFF it truncates the whole proof to `<pad>`; with it ON the proof comes back exact.
That difference is the test, and it is the failure §6 names.
"""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID  # noqa: E402
from scmd.model.noise import Span  # noqa: E402
from scmd.model.objective import ArObjective, MdlmObjective, ObjectiveError  # noqa: E402
from scmd.model.sample import (  # noqa: E402
    ArSampler,
    ConfidenceSampler,
    SamplerConfig,
    overfit_batch,
    preservation_bias,
)
from scmd.model.scmd import Scmd, ScmdConfig  # noqa: E402

V, K, LT, LP, LY = 48, 4, 8, 6, 16
#: the proof's real length; positions past it are the `<pad>` tail R10 is about.
PLEN = 10


def cfg(**kw) -> ScmdConfig:
    base = {"vocab_size": V, "d": 16, "h": 2, "n_enc": 1, "n_dec": 1, "lt": LT, "ly": LY,
            "lp": LP, "k_max": K, "init_seed": 0}
    base.update(kw)
    return ScmdConfig(**base)


def make_batch(proof: torch.Tensor, *, seed: int = 0) -> dict:
    g = torch.Generator().manual_seed(seed)
    b = int(proof.shape[0])
    return {"target": torch.randint(8, V, (b, LT), generator=g),
            "target_mask": torch.ones(b, LT, dtype=torch.bool),
            "premise": torch.randint(8, V, (b, K, LP), generator=g),
            "premise_len": torch.full((b, K), LP),
            "premise_mask": torch.ones(b, K, dtype=torch.bool),
            "proof": proof}


GOLD = torch.tensor([[9 + i for i in range(PLEN)] + [PAD_ID] * (LY - PLEN)])


class _StubConfig:
    """The one field of `ScmdConfig` a stub has to carry: the arm. Per instance, not per class, so
    two stubs in one test cannot silently share it."""

    def __init__(self, causal: bool = False) -> None:
        self.causal, self.ly, self.vocab_size, self.k_max = causal, LY, V, K


class _Stub:
    """Base for the hand-built models. Nothing but `cfg`, `encode` and `decode` is ever called."""

    def __init__(self, *, causal: bool = False) -> None:
        self.cfg = _StubConfig(causal)

    def encode(self, *a, **k):
        return None


class PadCascade(_Stub):
    """Over-confident on `<pad>` next to a resolved `<pad>`; moderately confident on gold elsewhere.

    The seed is the block's right edge: position `Ly−1` has no right neighbour and is treated as
    adjacent to the pad past the end, so the first `<pad>` is available at step 1 and the cascade
    can start. That is the real configuration §6 warns about — "a fixed `Ly` with a learned `<eos>`
    and `<pad>` tail is exactly that configuration".
    """

    def decode(self, enc, y, **k):
        b = int(y.shape[0])
        lg = torch.full((b, LY, V + K), -8.0)
        lg[..., MASK_ID] = float("-inf")
        for i in range(b):
            for j in range(LY):
                left = int(y[i, j - 1]) if j > 0 else None
                right = int(y[i, j + 1]) if j + 1 < LY else PAD_ID
                if j >= PLEN or left == PAD_ID or right == PAD_ID:
                    lg[i, j, PAD_ID] = 20.0
                else:
                    lg[i, j, int(GOLD[0, j])] = 3.0
        return lg


class WantsToRevise(_Stub):
    """Predicts gold at a masked position and something else at a resolved one.

    The only way to observe carry-over doing its job: a model that agreed with the trajectory would
    leave the same output whether or not the constraint was applied.
    """

    OTHER = 41

    def decode(self, enc, y, **k):
        b = int(y.shape[0])
        lg = torch.full((b, LY, V + K), -8.0)
        lg[..., MASK_ID] = float("-inf")
        for i in range(b):
            for j in range(LY):
                if int(y[i, j]) == MASK_ID:
                    lg[i, j, int(GOLD[0, j])] = 5.0
                else:
                    lg[i, j, self.OTHER] = 9.0
        return lg


# ── R10 ──────────────────────────────────────────────────────────────────────────────────────────
def test_pad_is_excluded_from_ranking_so_an_over_confident_tail_cannot_truncate_the_proof():
    """R10, and the reason the rule is exclusion from the ORDER rather than a confidence penalty.

    With the rule off, the stub's `<pad>` cascade eats the whole block from the right and the
    "proof" is `Ly` pads — every step having finalised its most confident position, exactly as §6
    specifies. With it on, the same stub decodes the proof exactly.
    """
    batch = make_batch(GOLD)
    m = PadCascade()
    on = ConfidenceSampler(SamplerConfig(steps=LY)).sample(m, batch)
    off = ConfidenceSampler(SamplerConfig(steps=LY, exclude_pad_from_ranking=False)).sample(m, batch)
    assert torch.equal(on.y, GOLD), f"R10 rule on, proof not recovered: {on.y.tolist()}"
    assert int((off.y != PAD_ID).sum()) == 0, (
        "the cascade did not truncate with the rule off, so the test is not exercising R10: "
        f"{off.y.tolist()}")


def test_the_r10_exclusion_is_the_default_and_not_something_a_caller_must_remember():
    """It must never be `False` in a run. The flag exists only so the failure above can be shown."""
    assert SamplerConfig().exclude_pad_from_ranking is True
    assert ConfidenceSampler().cfg.exclude_pad_from_ranking is True


def test_a_position_excluded_from_ranking_is_still_resolved_before_the_sampler_returns():
    """Exclusion is from the ORDER, not from the run. A proof containing `<mask>` cannot be
    rendered, cannot be verified, and would make the repair loop's precondition unmeetable."""
    out = ConfidenceSampler(SamplerConfig(steps=LY)).sample(PadCascade(), make_batch(GOLD))
    assert int((out.y == MASK_ID).sum()) == 0
    assert out.forced > 0, "the pad tail should have been resolved by the fallback, and counted"


def test_the_pad_tail_is_what_the_fallback_resolves_and_the_count_says_so():
    """`forced` is how much of the block the confidence ordering never actually ordered. On a real
    proof that is the `<pad>` tail and nothing else, so the number is a check on the shape of the
    trajectory rather than only on its result."""
    out = ConfidenceSampler(SamplerConfig(steps=LY)).sample(PadCascade(), make_batch(GOLD))
    assert out.forced == LY - PLEN


# ── carry-over ───────────────────────────────────────────────────────────────────────────────────
def test_carry_over_never_revises_a_position_the_trajectory_already_resolved():
    """§6's absorbing reverse process. The stub actively wants to rewrite every resolved position;
    if carry-over were applied by copying the tensor afterwards rather than by constraining the
    logits, one missed copy would let it."""
    batch = make_batch(GOLD)
    out = ConfidenceSampler(SamplerConfig(steps=LY)).sample(WantsToRevise(), batch)
    assert torch.equal(out.y, GOLD)
    assert int((out.y == WantsToRevise.OTHER).sum()) == 0


def test_a_partially_resolved_start_keeps_every_surviving_token_bitwise():
    """What the repair loop depends on: re-denoising from a proof with one span re-masked must
    return the rest untouched. This is that property at the sampler, before `repair.py` uses it."""
    y_init = GOLD.clone()
    y_init[0, 3:6] = MASK_ID
    out = ConfidenceSampler(SamplerConfig(steps=8)).sample(WantsToRevise(), make_batch(GOLD),
                                                           y_init=y_init)
    keep = torch.ones(LY, dtype=torch.bool)
    keep[3:6] = False
    assert torch.equal(out.y[0, keep], GOLD[0, keep])


def test_would_revise_counts_exactly_what_carry_over_suppressed():
    """The diagnostic that makes carry-over's cost visible instead of free. It is also a
    preservation-bias signal taken during sampling, which is why `carry_over_unmask` returns a new
    tensor rather than editing its input."""
    y_init = GOLD.clone()
    y_init[0, 3:6] = MASK_ID
    out = ConfidenceSampler(SamplerConfig(steps=8)).sample(WantsToRevise(), make_batch(GOLD),
                                                           y_init=y_init)
    assert out.would_revise > 0


def test_the_resolution_order_is_recorded_so_a_trajectory_can_be_audited():
    """`resolved_at` is what §9's AFP and Kendall-τ diagnostics read (S14 is already green on the
    estimators); a sampler that did not record the order would leave R5 unmeasurable."""
    out = ConfidenceSampler(SamplerConfig(steps=LY)).sample(PadCascade(), make_batch(GOLD))
    assert out.resolved_at.shape == GOLD.shape
    assert int(out.resolved_at.min()) >= 1 and int(out.resolved_at.max()) <= LY


def test_the_sampler_terminates_inside_its_step_budget():
    out = ConfidenceSampler(SamplerConfig(steps=6)).sample(PadCascade(), make_batch(GOLD))
    assert out.steps_taken <= 6 and int((out.y == MASK_ID).sum()) == 0


# ── the arms ─────────────────────────────────────────────────────────────────────────────────────
def test_each_sampler_refuses_the_other_arm():
    """The same guard the objectives carry. A confidence sampler on a causal decoder samples a model
    that cannot see its own right context, and an AR sampler on a bidirectional one is decoding a
    model that was never trained to condition on a prefix."""
    with pytest.raises(ObjectiveError, match="causal=False"):
        ConfidenceSampler().sample(Scmd(cfg().matched_ar()), make_batch(GOLD))
    with pytest.raises(ObjectiveError, match="causal=True"):
        ArSampler().sample(Scmd(cfg()), make_batch(GOLD))


def test_the_ar_sampler_emits_pad_after_eos_so_the_two_arms_have_the_same_shape():
    """§9 compares verified pass@1 between the arms, so their outputs must be comparable objects.
    An AR arm that stopped at `<eos>` and left the tail undefined would need a second convention
    nobody wrote down."""
    m = Scmd(cfg().matched_ar())
    out = ArSampler(eos_id=EOS_ID).sample(m, make_batch(GOLD))
    assert out.y.shape == GOLD.shape
    for row in out.y:
        hit = (row == EOS_ID).nonzero().flatten()
        if hit.numel():
            assert bool((row[int(hit[0]) + 1:] == PAD_ID).all())


def test_the_ar_sampler_decodes_under_the_same_shift_the_ar_loss_trains():
    """A sampler decoding under a different alignment than the loss trained under produces a
    baseline that is bad for a reason having nothing to do with autoregression."""
    assert ArSampler().bos_id == ArObjective().bos_id


# ══ the gate — `cpu` tier ════════════════════════════════════════════════════════════════════════
def _overfit_setup():
    """Eight examples, a real `Scmd`, and the two configuration choices that are deviations.

    `r9_calibrate=False`: at this reduced geometry (`K = 4`, `V = 48`) the R9 solve can return
    `balance = −8.2` — measured at `init_seed = 1` — and that is a barrier one scalar parameter has
    to cross at about `lr` per Adam step, i.e. ~2,700 steps against a budget of 400. It is an
    artifact of the reduced `K`, not of the shipped one: `SMALL` at `K = 64` solves to |balance| <
    0.4 over five seeds and `PILOT` to 0.693 **[m]**. The probe is about whether the LOSS is wired
    up, so it does not carry the init band's problem.

    `init_std=0.1` against the shipped 0.02: with tied embeddings a 0.02 init puts every logit
    inside ±0.3, and most of a 400-step budget goes into growing the output scale rather than into
    fitting — measured, 0.4194 at 400 steps against 0.0023 here. Worth knowing for P5's warmup; not
    worth spending this gate's budget on.
    """
    torch.manual_seed(0)
    m = Scmd(cfg(d=64, h=4, n_dec=2, ly=12, init_std=0.1, r9_calibrate=False))
    g = torch.Generator().manual_seed(7)
    proof = torch.randint(8, V, (8, 12), generator=g)
    proof[:, 3] = V + torch.randint(0, K, (8,), generator=g)      # a pointer label per example
    batch = {"target": torch.randint(8, V, (8, LT), generator=g),
             "target_mask": torch.ones(8, LT, dtype=torch.bool),
             "premise": torch.randint(8, V, (8, K, LP), generator=g),
             "premise_len": torch.full((8, K), LP),
             "premise_mask": torch.ones(8, K, dtype=torch.bool),
             "proof": proof}
    return m, batch


@pytest.mark.cpu_int
def test_one_batch_overfits_below_the_pre_registered_bar_and_decodes_back_exactly(gates):
    """`[S10]`'s `do_not_proceed_if`, first clause: "If one batch does not overfit, the loss is not
    wired up and **every later number is noise**".

    Both halves, at the same moment: `overfit_loss_max` on the running mean at the end of the
    budget, and exact reconstruction through the sampler. A loss that fell without the proofs
    decoding back would be a loss that fell on a different problem.
    """
    m, batch = _overfit_setup()
    bar = float(gates["S10"]["thresholds"]["overfit_loss_max"])
    res = overfit_batch(m, batch, MdlmObjective(p_tac=0.0, seed=0), steps=400, lr=3e-3, target=bar,
                        sampler=ConfidenceSampler(SamplerConfig(steps=12)))
    assert res.converged, f"final loss {res.final_loss} against {bar} ({res.as_dict()})"
    assert res.steps_to_target < 400, f"crossed the bar at step {res.steps_to_target}"
    assert res.exact, f"{res.n_exact} of {res.n_examples} decoded back exactly"


@pytest.mark.cpu_int
def test_the_overfit_probe_reports_the_loss_at_the_end_of_the_budget_not_at_the_crossing():
    """Stopping the moment the running mean crosses the bar makes the reported loss ALWAYS land just
    under it — 0.0470, 0.0480, 0.0491 over three seeds **[m]** — which measures the stopping rule
    rather than the model, and leaves the reconstruction check at the weakest point of the run (one
    seed came back 7 of 8 exact there). The full budget is spent instead."""
    m, batch = _overfit_setup()
    res = overfit_batch(m, batch, MdlmObjective(p_tac=0.0, seed=0), steps=400, lr=3e-3,
                        sampler=ConfidenceSampler(SamplerConfig(steps=12)))
    assert res.steps == 400 and len(res.losses) > 390
    assert res.final_loss < 0.02, ("the reported loss should be well inside the bar once the whole "
                                   f"budget is spent, not pinned to it: {res.as_dict()}")


# ══ preservation bias — report-only (`yu2026revise`) ═════════════════════════════════════════════
@pytest.mark.cpu_int
def test_preservation_bias_is_measured_in_both_settings_and_names_the_claim_it_bears_on():
    """`plan/P4-model/gates.md`: "Report it against **both** readings of C3 separately … A single
    number that does not say which claim it bears on is not usable at S15."

    Report-only, not gated. What this asserts is that the INSTRUMENT works and reports both
    settings; the figure itself is measured on a model that has memorised eight examples, so it is a
    floor and not a corpus number — the corpus-scale figure needs a trained checkpoint and is
    recorded as deferred in `reports/gaps/S10.json`.
    """
    m, batch = _overfit_setup()
    overfit_batch(m, batch, MdlmObjective(p_tac=0.0, seed=0), steps=400, lr=3e-3,
                  sampler=ConfidenceSampler(SamplerConfig(steps=12)))
    gold = batch["proof"]
    wrong = torch.zeros_like(gold, dtype=torch.bool)
    wrong[:, 5] = True
    wrong[:, 9] = True
    y_wrong = gold.clone()
    y_wrong[wrong] = (y_wrong[wrong] + 3) % V
    spans = [[Span(0, 4), Span(4, 8), Span(8, 12)] for _ in range(gold.shape[0])]

    pb = preservation_bias(m, batch, y_wrong, wrong, spans=spans)
    assert pb.n_wrong == 16
    assert pb.n_remasked_positions > pb.n_wrong, ("the re-masked setting must mask the enclosing "
                                                  "SPAN, not just the wrong position")
    assert 0.0 <= pb.visible_frac <= 1.0 and 0.0 <= pb.remasked_frac <= 1.0
    d = pb.as_dict()
    assert "preservation_bias_visible" in d and "preservation_bias_remasked" in d
    assert "c3_no_second_model" in d and "c3_no_second_training_stage" in d


@pytest.mark.cpu_int
def test_preservation_bias_is_measured_on_the_unconstrained_distribution():
    """`carry_over_unmask` collapses every visible position onto its observed id, so measuring the
    visible setting through the sampler's constrained view would report exactly 1.0 — which is true
    of the SAMPLER and says nothing about the MODEL. That is the reason `carry_over_unmask` returns a
    new tensor instead of editing one, and this is the test that keeps the probe on the right side
    of it."""
    m, batch = _overfit_setup()
    overfit_batch(m, batch, MdlmObjective(p_tac=0.0, seed=0), steps=400, lr=3e-3,
                  sampler=ConfidenceSampler(SamplerConfig(steps=12)))
    gold = batch["proof"]
    wrong = torch.zeros_like(gold, dtype=torch.bool)
    wrong[:, 5] = True
    y_wrong = gold.clone()
    y_wrong[:, 5] = (gold[:, 5] + 3) % V
    pb = preservation_bias(m, batch, y_wrong, wrong)
    assert pb.visible_frac < 1.0, ("a preservation bias of exactly 1.0 is the signature of the "
                                   "measurement having gone through carry-over")


def test_preservation_bias_over_an_empty_set_is_refused_rather_than_reported_as_zero():
    """0.0 over no incorrect positions reads as "the model revises everything", which is the most
    favourable possible reading of a measurement that was never taken."""
    from scmd.model.sample import SampleError
    m = Scmd(cfg())
    batch = make_batch(GOLD)
    with pytest.raises(SampleError, match="no incorrect positions"):
        preservation_bias(m, batch, GOLD.clone(), torch.zeros_like(GOLD, dtype=torch.bool))


# ══ the sampler on the card ══════════════════════════════════════════════════════════════════════
@pytest.mark.gpu
def test_the_sampler_decodes_the_same_proof_on_cuda_as_on_the_cpu():
    """§9's pass@1 is computed from decoded proofs, so a device-dependent trajectory would make the
    two hosts' verified rates different numbers about the same checkpoint. Greedy decoding makes
    this an argmax-stability claim, which is the same restatement `plan/P4-model/caveats.md` §2
    makes for bf16 invariance."""
    torch.manual_seed(0)
    m = Scmd(cfg(d=32, h=4))
    batch = make_batch(GOLD, seed=41)
    cpu = ConfidenceSampler(SamplerConfig(steps=LY)).sample(m, batch)
    m_gpu = m.cuda()
    gpu = ConfidenceSampler(SamplerConfig(steps=LY)).sample(
        m_gpu, {k: v.cuda() for k, v in batch.items()})
    m.cpu()
    assert torch.equal(cpu.y, gpu.y.cpu())
    assert cpu.steps_taken == gpu.steps_taken


@pytest.mark.gpu
def test_the_r10_rule_holds_on_cuda_too():
    """The rule is a masked_fill on a rank tensor, and a device that broadcast it differently would
    silently restore the cascade. Cheap enough to check where it will actually run."""
    batch = {k: v.cuda() for k, v in make_batch(GOLD).items()}

    class CudaCascade(PadCascade):
        def decode(self, enc, y, **k):
            return super().decode(enc, y.cpu()).cuda()

    on = ConfidenceSampler(SamplerConfig(steps=LY)).sample(CudaCascade(), batch)
    off = ConfidenceSampler(SamplerConfig(steps=LY, exclude_pad_from_ranking=False)).sample(
        CudaCascade(), batch)
    assert torch.equal(on.y.cpu(), GOLD)
    assert int((off.y != PAD_ID).sum()) == 0
