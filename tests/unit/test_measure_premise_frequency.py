"""How citation demand is distributed over mathlib's premises — and what that settles.

Three live decisions turn on this shape and none of them had seen it: `K_MAX = 64` (GAP-M2-011's
RED `k_freq_maxdev`), the `retrieval-hard` pool's BM25 parameterisation (GAP-M2-002, whose stated
reason is that "Lean has no stopwords"), and GAP-M2-001's 65 orphaned residual premises.

The pass is worth more than its own findings because of what it AGREES with. It reaches the corpus
through `deps.jsonl` and the shard's `decls.txt`; `corpus_shape.py` reaches it through the shard's
ragged offset arrays. They share no code path and no intermediate, and they produce the same
429,538. Where a figure already exists in a gap ledger, the test asserts both.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
FIX = REPO / "tests" / "fixtures"
DOC = json.loads((FIX / "premise_frequency.json").read_text(encoding="utf-8"))
SHAPE = json.loads((FIX / "corpus_shape.json").read_text(encoding="utf-8"))


def test_two_independent_passes_over_the_corpus_agree_on_the_gold_slot_count():
    """The cross-check that licenses everything else in both fixtures.

    `corpus_shape` counts entries in the shard's `premise_len` array. This counts (theorem, premise)
    pairs from S3's `deps.jsonl` joined against `decls.txt`. Different files, different code, no
    shared intermediate — and the same 429,538. A disagreement would mean the shard's labels and the
    dependency extraction had drifted apart, which is the defect GAP-M1-004 exists to prevent and
    which nothing else in the repo would notice.
    """
    assert DOC["population"]["total_citations"] == 429538
    assert SHAPE["strata"]["total_gold_slots"] == DOC["population"]["total_citations"]
    assert DOC["population"]["citing_rows"] == SHAPE["strata"]["has_gold_rows"] == 132090
    assert DOC["corpus_id"] == SHAPE["corpus_id"]


def test_the_zero_gold_stratum_decomposes_into_its_two_causes():
    """The sub-stratification `pass1_stratify_by_no_deps_record` pre-registered, on the corpus side.

    GAP-RUNS-006 measured 60,746 rows (31.50%) with no gold slot and GAP-RUNS-009 found that 13,926
    of them carry NO DEPS RECORD AT ALL — `iter_blocks` selects on the elaborator's `is_thm` while
    the dependency extraction covered source-keyword `parsed_pairs`, so an `instance` block becomes
    a `BASE = ∅` row whose gold proof still cites real premises. `[S17.thresholds]` pre-registered
    reporting the two apart because their gold-control ceilings differ structurally.

    This is that split, computed: **46,820 genuinely zero-dependency proofs and 13,926 rows whose
    emptiness is an extraction artefact.** The ledger carried the second number; nothing had
    subtracted it from the first.
    """
    p = DOC["population"]
    assert p["rows_with_no_deps_record"] == 13926
    assert round(p["rows_with_no_deps_record"] / p["shard_rows"], 4) == 0.0722
    assert p["zero_dep_rows"] == 46820
    assert p["zero_dep_rows"] + p["rows_with_no_deps_record"] == 60746
    assert SHAPE["strata"]["zero_gold_rows"] == 60746


def test_there_is_no_stopword_head_and_that_is_bm25s_defence_measured():
    """GAP-M2-002's stated reason for the `k1` sweep having no interior optimum, as a number.

    The argument was that Lean has no stopwords, no synonyms and no rhetorical repetition, so
    saturating term frequency is wrong. If a stopword-like head existed it would show here: the
    most-cited premise is `mul_comm` at 1,939 citations, which is **0.45% of all citations**, and
    the top 64 premises together hold only **8.07%**. There is no head to saturate.

    The other half of the shape is the tail: **49.02% of the premise universe is cited EXACTLY
    ONCE**. Half of what `BASE` must be able to present appears in one theorem in the whole corpus.
    """
    c = DOC["concentration"]
    assert c["max_citations"] == 1939
    assert DOC["head"][0]["name"] == "mul_comm"
    assert abs(c["head_share"]["top_1"] - 0.004514) < 1e-5
    assert abs(c["head_share"]["top_64"] - 0.080670) < 1e-5
    assert abs(c["head_share"]["top_1000"] - 0.274670) < 1e-5
    assert c["cited_once_only"] == 51745
    assert abs(c["frac_cited_once_only"] - 0.4902) < 1e-4
    assert 0.6 < c["gini"] < 0.7
    # the head is the algebra axioms, which is what a reader would predict and is worth pinning
    # so a future extraction that started resolving to something else is visible
    assert [h["name"] for h in DOC["head"][:5]] == [
        "mul_comm", "le_antisymm", "mul_assoc", "mul_one", "add_comm"]


def test_k_max_is_never_binding_on_the_gold_dependency_set():
    """Directly relevant to GAP-M2-011, whose RED row is about `K` and sufficiency.

    No theorem in this corpus cites more than 55 distinct premises, against `K_MAX = 64`. So the
    slot budget never truncates a gold set — every `k_freq` deviation is about what the DISTRACTORS
    do with the remaining slots, not about gold being squeezed out. That narrows the RED row's
    subject and it was not stated anywhere.
    """
    pt = DOC["per_theorem_deps"]
    assert pt["k_max"] == 64
    assert pt["max"] == 55 < pt["k_max"]
    assert pt["over_k_max"] == 0
    assert abs(pt["mean"] - 2.4009) < 1e-3
    # the mean is over rows WITH a record; over all shard rows it is lower, and the two must not be
    # confused when either is quoted beside S3's 2.5955 (a third population: parsed blocks)
    assert pt["n"] == DOC["population"]["rows_with_a_deps_record"] == 178910
    assert pt["n"] < DOC["population"]["shard_rows"]


def test_the_citing_population_is_the_shard_not_every_declaration_deps_json_carries():
    """A premise cited only by a row the build DROPPED is not demand this corpus places on `BASE`.

    Counting it would inflate the tail with theorems no model ever sees, and the tail is exactly
    what this pass is being read for.
    """
    assert DOC["rule"].startswith("one citation = one (theorem, premise) pair over the SHARD's rows")
    assert DOC["population"]["shard_rows"] == 192836
    assert DOC["shard"] == "corpus_v2"
