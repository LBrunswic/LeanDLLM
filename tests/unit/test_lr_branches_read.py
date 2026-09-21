"""P17 Phase 0b · B's reducer on synthetic replicas whose regime is known.

An Ornstein-Uhlenbeck direction relaxes: its stationary variance is ∝ η and its spread stops growing
(β ≈ 0). A flat direction random-walks: spread ∝ η² n (α = 2, β = 1). The reducer must name both.
"""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

REPO = Path(__file__).resolve().parent.parent.parent
spec = importlib.util.spec_from_file_location("lrb", REPO / "tools" / "measure" / "lr_branches_read.py")
lrb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lrb)


def simulate(kind: str, mults=(0.1, 0.3, 1.0), replicas=24, ns=(100, 300, 1000), d=400, lam=5.0,
             diverged=(), poison=(), legacy=False):
    """`diverged` = (m, r) pairs that die after the first point, as a high-multiplier branch does;
    `poison` = pairs that write a nan at the last point; `legacy` = records with no `diverged` key
    and no `n_eff`, i.e. everything Phase 0b committed before divergence handling existed."""
    records, sketches = [], {}
    for m in mults:
        for r in range(replicas):
            g = torch.Generator().manual_seed(1000 * r + int(m * 1000))
            x = torch.zeros(d, dtype=torch.float64)
            eta = 1e-2 * m
            pts, sk = {}, {}
            for step in range(1, max(ns) + 1):
                noise = torch.randn(d, generator=g, dtype=torch.float64)
                x = x - (eta * lam * x if kind == "ou" else 0.0) + eta * noise
                if step in ns:
                    val = float((x ** 2).sum())
                    if (m, r) in poison and step == max(ns):
                        val = float("nan")
                    pts[str(step)] = {"heldout_loss": val, "dtheta_sq": val}
                    if not legacy:
                        pts[str(step)] |= {"n_eff": step, "n_skipped": 0}
                    sk[step] = x.clone()
            rec = {"mult": m, "replica": r, "points": pts}
            if not legacy:
                rec["diverged"] = None
            if (m, r) in diverged:
                keep = str(ns[0])
                rec["points"] = {keep: pts[keep]}
                sk = {ns[0]: sk[ns[0]]}
                rec["diverged"] = {"at_attempt": ns[1], "at_opt_step": ns[1], "n_target": ns[1],
                                   "n_reached": [ns[0]], "n_skipped": 6, "reason": "synthetic"}
            records.append(rec)
            sketches[(m, r)] = sk
    return lrb.reduce(records, sketches)


def test_a_random_walk_reads_alpha_two_and_beta_one():
    out = simulate("walk")
    assert out["alpha_S"]["1000"] == pytest.approx(2.0, abs=0.1)
    assert all(b == pytest.approx(1.0, abs=0.15) for b in out["beta_S"]["1"])


def test_a_relaxed_direction_reads_saturated_spread():
    out = simulate("ou", lam=50.0)
    # ηλ = 0.5 at m=1: relaxation within ~2 steps, so the spread is flat in n
    assert abs(out["beta_S"]["1"][-1]) < 0.15
    # stationary variance of x ~ η/(2λ) per coordinate -> alpha ≈ 1 at the largest m
    assert 0.7 < out["alpha_S"]["1000"] < 1.4


def test_a_walk_collapses_onto_sde_time_and_a_relaxed_one_still_satisfies_the_identity():
    """S = m·g(m·n) for ANY g, so alpha_S − beta_S = 1 and S/m collapses at matched t — and both
    hold whether g grows (walk) or saturates (OU). The identity is the parameterisation being
    right, never the regime: a saturating direction passes it exactly as a diffusing one does."""
    walk = simulate("walk")
    assert walk["collapse"], "a m/n lattice with a shared ratio must produce matched-t groups"
    assert walk["collapse_max_spread"] == pytest.approx(1.0, abs=0.35)
    assert walk["sde_residual_rms"] < 0.25
    assert simulate("ou", lam=50.0)["sde_residual_rms"] < 0.25


def test_one_diverged_replica_thins_its_cell_without_deleting_the_grid():
    """The old `all(y is not None)` guard meant a single missing multiplier deleted alpha_S at that
    n for every multiplier — which is what extending the design upward in m now causes."""
    out = simulate("walk", diverged=[(1.0, r) for r in range(24)])
    assert out["n_diverged"] == 24 and "1|0" in out["diverged"]
    assert out["cells"]["1|1000"]["replicas"] == 0
    assert out["cells"]["1|1000"]["censored"] is True
    # m=1 is gone at n=1000, and alpha_S still fits over the two multipliers that remain
    assert out["alpha_S"]["1000"] is not None
    assert out["alpha_S_mults"]["1000"] == [0.1, 0.3]
    assert out["cells"]["1|100"]["replicas"] == 24, "the point it did reach is still usable"


def test_one_nonfinite_replica_drops_that_replica_not_the_cell():
    out = simulate("walk", poison=[(1.0, 0)])
    cell = out["cells"]["1|1000"]
    assert cell["replicas"] == 23, "the nan replica is dropped"
    assert cell["mean"] is not None and math.isfinite(cell["mean"])
    assert math.isfinite(cell["S"])


def test_records_written_before_divergence_handling_still_reduce():
    """Backward compatibility with every record Phase 0b committed: no `diverged`, no `n_eff`."""
    out = simulate("walk", legacy=True)
    assert out["n_diverged"] == 0
    assert out["cells"]["1|1000"]["n_eff"] is None
    assert out["cells"]["1|1000"]["t"] == 1000, "t falls back to m*n when n_eff is absent"
    assert out["alpha_S"]["1000"] == pytest.approx(2.0, abs=0.1)
