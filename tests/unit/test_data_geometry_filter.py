"""`geometry_selection` — the rule the v5b release rests on.

v5b is built WIDE so that every narrower corpus is a row selection over it rather than a rebuild.
That is only true because of an asymmetry in `build_examples`: `lt`, `ly` and `k_max` DROP a block,
while `lp` truncates a slot's REST by prefix and drops nothing. These tests pin the asymmetry, the
refusal to widen, and the boundary conditions — a row exactly at a budget is KEPT, because the
build's own test is `>`.
"""
from __future__ import annotations

import pytest

from scmd.data.shard import GEOMETRY_DROPS, GEOMETRY_TRUNCATES, geometry_selection

WIDE = {"lt": 768, "ly": 1536, "lp": 128, "k_max": 128, "name_lp": 8}
NARROW = {"lt": 128, "ly": 384, "lp": 80, "k_max": 64, "name_lp": 8}


def _cols(rows):
    keys = ("target_len", "proof_len", "n_premises", "max_premise_len")
    return {k: [r[i] for r in rows] for i, k in enumerate(keys)}


def test_each_budget_drops_its_own_rows_and_lp_drops_none():
    cols = _cols([(10, 10, 1, 10),        # 0 fits everything
                  (200, 10, 1, 10),       # 1 over lt
                  (10, 900, 1, 10),       # 2 over ly
                  (10, 10, 99, 10),       # 3 over k_max
                  (10, 10, 1, 120)])      # 4 a slot the narrow lp truncates — KEPT
    idx, drops, trunc = geometry_selection(cols, WIDE, NARROW)
    assert idx == [0, 4], "lp truncates; only lt/ly/k_max remove a row"
    assert drops == {"over_lt": 1, "over_ly": 1, "over_kmax": 1}
    assert trunc == 1, "and the truncation is COUNTED, so a narrowing that loses slot text says so"


def test_a_row_exactly_at_a_budget_is_kept_because_the_build_tests_strictly_greater():
    """`build_examples` reads `if len(target) > geom.lt: drop`. Off by one here would silently
    delete every row sitting on the boundary — 128 tokens is the modal length at `lt = 128`."""
    cols = _cols([(128, 384, 64, 72), (129, 384, 64, 72), (128, 385, 64, 72), (128, 384, 65, 72)])
    idx, drops, _ = geometry_selection(cols, WIDE, NARROW)
    assert idx == [0]
    assert drops == {"over_lt": 1, "over_ly": 1, "over_kmax": 1}


def test_a_row_is_charged_to_one_reason_only_so_the_drops_partition():
    """A row over two budgets must not be counted twice, or the reasons stop summing to the loss."""
    cols = _cols([(900, 900, 1, 10), (10, 10, 1, 10)])
    idx, drops, _ = geometry_selection(cols, WIDE, NARROW)
    assert idx == [1]
    assert sum(drops.values()) == 1, drops


@pytest.mark.parametrize("field", GEOMETRY_DROPS + GEOMETRY_TRUNCATES)
def test_widening_any_geometry_field_is_refused(field):
    """The flattering failure: a shard built at `lt = 128` has no record of what `lt` dropped, so
    "select at 384" over it would return the 128 row set wearing a 384 label."""
    wider = dict(NARROW, **{field: NARROW[field] * 2})
    with pytest.raises(ValueError, match="wider than the shard"):
        geometry_selection(_cols([(10, 10, 1, 10)]), NARROW, wider)


def test_selecting_at_the_shards_own_geometry_keeps_everything():
    """The identity case, which is what makes `select(wide, wide)` a usable no-op rather than a
    special case a caller has to know about."""
    cols = _cols([(128, 384, 64, 72), (1, 1, 0, 0)])
    idx, drops, trunc = geometry_selection(cols, NARROW, NARROW)
    assert idx == [0, 1] and sum(drops.values()) == 0 and trunc == 0
