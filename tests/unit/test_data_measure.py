"""The `measure` tier for S7: §7.1's two gates re-derived from the corpus, not read from a file.

`tools/scoreboard.py emit --measurements` reads a JSON that a CLI command wrote, so on its own a
gate proves that a file exists with the right numbers in it. These tests re-run the measurement
against the real premise universe and assert the thresholds directly, so a hand-edited
`measurements.json` is caught by the suite rather than by nobody. Same construction as
`test_tok_measure.py`, and for the same reason.

The two things asserted here are the two `config/gates.toml` states with no tolerance at all:
BM25 must agree with brute force to 1e-9, and a gold dependency must never appear in a hard-negative
list. Both were asserted on a six-document fixture in `test_data_bm25.py`; here they are asserted on
100,853 documents, where the postings are long, the idf is real, and `argpartition`'s tie-breaking
actually has ties to break.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scmd.data.bm25 import (Bm25Params, best_cell, bruteforce_max_abs_err, build_index,
                            discriminability, statement_terms, sweep)
from scmd.data.cli import measure_dir, premise_universe
from scmd.data.premise import SOURCE, render_premise
from scmd.lean.corpus import ARTIFACT_DIRS

pytestmark = pytest.mark.measure

#: Enough targets to exercise the long postings and the ranking, few enough that the tier stays a
#: few minutes. The reported figures use 2,000; this is a re-derivation, not a second measurement.
N_QUERIES = 200


@pytest.fixture(scope="module")
def corpus_paths(host_cfg, artifact_sha):
    corpus = Path(host_cfg.corpus_root)
    records = corpus / ARTIFACT_DIRS["extract"] / "records.jsonl"
    deps = corpus / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    for p in (records, deps):
        if not p.is_file():
            pytest.fail(f"the `measure` tier needs {p}; run the S2/S3 corpus passes on this host "
                        "or copy the artifact. A missing artifact is a session error, not a skip.")
        artifact_sha(p)  # the `measure` attestation: which corpus bytes produced these figures
    return records, deps


@pytest.fixture(scope="module")
def index_and_queries(corpus_paths):
    records, deps = corpus_paths
    types, _cited = premise_universe(records, deps)
    text = {n: render_premise(n, pp, style=SOURCE, stmt_source=src)
            for n, (pp, src) in types.items()}
    ix = build_index(text)
    from scmd.data.cli import _bm25_queries
    return ix, _bm25_queries(deps, text, n=N_QUERIES, seed=0)


def test_the_index_agrees_with_brute_force_over_the_real_premise_universe(index_and_queries, gates):
    """`bm25_vs_bruteforce_tol = 1e-9`, at 100,853 documents rather than at six.

    The fixture version cannot see the failure this one would: with real postings the accumulation
    is a `bincount` over hundreds of thousands of entries, and a brute force that sums per document
    in a different order is the only independent check that the vectorised path is the same function.
    """
    ix, queries = index_and_queries
    tol = float(gates["S7"]["thresholds"]["bm25_vs_bruteforce_tol"])
    err, n = bruteforce_max_abs_err(ix, queries, params=ix.params, per_query=4)
    assert n > 0
    assert err <= tol, f"max |indexed - brute force| = {err} over {n} pairs"


def test_no_gold_dependency_reaches_a_hard_negative_list_at_corpus_scale(index_and_queries, gates):
    """`gold_in_hard_negatives_max = 0`, on real rows.

    A post-filter implementation passes the fixture version and fails here: the window it would
    filter is only wide enough while every gold premise happens to rank inside it, and over 200
    real targets against 100k premises it does not.
    """
    ix, queries = index_and_queries
    d = discriminability(ix, queries, params=ix.params, hard_k=16)
    assert d.n_targets > 0
    assert d.leaks == [], d.leaks[:5]
    assert len(d.leaks) <= int(gates["S7"]["thresholds"]["gold_in_hard_negatives_max"])


def test_the_hard_tier_outscores_the_random_tier(index_and_queries, gates):
    """`score(retrieval-hard) > score(random)` — the direction the tier exists for, on real rows."""
    ix, queries = index_and_queries
    d = discriminability(ix, queries, params=ix.params, hard_k=16)
    lo = float(gates["S7"]["thresholds"]["hard_over_random_min"])
    assert d.hard_over_random > lo, d.as_dict()


def test_the_committed_sweep_agrees_with_a_fresh_one(index_and_queries):
    """The reported `bm25.k1`/`bm25.b` re-derived on a smaller query sample.

    Not asserted equal — a 200-query sweep is not a 500-query sweep — but the SHAPE must hold: the
    surface is monotone toward the no-saturation corner, so the fresh argmin has to sit at the same
    edge. If it does not, the reported cell was a property of the draw.
    """
    ix, queries = index_and_queries
    cells = sweep(ix, queries[:60], k1s=(1.2, 20.0), bs=(0.0, 1.0))
    best = best_cell(cells)
    assert (best.k1, best.b) == (20.0, 1.0), [c.as_dict(n_docs=ix.n_docs) for c in cells]


def test_the_committed_measurements_exist_and_match_this_checkouts_thresholds(host_cfg, gates):
    """The file the report reads, checked against the gates rather than against itself."""
    import json

    p = measure_dir("bm25", host_cfg.data_root) / "measurements.json"
    if not p.is_file():
        pytest.fail(f"no {p}. Run `make bm25` on this host before emitting the S7 report.")
    ms = {m["key"]: m for m in json.loads(p.read_text(encoding="utf-8"))}
    th = gates["S7"]["thresholds"]
    assert ms["bm25.gold_in_hard_negatives"]["measured"] <= int(th["gold_in_hard_negatives_max"])
    assert ms["bm25.bruteforce_max_abs_err"]["measured"] <= float(th["bm25_vs_bruteforce_tol"])
    assert ms["bm25.hard_over_random"]["measured"] > float(th["hard_over_random_min"])
    assert all(m["verdict"] != "fail" for m in ms.values()), \
        [k for k, m in ms.items() if m["verdict"] == "fail"]


# ══ the near-miss bank ═══════════════════════════════════════════════════════════════════════════
@pytest.fixture(scope="module")
def bank_records(host_cfg):
    p = measure_dir("nearmiss", host_cfg.data_root) / "nearmiss.jsonl"
    if not p.is_file():
        pytest.fail(f"no {p}. The near-miss bank is a `measure`-tier artifact and the S7 report "
                    "cannot be emitted without it — run `make nearmiss WORKERS=24` on this host. "
                    "A missing artifact for a SELECTED tier is a session error, not a skip.")
    return p


def test_the_banks_figures_are_a_pure_function_of_its_jsonl(bank_records, host_cfg):
    """`summarise_bank` re-derived here, against the `measurements.json` the report reads.

    The claim is `corpus.summarise`'s: anyone holding the artifact recomputes every number without a
    Lean toolchain and without trusting a counter that a four-hour run incremented. If the two ever
    disagree, the run's bookkeeping drifted from the records it wrote — and the records are the
    evidence, so they win.
    """
    import json

    from scmd.data.nearmiss import summarise_bank

    st = summarise_bank(bank_records).as_dict()
    p = measure_dir("nearmiss", host_cfg.data_root) / "measurements.json"
    ms = {m["key"]: m for m in json.loads(p.read_text(encoding="utf-8"))}
    assert st["attempted"] > 0, "the bank is empty"
    assert ms["nearmiss.reject_frac"]["measured"] == st["reject_frac"]
    assert ms["nearmiss.premise_coverage"]["measured"] == st["premise_coverage"]
    assert ms["nearmiss.primed_name_frac"]["measured"] == st["primed_frac"]


def test_every_banked_mutant_survived_all_the_sides_that_applied(bank_records):
    """Every accepted row carries an accepting reason from the sides that were POSED.

    This test originally hand-mirrored `[S7]`'s `do_not_proceed_if` ("not three-sidedly verified"),
    which `3698361` amended to FOUR-sided without anything that reads the clause changing — the
    WR-38 failure, now guarded by `test_every_stop_condition_names_a_live_instrument`. The clause
    itself has since been restated for the S7b withdrawal: the near-miss tier is no longer built,
    the bank ran three-sided and is kept only as the paraphrase tier's raw material, and no `BASE`
    slot is built from a mutant. The test stays because a kept artifact must keep matching its own
    records: an accepted record must carry an accepting reason, and a record whose conclusion
    changed may not claim `ok-eq-na`, because that reason exists only for mutations side 3 cannot
    be posed about. Checked on the ROWS rather than on `verify_mutant`'s control flow.
    """
    import json

    from scmd.data.nearmiss import ACCEPTING, EQ_NA, summarise_bank

    n_ok = unchanged = undecided = 0
    with bank_records.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            for m in (json.loads(line).get("mutants") or ()):
                if not m.get("accepted"):
                    continue
                assert m["reason"] in ACCEPTING, m
                if m["reason"] != EQ_NA:
                    n_ok += 1
                elif m["conclusion_changed"]:
                    # Side 3 WAS posed and the equivalence goal failed to elaborate. Undecided, and
                    # the detail must say so — an accepted mutant may not reach `ok-eq-na` by any
                    # route the record cannot name.
                    assert m["detail"], f"{m['name']}: undecided side 3 with no detail: {m}"
                    undecided += 1
                else:
                    unchanged += 1
    assert n_ok and unchanged, (n_ok, unchanged, undecided)
    st = summarise_bank(bank_records).as_dict()
    assert (st["n_eq_na_unchanged"], st["n_eq_na_undecided"]) == (unchanged, undecided)


def test_no_banked_mutant_carries_a_name_the_environment_already_has(bank_records, host_cfg):
    """The postcondition that keeps §3's admissibility question answerable.

    A mutant named after a real constant is a `BASE` slot a generated proof could legitimately cite,
    and no verifier downstream could tell. Checked against the name table rather than against
    `mutant_name`'s loop.
    """
    import json
    from pathlib import Path

    from scmd.lean.ambient import NameUniverse

    names_path = Path(host_cfg.data_root) / "lean" / "env_names_v1.tsv"
    if not names_path.is_file():
        pytest.fail(f"no {names_path}; run `python -m scmd.lean.cli env-names`")
    universe = NameUniverse.load(names_path)
    clashes = []
    with bank_records.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            for m in (json.loads(line).get("mutants") or ()):
                if m.get("accepted") and m.get("name") in universe:
                    clashes.append(m["name"])
    assert not clashes, clashes[:10]


def test_the_indexed_document_is_the_text_the_shard_carries(index_and_queries):
    """A retrieval tier scored on a rendering the corpus does not carry measures another corpus.

    `build.target_text`, the premise slots and this index all call
    `render_premise(..., style=SOURCE)`. Asserted rather than left to three call sites staying in
    step: a slot rendered one way and scored another is a tier whose difficulty is unrelated to the
    task, and nothing downstream would say so.
    """
    ix, queries = index_and_queries
    for target, text, _deps in queries[:20]:
        assert text.startswith(target), (target, text[:60])
        assert ix.doc_terms(ix.index_of[target]) == statement_terms(text)
