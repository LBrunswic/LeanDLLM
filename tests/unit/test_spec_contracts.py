"""`spec/SCMDContracts.lean` stays tied to the tree: every tag it carries still resolves.

WHY THIS EXISTS
───────────────
The Lean file declares the module contracts, and `doc/module-contracts.md` explains them. Both
are worthless the day they describe code that has moved. Each clause's tags name the function,
test, `gates.toml` key, report measurement or call order that enforces it. This module
re-resolves every one of them. It also compares every mirrored constant with
`scmd.common.schemas` and checks that the generated register is current. A refactor that moves an
enforcement point turns this red, instead of leaving a stale contract behind.

It is hermetic: no Lean, no network, no other repository. `unit` tier. The Lean file itself is
elaborated by `tests/integration/test_int_lean_spec_contracts.py`, through M1's REPL session,
because only M1 may spawn Lean.

Every check is also run against a copy of the spec or the doc with exactly one defect planted, and
must fail on it. That is the constitution's Article 10: a guard is proven by making it fail.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO / "tools"))

import spec_contracts as sc  # noqa: E402

SPEC_TEXT = sc.SPEC.read_text(encoding="utf-8")
DOC_TEXT = sc.DOC.read_text(encoding="utf-8")
REGISTER_TEXT = sc.REGISTER.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def ctx() -> sc.Context:
    return sc.Context()


@pytest.fixture(scope="module")
def spec() -> sc.Spec:
    return sc.parse(SPEC_TEXT)


def _problems(*, spec_text: str = SPEC_TEXT, doc_text: str = DOC_TEXT,
              register: str | None = None, toolchain: str | None = None) -> list[str]:
    return sc.problems(spec_text, ctx=sc.Context(doc_text=doc_text), register_text=register,
                       toolchain_text=toolchain)


# ══ the spec as committed ═════════════════════════════════════════════════════════════════════════
def test_every_tag_resolves_and_the_register_is_current(ctx):
    probs = sc.problems(SPEC_TEXT, ctx=ctx, register_text=REGISTER_TEXT)
    assert probs == [], "\n".join(probs)


def test_no_finding_has_been_fixed_without_the_register_moving(ctx):
    stale = sc.stale_findings(ctx)
    assert stale == [], "\n".join(stale)


def test_the_spec_is_not_vacuous(spec):
    """Floors, so that a parser that silently stops matching cannot turn the whole module green."""
    assert len(spec.clauses) >= 90, len(spec.clauses)
    assert len(spec.theorems) >= 60, len(spec.theorems)
    assert sum(1 for d in spec.theorems if d.values("headline")) >= 20
    assert {d.clause.split(".")[1] for d in spec.clauses} == set(sc.AREAS)
    assert sc.REQUIRED_MIRRORS <= {v for d in spec.mirrors() for v in d.values("mirror")}


def test_the_toolchain_pin_is_the_projects():
    from scmd.common.schemas import PINNED_LEAN_TOOLCHAIN
    assert sc.TOOLCHAIN.read_text(encoding="utf-8").strip() == PINNED_LEAN_TOOLCHAIN


def test_every_freshness_probe_names_a_finding_the_register_defines(ctx):
    assert set(sc.FRESHNESS) <= set(ctx.findings)


# ══ the lexer ═════════════════════════════════════════════════════════════════════════════════════
def test_the_lexer_ignores_comments_strings_and_char_literals_but_not_code():
    text = ('namespace SCMD\n'
            '-- sorry in a line comment\n'
            '/- a block /- nested, with sorry -/ still a comment -/\n'
            'def s : String := "sorry"\n'
            "def c : Char := '-'\n"
            "def h' : Nat := 1\n"
            'end SCMD\n')
    code, docs = sc.lex(text)
    assert "sorry" not in code and docs == []
    assert "def h' : Nat := 1" in code
    planted = text.replace("def h' : Nat := 1", "theorem x : False := sorry")
    assert any("forbidden `sorry`" in p for p in _problems(spec_text=planted))


def test_tags_on_a_docstring_that_is_no_declarations_are_refused():
    planted = SPEC_TEXT.replace(
        "structure Versioned (α : Type) where\n  major : Nat",
        "structure Versioned (α : Type) where\n  /-- @clause MC.COM.99 -/\n  major : Nat", 1)
    assert planted != SPEC_TEXT
    assert any("belongs to no declaration" in p for p in _problems(spec_text=planted))


# ══ negative controls: each check fires on its planted defect ════════════════════════════════════
#: name -> (mutation of the spec, text the resulting problem must contain)
def _swap(old: str, new: str):
    return lambda s: s.replace(old, new, 1)


_LIFECYCLE = "resolve_device < check_shard_vocab_contract < acquire < build_provenance < open_run"
_COM05 = ('@clause MC.COM.05\n'
          '@prose plan/P1-lean/objective.md "Nothing else in the repo may spawn one"\n'
          '@prose scmd/lean/__init__.py "Owns every lake/lean/repl subprocess" -/')
#: Row 7's clause was the spec's one `@planned` clause until the row was adopted on `corpus/v5d-view`
#: (2026-10-01). The control now plants both tags on that clause.
_ROW7 = "@clause MC.SRC.11"

SPEC_CONTROLS = {
    "sorry": (
        _swap("theorem hyp_implies_full",
              "theorem planted : False := sorry\n\ntheorem hyp_implies_full"),
        "forbidden `sorry`"),
    "native_decide": (
        _swap("lt + kMax * lp = 5248 := by decide", "lt + kMax * lp = 5248 := by native_decide"),
        "forbidden `native_decide`"),
    "an axiom": (
        _swap("namespace Common\n", "namespace Common\n\naxiom planted : False\n"),
        "forbidden `axiom`"),
    "a # command": (
        _swap("end Common\n", "#check Common.lt\n\nend Common\n"),
        "a `#` command"),
    "a moved constant": (
        _swap("def lt : Nat := 128", "def lt : Nat := 129"),
        "`lt` is 129 here and 128"),
    "a dropped mirror": (
        _swap("/-- @mirror scmd.common.schemas.LT -/\n", ""),
        "no longer mirrored: scmd.common.schemas.LT"),
    "a renamed symbol": (
        _swap("schemas.py::require_schema", "schemas.py::require_schemata"),
        "`require_schemata` is not defined"),
    "a missing file": (
        _swap("@enforced scmd/data/build.py::sufficiency_violations\n@gate",
              "@enforced scmd/data/built.py::sufficiency_violations\n@gate"),
        "no file `scmd/data/built.py`"),
    "an unknown gate path": (
        _swap("@gate S3.thresholds.gold_oracle_min\n@measured",
              "@gate S3.thresholds.gold_oracle_mn\n@measured"),
        "is not a path in config/gates.toml"),
    "an unknown measurement": (
        _swap("::model.k_axis_params", "::model.k_axis_param"),
        "is not a measurement"),
    "an unknown gap": (
        _swap("@gap GAP-TOK-001", "@gap GAP-TOK-999"),
        "is in no gap ledger"),
    "an unknown finding": (
        _swap("@violated CF-31", "@violated CF-99"),
        "`CF-99` is not in doc/module-contracts.md"),
    "a missing prose phrase": (
        _swap('"ADDITIVE-ONLY within a major"', '"ADDITIVE-ONLY within every major"'),
        "does not say"),
    "an untagged clause": (
        _swap(_COM05, "@clause MC.COM.05 -/"),
        "carries no status tag"),
    "a duplicated clause id": (
        _swap("@clause MC.COM.02", "@clause MC.COM.01"),
        "is declared twice"),
    "a malformed clause id": (
        _swap("@clause MC.COM.02", "@clause MC.XYZ.02"),
        "is not `MC.<AREA>.<NN>`"),
    "an unknown tag": (
        _swap("@clause MC.COM.02", "@clause MC.COM.02\n@guaranteed yes"),
        "unknown tag `@guaranteed`"),
    "a reversed call order": (
        _swap(_LIFECYCLE, "resolve_device < acquire < check_shard_vocab_contract"
                          " < build_provenance < open_run"),
        "does not precede"),
    "a conditional first call": (
        _swap(_LIFECYCLE, "acquire < build_provenance < open_run"),
        "is conditional"),
    "planned and enforced at once": (
        _swap(_ROW7, _ROW7 + "\n@planned row 7\n@enforced scmd/common/ids.py::corpus_id"),
        "a planned clause cannot also be enforced"),
    "a malformed branch tag": (
        _swap("doc/corpus-constitution.md state=live\n@see CF-32",
              "doc/corpus-constitution.md state=merged\n@see CF-32"),
        "`@branch` reads"),
}


@pytest.mark.parametrize("name", sorted(SPEC_CONTROLS))
def test_each_spec_check_fires_on_its_planted_defect(name):
    mutate, expect = SPEC_CONTROLS[name]
    planted = mutate(SPEC_TEXT)
    assert planted != SPEC_TEXT, f"control {name!r} planted nothing: its anchor text moved"
    probs = _problems(spec_text=planted)
    assert any(expect in p for p in probs), f"{name}: no problem mentions {expect!r}: {probs}"


def test_a_stale_register_is_caught():
    stale = REGISTER_TEXT.replace("| **total** |", "| **all** |", 1)
    assert stale != REGISTER_TEXT
    assert any("is stale" in p for p in _problems(register=stale))


def test_a_wrong_toolchain_pin_is_caught():
    assert any("spec/lean-toolchain" in p
               for p in _problems(toolchain="leanprover/lean4:v4.33.1\n"))


def test_a_finding_no_clause_cites_is_caught_unless_its_row_says_so():
    # An id the register does not define: a planted row under a real id would be shadowed by it.
    row = "| CF-98 | test | a planted finding | — | read | none |\n"
    doc = DOC_TEXT.replace("| CF-33 |", row + "| CF-33 |", 1)
    assert doc != DOC_TEXT
    assert any("CF-98 is cited by no clause" in p for p in _problems(doc_text=doc))
    exempt = doc.replace("a planted finding", "a planted finding (no clause)", 1)
    assert not any("CF-98" in p for p in _problems(doc_text=exempt))


def test_a_theorem_the_doc_invents_or_omits_is_caught():
    invented = DOC_TEXT.replace("| `vocab_contract_iff` |", "| `vocab_contract_iff_v2` |", 1)
    assert invented != DOC_TEXT
    probs = _problems(doc_text=invented)
    assert any("`vocab_contract_iff_v2`, which is no theorem" in p for p in probs)
    assert any("headline theorem `vocab_contract_iff` is missing" in p for p in probs)


def test_the_freshness_probes_fire_when_their_findings_are_fixed(tmp_path):
    """A tree where both mechanically checkable findings are fixed: both probes must say so."""
    (tmp_path / "scmd" / "train").mkdir(parents=True)
    (tmp_path / "scmd" / "tok").mkdir(parents=True)
    (tmp_path / "scmd" / "train" / "run.py").write_text(
        'MATCHED_FIELDS = ("seed", "dropout_dec")\n', encoding="utf-8")
    (tmp_path / "scmd" / "tok" / "align.py").write_text("import re\n", encoding="utf-8")
    stale = sc.stale_findings(sc.Context(repo=tmp_path, doc_text=DOC_TEXT))
    assert len(stale) == len(sc.FRESHNESS) == 2, stale
    assert any(s.startswith("CF-09 appears fixed") for s in stale)
    assert any(s.startswith("CF-13 appears fixed") for s in stale)
