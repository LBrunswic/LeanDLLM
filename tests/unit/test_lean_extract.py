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
