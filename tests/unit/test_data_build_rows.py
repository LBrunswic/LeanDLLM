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
    # EVERY REASON IS NAMED, not just enough of them to sum. WR-122 is what this line is for: the
    # test above passed through corpus_v3 while three screens (`n_sorry_bearing` 597,
    # `n_unbuilt_module` 1,351, `n_cross_source_loser` 89) were absent from the sentence — because
    # this fixture happened to leave them at 0, so a missing clause and a zero clause were
    # indistinguishable. Counting clauses separates them.
    from scmd.data.build import DROP_COUNTERS

    assert len(itemised) == len(DROP_COUNTERS), (
        f"the breakdown lists {len(itemised)} clauses for {len(DROP_COUNTERS)} declared drop "
        f"reasons. A reason at zero must still be NAMED, or 'absent' and 'none' read alike — which "
        f"is how WR-122's three screens stayed invisible through a whole corpus freeze.")
    assert sum(itemised) == stated, (
        f"the breakdown itemises {sum(itemised)} of a stated {stated}: {itemised}. A drop reason "
        "missing from the sentence that exists to list drop reasons is invisible exactly where a "
        "reader goes to look for it.")
    assert "position-impossible" in src, "S8b's own filter must appear by name"


# ── [S21]: the cross-source rows, and the gate that can supply their block's missing geometry ────

#: What a corpus_v3 build adds to `DETAIL`. Two libraries, one clean corpus.
V3 = {
    **DETAIL, "n_examples": 192272,
    "sources": ["mathlib", "batteries"],
    "examples_per_source": {"mathlib": 191076, "batteries": 1196},
    "cross_source": {"count": 0, "frac": 0.0, "n_dup_decls": 0,
                     "n_rows": 192272, "n_names": 192263, "n_sources": 2,
                     "n_name_collision_pairs": 0, "n_statement_pairs": 0,
                     "n_cross_source_extra_rows": 0, "n_intra_source_extra_rows": 9,
                     "n_statements_read": 192263, "statement_half_ran": True,
                     "n_dense_indexed": 0, "dup_resolution": "mathlib_wins",
                     "collisions": [], "near_dups": [], "wall_s": 12.3},
    "emitted_sorry": {"count": 0, "atom_count": 0, "decls": {}},
    # GAP-M2-023's disclosure row rides `detail["build"]`, which `DETAIL` already supplies; this
    # adds only the counter the row reads. `batteries` is deliberately the imperfect one — the
    # minimum is what the row reports, so a fixture where every source is 1.0 would not exercise it.
    "build": {**DETAIL.get("build", {}), "own_name_by_source": {"mathlib": [191076, 191076],
                                                                "batteries": [1180, 1196]},
              "n_unbuilt_module": 0},
}


def test_the_s21_gate_supplies_the_geometry_rows_s21_deliberately_does_not_restate(gates):
    """The `KeyError` a corpus_v3 build died on AFTER writing the whole corpus.

    `build_measurements` hard-indexes `novel_premises_test_frac`, its `_tol` and
    `holdout_file_count`; `[S21]` declares none of the three, because they describe the split
    geometry rather than the corpus and its block restates only what corpus_v3 changed. Mutated
    `_build_gate` back to `return _gate_thresholds(stage)`: `KeyError:
    'novel_premises_test_frac'` — the failure this whole function exists to prevent.
    """
    from scmd.data.cli import _build_gate

    gate = _build_gate("S21")
    rows = {r["key"]: r for r in build_measurements(V3, gate)}
    required = {k for k in gates["S21"]["required_measurements"] if k.startswith("shard.")}
    assert required <= set(rows), sorted(required - set(rows))
    # And [S21]'s OWN rows must have survived the merge rather than being shadowed by a donor.
    assert gate["cross_library_dup_frac_max"] == 0.005
    assert gate["dup_resolution"] == "mathlib_wins"
    assert gate["emitted_sorry_count_max"] == 0


def test_the_two_donor_blocks_agree_on_every_geometry_row(gates):
    """`_build_gate` merges `[S6]`'s copy of the three; `[S8b]` carries its own.

    They agree today (0.05 / 0.005 / 408) and the merge is only sound while they do — so a future
    stage moving one of them in one block goes red HERE, rather than being decided silently by the
    order of a dict literal. Mutated `[S8b].holdout_file_count` to 409 in `gates.toml`: red, and
    `_build_gate("S21")` raises `SystemExit` naming the row.
    """
    from scmd.data.cli import _SPLIT_GEOMETRY_KEYS

    s6 = gates["S6"]["thresholds"]
    s8b = gates["S8b"]["thresholds"]
    for k in _SPLIT_GEOMETRY_KEYS:
        assert k in s6 and k in s8b, f"{k} vanished from a donor block"
        assert s6[k] == s8b[k], f"[S6].{k}={s6[k]!r} against [S8b].{k}={s8b[k]!r}"
    assert (s6["novel_premises_test_frac"], s6["novel_premises_test_frac_tol"],
            s6["holdout_file_count"]) == (0.05, 0.005, 408), \
        "the values the merge was checked against; moving one needs a commit that says why"


def test_the_cross_source_and_sorry_rows_are_judged_and_can_actually_fail(gates):
    """WR-27's failure shape on `[S21]`'s two correctness rows: a target displayed, no comparison.

    Mutated the two verdict expressions to `True`: both assertions below go red. Mutated
    `_cross_source_rows` to emit the count without `int(want)`: the report-only branch is taken and
    the `<=` assertion goes red.
    """
    from scmd.data.cli import _build_gate

    gate = _build_gate("S21")
    clean = {r["key"]: r for r in build_measurements(V3, gate)}
    assert clean["shard.cross_library_dup_frac"]["tol"] == "<="
    assert clean["shard.cross_library_dup_frac"]["verdict"] == "pass"
    # The count did not leave; it stopped being the GATE. Report-only, and still required, so the
    # fraction cannot hide a large absolute number behind a large corpus.
    assert clean["shard.cross_library_dup_count"]["tol"] == "report-only"
    assert clean["shard.emitted_sorry_count"]["verdict"] == "pass"

    # 0.005 of 192,263 declarations is 961, so the fraction is not a gate that cannot fire: 1,000
    # duplicated declarations trip it and 900 do not, which is the property a COUNT of 0 never had,
    # because its name half is zero by construction.
    dirty = {**V3,
             "cross_source": {**V3["cross_source"], "count": 1200, "frac": 0.005202,
                              "n_dup_decls": 1000, "n_name_collision_pairs": 1},
             "emitted_sorry": {"count": 2, "atom_count": 1, "decls": {}}}
    bad = {r["key"]: r for r in build_measurements(dirty, gate)}
    assert bad["shard.cross_library_dup_frac"]["verdict"] == "fail"
    assert bad["shard.emitted_sorry_count"]["verdict"] == "fail"
    under = {**V3, "cross_source": {**V3["cross_source"], "count": 1000, "frac": 0.004681,
                                    "n_dup_decls": 900}}
    ok = {r["key"]: r for r in build_measurements(under, gate)}
    assert ok["shard.cross_library_dup_frac"]["verdict"] == "pass"

    # WR-27's general form, over the rows this change adds: report-only implies a `—` target, and a
    # numeric target implies a computed verdict. There is no third shape.
    for key, r in clean.items():
        if r["tol"] == "report-only":
            assert r["target"] == "—", key
        else:
            assert r["target"] != "—", key


def test_a_build_that_never_measured_the_cross_source_rows_emits_no_row_for_them():
    """Absent, not defaulted — the `[S16]` rule. A green 0 over a quantity nobody counted is the
    one output a correctness gate must never produce, and S6's own `DETAIL` predates all four."""
    keys = set(rows())
    assert not (keys & {"shard.cross_library_dup_count", "shard.source_count",
                        "shard.examples_per_source", "shard.emitted_sorry_count"})


def test_under_s6_the_two_correctness_rows_are_report_only_rather_than_invented(gates):
    """`[S6]` and `[S8b]` pre-register no bound for either quantity, so the emitter states the
    figure and says it is ungated instead of inventing a threshold `gates.toml` owns."""
    from scmd.data.cli import _build_gate

    r = {x["key"]: x for x in build_measurements(V3, _build_gate("S6"))}
    assert r["shard.cross_library_dup_count"]["tol"] == "report-only"
    assert r["shard.emitted_sorry_count"]["tol"] == "report-only"
    assert "only `[S21]` pre-registers" in r["shard.emitted_sorry_count"]["source"]


def test_the_examples_per_source_row_does_not_claim_its_sum_proves_attribution(gates):
    """The self-check `sum == n_examples` holds by construction under the alphabetical collapse the
    review found, so the row must not present it as evidence that a row went to the right library.
    Mutated the prose back to 'self-check': red."""
    from scmd.data.cli import _build_gate

    src = {r["key"]: r for r in
           build_measurements(V3, _build_gate("S21"))}["shard.examples_per_source"]["source"]
    assert "COMPLETENESS check" in src
    assert "cross_library_dup_count" in src, "the row must name what DOES certify the attribution"
