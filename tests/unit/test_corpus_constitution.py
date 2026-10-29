"""`doc/corpus-constitution.md`'s enforcement map may not name a test that does not exist.

The constitution's own rule: an Article with no live test is not enforced, and saying otherwise is a
paragraph. A test named WITHOUT a `file.py::` qualifier is one this branch owns and must be defined
somewhere under `tests/`; a qualified name points at a test landed on another branch and is checked
only for being qualified, so the map can cite it before the merge.
"""
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DOC = REPO / "doc" / "corpus-constitution.md"


def _map_rows() -> list[str]:
    text = DOC.read_text(encoding="utf-8")
    section = text.split("## Enforcement map", 1)[1].split("\n## ", 1)[0]
    return [ln for ln in section.splitlines() if ln.startswith("| ") and "---" not in ln][1:]


def test_every_unqualified_test_in_the_enforcement_map_exists():
    defined = set()
    for p in (REPO / "tests").rglob("test_*.py"):
        defined.update(re.findall(r"^def (test_\w+)", p.read_text(encoding="utf-8"), re.M))
    missing = []
    for row in _map_rows():
        for name in re.findall(r"(?<!::)`(test_\w+)`", row):
            if name not in defined:
                missing.append(name)
    assert not missing, f"the enforcement map names tests that do not exist: {missing}"


def test_every_article_has_a_map_row():
    arts = {ln.split("|")[1].strip().split()[0] for ln in _map_rows()}
    assert {str(i) for i in range(1, 14)} <= arts, sorted(arts)


def test_every_article_test_the_constitution_names_exists_or_is_marked_planned():
    """An Article's (c) clause names its tests. A name that does not exist must say `planned` (or
    `withdrawn`, for one an amendment removed), and a name marked `planned` that now exists must drop
    the word — either mismatch misstates what is enforced. A test of another repository is written
    `repo:path::name` and is not checked here."""
    text = DOC.read_text(encoding="utf-8")
    defined = set()
    for p in (REPO / "tests").rglob("test_*.py"):
        defined.update(re.findall(r"^def (test_\w+)", p.read_text(encoding="utf-8"), re.M))
    unmarked, stale = [], []
    for m in re.finditer(r"(planned |withdrawn )?`(test_article\w+)`", text):
        if m.group(1) == "withdrawn ":
            if m.group(2) in defined:
                stale.append(m.group(2))        # a withdrawn test must not linger in the suite
            continue
        planned, name = bool(m.group(1)), m.group(2)
        if name not in defined and not planned:
            unmarked.append(name)
        if name in defined and planned:
            stale.append(name)
    assert not unmarked, f"named as if live but not defined: {unmarked}"
    assert not stale, f"marked planned but now defined: {stale}"


def _nc_rows() -> list[str]:
    text = DOC.read_text(encoding="utf-8")
    section = text.split("## Negative controls", 1)[1].split("\n## ", 1)[0]
    return [ln for ln in section.splitlines() if ln.startswith("| NC-")]


def test_every_negative_control_names_only_mapped_articles():
    """Amendment row 7: a control that turns an Article red must name an Article the map carries."""
    mapped = {ln.split("|")[1].strip().split()[0] for ln in _map_rows()}
    bad = []
    for ln in _nc_rows():
        for art in re.findall(r"Articles? ([\d, ]+)", ln.split("|")[3]):
            for a in re.findall(r"\d+", art):
                if a not in mapped:
                    bad.append((ln.split("|")[1].strip(), a))
    assert _nc_rows() and not bad, bad


def test_articles_1_2_5_and_13_each_have_a_database_row_and_a_view_row():
    """Row 7(iii)/(v): Articles 1, 2, 5 and 13 hold at two levels, so each has a corpus (database) row
    and a view row in the enforcement map."""
    rows = {tuple(ln.split("|")[1].strip().split()[:2]) for ln in _map_rows()}
    missing = [(a, lvl) for a in ("1", "2", "5", "13") for lvl in ("database", "view") if (a, lvl) not in rows]
    assert not missing, missing
