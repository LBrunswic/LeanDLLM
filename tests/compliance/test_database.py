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
                                  database_views, reference_violations, unreferenced_constants,
                                  unreferenced_occurrences)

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


def unrecorded(b: dict[str, Any]) -> list[tuple[str, str, str]]:
    """Each constant spelled outside every reference span whose position is in NO recorded gap's
    shape (`scmd.data.compliance.UNRECORDED_SHAPES`), as `(row, part, token)`: a defect nobody has
    recorded. A recorded shape names its gap; it does not excuse the hit."""
    uni = database_name_universe(b)
    amb = frozenset(b.get("declared_ambient") or ())
    return [(v.name, h.part, h.token) for v in database_views(b)
            for h in unreferenced_occurrences(v, uni, amb) if h.gap is None]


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


def test_database_every_constant_spelled_outside_a_reference_is_a_recorded_gap():
    bad = unrecorded(bundle())
    assert not bad, (f"{len(bad)} constants spelled outside every reference span, in no recorded gap's "
                     f"shape: {bad[:SHOW]}")


def _subject_database_id() -> str | None:
    """The subject bundle's `database_id`, read at collection for the condition below (None when no
    subject is set: the tests then fail on the missing subject, Article 10)."""
    v = os.environ.get("SCMD_COMPLIANCE_DATABASE_BUNDLE")
    try:
        return json.loads(Path(v).read_text(encoding="utf-8")).get("database_id") if v else None
    except (OSError, ValueError):
        return None


#: The databases on which GAP-M2-036/037/038's hits were MEASURED on the compliance subset. The
#: v5e Phase B release (build 5, `0b031c70…`, scmd-bench 1ca1aef) carries scmd-bench 4c7f449's
#: syntax-provenance occurrences: the same subset rows (`Polynomial.homogenize_monomial_of_lt`,
#: `PowerSeries.derivative_subst`, `SkewMonoidAlgebra.support_update`) spell nothing outside a
#: reference there (measured 2026-10-06), so on that subject the check is ASSERTED, not expected
#: to fail.
GAP_036_DATABASES = frozenset({"cdba51ab8e0c2090cd36ec9b3305cef8925db19ae52e7afcfbb873fc599f4144"})


@pytest.mark.xfail(condition=_subject_database_id() in GAP_036_DATABASES, strict=True, reason=(
    "GAP-M2-036: Lean records no reference for an aesop rule name, a simp discharger's argument, the "
    "type of `(by tac : T)` or `‹T›`, a pattern's type ascription, or a `first` alternative it never ran; "
    "GAP-M2-037: "
    "the render puts a notation's span on its shortest token, so `HasMFDerivAt[` reads as a name; "
    "GAP-M2-038: an auto-parameter's tactic in a statement is unspanned. On the compliance subset "
    "these are 4 hits in 3 rows (cdba51ab); the view refuses such rows (`spelled_outside_reference`)."))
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
