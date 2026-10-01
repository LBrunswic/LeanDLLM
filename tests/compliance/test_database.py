"""Is a DATABASE compliant with `doc/corpus-constitution.md`? Amendment row 7's corpus-level Articles.

The SUBJECT is a database bundle (`tools/corpus/compliance_bundle.py --database`): the compliance
subset's rows as a scmdb/4 database stores them, as text with reference spans. Point the suite at one:

    SCMD_COMPLIANCE_DATABASE_BUNDLE=<bundle.json> SCMD_TIERS=unit,measure \
        python -m pytest -q tests/compliance/test_database.py

`measure` tier. With no subject the suite FAILS, which is Article 10's point: a compliance run that
silently had no subject is the failure it exists to prevent. The same checks run over the committed
mini bundle, and over each negative control's mutation of it, in
`tests/unit/test_compliance_database.py`.
"""
from __future__ import annotations

import json
import os
import sys
from functools import cache
from pathlib import Path
from typing import Any

import pytest

from scmd.data.compliance import (CANONICAL_LOCAL, comment_spans, database_name_universe,
                                  database_views, reference_violations, unreferenced_constants)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.corpus.compliance_bundle import refuse_kind  # noqa: E402

pytestmark = pytest.mark.measure
SHOW = 5


@cache
def bundle() -> dict[str, Any]:
    v = os.environ.get("SCMD_COMPLIANCE_DATABASE_BUNDLE")
    if not v:
        pytest.fail("SCMD_COMPLIANCE_DATABASE_BUNDLE is not set: the database suite has no subject "
                    "(a failure, not a skip — Article 10)")
    p = Path(v)
    if not p.is_file():
        pytest.fail(f"SCMD_COMPLIANCE_DATABASE_BUNDLE={p} does not exist")
    return json.loads(p.read_text(encoding="utf-8"))


def names_its_database(b: dict[str, Any]) -> list[str]:
    why = refuse_kind(b)
    bad = [why] if why else []
    if b.get("kind") != "database":
        bad.append(f"the bundle's kind is {b.get('kind')!r}, not 'database'")
    return bad


def span_violations(b: dict[str, Any]) -> list[tuple[str, str]]:
    out = []
    for v in database_views(b):
        for part, text, refs in (("target", v.target, v.target_refs), ("proof", v.proof, v.proof_refs)):
            out += [(v.name, f"{part}: {m}") for m in reference_violations(text, refs or ())]
    return out


def spelled_outside_references(b: dict[str, Any]) -> list[tuple[str, Any]]:
    uni = database_name_universe(b)
    amb = frozenset(b.get("declared_ambient") or ())
    out = []
    for v in database_views(b):
        s = unreferenced_constants(v, uni, amb)
        out += [(v.name, x) for x in s.target + s.proof]
    return out


def comment_rows(b: dict[str, Any]) -> list[str]:
    return [r["name"] for r in b["rows"]
            if any(comment_spans(t) for t in (r.get("target") or "", r.get("proof") or ""))]


def noncanonical(b: dict[str, Any]) -> list[tuple[str, str]]:
    return [(r["name"], x) for r in b["rows"] for x in r.get("locals") or ()
            if not CANONICAL_LOCAL.match(x) and "_scmdb" not in x]


def test_database_names_its_database():
    assert not names_its_database(bundle()), names_its_database(bundle())


def test_database_reference_spans_are_well_formed():
    bad = span_violations(bundle())
    assert not bad, f"{len(bad)} span violations: {bad[:SHOW]}"


def test_database_no_constant_is_spelled_outside_a_reference():
    bad = spelled_outside_references(bundle())
    assert not bad, f"{len(bad)} constants spelled outside every reference span: {bad[:SHOW]}"


def test_database_text_has_no_comment():
    bad = comment_rows(bundle())
    assert not bad, f"{len(bad)} rows carry comment text: {bad[:SHOW]}"


def test_database_declares_its_ambient_constants():
    assert "declared_ambient" in bundle(), "the bundle records no declared ambient list (Article 6)"


def test_database_locals_are_canonical():
    bad = noncanonical(bundle())
    assert not bad, f"{len(bad)} non-canonical locals: {bad[:SHOW]}"
