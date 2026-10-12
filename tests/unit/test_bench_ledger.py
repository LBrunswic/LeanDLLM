"""The fleet ledger — the attribution, not the number.

Seven cards keep seven `metrics.sqlite3` files. A campaign spread across six of them has its
results in six places joined by nothing, and "which card produced this" is answerable only by going
to each box — which `HANDOFF.md` §2 records the cost of: 23 commits of drift and three finished
100-epoch arms stranded on a machine nobody had looked at.

What these tests protect is not the value. It is that a row cannot exist without saying which card
made it (GAP-M7-008: one model at one seed reproduces only on the card that drew it), that merging
twice is merging once, and that two rows claiming one identity with different values are a conflict
a person sees rather than a silent overwrite.
"""

from __future__ import annotations

import json

import pytest

from scmd.bench.ledger import (
    LEDGER_SCHEMA,
    LedgerError,
    Row,
    append,
    campaign_rows,
    cards_used,
    cross_card_seeds,
    ledger_path,
    merge,
    read,
    reindex,
)


def _row(**kw) -> Row:
    base = dict(campaign="s37", arm="ctl", seed=0, run_id="r0", metric="heldout_loss",
                value=9.3, ts="2026-09-06T00:00:00.000Z", host_id="node1",
                gpu_uuid="GPU-a", perf_class="ada-24g")
    return Row(**{**base, **kw})


# ══ the row ══════════════════════════════════════════════════════════════════════════════════════
def test_a_row_without_a_host_is_refused():
    """A row that cannot say WHICH CARD produced it cannot be used in a comparison, and a row
    nobody can use is worse than no row."""
    with pytest.raises(LedgerError, match="WHICH CARD"):
        _row(host_id="")


@pytest.mark.parametrize("missing", ["campaign", "arm", "run_id", "metric", "ts"])
def test_every_identity_and_attribution_field_is_required(missing: str):
    with pytest.raises(LedgerError):
        _row(**{missing: ""})


def test_the_row_id_is_the_identity_and_not_the_value():
    """Re-scoring an arm must produce the SAME identity with a different value — that is a conflict
    to surface, not a duplicate to drop. If `value` were in the hash it would silently become a
    second row and both would sit in the ledger looking equally true."""
    a, b = _row(value=9.3), _row(value=9.9)
    assert a.row_id == b.row_id
    assert _row(seed=1).row_id != a.row_id
    assert _row(metric="pass@32").row_id != a.row_id
    # ...and NOT the host: the same arm re-run on another card is the same identity, so the
    # conflict check catches exactly what GAP-M7-008 is about — one model at one seed scored on
    # a second card, which does not reproduce the first.
    assert _row(host_id="ws-rtx5080-top").row_id == a.row_id


def test_a_row_of_an_unknown_schema_is_refused():
    d = _row().as_dict() | {"schema": LEDGER_SCHEMA + 1}
    with pytest.raises(LedgerError, match="schema"):
        Row.from_dict(d)


# ══ append, index, reindex ═══════════════════════════════════════════════════════════════════════
def test_appending_writes_the_record_and_indexes_it(tmp_path):
    assert append(tmp_path, [_row(arm="a"), _row(arm="b")]) == 2
    assert len(list(read(tmp_path))) == 2
    assert ledger_path(tmp_path).is_file()


def test_appending_the_same_row_twice_indexes_it_once(tmp_path):
    append(tmp_path, _row())
    assert append(tmp_path, _row()) == 0


def test_two_rows_with_one_identity_and_different_values_are_a_conflict(tmp_path):
    append(tmp_path, _row(value=9.3))
    with pytest.raises(LedgerError, match="different number"):
        append(tmp_path, _row(value=9.9))


def test_the_record_is_the_truth_and_the_index_is_derived(tmp_path):
    """`metrics.py`'s invariant, copied: the JSONL may lead the index and must never lag it, so a
    crash between the two loses a query and never a result."""
    append(tmp_path, [_row(arm="a"), _row(arm="b")])
    (tmp_path / "bench" / "ledger.sqlite3").unlink()
    assert reindex(tmp_path) == 2


def test_a_corrupt_record_line_names_its_line_number(tmp_path):
    append(tmp_path, _row())
    p = ledger_path(tmp_path)
    p.write_text(p.read_text(encoding="utf-8") + "{not json\n", encoding="utf-8")
    with pytest.raises(LedgerError, match=":2:"):
        list(read(tmp_path))


# ══ merge ════════════════════════════════════════════════════════════════════════════════════════
def test_merging_twice_is_merging_once(tmp_path):
    """Merging is how a worker's rows reach the hub and it WILL be run more than once — after a
    partial transfer, after a retry, after someone re-runs the pull script."""
    worker, hub = tmp_path / "w", tmp_path / "h"
    append(worker, [_row(arm="a", host_id="ws-rtx5080-top"),
                    _row(arm="b", host_id="ws-rtx5080-top")])
    first = merge(hub, worker)
    assert first == {"incoming": 2, "already_present": 0, "added": 2}
    second = merge(hub, worker)
    assert second == {"incoming": 2, "already_present": 2, "added": 0}
    assert len(list(read(hub))) == 2


def test_merging_a_conflicting_row_is_loud(tmp_path):
    worker, hub = tmp_path / "w", tmp_path / "h"
    append(hub, _row(value=9.3))
    append(worker, _row(value=9.9))
    # Different value, same identity — `already_present` is keyed on row_id, so it is NOT filtered
    # out as a duplicate and reaches the index check that refuses it.
    with pytest.raises(LedgerError, match="different number"):
        merge(hub, worker)


# ══ the card spread — disclosed, not refused (maintainer decision 2026-09-23) ════════════════════
# Until 2026-09-23 this section tested R-4: a seed whose arms sat on two cards had every delta at
# that seed declared void. The maintainer narrowed GAP-M7-008 to what it measured — ONE model at
# ONE seed does not reproduce its draws on another card — and ruled that splitting seeds across
# cards is fine and that two models drawn on two cards at one seed may be compared. The one case
# GAP-M7-008 still covers is `test_the_row_id_is_the_identity_and_not_the_value`'s.
def test_one_arm_across_several_cards_at_different_seeds_is_not_even_disclosed(tmp_path):
    """A model's seeds split across cards — the shape the old checker's first version wrongly
    rejected, and the one the maintainer called "perfectly fine". `cards_used` names the cards."""
    rows = [_row(arm="a", seed=0, host_id="node1"),
            _row(arm="a", seed=1, run_id="r1", host_id="ws-rtx5080-top")]
    assert cross_card_seeds(rows) == []
    assert cards_used(rows)["a"] == {"node1", "ws-rtx5080-top"}


def test_one_seed_per_card_has_no_spread_to_disclose(tmp_path):
    rows = [_row(arm=a, seed=s, run_id=f"{a}{s}", host_id=h)
            for s, h in ((0, "node1"), (1, "ws-rtx4090"), (2, "ws-rtx5080-top"))
            for a in ("ctl", "x", "y")]
    assert cross_card_seeds(rows) == []


def test_two_models_on_two_cards_at_one_seed_are_disclosed_and_not_called_void(tmp_path):
    """The shape R-4 refused and the maintainer accepted. The spread is still stated, because the
    delta then carries a host term (`doc/xhost-control.md` measures it), but nothing voids it."""
    rows = [_row(arm="ctl", seed=0, run_id="c0", host_id="node1"),
            _row(arm="x", seed=0, run_id="x0", host_id="ws-rtx5080-top")]
    assert cards_used(rows) == {"ctl": {"node1"}, "x": {"ws-rtx5080-top"}}
    notes = cross_card_seeds(rows)
    assert notes == ["seed 0 has arms on 2 cards: {'node1': ['ctl'], 'ws-rtx5080-top': ['x']}"]
    assert not any("void" in n for n in notes)


def test_show_passes_a_complete_campaign_whose_seeds_cross_cards(tmp_path, capsys):
    """`ledger show` exited 1 on the spread above until 2026-09-23. Only COMPLETENESS fails it."""
    from scmd.bench.ledger import main

    rows = [_row(arm=a, seed=s, run_id=f"{a}{s}",
                 host_id="ws-rtx4090" if (a, s) == ("x", 0) else "node1")
            for s in (0, 1, 2, 3) for a in ("ctl", "x")]
    append(tmp_path, rows)
    assert main(["--data-root", str(tmp_path), "show", "--campaign", "s37"]) == 0
    out = capsys.readouterr().out
    assert "seed 0 has arms on 2 cards" in out and "COMPLETENESS: OK" in out


def test_campaign_rows_filters_by_campaign_and_metric(tmp_path):
    append(tmp_path, [_row(campaign="s37", metric="heldout_loss"),
                      _row(campaign="s37", metric="pointer_mrr", run_id="r1"),
                      _row(campaign="other", metric="heldout_loss", run_id="r2")])
    assert len(campaign_rows(tmp_path, "s37")) == 2
    assert len(campaign_rows(tmp_path, "s37", "pointer_mrr")) == 1


def test_extra_survives_the_round_trip(tmp_path):
    append(tmp_path, _row(extra={"design_sha": "abc", "in_loop": True}))
    got = next(iter(read(tmp_path)))
    assert got.extra == {"design_sha": "abc", "in_loop": True}
    assert json.loads(json.dumps(got.as_dict()))["extra"]["in_loop"] is True


# ══ completeness — "how many arms finished" is the wrong question ════════════════════════════════
# A screen that loses one arm of twelve has lost a twelfth of its information. A screen that loses
# the CONTROL has lost every DELTA at that seed, because every other arm is measured against it.
# Same headline count, opposite outcomes. Measured 2026-09-07: a reboot killed both arms then in
# flight on one box and both were `ctl`, so what was lost was the interpretability of two of five
# seeds — and nothing said so, because the surviving seeds still ranked and looked complete.

from scmd.bench.ledger import completeness  # noqa: E402


def _grid(arms=("ctl", "x", "y"), seeds=(0, 1, 2, 3)) -> list[Row]:
    return [_row(arm=a, seed=s, run_id=f"{a}{s}") for s in seeds for a in arms]


def test_a_full_grid_is_complete():
    assert completeness(_grid()) == []


def test_a_seed_missing_its_control_loses_every_delta_not_one_arm():
    rows = [r for r in _grid() if not (r.arm == "ctl" and r.seed == 2)]
    problems = completeness(rows)
    assert any("seed 2 has no 'ctl' arm" in p for p in problems)
    assert any("NONE of its 2 other arms has a delta" in p for p in problems)


def test_an_arm_below_the_seed_floor_is_reported_against_R3():
    """R-3: a between-seed mean with a t-interval on n-1 df and a sign that must agree across
    seeds. An arm at three seeds cannot be held to that. The default floor is 4 and not 2 because
    S30's four-seed follow-up measured across-seed sd 0.023204 against a within-seed half-width of
    0.006349 — two seeds with both CIs excluding zero was never evidence of anything."""
    rows = [r for r in _grid() if not (r.arm == "x" and r.seed == 3)]
    problems = completeness(rows)
    assert any("arm 'x' has 3 seed(s), below the 4" in p for p in problems)


def test_a_ragged_seed_set_is_reported_even_above_the_floor():
    """Not fatal, but the arm's mean is then over a different seed set from its neighbours', and a
    rank order across ragged seed sets compares different populations."""
    rows = [r for r in _grid(seeds=(0, 1, 2, 3, 4)) if not (r.arm == "y" and r.seed == 4)]
    problems = completeness(rows)
    assert any("arm 'y' is missing at seed(s) [4]" in p for p in problems)
    assert not any("below the 4" in p for p in problems)


def test_the_control_name_is_a_parameter_because_not_every_campaign_calls_it_ctl():
    rows = _grid(arms=("baseline", "x"))
    assert completeness(rows, control="baseline") == []
    assert any("no 'ctl' arm" in p for p in completeness(rows))


def test_an_empty_campaign_is_a_problem_and_not_a_pass():
    """A ranking over nothing must not read as OK — that is how a campaign whose rows never reached
    the hub gets certified."""
    assert completeness([]) == ["no rows"]
