"""Is a corpus compliant with `doc/corpus-constitution.md`? — one test per enforceable Article.

The SUBJECT is a bundle (`tools/corpus/compliance_bundle.py`): the frozen compliance subset's rows
as some shard shows them. Point the suite at one with

    SCMD_COMPLIANCE_BUNDLE=/data/scmd/compliance/<corpus_id>/bundle.json \
    SCMD_COMPLIANCE_NAMES=/data/scmd/lean/env_names_v5_mathlib.tsv \
    SCMD_TIERS=unit,measure python -m pytest -q tests/compliance

`measure` tier, because a bundle and a name table are `$data_root` artifacts. A selected tier with
neither variable set FAILS — a compliance run that silently had no subject is the failure Article 10
exists to prevent.

Run against corpus_v5b, this suite MUST be red (negative control NC-8: the rules that produced v5b
must fail the constitution). Run against a corpus built under the constitution, it must be green.
Every assertion message states the count and the first offenders, because "not compliant" without
a number is a paragraph.

Article 13 reads two keys that only bundles built after amendment row 5 carry: each row's `slots`,
and the shard's `tokenizer_key`. A bundle without them fails those tests and asks to be rebuilt.
It does not pass them — an unread stream is not a comment-free one.
"""
from __future__ import annotations

import json
import os
from functools import cache
from pathlib import Path
from typing import Any

import pytest

from scmd.data.compliance import (RowView, base_misses, comment_text, missing_deps_record,
                                  noncanonical_locals, spelled_constants, tokenizer_fit_violation)
from scmd.lean.ambient import NameUniverse

pytestmark = pytest.mark.measure

SUBSET = Path(__file__).resolve().parents[1] / "fixtures" / "compliance_subset.json"
SHOW = 5


def _env(key: str) -> Path:
    v = os.environ.get(key)
    if not v:
        pytest.fail(f"{key} is not set: the compliance suite has no subject. See this module's "
                    "docstring. (A failure, not a skip — Article 10.)")
    p = Path(v)
    if not p.is_file():
        pytest.fail(f"{key}={p} does not exist")
    return p


@cache
def bundle() -> dict[str, Any]:
    return json.loads(_env("SCMD_COMPLIANCE_BUNDLE").read_text(encoding="utf-8"))


@cache
def declared_ambient() -> frozenset[str]:
    """The corpus's declared ambient constants (Article 2(a)2). A bundle without the key predates
    amendment row 3 and is refused — rebuild it; absence is not an empty declaration (Article 6)."""
    if "declared_ambient" not in bundle():
        pytest.fail("the bundle records no declared_ambient list; rebuild it with --ambient")
    return frozenset(bundle()["declared_ambient"])


@cache
def universe() -> NameUniverse:
    return NameUniverse.load(_env("SCMD_COMPLIANCE_NAMES"))


@cache
def views() -> tuple[RowView, ...]:
    return tuple(RowView(row=r["row"], name=r["name"], module=r["module"],
                         source_name=r["source_name"], target=r["target"], proof=r["proof"],
                         n_pointers=r["n_pointers"], opens=tuple(r["opens"]),
                         prefix_source=r["prefix_source"],
                         deps=None if r["deps"] is None else tuple(r["deps"]),
                         deps_boundary_digest=r["deps_boundary_digest"],
                         slots=None if r.get("slots") is None else tuple(r["slots"]),
                         syntax_spans=None if r.get("syntax_spans") is None else (
                             tuple(tuple(x) for x in r["syntax_spans"]["target"]),
                             tuple(tuple(x) for x in r["syntax_spans"]["proof"])))
                 for r in bundle()["rows"])


def _offenders(pairs: list[tuple[str, Any]]) -> str:
    return "; ".join(f"{n}: {x}" for n, x in pairs[:SHOW])


def test_the_bundle_is_a_shard_or_view_bundle():
    """Amendment row 7: this suite reads a SHARD (or view) bundle, which names its tokenizer. A
    database bundle goes to `test_database.py`. A bundle with no `kind` predates the row and is a
    shard bundle; every verdict below reads it exactly as before."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.corpus.compliance_bundle import refuse_kind
    assert bundle().get("kind", "shard") in ("shard", "view"), bundle().get("kind")
    assert refuse_kind(bundle()) is None, refuse_kind(bundle())


def test_the_bundle_is_built_from_the_frozen_subset():
    subset = json.loads(SUBSET.read_text(encoding="utf-8"))
    assert bundle()["subset_sha256"] == subset["sha256"], "bundle was built from another subset"
    assert bundle()["rows"], "the bundle has no rows"


def test_article1_no_constant_is_spelled_in_a_proof():
    bad = [(v.name, spelled_constants(v, universe(), declared_ambient()).proof[:3]) for v in views()]
    bad = [(n, s) for n, s in bad if s]
    assert not bad, (f"Article 1: {len(bad)} of {len(views())} rows spell a constant in the proof "
                     f"— {_offenders(bad)}")


def test_article1_no_constant_is_spelled_in_a_target():
    bad = [(v.name, spelled_constants(v, universe(), declared_ambient()).target[:3]) for v in views()]
    bad = [(n, s) for n, s in bad if s]
    assert not bad, (f"Article 1: {len(bad)} of {len(views())} rows spell a constant in the target "
                     f"— {_offenders(bad)}")


def test_article2_no_core_constant_is_spelled():
    """An Init/Std/Lean constant is not free unless the corpus DECLARES it ambient (row 3)."""
    from scmd.data.compliance import CORE_MODULES
    u = universe()

    def core(c: str) -> bool:
        return (u.module_of(c) or u.private_modules.get(c) or "").startswith(CORE_MODULES)

    bad = [(v.name, [c for _, c in spelled_constants(v, u, declared_ambient()).proof if core(c)][:3])
           for v in views()]
    bad = [(n, s) for n, s in bad if s]
    assert not bad, (f"Article 2: {len(bad)} of {len(views())} rows spell a CORE constant "
                     f"(ambient under the old rules) — {_offenders(bad)}")


def test_article2_the_subject_declares_its_ambient_constants():
    """Amendment row 3: a corpus's ambient constants are a DECLARED, exact-name list — an empty list
    is a declaration; a missing one is a refusal."""
    d = declared_ambient()
    bad = sorted(n for n in d if universe().module_of(n) is None
                 and n not in universe().private_modules)
    assert not bad, f"declared ambient entries that name no constant (a prefix?): {bad[:SHOW]}"


def test_article3_base_carries_every_written_constant():
    bad = [(v.name, base_misses(v, universe(), declared_ambient())[:3]) for v in views()]
    bad = [(n, m) for n, m in bad if m]
    assert not bad, (f"Article 3: {len(bad)} of {len(views())} rows write a constant BASE does "
                     f"not carry — {_offenders(bad)}")


def test_article4_locals_are_canonical():
    bad = [(v.name, noncanonical_locals(v)[:4]) for v in views()]
    bad = [(n, m) for n, m in bad if m]
    assert not bad, (f"Article 4: {len(bad)} of {len(views())} rows show non-canonical locals "
                     f"— {_offenders(bad)}")


def test_article5_deps_carry_their_boundary_digest():
    bad = [(v.name, "no digest") for v in views()
           if v.deps is not None and v.deps_boundary_digest is None]
    assert not bad, (f"Article 5: {len(bad)} rows were built from deps that record no boundary "
                     f"digest — {_offenders(bad)}")


def test_article6_no_row_without_a_deps_record():
    bad = [(v.name, "emitted without a deps record") for v in views() if missing_deps_record(v)]
    assert not bad, f"Article 6: {len(bad)} rows emitted with no deps record — {_offenders(bad)}"


def test_article9_duplicate_names_keep_positional_identity():
    rows_by_name: dict[str, list[int]] = {}
    for v in views():
        rows_by_name.setdefault(v.name, []).append(v.row)
    dup = [r for r in bundle()["rows"] if "duplicate_name" in r["classes"]]
    assert dup, "the subject shows no duplicate_name member"
    # Whether a name repeats is a fact about ONE corpus (`Real.b_pos` is two rows in v5b, one in v2);
    # Article 9 asks only that every row of it keeps its own ordinal.
    for r in dup:
        rows = rows_by_name[r["name"]]
        assert len(set(rows)) == len(rows), (r["name"], rows)


def _commented(stream: str) -> list[tuple[str, Any]]:
    found = [(v.name, getattr(comment_text(v), stream)[:2]) for v in views()]
    return [(n, c) for n, c in found if c]


def test_article13_no_comment_in_a_target():
    bad = _commented("target")
    assert not bad, (f"Article 13: {len(bad)} of {len(views())} rows show comment text in the "
                     f"target — {_offenders(bad)}")


def test_article13_no_comment_in_a_proof():
    bad = _commented("proof")
    assert not bad, (f"Article 13: {len(bad)} of {len(views())} rows show comment text in the "
                     f"proof — {_offenders(bad)}")


def test_article13_no_comment_in_a_slot():
    unread = [v.name for v in views() if v.slots is None]
    if unread:
        pytest.fail(f"the bundle records no slot text for {len(unread)} rows: rebuild it with "
                    "tools/corpus/compliance_bundle.py (amendment row 5). An unread stream is not "
                    "a comment-free one (Article 6).")
    bad = _commented("slots")
    assert not bad, (f"Article 13: {len(bad)} of {len(views())} rows show comment text in a slot "
                     f"— {_offenders(bad)}")


def test_article13_the_tokenizer_is_fit_to_comment_free_text():
    """Article 13(a)2: the text that chose the vocabulary passes the row check too, and the
    tokenizer's card certifies it."""
    from scmd.tok.artifacts import ARTIFACT_ROOT, CARD_FILE, artifact
    key = bundle().get("tokenizer_key")
    if not key:
        pytest.fail("the bundle records no tokenizer_key: rebuild it (amendment row 5)")
    if key == "cst2k":
        # corpus v5e's and v6's tokenizers are directory artifacts (`scmd/tok/cst/`), not registered
        # HF files, and both carry the key cst2k (`artifacts/cst2k`, `artifacts/cst2k_v6`): the card
        # is the committed one whose tokenizer_id is the tokenizer the view was built with
        tid = bundle().get("tokenizer_id")
        cards = [json.loads(p.read_text(encoding="utf-8"))
                 for p in sorted(ARTIFACT_ROOT.glob(f"*/{CARD_FILE}"))]
        hit = [c for c in cards if c.get("key") == key and c.get("tokenizer_id") == tid]
        assert hit, (f"no committed cst2k card has the tokenizer_id {str(tid)[:16]} the bundle's view "
                     "was built with")
        card = hit[0]
    else:
        card = json.loads(artifact(key).card_path.read_text(encoding="utf-8"))
    why = tokenizer_fit_violation(card)
    assert why is None, f"Article 13: tokenizer {key!r} — {why}"


def test_every_subset_class_is_represented_or_refused():
    """A member is either a row of the subject or listed absent — refused by the build is data."""
    subset = json.loads(SUBSET.read_text(encoding="utf-8"))
    present = {r["name"] for r in bundle()["rows"]}
    absent = set(bundle()["absent"])
    for cls, c in subset["classes"].items():
        names = {m["full_name"] for m in c["members"]}
        assert names <= present | absent, (cls, sorted(names - present - absent)[:SHOW])
