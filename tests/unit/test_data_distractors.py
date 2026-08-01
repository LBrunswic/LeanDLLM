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
from scmd.data.distractors import (NEAR_MISS, RANDOM, RETRIEVAL_HARD, SIBLING, DistractorError,
                                   PremisePools, curriculum_weights, draw, epoch_progress,
                                   sample_distractors, tier_counts)


def _pools(n_modules: int = 8, per_module: int = 12, bank: dict | None = None) -> PremisePools:
    module_of = {}
    for m in range(n_modules):
        for i in range(per_module):
            module_of[f"Mathlib.M{m}.lemma_{i}"] = f"Mathlib.M{m}"
    return PremisePools.build(module_of, bank=bank or {})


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


def test_the_hard_tiers_rise_and_the_easy_one_falls_monotonically():
    """§7.1 anneals (0.70, 0.25, 0.05, 0.00) to (0.10, 0.25, 0.35, 0.30) — the shape, not just the
    ends: a sign error in one component would still pass the sum check."""
    xs = [curriculum_weights(i / 100.0) for i in range(101)]
    idx = {t: i for i, t in enumerate(DISTRACTOR_TIERS)}
    assert all(a[idx["random"]] >= b[idx["random"]] - 1e-12 for a, b in zip(xs, xs[1:]))
    for t in ("retrieval_hard", "near_miss"):
        assert all(a[idx[t]] <= b[idx[t]] + 1e-12 for a, b in zip(xs, xs[1:])), t
    assert all(abs(x[idx["sibling"]] - 0.25) < 1e-9 for x in xs)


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
    """Largest-remainder, so `n` slots are always exactly filled — a rounding shortfall would show
    up as a silently smaller BASE."""
    import random
    rng = random.Random(0)
    for i in range(0, 101):
        w = curriculum_weights(i / 100.0)
        for n in (0, 1, 3, 7, 8, 16, 31, 32, 62, 64):
            c = tier_counts(n, w, rng)
            assert sum(c.values()) == n, (i, n, c)
            assert set(c) == set(DISTRACTOR_TIERS)
            assert all(v >= 0 for v in c.values())


def test_tier_counts_are_deterministic_and_do_not_consume_the_rng():
    """Two hosts building the same epoch must get the same counts, and the split must not shift the
    stream the tiers then draw from."""
    import random
    a, b = random.Random(7), random.Random(7)
    w = curriculum_weights(0.5)
    assert tier_counts(60, w, a) == tier_counts(60, w, b)
    assert a.random() == b.random()


# ── the draw ─────────────────────────────────────────────────────────────────────────────────────

def test_no_drawn_distractor_is_a_gold_dependency_or_the_target():
    """`gold_in_hard_negatives_max = 0` generalised to all four tiers. A distractor that is the
    answer is not a hard example — it is a corrupt label."""
    for p in (0.0, 0.25, 0.5, 0.75, 1.0):
        for ex in range(40):
            d = draw(TARGET, GOLD, n=20, weights=curriculum_weights(p), pools=POOLS, hard=HARD,
                     example_id=ex)
            assert not set(d.names) & {TARGET, *GOLD}, (p, ex, d.names)


def test_two_gold_premises_whose_mutants_share_a_name_do_not_fill_two_slots():
    """`mutant_name`'s free-name check is per PREMISE, so nothing upstream stops two gold premises
    from carrying a mutant with the same name — `Set.mem_image` and `Set.mem_image_of_mem` both
    rename toward `Set.mem_image'`. Found on the real corpus by the duplicate-slot check, after the
    work was done: `banned` was updated after a batch rather than per name, so a batch could collide
    with itself."""
    bank = {GOLD[0]: [{"name": "clash", "op": "relation", "slot_text": "clash : A"}],
            GOLD[1]: [{"name": "clash", "op": "converse", "slot_text": "clash : B"}]}
    d = draw(TARGET, GOLD, n=6, weights=(0.0, 0.0, 0.0, 1.0), pools=_pools(bank=bank), hard=HARD)
    assert d.names.count("clash") == 1
    assert len(d) == 6 and len(set(d.names)) == 6


def test_the_requested_count_is_not_shadowed_by_a_tier_tally():
    """`n = add(...)` inside `draw` rebound the function's own slot count, so the redistribution
    computed `missing` from the near-miss tally and filled nothing. An empty bank at weight 1.0 is
    the case that shows it."""
    d = draw(TARGET, GOLD, n=12, weights=(0.0, 0.0, 0.0, 1.0), pools=POOLS, hard=HARD)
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
    d = draw(TARGET, GOLD, n=40, weights=(0.0, 1.0, 0.0, 0.0), pools=POOLS, hard=HARD)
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
    d = draw(TARGET, GOLD, n=8, weights=(0.0, 0.0, 1.0, 0.0), pools=POOLS, hard=HARD)
    picked = [n for n, t in zip(d.names, d.tiers) if t == RETRIEVAL_HARD]
    assert picked and set(picked) <= set(HARD)


def test_a_near_miss_is_a_mutation_of_this_targets_own_dependency_and_carries_its_text():
    """The tier's definition. A near-miss name does not exist in the environment, so the slot has
    to carry TEXT — a name alone would render nothing."""
    bank = {GOLD[0]: [{"name": "Mathlib.M1.lemma_1'", "op": "relation",
                       "slot_text": "Mathlib.M1.lemma_1' : a < b"}]}
    d = draw(TARGET, GOLD, n=4, weights=(0.0, 0.0, 0.0, 1.0), pools=_pools(bank=bank), hard=HARD)
    nm = [n for n, t in zip(d.names, d.tiers) if t == NEAR_MISS]
    assert nm == ["Mathlib.M1.lemma_1'"]
    assert d.texts[nm[0]] == "Mathlib.M1.lemma_1' : a < b"


def test_a_short_near_miss_tier_is_redistributed_to_the_HARDER_tiers_not_padded_with_random():
    """25.8% of mathlib theorems have no dependency [m], so the hardest tier is the one that runs
    out — and it runs out precisely on the targets that are easiest to distract from. Padding with
    `random` would make the easiest tier absorb every shortfall."""
    d = draw(TARGET, GOLD, n=20, weights=(0.0, 0.0, 0.0, 1.0), pools=POOLS, hard=HARD)
    assert len(d) == 20
    assert d.shortfall[NEAR_MISS] == 20
    counts = d.tier_counts()
    assert counts[NEAR_MISS] == 0
    assert counts[RETRIEVAL_HARD] == len(HARD)      # every hard negative available, taken first
    assert counts[RANDOM] < counts[RETRIEVAL_HARD] + counts[SIBLING]


def test_the_shortfall_is_recorded_rather_than_absorbed():
    """S8 compares the realised mixture against a nominal, and the nominal has to account for what
    the corpus could actually supply."""
    d = draw(TARGET, GOLD, n=20, weights=(0.0, 0.0, 1.0, 0.0), pools=POOLS, hard=HARD[:3])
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
