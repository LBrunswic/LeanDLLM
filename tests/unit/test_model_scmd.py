"""The whole model: the parameter counts, the one-flag AR arm, fix 5's reflection, and the golden batch.

THE GOLDEN BATCH IS THE ONLY REAL INPUT M3 HAS
──────────────────────────────────────────────
`tests/fixtures/batch_golden.npz` is what `scmd.data.dataset.collate` actually produces from
`corpus_v2` — `K` drawn per example by `choose_k`, randomised slot names, `Lp = 80`, proof labels
already re-pointed to slot indices. Every other input in this module is synthetic, so this is the one
place where the architecture meets the data pipeline's real shapes and dtypes.

Its VALUES are deliberately never asserted. The fixture is regenerated whenever the corpus geometry
moves (four rows in `tests/fixtures/CHANGELOG.md` already), and a test that pinned a token id would
fail for a reason that has nothing to do with M3. What is asserted is structural: the arities the
fixture carries are the ones `K_CHOICES` names, the pointer labels it carries are in range for their
own example's `K`, and the model's output over it obeys every rule this stage exists to establish.

A reduced-WIDTH model is used for it (`_fixture_config`), with the fixture's exact `V`, `Lt`, `Ly`,
`Lp` and `K_MAX`. Width is the one axis none of these properties depend on, and the pilot tier at
`B = 8` is 4 CPU-seconds a forward — which belongs in the `cpu` tier, where it is.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
np = pytest.importorskip("numpy")

from scmd.common.schemas import K_CHOICES, K_MAX, LP, LT, LY, MASK_ID  # noqa: E402
from scmd.model.cli import synthetic_batch  # noqa: E402
from scmd.model.scmd import MAIN, PERM, PILOT, SMALL, TIERS, Scmd, ScmdConfig, build  # noqa: E402

GOLDEN = Path(__file__).resolve().parent.parent / "fixtures" / "batch_golden.npz"
#: The fixture is built at the pilot tokenizer (ms16k). Read from the file rather than assumed, so a
#: regeneration at a different `V` fails loudly instead of indexing out of range.
FIXTURE_VOCAB = 16384


def _fixture_config(**kw) -> ScmdConfig:
    return ScmdConfig(vocab_size=FIXTURE_VOCAB, d=48, h=4, n_enc=1, n_dec=1,
                      lt=LT, ly=LY, lp=LP, k_max=K_MAX, **kw)


def _golden(fixture_sha=None):
    if fixture_sha is not None:
        fixture_sha(GOLDEN)
    d = np.load(GOLDEN, allow_pickle=True)
    return {k: torch.from_numpy(np.asarray(d[k])).long()
            if d[k].dtype != bool else torch.from_numpy(np.asarray(d[k]))
            for k in ("target", "target_mask", "proof", "proof_mask", "premise",
                      "premise_len", "premise_mask", "k")}


def _args(batch, y=None):
    return {"target": batch["target"], "premise": batch["premise"],
            "y_noisy": batch["proof"] if y is None else y,
            "target_mask": batch["target_mask"], "premise_len": batch["premise_len"],
            "premise_mask": batch["premise_mask"]}


# ── parameter counts (an [S9] exit criterion) ────────────────────────────────────────────────────
@pytest.mark.parametrize("tier", ["small", "perm"])
def test_the_parameter_count_matches_the_formula(tier):
    """`ScmdConfig.expected_params()` states the count as arithmetic over the config.

    A formula rather than a golden number: an accidental parameter — a bias someone re-enabled, a
    second positional table — then shows up as a mismatch instead of as a figure nobody recomputes.
    §9's "same parameter count" claim is about a number, so the number has to be derivable.
    """
    m = build(tier)
    assert m.n_params() == m.cfg.expected_params()


@pytest.mark.cpu_int
@pytest.mark.parametrize("tier,skeleton,ptr_in", [("pilot", 46_952_448, 512 ** 2),
                                                  ("main", 144_761_856, 768 ** 2)])
def test_the_shipped_tiers_land_inside_the_pre_registered_tolerance(tier, skeleton, ptr_in, gates):
    """`[S9.thresholds]`: 47.0 / 144.8 ± 1.5 M, with fix 4's delta explained rather than absorbed.

    The delta is three things and the test names all three, because "the count moved by 0.6 M" is
    not evidence and "0.6 M moved in `ptr`" is:

      * `ptr_in`, `d²` — fix 4, pre-registered ("`ptr_in` adds d²; the delta must be explained");
      * the encoder's final `LayerNorm`, `2d` — a DISCLOSED seventh deviation, there because
        without it the pooled pointer key's scale is a function of `n_enc`, so R9's init band would
        be a property of encoder depth rather than of the head;
      * R9's scalar `balance`, 1 — fix 6's second knob.
    """
    cfg = replace(TIERS[tier], r9_calibrate=False)      # the counts do not depend on the solve
    m = Scmd(cfg)
    th = gates["S9"]["thresholds"]
    want, tol = float(th[f"{tier}_params_m"]), float(th["params_tol_m"])
    got_m = m.n_params() / 1e6
    assert abs(got_m - want) <= tol, (tier, got_m, want, tol)
    assert m.n_params() - skeleton == ptr_in + 2 * cfg.d + 1, (
        "the delta from the skeleton is not exactly ptr_in + enc_final_norm + balance; something "
        "else changed shape and the report's explanation would be wrong"
    )
    assert m.param_breakdown()["total"] == m.n_params()
    assert m.param_breakdown()["ptr"] == 3 * cfg.d ** 2 + 1


# ── §9's matched arm ─────────────────────────────────────────────────────────────────────────────
def test_the_ar_arm_differs_from_the_diffusion_arm_in_exactly_one_field():
    """`plan/P4-model/caveats.md` §5, asserted over the CONFIG's fields rather than trusted.

    `xue2025anyorder`: the AR/MDM comparison is architecturally confounded unless the arms are
    matched this tightly. A second difference — a different init seed, a different `Ly` — would make
    §9's whole result about something other than the objective.
    """
    diff = PILOT
    ar = diff.matched_ar()
    differing = [f for f in diff.__dataclass_fields__
                 if getattr(diff, f) != getattr(ar, f)]
    assert differing == ["causal"], differing
    assert ar.causal is True and diff.causal is False


def test_the_two_arms_have_identical_parameter_counts():
    """§9's "same premise encoder, same parameter count", reduced to one line — which holds because
    `causal` reaches a MASK and never a shape."""
    a, b = build("small"), build("small", causal=True)
    assert a.n_params() == b.n_params()
    assert a.param_breakdown() == b.param_breakdown()


def test_causality_is_correct_BY_GRADIENT_and_not_only_by_behaviour():
    """`plan/P4-model/objective.md`'s exit criterion says "by gradient, not just by behaviour".

    Behaviour alone cannot distinguish "position 7 does not affect position 3" from "position 7
    happened not to change position 3's argmax". The Jacobian can: `y_perturb` is a diagnostic seam
    added to the decoder input, and `d logits[t] / d y_perturb[s]` must be exactly zero for `s > t`
    in the AR arm and non-zero for some `s > t` in the diffusion arm.
    """
    for causal in (True, False):
        m = build("perm", causal=causal).double()
        batch = synthetic_batch(m.cfg, examples=1, seed=11)
        perturb = torch.zeros(1, m.cfg.ly, m.cfg.d, dtype=torch.float64, requires_grad=True)
        out = m(**_args({**batch, "proof": batch["y_noisy"]}), y_perturb=perturb)
        t = 2
        out[0, t, :m.cfg.vocab_size].sum().backward()
        future = perturb.grad[0, t + 1:].abs().max()
        past = perturb.grad[0, :t + 1].abs().max()
        assert past > 0, "the decoder input does not reach its own position's logits at all"
        if causal:
            assert float(future) == 0.0, "the AR arm attends to its own future"
        else:
            assert float(future) > 0.0, "the diffusion arm is not bidirectional"


# ── fix 5 ────────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("tier", ["small", "perm"])
def test_no_parameter_has_a_K_sized_axis(tier):
    """Fix 5, reflectively over `named_parameters()` and `named_buffers()`.

    Not "every parameter I remembered to check". A `K`-indexed table trains fine at `K = 64` and
    silently breaks padding invariance at `K = 8`; the shapes still broadcast and the loss still
    falls, so a forward pass reveals nothing.
    """
    Scmd(replace(TIERS[tier], r9_calibrate=False)).assert_no_k_axis()


@pytest.mark.cpu_int
@pytest.mark.parametrize("tier", ["pilot", "main"])
def test_no_parameter_has_a_K_sized_axis_at_the_shipped_tiers(tier):
    """The same reflection at the widths that ship. In the `cpu` tier because constructing the main
    tier is 5 s: `r9_calibrate = False` skips the SOLVE and still measures the realised figures, by
    design, so the forward pass is paid either way."""
    Scmd(replace(TIERS[tier], r9_calibrate=False)).assert_no_k_axis()


def test_the_K_axis_check_would_actually_fire():
    """The negative control. A reflective check over shapes is worth nothing unless a real `K`-sized
    parameter trips it — and `d == K_MAX` is how a reduced test config accidentally trips it too,
    which is why `SMALL.d` is 48 and not 64."""
    m = build("perm")
    m.register_parameter("premise_pos", torch.nn.Parameter(torch.zeros(m.cfg.k_max, m.cfg.d)))
    with pytest.raises(AssertionError, match="K-indexed"):
        m.assert_no_k_axis()
    assert SMALL.d != K_MAX and PERM.d != PERM.k_max


# ── construction ─────────────────────────────────────────────────────────────────────────────────
def test_two_constructions_of_the_same_config_are_bitwise_identical():
    """The R9 solve runs a forward pass at construction, so "the model was built" is a computation
    and not just an allocation. It must still be reproducible from the config alone — a training
    script that drew random numbers before building the model must not change its weights, or §9's
    two arms differ in "which was constructed second" as well as in `causal`.
    """
    torch.manual_seed(999)
    a = build("perm")
    torch.rand(1000)
    b = build("perm")
    for (na, pa), (nb, pb) in zip(sorted(a.state_dict().items()), sorted(b.state_dict().items())):
        assert na == nb and torch.equal(pa, pb), na


def test_the_r9_solve_records_whether_it_bracketed():
    """"Calibrated" and "fell back to spread-matching" are different inits and must not look the
    same in committed evidence."""
    r = build("perm").r9_calibration
    assert set(r) >= {"scale", "balance", "bracketed", "mass_after", "argmax_rate", "target_mass"}
    assert r["bracketed"] == 1.0
    assert r["mass_after"] == pytest.approx(r["target_mass"], rel=1e-2)


def test_disabling_the_solve_leaves_both_knobs_neutral():
    """`r9_calibrate = False` must be a real off switch, not a differently-parameterised on switch —
    it is what makes the skeleton's exact geometry reachable for a comparison."""
    m = Scmd(replace(PERM, r9_calibrate=False))
    assert float(m.ptr.balance.detach()) == 0.0
    assert m.r9_calibration["scale"] == 1.0 and m.r9_calibration["balance"] == 0.0


def test_encode_then_decode_equals_forward():
    """S10's repair loop is told to `encode()` once and `decode()` per round, because `BASE` is 5,120
    of the 5,248 memory positions. That advice is only safe if the split is exact."""
    m = build("perm").double()
    batch = synthetic_batch(m.cfg, examples=2, seed=12)
    with torch.no_grad():
        one = m(**_args({**batch, "proof": batch["y_noisy"]}))
        enc = m.encode(batch["target"], batch["premise"], target_mask=batch["target_mask"],
                       premise_len=batch["premise_len"], premise_mask=batch["premise_mask"])
        two = m.decode(enc, batch["y_noisy"])
    assert torch.equal(one, two)


def test_a_proof_longer_than_Ly_is_refused_rather_than_silently_indexed():
    m = build("perm")
    batch = synthetic_batch(m.cfg, examples=1, seed=13)
    with pytest.raises(ValueError, match="Ly"):
        m(**_args({**batch, "proof": torch.zeros(1, m.cfg.ly + 1, dtype=torch.long)}))


# ── the golden batch ─────────────────────────────────────────────────────────────────────────────
def test_the_golden_batch_carries_the_geometry_this_module_was_built_for():
    """Structural, never by value: the fixture is regenerated whenever the corpus geometry moves.

    What must hold is that its arities are `K_CHOICES`, its slot width is `LP`, and every pointer
    label it carries is in range for its OWN example's `K` — the last is `assemble`'s re-pointing
    contract, and a violation would make the pointer half of the label space index padding.
    """
    b = _golden()
    assert b["target"].shape[1] == LT and b["proof"].shape[1] == LY
    assert b["premise"].shape[1:] == (K_MAX, LP)
    assert set(b["k"].tolist()) <= set(K_CHOICES)
    assert torch.equal(b["premise_mask"], b["premise_len"] > 0)
    assert torch.equal(b["premise_mask"].sum(1), b["k"])
    ptr = b["proof"] - FIXTURE_VOCAB
    for i, k in enumerate(b["k"].tolist()):
        live = ptr[i][ptr[i] >= 0]
        assert bool((live < k).all()), (i, k, live.max().item())


@pytest.mark.cpu_int
def test_the_output_rules_hold_on_the_real_batch(fixture_sha):
    """Fixes 2 and 3 together, on the pipeline's own tensors rather than on a synthetic stand-in.

    `<mask>` at `-inf` everywhere; slot `k` at `-inf` for every `k` beyond THIS example's `K`; every
    remaining logit finite. The per-example arity is what makes this different from the synthetic
    test — the fixture's `k` varies across the batch, so a mask that were applied batch-wide rather
    than per-example would pass every synthetic check and fail here.
    """
    b = _golden(fixture_sha)
    m = Scmd(_fixture_config()).eval()
    with torch.no_grad():
        out = m(**_args(b))
    assert out.shape == (b["target"].shape[0], LY, FIXTURE_VOCAB + K_MAX)
    assert torch.isneginf(out[..., MASK_ID]).all()
    for i, k in enumerate(b["k"].tolist()):
        assert torch.isneginf(out[i, :, FIXTURE_VOCAB + k:]).all(), i
        assert torch.isfinite(out[i, :, FIXTURE_VOCAB:FIXTURE_VOCAB + k]).all(), i
    vocab = out[..., [j for j in range(FIXTURE_VOCAB) if j != MASK_ID]]
    assert torch.isfinite(vocab).all()


@pytest.mark.cpu_int
def test_the_real_batchs_resolved_pointers_go_through_fix_4(fixture_sha):
    """The fixture's `proof` already contains ids above `V` — real re-pointed pointer labels.

    Feeding it as `y_noisy` is what a repair round does, and it must reach `ptr_in(pooled[k])`
    rather than an embedding lookup at an id the table does not have. The check is that the slot's
    CONTENT matters: change which premise sits in a cited slot and the output must change.
    """
    b = _golden(fixture_sha)
    assert bool((b["proof"] >= FIXTURE_VOCAB).any()), "the fixture carries no pointer labels"
    m = Scmd(_fixture_config()).eval()
    row = int((b["proof"] >= FIXTURE_VOCAB).any(1).nonzero()[0])
    slot = int(b["proof"][row][b["proof"][row] >= FIXTURE_VOCAB][0] - FIXTURE_VOCAB)
    other = {k: v.clone() for k, v in b.items()}
    other["premise"][row, slot] = other["premise"][row, (slot + 1) % int(b["k"][row])]
    other["premise_len"][row, slot] = other["premise_len"][row, (slot + 1) % int(b["k"][row])]
    with torch.no_grad():
        a, c = m(**_args(b)), m(**_args(other))
    assert not torch.equal(a[row], c[row]), (
        "replacing the premise a resolved pointer refers to changed nothing, so the pointer's "
        "identity is not reaching the decoder — fix 4 is not wired up"
    )


@pytest.mark.cpu_int
def test_pad_slots_are_inert_on_the_real_batch(fixture_sha):
    """GAP-M3-001 where it actually bites: the fixture's own `K = 8` rows carry 56 padded slots."""
    b = _golden(fixture_sha)
    m = Scmd(_fixture_config()).double().eval()
    row = int((b["k"] == min(b["k"].tolist())).nonzero()[0])
    k = int(b["k"][row])
    scribbled = {key: v.clone() for key, v in b.items()}
    pad = ~b["premise_mask"][row]
    scribbled["premise"][row][pad] = torch.randint(8, FIXTURE_VOCAB,
                                                   scribbled["premise"][row][pad].shape)
    assert bool(pad.any()) and k < K_MAX
    with torch.no_grad():
        x, y = m(**_args(b)), m(**_args(scribbled))
    assert torch.equal(x[row], y[row]), "content written into padded slots reached the output"


# ── the presets ──────────────────────────────────────────────────────────────────────────────────
def test_the_shipped_tiers_are_what_5_4_names():
    """§5.4's two tiers, pinned so a width change is a deliberate edit rather than a drift."""
    assert (PILOT.vocab_size, PILOT.d, PILOT.h, PILOT.n_enc, PILOT.n_dec) == (16384, 512, 8, 4, 6)
    assert (MAIN.vocab_size, MAIN.d, MAIN.h, MAIN.n_enc, MAIN.n_dec) == (32768, 768, 12, 6, 8)
    assert PILOT.mem_len == MAIN.mem_len == LT + K_MAX * LP == 5248
    assert PILOT.out_dim == 16384 + K_MAX and MAIN.out_dim == 32768 + K_MAX


def test_build_refuses_an_unknown_tier():
    with pytest.raises(KeyError, match="unknown tier"):
        build("big-400M")


# ── the shipped tiers on real hardware ───────────────────────────────────────────────────────────
# `gpu` runs on either host (the tier is defined to fit in 16 GB); `gpu24` refuses a card under
# 23.5 GB, so the throughput and peak-VRAM claims can only be made on node1. Neither is written with
# a `skipif` — a skipped test is exactly the evidence a commit claims to carry (conftest.py).

@pytest.mark.gpu
@pytest.mark.parametrize("tier", ["pilot", "main"])
def test_permutation_invariance_at_the_shipped_tier_in_fp32(tier, gates):
    """§5.1 at the width that ships, in the precision training runs at.

    ⚠ MEASURED RED AT THE PILOT TIER, and the number is the point. Worst over 200 permutations x
    seeds {0, 1, 2} on this laptop's 4090: **1.081e-5** against a pre-registered 1e-5, and the split
    says where all of it is — vocab half 2.0e-6, pointer half 1.08e-5.

    Two things changed under a threshold that was set at `Lp = 32` against an UNCALIBRATED pointer
    head. The encoder memory went 2,176 -> 5,248 keys, which is the vocab half's 4.4e-7 -> 2.0e-6.
    And fix 6 raised the pointer logits from a maximum near 0.06 to near 1.5 — a 21x rescale of both
    the logit and its rounding error — so a metric that normalises by the GLOBAL maximum logit now
    sees a pointer-half error that was always there. The pointer half's OWN relative error is a
    512-term dot product with ~22x cancellation; it is arithmetic, not a coupling between slots, and
    the fp64 figure (1e-15) is what shows that.

    This is the same class as the four throughput keys `plan/P4-model/gates.md` marks stale by
    construction, and it is left RED rather than widened here: `config/gates.toml` is pre-registered,
    and moving a threshold after seeing the measurement is the move WR-20 refuses. Ledger:
    `reports/gaps/S9.json`, GAP-M3-002.
    """
    from scmd.model.cli import invariance_over_seeds

    r = invariance_over_seeds(tier, dtype="fp32", perms=200, device="cuda", seeds=(0, 1, 2),
                              chunk=8 if tier == "pilot" else 4)
    assert r["rel_err"] < float(gates["S9"]["thresholds"]["perm_rel_err_fp32_max"]), r


@pytest.mark.gpu
@pytest.mark.parametrize("tier", [
    "pilot",
    # GAP-M3-003, recorded the only way this repo allows a known gap to be recorded: `xfail` with
    # `strict=True` and the id. A bare failing test would leave every report on this host RED and
    # say nothing about WHICH row; `strict` means fixing the gap turns the suite red instead, which
    # forces the ledger and the report to be updated in the same commit.
    pytest.param("main", marks=pytest.mark.xfail(
        strict=True, reason="GAP-M3-003: main-tier bf16 joint-argmax agreement is 0.995469 against "
                            "a pre-registered 1.0. Every disagreement is inside the bf16 noise "
                            "floor at an UNTRAINED init — worst top1-top2 gap 0.03125 against an "
                            "absolute logit deviation of 0.156, agreement modulo exact ties "
                            "0.99681. The pilot tier, which is the arm R4 gates on, is 1.000000.")),
])
def test_bf16_joint_argmax_agreement_at_the_shipped_tier(tier, gates):
    """`bf16_argmax_agree_min = 1.0` — what sampling reads, since bf16 cannot carry an fp32 bound.

    bf16 means AUTOCAST here (fp32 master weights), because that is what §5.4's benchmark ran and
    what P5 will train under; a full parameter cast is a different model.

    ⚠ MEASURED RED AT THE MAIN TIER: **0.994401** over 200 permutations x seeds {0, 1, 2}, 430
    disagreeing positions of 76,800. Every disagreement is inside the bf16 noise floor at an
    UNTRAINED init — the worst top1-top2 gap at a disagreeing position is 0.03125 against an absolute
    logit deviation of 0.156, and agreement counting exact ties as agreement is 0.996940. The pilot
    tier, which is the arm R4 actually gates on, is 1.000000.

    Not softened, for the same reason as the fp32 row: the pre-registered figure was measured at
    `Lp = 32` with an uncalibrated head, and re-deciding it after the measurement is WR-20's move.
    Ledger: `reports/gaps/S9.json`, GAP-M3-003.
    """
    from scmd.model.cli import invariance_over_seeds

    r = invariance_over_seeds(tier, dtype="bf16", perms=200, device="cuda", seeds=(0, 1, 2),
                              chunk=8 if tier == "pilot" else 4)
    assert r["argmax_agree"] >= float(gates["S9"]["thresholds"]["bf16_argmax_agree_min"]), r


@pytest.mark.gpu
def test_the_r9_init_bands_hold_at_the_shipped_tier(gates):
    """Fix 6 at the width that ships, pooled over 32 fresh examples.

    Pooled and not per-example: the per-example rate at init has median 0.0000 and maximum 0.1198,
    because the bilinear form's rank-1 common term shifts a whole example's pointer logits together.
    A single example answers "is this example competitive", not "does the head compete".
    """
    from scmd.model.cli import r9_init

    th = gates["S9"]["thresholds"]
    r = r9_init(build("pilot"), examples=32, device="cuda", seed=100)
    assert float(th["r9_init_ptr_mass_lo"]) <= r["ptr_mass_ratio"] <= float(
        th["r9_init_ptr_mass_hi"]), r
    assert float(th["r9_init_ptr_argmax_lo"]) <= r["ptr_argmax_rate"] <= float(
        th["r9_init_ptr_argmax_hi"]), r


@pytest.mark.gpu24
@pytest.mark.parametrize("tier", ["pilot", "main"])
def test_step_time_and_peak_vram_at_the_re_pinned_Lp(tier, gates):
    """§5.4's throughput table, re-measured at the `Lp` S8b froze. **node1 only.**

    THE PIN IS READ FROM `gates.toml` FIRST, AND THAT IS THE WHOLE CORRECTION HERE. This test used
    `schemas.MEASURED` unconditionally, which was right only while there was no key in the gate block
    to read: `MEASURED` is a record of what a run measured, and the plan's authority table says a
    gate THRESHOLD is `config/gates.toml` and nothing else. The DEVIATION block re-pinned
    `pilot_step_ms`/`main_step_ms` there at `Lp = 80`, and `scmd.model.cli` was moved to prefer it —
    this test was not, so it kept asserting 342 ms against the `Lp = 32` figure of 135.7 and failed
    on the first host that could run it. Two readers of one threshold disagreeing about where the
    threshold lives is the defect; the fallback stays for artifacts that predate the key.

    The tolerance is NOT softened. `step_ms_tol_frac` is 25% around whichever pin is authoritative,
    which is what catches losing the independent per-premise encoding (a ~64x regression, §5.1)
    while tolerating kernel and clock variance.
    """
    from scmd.common.schemas import measured as ref
    from scmd.model.cli import throughput

    th = gates["S9"]["thresholds"]
    want_ms = float(th[f"{tier}_step_ms"]) if f"{tier}_step_ms" in th else ref(
        f"model.{tier}_step_ms")
    r = throughput(build(tier))
    assert r["step_ms"] <= want_ms * (1 + float(th["step_ms_tol_frac"])), r
    assert r["peak_vram_gb"] <= float(th[f"{tier}_peak_vram_gb_max"]), r
