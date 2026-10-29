"""P17 Phase 0's estimators against answers known in closed form.

Every estimator here decides a campaign setting — a pad weight, a CART `p`, a learning rate — so
each is checked on a problem whose answer is analytic before it is trusted on a checkpoint.
"""

from __future__ import annotations

import math

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import PAD_ID  # noqa: E402
from scmd.eval.graddiag import (  # noqa: E402
    Accumulator,
    Scheme,
    default_schemes,
    gsnr,
    hvp_autograd,
    hvp_fd,
    line_probe,
    named_trainable,
    noise_scale,
    power_iteration,
    preconditioned,
    sam_gap,
    scheme_gradients,
    stability_thresholds,
)
from scmd.model.objective import CLASS_TAIL, MdlmObjective  # noqa: E402
from scmd.model.scmd import Scmd, ScmdConfig  # noqa: E402

V, K, LT, LP, LY = 48, 4, 8, 6, 12


def tiny() -> Scmd:
    torch.manual_seed(0)
    return Scmd(ScmdConfig(vocab_size=V, d=16, h=2, n_enc=1, n_dec=1, lt=LT, ly=LY, lp=LP,
                           k_max=K, init_seed=0)).double()


def batch(seed: int, b: int = 3) -> dict:
    g = torch.Generator().manual_seed(seed)
    proof = torch.full((b, LY), PAD_ID, dtype=torch.long)
    mask = torch.zeros(b, LY, dtype=torch.bool)
    for i in range(b):
        n = 3 + i * 3
        proof[i, :n] = torch.randint(8, V, (n,), generator=g)
        proof[i, 1] = V + int(torch.randint(0, K, (1,), generator=g))
        mask[i, :n] = True
    return {"target": torch.randint(8, V, (b, LT), generator=g),
            "target_mask": torch.ones(b, LT, dtype=torch.bool),
            "premise": torch.randint(8, V, (b, K, LP), generator=g),
            "premise_len": torch.full((b, K), LP),
            "premise_mask": torch.ones(b, K, dtype=torch.bool),
            "proof": proof, "proof_mask": mask}


# ── schemes over one forward ─────────────────────────────────────────────────────────────────────
def test_class_components_sum_to_the_base_gradient():
    m = tiny()
    params = [p for _, p in named_trainable(m)]
    obj = MdlmObjective(p_tac=0.0, seed=0)
    bt = batch(1)
    c = obj.draw(bt, t=torch.tensor([0.4, 0.7, 0.9]))
    out = scheme_gradients(m, obj, bt, params, default_schemes(), corruption=c)
    base, den = out["base"]
    parts = [out["class:content"][0], out["class:pointer"][0], out["class:tail"][0]]
    for i, g in enumerate(base):
        assert torch.allclose(g, sum(p[i] for p in parts), atol=1e-5)
    assert out["class:tail"][1] == den, "class components share the base denominator"


def test_a_scheme_gradient_equals_training_on_that_objective():
    """A `pad` scheme's (Σw∇ce, D) must be exactly what `MdlmObjective(pad_weight=…)` backprops."""
    m = tiny()
    params = [p for _, p in named_trainable(m)]
    bt = batch(2)
    ref = MdlmObjective(p_tac=0.0, seed=0)
    c = ref.draw(bt, t=torch.tensor([0.3, 0.5, 0.8]))
    for sch, obj in ((Scheme("w", "pad", pad_weight=0.1, pad_norm="weighted"),
                      MdlmObjective(p_tac=0.0, pad_weight=0.1, pad_norm="weighted")),
                     (Scheme("k", "pad", pad_weight=0.1, pad_norm="content"),
                      MdlmObjective(p_tac=0.0, pad_weight=0.1, pad_norm="content")),
                     (Scheme("k1", "pad", pad_weight=1.0, pad_norm="content"),
                      MdlmObjective(p_tac=0.0, pad_weight=1.0, pad_norm="content")),
                     (Scheme("kc", "cart", cart_p=0.2, pad_norm="content"),
                      MdlmObjective(p_tac=0.0, t_weight="cart", cart_p=0.2, pad_norm="content")),
                     (Scheme("c", "cart", cart_p=0.2),
                      MdlmObjective(p_tac=0.0, t_weight="cart", cart_p=0.2))):
        (raw, den), = scheme_gradients(m, ref, bt, params, [sch], corruption=c).values()
        terms = obj.terms(m, bt, corruption=c)
        want = torch.autograd.grad(terms.loss_sum, params, allow_unused=True)
        assert den == pytest.approx(terms.denom, rel=1e-9)
        for g, w in zip(raw, want, strict=True):
            w = torch.zeros_like(g) if w is None else w.float()
            assert torch.allclose(g, w, atol=1e-5)


def test_the_tail_class_is_what_the_pad_weight_scales():
    m = tiny()
    params = [p for _, p in named_trainable(m)]
    obj = MdlmObjective(p_tac=0.0, seed=0)
    bt = batch(3)
    c = obj.draw(bt, t=torch.tensor([0.6, 0.6, 0.6]))
    out = scheme_gradients(m, obj, bt, params,
                           [Scheme("base", "pad"), Scheme("class:tail", "class",
                                                          classes=(CLASS_TAIL,)),
                            Scheme("w", "pad", pad_weight=0.25)], corruption=c)
    for gb, gt, gw in zip(out["base"][0], out["class:tail"][0], out["w"][0], strict=True):
        assert torch.allclose(gw, gb - 0.75 * gt, atol=1e-5)


def test_the_content_norm_report_is_the_base_norm_scaled_by_the_denominator_ratio():
    """`content_norm_report`: per step the two norms share the numerator, so
    `‖g‖_content = ‖g‖_base · D_base / D_content` exactly, `D_content` is `Σ 1/t` over content and
    pointer positions, and the medians are over steps. A tail-only micro-batch is counted."""
    from scmd.eval.graddiag import content_norm_report
    from scmd.model.objective import CLASS_CONTENT, CLASS_POINTER

    m = tiny()
    params = [p for _, p in named_trainable(m)]
    obj = MdlmObjective(p_tac=0.0, seed=0)
    steps = [[batch(10, b=2), batch(11, b=3)], [batch(12, b=3)], [batch(13, b=2), batch(14, b=2)]]
    rep = content_norm_report(m, obj, steps, params, pad_weight=0.1)
    assert rep["n_steps"] == 3 and rep["pad_weight"] == 0.1
    for row in rep["per_step"]:
        assert row["ratio"] == pytest.approx(row["d_base"] / row["d_content"])
        assert row["grad_norm_preclip_content"] == pytest.approx(
            row["grad_norm_preclip_base"] * row["ratio"], rel=1e-9)
        assert row["ratio"] > 1.0
    assert rep["median_ratio_d_base_over_d_content"] == sorted(
        r["ratio"] for r in rep["per_step"])[1]
    # D_content re-derived from the objective's own classes, same draws (the objective is seeded
    # and re-instantiated, so the corruption sequence is the same).
    obj2 = MdlmObjective(p_tac=0.0, seed=0)
    want = []
    for micros in steps:
        d = 0.0
        for b in micros:
            s = obj2.score_positions(m, b)
            keep = (s.classes == CLASS_CONTENT) | (s.classes == CLASS_POINTER)
            d += float(s.base_weights[keep].double().sum())
        want.append(d)
    assert [r["d_content"] for r in rep["per_step"]] == pytest.approx(want, rel=1e-9)
    assert rep["tail_only_micro"] == 0 and rep["n_steps_zero_content"] == 0
    assert "pad:w=0.1:content" in {s.name for s in default_schemes()}
    assert "pad:w=1:content" in {s.name for s in default_schemes()}


def test_the_content_norm_ratio_is_a_property_of_the_labels_and_the_noise_draw_not_the_weights():
    """WP-P2 (2026-10-25), checking the claim R8's A2 rescale rests on: `D_base` and `D_content`
    are sums of `1/t` over masked positions, selected by the gold labels' classes
    (`position_classes(y0, ...)`) and weighted by the corruption's `t` — the model's logits never
    enter either. So two models with different weights give BITWISE the same denominators (and so
    the same ratio) on the same batches under the same objective seed, while their pre-clip norms
    differ; and the ratio does move with the noise draw (the objective seed), which is why
    `pad_norm_content.py` seeds it from `--seed + checkpoint step` and records both."""
    from scmd.eval.graddiag import content_norm_report

    steps = [[batch(20, b=3), batch(21, b=2)], [batch(22, b=3)], [batch(23, b=2), batch(24, b=3)]]
    reps = []
    for perturb in (0.0, 0.5):
        m = tiny()
        with torch.no_grad():
            g = torch.Generator().manual_seed(7)
            for p in m.parameters():
                p.add_(perturb * torch.randn(p.shape, generator=g, dtype=p.dtype))
        params = [p for _, p in named_trainable(m)]
        reps.append(content_norm_report(m, MdlmObjective(p_tac=0.0, seed=3), steps, params,
                                        pad_weight=0.1))
    a, b = reps
    assert [(r["d_base"], r["d_content"]) for r in a["per_step"]] == \
        [(r["d_base"], r["d_content"]) for r in b["per_step"]]
    assert a["median_ratio_d_base_over_d_content"] == b["median_ratio_d_base_over_d_content"]
    assert a["median_grad_norm_preclip"]["base"] != b["median_grad_norm_preclip"]["base"]
    m = tiny()
    other = content_norm_report(m, MdlmObjective(p_tac=0.0, seed=4), steps,
                                [p for _, p in named_trainable(m)], pad_weight=0.1)
    assert [r["d_base"] for r in other["per_step"]] != [r["d_base"] for r in a["per_step"]]


# ── noise scale ──────────────────────────────────────────────────────────────────────────────────
def test_the_two_batch_estimator_recovers_a_known_trace_and_mean():
    """Per-example gradients g_i = G + ξ_i, ξ ~ N(0, σ²I) in d dims: |G|² and tr Σ = dσ² known."""
    d, sigma = 50, 0.7
    G = torch.full((d,), 0.3)
    gen = torch.Generator().manual_seed(0)
    acc = Accumulator(names=["encoder.layers.0.x"], params=[torch.zeros(d)],
                      schemes=[Scheme("base", "pad")], second_moments=False)
    b_small, n_small = 4, 8
    for _ in range(3000):
        smalls = []
        for _ in range(n_small):
            ex = G + sigma * torch.randn(b_small, d, generator=gen)
            smalls.append({"base": ([ex.sum(0)], float(b_small))})
        acc.add_big(smalls)
    ns = noise_scale(acc.moments["base"], b_small, b_small * n_small)["__all__"]
    assert ns["G2"] == pytest.approx(float(G.pow(2).sum()), rel=0.05)
    assert ns["trSigma"] == pytest.approx(d * sigma ** 2, rel=0.05)
    assert ns["B_simple"] == pytest.approx(d * sigma ** 2 / float(G.pow(2).sum()), rel=0.08)


def test_gsnr_is_mean_squared_over_variance_per_coordinate():
    d = 20_000
    mean, sd = 0.5, 1.0
    gen = torch.Generator().manual_seed(1)
    acc = Accumulator(names=["dec.0.ff.f1.weight"], params=[torch.zeros(d)],
                      schemes=[Scheme("base", "pad")])
    for _ in range(400):
        acc.add_big([{"base": ([mean + sd * torch.randn(d, generator=gen)], 1.0)}])
    got = gsnr(acc.moments["base"], ["dec_mat"])["dec_mat"]
    assert got["ratio_of_sums"] == pytest.approx(mean ** 2 / sd ** 2, rel=0.05)
    assert got["adam_gamma_median"] == pytest.approx(math.sqrt(0.25 / 1.25), rel=0.1)


# ── curvature ────────────────────────────────────────────────────────────────────────────────────
def quadratic(eigs):
    torch.manual_seed(0)
    q, _ = torch.linalg.qr(torch.randn(len(eigs), len(eigs), dtype=torch.float64))
    h = q @ torch.diag(torch.tensor(eigs, dtype=torch.float64)) @ q.T
    x = torch.randn(len(eigs), dtype=torch.float64, requires_grad=True)
    return h, x, (lambda: 0.5 * x @ h @ x)


def test_power_iteration_on_an_autograd_hvp_finds_the_top_eigenvalue():
    h, x, f = quadratic([9.0, 4.0, 1.0, 0.5, -2.0])
    res = power_iteration(lambda v: hvp_autograd(f, [x], v), [x], iters=200, tol=1e-9)
    assert res["lambda_max"] == pytest.approx(9.0, rel=1e-4)


def test_power_iteration_shifts_past_a_dominant_negative_eigenvalue():
    h, x, f = quadratic([3.0, 1.0, -8.0])
    res = power_iteration(lambda v: hvp_autograd(f, [x], v), [x], iters=500, tol=1e-10)
    assert res["lambda_top_magnitude"] == pytest.approx(-8.0, rel=1e-3)
    assert res["lambda_max"] == pytest.approx(3.0, rel=1e-3)


def test_the_finite_difference_hvp_agrees_with_autograd():
    h, x, f = quadratic([5.0, 2.0, 1.0, 0.1])
    v = [torch.randn(4, dtype=torch.float64)]
    a = hvp_autograd(f, [x], v)[0]
    b = hvp_fd(f, [x], v)[0]
    assert torch.allclose(a, b, rtol=1e-5, atol=1e-8)
    assert torch.allclose(a, h @ v[0], atol=1e-10)


def test_preconditioned_sharpness_matches_the_dense_eigendecomposition():
    h, x, f = quadratic([6.0, 3.0, 2.0, 1.0])
    v_hat = [torch.tensor([0.01, 1.0, 4.0, 0.25], dtype=torch.float64)]
    op = preconditioned(lambda v: hvp_autograd(f, [x], v), v_hat, 1e-8)
    res = power_iteration(op, [x], iters=500, tol=1e-12)
    p_inv_sqrt = torch.diag(1.0 / (v_hat[0].sqrt() + 1e-8).sqrt())
    want = float(torch.linalg.eigvalsh(p_inv_sqrt @ h @ p_inv_sqrt).max())
    assert res["lambda_max"] == pytest.approx(want, rel=1e-4)


def test_adams_threshold_is_38_over_eta_at_beta1_point_nine():
    t = stability_thresholds(3e-4, 0.9)
    assert t["adam_threshold"] == pytest.approx(38 / 3e-4)
    assert t["gd_threshold"] == pytest.approx(2 / 3e-4)


def test_the_line_probe_finds_the_minimiser_of_a_quadratic_along_a_direction():
    h, x, f = quadratic([4.0, 1.0])
    g = torch.autograd.grad(f(), [x])[0].detach()
    lr = 0.01
    res = line_probe(f, [x], [g], lr, multipliers=[0, 5, 10, 20, 30, 40])
    want = float(g @ g / (g @ h @ g))
    assert res["alpha_star"] == pytest.approx(want, rel=1e-6)


def test_the_sam_gap_is_the_second_order_term_on_a_quadratic_at_its_minimum():
    h = torch.diag(torch.tensor([4.0, 1.0], dtype=torch.float64))
    x = torch.tensor([1e-3, 0.0], dtype=torch.float64, requires_grad=True)
    f = lambda: 0.5 * x @ h @ x  # noqa: E731
    out = sam_gap(f, [x], rhos=(0.1,))
    # at x ≈ 0 along e1, gap ≈ ρ‖g‖ + ½ρ²·4
    assert out["gap_rho=0.1"] == pytest.approx(0.1 * 4e-3 + 0.5 * 0.01 * 4.0, rel=1e-2)
    assert float(x[0]) == pytest.approx(1e-3), "parameters are restored"


# ── P17 Phase 0b: SLQ ────────────────────────────────────────────────────────────────────────────
def test_lanczos_ritz_values_bracket_and_hit_the_extreme_eigenvalues():
    from scmd.eval.graddiag import lanczos, slq_density

    eigs = [10.0, 5.0, 3.0, 1.0, 0.5, -2.0]
    h, x, f = quadratic(eigs)
    run = lanczos(lambda v: hvp_autograd(f, [x], v), [x], steps=6, seed=1)
    d = slq_density([run])
    assert d["lambda_max"] == pytest.approx(10.0, rel=1e-6)
    assert d["lambda_min"] == pytest.approx(-2.0, rel=1e-6)
    assert sum(d["weights"]) == pytest.approx(1.0, rel=1e-9)


def test_slq_mass_above_a_cutoff_estimates_the_eigenvalue_fraction():
    from scmd.eval.graddiag import lanczos, mass_above, slq_density

    d = 60
    lam = torch.linspace(0.0, 1.0, d, dtype=torch.float64)
    q, _ = torch.linalg.qr(torch.randn(d, d, dtype=torch.float64, generator=torch.Generator().manual_seed(0)))
    h = q @ torch.diag(lam) @ q.T
    op = lambda v: [(h @ v[0].double()).to(v[0].dtype)]  # noqa: E731
    runs = [lanczos(op, [torch.zeros(d, dtype=torch.float64)], steps=d, seed=s) for s in range(40)]
    dens = slq_density(runs)
    assert mass_above(dens, 0.75) == pytest.approx(float((lam > 0.75).double().mean()), abs=0.06)
