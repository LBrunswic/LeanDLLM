"""The corpus database documents itself, and the documentation cannot drift from the writer."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from scmd.data import atlas, corpus_db as cdb

REPO = Path(__file__).resolve().parents[2]
DOC = REPO / "doc" / "corpus-database.md"


def test_every_exported_column_is_documented_and_no_documented_column_is_invented():
    ex = cdb.exported_columns()
    assert len(ex) == len(set(ex))
    assert [c for c in ex if c not in cdb.COLUMN_DOCS] == []
    assert [c for c in cdb.COLUMN_DOCS if c not in ex] == []


def test_every_documented_column_belongs_to_a_declared_group_and_says_what_minus_one_means():
    groups = {g for g, _ in cdb.GROUPS}
    for name, c in cdb.COLUMN_DOCS.items():
        assert c.group in groups, name
        assert c.doc.strip(), name
        assert c.unit in {"index", "text", "code", "bool", "dict", "count", "tokens", "chars",
                          "bytes"}, (name, c.unit)


def test_the_code_tables_are_atlas_own_not_copies():
    assert cdb.CODES["role"] is atlas.ROLES
    assert cdb.CODES["subject_kind"] is atlas.SUBJECT_KIND
    assert cdb.CODES["charge_basis"] is atlas.CHARGE_BASIS
    for name, c in cdb.COLUMN_DOCS.items():
        if c.unit in ("code", "bool"):
            assert name in cdb.CODES, name


def test_the_committed_markdown_is_the_generated_one():
    assert DOC.read_text(encoding="utf-8") == cdb.markdown() + "\n", (
        "doc/corpus-database.md is generated: run "
        "`python -c 'from scmd.data.corpus_db import markdown; print(markdown())' "
        "> doc/corpus-database.md`")


def _db(tmp_path: Path, extra: tuple[str, ...] = ()) -> sqlite3.Connection:
    cols = [*cdb.exported_columns(), *extra]
    con = sqlite3.connect(tmp_path / "t.sqlite")
    decl = ", ".join(f'"{c}" {"TEXT" if c == "decl" or c.endswith("_s") else "INTEGER"}'
                     for c in cols)
    con.execute(f"CREATE TABLE rows ({decl})")
    vals = []
    for i in range(3):
        v = []
        for c in cols:
            if c == "decl":
                v.append(f"Foo.bar{i}")
            elif c == "library_s":
                v.append("mathlib")
            elif c.endswith("_s"):
                v.append("x")
            elif c == "role":
                v.append(2)
            else:
                v.append(i % 2)
        vals.append(v)
    con.executemany(f"INSERT INTO rows VALUES ({', '.join('?' * len(cols))})", vals)
    return con


def test_the_written_database_documents_every_column_and_decodes_every_code(tmp_path):
    con = _db(tmp_path)
    cols = [(r[1], r[2]) for r in con.execute("PRAGMA table_info(rows)")]
    tables = {k: ["a", "b"] for k in cdb.DICT_COLUMNS}
    cdb.write_doc_tables(con, columns=cols, tables=tables, meta={"corpus_id": "abc"})
    documented = {r[0] for r in con.execute("SELECT name FROM _columns")}
    assert documented == {n for n, _ in cols}
    assert con.execute("SELECT label FROM _codes WHERE column_name='role' AND code=2").fetchone()[0] \
        == atlas.ROLES[2]
    assert con.execute("SELECT value FROM _lookup WHERE column_name='theory' AND code=1").fetchone() \
        == ("b",)
    assert con.execute("SELECT value FROM _meta WHERE key='corpus_id'").fetchone() == ("abc",)
    row = con.execute("SELECT role_label, split_file_label FROM rows_labeled LIMIT 1").fetchone()
    assert row[0] == atlas.ROLES[2] and row[1] == "train"
    assert con.execute("SELECT COUNT(*) FROM rows_labeled").fetchone() == (3,)


def test_every_worked_example_runs(tmp_path):
    con = _db(tmp_path)
    cdb.write_doc_tables(con, columns=[(r[1], r[2]) for r in con.execute("PRAGMA table_info(rows)")],
                         tables={k: ["a", "b"] for k in cdb.DICT_COLUMNS}, meta={})
    for title, q in con.execute("SELECT title, query FROM _examples").fetchall():
        con.execute(q).fetchall()


def test_an_undocumented_column_is_refused_not_written_blank(tmp_path):
    con = _db(tmp_path, extra=("surprise",))
    with pytest.raises(ValueError, match="surprise"):
        cdb.write_doc_tables(con, columns=[(r[1], r[2]) for r in con.execute("PRAGMA table_info(rows)")],
                             tables={}, meta={})
