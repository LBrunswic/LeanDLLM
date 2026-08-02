"""The randomised slot-name generator: legality, morphology, and the ordering that produces it.

Three of these guard rules Lean enforces loudly, one guards the rule Lean does not enforce at all
(a binder silently shadows a global — `T-a-binder-shadows-the-global-lemma`), and one guards the
ordering defect that a first implementation shipped and a re-measurement caught.

`[S8b]` is the authority for the bands. The pool built here uses a SYNTHETIC name table so the tier
stays `unit`; the real 488,820-name run is the `measure`-tier check in `test_data_names_measure.py`,
and it is the one whose figures reach the report.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.data.names import (KEYWORDS, SUFFIXES, UNIVERSE_NAMES, VOCAB, NamePool, SlotNameError,
                             compose, draw_shape, is_legal)
from scmd.tok.pure import PureTokenizer

REPO = Path(__file__).resolve().parent.parent.parent


@pytest.fixture(scope="module")
def tok():
    return PureTokenizer.from_artifact("ms16k")


@pytest.fixture(scope="module")
def gate() -> dict:
    import tomllib
    with (REPO / "config" / "gates.toml").open("rb") as fh:
        return tomllib.load(fh)["S8b"]["thresholds"]


#: Stands in for the real table's short-ambient half. Every one of these is a root-level public name
#: a conventional generator emits often, and every one would be legal-and-silent as a binder.
FAKE_UNIVERSE = frozenset({
    "id", "rfl", "trivial", "absurd", "congr", "funext", "map", "symm", "trans", "comp", "cast",
    "le", "lt", "add", "mul", "sub", "div", "inv", "neg", "sq", "exp", "log", "min", "max", "abs",
    *("_".join((a, b)) for a in VOCAB[:24] for b in VOCAB[:24]),
})


@pytest.fixture(scope="module")
def pool(tok) -> NamePool:
    return NamePool.build(tok, size=4096, seed=0, taken=FAKE_UNIVERSE)


# ── legality: the two rules Lean enforces ────────────────────────────────────────────────────────

def test_no_generated_name_is_dotted(pool):
    """`invalid binder name `Foo.bar`, it must be atomic` — the elaborator, not the parser.

    85% of cited mathlib names ARE dotted, so this is a property of the population the generator
    must deliberately not imitate: it emits a last component, never a qualified name.
    """
    assert not [n for n in pool.names if "." in n]


def test_no_generated_name_is_a_lean_keyword(pool):
    """A keyword in binder position is a PARSE error, and S7's lesson is that a parse error poisons
    the whole declaration rather than one slot. `exists`, `forall`, `def` and `set` are among the
    most-cited FRAGMENTS in mathlib, so the filter has to run on the assembled name."""
    assert not [n for n in pool.names if n in KEYWORDS]


def test_a_keyword_is_rejected_as_a_name_but_kept_as_a_fragment():
    """Both halves, because dropping the fragments would bias the vocabulary away from mathlib's."""
    assert "exists" in VOCAB and "forall" in VOCAB and "def" in VOCAB
    assert not is_legal("exists") and not is_legal("def")
    assert is_legal("exists_of_mem") and is_legal("def_eq")


def test_no_generated_name_shadows_a_universe_variable(pool):
    """`autoImplicit false` makes an undeclared universe an error, but a BINDER named `u` beside a
    declared `universe u` is a shadow Lean will not report — the same silence as a constant."""
    assert not [n for n in pool.names if n in UNIVERSE_NAMES]
    assert not is_legal("u_1") and not is_legal("u")


def test_the_alphabet_stays_inside_the_tokenizers_own(pool, tok):
    """§4's initial alphabet is the 456 codepoints occurring >=20x. A character outside it encodes
    through merges of things that are, or to `<unk>` — and `<unk>` in a slot is a slot the model
    reads as noise. Asserted against the ARTIFACT, so retraining the tokenizer moves this test."""
    alphabet = {t for t in tok.vocab if len(t) == 1}
    outside = {c for n in pool.names for c in n if c not in alphabet}
    assert not outside, f"characters outside the artifact's alphabet: {sorted(outside)}"
    assert all(tok.encode(n) and 7 not in tok.encode(n) for n in pool.names[:256]), "no <unk>"


# ── the rule Lean does not enforce ───────────────────────────────────────────────────────────────

def test_the_pool_collides_with_nothing_in_the_name_table(pool):
    """`[S8b].name_collision_max = 0`. Zero, not few: a randomised name that matches a real constant
    re-opens the leak the randomisation exists to close — the model could resolve the slot by NAME
    against memorised mathlib instead of by TYPE, which is R1 readmitted through one string."""
    assert pool.collisions(FAKE_UNIVERSE) == []


def test_the_ban_list_is_actually_consulted(tok):
    """Anti-vacuity: a pool built against an empty table must produce names the real one excludes,
    or `test_the_pool_collides_with_nothing` is comparing a set to a disjoint one for free."""
    free = NamePool.build(tok, size=2048, seed=1, taken=())
    assert set(free.names) & FAKE_UNIVERSE, (
        "2,048 names drawn from mathlib's own head vocabulary hit none of the table — the "
        "generator is not producing mathlib-shaped names at all")


# ── morphology, and the ordering defect that produced it ─────────────────────────────────────────

def test_the_realised_morphology_is_inside_the_pre_registered_bands(pool, gate):
    m = pool.morphology()
    assert abs(m["suffixed_frac"] - gate["names_suffixed_frac"]) <= gate["names_suffixed_frac_tol"]
    assert abs(m["underscores_mean"] - gate["names_underscores_mean"]) <= \
        gate["names_underscores_mean_tol"]


def test_drawing_the_shape_first_is_what_makes_the_morphology_match():
    """THE DEFECT, as a regression. Generate-then-filter is a distribution, not a filter.

    A one-word name from `VOCAB` is a head fragment of mathlib's own vocabulary, so it almost
    certainly IS a mathlib constant and is almost always rejected; a five-word name almost never is.
    Filtering afterwards therefore skews the pool long and, for the same reason, over-suffixed —
    measured over the real 488,820-name universe at 0.0938 suffixed and 2.281 underscores against
    targets of 0.0735 and 1.888, both outside `[S8b]`'s bands.

    Asserted as the mechanism rather than the number: acceptance must depend on the shape.
    """
    from scmd.common.rng import python_random

    rng = python_random(7)
    kept_by_k = {1: 0, 5: 0}
    for k in (1, 5):
        for _ in range(400):
            kept_by_k[k] += compose(rng, k) not in FAKE_UNIVERSE
    assert kept_by_k[1] < kept_by_k[5], (
        "short and long names survive the ban list at the same rate in this fixture, so the "
        "regression it guards cannot be observed here — widen FAKE_UNIVERSE's two-word half")


def test_the_widening_fallback_is_counted_rather_than_absorbed(pool):
    """A shape that cannot be filled is widened by one word, and that has to be visible.

    It is not rare: there are only 245 single words and most are real mathlib constants, so the
    18.28% one-word share of the cited population is not reachable by ANY collision-free generator.
    That is a fact about the constraint, not a defect — but a silent version of it would let the
    pool drift long again for a new reason, and the bands would be the only thing that noticed.
    """
    assert isinstance(pool.widened, int) and pool.widened >= 0
    # And it must be REACHABLE, or the counter is decoration: a pool asked for more names than the
    # short shapes can supply has to widen, and say so.
    crowded = NamePool.build(pool_tok := PureTokenizer.from_artifact("ms16k"), size=2048, seed=2,
                             taken=FAKE_UNIVERSE)
    del pool_tok
    assert crowded.widened > 0, (
        "no draw was widened while filling 2,048 names from a 245-word vocabulary whose one- and "
        "two-word shapes are mostly taken. Either the fallback is unreachable or the shapes are "
        "not being drawn — both make the morphology bands the only surviving check.")


def test_the_suffix_mix_is_a_probability_vector():
    assert abs(sum(p for _, p in SUFFIXES) - 1.0) < 1e-9


def test_a_shape_that_cannot_be_satisfied_raises_rather_than_silently_shrinking(tok):
    """`build` returns `size` names or raises. A short pool would make `names_for` fail later, at a
    K it happened not to fit, on some example nobody was looking at."""
    with pytest.raises(SlotNameError):
        NamePool.build(tok, size=64, seed=0, taken=(), max_name_tokens=0)


# ── assignment ───────────────────────────────────────────────────────────────────────────────────

def test_one_example_never_gets_the_same_name_twice(pool):
    for ex in range(200):
        idx = pool.names_for(ex, 64)
        assert len(set(idx)) == 64, ex


def test_the_assignment_is_pure_in_corpus_seed_and_example_and_has_no_epoch_term(pool):
    """`[S8b].names_per_epoch = false`. C2's repetition argument needs the theorem to repeat while
    the instance varies; a per-epoch redraw would make every example string-unique across the run
    and turn a measured claim into an untested one."""
    a = pool.names_for(11, 16)
    assert a == pool.names_for(11, 16)
    assert a != pool.names_for(12, 16)
    assert a != pool.names_for(11, 16, corpus_seed=1)
    # There is no epoch parameter to pass. That is the assertion.
    import inspect
    assert "epoch" not in inspect.signature(pool.names_for).parameters


def test_asking_for_more_names_than_the_pool_has_is_an_error(pool):
    with pytest.raises(SlotNameError):
        pool.names_for(0, len(pool) + 1)


# ── the token identity the whole design rests on ─────────────────────────────────────────────────

@pytest.mark.parametrize("name,rest", [
    ("foo_bar", " : ∀ (n m : ℕ), n + m = m + n"),
    ("h'", " : a ≤ b"),
    ("le_of_lt_aux", " (h : a < b) : a ≤ b"),
    ("x₂", " {α : Type u} [Monoid α] : ∀ a : α, a * 1 = a"),
])
def test_the_name_and_the_rest_tokenise_as_the_whole(tok, name, rest):
    """`encode(name) + encode_codec(codec(rest) minus its LEAD)` == `encode(name + rest)`.

    This is what lets a slot's tokens be a pool lookup plus a per-premise lookup, keeping §7's
    "tokenise once, not per epoch" true while the NAME varies per example. It holds because the
    Metaspace pre-tokenizer opens a new pre-token at every space and a name contains none — so no
    BPE merge can cross the boundary. The LEAD is the codec's fragment-leading space (S4: worth
    2.74% of the corpus's tokens), and it belongs to the name, not to the rest.
    """
    from scmd.tok.codec import LEAD

    tail = tok.codec.encode(rest)
    assert tail.startswith(LEAD)
    assert list(tok.encode(name)) + list(tok.encode_codec(tail[len(LEAD):])) == \
        list(tok.encode(name + rest))


def test_the_pool_is_reproducible_from_a_seed(tok):
    a = NamePool.build(tok, size=512, seed=3, taken=FAKE_UNIVERSE)
    b = NamePool.build(tok, size=512, seed=3, taken=FAKE_UNIVERSE)
    assert a.names == b.names and a.tokens == b.tokens
    assert NamePool.build(tok, size=512, seed=4, taken=FAKE_UNIVERSE).names != a.names


def test_the_pools_tokens_agree_with_the_tokenizer(pool, tok):
    """`tokens` is a cache, and a cache that disagrees with its source is worse than none."""
    for n, t in list(zip(pool.names, pool.tokens))[:512]:
        assert list(t) == list(tok.encode(n)), n
    assert pool.name_lp == max(len(t) for t in pool.tokens)


def test_the_committed_vocabulary_is_what_the_measurement_says_it_is():
    """245 head fragments, `[m]` 2026-08-02. A silent edit changes the generated distribution."""
    assert len(VOCAB) == 245 == len(set(VOCAB))
    assert VOCAB[:3] == ("of", "eq", "iff"), "descending citation frequency, head first"
    assert json.dumps(list(VOCAB))  # JSON-clean, so a report can carry it verbatim


# ── the seam into the slot rendering ─────────────────────────────────────────────────────────────

def test_premise_rest_is_render_premise_cut_at_the_name(tok):
    """One definition of how a slot is written, cut — not a second one that can disagree."""
    from scmd.data.premise import SOURCE, premise_rest, render_premise

    src = "theorem Nat.add_comm (n m : Nat) : n + m = m + n := by simp"
    whole = render_premise("Nat.add_comm", "", style=SOURCE, stmt_source=src)
    rest = premise_rest("Nat.add_comm", "", style=SOURCE, stmt_source=src)
    assert whole == "Nat.add_comm" + rest
    assert rest.startswith(" ")


def test_a_pool_name_plus_a_cached_rest_is_the_slot_the_tokenizer_would_have_made(tok, pool):
    """The composition S8b's assembler performs, end to end, over real pool names.

    If this drifts, every slot in the corpus is tokenised differently from the way any measurement
    of `Lp` assumed — and nothing else would notice, because both halves stay individually valid.
    """
    from scmd.data.premise import SOURCE, premise_rest
    from scmd.tok.align import encode_continuation

    src = "theorem Foo.bar {α : Type*} [Monoid α] (a : α) : a * 1 = a := rfl"
    rest = premise_rest("Foo.bar", "", style=SOURCE, stmt_source=src)
    cached = encode_continuation(tok, rest)
    for j in pool.names_for(5, 16):
        assert list(pool.tokens[j]) + cached == list(tok.encode(pool.names[j] + rest)), \
            pool.names[j]
