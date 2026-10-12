"""The corpus mirror's source side: every refusal fires, and COPY text survives a hostile name.

No Postgres here — `scmd.db.mirror` is stdlib `sqlite3` and the checks all run before a server is
involved. That the server ACCEPTS the COPY text is `tools/db/load_corpus_mirror.py --self-test`'s
claim, against a scratch database carrying the real DDL.
"""

from __future__ import annotations

import io
import json
import sqlite3

import pytest

from scmd.db import mirror as M
from scmd.db import schema as S
from scmd.db.psql import tsv_field, tsv_line

pytestmark = pytest.mark.cpu_int


def _shard(tmp_path, n=6):
    return M.write_synthetic_shard(tmp_path / "shard", n, corpus_id="cid-test")


def _unescape(field: str) -> str:
    """COPY text's decoder, for the round trip — the inverse of `tsv_field` on a plain string."""
    out, i = [], 0
    while i < len(field):
        c = field[i]
        if c == "\\" and i + 1 < len(field):
            nxt = field[i + 1]
            out.append({"t": "\t", "n": "\n", "r": "\r", "\\": "\\"}[nxt])
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


@pytest.mark.parametrize("s", ["plain", "tab\there", "new\nline", "back\\slash", "cr\rx", "\\t"])
def test_copy_text_round_trips_every_escaped_character(s):
    enc = tsv_field(s)
    assert "\t" not in enc and "\n" not in enc
    assert _unescape(enc) == s


def test_copy_text_nulls_bools_and_bytea():
    assert tsv_field(None) == "\\N"
    assert tsv_field(True) == "t" and tsv_field(False) == "f"
    assert tsv_field(b"\x00\xff") == "\\\\x00ff"
    assert tsv_line([1, None, "a"]) == "1\t\\N\ta\n"


def test_a_clean_synthetic_shard_opens_and_streams_every_row(tmp_path):
    src = M.open_source(_shard(tmp_path))
    assert src.corpus_id == "cid-test" and src.n_rows == 6
    buf = io.StringIO()
    assert M.write_rows_tsv(src, buf) == 6
    lines = buf.getvalue().splitlines()
    assert len(lines) == 6
    first = lines[1].split("\t")
    assert first[0] == "cid-test" and _unescape(first[2]) == "Syn.has\ttab"
    assert all(len(ln.split("\t")) == len(src.columns) + 1 for ln in lines)


def test_the_mirror_columns_are_exactly_the_schema_columns(tmp_path):
    """The TSV's column order is the table's, so a COPY with an explicit list cannot misalign."""
    src = M.open_source(_shard(tmp_path))
    table = [c for c in S.TABLES["corpus_row"].cols if c != "corpus_id"]
    assert list(src.columns) == table


def test_refuses_a_shard_with_no_atlas(tmp_path):
    shard = _shard(tmp_path)
    (shard / "atlas.sqlite").unlink()
    with pytest.raises(M.MirrorRefused, match="no atlas.sqlite"):
        M.open_source(shard)


def test_refuses_a_corpus_id_mismatch(tmp_path):
    shard = _shard(tmp_path)
    man = json.loads((shard / "manifest.json").read_text())
    man["corpus_id"] = "some-other-corpus"
    (shard / "manifest.json").write_text(json.dumps(man))
    with pytest.raises(M.MirrorRefused, match="describes corpus"):
        M.open_source(shard)


def test_refuses_a_decls_hash_mismatch(tmp_path):
    shard = _shard(tmp_path)
    (shard / "decls.txt").write_text((shard / "decls.txt").read_text() + "Extra.decl\n")
    with pytest.raises(M.MirrorRefused, match="hashes to"):
        M.open_source(shard)


def test_refuses_a_row_count_mismatch(tmp_path):
    shard = _shard(tmp_path)
    man = json.loads((shard / "manifest.json").read_text())
    man["n_examples"] = 99
    (shard / "manifest.json").write_text(json.dumps(man))
    with pytest.raises(M.MirrorRefused, match="row counts disagree"):
        M.open_source(shard)


def test_refuses_an_unknown_column(tmp_path):
    shard = _shard(tmp_path)
    con = sqlite3.connect(shard / "atlas.sqlite")
    con.execute("ALTER TABLE rows ADD COLUMN surprise INTEGER")
    con.commit()
    con.close()
    with pytest.raises(M.MirrorRefused, match="surprise"):
        M.open_source(shard)


def test_refuses_ONE_row_whose_name_disagrees_with_decls(tmp_path):
    """The witness is checked on every row, not sampled — one bad row refuses the whole load."""
    shard = _shard(tmp_path)
    con = sqlite3.connect(shard / "atlas.sqlite")
    con.execute("UPDATE rows SET decl = 'Wrong.name' WHERE \"row\" = 4")
    con.commit()
    con.close()
    src = M.open_source(shard)
    with pytest.raises(M.MirrorRefused, match="row 4"):
        M.write_rows_tsv(src, io.StringIO())


def test_every_corpus_row_column_is_typed_and_documented():
    """`corpus_db`'s undocumented-column refusal, carried into the generated mirror table."""
    from scmd.data.corpus_db import COLUMN_DOCS, exported_columns
    cols = S.TABLES["corpus_row"].cols
    assert set(cols) == {"corpus_id", *exported_columns()}
    for name, col in cols.items():
        assert col.sql and col.doc, name
        if name in COLUMN_DOCS:
            assert col.doc.startswith(COLUMN_DOCS[name].doc)


def test_an_exported_column_with_no_documentation_is_a_schema_error(monkeypatch):
    from scmd.data import corpus_db
    monkeypatch.setattr(corpus_db, "exported_columns",
                        lambda: ["row", "decl", "a_column_nobody_documented"])
    with pytest.raises(S.SchemaError, match="documented nowhere"):
        S._corpus_row_table()


def test_a_run_must_name_a_mirrored_corpus():
    assert "REFERENCES corpus" in S.TABLES["denoise_run"].cols["corpus_id"].sql
