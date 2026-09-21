"""BM25 hard negatives that are not premises of THIS shard.

A hard negative is a SLOT, and a slot must be renderable. `sample_distractors` returns names from
`hard_by_decl` unfiltered, and `assemble` then raises `DistractorError` on the first one with no
token sequence — so an unrenderable entry does not degrade a run, it kills it.

MEASURED on node1 over the whole 12,340,928-entry cache: corpus_v2 drops **0** (this is inert for
every run made so far) and corpus_v3 drops **2,911, 0.0236%**, across 2,268 decls (1.18%). Left in
place that killed a corpus_v3 run at about one micro-batch in 30 — on the TRAINING side as well as
the held-out side, so it was never an eval defect.

THE CAUSE IS THE AMBIENT BOUNDARY AND IT IS NOT A DEFECT IN THE CACHE. corpus_v3 widened the
boundary, and a widening moves names BOTH ways: v3's premise universe is larger (158,326 against
100,853) and yet 2,911 corpus_v2 entries are no longer premises in it, because a premise that
becomes ambient is free, never occupies a `BASE` slot, and therefore has no rendering.
"""

from __future__ import annotations

import pytest

from scmd.train.run import HARD_UNDRAWABLE_MAX, RunError, drop_undrawable_hard


def test_an_undrawable_hard_negative_is_dropped_and_counted():
    """A realistic shape: one bad entry among many, i.e. under the bound. The first draft of this
    test used four entries with one bad and was REFUSED at 25% — which is the bound doing its job
    on a toy, and a reminder that the drop path only exists for rates like corpus_v3's 0.0236%."""
    hard = {"a": ["x", "gone", "y"], "b": ["y"] * 200}
    out, stats = drop_undrawable_hard(hard, {"x", "y"}, shard="s")
    assert out["a"] == ["x", "y"]
    assert out["b"] == ["y"] * 200
    assert stats["total"] == 203
    assert stats["dropped"] == 1
    assert stats["decls_affected"] == 1
    assert stats["fraction"] < HARD_UNDRAWABLE_MAX


def test_a_cache_with_nothing_undrawable_is_returned_unchanged():
    """The inertness claim, as a test: corpus_v2 measures 0 dropped, so no run made before this
    existed is altered by it."""
    hard = {"a": ["x", "y"], "b": ["y"]}
    out, stats = drop_undrawable_hard(hard, {"x", "y", "z"}, shard="corpus_v2")
    assert out == hard
    assert stats["dropped"] == 0 and stats["decls_affected"] == 0
    assert stats["fraction"] == 0.0


def test_a_wholesale_mismatch_is_refused_rather_than_thinned():
    """Past the bound the reading flips. A few tenths of a percent is boundary drift; 1-in-100 is
    the wrong artifact, and silently thinning `retrieval_hard` by that much is the sort of
    undeclared mixture change GAP-M5-013 is about."""
    hard = {f"d{i}": ["gone"] for i in range(100)}
    with pytest.raises(RunError, match="premise universe"):
        drop_undrawable_hard(hard, {"kept"}, shard="corpus_vX")


def test_the_bound_is_stated_and_has_headroom_over_what_was_measured():
    """The RULE is pre-registered, not the value fitted to the observation: 0.0236% measured on
    corpus_v3 against a 1% bound is 42x headroom, and corpus_v2's 0% is the other end."""
    assert HARD_UNDRAWABLE_MAX == 0.01
    assert 0.000236 < HARD_UNDRAWABLE_MAX / 40


def test_the_boundary_case_at_exactly_the_bound_is_allowed():
    """`>` and not `>=`: a cache landing exactly on the bound is drift at the limit, not a
    different corpus, and refusing it would make the bound mean something it does not say."""
    hard = {f"d{i}": ["gone" if i == 0 else "kept"] for i in range(100)}
    out, stats = drop_undrawable_hard(hard, {"kept"}, shard="s")
    assert stats["fraction"] == pytest.approx(0.01)
    assert len(out) == 100


def test_an_empty_cache_is_not_a_division_by_zero():
    """`load_hard_negatives` tolerates absence — only corpus_v2's cache exists — so this path is
    reached by every corpus that has none."""
    out, stats = drop_undrawable_hard({}, {"x"}, shard="s")
    assert out == {} and stats["total"] == 0 and stats["fraction"] == 0.0
