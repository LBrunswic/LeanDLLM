"""corpus_v4's source ledger, and the two things about it that must not drift.

WHY A SECOND LEDGER EXISTS. corpus_v3 is FROZEN and its `source_accounting` identity is
`shard.source_count + |exclusions| == 79` over `config/sources/v3-exclusions.json`. v3 shipped WITH
linglib contributing 17,547 rows, so expressing v4's decision to drop it in v3's file would make a
frozen corpus's own identity claim something false. Two files, one selector, v3 the default.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.common.paths import (EXCLUSION_REASONS, SOURCE_EXCLUSIONS_PATHS, repo_root,
                               source_exclusions)


def test_v4_carries_every_v3_exclusion_forward_unchanged():
    """The v3 entries are capability FACTS — does not build, no declarations, not a proof corpus —
    and none of them has changed. A v4 that quietly dropped one would be re-admitting a source on
    no evidence, which is the direction that needs an argument."""
    v3, v4 = source_exclusions(corpus="v3"), source_exclusions(corpus="v4")
    missing = {k: r for k, r in v3.items() if k not in v4}
    assert not missing, f"v4 drops v3 exclusions with no stated reason: {missing}"
    changed = {k: (r, v4[k]) for k, r in v3.items() if v4[k] != r}
    assert not changed, f"v4 restates a v3 exclusion's reason: {changed}"


def test_the_only_thing_v4_adds_is_linglib_and_it_is_a_judgement_not_a_capability():
    """The decision, pinned with its KIND. Every other exclusion states a fact about the source;
    this one states a decision about the corpus, and the terms are deliberately not
    interchangeable — only the second needs re-arguing if the corpus's objective changes."""
    v3, v4 = source_exclusions(corpus="v3"), source_exclusions(corpus="v4")
    added = {k: r for k, r in v4.items() if k not in v3}
    assert added == {"linglib": "maintainer_quality_decision"}, added
    assert "maintainer_quality_decision" in EXCLUSION_REASONS
    # It must not be filed as a capability fact. linglib builds and has declarations.
    assert added["linglib"] not in {"no_declarations", "unbuildable_library",
                                    "deferred_toolchain", "rootless_test_lib"}


def test_the_decisions_measured_cost_is_recorded_where_the_decision_is():
    """A scope decision whose price lives only in a session transcript is a decision nobody can
    re-examine. The two numbers that bind are the yield refusal and the alphabet gain, and both are
    in the entry itself rather than in prose elsewhere."""
    doc = json.loads((repo_root() / SOURCE_EXCLUSIONS_PATHS["v4"]).read_text(encoding="utf-8"))
    why = doc["exclusions"]["linglib"]["_why"]
    assert "17,547" in why, "the row cost must be stated"
    assert "1.25" in why and "refuses" in why.lower(), \
        "dropping linglib puts v4 under [S21]'s yield bar; the entry must say so"
    assert "667" in why and "103" in why, "the alphabet gain is the measured argument FOR it"
    assert "NOT CLAIMED" in why, \
        "linglib is BETTER than mathlib on zero-gold and single-atom; the entry must not imply it is not"


def test_an_unknown_corpus_raises_rather_than_defaulting():
    """The same anti-dumping-ground rule the reason vocabulary has: a typo must not silently read
    the other corpus's ledger."""
    with pytest.raises(ValueError, match="unknown corpus"):
        source_exclusions(corpus="v5")


def test_every_reason_in_both_ledgers_is_in_the_fixed_vocabulary():
    """`source_exclusions` raises on an unknown term; this asserts both files actually parse, so a
    malformed v4 ledger cannot sit unread until a build reads it."""
    for corpus in SOURCE_EXCLUSIONS_PATHS:
        for name, reason in source_exclusions(corpus=corpus).items():
            assert reason in EXCLUSION_REASONS, f"{corpus}: {name} -> {reason}"
