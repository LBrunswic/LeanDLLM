"""D6 + R14 in the noise: a proof declaration and its uses under ONE coin, so `1/t` stays exact.

The maintainer's R14 (2026-10-20, Q9 option (c)): "couple each proof declaration with its uses at
draw time". `scmd.model.noise.corrupt_coupled` draws one uniform per MERGED unit — the tactic unit
(or, token-wise, the position) of a declaration, union every unit holding one of its uses — so:

  * every position's masking marginal is `mask_prob(t)` = `t` EXACTLY (the property the `1/t` weight
    needs; measured here per position, both granularities);
  * D6 holds by construction: no draw leaves a use visible with its declaration masked (`lc`'s DV5);
  * `[S10]`'s `tactic_atomic_frac` stays 1.0 on the ORIGINAL spans (a merged unit is a union of them);
  * the closed-form NELBO identity `E[(1/t) Σ_masked c_i] = Σ c_i` holds through the real draw.

`unit` tier: CPU, seeded, no model.
"""
from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scmd.model.noise import (LINEAR, Span, atomic_units, corrupt_coupled,  # noqa: E402
                              coupled_unit_index, tactic_atomic_frac)

LY = 12
#: proof: a binder at 1 used at 4 and 9; a binder at 6 used at 7. Tactics [0,3) [3,6) [6,8) [8,11).
COUPLE = [-1, -1, -1, -1, 1, -1, -1, 6, -1, 1, -1, -1]
SPANS = [Span(0, 3), Span(3, 6), Span(6, 8), Span(8, 11)]


def reference_coupled_units(spans, couple, proof):
    """`scmd.data.view.dv_example.coupled_units` at `scmd-dv-example/1` (WP-E2-data, 65d677b),
    transcribed: the data side's reference merge, which the model's draw must agree with."""
    ps, pe = proof
    unit_of, units = {}, []
    for a, b in sorted(spans):
        if a >= b:
            continue
        units.append(list(range(a, b)))
        for p in range(a, b):
            unit_of[p] = len(units) - 1
    for p in range(ps, pe):
        if p not in unit_of:
            unit_of[p] = len(units)
            units.append([p])
    parent = list(range(len(units)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for dp, uses in couple:
        for u in uses:
            a, b = find(unit_of[dp]), find(unit_of[u])
            if a != b:
                parent[max(a, b)] = min(a, b)
    groups = {}
    for j, us in enumerate(units):
        groups.setdefault(find(j), []).extend(us)
    return sorted((sorted(g) for g in groups.values()), key=lambda g: g[0])


def _groups(rep):
    g = {}
    for p, r in enumerate(rep):
        g.setdefault(r, []).append(p)
    return sorted(g.values(), key=lambda x: x[0])


def _pairs():
    out = {}
    for u, dp in enumerate(COUPLE):
        if dp >= 0:
            out.setdefault(dp, []).append(u)
    return [(dp, tuple(us)) for dp, us in out.items()]


def test_the_merged_units_are_the_data_sides_reference_merge_for_both_granularities():
    tac = coupled_unit_index(LY, COUPLE, units=SPANS)
    assert _groups(tac) == reference_coupled_units([(s.start, s.end) for s in SPANS], _pairs(),
                                                   (0, LY))
    assert _groups(tac) == [[0, 1, 2, 3, 4, 5, 8, 9, 10], [6, 7], [11]]
    tok = coupled_unit_index(LY, COUPLE)
    assert _groups(tok) == reference_coupled_units([], _pairs(), (0, LY))
    assert _groups(tok) == [[0], [1, 4, 9], [2], [3], [5], [6, 7], [8], [10], [11]]
    assert all(r == min(g) for g in _groups(tok) for r in [tok[g[0]]])


@pytest.mark.parametrize("p_tac", [0.0, 1.0, 0.5])
def test_every_position_is_masked_at_rate_t_and_every_merged_unit_is_one_coin(p_tac):
    """The per-position mask rate is `t` for EVERY position — declarations, uses, the residue — at a
    fixed `t`, over 40,000 draws (4 sigma = 0.0092). And each merged unit is all-or-nothing."""
    n, t = 40_000, 0.3
    y0 = torch.arange(LY).repeat(n, 1) + 10
    cpl = torch.tensor(COUPLE).repeat(n, 1)
    g = torch.Generator().manual_seed(1)
    c = corrupt_coupled(y0, t=torch.full((n,), t, dtype=torch.float64), couple_of=cpl,
                        spans=[SPANS] * n, p_tac=p_tac, generator=g)
    rate = c.masked.double().mean(0)
    sd = (t * (1 - t) / n) ** 0.5
    assert float((rate - t).abs().max()) < 4 * sd, rate
    for groups, rows in ((_groups(coupled_unit_index(LY, COUPLE, units=SPANS)), c.tactic),
                         (_groups(coupled_unit_index(LY, COUPLE)), ~c.tactic)):
        sub = c.masked[rows]
        if sub.shape[0] == 0:
            continue
        for grp in groups:
            w = sub[:, grp]
            assert bool((w.all(1) | ~w.any(1)).all()), grp


@pytest.mark.parametrize("p_tac", [0.0, 0.5, 1.0])
def test_D6_holds_on_every_draw_and_tactic_units_stay_atomic(p_tac):
    """DV5: no use is visible while its declaration is masked. `[S10]`: every ORIGINAL span is masked
    in full or kept, under the coupled draw (a merged unit is a union of whole spans)."""
    n = 5_000
    y0 = torch.arange(LY).repeat(n, 1) + 10
    cpl = torch.tensor(COUPLE).repeat(n, 1)
    t = LINEAR.sample_t(n, generator=torch.Generator().manual_seed(3))
    c = corrupt_coupled(y0, t=t, couple_of=cpl, spans=[SPANS] * n, p_tac=p_tac,
                        generator=torch.Generator().manual_seed(4))
    for u, dp in enumerate(COUPLE):
        if dp >= 0:
            assert not bool((~c.masked[:, u] & c.masked[:, dp]).any()), (u, dp)
            assert bool((c.masked[:, u] == c.masked[:, dp]).all()), (u, dp)
    tac = c.tactic
    assert tactic_atomic_frac(c.masked[tac], [SPANS] * int(tac.sum())) == 1.0
    assert bool((c.y_noisy == torch.where(c.masked, torch.ones_like(y0), y0)).all())


def test_the_closed_form_nelbo_holds_through_the_coupled_draw():
    """`[S10]`'s identity under R14: with a context-independent per-position cost `c_i`,
    `E_t E_q[(1/t) Σ_{masked} c_i] = Σ_i c_i` — exact for any coupling that keeps each position's
    marginal at `t`. 200,000 examples, relative error < 2% (the estimator's sd here is ~0.6%)."""
    n = 200_000
    cost = torch.linspace(0.5, 3.0, LY, dtype=torch.float64)
    y0 = torch.zeros(n, LY, dtype=torch.long) + 10
    cpl = torch.tensor(COUPLE).repeat(n, 1)
    g = torch.Generator().manual_seed(11)
    t = LINEAR.sample_t(n, generator=g)
    c = corrupt_coupled(y0, t=t, couple_of=cpl, spans=[SPANS] * n, p_tac=0.5, generator=g)
    est = float(((c.masked.double() * cost).sum(1) * LINEAR.weight(t)).mean())
    assert est == pytest.approx(float(cost.sum()), rel=0.02)


def test_the_draw_advances_the_generator_by_a_fixed_amount_whatever_the_coins_say():
    """`corrupt`'s purity rule: coin (B,), token uniforms (B, Ly), tactic uniforms (B, Ly) on every
    call, so example 5's noise never depends on example 4's coin."""
    y0 = torch.zeros(3, LY, dtype=torch.long) + 10
    cpl = torch.tensor(COUPLE).repeat(3, 1)
    states = []
    for p_tac in (0.0, 1.0):
        g = torch.Generator().manual_seed(9)
        corrupt_coupled(y0, t=torch.full((3,), 0.5, dtype=torch.float64), couple_of=cpl,
                        spans=[SPANS] * 3, p_tac=p_tac, generator=g)
        states.append(g.get_state())
    assert torch.equal(states[0], states[1])
    g = torch.Generator().manual_seed(9)
    torch.rand(3, generator=g)
    torch.rand(3, LY, generator=g)
    torch.rand(3, LY, generator=g)
    assert torch.equal(g.get_state(), states[0])


def test_refusals():
    from scmd.model.noise import NoiseError
    y0 = torch.zeros(2, LY, dtype=torch.long)
    t = torch.full((2,), 0.5, dtype=torch.float64)
    with pytest.raises(NoiseError, match="couple_of"):
        corrupt_coupled(y0, t=t, couple_of=torch.full((2, LY - 1), -1))
    with pytest.raises(NoiseError, match="no spans"):
        corrupt_coupled(y0, t=t, couple_of=torch.full((2, LY), -1), p_tac=0.5)
    with pytest.raises(NoiseError, match="outside"):
        coupled_unit_index(4, [-1, 7, -1, -1])
    assert atomic_units([Span(0, 2), Span(1, 3)])[1] == 1
