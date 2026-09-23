"""The corpus mirror's SOURCE side: open an atlas-bearing shard, verify it against its own bytes, and
stream it as COPY text. Pure stdlib — `sqlite3`, no Postgres — so every refusal is unit-testable.

WHY `atlas.sqlite` AND NOT THE ARRAYS. The joined per-row columns (atlas + `metrics.u16` + the
duplicate-name and split columns) are built INLINE in `tools/corpus/shard_metrics.py:main` and no
function yields them; `atlas.sqlite`'s `rows` table is the only committed artifact that holds the
join. It is also the one that carries its own witness (`_meta.join`: 698,736 exact, 0 mismatches on
corpus_v5b). Reading it is safe because nothing about it is TRUSTED: every check below is against
the shard's own bytes, and a failure refuses the whole load before a single row reaches the server.

THE CHECKS, each a `MirrorRefused`:
  1. `_meta.corpus_id` is the manifest's `corpus_id` — else this atlas describes another corpus.
  2. `sha256(decls.txt)` is `_meta.decls_sha256` — the manifest does not carry it, so it is computed.
  3. `rows` holds exactly `manifest.n_examples` rows, and `decls.txt` exactly that many lines.
  4. `rows`' column SET is `scmd.data.corpus_db.exported_columns()` — the mirror table is generated
     from that list, and a column it has never heard of has no documentation and no type.
  5. EVERY row: `row == i` and `decl == decls.txt[i]`. All 698,736 are checked because checking all
     of them is as cheap as streaming them, and a join that cannot be checked is a guess.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TextIO

from scmd.common.ids import sha256_file
from scmd.db.psql import tsv_line


class MirrorRefused(ValueError):
    """The atlas and the shard disagree. The shard is right; nothing is loaded."""


@dataclass(frozen=True)
class MirrorSource:
    shard: Path
    corpus_id: str
    n_rows: int
    decls_sha256: str
    manifest: dict[str, Any]
    atlas_meta: dict[str, Any]
    #: `rows`' columns in the order the mirror writes them (the schema's order, not sqlite's).
    columns: tuple[str, ...]

    @property
    def shard_name(self) -> str:
        return self.shard.name


def _meta_value(v: str) -> Any:
    try:
        return json.loads(v)
    except (TypeError, ValueError):
        return v


def _decls(shard: Path) -> list[str]:
    return [ln for ln in (shard / "decls.txt").read_text(encoding="utf-8").splitlines() if ln]


def open_source(shard: Path) -> MirrorSource:
    """Checks 1–4. Check 5 runs while streaming, in `write_rows_tsv`."""
    from scmd.data.corpus_db import exported_columns

    shard = Path(shard)
    atlas = shard / "atlas.sqlite"
    if not atlas.is_file():
        raise MirrorRefused(f"{shard.name} has no atlas.sqlite. Only an atlas-bearing shard can be "
                            "mirrored — `tools/corpus/shard_metrics.py --atlas … --export sqlite` "
                            "writes one.")
    manifest = json.loads((shard / "manifest.json").read_text(encoding="utf-8"))
    cid, n = str(manifest["corpus_id"]), int(manifest["n_examples"])
    con = sqlite3.connect(f"file:{atlas}?mode=ro", uri=True)
    try:
        meta = {k: _meta_value(v) for k, v in con.execute("SELECT key, value FROM _meta")}
        have = [r[1] for r in con.execute("PRAGMA table_info(rows)")]
        (n_atlas,) = con.execute("SELECT count(*) FROM rows").fetchone()
    finally:
        con.close()
    if str(meta.get("corpus_id")) != cid:
        raise MirrorRefused(f"atlas.sqlite describes corpus {str(meta.get('corpus_id'))[:16]} and "
                            f"the shard's manifest says {cid[:16]}.")
    dsha = sha256_file(shard / "decls.txt")
    if str(meta.get("decls_sha256")) != dsha:
        raise MirrorRefused(f"decls.txt hashes to {dsha[:16]} and the atlas was written over "
                            f"{str(meta.get('decls_sha256'))[:16]} — a different row order.")
    n_decls = len(_decls(shard))
    if not (n_atlas == n == n_decls):
        raise MirrorRefused(f"row counts disagree: atlas {n_atlas}, manifest {n}, "
                            f"decls.txt {n_decls}.")
    want = exported_columns()
    extra, missing = sorted(set(have) - set(want)), sorted(set(want) - set(have))
    if extra or missing:
        raise MirrorRefused(f"atlas.sqlite's columns are not the export's: unknown {extra}, "
                            f"missing {missing}. The mirror table is generated from "
                            "scmd.data.corpus_db.exported_columns().")
    return MirrorSource(shard=shard, corpus_id=cid, n_rows=n, decls_sha256=dsha,
                        manifest=manifest, atlas_meta=meta, columns=tuple(want))


def write_rows_tsv(src: MirrorSource, out: TextIO) -> int:
    """Stream `rows` as COPY text, `corpus_id` first, in `src.columns` order. Check 5 per row."""
    decls = _decls(src.shard)
    cols = ", ".join(f'"{c}"' for c in src.columns)
    i_row, i_decl = src.columns.index("row"), src.columns.index("decl")
    con = sqlite3.connect(f"file:{src.shard / 'atlas.sqlite'}?mode=ro", uri=True)
    n = 0
    try:
        for rec in con.execute(f'SELECT {cols} FROM rows ORDER BY "row"'):
            if rec[i_row] != n or rec[i_decl] != decls[n]:
                raise MirrorRefused(
                    f"row {n}: atlas has (row={rec[i_row]}, decl={rec[i_decl]!r}) and decls.txt "
                    f"has {decls[n]!r}. The join witness is wrong for this row; nothing is loaded.")
            out.write(tsv_line((src.corpus_id, *rec)))
            n += 1
    finally:
        con.close()
    if n != src.n_rows:
        raise MirrorRefused(f"streamed {n} rows, expected {src.n_rows}")
    return n


def write_lookup_tsv(src: MirrorSource, out: TextIO) -> int:
    con = sqlite3.connect(f"file:{src.shard / 'atlas.sqlite'}?mode=ro", uri=True)
    n = 0
    try:
        for col, code, value in con.execute(
                "SELECT column_name, code, value FROM _lookup ORDER BY 1, 2"):
            out.write(tsv_line((src.corpus_id, col, code, value)))
            n += 1
    finally:
        con.close()
    return n


def write_synthetic_shard(shard: Path, n: int, *, corpus_id: str = "synthetic-mirror") -> Path:
    """A tiny atlas-bearing shard with every exported column — the fixture the unit tests and
    `load_corpus_mirror.py --self-test` share, so neither depends on `/data`. Names include a tab
    and a backslash on purpose: COPY text escaping is exactly what a real name would break."""
    from scmd.data.corpus_db import exported_columns

    shard = Path(shard)
    shard.mkdir(parents=True, exist_ok=True)
    names = [f"Syn.decl_{i}" for i in range(n)]
    if n > 2:
        names[1], names[2] = "Syn.has\ttab", "Syn.has\\backslash"
    (shard / "decls.txt").write_text("\n".join(names) + "\n", encoding="utf-8")
    (shard / "manifest.json").write_text(json.dumps(
        {"corpus_id": corpus_id, "n_examples": n, "geometry": {"ly": 384}}), encoding="utf-8")
    cols = exported_columns()
    con = sqlite3.connect(shard / "atlas.sqlite")
    try:
        defs = ", ".join(f'"{c}" {"TEXT" if c == "decl" or c.endswith("_s") else "INTEGER"}'
                         for c in cols)
        con.execute(f"CREATE TABLE rows ({defs})")
        for i, nm in enumerate(names):
            vals = [i if c == "row" else nm if c == "decl" else f"{c}#{i % 3}"
                    if c.endswith("_s") else (i % 5) - 1 for c in cols]
            con.execute(f"INSERT INTO rows VALUES ({', '.join('?' * len(cols))})", vals)
        con.execute("CREATE TABLE _meta (key TEXT PRIMARY KEY, value TEXT)")
        con.executemany("INSERT INTO _meta VALUES (?, ?)", [
            ("corpus_id", corpus_id), ("decls_sha256", sha256_file(shard / "decls.txt")),
            ("join", json.dumps({"mode": "synthetic"}))])
        con.execute("CREATE TABLE _lookup (column_name TEXT, code INTEGER, value TEXT)")
        con.executemany("INSERT INTO _lookup VALUES (?, ?, ?)",
                        [("library", 0, "mathlib"), ("library", 1, "syn\tlib")])
        con.commit()
    finally:
        con.close()
    return shard
