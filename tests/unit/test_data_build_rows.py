"""The S6 measurement rows, and the failure mode WR-27 found: a gate that cannot fail.

`build_measurements` is a pure function of the build's `detail` dict and `config/gates.toml`, so it
can be exercised without a corpus — which is the point. Two of its rows carried a numeric target and
a tolerance glyph and passed FIVE arguments to a row builder whose sixth is the verdict:

    def row(key, measured, target, tol, source, ok=None):
        return {..., "verdict": "pass" if (ok is None or ok) else "fail"}

so `shard.temporal_test_frac` rendered `pass` at 0.030427 against a displayed 0.05 — 39% below the
number it was shown against, with no comparison behind it and no key for it in `gates.toml`. A row
marked `report-only` is honest about being ungated; those two were not marked `report-only`.

The tests below pin both halves of the remedy: the row that CAN be judged on its own denominator is
judged and can fail, and the row that cannot is `report-only` with its basis stated.
"""

from __future__ import annotations

import pytest

from scmd.data.cli import build_measurements

#: The shape `cmd_build` produces, with the S6 corpus's own figures.
DETAIL = {
    "host": "hyperlolipop",
    "n_examples": 160654,
    "corpus_id": "6776fcb5c8fd4521deadbeef",
    "n_sufficiency_violations": 0,
    "novel_premise_violations": [],
    "near_dup": {"frac": 0.00264, "n_near_dup": 22, "n_test": 8332},
    "near_dup_pptype": {"frac": 0.005641, "n_near_dup": 47, "n_test": 8332},
    "build": {"n_blocks": 196929, "n_dropped": 36275, "n_over_kmax": 27,
              "n_unrenderable_premise": 34978, "n_over_ly": 1104, "n_over_lt": 154,
              "n_uncodable": 0, "n_label_error": 12, "n_premise_truncated": 7845,
              "n_deps_total": 474740},
    "splits": {
        "file": {"n_test": 8332},
        "temporal": {"test_frac": 0.030427, "basis": "newest 360 of 7204 files by creation date"},
        "novel_premises": {"test_frac": 0.049998, "basis": "8032 of 34265 eligible theorems"},
    },
}

GATE = {"sufficiency_frac": 1.0, "leakage_count_max": 0, "holdout_file_count": 408,
        "near_dup_frac_max": 0.005, "premise_under_lp_frac_min": 0.90, "lp_resolved": 64,
        "novel_premises_test_frac": 0.05, "novel_premises_test_frac_tol": 0.005}


def rows(detail=None, gate=None) -> dict[str, dict]:
    return {r["key"]: r for r in build_measurements(detail or DETAIL, gate or GATE)}


def test_the_novel_premises_fraction_is_judged_and_can_actually_fail():
    """WR-27's remedy on the split that IS constructed on declarations.

    The bound comes from `[S6.thresholds]`, not from a literal in the emitter, and the verdict is
    computed — so a split that drifted off 5% would turn the row red instead of rendering `pass`.
    """
    assert rows()["shard.novel_premises_test_frac"]["verdict"] == "pass"
    off = {**DETAIL, "splits": {**DETAIL["splits"],
                                "novel_premises": {"test_frac": 0.031, "basis": "b"}}}
    assert rows(off)["shard.novel_premises_test_frac"]["verdict"] == "fail"


def test_the_bound_is_read_from_the_gate_and_not_baked_into_the_emitter():
    """`0.05` was a literal. Moving it means the row moves with it."""
    moved = {**GATE, "novel_premises_test_frac": 0.10}
    assert rows(gate=moved)["shard.novel_premises_test_frac"]["verdict"] == "fail"
    assert rows(gate=moved)["shard.novel_premises_test_frac"]["target"] == 0.10
    assert rows()["shard.novel_premises_test_frac"]["target"] == 0.05


def test_the_temporal_fraction_is_report_only_because_its_denominator_is_files():
    """The split holds out 5% of FILES; this is the fraction of DECLARATIONS that lands in them,
    and it is lower because newer files are smaller. Judging it against 5% would compare a
    criterion against a population it was never about — so the row says so instead."""
    r = rows()["shard.temporal_test_frac"]
    assert r["tol"] == "report-only" and r["target"] == "—"
    assert "5% of FILES" in r["source"]
    assert "newest 360 of 7204 files" in r["source"]


def test_no_row_carries_a_numeric_target_it_is_not_judged_against():
    """The general form of WR-27, so a future row cannot reintroduce it.

    A row is either `report-only` with a `—` target, or it names a target AND was handed a computed
    verdict. There is no third shape, and the third shape is what rendered green for a stage.
    """
    for key, r in rows().items():
        if r["tol"] == "report-only":
            assert r["target"] == "—", key
        else:
            assert r["target"] != "—", key


def test_the_truncation_row_states_its_denominator_and_the_resolved_lp():
    """WR-28. `detail` has no `lp` key, so the committed row read "cut at Lp=."; and the counter is
    per CITATION — `build_examples` memoises the untruncated list and rebinds a local — so 7,845 is
    truncated slot WRITES, which is 1.65% of memberships and not the 7.2% of distinct premises it
    was printed beside."""
    src = rows()["shard.premise_truncated"]["source"]
    assert "Lp=64" in src and "Lp=." not in src
    assert "1.65%" in src and "474740 dep-set memberships" in src
    assert "WRITES" in src


def test_the_sufficiency_row_still_fails_when_it_should():
    """The rows that WERE judged must keep being judged — the fix must not flatten them all."""
    bad = {**DETAIL, "n_sufficiency_violations": 3}
    assert rows(bad)["shard.sufficiency_frac"]["verdict"] == "fail"
    assert rows()["shard.sufficiency_frac"]["verdict"] == "pass"


# ══ WR-48: a breakdown that exists to explain drops must account for all of them ═════════════════
def test_the_drop_breakdown_sums_to_the_total_it_states():
    """S8b added a filter and did not add it to the itemisation, so the row read "Dropped 4,093"
    and then listed 2,998 — the missing 1,095 being the new filter itself, i.e. the largest single
    new reason invisible in the sentence whose whole job is to name reasons.

    Checked by parsing the row's own prose rather than by re-adding the counters here, because the
    defect was never in the arithmetic: every number was correct and one was absent. A test that
    recomputed the sum from `detail` would have passed while the string stayed wrong.
    """
    import re

    detail = {**DETAIL, "build": {**DETAIL["build"], "n_dropped": 36275 + 1095,
                                  "n_self_cite": 958, "n_below_target": 137,
                                  "n_position_impossible_deps": 1107}}
    rows = {r["key"]: r for r in build_measurements(detail, GATE)}
    src = rows["shard.n_examples"]["source"]

    stated = int(re.search(r"Dropped ([\d,]+):", src).group(1).replace(",", ""))
    # every "<n> <reason>" clause after the colon, excluding the parenthetical restatement
    itemised = [int(x.replace(",", ""))
                for x in re.findall(r"(?<![(\w])(\d[\d,]*)\s+(?=[a-zA-Z])",
                                    src.split(":", 1)[1].split("(")[0])]
    assert stated == 37370
    assert sum(itemised) == stated, (
        f"the breakdown itemises {sum(itemised)} of a stated {stated}: {itemised}. A drop reason "
        "missing from the sentence that exists to list drop reasons is invisible exactly where a "
        "reader goes to look for it.")
    assert "position-impossible" in src, "S8b's own filter must appear by name"
