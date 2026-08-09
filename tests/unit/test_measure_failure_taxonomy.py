"""Stage 0's taxonomy: the classifier's rules, and the committed fixture's own arithmetic.

WHAT THIS FILE GUARDS, AND WHY IT IS TWO DIFFERENT THINGS
────────────────────────────────────────────────────────
The classifier is code and the fixture is a measurement, and they fail in different ways.

The CLASSIFIER's failure mode is the one `dc6247d` already caught once in this project: a reading of
the error list that drives a conclusion, where changing the reading changes the conclusion. That
commit retracted a published claim because a "broad parse-ish" pattern was matching `unknown tactic`
and `` `obtain` requires… ``, which are not parse errors. So every bucket predicate here is tested
against hand-written inputs where the right answer is not in doubt.

The FIXTURE's failure mode is a number quoted from prose that no longer re-derives. So the
statistics are recomputed from the stored counts rather than restated — the
`r4_pilot_arm_comparison.json` pattern, which is why that fixture stores counts and no derived
figures at all.

THE ONE BUG THIS FILE EXISTS BECAUSE OF
───────────────────────────────────────
The first run reported `STOP RULE 3 [strict_first]: P8 276/260 = 1.0615 -> TAXONOMY FAILED`. A
fraction above 1 is impossible if the rule means what it says, and it did not: the numerator was
`|P8|` over ALL 800 candidates while the denominator was the parse-failure subset. Restricted to a
common population the same rule reads 0.10-0.22 and does NOT fire. A stop rule that fires on a
population mismatch would have cancelled three of six mitigation families on an arithmetic error.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
FIX = json.loads(
    (REPO / "tests" / "fixtures" / "scmd_failure_taxonomy.json").read_text(encoding="utf-8"))
PREREG = json.loads(
    (REPO / "tests" / "fixtures" / "sampler_screen_prereg.json").read_text(encoding="utf-8"))


def _tax():
    spec = importlib.util.spec_from_file_location(
        "_failure_taxonomy_under_test", REPO / "tools" / "measure" / "failure_taxonomy.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


# ── the classifier ───────────────────────────────────────────────────────────────────────────────
def test_the_delimiter_scan_ignores_brackets_inside_strings_and_comments():
    """`_strip_lean` is what stops P3 from being a count of how many comments a proof has."""
    t = _tax()
    assert not t.unbalanced("by simp [Nat.add]")
    assert not t.unbalanced("-- (unclosed inside a line comment")
    assert not t.unbalanced('/- (unclosed inside a block -/ by simp')
    assert t.unbalanced("by simp (")
    assert t.unbalanced("foo) bar"), "a closer with no opener is unbalanced too"
    assert t.unbalanced('by simp "unterminated')
    assert t.unbalanced("/- never closed")


def test_the_anonymous_constructor_brackets_count_because_a_decoder_can_open_and_not_close_them():
    """`⟨⟩` is ordinary mathlib notation and is exactly the shape P3 exists to find."""
    t = _tax()
    assert not t.unbalanced("⟨ha, hb⟩")
    assert t.unbalanced("Pi⟩fun _ => α ·⟩"), "two closers, no opener — a real dump row"
    assert t.unbalanced("⟨ha, hb")


def test_repetition_needs_both_length_and_a_repeated_ngram_rather_than_either_alone():
    """A long proof may simply be long, and `simp [a]; simp [b]` legitimately repeats.

    R8 is the conjunction: a decoder that has lost the end of the sequence and keeps going.
    """
    t = _tax()
    assert not t.repetitive("by simp", "by simp")
    assert t.repetitive("a b c d " * 4, "x"), "an n-gram repeated four times"
    assert t.repetitive("x" * 100, "y"), "far longer than gold"
    assert not t.repetitive("by exact foo bar baz qux", "by exact foo bar baz qux")


def test_the_decision_list_is_ordered_and_the_order_matches_the_pre_registration():
    """Re-ordering mutually exclusive buckets re-allocates mass between them.

    A taxonomy whose order can move after the counts exist is one that can be tuned to support
    whichever family someone wants to build, which is why the order is pre-registered rather than
    chosen in the implementation.
    """
    t = _tax()
    assert [b for b, _ in t.BUCKETS] == [b["id"] for b in PREREG["buckets"]]
    assert dict(t.BUCKETS) == {b["id"]: b["name"] for b in PREREG["buckets"]}
    # and the P5 parameters are the pre-registered ones, not tuned constants
    p = PREREG["bucket_params"]
    assert p["P5_length_ratio_over_gold"] == t.P5_LEN_RATIO
    assert p["P5_ngram_n_min"] == t.P5_NGRAM_N
    assert p["P5_ngram_repeats_min"] == t.P5_NGRAM_REPEATS


def test_a_render_error_wins_over_everything_else_because_there_is_no_proof_to_classify():
    """P0 is first for a reason: a candidate `render_proof` refused has no source to read."""
    t = _tax()
    assert t.classify({"render_error": "PointerError", "source": "by simp (",
                       "live_after_first_pad": True}) == "P0"
    assert t.classify({"render_error": "", "source": "by simp (",
                       "live_after_first_pad": True}) == "P1"


# ── the fixture ──────────────────────────────────────────────────────────────────────────────────
def test_the_fixture_reproduces_the_published_splice_count_exactly():
    """P1 is `live_after_first_pad`, the same field `doc/r4-pilot-comparison.md` counted.

    194 SCMD and 0 AR is the published pair. A classifier that could not reproduce a number already
    committed from the same dumps would not be trustworthy on the numbers that are new.
    """
    assert FIX["scmd"]["buckets"]["P1"] == 194
    assert FIX["ar"]["buckets"]["P1"] == 0
    assert FIX["scmd"]["n_candidates"] == FIX["ar"]["n_candidates"] == 800
    assert FIX["scmd"]["n_verified"] == 86 and FIX["ar"]["n_verified"] == 145


def test_the_buckets_partition_the_candidates_in_both_arms():
    """Mutually exclusive AND exhaustive. A bucket total that missed rows would understate whichever
    family maps to it, and nothing else in the pipeline would notice."""
    for arm in ("scmd", "ar"):
        assert sum(FIX[arm]["buckets"].values()) == FIX[arm]["n_candidates"], arm
        for defn, table in FIX[arm]["buckets_within_parse_failures"].items():
            assert sum(table.values()) == FIX[arm]["parse_failures"][defn], f"{arm}/{defn}"


def test_the_stop_rule_compares_a_numerator_and_a_denominator_from_one_population():
    """THE BUG THIS FILE EXISTS BECAUSE OF. `|P8| / |parse failures|` reached 1.06 on the first run.

    A fraction above 1 is impossible if the rule means what it says, and it did not: the numerator
    ranged over all 800 candidates and the denominator over the parse-failure subset. Restricted to
    one population it is 0.10-0.22 and the rule does not fire — so three of six mitigation families
    were nearly cancelled by an arithmetic error rather than by a measurement.
    """
    for defn, row in FIX["stop_rule_3"].items():
        within = FIX["scmd"]["buckets_within_parse_failures"][defn]["P8"]
        assert row["p8_within"] == within, defn
        assert row["p8_within"] <= row["parse_failures"], f"{defn}: numerator exceeds denominator"
        assert row["p8_frac"] == round(within / row["parse_failures"], 4)
        assert row["taxonomy_failed"] is (row["p8_frac"] > 0.5)
    assert not any(r["taxonomy_failed"] for r in FIX["stop_rule_3"].values()), (
        "the taxonomy failed under some definition and the campaign must drop families C, D and E "
        "per STOP RULE 3 — update this assertion and the write-up together")


def test_the_promotion_rule_is_re_derived_from_the_counts_rather_than_quoted():
    """`promotes` must follow from the stored numbers, or the fixture is asserting its own verdict."""
    rule = PREREG["stage0_promotion"]
    for fam, row in FIX["families"].items():
        mine = sum(FIX["scmd"]["buckets"][b] for b in row["buckets"])
        theirs = sum(FIX["ar"]["buckets"][b] for b in row["buckets"])
        assert row["scmd_draws"] == mine and row["ar_draws"] == theirs, fam
        ok = mine >= rule["min_scmd_draws"] and (
            theirs == 0 or mine / theirs >= rule["min_scmd_to_ar_ratio"])
        assert row["promotes"] is bool(ok), fam
        assert row["buckets"] == PREREG["families"][fam]["buckets"], f"{fam}: map moved"


def test_only_the_two_families_the_rule_selected_are_marked_promoting():
    """The result, pinned so that widening the campaign requires editing a test.

    A and F promote; B, C, D and E are held. Any change here is a change to which mitigations get
    screened, and it must be a pre-registration amendment made BEFORE the variants are run — not a
    quiet edit to a table after the numbers exist.
    """
    promoting = sorted(f for f, r in FIX["families"].items() if r["promotes"])
    assert promoting == ["A", "F"], f"the promoted set moved to {promoting}"


def test_the_largest_non_splice_bucket_is_recorded_even_though_its_family_was_held():
    """P3 is the answer to `doc/r4-pilot-comparison.md`'s 308, and family C did NOT promote.

    Unbalanced delimiters are the largest identified non-splice cause in the SCMD arm and clear both
    of Stage 0's thresholds on their own. Family C is held anyway, because its pre-registered map is
    P3 ∪ P5 and P5 runs the other way — 40 SCMD against 90 AR — which drags the family ratio below
    2.0. Re-mapping the family now that the counts exist is precisely the move WR-20 refuses, so the
    rule stands and the observation is recorded here instead of acted on.
    """
    scmd, ar = FIX["scmd"]["buckets"], FIX["ar"]["buckets"]
    assert scmd["P3"] > scmd["P8"] - FIX["scmd"]["n_verified"], (
        "P3 is no longer the largest identified non-splice bucket; the reading below is stale")
    assert scmd["P3"] / ar["P3"] >= PREREG["stage0_promotion"]["min_scmd_to_ar_ratio"], (
        "P3 alone no longer clears the promotion ratio")
    assert scmd["P5"] < ar["P5"], "P5 no longer runs against the SCMD arm; family C's map may differ"
    assert FIX["families"]["C"]["promotes"] is False


def test_the_fixture_dates_itself_and_names_the_protocol_that_governs_it():
    """The half that makes the pre-registration checkable from a clone rather than asserted."""
    assert FIX["measured_at"] > PREREG["declared_at"]
    assert FIX["protocol"] == PREREG["doc"]
    assert FIX["prereg_declared_at"] == PREREG["declared_at"]
    assert FIX["host"] == "node1"
    assert len(FIX["limits"]) >= 3, "the disclosed limits are part of the result"
