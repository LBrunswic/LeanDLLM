"""The corpus pass against real Lean: a few real modules through a real pool, end to end.

`tests/unit/test_lean_corpus.py` covers the bookkeeping — resume, dedup, failure accounting,
aggregation — against a mock pool. What only a real elaborator can establish is that `extract_one`
produces a usable record at all, and that the two-request shape (`run_file`, then the `#eval` decl
dump in the env it returned) survives being run inside a pool worker.

Deliberately small: three files, two workers. The 8,169-file run is
`python -m scmd.lean.cli extract-corpus`, takes tens of minutes, and writes to `$data_root` — it is a
measurement, not a test, and its output is `reports/S2-M1-lean.json`.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scmd.lean.corpus import corpus_files, extract_corpus, extract_one, summarise
from scmd.lean.repl import LeanPaths, ReplSession

pytestmark = pytest.mark.lean


@pytest.fixture(scope="module")
def paths(host_cfg) -> LeanPaths:
    return LeanPaths.from_host(host_cfg)


@pytest.fixture(scope="module")
def sample_files(paths):
    """Three files from the MIDDLE of the size distribution, chosen deterministically.

    Not the smallest — mathlib's smallest files are import-only stubs with no declarations, and a test
    that passes on zero theorems asserts nothing. Not named literally either: a hardcoded module path
    is a test that breaks on a mathlib bump for a reason unrelated to the code under test.
    """
    files = corpus_files(paths.mathlib_root)
    assert len(files) >= 8000, f"expected ~8,169 Mathlib files, found {len(files)}"
    by_size = sorted(files, key=lambda p: (p.stat().st_size, str(p)))
    mid = len(by_size) // 2
    return by_size[mid:mid + 3]


def test_a_real_file_extracts_declarations_through_one_session(paths, sample_files):
    """`extract_one`'s two requests must land in the same session, in the right order.

    The decl dump reads `env.constants.map₂` of the environment `run_file` established. Run against a
    different env it would return another module's declarations, and every full name in the corpus
    would belong to the wrong file.
    """
    path = sample_files[0]
    with ReplSession(paths) as s:
        reply, rec = extract_one(s, path, paths.mathlib_root)
    assert reply.ok, reply.error
    assert rec is not None
    assert rec["module"].startswith("Mathlib.")
    assert rec["n_elaborator_decls"] > 0, "the decl dump returned nothing for a real module"
    assert rec["n_decls"] > 0, f"no declarations extracted: {rec['problems'][:3]}"
    assert rec["n_unjoined"] == 0, f"unjoined roots: {rec['problems'][:3]}"
    # Names come from the elaborator, so they must be FULL names — the failure the namespace stack had.
    assert any("." in d["full_name"] for d in rec["decls"])
    assert rec["source_bytes"] > 0 and len(rec["source_sha256"]) == 64


def test_infotree_original_yields_no_declarations(paths, sample_files):
    """The measurement behind `infotree: "full"`, asserted so a REPL change cannot pass unnoticed.

    `run_file`'s default is the cheaper `"original"`, and it was measured on node1 to return **zero**
    declarations across five files spanning the size distribution: the filter drops the
    `Lean.Parser.Command.declaration` `CommandInfo` roots the extractor navigates from. `full` costs
    8-16x the reply bytes, and this test is the record of why we pay it. If it ever fails, `original`
    became usable and the corpus pass should get an order of magnitude cheaper.
    """
    path = sample_files[0]
    source = path.read_text(encoding="utf-8")
    from scmd.lean.extract import extract_from_reply, module_name_of
    with ReplSession(paths) as s:
        reply = s.run_file(path, all_tactics=True, infotree="original", timeout_s=600)
        assert reply.ok, reply.error
        ex = extract_from_reply(reply, source, path, module_name_of(path, paths.mathlib_root),
                                module_decls=(), strict_spans=False)
    assert ex.n_decl_roots == 0, (
        "`infotree: original` now reports declaration roots. Re-measure: if it carries declId and the "
        "value node too, the corpus pass can drop `full` and get much cheaper."
    )


def test_the_corpus_pass_writes_records_summarises_and_resumes(paths, sample_files, tmp_path):
    """The whole pass: pool, per-file records, aggregate, resume, no orphans.

    The resume half matters more than it looks. The real run is tens of minutes over 8,169 files, and
    `records.jsonl` IS the checkpoint — if a resumed run re-extracted work it already had, an
    interrupted corpus build would never converge.
    """
    out = tmp_path / "extract_v2"
    stats = extract_corpus(paths, out, files=list(sample_files), workers=2, progress_every=0)
    assert stats.n_attempted == len(sample_files)
    assert stats.n_failed == 0, stats.failures
    assert stats.n_records == len(sample_files)
    assert stats.warmup["workers"] == 2.0
    assert not stats.failures, "an orphaned repl or a failed file would be recorded here"

    s = summarise(out / "records.jsonl")
    assert s.n_files == len(sample_files)
    assert s.declarations > 0
    assert s.theorem_headers_seen >= s.parsed_blocks, "a parsed block needs a header"
    assert s.distinct_full_names > 0
    assert s.n_unjoined_theorem == 0, s.worst_problems[:3]
    # S2's `do_not_proceed_if`: the REPL is its own oracle for span text, and zero is the tolerance.
    assert s.n_span_mismatched == 0, s.worst_problems[:3]

    # Re-running must attempt nothing and must not touch the records.
    before = (out / "records.jsonl").read_bytes()
    again = extract_corpus(paths, out, files=list(sample_files), workers=2, progress_every=0)
    assert again.n_attempted == 0 and again.n_skipped_resume == len(sample_files)
    assert (out / "records.jsonl").read_bytes() == before


def test_the_decl_dump_survives_a_hostile_file_scope(paths):
    """The regression guard for the bug that cost whole modules.

    `DumpModuleDecls.lean` is elaborated in the FILE'S OWN scope, and a file's `open` directives are
    still active at its end. With `open Lean Elab Meta in` and a `match ... | some dr => ...`, `some`
    resolved to a syntax node kind in some files, Lean elaborated the whole `match` as a SYNTAX match,
    and the `#eval` produced **no records at all** — every parser root went unjoined and the module
    contributed zero declarations while looking like an ordinary file. `Mathlib.Algebra.MvPolynomial.Eval`
    reported 131 theorem headers and 0 declarations.

    The module is named on purpose: it is the smallest reliable reproduction, and the mathlib revision
    is pinned by `verify_pins`, so it cannot drift underneath the test without that failing first.
    """
    path = Path(paths.mathlib_root) / "Mathlib" / "Algebra" / "MvPolynomial" / "Eval.lean"
    if not path.is_file():
        pytest.fail(f"{path} is missing — mathlib moved. Pick another module whose own `open`s "
                    "shadow `some`, and record which one here.")
    with ReplSession(paths) as s:
        reply, rec = extract_one(s, path, paths.mathlib_root)
    assert reply.ok, reply.error
    assert rec is not None
    assert rec["n_elaborator_decls"] > 100, (
        f"the decl dump returned {rec['n_elaborator_decls']} records for a module with "
        f"{rec['n_theorem_headers']} theorem headers: {rec['problems'][:2]}"
    )
    assert rec["n_theorem_headers"] > 100
    assert rec["n_unjoined_theorem"] == 0, rec["problems"][:3]
    assert rec["n_parsed_pairs"] == rec["n_theorem_headers"]


def test_private_theorems_reach_the_corpus_with_their_user_facing_name(paths):
    """1,550 of mathlib's theorem/lemma headers are `private`, and they were all being dropped.

    A private declaration is stored as `_private.<Module>.0.<Namespace>.<name>` and `Name.isInternal`
    is true for it, so filtering on `isInternal` alone lost every one. They are real headers with real
    proofs and belong in the corpus as TARGETs; `privateToUserName?` recovers the name and `is_private`
    travels with the record so §7 can keep them out of `BASE`.
    """
    path = Path(paths.mathlib_root) / "Mathlib" / "Algebra" / "BigOperators" / "Fin.lean"
    if not path.is_file():
        pytest.fail(f"{path} is missing — mathlib moved. Pick another module with a `private lemma`.")
    with ReplSession(paths) as s:
        reply, rec = extract_one(s, path, paths.mathlib_root)
    assert reply.ok and rec is not None
    private = [d for d in rec["decls"] if d["is_private"]]
    assert private, f"no private declaration joined: {rec['problems'][:3]}"
    names = {d["full_name"] for d in private}
    assert any(n.endswith("prod_insertNth_go") for n in names), sorted(names)[:5]
    assert not any(n.startswith("_private") for n in names), "the user-facing name must be recovered"
    assert rec["n_unjoined_private"] == 0, rec["problems"][:3]


def test_the_parser_sees_every_header_the_source_regex_does(paths):
    """The invariant that failed, asserted against real mathlib.

    `set_option ... in`, `open ... in` and `variable ... in` nest the declaration instead of preceding
    it, so the infotree ROOT is the wrapper. Reading only root kinds lost 9,636 theorem/lemma headers
    corpus-wide — 5.2% of §3.2's 183,683 — spread over 2,855 files at a mean of 3.4 each. No per-file
    check would have caught it; comparing the two independent readings does, immediately.

    `Shift/Basic.lean` is the sharpest case measured: 42 of its 149 infotree roots are `in` wrappers,
    and it reported 20 headers against a source count of 56.
    """
    from scmd.lean.corpus import HEADER_REGEX

    # One file per shape, both small enough to keep the `lean` tier inside its 720 s budget:
    # `Shift/Basic.lean` for single wrappers at volume (42 of its 149 roots), `Tannaka.lean` for
    # STACKED ones, which need the chain to be unwrapped a level at a time rather than searched to a
    # fixed depth. `AffineTransitionLimit.lean` is the sharper stacked case but costs ~230 s alone,
    # which is not worth paying on every stage report when a 1.4 KB file proves the same property.
    for rel in ("Mathlib/CategoryTheory/Shift/Basic.lean",
                "Mathlib/Algebra/Category/ModuleCat/Tannaka.lean"):
        path = Path(paths.mathlib_root) / rel
        if not path.is_file():
            pytest.fail(f"{path} is missing — mathlib moved. Pick another `set_option ... in` heavy "
                        "module and record which one here.")
        with ReplSession(paths) as s:
            reply, rec = extract_one(s, path, paths.mathlib_root)
        assert reply.ok and rec is not None, reply.error
        assert rec["n_wrapped_decls"] > 0, f"{rel} was expected to exercise `... in` wrappers"
        assert rec["n_theorem_headers"] == rec["n_header_regex"], (
            f"{rel}: parser saw {rec['n_theorem_headers']} theorem/lemma headers, the source regex "
            f"saw {rec['n_header_regex']} ({rec['n_wrapped_decls']} wrapped)"
        )
        wrapped = [d for d in rec["decls"] if d["prefix_source"]]
        assert wrapped, "no declaration carried its wrapper prefix"
        assert all(w["prefix_source"].endswith("in") for w in wrapped), \
            sorted({w["prefix_source"][-40:] for w in wrapped})[:3]
