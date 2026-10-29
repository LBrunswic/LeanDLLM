"""The `1/t` objective against its closed form, the gather that zeroes unmasked gradients, and §9's
matched arm.

THE NEGATIVE CONTROL IS THE POINT OF THIS FILE
──────────────────────────────────────────────
A Monte-Carlo estimate agreeing with a closed form to 0.12% is only evidence if a wrong
implementation would disagree. So every check that the objective is right is paired with a
deliberately wrong one that has to fail: a weight of `1/(1−t)`, a masking rate that does not match
the weight, an estimator that drops the all-unmasked draws. Without the pair, `rel_err = 0.0012`
says the code is self-consistent and nothing else.

The two arms are tested for what they REFUSE as much as for what they compute. §9's whole result is
"same premise encoder, same parameter count, one flag" — and a diffusion loss computed on a causal
decoder is a plausible number that means nothing.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import MASK_ID, PROOF_ID  # noqa: E402
from scmd.model.noise import LINEAR, Schedule, Span  # noqa: E402
from scmd.model.objective import (  # noqa: E402
    N_T_BUCKETS,
    ArObjective,
    LossTerms,
    MdlmObjective,
    ObjectiveError,
    batch_spans,
    encode_batch,
    hand_written_weights,
    nelbo_monte_carlo,
    per_position_ce,
    t_bucket,
)
from scmd.model.scmd import Scmd, ScmdConfig  # noqa: E402

V, K, LT, LP, LY = 48, 4, 8, 6, 12


def cfg(**kw) -> ScmdConfig:
    """A model small enough for the `unit` tier's 90 s budget. Width is the one axis none of the
    properties here depend on; `K`, `Lp` and the augmented output space are all real."""
    base = {"vocab_size": V, "d": 16, "h": 2, "n_enc": 1, "n_dec": 1, "lt": LT, "ly": LY,
            "lp": LP, "k_max": K, "init_seed": 0}
    base.update(kw)
    return ScmdConfig(**base)


def make_batch(b: int = 3, *, seed: int = 0, pointers: bool = True) -> dict:
    g = torch.Generator().manual_seed(seed)
    proof = torch.randint(8, V, (b, LY), generator=g)
    if pointers:
        # A pointer LABEL, `V + slot`. The whole augmented output space is exercised only if the
        # gold sequence actually contains one — a proof of pure vocab tokens would let a broken
        # pointer half pass every loss test here.
        proof[:, 2] = V + torch.randint(0, K, (b,), generator=g)
    return {"target": torch.randint(8, V, (b, LT), generator=g),
            "target_mask": torch.ones(b, LT, dtype=torch.bool),
            "premise": torch.randint(8, V, (b, K, LP), generator=g),
            "premise_len": torch.full((b, K), LP),
            "premise_mask": torch.ones(b, K, dtype=torch.bool),
            "proof": proof}


class FixedLogits:
    """A model whose logits do not depend on `y_noisy`. The ONLY model class the closed-form NELBO
    applies to, and the reason the check uses one: with a real model
    `E_t E_q [(1/t) Σ_masked c_i]` has no closed form, and the identity being checked is a property
    of the objective rather than of any weights."""

    class cfg:  # noqa: D106 - a stand-in for `ScmdConfig`, one field deep
        causal = False
        ly = LY
        vocab_size = V
        k_max = K

    def __init__(self, seed: int = 3, scale: float = 1.5) -> None:
        g = torch.Generator().manual_seed(seed)
        self.logits = torch.randn(1, LY, V + K, generator=g) * scale
        self.logits[..., MASK_ID] = float("-inf")   # what `apply_output_constraints` does

    def encode(self, *a, **k):
        return None

    def decode(self, enc, y, **k):
        return self.logits.expand(y.shape[0], LY, V + K)


# ── the weight ───────────────────────────────────────────────────────────────────────────────────
def test_the_hand_written_table_covers_both_endpoints_of_the_sampling_interval():
    """A schedule whose support silently moved would leave the endpoints out of the table's range,
    so the table is checked for what it spans as well as for its values."""
    ts = set(hand_written_weights())
    assert min(ts) == LINEAR.t_min and max(ts) == LINEAR.t_max


# ── masked positions only ────────────────────────────────────────────────────────────────────────
def test_unmasked_logit_gradients_are_exactly_zero_and_not_merely_small():
    """`[S10]`'s exit criterion, and the reason the loss is a gather rather than a multiply.

    `(ce * mask).sum()` also gives a zero gradient — but only because `0 * x` is `0`, and it has
    still built the softmax at every position, so a non-finite row among the unmasked ones reaches
    the sum as `0 * NaN = NaN`. Exactly zero AND nothing built is what the gather buys.
    """
    batch = make_batch(2)
    obj = MdlmObjective(p_tac=0.0, seed=0)
    m = Scmd(cfg())
    c = obj.draw(batch)
    assert 0 < c.n_masked < c.masked.numel(), "the draw must leave both kinds of position"

    logits = m.decode(encode_batch(m, batch), c.y_noisy)
    logits.retain_grad()
    from scmd.model.objective import _masked_cross_entropy
    _masked_cross_entropy(logits, batch["proof"], c.masked).sum().backward()
    assert logits.grad is not None
    assert torch.count_nonzero(logits.grad[~c.masked]) == 0
    assert torch.count_nonzero(logits.grad[c.masked]) > 0


def test_a_non_finite_logit_at_an_unmasked_position_cannot_reach_the_loss():
    """The failure the gather prevents that a multiply does not. `<mask>` and every absent slot are
    already `-inf` by `apply_output_constraints`; a `NaN` anywhere in an unmasked row would poison
    a masked-mean formulation and leave the loss `NaN` with no position to blame."""
    batch = make_batch(2)
    obj = MdlmObjective(p_tac=0.0, seed=1)
    m = Scmd(cfg())
    c = obj.draw(batch)
    logits = m.decode(encode_batch(m, batch), c.y_noisy).clone()
    logits[~c.masked] = float("nan")
    from scmd.model.objective import _masked_cross_entropy
    assert torch.isfinite(_masked_cross_entropy(logits, batch["proof"], c.masked)).all()


def test_a_pointer_label_is_scored_like_any_other_token_over_the_augmented_space():
    """§5.3 puts the `K` slots in the OUTPUT dimension only, so §6's plain cross-entropy runs
    unchanged over `[vocab ; pointer]`. A loss that quietly skipped `V + k` labels would train a
    model that never learns to point and would look completely healthy."""
    batch = make_batch(2)
    assert bool((batch["proof"] >= V).any())
    m = Scmd(cfg())
    terms = MdlmObjective(p_tac=0.0, seed=2)(m, batch)
    terms.check()
    assert terms.n_masked > 0 and terms.loss_sum.requires_grad


def test_mask_is_never_a_label_and_never_reachable_in_the_normalisation():
    """Fix 3, seen from the loss's side: `<mask>` is the forward process's absorbing state, so a
    model that could emit it would make §6's SUBS re-verification undefined over the augmented
    space."""
    m = Scmd(cfg())
    batch = make_batch(2)
    logits = m.decode(encode_batch(m, batch), torch.full_like(batch["proof"], MASK_ID))
    assert torch.isneginf(logits[..., MASK_ID]).all()
    assert float(torch.softmax(logits.detach().float(), -1)[..., MASK_ID].max()) == 0.0


# ── the loop's contract ──────────────────────────────────────────────────────────────────────────
def test_splitting_a_batch_into_micro_batches_reproduces_the_whole_batch_loss_exactly():
    """`[S11]`'s `do_not_proceed_if` seen from M3's side: a mean per micro-batch does NOT accumulate
    when the micro-batches hold unequal numbers of masked tokens — which they always do, since `t`
    is drawn per example. A sum and its denominator do.

    The corruption is drawn once and sliced, so the two paths differ only in where the split falls.
    Re-drawing per half would advance the generator and compare two different noise realisations,
    which is exactly the confound that makes this failure survive most tests of it.
    """
    from scmd.model.noise import Corruption
    batch = make_batch(6, seed=5)
    m = Scmd(cfg())
    obj = MdlmObjective(p_tac=0.0, seed=9)
    c = obj.draw(batch)
    whole = obj.terms(m, batch, corruption=c)

    total, denom, n = 0.0, 0.0, 0
    for lo, hi in ((0, 1), (1, 4), (4, 6)):        # deliberately unequal
        part = {k: v[lo:hi] for k, v in batch.items()}
        sub = Corruption(y_noisy=c.y_noisy[lo:hi], masked=c.masked[lo:hi], t=c.t[lo:hi],
                         tactic=c.tactic[lo:hi])
        h = obj.terms(m, part, corruption=sub)
        total += float(h.loss_sum.detach())
        denom += h.denom
        n += h.n_masked
    assert abs(total - float(whole.loss_sum.detach())) < 1e-3
    assert abs(denom - whole.denom) < 1e-6
    assert n == whole.n_masked and whole.n_examples == 6


def _padded_batch(b: int, seed: int, lengths: tuple[int, ...]) -> dict:
    """`make_batch` with right-padded proofs of the given lengths and a `proof_mask`, so the
    canvas has a `<pad>` tail (`CLASS_TAIL`) for `pad_norm` to act on."""
    from scmd.common.schemas import PAD_ID

    batch = make_batch(b, seed=seed)
    proof = torch.full_like(batch["proof"], PAD_ID)
    mask = torch.zeros(b, LY, dtype=torch.bool)
    for i, n in enumerate(lengths):
        proof[i, :n] = batch["proof"][i, :n]
        mask[i, :n] = True
    return {**batch, "proof": proof, "proof_mask": mask}


def test_the_split_batch_identity_holds_under_the_content_norm():
    """`pad_norm = "content"` keeps one denominator per step (Σ over content + pointer, additive),
    so the micro-batch accumulation is still exact — variant A of the M5 brief, not the per-class
    variant B that would not be."""
    from scmd.model.noise import Corruption
    batch = _padded_batch(6, 5, (3, LY, 7, 1, 10, 4))
    m = Scmd(cfg())
    obj = MdlmObjective(p_tac=0.0, seed=9, pad_weight=0.1, pad_norm="content")
    c = obj.draw(batch)
    whole = obj.terms(m, batch, corruption=c)
    assert whole.denom > 0
    total, denom, n = 0.0, 0.0, 0
    for lo, hi in ((0, 1), (1, 4), (4, 6)):
        part = {k: v[lo:hi] for k, v in batch.items()}
        sub = Corruption(y_noisy=c.y_noisy[lo:hi], masked=c.masked[lo:hi], t=c.t[lo:hi],
                         tactic=c.tactic[lo:hi])
        h = obj.terms(m, part, corruption=sub)
        h.check()                                   # a slice may be tail-only; still admitted
        total += float(h.loss_sum.detach())
        denom += h.denom
        n += h.n_masked
    assert abs(total - float(whole.loss_sum.detach())) < 1e-3
    assert abs(denom - whole.denom) < 1e-6
    assert n == whole.n_masked


def test_a_tail_only_micro_batch_under_the_content_norm_has_a_zero_denominator_and_is_admitted():
    """The hazard the brief names: a micro-batch whose masked positions are ALL `<pad>` tail has
    `denom = 0` with `n_masked > 0` and a finite `loss_sum` (the tail is scored in the numerator).
    `check()` admits it — the loop backward-s it and adds its (zero) denominator — where the
    genuinely empty micro-batch (`n_masked == 0`) and a non-finite sum stay refused."""
    from scmd.model.noise import Corruption
    batch = _padded_batch(2, 3, (3, 5))
    m = FixedLogits()
    y0 = batch["proof"]
    masked = ~batch["proof_mask"]                   # exactly the tail
    corruption = Corruption(y_noisy=torch.where(masked, torch.full_like(y0, MASK_ID), y0),
                            masked=masked, t=torch.tensor([0.5, 0.7]),
                            tactic=torch.zeros(2, dtype=torch.bool))
    content = MdlmObjective(p_tac=0.0, seed=0, pad_weight=0.1, pad_norm="content")
    out = content.terms(m, batch, corruption=corruption)
    assert out.n_masked == int(masked.sum()) > 0
    assert out.denom == 0.0 and torch.isfinite(out.loss_sum) and float(out.loss_sum) > 0
    out.check()
    assert out.mean == 0.0, "the per-example NELBO counts it as a 0 contribution, as an empty draw"
    # The same corruption under `base` divides by the tail's own weight — a positive denominator.
    base = MdlmObjective(p_tac=0.0, seed=0, pad_weight=0.1, pad_norm="base")
    assert base.terms(m, batch, corruption=corruption).denom > 0
    # Still refused: nothing scored at all, and a non-finite sum with a zero denominator.
    with pytest.raises(ObjectiveError, match="denom must be positive"):
        LossTerms(loss_sum=torch.zeros(()), denom=0.0, n_masked=0).check()
    with pytest.raises(ObjectiveError, match="denom must be positive"):
        LossTerms(loss_sum=torch.tensor(float("nan")), denom=0.0, n_masked=3).check()
    with pytest.raises(ObjectiveError, match="denom must be positive"):
        LossTerms(loss_sum=torch.ones(()), denom=-1.0, n_masked=3).check()


def test_the_bucket_decomposition_accounts_for_the_whole_loss():
    """`loss_by_t` is how R8 is diagnosed — bucket 0 diverging while the aggregate stays flat. A
    decomposition that dropped a bucket would hide exactly the signature it exists to show."""
    batch = make_batch(8, seed=6)
    m = Scmd(cfg())
    terms = MdlmObjective(p_tac=0.0, seed=4)(m, batch)
    assert len(terms.bucket_sums) == N_T_BUCKETS
    assert abs(sum(terms.bucket_sums) - float(terms.loss_sum.detach())) < 1e-3
    assert abs(sum(terms.bucket_denoms) - terms.denom) < 1e-6


def test_the_bucket_partition_agrees_with_the_metric_store_that_names_its_columns():
    """`scmd.train.metrics` owns the ten column names and M5 depends on M3, not the other way, so
    the constant is duplicated deliberately. This is what stops the duplicate from drifting."""
    from scmd.train.metrics import N_T_BUCKETS as METRIC_BUCKETS
    assert N_T_BUCKETS == METRIC_BUCKETS
    assert t_bucket(torch.tensor([0.0, 0.099, 0.1, 0.999])).tolist() == [0, 0, 1, 9]


def test_a_micro_batch_with_no_masked_position_is_refused_rather_than_dividing_by_zero():
    """`corrupt` deliberately does not force a mask — forcing one deletes the low-`t` tail from the
    NELBO estimator and biases it upward invisibly. So the empty draw is a legitimate event and the
    CALLER drops it; `check()` is where that contract is stated."""
    with pytest.raises(ObjectiveError, match="denom must be positive"):
        LossTerms(loss_sum=torch.zeros(()), denom=0.0, n_masked=0).check()
    assert LossTerms(loss_sum=torch.zeros(()), denom=0.0, n_masked=0).mean == 0.0


def test_loss_terms_keeps_the_field_order_the_training_loop_consumes_positionally():
    """M5's `MicroLoss` has these fields in this order; `n_examples` is appended last so a
    positional construction still lines up. A reorder here is a silent mis-wiring there.

    Asserted against `MicroLoss` ITSELF rather than a copied list. The copied list is what the two
    dataclasses are allowed to drift past — it was `[:5]` when the pointer counts were added to both
    in one commit, and it would have gone on passing had they been added to only one.
    """
    from dataclasses import fields

    from scmd.train.loop import MicroLoss

    shared = [f.name for f in fields(MicroLoss)]
    names = [f.name for f in fields(LossTerms)]
    assert names[:len(shared)] == shared, (
        f"LossTerms {names} no longer starts with MicroLoss's {shared}; M5 consumes them "
        "positionally (scmd/train/loop.py's module docstring)")
    assert names[len(shared):] == ["n_examples"]
    assert shared[:5] == ["loss_sum", "denom", "n_masked", "bucket_sums", "bucket_denoms"]


def test_the_pointer_counts_are_counts_so_they_add_up_across_unequal_micro_batches():
    """R9's rate over a whole optimizer step must equal the rate over its examples pooled.

    This is `[S11]`'s accumulation property applied to a diagnostic: micro-batches hold unequal
    numbers of scored positions, so a mean of per-micro-batch RATES is not the step's rate. Counts
    plus the shared `n_masked` denominator make the two identical by construction — this test is
    what says so, and it fails if either count is ever stored pre-divided.
    """
    torch.manual_seed(0)
    model = Scmd(cfg())
    obj = MdlmObjective(p_tac=0.0, seed=0)

    whole = make_batch(b=4, seed=3)
    parts = [{k: v[:2] for k, v in whole.items()}, {k: v[2:] for k, v in whole.items()}]

    # The corruption must be the same on both paths or the scored positions differ and the
    # comparison is between two different populations rather than two groupings of one.
    c_whole = obj.draw(whole, t=torch.full((4,), 0.5))
    t_all = c_whole.t
    got = obj.terms(model, whole, corruption=c_whole)

    pred_n = gold_n = masked = 0
    for i, part in enumerate(parts):
        c = obj.draw(part, t=t_all[2 * i:2 * i + 2])
        # Re-use the whole batch's mask for these rows so the two paths score the same positions.
        c = replace(c, masked=c_whole.masked[2 * i:2 * i + 2],
                    y_noisy=c_whole.y_noisy[2 * i:2 * i + 2])
        term = obj.terms(model, part, corruption=c)
        pred_n += term.ptr_pred_n
        gold_n += term.ptr_gold_n
        masked += term.n_masked

    assert masked == got.n_masked
    # Anti-vacuity: 0 == 0 would satisfy the identity below without either count ever being taken.
    assert got.ptr_gold_n > 0, "the fixture plants pointer labels; none was scored"
    assert got.n_masked > 0
    assert (pred_n, gold_n) == (got.ptr_pred_n, got.ptr_gold_n)
    # And the property the counts exist for: the pooled RATE is not the mean of the part rates
    # unless the parts happen to be equal, so a rate stored per micro-batch cannot reconstruct it.
    assert got.ptr_gold_n / got.n_masked == pytest.approx(gold_n / masked)


def test_the_gold_pointer_count_finds_the_pointer_labels_that_are_actually_there():
    """A count that is always zero would satisfy additivity and mean nothing.

    `make_batch(pointers=True)` plants exactly one pointer label per row at position 2, so the gold
    count is checkable against the batch rather than against the implementation: it is the number of
    planted labels that the corruption happened to mask.
    """
    torch.manual_seed(0)
    model = Scmd(cfg())
    obj = MdlmObjective(p_tac=0.0, seed=0)
    batch = make_batch(b=6, seed=1, pointers=True)
    c = obj.draw(batch, t=torch.ones(6))          # t = 1 masks everything, so every label is scored
    got = obj.terms(model, batch, corruption=c)

    planted = int((batch["proof"] >= V).sum())
    assert planted == 6, "the fixture is supposed to plant one pointer label per row"
    assert got.ptr_gold_n == planted, (got.ptr_gold_n, planted)

    without = obj.terms(model, make_batch(b=6, seed=1, pointers=False),
                        corruption=obj.draw(batch, t=torch.ones(6)))
    assert without.ptr_gold_n == 0


# ── the two arms ─────────────────────────────────────────────────────────────────────────────────
def test_the_diffusion_objective_refuses_the_causal_arm():
    """A `1/t` masked cross-entropy computed on a causal decoder is a number nobody would question
    and which is not the diffusion loss §9 compares against."""
    ar = Scmd(cfg().matched_ar())
    with pytest.raises(ObjectiveError, match="causal=False"):
        MdlmObjective(p_tac=0.0)(ar, make_batch(2))


def test_the_ar_objective_refuses_the_bidirectional_arm():
    """A next-token loss on a bidirectional decoder is a model reading its own answer, and it would
    make the baseline look far better than autoregression is."""
    with pytest.raises(ObjectiveError, match="causal=True"):
        ArObjective()(Scmd(cfg()), make_batch(2))


def test_the_two_arms_differ_in_one_flag_and_have_the_same_parameter_count():
    """§9's matched baseline, reduced to one line. It holds because `causal` reaches a mask and
    never a shape — `xue2025anyorder`'s finding is that the comparison is confounded otherwise."""
    d = Scmd(cfg())
    a = Scmd(cfg().matched_ar())
    assert d.n_params() == a.n_params()
    assert d.cfg.matched_ar() == a.cfg


def test_the_ar_arm_scores_every_position_including_the_pad_tail():
    """Scoring the AR arm only up to `<eos>` would hand it a shorter, easier sequence and make §9 a
    comparison of two tasks. §6 has the diffusion arm learning to place `<eos>`; so does this one."""
    batch = make_batch(3, seed=7)
    terms = ArObjective()(Scmd(cfg().matched_ar()), batch)
    assert terms.n_masked == batch["proof"].numel()


def test_the_ar_shift_makes_position_i_predict_y_i_and_read_only_what_precedes_it():
    """The shift is the only thing `ArObjective` decides, and a one-off would train a baseline that
    is bad for a reason having nothing to do with autoregression. Changing the LAST gold token can
    only move the last position's loss, because nothing reads it."""
    m = Scmd(cfg().matched_ar())
    batch = make_batch(2, seed=8)
    obj = ArObjective()
    a = obj(m, batch)
    moved = {**batch, "proof": batch["proof"].clone()}
    moved["proof"][:, -1] = (moved["proof"][:, -1] + 1) % V
    b = obj(m, moved)
    assert a.n_masked == b.n_masked
    # Only the final position's target changed, and nothing conditions on it, so the difference is
    # bounded by that one position's cross-entropy rather than spread over the block.
    assert abs(float(a.loss_sum.detach()) - float(b.loss_sum.detach())) < 16.0 * batch["proof"].shape[0]


def test_the_ar_start_symbol_is_an_id_the_output_space_already_has():
    """A fresh BOS token would change `V`, and `V` is the one quantity §9's comparison may not
    move. `<proof>` is `PROOF_ID`, already in every vocabulary."""
    assert ArObjective().bos_id == PROOF_ID < V


# ── every parameter trains ───────────────────────────────────────────────────────────────────────
def test_every_named_parameter_has_a_non_zero_gradient():
    """`[S10]`'s exit criterion. A parameter with no gradient is a parameter the loss cannot reach,
    and `ptr_in` is the one at risk: fix 4's input projection is used ONLY at a position whose id is
    already a resolved pointer, so a corruption that masked every pointer label would leave it
    untouched and a run would train it never. Gradients are accumulated over several draws for that
    reason — one draw is not evidence about a path that only some draws exercise.
    """
    m = Scmd(cfg())
    batch = make_batch(4, seed=11)
    obj = MdlmObjective(p_tac=0.0, seed=0)
    for _ in range(6):
        obj(m, batch).loss_sum.backward()
    dead = [n for n, p in m.named_parameters()
            if p.grad is None or torch.count_nonzero(p.grad) == 0]
    assert not dead, f"parameters the loss never reached: {dead}"


def test_the_pointer_input_projection_is_reached_only_through_a_resolved_pointer_id():
    """Why the test above accumulates. With every position masked, `decoder_input` takes the
    `is_ptr.any()` branch not at all and `ptr_in` has exactly zero gradient — which is correct
    behaviour and would be a false alarm if a single all-masked draw were used as the evidence."""
    m = Scmd(cfg())
    batch = make_batch(2, seed=12)
    logits = m.decode(encode_batch(m, batch), torch.full_like(batch["proof"], MASK_ID))
    logits.sum().backward()
    assert m.ptr.ptr_in.weight.grad is None or torch.count_nonzero(m.ptr.ptr_in.weight.grad) == 0


# ── tactic granularity through the objective ─────────────────────────────────────────────────────
def test_the_objective_refuses_p_tac_without_the_spans_the_repl_supplies():
    """§6's spans "come from the REPL's syntax tree, not regex", and M3 cannot recover them. Silent
    degradation to token masking would report the gated atomic fraction over nothing."""
    with pytest.raises(ObjectiveError, match="spans"):
        MdlmObjective(p_tac=0.5, seed=0).draw(make_batch(2))


def test_spans_travel_as_pairs_and_are_rebuilt_at_the_objective():
    """A frozen dataclass does not survive a `DataLoader`'s default collate, so spans arrive as
    plain pairs and `batch_spans` is the one adapter."""
    assert batch_spans([[(0, 3), (3, 8)]]) == [[Span(0, 3), Span(3, 8)]]


# ══ the closed form — `cpu` tier, 1e5 samples ════════════════════════════════════════════════════
@pytest.mark.cpu_int
def test_the_nelbo_estimator_agrees_with_the_closed_form_within_the_pre_registered_bound(gates):
    """`[S10]`'s `obj.nelbo_rel_err` against `nelbo_rel_err_max` read from `config/gates.toml`.

    The identity: under a context-independent model, `E_t E_q [(1/t) Σ_{masked} c_i] = Σ_i c_i`
    exactly, for ANY distribution over `t`, because the `t` in the weight cancels the `t` in the
    masking probability. That cancellation is the whole content of MDLM's reduction, and it is what
    the hand-written weight check cannot see.
    """
    m = FixedLogits()
    chk = nelbo_monte_carlo(MdlmObjective(p_tac=0.0, seed=0), m, make_batch(1, seed=21),
                            samples=100_000, chunk=2000)
    bound = float(gates["S10"]["thresholds"]["nelbo_rel_err_max"])
    assert chk.samples == 100_000
    assert chk.rel_err < bound, f"{chk.rel_err} against {bound} ({chk})"
    # The estimator's own noise must be small compared with the bound, or "passed" would mean
    # "the sample was not large enough to fail".
    assert chk.stderr / chk.closed_form < bound / 4


@pytest.mark.cpu_int
def test_a_wrong_weight_is_caught_by_the_same_closed_form():
    """The negative control. `1/(1−t)` masks at the right rate and weights at the wrong one — the
    single most plausible transcription error in the whole derivation — and the check has to reject
    it, or the agreement above is a statement about self-consistency and nothing else."""

    class Inverted(Schedule):
        def weight(self, t):
            return -self.alpha_prime(t) / self.alpha(t)      # 1/(1−t): the sign error, exactly

    chk = nelbo_monte_carlo(MdlmObjective(schedule=Inverted(), p_tac=0.0, seed=0),
                            FixedLogits(), make_batch(1, seed=21), samples=20_000, chunk=2000)
    assert chk.rel_err > 0.02, f"a 1/(1-t) weight passed the closed form: {chk}"


@pytest.mark.cpu_int
def test_a_weight_that_is_not_derived_from_the_masking_rate_is_caught_too():
    """The second independent failure: the rate and the weight DESYNCED, each internally plausible.

    `mask_prob = t/2` with a weight of `1/t` gives `E = (1/t)·(t/2)·Σ c_i = Σ c_i / 2` — off by
    exactly the factor the two disagree by. This is the failure mode `Inverted` above cannot see,
    because there the weight was still a function of the rate.
    """

    class Desynced(Schedule):
        def mask_prob(self, t):                # what `corrupt` masks at
            return 0.5 * (1.0 - self.alpha(t))

        def weight(self, t):                   # what the loss multiplies by — not derived from it
            return 1.0 / self._t64(t)

    chk = nelbo_monte_carlo(MdlmObjective(schedule=Desynced(), p_tac=0.0, seed=0),
                            FixedLogits(), make_batch(1, seed=21), samples=20_000, chunk=2000)
    assert chk.rel_err > 0.02, f"a desynced rate and weight passed the closed form: {chk}"
    assert abs(chk.rel_err - 0.5) < 0.05, f"the miss should be the factor of two itself: {chk}"


@pytest.mark.cpu_int
def test_a_different_masking_rate_still_satisfies_the_identity_when_its_weight_comes_with_it():
    """The positive counterpart, and what threading `schedule` through `corrupt` actually buys.

    Halve the masking rate and the weight — derived as `−α′/mask_prob` — doubles with it, so the
    cancellation still holds exactly. The identity is not about `1/t`; it is about the rate and the
    weight coming from one object. A `corrupt` that read the module-level `LINEAR` would make this
    test fail while the real defect (a weight nobody derived) passed.
    """

    class HalfRate(Schedule):
        def mask_prob(self, t):
            return 0.5 * (1.0 - self.alpha(t))

    chk = nelbo_monte_carlo(MdlmObjective(schedule=HalfRate(), p_tac=0.0, seed=0),
                            FixedLogits(), make_batch(1, seed=21), samples=40_000, chunk=2000)
    assert chk.rel_err < 0.02, f"a schedule change broke the cancellation: {chk}"


@pytest.mark.cpu_int
def test_dropping_the_all_unmasked_draws_biases_the_estimator_upward():
    """Why `corrupt` does not force at least one mask. Skipping the empty draws — which a loop
    guarding `denom > 0` does naturally — deletes the low-`t` tail, and the bias is invisible
    because every surviving sample still looks fine."""
    m = FixedLogits()
    batch = make_batch(1, seed=21)
    obj = MdlmObjective(p_tac=0.0, seed=0)
    closed = float(per_position_ce(m, batch).sum())
    kept, dropped = [], 0
    for _ in range(4000):
        c = obj.draw(batch)
        if c.n_masked == 0:
            dropped += 1
            continue
        ce = per_position_ce(m, batch, y_noisy=c.y_noisy)
        kept.append(float((ce * c.masked).sum() * obj.schedule.weight(c.t)))
    assert dropped > 0, "no empty draw in 4,000 samples; t_min may have moved"
    biased = sum(kept) / len(kept)
    assert biased > closed, f"conditioning on a non-empty mask did not bias upward: {biased} vs {closed}"


# ══ the same objective on the card it will train on ══════════════════════════════════════════════
@pytest.mark.gpu
def test_the_noise_is_bitwise_identical_on_cuda_because_the_generator_stays_on_the_cpu():
    """`_rand` draws on the GENERATOR's device and moves the result. A CUDA generator's stream is
    not the CPU one's, so drawing device-side would make a run seeded identically on the two hosts
    produce different noise — and the corruption is the one thing §7.2's data-ceiling argument needs
    to be reproducible."""
    batch = make_batch(4, seed=31)
    cuda = {k: v.cuda() for k, v in batch.items()}
    a = MdlmObjective(p_tac=0.0, seed=5).draw(batch)
    b = MdlmObjective(p_tac=0.0, seed=5).draw(cuda)
    assert torch.equal(a.masked, b.masked.cpu())
    assert torch.equal(a.t, b.t.cpu())
    assert torch.equal(a.y_noisy, b.y_noisy.cpu())


@pytest.mark.gpu
def test_the_loss_agrees_between_cpu_and_cuda_to_float32_tolerance():
    """The loss is what the run optimises, so a device-dependent value would make the laptop's
    numbers and node1's incomparable. fp32 reduction order is the only permitted difference."""
    batch = make_batch(4, seed=32)
    m = Scmd(cfg())
    c = MdlmObjective(p_tac=0.0, seed=6).draw(batch)
    cpu = MdlmObjective(p_tac=0.0, seed=6).terms(m, batch, corruption=c)

    m_gpu = m.cuda()
    cuda_batch = {k: v.cuda() for k, v in batch.items()}
    from scmd.model.noise import Corruption
    c_gpu = Corruption(y_noisy=c.y_noisy.cuda(), masked=c.masked.cuda(), t=c.t.cuda(),
                       tactic=c.tactic.cuda())
    gpu = MdlmObjective(p_tac=0.0, seed=6).terms(m_gpu, cuda_batch, corruption=c_gpu)
    m.cpu()
    assert gpu.n_masked == cpu.n_masked
    assert abs(gpu.mean - cpu.mean) < 1e-3, f"{gpu.mean} vs {cpu.mean}"
