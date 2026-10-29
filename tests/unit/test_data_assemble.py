"""§7 step 5: the per-epoch assembler, and the two properties §7.1 calls mandatory.

    "shuffle `BASE` per example (else the pointer head learns position priors — true dependencies
     must be uniform over slots) and vary K per example, `K ~ U{8, 16, 32, 64}` with padding, so the
     model generalises across `BASE` sizes rather than overfitting one arity."

Both are asserted here on assembled instances rather than on the shuffle call, because the property
is about where gold premises END UP. The third is `__getitem__`'s purity: epoch 37 built alone must
equal epoch 37 built after epochs 0..36, or a resumed run is not the run it resumed.

The relabel is the fourth and it is the one with a silent failure mode. A proof stores `V + j`
indexing the DEPENDENCY LIST; after the shuffle it must index the SLOT. Getting it wrong produces a
model trained to point at the wrong premise with no error anywhere — the arrays are the right shape,
the ids are in range, and only the mathematics is wrong.
"""

from __future__ import annotations

import pytest

from scmd.common.schemas import K_CHOICES
from scmd.data.assemble import (Assembled, CorpusDriftError, SlotHistogram, assemble, choose_k,
                                gold_slot_histogram)
from scmd.data.distractors import DistractorError, PremisePools, TierDraw
from scmd.data.names import NamePool

V = 1000


def pools(n_modules: int = 30, per_module: int = 12) -> PremisePools:
    return PremisePools.build({f"Mathlib.M{m}.lemma_{i}": f"Mathlib.M{m}"
                               for m in range(n_modules) for i in range(per_module)})


POOLS = pools()
TOKENS = {n: [7, 8, 9] for n in POOLS.universe}

#: A synthetic pool: 128 one-token names, so a slot's tokens are `[name] + rest` and every
#: assertion below can name which half it is looking at. The real pool is generated and checked in
#: `test_data_names.py`; here the point is that assembly PREPENDS one, uniformly over slots.
NAMES = NamePool(names=tuple(f"nm{i}" for i in range(128)),
                 tokens=tuple((900 + i,) for i in range(128)), seed=0, name_lp=1)


def example(decl="Mathlib.M0.thm", deps=("Mathlib.M1.lemma_1", "Mathlib.M2.lemma_2")):
    """A shard example whose proof cites dep 0, then a literal, then dep 1."""
    return {"decl": decl, "target": [1, 2, 3], "proof": [5, V + 0, 6, V + 1, 7],
            "premises": [[100 + i] for i in range(len(deps))], "deps": list(deps)}


def build(**kw) -> Assembled:
    kw.setdefault("pools", POOLS)
    kw.setdefault("slot_tokens", TOKENS)
    kw.setdefault("vocab_size", V)
    kw.setdefault("names", NAMES)
    return assemble(example(), **kw)


# ── K ────────────────────────────────────────────────────────────────────────────────────────────

def test_k_is_drawn_from_the_four_choices_and_only_those():
    assert {choose_k(0, 0, i) for i in range(400)} <= set(K_CHOICES)
    assert {choose_k(0, 0, i) for i in range(400)} == set(K_CHOICES)


def test_k_is_uniform_within_three_sigma():
    """§7.1's `K ~ U{8,16,32,64}`. 3σ binomial at p=0.25 over n draws."""
    n = 40000
    counts = {c: 0 for c in K_CHOICES}
    for i in range(n):
        counts[choose_k(3, 0, i)] += 1
    sigma = (0.25 * 0.75 / n) ** 0.5
    for c, got in counts.items():
        assert abs(got / n - 0.25) <= 3 * sigma, (c, got / n, 3 * sigma)


def test_k_has_its_own_stream_and_does_not_move_with_the_curriculum():
    """Two §9 arms that must differ in one thing would otherwise differ in two."""
    a = [choose_k(1, 0, i) for i in range(50)]
    lo = [build(progress=0.0, seed=1, epoch=0, example_id=i).k for i in range(50)]
    hi = [build(progress=1.0, seed=1, epoch=0, example_id=i).k for i in range(50)]
    assert lo == hi
    assert all(x == y for x, y in zip(a, lo) if x >= 2)   # k may be raised to fit gold, never lowered


def test_k_is_raised_rather_than_gold_truncated_when_the_draw_is_too_small():
    """§3's sufficiency guarantee is the one promise the task makes."""
    deps = [f"Mathlib.M5.lemma_{i}" for i in range(10)]
    ex = example(deps=deps)
    a = assemble(ex, pools=POOLS, slot_tokens=TOKENS, vocab_size=V, names=NAMES, k=8)
    assert a.k == 16 and len(a.premises) == 16
    assert len(a.slot_of) == 10


def test_more_gold_than_K_MAX_is_an_error_and_never_a_silent_drop():
    deps = [f"Mathlib.M5.lemma_{i}" for i in range(12)] * 6
    with pytest.raises(DistractorError, match="exceed K_MAX"):
        assemble(example(deps=deps), pools=POOLS, slot_tokens=TOKENS, vocab_size=V, names=NAMES)


# ── the shuffle and the relabel ──────────────────────────────────────────────────────────────────

def test_every_slot_is_filled_and_the_slot_count_is_K():
    for i in range(30):
        a = build(example_id=i)
        assert len(a.premises) == a.k == len(a.names) == len(a.tiers)
        assert all(len(p) > 0 for p in a.premises)


def test_the_proof_points_at_the_slot_the_premise_actually_occupies():
    """THE SILENT FAILURE. A dep-indexed label left unshuffled produces arrays of the right shape
    with ids in range, and only the mathematics is wrong."""
    for i in range(50):
        a = build(example_id=i)
        ptr = [p - V for p in a.proof if p >= V]
        assert ptr == a.slot_of
        for j, slot in enumerate(a.slot_of):
            # dep j's own token sequence must be the one sitting in that slot — after the
            # randomised name the assembler prepends, which is the same shape for every slot.
            assert list(a.premises[slot])[1:] == [100 + j], (i, j, slot)
            assert a.premises[slot][0] == NAMES.tokens[NAMES.names.index(a.slot_names[slot])][0]


def test_non_pointer_tokens_are_left_alone():
    a = build(example_id=0)
    assert [p for p in a.proof if p < V] == [5, 6, 7]
    assert len(a.proof) == 5


def test_gold_slots_are_uniform_over_K_conditional_on_K():
    """§7.1: "true dependencies must be uniform over slots". Conditional on K, because a prior that
    only appears at K=8 would average away against 64 slots — and K=8 is where it bites hardest."""
    exs = [example(decl=f"Mathlib.M0.thm_{i}") for i in range(6000)]
    h = gold_slot_histogram(exs, pools=POOLS, slot_tokens=TOKENS, vocab_size=V, names=NAMES,
                            seed=5)
    for k in K_CHOICES:
        chi2, df = h.chi2(k)
        assert df == k - 1
        # A loose bound here; the exact seeded value is the committed reference in the S8 report.
        assert chi2 < 3 * k, (k, chi2)
        assert h.obs_over_exp_maxdev(k) < 0.6, (k, h.obs_over_exp_maxdev(k))


def test_the_first_slots_are_not_where_the_gold_lives():
    """The failure the shuffle exists to prevent: before it, dep j sits at slot j for every example
    in the corpus, and the pointer head can be right by counting."""
    exs = [example(decl=f"Mathlib.M0.thm_{i}") for i in range(2000)]
    h = gold_slot_histogram(exs, pools=POOLS, slot_tokens=TOKENS, vocab_size=V, names=NAMES, seed=9)
    for k in K_CHOICES:
        hist = h.by_k.get(k) or []
        if not sum(hist):
            continue
        assert hist[0] / sum(hist) < 2.0 / k, (k, hist[:4])


# ── purity ───────────────────────────────────────────────────────────────────────────────────────

def test_epoch_37_built_alone_equals_epoch_37_built_in_sequence():
    """S8's headline gate. A resumed run needs no replay, and a single ablation epoch can be
    rebuilt in isolation for inspection."""
    a = build(seed=4, epoch=37, example_id=11)
    for e in range(37):
        build(seed=4, epoch=e, example_id=11)
    b = build(seed=4, epoch=37, example_id=11)
    assert (a.k, list(a.proof), a.names, a.tiers, a.slot_of) == \
           (b.k, list(b.proof), b.names, b.tiers, b.slot_of)


def test_a_different_epoch_gives_a_different_instance_but_the_same_theorem():
    """§7.2: "the theorem repeats but the instance does not"."""
    a, b = build(seed=4, epoch=0, example_id=3), build(seed=4, epoch=1, example_id=3)
    assert a.decl == b.decl
    assert (a.names, a.slot_of) != (b.names, b.slot_of)


def test_the_order_examples_are_built_in_does_not_reach_the_result():
    """Two dataloader workers must not collide, so nothing may depend on iteration order."""
    fwd = [build(seed=2, epoch=6, example_id=i) for i in range(20)]
    rev = [build(seed=2, epoch=6, example_id=i) for i in reversed(range(20))][::-1]
    assert [x.names for x in fwd] == [x.names for x in rev]


# ── the lookup contract ──────────────────────────────────────────────────────────────────────────

def test_a_distractor_with_no_tokens_is_an_error_and_never_a_dropped_slot():
    """Skipping it would make the realised K differ from the drawn one, and every arity statistic
    downstream would measure this lookup instead of the sampler."""
    with pytest.raises(DistractorError, match="no token sequence"):
        assemble(example(), pools=POOLS, slot_tokens={}, vocab_size=V, names=NAMES, k=8)


def test_more_live_deps_than_the_shard_baked_is_refused_and_never_an_index_error():
    """The live `deps.jsonl` and the shard's baked slots are paired BY INDEX, and nothing else
    checks they agree.

    `deps` reaches `assemble` from the artifact on disk (`ScmdDataset` fills it from
    `deps_by_decl`); `premises` is what the shard baked. `corpus_id` does not fold the deps
    artifact, so a regenerated `deps.jsonl` under a built shard leaves `corpus_id`,
    `shard_manifest_sha` and `config_hash` bit-identical while the labels move. This is the
    measured case: [S15]'s atom repairs are additive, +18 dep entries over 200 declarations.
    Before the guard it surfaced as an `IndexError` from inside the slot loop, which blames the
    lookup rather than the corpus.
    """
    ex = example()
    ex["deps"] = [*ex["deps"], "Mathlib.M3.lemma_3"]          # the artifact gained one
    with pytest.raises(CorpusDriftError, match="3 dependencies and the shard baked 2"):
        assemble(ex, pools=POOLS, slot_tokens=TOKENS, vocab_size=V, names=NAMES, k=8)


def test_fewer_live_deps_than_the_shard_baked_is_refused_with_no_error_of_its_own():
    """The silent direction, and the reason the check is an equality rather than a bound.

    With fewer live deps the slot loop simply never reads the trailing baked arrays: `K` is filled,
    every id is in range, the shapes are right, and the proof's `V + j` labels are re-pointed
    through the SHORTER list — so the model trains on pointers naming the wrong premise with
    nothing raised anywhere. That is the failure mode this module's docstring already names for the
    relabel, arriving through the corpus instead of through the permutation.
    """
    ex = example()
    ex["deps"] = ex["deps"][:1]
    with pytest.raises(CorpusDriftError, match="1 dependencies and the shard baked 2"):
        assemble(ex, pools=POOLS, slot_tokens=TOKENS, vocab_size=V, names=NAMES, k=8)


def test_the_refusal_names_the_rebuild_rather_than_the_symptom():
    """An operator hitting this has a corpus to rebuild, not a lookup to repair — which is why it
    is its own error class and not a `DistractorError`."""
    ex = example()
    ex["deps"] = ex["deps"][:1]
    with pytest.raises(CorpusDriftError) as exc:
        assemble(ex, pools=POOLS, slot_tokens=TOKENS, vocab_size=V, names=NAMES, k=8)
    assert "make shards" in str(exc.value)
    assert not isinstance(exc.value, DistractorError)


def test_slots_are_truncated_to_lp_when_asked():
    """`lp` bounds the WHOLE slot — the randomised name plus the premise's rest.

    Since S8b the shard and the lookup hold the rest alone, so truncating there would leave the
    name unbudgeted and every slot one name longer than `Lp`. The budget is applied after the
    concatenation, which is why the rest is stored at `lp - name_lp` upstream.
    """
    toks = {n: list(range(50)) for n in POOLS.universe}
    a = assemble(example(), pools=POOLS, slot_tokens=toks, vocab_size=V, names=NAMES, k=8, lp=16)
    assert all(len(p) <= 16 for p in a.premises)
    assert all(p[0] in {t[0] for t in NAMES.tokens} for p in a.premises), \
        "every slot must START with its randomised name, gold and distractor alike"


def test_the_histogram_reports_the_k_deviation_and_the_tier_mix():
    exs = [example(decl=f"Mathlib.M0.thm_{i}") for i in range(800)]
    d = gold_slot_histogram(exs, pools=POOLS, slot_tokens=TOKENS, vocab_size=V, names=NAMES,
                            progress=1.0, seed=1).as_dict()
    assert set(d["k_freq"]) == {str(c) for c in K_CHOICES}
    assert d["k_freq_maxdev"] < 0.1
    assert d["tier_mix"]["gold"] > 0
    assert abs(sum(d["tier_mix"].values()) - 1.0) < 1e-6


def test_an_empty_histogram_does_not_divide_by_zero():
    h = SlotHistogram()
    assert h.chi2(8) == (0.0, 0)
    assert h.k_deviation() == 0.0 and h.obs_over_exp_maxdev(8) == 0.0


# ── the randomised names ─────────────────────────────────────────────────────────────────────────

def test_gold_and_distractor_slots_draw_their_names_from_the_same_per_example_list():
    """THE LEAK THIS ORDERING EXISTS TO CLOSE, and it is worse than the one it replaces.

    Randomising names removes the premise↔name association R1 is about. But if gold names came from
    one process and distractor names from another — say gold baked into the shard at build time and
    distractors drawn fresh — then the NAME DISTRIBUTION would separate the answer from the
    decoys, and the pointer head could score without reading a type at all. So the draw is per
    EXAMPLE and indexed by slot POSITION, decided after the shuffle, and every slot's name comes
    from the same list whatever tier it holds.

    Asserted distributionally: over many examples, the pool indices landing on gold slots and on
    distractor slots must both cover the pool rather than partition it.
    """
    gold_names: set[str] = set()
    distractor_names: set[str] = set()
    for i in range(300):
        a = build(example_id=i)
        for slot, (tier, nm) in enumerate(zip(a.tiers, a.slot_names)):
            (gold_names if tier == "gold" else distractor_names).add(nm)
    assert gold_names and distractor_names
    assert gold_names & distractor_names, (
        "no randomised name is ever used for both a gold and a distractor slot — the name "
        "distribution separates the answer from the decoys, which is R1 readmitted with a wider "
        "door than the one randomisation closed")


def test_every_slot_carries_a_randomised_name_and_never_the_real_one():
    for i in range(40):
        a = build(example_id=i)
        assert len(a.slot_names) == a.k == len(a.names)
        assert all(nm for nm in a.slot_names)
        assert not set(a.slot_names) & set(a.names), "a real premise name reached a slot"
        assert len(set(a.slot_names)) == a.k, "two slots of one signature share a name"


def test_the_slot_names_do_not_change_with_the_epoch():
    """`[S8b].names_per_epoch = false`. The premise occupying a slot moves with the shuffle; the
    string labelling that POSITION does not, so C2's repetition argument keeps its meaning."""
    a = build(example_id=9, epoch=0, k=16)
    b = build(example_id=9, epoch=41, k=16)
    assert a.slot_names == b.slot_names
    assert a.names != b.names, "the shuffle must still move the premises around"


# ══ GAP-M2-012: the mixture the corpus ALLOWS, against the one §7.1 asks for ═════════════════════
def _draw_with(want: dict, eligible: dict) -> TierDraw:
    return TierDraw(want=dict(want), eligible=dict(eligible))


def test_the_achievable_allocation_is_the_nominal_one_when_every_pool_is_deep():
    """The control. If supply never binds, "achievable" must BE what was asked for — otherwise the
    gate is measuring its own arithmetic rather than the sampler."""
    d = _draw_with({"random": 10, "sibling": 25, "retrieval_hard": 65},
                   {"random": 900, "sibling": 900, "retrieval_hard": 900})
    assert d.achievable(100) == {"random": 10, "sibling": 25, "retrieval_hard": 65}


def test_a_short_tier_moves_its_deficit_to_the_HARDER_tier_that_still_has_names():
    """Hand-derived, and it must match `_redistribute`'s rule rather than approximate it.

    100 slots asked for as (10, 25, 65). The sibling pool offers only 15, so 10 slots move —
    hardest-first into `retrieval_hard`, which still has 900-65 eligible names spare. Achievable is
    (10, 15, 75). Padding with `random` instead would give (20, 15, 65), which is the failure
    `distractors.py` names by name: the easiest tier absorbing every shortfall.
    """
    d = _draw_with({"random": 10, "sibling": 25, "retrieval_hard": 65},
                   {"random": 900, "sibling": 15, "retrieval_hard": 900})
    assert d.achievable(100) == {"random": 10, "sibling": 15, "retrieval_hard": 75}


def test_the_deficit_stops_at_the_names_that_actually_exist():
    """A deficit larger than the harder tiers' spare eligible names spills to the next tier and
    then stops. The allocation must never invent a name no pool holds."""
    d = _draw_with({"random": 10, "sibling": 25, "retrieval_hard": 65},
                   {"random": 12, "sibling": 0, "retrieval_hard": 70})
    got = d.achievable(100)
    assert got == {"random": 12, "sibling": 0, "retrieval_hard": 70}
    assert sum(got.values()) == 82, "82 of 100 slots is all these pools hold"


def test_the_achievable_mixture_is_summed_per_example_and_not_over_corpus_totals():
    """The bug this gate shipped with, pinned so it cannot come back.

    Two examples. The first has a sibling pool of 5 against a want of 25 and NO hard names spare;
    the second is the mirror. Corpus-wide, `sibling` supply (5+25) and `hard` spare look ample and
    a totals-level redistribution reports the full nominal mixture as achievable. Per example
    neither deficit can move, and the achievable `sibling` share is really 30/200.

    The first cut redistributed over totals and read 0.0392 against a sampler whose `sibling` and
    `random` fractions matched the model to five decimals — the deficit landing on `retrieval_hard`
    as an apparent sampler error when it was the corpus all along.
    """
    h = SlotHistogram()
    a = _draw_with({"random": 10, "sibling": 25, "retrieval_hard": 65},
                   {"random": 900, "sibling": 5, "retrieval_hard": 65})
    b = _draw_with({"random": 10, "sibling": 25, "retrieval_hard": 65},
                   {"random": 900, "sibling": 25, "retrieval_hard": 65})
    for d in (a, b):
        h.observe(Assembled(decl="x", k=8, target=[], proof=[], premises=[], names=[],
                            slot_names=[], tiers=[], slot_of=[], tier_want=dict(d.want),
                            tier_ceiling={t: d.ceiling(t) for t in d.want},
                            tier_achievable=d.achievable(100)))
    assert h.achievable_by_tier["sibling"] == 30, "5 from the thin example, 25 from the deep one"
    assert h.achievable_mix()["sibling"] == 0.15, "30 of 200 slots asked for"
    assert h.achievable_mix()["retrieval_hard"] == 0.65, "no hard names were spare in either"


def test_the_achievable_mixture_is_empty_when_nothing_was_asked_for():
    assert SlotHistogram().achievable_mix() == {}


# ── corpus_v5c: the TARGET is remapped with the proof (ruling 2, 2026-09-26) ─────────────────────

def test_a_target_pointer_follows_its_premise_through_the_shuffle():
    """THE SILENT FAILURE, target side: a dep-indexed target pointer left unmapped names whatever
    slot its dep index happens to be after the shuffle — right shape, ids in range, wrong premise."""
    for i in range(50):
        ex = example()
        ex["target"] = [1, V + 1, 2, V + 0]          # the statement names dep 1, then dep 0
        a = assemble(ex, pools=POOLS, slot_tokens=TOKENS, vocab_size=V, names=NAMES, example_id=i)
        tptr = [t - V for t in a.target if t >= V]
        assert tptr == [a.slot_of[1], a.slot_of[0]], i
        # and the premise sitting in that slot IS the dep the statement named
        assert list(a.premises[tptr[0]])[1:] == [101] and list(a.premises[tptr[1]])[1:] == [100]
        assert [t for t in a.target if t < V] == [1, 2]


def test_a_text_target_is_passed_through_unchanged():
    a = build(example_id=3)
    assert a.target == [1, 2, 3]
