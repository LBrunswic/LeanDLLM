"""P17 Phase 0b · B's reducer on synthetic replicas whose regime is known.

An Ornstein-Uhlenbeck direction relaxes: its stationary variance is ∝ η and its spread stops growing
(β ≈ 0). A flat direction random-walks: spread ∝ η² n (α = 2, β = 1). The reducer must name both.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

REPO = Path(__file__).resolve().parent.parent.parent
spec = importlib.util.spec_from_file_location("lrb", REPO / "tools" / "measure" / "lr_branches_read.py")
lrb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lrb)


def simulate(kind: str, mults=(0.1, 0.3, 1.0), replicas=24, ns=(100, 300, 1000), d=400, lam=5.0):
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
                    pts[str(step)] = {"heldout_loss": float((x ** 2).sum()), "dtheta_sq": float((x ** 2).sum())}
                    sk[step] = x.clone()
            records.append({"mult": m, "replica": r, "points": pts})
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
