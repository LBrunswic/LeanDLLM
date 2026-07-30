"""Extraction, replayed from the committed fixtures. No Lean, no mathlib, no import.

This is the payoff of `corpus_mini`: `extract_from_reply` runs on genuinely-shaped REPL output for 33
real mathlib declarations covering ten deliberately-chosen failure modes, in the `cpu` tier, in well
under a second. The same fixtures serve M2's masking tests, M3's repair tests and M4's alignment tests.

Marked `cpu_int` rather than `unit` because it reads committed fixture bytes, and the `cpu` tier's
attestation is the sha256 of every fixture actually opened — so "the expectations were tweaked until
they passed" shows up in the report.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.lean.extract import (DECL_STX_KINDS, ModuleDecl, extract_from_reply, module_name_of,
                               prune_infotree)
from scmd.lean.fixtures import CATEGORIES, load
from scmd.lean.repl import ReplOutcome, ReplResult
from scmd.lean.tactics import LineIndex, Pos, outermost, tiles_exactly

pytestmark = pytest.mark.cpu_int

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "corpus_mini"


@pytest.fixture(scope="module")
def corpus():
    if not (FIXTURES / "decls.jsonl").is_file():
        pytest.fail(
            f"{FIXTURES} is missing. Regenerate with `python -m scmd.lean.cli fixtures` on a host "
            "with Lean. It is committed, so its absence means a broken checkout rather than a "
            "platform limitation."
        )
    return load(FIXTURES)


@pytest.fixture(scope="module")
def replayed(corpus):
    """Re-run the extractor over every fixture module, from the stored replies."""
    _decls, manifest = corpus
    out = {}
    for module in manifest["files"]:
        reply_path = FIXTURES / "replies" / f"{module}.json"
        src_path = FIXTURES / "sources" / f"{module}.lean"
        if not (reply_path.is_file() and src_path.is_file()):
            continue
        raw = json.loads(reply_path.read_text(encoding="utf-8"))
        source = src_path.read_text(encoding="utf-8")
        mods = [ModuleDecl(full_name=m["name"], pp_type=m["type"], is_thm=m["is_thm"],
                           has_value=m["has_value"],
                           decl_start=Pos(*m["decl_start"]), decl_end=Pos(*m["decl_end"]),
                           sel=Pos(*m["sel"])) for m in raw["module_decls"]]
        reply = ReplResult(True, raw={"env": 0, "tactics": raw["tactics"],
                                      "infotree": raw["infotree"]},
                           outcome=ReplOutcome.CLEAN)
        ex = extract_from_reply(reply, source, src_path, module, module_decls=mods,
                               strict_spans=True)
        out[module] = (ex, source)
    return out


# ══ the fixture set itself ═══════════════════════════════════════════════════════════════════════
def test_fixture_hashes_match_the_manifest(corpus, fixture_sha):
    """A hand-edited fixture is caught in under a second.

    Fixtures encode expected OUTPUTS of the code under test, so tweaking one until a test passes would
    silently invert the whole point. `make fixtures-review` is the sanctioned path and it demands a
    stated reason.
    """
    _decls, manifest = corpus
    fixture_sha(FIXTURES / "MANIFEST.json")
    from scmd.common.ids import sha256_file
    bad = []
    for rel, want in manifest["sha256"].items():
        p = FIXTURES / rel
        if not p.is_file():
            bad.append(f"{rel}: missing")
        elif sha256_file(p) != want:
            bad.append(f"{rel}: content changed since generation")
    assert not bad, bad


def test_every_category_is_populated(corpus):
    """A fixture set missing its Unicode-before-tactic or nested-combinator cases would pass while
    leaving exactly the failure modes those categories exist to catch untested."""
    _decls, manifest = corpus
    for c in CATEGORIES:
        got = manifest["categories"].get(c.key, 0)
        assert got >= c.want, f"category {c.key} has {got}, wants {c.want}: {c.why}"


def test_fixture_set_is_small_enough_to_review(corpus):
    total = sum(f.stat().st_size for f in FIXTURES.rglob("*") if f.is_file())
    # The plan budgeted 500 KB; the real figure is ~1.7 MB because 35 modules' pruned infotrees plus
    # their sources are carried so extraction is replayed on real input rather than on a summary.
    # Pruning already cut it 12x from 19.5 MB. Recorded as a deviation rather than silently exceeded.
    assert total < 4_000_000, f"{total} bytes — too large to review; prune harder or drop modules"
    biggest = max(f.stat().st_size for f in FIXTURES.rglob("*") if f.is_file())
    assert biggest < 2_000_000, "a single fixture over 2 MB would be refused by .githooks/pre-commit"


# ══ replay ═══════════════════════════════════════════════════════════════════════════════════════
def test_replay_reproduces_every_fixture_declaration(corpus, replayed):
    """The extractor is deterministic given the same reply and source.

    Comparing the FULL record — name, ranges, statement, proof, span count — so a change anywhere in
    the pipeline surfaces here rather than at corpus-build time.
    """
    decls, _manifest = corpus
    by_name = {}
    for ex, _src in replayed.values():
        for d in ex.decls:
            by_name[d.full_name] = d
    missing = [d["full_name"] for d in decls if d["full_name"] not in by_name]
    assert not missing, f"replay lost {len(missing)} declarations, e.g. {missing[:3]}"
    for want in decls:
        got = by_name[want["full_name"]]
        assert got.stmt_source == want["stmt_source"], want["full_name"]
        assert got.proof_source == want["proof_source"], want["full_name"]
        assert got.pp_type == want["pp_type"], want["full_name"]
        assert got.is_thm == want["is_thm"], want["full_name"]
        assert list(got.decl_start) == want["decl_start"], want["full_name"]
        assert len(got.spans) == want["n_spans"], want["full_name"]


def test_no_parser_root_is_left_unjoined(replayed):
    """Every declaration the parser found must have an elaborator record.

    If this ever fails, the join key is wrong and full names would be missing — which is the failure
    the namespace-stack approach had, silently.
    """
    for module, (ex, _src) in replayed.items():
        assert ex.n_unjoined == 0, f"{module}: {ex.n_unjoined} unjoined; {ex.problems[:2]}"


def test_full_names_carry_the_namespace(corpus):
    """`Nat.instIsMulTorsionFree`, not `instIsMulTorsionFree`.

    The elaborator supplies this. Reconstructing it from source was impossible because `end` produces
    no `CommandInfo` node, so the stack never popped.
    """
    decls, _m = corpus
    namespaced = [d for d in decls if d["full_name"] != d["source_name"]]
    assert len(namespaced) >= 6, "the `namespaced` category should guarantee these exist"
    for d in namespaced:
        assert d["full_name"].endswith(d["source_name"]) or "." in d["full_name"]


def test_statement_and_proof_partition_the_declaration(replayed):
    """`stmt_source` + `:=` + `proof_source` must recover the declaration's source exactly.

    This is what makes the split trustworthy: any character silently dropped between the two would be
    a character the model is never trained to emit.
    """
    for module, (ex, source) in replayed.items():
        for d in ex.decls:
            if d.proof_source is None or d.value_char_start is None:
                continue
            whole = source[d.char_start:d.char_end]
            between = source[d.char_start + len(d.stmt_source):d.value_char_start]
            assert whole == d.stmt_source + between + d.proof_source, f"{module}:{d.full_name}"
            assert between.strip() in (":=", ""), f"{module}:{d.full_name}: {between!r}"


def test_no_statement_contains_the_proof(replayed):
    """A `:=` split that landed too late would leak the answer into the TARGET — and every pass@k
    number would then be measured on a task where the proof was given."""
    for module, (ex, _src) in replayed.items():
        for d in ex.decls:
            if d.proof_source and len(d.proof_source) > 12:
                assert d.proof_source not in d.stmt_source, f"{module}:{d.full_name}"


def test_spans_belong_to_the_proof_not_the_statement(replayed):
    """Masking a statement token would corrupt the conditioning rather than the target."""
    for module, (ex, _src) in replayed.items():
        for d in ex.decls:
            for s in d.spans:
                assert d.value_char_start is not None
                assert s.char_start >= d.value_char_start, f"{module}:{d.full_name}"
                assert s.char_end <= d.char_end, f"{module}:{d.full_name}"


def test_outermost_spans_tile_every_fixture_proof(replayed):
    """§6's masking granularity, on real proofs including the nested-combinator category."""
    checked = 0
    for module, (ex, _src) in replayed.items():
        for d in ex.decls:
            if len(d.spans) < 2:
                continue
            outer = outermost(d.spans)
            assert tiles_exactly(outer), f"{module}:{d.full_name} antichain overlaps"
            checked += 1
    assert checked >= 10, "too few multi-span proofs in the fixture set to be meaningful"


def test_single_line_spans_are_byte_exact_against_the_repl(replayed):
    """THE offset-convention oracle, over the whole fixture set.

    Measured on live mathlib: 170/171 single-line spans byte-exact. A byte-indexed implementation
    fails nearly all of them on Unicode-bearing lines, which the `unicode_heavy` category guarantees
    are present.
    """
    total = exact = 0
    for _module, (ex, _src) in replayed.items():
        d = ex.span_stats.as_dict()
        total += d["n_singleline"]
        exact += d["n_singleline_exact"]
    assert total >= 30, f"only {total} single-line spans; the oracle needs more to be meaningful"
    assert exact / total >= 0.98, f"{exact}/{total} single-line spans byte-exact"


def test_no_span_mismatches_anywhere(replayed):
    for module, (ex, _src) in replayed.items():
        assert ex.span_stats.n_mismatched == 0, module


def test_multiline_spans_are_reindented_as_measured(replayed):
    """Documents the finding rather than asserting the wrong thing.

    0/27 multi-line tactics were byte-exact against the source; all differed by indentation. If this
    ever became 100% exact the REPL's behaviour changed, and `src_slice` vs `tactic_src` would need
    revisiting — so the expectation is recorded, not assumed.
    """
    multi = reindented = 0
    for _module, (ex, _src) in replayed.items():
        d = ex.span_stats.as_dict()
        multi += d["n_multiline"]
        reindented += d["n_reindented"] + d["n_render_differs"]
    assert multi >= 5, "the multiline_block category should guarantee these"
    assert reindented >= 1, ("no multi-line span was re-rendered — the REPL's pretty-printer "
                             "behaviour has changed; re-check src_slice vs tactic_src")


# ══ small pure helpers ═══════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("path,want", [
    ("/x/y/.lake/packages/mathlib/Mathlib/Logic/Lemmas.lean", "Mathlib.Logic.Lemmas"),
    ("/a/Mathlib/Order/Basic.lean", "Mathlib.Order.Basic"),
    ("/a/Batteries/Data/List.lean", "Batteries.Data.List"),
])
def test_module_name_of(path, want):
    assert module_name_of(Path(path)) == want


def test_decl_stx_kinds_include_the_lemma_macro():
    """mathlib's `lemma` reports under its own `stx.kind`, not under `Command.declaration` — exactly
    the difference a source regex would paper over."""
    assert "lemma" in DECL_STX_KINDS
    assert "Lean.Parser.Command.declaration" in DECL_STX_KINDS


def test_prune_infotree_keeps_what_the_extractor_reads():
    """Pruning cut the fixture set 12x (19.5 MB -> 1.7 MB). It must not cut what extraction needs."""
    tree = [{
        "kind": "CommandInfo",
        "node": {"stx": {"kind": "Lean.Parser.Command.declaration", "pp": "big",
                         "range": {"start": {"line": 1, "column": 0},
                                   "finish": {"line": 1, "column": 40}}}},
        "children": [
            {"kind": "TermInfo", "node": {"stx": {"kind": "Lean.Parser.Command.declId", "pp": "x",
                "range": {"start": {"line": 1, "column": 8},
                          "finish": {"line": 1, "column": 9}}}}, "children": []},
            {"kind": "TacticInfo", "node": {"stx": {"kind": "Lean.Parser.Term.byTactic", "pp": "by",
                "range": {"start": {"line": 1, "column": 30},
                          "finish": {"line": 1, "column": 40}}}}, "children": []},
            {"kind": "TermInfo", "node": {"stx": {"kind": "ident", "pp": "noise",
                "range": {"start": {"line": 1, "column": 12},
                          "finish": {"line": 1, "column": 14}}}}, "children": []},
        ]}]
    pruned = prune_infotree(tree)
    kinds = {c["node"]["stx"]["kind"] for c in pruned[0]["children"]}
    assert "Lean.Parser.Command.declId" in kinds, "the name node must survive"
    assert "Lean.Parser.Term.byTactic" in kinds, "the value node must survive"
    assert "ident" not in kinds, "inert term nodes are what the 12x saving comes from"
    assert pruned[0]["node"]["stx"]["range"] == tree[0]["node"]["stx"]["range"]


# ══ the corpus pass, aggregated over the fixture modules ═════════════════════════════════════════
# S2's four gate measurements are `summarise()`'s output, and a report is only as honest as the
# function that computes it. `tests/unit/test_lean_corpus.py` tests that function against synthetic
# records; here it runs on records built from GENUINE extractor output, which is the part synthetic
# records cannot check — that the record schema and the extractor agree about field names.
def test_corpus_records_round_trip_through_summarise(replayed):
    from scmd.lean.corpus import file_record, summarise

    records = [file_record(ex, source=src, rel_path=f"{module}.lean", elapsed_s=1.0)
               for module, (ex, src) in sorted(replayed.items())]
    s = summarise(records)
    assert s.n_files == len(records)
    assert s.declarations == sum(len(ex.decls) for ex, _ in replayed.values())
    assert s.theorem_headers_seen == sum(ex.n_theorem_headers for ex, _ in replayed.values())
    assert s.parsed_blocks == sum(len(ex.parsed_pairs) for ex, _ in replayed.values())
    assert s.distinct_full_names == len({d.full_name for ex, _ in replayed.values()
                                         for d in ex.decls})
    assert s.parsed_blocks > 0 and s.theorem_headers_seen >= s.parsed_blocks


def test_headers_are_counted_before_the_join_not_after(replayed):
    """§3.2's header count is a property of the SOURCE, so it must survive a failed join.

    `n_theorem_headers` is incremented at the parser root; `n_unjoined_theorem` records how many of
    those never found an elaborator record. The fixtures join completely, so the two must agree
    exactly with what reached `decls` — and if a later change breaks the join, this test says how
    many headers were lost instead of reporting a smaller corpus.
    """
    for module, (ex, _src) in replayed.items():
        joined = sum(1 for d in ex.decls if d.is_theorem)
        assert ex.n_theorem_headers - ex.n_unjoined_theorem == joined, module
        assert ex.n_unjoined_theorem == 0, f"{module}: {ex.problems[:2]}"
        assert ex.n_decl_roots >= ex.n_theorem_headers


def test_keyword_counts_cover_every_declaration_root(replayed):
    """The keyword histogram is what makes a misparsed `theorem` visible in aggregate.

    `_keyword_of` searches the root's source text, which begins at the declaration range — so it also
    spans docstrings and attributes. A docstring containing the word `theorem` before the real keyword
    would misattribute the root, and the only way that shows up on 8,169 files is as an impossible
    histogram.
    """
    for module, (ex, _src) in replayed.items():
        assert sum(ex.keyword_counts.values()) == ex.n_decl_roots, module
        assert "?" not in ex.keyword_counts, f"{module}: a declaration root with no keyword"
        assert ex.keyword_counts.get("theorem", 0) + ex.keyword_counts.get("lemma", 0) \
            == ex.n_theorem_headers, module


def test_spans_are_stored_as_offsets_recoverable_from_the_source(replayed):
    """The corpus artifact carries offsets, not span text: `src_slice` + `tactic_src` is ~2x the proof.

    At ~182k proofs that is the difference between an artifact S3 can hold and one it cannot. The
    trade is only sound if the offsets really do re-slice to the same bytes, which is what this
    asserts — against the source whose sha256 the record itself carries.
    """
    from scmd.common.ids import sha256_str
    from scmd.lean.corpus import file_record

    for module, (ex, src) in replayed.items():
        rec = file_record(ex, source=src, rel_path=f"{module}.lean", elapsed_s=1.0)
        assert rec["source_sha256"] == sha256_str(src)
        by_name = {d.full_name: d for d in ex.decls}
        for d in rec["decls"]:
            for got, want in zip(d["spans"], by_name[d["full_name"]].spans):
                assert src[got["char_start"]:got["char_end"]] == want.src_slice, d["full_name"]


# ══ what the corpus found: `example` and `private` ═══════════════════════════════════════════════
# Both were discovered by running the pass over the 80 largest modules, where they showed up as
# `n_unjoined > 0` and five files marked as having "problems" — indistinguishable, in aggregate, from
# an extractor that had started losing declarations. They are unit tests rather than fixture tests
# because `corpus_mini` contains neither: the fixture generator runs with `strict_spans=True` and
# selects by category, so it never picked a file with either.
def _decl_root(source: str, *, name: str | None) -> list[dict]:
    """One `CommandInfo` declaration root spanning all of `source`, optionally with a declId."""
    lines = source.split("\n")
    fin = {"line": len(lines), "column": len(lines[-1])}
    children = []
    if name is not None:
        at = source.index(name)
        before = source[:at].split("\n")
        children.append({"kind": "TermInfo", "node": {"stx": {
            "kind": "Lean.Parser.Command.declId",
            "range": {"start": {"line": len(before), "column": len(before[-1])},
                      "finish": {"line": len(before), "column": len(before[-1]) + len(name)}}}},
            "children": []})
    return [{"kind": "CommandInfo",
             "node": {"stx": {"kind": "Lean.Parser.Command.declaration",
                              "range": {"start": {"line": 1, "column": 0}, "finish": fin}}},
             "children": children}]


def _extract(source: str, tree: list[dict], mods=()):
    reply = ReplResult(True, raw={"env": 0, "tactics": [], "infotree": tree},
                       outcome=ReplOutcome.CLEAN)
    return extract_from_reply(reply, source, Path("X.lean"), "X", module_decls=mods,
                              strict_spans=False)


def test_an_example_is_counted_and_dropped_before_the_join():
    """`example : P := by simp` is anonymous, so it can be neither a premise nor a TARGET.

    Measured: mathlib's examples DO carry a `declId`-shaped child whose text is the `example` keyword
    itself, so they reached the join, failed it, and each left a `problems` line — five otherwise-clean
    files in the 80 largest modules were marked as having problems for this reason alone. Dropping them
    at the keyword is the fix; counting them is what keeps the drop visible.
    """
    src = "example : True := by trivial"
    ex = _extract(src, _decl_root(src, name="example"))
    assert ex.n_decl_roots == 1
    assert ex.n_example == 1
    assert ex.n_theorem_headers == 0, "`example` is not a theorem header — §3.2 counts source keywords"
    assert ex.n_unjoined == 0, "an anonymous declaration is not a FAILED join"
    assert ex.problems == []
    assert ex.decls == []


def test_a_private_lemma_is_attributed_rather_than_merely_lost():
    """`private lemma` is stored as `_private.<Module>.0.<name>`, which the decl dump filters out.

    The right outcome — a private lemma is unreachable from another module, so it can never be a
    premise in `BASE` — reached for a reason that has nothing to do with reachability. It is part of the
    gap between §3.2's source-level header count and the joined count, so it has to be attributable:
    `n_theorem_headers` counts it, `n_unjoined_private` explains where it went.
    """
    src = "private lemma helper : True := by trivial"
    ex = _extract(src, _decl_root(src, name="helper"))
    assert ex.n_theorem_headers == 1, "the parser saw a `lemma` header; the join is a later question"
    assert ex.n_unjoined == 1 and ex.n_unjoined_theorem == 1
    assert ex.n_unjoined_private == 1
    assert ex.keyword_counts == {"lemma": 1}
    assert any("private" in p and "isInternal" in p for p in ex.problems), ex.problems


def test_a_public_lemma_that_fails_to_join_is_not_blamed_on_privacy():
    """The `private` attribution must come from the source, not from the fact that a join failed."""
    src = "@[simp] theorem pub : True := by trivial"
    ex = _extract(src, _decl_root(src, name="pub"))
    assert ex.n_unjoined == 1 and ex.n_unjoined_theorem == 1
    assert ex.n_unjoined_private == 0
    assert not any("private" in p for p in ex.problems), ex.problems


def test_the_private_modifier_is_read_from_before_the_keyword():
    """A docstring or a name mentioning `private` after the keyword must not flip the attribution."""
    from scmd.lean.extract import _is_private

    assert _is_private("private lemma foo : True := trivial")
    assert _is_private("@[simp] private theorem foo : True := trivial")
    assert not _is_private("theorem private_key_is_safe : True := trivial")
    assert not _is_private("/-- about private keys -/\ntheorem foo : True := trivial")


def test_a_docstring_cannot_supply_the_declaration_keyword():
    """`declaration`'s range starts at the DOCSTRING, so the docstring's words reach `_keyword_of`.

    A theorem documented as ``/-- the `def` this replaces -/`` reported keyword `def`, which drops it
    from `n_theorem_headers` and therefore from the §3.2 header count — silently, and only for
    declarations whose prose mentions another kind. The same flaw was found first in the `private`
    check, which is why both now read comment-stripped text.
    """
    from scmd.lean.extract import _is_private, _keyword_of

    assert _keyword_of("/-- the `def` this replaces -/\ntheorem foo : True := trivial") == "theorem"
    assert _keyword_of("-- an instance, sort of\nlemma foo : True := trivial") == "lemma"
    assert _keyword_of("/- private example -/ @[simp] theorem f : True := trivial") == "theorem"
    assert not _is_private("/- private example -/ @[simp] theorem f : True := trivial")
    # And the plain cases are unchanged.
    assert _keyword_of("theorem foo : True := trivial") == "theorem"
    assert _keyword_of("noncomputable def foo : Nat := 0") == "def"


# ══ `... in` wrappers ════════════════════════════════════════════════════════════════════════════
# The single largest extraction bug found by the corpus pass: `set_option ... in`, `open ... in` and
# `variable ... in` nest the declaration instead of preceding it, so the infotree ROOT is the wrapper
# and the declaration is a `CommandInfo` two levels down. Reading only root kinds lost 9,636
# theorem/lemma headers — 5.2% of §3.2's 183,683 — spread over 2,855 files at a mean of 3.4 each,
# which is precisely why no single file looked wrong.
def _in_wrapped(source: str, decl_start_line: int, name: str) -> list[dict]:
    """A `Lean.Parser.Command.in` root wrapping a declaration, shaped as the REPL reports it."""
    lines = source.split("\n")
    fin = {"line": len(lines), "column": len(lines[-1])}
    inner = _decl_root("\n".join(lines[decl_start_line - 1:]), name=name)[0]
    inner["node"]["stx"]["range"] = {"start": {"line": decl_start_line, "column": 0}, "finish": fin}
    at = source.index(name)
    before = source[:at].split("\n")
    inner["children"] = [{"kind": "TermInfo", "node": {"stx": {
        "kind": "Lean.Parser.Command.declId",
        "range": {"start": {"line": len(before), "column": len(before[-1])},
                  "finish": {"line": len(before), "column": len(before[-1]) + len(name)}}}},
        "children": []}]
    return [{"kind": "CommandInfo",
             "node": {"stx": {"kind": "Lean.Parser.Command.in",
                              "range": {"start": {"line": 1, "column": 0}, "finish": fin}}},
             # The real shape: one `MacroExpansionInfo` level between the wrapper and the declaration.
             "children": [{"kind": "MacroExpansionInfo", "node": {"stx": {}},
                           "children": [inner]}]}]


def test_a_set_option_in_wrapper_does_not_hide_its_theorem():
    src = "set_option maxHeartbeats 400000 in\ntheorem wrapped : True := by trivial"
    tree = _in_wrapped(src, 2, "wrapped")
    md = ModuleDecl(full_name="N.wrapped", pp_type="True", is_thm=True, has_value=True,
                    decl_start=Pos(2, 0), decl_end=Pos(2, 35), sel=Pos(2, 8))
    ex = _extract(src, tree, mods=[md])
    assert ex.n_theorem_headers == 1, "the wrapper hid the theorem"
    assert ex.n_wrapped_decls == 1
    assert len(ex.decls) == 1
    d = ex.decls[0]
    assert d.keyword == "theorem", "the keyword must come from the DECLARATION, not the wrapper"
    assert d.full_name == "N.wrapped"


def test_the_wrapper_prefix_is_kept_but_excluded_from_the_statement():
    """The declaration's own range is what `stmt_source` is measured against — and the prefix is
    load-bearing anyway: a proof that only elaborates under `set_option maxHeartbeats 400000 in`
    does not verify without it, which is S3's problem and needs the text preserved."""
    src = "set_option maxHeartbeats 400000 in\ntheorem wrapped : True := by trivial"
    md = ModuleDecl(full_name="N.wrapped", pp_type="True", is_thm=True, has_value=True,
                    decl_start=Pos(2, 0), decl_end=Pos(2, 35), sel=Pos(2, 8))
    d = _extract(src, _in_wrapped(src, 2, "wrapped"), mods=[md]).decls[0]
    assert d.prefix_source == "set_option maxHeartbeats 400000 in"
    assert not d.stmt_source.startswith("set_option"), d.stmt_source
    assert d.stmt_source.startswith("theorem wrapped"), d.stmt_source
    assert d.to_json()["prefix_source"] == "set_option maxHeartbeats 400000 in"


def test_an_unwrapped_declaration_has_no_prefix():
    src = "theorem plain : True := by trivial"
    md = ModuleDecl(full_name="N.plain", pp_type="True", is_thm=True, has_value=True,
                    decl_start=Pos(1, 0), decl_end=Pos(1, 34), sel=Pos(1, 8))
    ex = _extract(src, _decl_root(src, name="plain"), mods=[md])
    assert ex.n_wrapped_decls == 0
    assert ex.decls[0].prefix_source == ""


def test_a_wrapper_around_something_that_is_not_a_declaration_is_ignored():
    """`open Foo in\\nexample ...` and `attribute [...] in ...` must not invent a declaration."""
    src = "open Foo in\nattribute [simp] bar"
    tree = [{"kind": "CommandInfo",
             "node": {"stx": {"kind": "Lean.Parser.Command.in",
                              "range": {"start": {"line": 1, "column": 0},
                                        "finish": {"line": 2, "column": 20}}}},
             "children": [{"kind": "CommandInfo", "node": {"stx": {
                 "kind": "Lean.Parser.Command.attribute",
                 "range": {"start": {"line": 2, "column": 0},
                           "finish": {"line": 2, "column": 20}}}}, "children": []}]}]
    ex = _extract(src, tree)
    assert ex.n_decl_roots == 0 and ex.n_wrapped_decls == 0 and ex.decls == []


def test_wrapped_decl_finds_the_outermost_declaration():
    """Breadth-first: a declaration nested inside a TERM must not steal the wrapper."""
    from scmd.lean.extract import wrapped_decl

    deep = {"kind": "CommandInfo", "node": {"stx": {"kind": "Lean.Parser.Command.declaration",
                                                    "range": {}}}, "children": []}
    outer = {"kind": "CommandInfo", "node": {"stx": {"kind": "lemma", "range": {}}},
             "children": [{"kind": "TermInfo", "node": {"stx": {}}, "children": [deep]}]}
    root = {"children": [{"kind": "MacroExpansionInfo", "node": {"stx": {}}, "children": [outer]}]}
    assert wrapped_decl(root) is outer


def test_wrapped_decl_is_depth_bounded():
    """An unbounded search over a full infotree can reach a declaration nested inside a TERM.

    The bound is per wrapper level, not global: within one level the declaration is two nodes down,
    so anything deeper than that is not this wrapper's declaration.
    """
    from scmd.lean.extract import wrapped_decl

    node = {"kind": "CommandInfo", "node": {"stx": {"kind": "lemma", "range": {}}}, "children": []}
    for _ in range(6):
        node = {"kind": "MacroExpansionInfo", "node": {"stx": {}}, "children": [node]}
    assert wrapped_decl({"children": [node]}) is None


def test_stacked_wrappers_are_unwrapped_one_level_at_a_time():
    """mathlib stacks them: `set_option ... in` then `include hc in` then the lemma.

    Each level costs two nodes, so one flat depth bound is the wrong shape — 4 misses two stacked
    wrappers, and raising it far enough to catch them lets the search reach declarations nested inside
    proofs. Measured on `Mathlib/AlgebraicGeometry/AffineTransitionLimit.lean`: a flat 4-deep search
    still lost 14 of its 29 headers.
    """
    from scmd.lean.extract import wrapped_decl

    def wrap(inner):
        return {"kind": "CommandInfo",
                "node": {"stx": {"kind": "Lean.Parser.Command.in", "range": {}}},
                "children": [{"kind": "MacroExpansionInfo", "node": {"stx": {}},
                              "children": [inner]}]}

    decl = {"kind": "CommandInfo", "node": {"stx": {"kind": "lemma", "range": {}}}, "children": []}
    for n in (1, 2, 3, 5):
        node = decl
        for _ in range(n):
            node = wrap(node)
        assert wrapped_decl(node) is decl, f"{n} stacked wrapper(s) lost the declaration"
    # ...and the chain is still bounded.
    node = decl
    for _ in range(9):
        node = wrap(node)
    assert wrapped_decl(node) is None
