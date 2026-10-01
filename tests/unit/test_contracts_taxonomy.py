"""`spec/contracts-taxonomy.toml` organises every clause of `spec/SCMDContracts.lean`, and stays in
step with it.

WHY THIS EXISTS
───────────────
The sidecar records, for each clause, the maintainer's three questions and one more:
  * scope: what the clause is about;
  * type: what kind of constraint it is;
  * class: boilerplate, intent-carrying or structural;
  * conformance: which kind of `violated` it is.
A taxonomy that silently misses a clause, or files one under a value no reader knows, organises
nothing. This test holds five things:
  * every clause has exactly one row;
  * every value is from its vocabulary;
  * no judged conformance contradicts the spec's own tags;
  * the generated page is current;
  * the derived depth means what the page says it means.

It is hermetic: no Lean, no network. `unit` tier. Every check also runs against a copy with
exactly one defect planted, and must fail on it. That is the constitution's Article 10: a guard is
proven by making it fail.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO / "tools"))

import contracts_taxonomy as ct  # noqa: E402
import spec_contracts as sc  # noqa: E402

TAX_TEXT = ct.TAXONOMY.read_text(encoding="utf-8")
SPEC_TEXT = sc.SPEC.read_text(encoding="utf-8")


# ══ the sidecar as committed ══════════════════════════════════════════════════════════════════════
def test_every_clause_has_one_well_formed_row_and_the_page_is_current():
    probs = ct.problems(page_text=ct.PAGE.read_text(encoding="utf-8"))
    assert probs == [], "\n".join(probs)


def test_every_class_is_used_so_the_rule_still_separates_something():
    classes = {row["class"] for row in ct.load()["clause"].values()}
    assert classes == set(ct.CLASSES)


# ══ each check fails on its planted defect ════════════════════════════════════════════════════════
def _row(cid: str) -> str:
    m = re.search(r'\[clause\."%s"\]\n(?:(?!\[clause).*\n)*' % re.escape(cid), TAX_TEXT)
    assert m, cid
    return m.group(0)


_ROW = _row("MC.COM.01")
_VIOLATED_ROW = _row("MC.SRC.08")          # tagged @violated CF-04 in the spec
_EXTERNAL_ROW = _row("MC.SRC.02")          # tagged @upstream in the spec


def _set(row: str, key: str, value: str) -> str:
    """`row` with its `key = …` line replaced, whatever the line held before."""
    return re.sub(r"^%s = .*$" % key, lambda _: f"{key} = {value}", row, count=1, flags=re.M)


PLANTED = {
    "a clause with no row": (TAX_TEXT.replace(_ROW, ""), "has no taxonomy row"),
    "a row for no clause": (TAX_TEXT + _ROW.replace("MC.COM.01", "MC.COM.99"),
                            "declares no such clause"),
    "a scope outside the vocabulary": (
        TAX_TEXT.replace(_ROW, _set(_ROW, "scope", '"module"')),
        "outside its vocabulary"),
    "a type outside the vocabulary": (
        TAX_TEXT.replace(_ROW, _set(_ROW, "type", '["version", "runtime"]')),
        "outside its vocabulary"),
    "an empty type list": (
        TAX_TEXT.replace(_ROW, _set(_ROW, "type", "[]")),
        "at least one value"),
    "also repeating the primary class": (
        TAX_TEXT.replace(_ROW, _set(_ROW, "also", '["boilerplate"]')),
        "repeats the primary class"),
    "an empty why": (
        TAX_TEXT.replace(_ROW, _set(_ROW, "why", '" "')),
        "must say something"),
    "a missing key": (
        TAX_TEXT.replace(_ROW, re.sub(r"^mode = .*\n", "", _ROW, flags=re.M)), "keys must be"),
    "holds on a clause the spec tags @violated": (
        TAX_TEXT.replace(_VIOLATED_ROW, _set(_VIOLATED_ROW, "conformance", '["holds"]')),
        "cannot be `holds`"),
    "a violation the spec does not tag": (
        TAX_TEXT.replace(_ROW, _set(_ROW, "conformance", '["defect"]')),
        "does not tag @violated"),
    "external without an @upstream or @branch tag": (
        TAX_TEXT.replace(_ROW, _set(_ROW, "conformance", '["external"]')),
        "needs an @upstream or @branch"),
    "a dispute that is not a list of reasons": (
        TAX_TEXT.replace(_ROW, _ROW.rstrip("\n") + '\ndisputes = ""\n'),
        "must be a list of non-empty reasons"),
    "an as-is clause the spec does not tag @violated": (
        TAX_TEXT.replace(_EXTERNAL_ROW, _set(_EXTERNAL_ROW, "mode", '"as-is"')),
        "must tag it @violated"),
    "the wrong schema": (TAX_TEXT.replace("schema = 1", "schema = 2"), "schema must be 1"),
    "a TOML syntax error": (TAX_TEXT + "\n[clause.\n", "toml:"),
}


@pytest.mark.parametrize("name", sorted(PLANTED))
def test_each_check_fires_on_its_planted_defect(name):
    text, needle = PLANTED[name]
    assert text != TAX_TEXT, f"the plant for {name!r} changed nothing"
    probs = ct.problems(text)
    assert any(needle in p for p in probs), f"{name}: expected {needle!r} in {probs}"


def test_a_stale_page_is_caught():
    assert any("is stale" in p for p in ct.problems(page_text="# not the page\n"))


# ══ the derived depth ═════════════════════════════════════════════════════════════════════════════
_MINI_SPEC = '''namespace SCMD
namespace Demo
/-- A type and nothing else.
@clause MC.COM.01
@prose plan/P1-lean/objective.md "Nothing else in the repo may spawn one" -/
inductive Kind
  | a | b

/-- A Prop no theorem touches.
@clause MC.COM.02
@prose plan/P1-lean/objective.md "Nothing else in the repo may spawn one" -/
def Lonely (n : Nat) : Prop := n = n

/-- A Prop a plain lemma proves.
@clause MC.COM.03
@prose plan/P1-lean/objective.md "Nothing else in the repo may spawn one" -/
def Proved (n : Nat) : Prop := 0 ≤ n

theorem proved_all (n : Nat) : Proved n := Nat.zero_le n

/-- A Prop reached only through a helper, by a headline theorem.
@clause MC.COM.04
@prose plan/P1-lean/objective.md "Nothing else in the repo may spawn one" -/
def Wrapped (n : Nat) : Prop := n < n + 1

def Helper (n : Nat) : Prop := Wrapped n

/-- It has content.
@headline -/
theorem helper_all (n : Nat) : Helper n := Nat.lt_succ_self n

/-- A Prop a theorem serves without naming it.
@clause MC.COM.05
@prose plan/P1-lean/objective.md "Nothing else in the repo may spawn one" -/
structure Served (n : Nat) : Prop where
  ok : True

/-- @serves MC.COM.05 -/
theorem unrelated (n : Nat) : n = n := rfl
end Demo
end SCMD
'''


def test_depth_distinguishes_a_type_a_restatement_a_lemma_and_a_headline():
    got = {cid: lv for cid, (lv, _) in ct.depth(sc.parse(_MINI_SPEC)).items()}
    assert got == {"MC.COM.01": "P0", "MC.COM.02": "P1", "MC.COM.03": "P2",
                   "MC.COM.04": "P3", "MC.COM.05": "P2"}


def test_evidence_falls_back_to_code_only_when_nothing_executable_is_cited():
    spec = sc.parse(SPEC_TEXT)
    by_id = {d.clause: d for d in spec.clauses}
    assert ct.evidence(by_id["MC.TOK.05"]) == "code only"      # cites tokenizer_id, no test
    assert ct.evidence(by_id["MC.TRN.05"]) == "test + gate + order"
    assert ct.evidence(by_id["MC.SRC.02"]) == "external"


# ══ the measured import graph ═════════════════════════════════════════════════════════════════════
def test_the_import_graph_tells_module_level_from_lazy_imports(tmp_path):
    pkg = tmp_path / "scmd"
    for sub in ("a", "b", "c"):
        (pkg / sub).mkdir(parents=True)
        (pkg / sub / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "a" / "m.py").write_text(
        "from scmd.b import x\n"
        "import scmd.a.other\n"
        "def f():\n"
        "    from scmd.c import y\n"
        "    return y\n", encoding="utf-8")
    edges = ct.import_graph(pkg)
    assert set(edges) == {("a", "b"), ("a", "c")}
    assert edges[("a", "b")] == {"top": ["scmd/a/m.py:1"], "lazy": []}
    assert edges[("a", "c")] == {"top": [], "lazy": ["scmd/a/m.py:4"]}
