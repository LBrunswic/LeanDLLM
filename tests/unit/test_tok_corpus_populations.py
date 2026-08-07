"""The two block-population predicates, pinned — GAP-RUNS-009's seam.

`iter_blocks` (`scmd/tok/corpus.py`) selects on the ELABORATOR's `is_thm`; the dependency
extraction (`scmd/lean/corpus.py` `deps_one`) iterates source-keyword `parsed_pairs`. The two
disagree on exactly the `instance`-of-a-Prop-class population — 14,024 blocks at corpus_v2, every
one shipped with `BASE = ∅` while its gold proof cites real premises. Nobody planned that seam; it
was found by the 2026-08-07 adversarial audit, and this file pins BOTH predicates and their exact
disagreement so that a future change to either side turns a test red and must move GAP-RUNS-009
in the same commit — instead of silently re-rolling the corpus population.

Also pinned here: `load_deps` is LAST-wins on a duplicated `full_name`. That is the tie-break that
makes a duplicate-name twin inherit the other twin's gold set (`build_examples` looks deps up by
name), so it must not drift silently either — GAP-M2-013 carries the consequence.

REPAIR, 2026-08-07 — option (d). The seam is closed by widening the EXTRACTION to `iter_blocks`'
population, not by narrowing the corpus: `scmd.lean.extract.TARGET_POPULATIONS` is now the one
definition and `deps_one`/`build_gold` take a `population=`. The three tests above are unchanged
and still green, because neither predicate moved — what changed is that a caller can now select
between them by name. `test_the_two_consumers_agree_under_the_elaborator_population` is the new
one: it asserts the identity whose ABSENCE was the gap.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.lean.extract import (DEFAULT_TARGET_POPULATION, Decl, FileExtract, THEOREM_KEYWORDS,
                               target_blocks)
from scmd.tok.corpus import iter_blocks, load_deps


def _decl(name: str, *, keyword: str, is_thm: bool, proof: str | None = "rfl") -> Decl:
    return Decl(full_name=name, source_name=name.rsplit(".", 1)[-1], pp_type="True",
                is_thm=is_thm, is_private=False, keyword=keyword, stx_kind="x",
                module="Mathlib.T", file=Path("Mathlib/T.lean"), decl_start=(1, 0),
                decl_end=(2, 0), name_pos=None, char_start=0, char_end=10,
                stmt_source=f"{keyword} {name} : True", proof_source=proof,
                value_char_start=None, has_tactic_proof=False)


def _records_line(decls: list[Decl]) -> str:
    rows = []
    for d in decls:
        rows.append({"full_name": d.full_name, "is_thm": d.is_thm, "keyword": d.keyword,
                     "proof_source": d.proof_source, "module": d.module, "stmt_source":
                     d.stmt_source, "source_name": d.source_name, "file": str(d.file)})
    return json.dumps({"module": "Mathlib.T", "decls": rows})


FOUR = [
    _decl("Mathlib.T.thm", keyword="theorem", is_thm=True),
    # The seam: `instance instFoo : IsMulTorsionFree N` — a Prop-valued class instance IS a theorem
    # to the kernel (`extract.py` `is_theorem` documents the measured example) and is NOT one to
    # the source keyword.
    _decl("Mathlib.T.instFoo", keyword="instance", is_thm=True),
    _decl("Mathlib.T.lemNoProof", keyword="lemma", is_thm=True, proof=None),
    _decl("Mathlib.T.defBar", keyword="def", is_thm=False),
]


def test_iter_blocks_selects_on_the_elaborator_flag_not_the_source_keyword(tmp_path):
    """The CURRENT predicate, pinned as it is: `is_thm ∧ proof_source`.

    The Prop-class instance IS yielded — that is GAP-RUNS-009's generator, kept measurable here
    exactly the way the legacy tokenizer's defect is kept measurable by a negative test. Changing
    this predicate is a `corpus_id`-changing repair (option (c) of the gap) and must arrive with
    the gap's closing record, at which point THIS assertion flips and forces that.
    """
    rec = tmp_path / "records.jsonl"
    rec.write_text(_records_line(FOUR) + "\n", encoding="utf-8")
    got = [d["full_name"] for d in iter_blocks(rec)]
    assert got == ["Mathlib.T.thm", "Mathlib.T.instFoo"], got


def test_the_deps_population_is_the_source_keyword_one_and_excludes_the_instance():
    """`parsed_pairs` — the population `deps_one` writes `deps.jsonl` over — refuses the instance."""
    fx = FileExtract(path=Path("Mathlib/T.lean"), module="Mathlib.T", decls=list(FOUR))
    got = [d.full_name for d in fx.parsed_pairs]
    assert got == ["Mathlib.T.thm"], got
    assert all(d.keyword in THEOREM_KEYWORDS for d in fx.parsed_pairs)


def test_the_two_population_predicates_disagree_exactly_on_non_keyword_is_thm_blocks(tmp_path):
    """The disagreement, stated as a set identity so it cannot rot into prose.

    iter_blocks − parsed_pairs = blocks with `is_thm ∧ proof` whose keyword is outside
    {theorem, lemma} — at corpus_v2 that is 14,024 `instance` + 1 empty-keyword, 7.22% of the
    shard, all with `BASE = ∅` (GAP-RUNS-009, `tests/fixtures/missing_gold.json.join_miss`).
    A block in this set reaches `build_examples` with no deps record and `deps_by_name.get(name,
    ())` ships it as a zero-gold row: `n_no_deps` conflates it with the genuinely-empty class.
    """
    rec = tmp_path / "records.jsonl"
    rec.write_text(_records_line(FOUR) + "\n", encoding="utf-8")
    blocks = {d["full_name"] for d in iter_blocks(rec)}
    pairs = {d.full_name
             for d in FileExtract(path=Path("x"), module="Mathlib.T", decls=list(FOUR)).parsed_pairs}
    seam = blocks - pairs
    predicted = {d.full_name for d in FOUR
                 if d.is_thm and d.proof_source and d.keyword not in THEOREM_KEYWORDS}
    assert seam == predicted == {"Mathlib.T.instFoo"}


def test_the_two_consumers_agree_under_the_elaborator_population(tmp_path):
    """GAP-RUNS-009's repair, stated as the identity the gap was the absence of.

    `iter_blocks` (what the corpus build iterates) and `target_blocks(..., "elaborator")` (what the
    dependency extraction will iterate once `deps_v4` is built) must accept EXACTLY the same
    blocks. Nothing enforced that before: the two predicates were spelled separately, in different
    modules, and drifted apart by 14,025 blocks without a single test noticing.

    Note what this does NOT assert — that the default is `elaborator`. It is not, and must not be:
    `deps_v3`, `gold_oracle.jsonl` and every committed S2/S3 figure were measured over
    `source_keyword`, so widening writes a new artifact rather than redefining the old one.
    """
    rec = tmp_path / "records.jsonl"
    rec.write_text(_records_line(FOUR) + "\n", encoding="utf-8")
    from_build = {d["full_name"] for d in iter_blocks(rec)}
    fx = FileExtract(path=Path("Mathlib/T.lean"), module="Mathlib.T", decls=list(FOUR))
    from_extraction = {d.full_name for d in target_blocks(fx, "elaborator")}
    assert from_build == from_extraction == {"Mathlib.T.thm", "Mathlib.T.instFoo"}

    # And the default still selects the narrower one, which is what keeps deps_v3 re-derivable.
    assert DEFAULT_TARGET_POPULATION == "source_keyword"
    assert {d.full_name for d in target_blocks(fx)} == {"Mathlib.T.thm"}


def test_an_unknown_population_is_refused_rather_than_defaulted():
    """A silent fallback would reproduce this gap one level up — a pass that believes it widened.

    The failure this guards is not a typo at the shell: it is `resolve_deps_corpus` starting a
    16-worker pool, spending an hour, and writing an artifact whose population is not the one the
    operator asked for. `resolve_deps_corpus` validates before the pool starts, for that reason.
    """
    fx = FileExtract(path=Path("x"), module="Mathlib.T", decls=list(FOUR))
    with pytest.raises(ValueError, match="unknown target population"):
        target_blocks(fx, "elaborated")  # a plausible near-miss of the real name


def test_load_deps_is_last_wins_on_a_duplicated_name(tmp_path):
    """Two rows, one name: the LAST row's deps win, silently.

    `build_examples` looks deps up by name, so both shard rows of a duplicated declaration are
    baked with this single surviving dep list — if the twins' real dependencies differ, one row
    carries the other's gold set and its pointers cite premises its proof never uses
    (GAP-M2-013). Pinned so the tie-break cannot drift without this file noticing; the repair
    (a per-row join key) is a corpus-schema change and rides GAP-RUNS-009's Phase 2 rebuild —
    option (d), decided 2026-08-07.
    """
    dep = tmp_path / "deps.jsonl"
    dep.write_text(json.dumps({"module": "Mathlib.A", "decls": [
        {"full_name": "aux", "deps": ["Nat.succ_le"]}]}) + "\n" + json.dumps(
        {"module": "Mathlib.B", "decls": [
            {"full_name": "aux", "deps": ["List.mem_cons"]}]}) + "\n", encoding="utf-8")
    by = load_deps(dep)
    assert by["aux"] == ("List.mem_cons",), by["aux"]
