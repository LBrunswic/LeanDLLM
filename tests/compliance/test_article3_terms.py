"""Article 3's TERM half — the kernel's references against what a corpus row presents.

The subject is two artifacts: a compliance bundle (as in `test_constitution.py`) and the kernel-term
report scmd-bench-v2 writes for the same frozen subset (`python -m scmdb terms`, format
`scmdb-terms/1`):

    SCMD_COMPLIANCE_BUNDLE=… SCMD_COMPLIANCE_TERMS=/data/scmd-bench/reports/mathlib-compliance.terms.json \
    SCMD_TIERS=unit,measure python -m pytest -q tests/compliance/test_article3_terms.py

The report's references are the elaborator's (`.ilean`, `source_named`) and the kernel's
(`statement`/`proof`), so nothing here parses Lean. Rows are joined to report records by
`(module, name)` — unique inside one module's environment, which the join asserts; never by name
alone (Article 9).

What is ASSERTED and what is only REPORTED follows the Articles' own state:
- the source half, exact: every premise-role constant the elaborator saw the proof or statement name
  is in the row's BASE (the lexer-based `base_misses` is its lower bound);
- the term half is reported, not asserted: the maintainer decided (amendment row 4, 2026-09-26) that
  depth 1 is what the source WRITES, so term references beyond the named ones are recorded surplus a
  view MAY present, never a compliance failure.
"""
from __future__ import annotations

import json
import os
from collections import Counter
from functools import cache
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.measure

SUBSET = Path(__file__).resolve().parents[1] / "fixtures" / "compliance_subset.json"
SHOW = 5
#: Roles whose source-only occurrences are LABELS, not references: a structure-instance field label
#: records a projection usage while the term uses the constructor; a match pattern records a
#: constructor the term compiles to a recursor (scmd-bench-v2 terms report, 2026-09-25: 941 + 55 of
#: 2,563 source-only occurrences on the subset).
LABEL_ROLES = frozenset({"projection", "constructor"})


def _env(key: str) -> Path:
    v = os.environ.get(key)
    if not v:
        pytest.fail(f"{key} is not set: Article 3's term half has no subject (a failure, not a skip)")
    p = Path(v)
    if not p.is_file():
        pytest.fail(f"{key}={p} does not exist")
    return p


@cache
def terms() -> dict[str, Any]:
    return json.loads(_env("SCMD_COMPLIANCE_TERMS").read_text(encoding="utf-8"))


@cache
def bundle() -> dict[str, Any]:
    return json.loads(_env("SCMD_COMPLIANCE_BUNDLE").read_text(encoding="utf-8"))


@cache
def records() -> dict[tuple[str, str], dict[str, Any]]:
    out: dict[tuple[str, str], dict[str, Any]] = {}
    for d in terms()["decls"]:
        k = (d["module"], d["name"])
        assert k not in out, f"(module, name) is not unique in the terms report: {k}"
        out[k] = d
    return out


def _subject() -> dict[str, Any]:
    """The subject bundle's kind and tokenizer, read at collection for the conditions below (an empty
    dict when no subject is set: the tests then fail on the missing subject, Article 10)."""
    v = os.environ.get("SCMD_COMPLIANCE_BUNDLE")
    try:
        b = json.loads(Path(v).read_text(encoding="utf-8")) if v else {}
    except (OSError, ValueError):
        return {}
    return {"kind": b.get("kind"), "tokenizer_key": b.get("tokenizer_key")}


#: A corpus v5e VIEW (kind `view`, tokenizer cst2k). Its BASE is not amendment row 3's depth-1 set,
#: by the v5e rulings, so the assertions below that equate the two are expected to fail on it, each
#: under its GAP id (`reports/gaps/S43e.json`); on every other subject they are asserted as before.
V5E_VIEW = _subject() == {"kind": "view", "tokenizer_key": "cst2k"}
GAP_044 = ("GAP-M2-044: a v5e example's BASE is its write set, its popularity-matched distractors and "
           "cutoff_v1's symmetric 64-row context (settled 2026-10-04), not amendment row 3's depth-1 "
           "set: a constant the statement names beyond those 64 rows is read as an unanchored index "
           "token (design §4). On the compliance subset, 19 of 102 joined rows name such vocabulary.")
GAP_045 = ("GAP-M2-045: the terms report counts as a named premise (a) a constructor of an inductive "
           "Prop named as a case alternative (`| inl h =>`, `| refl =>`), which the v5e database and "
           "D6 read as a LABEL, never a reference, and (b) an instance the declaration's SECTION names "
           "(`named_in_scope`), which is in no text a v5e view serves. On the compliance subset: 3 rows "
           "of (a) and 1 of (b); none is a proof-text reference missing from BASE.")


def _const(i: int) -> tuple[str, str, str]:
    name, role, module = terms()["constants"][str(i)]
    return name, role, module


def _joined() -> list[tuple[dict[str, Any], dict[str, Any]]]:
    rec = records()
    return [(r, rec[(r["module"], r["name"])]) for r in bundle()["rows"]
            if (r["module"], r["name"]) in rec]


def test_the_terms_report_is_for_the_frozen_subset_and_constitutional():
    subset = json.loads(SUBSET.read_text(encoding="utf-8"))
    meta = terms()["meta"]
    assert meta["format"] == "scmdb-terms/1", meta["format"]
    assert meta["subset_sha256"] == subset["sha256"], "terms report built from another subset"
    assert meta["constitutional"] is True, "the term database declares ambient constants (Article 2)"
    assert _joined(), "no bundle row joins a terms record"


#: A `premise` (a theorem) is what a proof cites. The other non-label roles are mostly the VOCABULARY
#: statements are written in (`Algebra`, `CommSemiring`) — part of the depth-1 boundary since
#: amendment row 3, so asserted too, in their own test so the two failures read apart.
ASSERTED_ROLES = frozenset({"premise"})
VOCABULARY_ROLES = frozenset({"class", "definition", "inductive", "instance", "axiom", "recursor",
                              "quot"})


@cache
def declared_ambient() -> frozenset[str]:
    if "declared_ambient" not in bundle():
        pytest.fail("the bundle records no declared_ambient list; rebuild it with --ambient")
    return frozenset(bundle()["declared_ambient"])


def _named_missing(row: dict[str, Any], rec: dict[str, Any], roles) -> list[str]:
    have = set(row["deps"] or ())
    return sorted({_const(i)[0] for i in rec["source_named"] + rec["named_in_scope"]
                   if _const(i)[1] in roles and _const(i)[0] not in have
                   and _const(i)[0] not in declared_ambient() and _const(i)[0] != row["name"]})


@pytest.mark.xfail(condition=V5E_VIEW, strict=True, reason=GAP_044)
def test_article3_named_vocabulary_is_in_base(record_property):
    """Amendment row 3: the vocabulary a row's text names is depth 1 — in BASE or declared ambient."""
    per_role: Counter = Counter()
    bad = []
    for row, rec in _joined():
        miss = _named_missing(row, rec, VOCABULARY_ROLES)
        if miss:
            bad.append((row["name"], miss[:3]))
        for n in miss:
            per_role[next(r for i in rec["source_named"] + rec["named_in_scope"]
                          for nm, r, _ in [_const(i)] if nm == n)] += 1
    record_property("art3_named_vocabulary_missing", json.dumps(dict(per_role), sort_keys=True))
    assert not bad, (f"Article 3: {len(bad)} of {len(_joined())} rows name vocabulary in neither BASE "
                     f"nor A, by role {dict(per_role)} — "
                     + "; ".join(f"{n}: {m}" for n, m in bad[:SHOW]))


@pytest.mark.xfail(condition=V5E_VIEW, strict=True, reason=GAP_045)
def test_article3_every_named_premise_is_in_base():
    """Source half, exact: every theorem the elaborator saw the row name is in BASE."""
    bad = []
    for row, rec in _joined():
        miss = _named_missing(row, rec, ASSERTED_ROLES)
        if miss:
            bad.append((row["name"], miss[:3]))
    assert not bad, (f"Article 3: {len(bad)} of {len(_joined())} rows name a constant BASE does not "
                     f"carry (elaborator-resolved) — " + "; ".join(f"{n}: {m}" for n, m in bad[:SHOW]))


def test_article3_term_boundary_coverage_is_reported(record_property):
    """Term half, REPORTED: the share of term references BASE carries, by role. Never a gate: the
    surplus is recorded, not mandatory (amendment row 4)."""
    have_by_role, all_by_role = Counter(), Counter()
    for row, rec in _joined():
        have = set(row["deps"] or ())
        for i in set(rec["statement"]) | set(rec["proof"]):
            name, role, _ = _const(i)
            all_by_role[role] += 1
            have_by_role[role] += name in have
    cov = {r: round(have_by_role[r] / n, 4) for r, n in all_by_role.items()}
    record_property("art3_term_coverage_by_role", json.dumps(cov, sort_keys=True))
    print("Article 3 term coverage by role:", json.dumps(cov, sort_keys=True))
    assert all_by_role, "no term references joined"


@pytest.mark.xfail(condition=V5E_VIEW, strict=True, reason=GAP_045)
def test_article3_source_only_references_are_labels_or_boundary():
    """Article 3(a)2 as amended (row 2): a source reference absent from the term is either a LABEL
    (projection or constructor role) or a boundary constant in its own right — never silently
    dropped. Here: every source-only THEOREM must be in BASE (other roles: see ASSERTED_ROLES)."""
    bad = []
    for row, rec in _joined():
        have = set(row["deps"] or ())
        miss = sorted({_const(i)[0] for i in rec["source_only"]
                       if _const(i)[1] in ASSERTED_ROLES and _const(i)[0] not in have
                       and _const(i)[0] not in declared_ambient()})
        if miss:
            bad.append((row["name"], miss[:3]))
    assert not bad, (f"Article 3: {len(bad)} rows name a constant their term does not use and BASE "
                     f"does not carry — " + "; ".join(f"{n}: {m}" for n, m in bad[:SHOW]))
