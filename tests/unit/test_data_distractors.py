"""§7.1's tiers and curriculum — the invariants that make the distractor draw evidence.

Two of these are `gates.toml` states with no tolerance, and both are asserted on the ROWS a draw
produces rather than on any sampler's control flow: a drawn distractor is never a gold dependency
and never the target, and the mixture is a probability vector at every interpolation point.

The third is the one §7.2's whole data-ceiling argument rests on: the draw is a pure function of
`(run_seed, epoch, example_id)`. Epoch 37 built alone must equal epoch 37 built after epochs 0..36,
or a resumed run is not the run it resumed.
"""

from __future__ import annotations

import pytest

from scmd.common.schemas import CURRICULUM_END, CURRICULUM_START, DISTRACTOR_TIERS, check_curriculum
from scmd.data.distractors import (RANDOM, RETRIEVAL_HARD, SIBLING, DistractorError,
                                   PremisePools, curriculum_weights, draw, epoch_progress,
                                   sample_distractors, tier_counts)

#: `(random, sibling, retrieval_hard)` — one tier at weight 1.0, for the per-tier tests.
ONLY_RANDOM = (1.0, 0.0, 0.0)
ONLY_SIBLING = (0.0, 1.0, 0.0)
ONLY_HARD = (0.0, 0.0, 1.0)


def _pools(n_modules: int = 8, per_module: int = 12) -> PremisePools:
    module_of = {}
    for m in range(n_modules):
        for i in range(per_module):
            module_of[f"Mathlib.M{m}.lemma_{i}"] = f"Mathlib.M{m}"
    return PremisePools.build(module_of)


POOLS = _pools()
TARGET = "Mathlib.M0.lemma_0"
GOLD = ["Mathlib.M1.lemma_1", "Mathlib.M2.lemma_2"]
HARD = [f"Mathlib.M3.lemma_{i}" for i in range(10)]


# ── the curriculum ───────────────────────────────────────────────────────────────────────────────

def test_the_endpoints_are_exact_and_not_merely_close():
    """`a + (b - a) * 1.0` is `b` in exact arithmetic and need not be in binary floating point."""
    assert curriculum_weights(0.0) == tuple(float(w) for w in CURRICULUM_START)
    assert curriculum_weights(1.0) == tuple(float(w) for w in CURRICULUM_END)


def test_the_mixture_is_a_probability_vector_at_every_one_of_1001_points():
    """S8's gate. The classic bug interpolates each component against a mis-typed endpoint: the
    vector stays plausible, sums to something near 1, and quietly reweights the corpus."""
    for i in range(1001):
        w = curriculum_weights(i / 1000.0)
        check_curriculum(w, tol=1e-9)
        assert abs(sum(w) - 1.0) < 1e-9, (i, w)
        assert len(w) == len(DISTRACTOR_TIERS)


def test_the_hard_tier_rises_and_the_easy_one_falls_monotonically():
    """§7.1 v1.2 anneals (0.70, 0.25, 0.05) to (0.10, 0.25, 0.65) — the shape, not just the ends: a
    sign error in one component would still pass the sum check."""
    xs = [curriculum_weights(i / 100.0) for i in range(101)]
    idx = {t: i for i, t in enumerate(DISTRACTOR_TIERS)}
    assert all(a[idx["random"]] >= b[idx["random"]] - 1e-12 for a, b in zip(xs, xs[1:]))
    assert all(a[idx["retrieval_hard"]] <= b[idx["retrieval_hard"]] + 1e-12
               for a, b in zip(xs, xs[1:]))
    assert all(abs(x[idx["sibling"]] - 0.25) < 1e-9 for x in xs)


def test_the_withdrawn_tier_is_gone_from_the_schema_and_not_merely_weighted_to_zero():
    """A tier at weight 0.00 is a tier that can come back by editing one float. `near_miss` may not.

    Every `BASE` slot must carry a TRUE statement, and the decisive reason is R4's: under a
    hypothesis-style substrate a false premise lets a model derive `False`, close any goal, and
    score on verified pass@1 without selecting anything. That is a property of the SCHEMA, so it is
    asserted there — `DISTRACTOR_TIERS` is what the shard manifest, the curriculum and every
    tier-mix diagnostic index by.
    """
    assert "near_miss" not in DISTRACTOR_TIERS
    assert len(DISTRACTOR_TIERS) == len(CURRICULUM_START) == len(CURRICULUM_END) == 3
    assert tuple(CURRICULUM_END) == (0.10, 0.25, 0.65)


def test_progress_outside_the_unit_interval_is_an_error():
    for bad in (-0.01, 1.01):
        with pytest.raises(DistractorError, match=r"progress must be in \[0, 1\]"):
            curriculum_weights(bad)


def test_the_last_epoch_reaches_the_end_mixture():
    """`epoch / n_epochs` never does: a 100-epoch run would stop at 0.99 of the anneal and the
    hardest curriculum point would never be trained on."""
    assert epoch_progress(0, 100) == 0.0
    assert epoch_progress(99, 100) == 1.0
    assert curriculum_weights(epoch_progress(99, 100)) == tuple(float(w) for w in CURRICULUM_END)
    assert epoch_progress(0, 1) == 0.0


# ── the split ────────────────────────────────────────────────────────────────────────────────────

def test_tier_counts_sum_to_n_exactly_at_every_curriculum_point():
    """The remainder is allocated stochastically, so `n` slots are still always exactly filled — a
    rounding shortfall would show up as a silently smaller BASE."""
    import random
    rng = random.Random(0)
    for i in range(0, 101):
        w = curriculum_weights(i / 100.0)
        for n in (0, 1, 3, 7, 8, 16, 31, 32, 62, 64):
            c = tier_counts(n, w, rng)
            assert sum(c.values()) == n, (i, n, c)
            assert set(c) == set(DISTRACTOR_TIERS)
            assert all(v >= 0 for v in c.values())


def test_tier_counts_are_reproducible_from_the_examples_own_stream():
    """Two hosts building the same `(seed, epoch, example_id)` must get the same counts.

    The split now CONSUMES the rng — that is the S8b change, and it is why this test asserts
    reproducibility from an identically seeded stream rather than that the stream is untouched.
    Purity is unaffected: `draw` seeds from `(seed, epoch, example_id)` and nothing else, which
    `test_the_draw_is_pure_in_seed_epoch_and_example_id` checks end to end.
    """
    import random
    w = curriculum_weights(0.5)
    assert tier_counts(60, w, random.Random(7)) == tier_counts(60, w, random.Random(7))


def test_every_tier_gets_its_floor_however_the_remainder_falls():
    """Stochastic allocation may only move the REMAINDER. A tier whose exact share is 3.25 gets at
    least 3 every time, or the noise the change introduces is unbounded rather than sub-unit."""
    import random
    rng = random.Random(3)
    w = curriculum_weights(1.0)
    for _ in range(200):
        c = tier_counts(37, w, rng)
        for t, x in zip(DISTRACTOR_TIERS, w):
            assert c[t] >= int(37 * x), (t, c)
            assert c[t] <= int(37 * x) + 1, (t, c)


def test_the_remainder_allocation_is_unbiased_which_is_what_the_mixture_gate_rests_on():
    """`E[count_t] = n·w_t` exactly. THE reason the allocator changed at S8b.

    Largest-remainder is deterministic and biased: at n=5 with (0.10, 0.25, 0.65) the exact split
    is (0.5, 1.25, 3.25) and the single leftover always goes to `random`, so the smallest weight is
    over-served 100% of the time at exactly the arities where one slot is 20% of the example. Over
    corpus_v1's real arity mix that is `maxdev 0.0033` against `[S8b].mixture_realised_maxdev`'s
    0.0041 — a gate with 20% of its budget left for every real corpus effect, i.e. one measuring
    its own rounding rule.

    Asserted here on the small-n case that carries the bias, at a tolerance far tighter than the
    0.10 the old allocator would produce and far looser than the gate's own budget.
    """
    import random
    rng = random.Random(0)
    w = (0.10, 0.25, 0.65)
    n, trials = 5, 40_000
    totals = {t: 0 for t in DISTRACTOR_TIERS}
    for _ in range(trials):
        for t, c in tier_counts(n, w, rng).items():
            totals[t] += c
    for t, x in zip(DISTRACTOR_TIERS, w):
        got = totals[t] / (trials * n)
        assert abs(got - x) < 0.005, (t, got, x)


# ── the draw ─────────────────────────────────────────────────────────────────────────────────────

def test_no_drawn_distractor_is_a_gold_dependency_or_the_target():
    """`gold_in_hard_negatives_max = 0` generalised to every tier. A distractor that is the
    answer is not a hard example — it is a corrupt label."""
    for p in (0.0, 0.25, 0.5, 0.75, 1.0):
        for ex in range(40):
            d = draw(TARGET, GOLD, n=20, weights=curriculum_weights(p), pools=POOLS, hard=HARD,
                     example_id=ex)
            assert not set(d.names) & {TARGET, *GOLD}, (p, ex, d.names)


def test_the_requested_count_is_not_shadowed_by_a_tier_tally():
    """`n = add(...)` inside `draw` rebound the function's own slot count, so the redistribution
    computed `missing` from one tier's tally and filled nothing. A tier that cannot supply at all,
    at weight 1.0, is the case that shows it — an empty `hard` list now, an empty bank before."""
    d = draw(TARGET, GOLD, n=12, weights=ONLY_HARD, pools=POOLS, hard=())
    assert len(d) == 12


def test_slots_are_distinct_so_one_premise_never_occupies_two():
    for ex in range(40):
        d = draw(TARGET, GOLD, n=24, weights=curriculum_weights(0.6), pools=POOLS, hard=HARD,
                 example_id=ex)
        assert len(set(d.names)) == len(d.names)


def test_the_requested_number_of_slots_is_always_filled_when_the_universe_can():
    for n in (1, 5, 20, 50):
        d = draw(TARGET, GOLD, n=n, weights=curriculum_weights(0.5), pools=POOLS, hard=HARD)
        assert len(d) == n, d.as_dict()


def test_the_draw_is_pure_in_seed_epoch_and_example_id():
    """§7.2's data ceiling rests on the theorem repeating while the instance does not, and §9's
    ablations compare runs that must have seen identical inputs. Epoch 37 built ALONE must equal
    epoch 37 built after epochs 0..36 — which is true iff the draw never reads a running stream."""
    kw = dict(n=16, weights=curriculum_weights(0.5), pools=POOLS, hard=HARD)
    a = draw(TARGET, GOLD, seed=11, epoch=37, example_id=5, **kw)
    for _ in range(3):
        for e in range(37):
            draw(TARGET, GOLD, seed=11, epoch=e, example_id=5, **kw)
    b = draw(TARGET, GOLD, seed=11, epoch=37, example_id=5, **kw)
    assert (a.names, a.tiers) == (b.names, b.tiers)


def test_a_different_epoch_or_example_or_seed_gives_a_different_draw():
    """The other half of purity: §7.2 needs the INSTANCE to change even though the theorem does."""
    kw = dict(n=16, weights=curriculum_weights(0.5), pools=POOLS, hard=HARD)
    base = draw(TARGET, GOLD, seed=1, epoch=0, example_id=0, **kw).names
    assert draw(TARGET, GOLD, seed=1, epoch=1, example_id=0, **kw).names != base
    assert draw(TARGET, GOLD, seed=1, epoch=0, example_id=1, **kw).names != base
    assert draw(TARGET, GOLD, seed=2, epoch=0, example_id=0, **kw).names != base


def test_the_sibling_tier_draws_from_the_targets_own_module():
    d = draw(TARGET, GOLD, n=40, weights=ONLY_SIBLING, pools=POOLS, hard=HARD)
    sibs = [n for n, t in zip(d.names, d.tiers) if t == SIBLING]
    assert sibs and all(n.startswith("Mathlib.M0.") for n in sibs)


def test_a_module_too_small_falls_back_to_the_namespace_rather_than_to_random():
    """§7.1 says "same file / same namespace", and a one-declaration module would otherwise make
    the tier a no-op whose shortfall lands silently on `random`."""
    pools = PremisePools.build({"Mathlib.Tiny.only": "Mathlib.Tiny",
                                **{f"Mathlib.Tiny.other_{i}": f"Mathlib.Other{i}"
                                   for i in range(6)}})
    assert len(pools.siblings_of("Mathlib.Tiny.only")) >= 4


def test_the_retrieval_hard_tier_draws_only_from_the_precomputed_list():
    d = draw(TARGET, GOLD, n=8, weights=ONLY_HARD, pools=POOLS, hard=HARD)
    picked = [n for n, t in zip(d.names, d.tiers) if t == RETRIEVAL_HARD]
    assert picked and set(picked) <= set(HARD)


def test_a_short_tier_is_redistributed_to_the_HARDER_tiers_not_padded_with_random():
    """`sibling` is now the tier that can run out — a one-declaration module supplies nothing.
    Padding with `random` would make the easiest tier absorb every shortfall, which is backwards:
    a target whose module is thin is not thereby easier to distract from."""
    thin = PremisePools.build({TARGET: "Mathlib.M0", **{g: "Mathlib.Elsewhere" for g in GOLD},
                               **{f"Mathlib.Far.lemma_{i}": "Mathlib.Far" for i in range(50)}})
    d = draw(TARGET, GOLD, n=20, weights=ONLY_SIBLING, pools=thin, hard=HARD)
    assert len(d) == 20
    assert d.shortfall[SIBLING] == 20
    counts = d.tier_counts()
    assert counts[SIBLING] == 0
    assert counts[RETRIEVAL_HARD] == len(HARD)      # every hard negative available, taken first
    assert counts[RANDOM] == 20 - len(HARD)


def test_the_shortfall_is_recorded_rather_than_absorbed():
    """`[S8b].mixture_realised_maxdev` compares the realised mixture against a nominal, and the
    nominal has to account for what the corpus could actually supply."""
    d = draw(TARGET, GOLD, n=20, weights=ONLY_HARD, pools=POOLS, hard=HARD[:3])
    assert d.shortfall[RETRIEVAL_HARD] == 17
    assert d.as_dict()["shortfall"][RETRIEVAL_HARD] == 17


# ── the K contract ───────────────────────────────────────────────────────────────────────────────

def test_gold_that_does_not_fit_K_is_an_error_and_never_a_truncation():
    """§3's sufficiency guarantee is that BASE presents every gold premise. Truncating would make
    it false — the one thing `shard.sufficiency_frac = 1.0` exists to prevent."""
    with pytest.raises(DistractorError, match="do not fit K"):
        sample_distractors(TARGET, GOLD * 5, k=8, pools=POOLS, hard=HARD)


def test_sample_distractors_fills_exactly_the_slots_gold_leaves():
    for k in (8, 16, 32, 64):
        d = sample_distractors(TARGET, GOLD, k=k, pools=POOLS, hard=HARD, progress=0.5)
        assert len(d) == k - len(GOLD)


# ══ GAP-M2-012: the target's own file, and the supply the draw can see ═══════════════════════════
def test_a_target_that_is_not_drawable_still_resolves_its_own_module():
    """The defect P4's entry repaired: 108,165 of corpus_v2's 192,836 targets had no file.

    A slot must be renderable, so only the premise universe is DRAWABLE; but `siblings_of` looks up
    the TARGET's module, and a target no theorem cites is not in that universe. One mapping serving
    both roles meant the lookup returned `()` and `min_pool` fell straight through to the namespace,
    so §7.1's "same file" half was unavailable for 56% of the corpus with nothing reporting it.
    """
    module_of = {f"Mathlib.M0.lemma_{i}": "Mathlib.M0" for i in range(6)}
    module_of["Mathlib.M0.uncited_target"] = "Mathlib.M0"       # declared there, cited by no one
    pools = PremisePools.build(module_of, drawable=[n for n in module_of if "uncited" not in n])

    assert "Mathlib.M0.uncited_target" not in pools.universe, "an uncited target is not drawable"
    assert pools.module_of["Mathlib.M0.uncited_target"] == "Mathlib.M0", "but it has a file"
    assert pools.siblings_of("Mathlib.M0.uncited_target") == pools.by_module["Mathlib.M0"]
    assert "Mathlib.M0.uncited_target" not in pools.by_module["Mathlib.M0"], \
        "a name that cannot be rendered must never reach a slot, however it was looked up"


def test_drawable_defaults_to_every_key_so_old_callers_are_unchanged():
    """`tools/measure/slot_closure.py` and `tools/fixtures.py` pass a premise universe and nothing
    else. The repair must be invisible to them, or it is a second behaviour change riding along."""
    module_of = {f"Mathlib.M{m}.lemma_{i}": f"Mathlib.M{m}" for m in range(3) for i in range(5)}
    assert PremisePools.build(module_of) == PremisePools.build(module_of, drawable=module_of)


def test_the_draw_records_what_it_asked_for_and_what_the_pool_offered():
    """`mixture_vs_achievable_maxdev` is computed from these two, so they are the measurement.

    Recorded during the draw rather than re-derived afterwards: `random` scans all of `universe`
    per example, and a second pass to learn the eligible count would double the cost of the
    corpus-scale pass to recover a number the draw already had in hand.
    """
    d = draw(TARGET, GOLD, n=20, weights=ONLY_SIBLING, pools=POOLS, hard=HARD)
    assert d.want[SIBLING] == 20
    # M0 holds 12 premises, one of which is the target itself
    assert d.eligible[SIBLING] == 11
    assert d.ceiling(SIBLING) == 11, "min(want, eligible) — a rich tier cannot bank credit"
    assert d.shortfall[SIBLING] == 9
    assert d.want[SIBLING] - d.shortfall[SIBLING] == d.ceiling(SIBLING)


def test_the_ceiling_is_the_demand_when_the_pool_is_deep():
    """The other side: a tier that can be filled reports its DEMAND as the ceiling, not the pool
    size. Otherwise every deep tier would look like it was over-supplied and the achievable mixture
    would exceed 1."""
    d = draw(TARGET, GOLD, n=4, weights=ONLY_SIBLING, pools=POOLS, hard=HARD)
    assert d.want[SIBLING] == 4
    assert d.eligible[SIBLING] == 11
    assert d.ceiling(SIBLING) == 4
    assert d.shortfall[SIBLING] == 0


# ── the eligible view: an optimisation that is only allowed if it changes nothing ────────────────
@pytest.mark.parametrize("n_pool", [3, 20, 277, 278, 5000])
@pytest.mark.parametrize("k", [1, 4, 64])
@pytest.mark.parametrize("n_banned", [0, 1, 3, 9])
def test_the_eligible_view_draws_exactly_what_the_full_scan_draws(n_pool, k, n_banned):
    """`_take`'s fast path must be bit-for-bit the slow path, RNG state included.

    The fast path exists because the slow one was 85% of a training step (see `_take`'s docstring),
    but the draw it produces is what §7.2's data-ceiling argument and every committed corpus figure
    rest on. So this does not check "similar" or "same length": same names, same order, same eligible
    count, and the SAME RNG STATE AFTERWARDS — because `_take` is called up to three times from one
    `draw` off one generator, and a fast path that consumed a different number of random words would
    leave the first tier identical and every later tier silently different.

    `n_pool` straddles 277, CPython's `setsize` for `k = 64`: below it `random.sample` copies the
    population and partial-shuffles, above it it rejection-samples indices. Both branches reach the
    view, and only one of them was reasoned about when it was written.

    WHAT THIS TEST DOES AND DOES NOT CATCH, measured rather than assumed. Perturbing the index
    mapping by one position fails 13 of the 60 cases. Perturbing the RNG *stream* — consuming an
    extra word before the sample — fails NONE of them, and that is a property of `random.sample`
    rather than a weakness here: `_randbelow` rejects any 13-bit draw at or above `n` (39% of them
    at `n = 4997`), so a one-word shift is usually absorbed by the rejection loop and lands on the
    same accepted index. The `getstate()` assertion is therefore belt-and-braces for a large shift,
    not the primary check; the primary check is the mapping, and that one is sharp.
    """
    from scmd.data.distractors import _take
    from scmd.common.rng import python_random

    pool = tuple(f"P.lemma_{i:05d}" for i in range(n_pool))
    index = {n: i for i, n in enumerate(pool)}
    # Ban from the front, the middle and the end: a hole-shifting bug that only reads the first
    # hole passes a ban set drawn from one region.
    picks = [0, n_pool // 2, n_pool - 1, 1, n_pool // 3, 2, n_pool - 2, 7, 11][:n_banned]
    banned = {pool[p] for p in picks if p < n_pool}

    slow_rng, fast_rng = python_random(1234), python_random(1234)
    slow_names, slow_n = _take(pool, k, banned=banned, rng=slow_rng)
    fast_names, fast_n = _take(pool, k, banned=banned, rng=fast_rng, index=index)

    assert fast_n == slow_n == n_pool - len(banned)
    assert fast_names == slow_names
    assert fast_rng.getstate() == slow_rng.getstate(), \
        "the fast path consumed a different amount of randomness; later tiers would diverge"
    assert not (set(fast_names) & banned)


def test_the_whole_draw_is_unchanged_by_the_index(monkeypatch):
    """The property above, through the real call path rather than through `_take` directly.

    `universe_index` defaults to `{}`, so a pools object built without it takes the scan path — which
    makes the two paths comparable on one `draw` without a monkeypatch of the sampler.
    """
    import dataclasses

    from scmd.data.distractors import draw as draw_fn

    fast = _pools(n_modules=40, per_module=30)
    assert fast.universe_index, "build() is supposed to populate the index"
    slow = dataclasses.replace(fast, universe_index={})

    for example_id in range(25):
        a = draw_fn(TARGET, GOLD, n=16, weights=ONLY_RANDOM, pools=slow, hard=HARD,
                    seed=7, epoch=3, example_id=example_id)
        b = draw_fn(TARGET, GOLD, n=16, weights=ONLY_RANDOM, pools=fast, hard=HARD,
                    seed=7, epoch=3, example_id=example_id)
        assert a.names == b.names, example_id
        assert a.tiers == b.tiers
        assert a.eligible == b.eligible


def test_an_index_that_does_not_cover_its_pool_is_refused_rather_than_believed():
    """A partial index would report the names it is missing as ELIGIBLE — and drawable.

    Two consequences, and the second is the serious one: GAP-M2-012's supply figure inflates toward
    `len(pool)`, and a gold dependency becomes reachable, which is the one thing §7.1 says a
    distractor may never be ("the label would contradict the slot"). `draw`'s post-condition catches
    that only when a banned name is actually drawn — 3 in 1,200, so it would pass most examples and
    fail one in twenty-five, which is worse than never catching it.
    """
    from scmd.data.distractors import _take
    from scmd.common.rng import python_random

    pool = tuple(f"P.lemma_{i:04d}" for i in range(500))
    banned = {pool[0], pool[250], pool[499]}
    full = {n: i for i, n in enumerate(pool)}

    _names, n_full = _take(pool, 8, banned=banned, rng=python_random(3), index=full)
    _names, n_scan = _take(pool, 8, banned=banned, rng=python_random(3))
    assert n_full == n_scan == 497

    for partial in ({}, {k: v for k, v in list(full.items())[:100]}):
        names, n = _take(pool, 8, banned=banned, rng=python_random(3), index=partial)
        assert n == 497, "a non-covering index must fall back to the scan, not be trusted"
        assert not (set(names) & banned)
