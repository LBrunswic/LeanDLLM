"""CREATE (or CHECK) the denoising-state database from `scmd.db.schema`. Idempotent-ish, by design.

    python tools/db/init_denoise_db.py --check            # scratch DB, run the DDL, drop it
    python tools/db/init_denoise_db.py --create           # the real one, from the host config
    python tools/db/init_denoise_db.py --create --tablespace /data/scmd/pg

NOT A GATED MEASUREMENT and not a migration tool. It creates a database that does not exist and
refuses one that does; there is no `--force`, because dropping a table holding a campaign's labels
is not something a flag should be able to do by accident.

WHY `--check` EXISTS SEPARATELY
───────────────────────────────
`scmd.db.schema` is pure text, so the unit tests can assert that every column is documented and
that the trajectory/state cycle is deferred — but not that Postgres will ACCEPT the result. Those
are different claims and only a server settles the second. `--check` builds a scratch database,
runs the DDL with `ON_ERROR_STOP`, and drops it, so the answer costs a few seconds and leaves
nothing behind.

THE TABLESPACE IS NOT COSMETIC. `/var/lib/postgresql` is on node1's root volume (2.8 TB free);
`/data` has 46 TB and is where every other generated artifact in this project lives. A million
states with their goal strings is tens of GB and grows with each campaign, so the default location
is the wrong one here. `--tablespace` needs a directory postgres owns, which needs root once.

It shells out to `psql` rather than importing a driver: creating a database is one-time
administration, `psql` is already installed, and making `scmd.db` importable without `psycopg` is
worth more than saving a subprocess.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config  # noqa: E402
from scmd.db import ddl, markdown  # noqa: E402
from scmd.db.schema import DOC_VERSION, TABLES, column_docs_rows  # noqa: E402

SCRATCH = "scmd_ddl_check"


def _psql(args: list[str], *, port: int, dbname: str = "postgres", as_postgres: bool = True,
          stdin: str | None = None) -> subprocess.CompletedProcess:
    cmd = ["sudo", "-n", "-u", "postgres"] if as_postgres else []
    cmd += ["psql", "-p", str(port), "-d", dbname, "-v", "ON_ERROR_STOP=1", "-q", *args]
    return subprocess.run(cmd, input=stdin, text=True, capture_output=True)


def _sql_text(port: int, dbname: str, sql: str, *, as_postgres: bool = True,
              tuples: bool = False) -> str:
    """`tuples=True` gives `-tA`: unaligned, header-free, which is the only form worth parsing."""
    flags = ["-tA"] if tuples else []
    r = _psql([*flags, "-f", "-"], port=port, dbname=dbname, as_postgres=as_postgres, stdin=sql)
    if r.returncode != 0:
        raise SystemExit(f"psql failed on {dbname}:\n{r.stderr.strip()}")
    return r.stdout


def _seed_doc_tables(port: int, dbname: str, *, meta: dict[str, str],
                     as_postgres: bool = True) -> None:
    """Write the `_`-tables. The database documents itself or a `psql` prompt is a guessing game."""
    def q(v: object) -> str:
        return "'" + str(v).replace("'", "''") + "'"

    rows = ",\n".join(
        f"({q(t)}, {q(c)}, {i}, {q(sql)}, {q(unit)}, {q(doc)}, {q(dfrom)})"
        for t, c, i, sql, unit, doc, dfrom in column_docs_rows())
    tabs = ",\n".join(f"({q(n)}, {i}, {q(tab.doc)})" for i, (n, tab) in enumerate(TABLES.items()))
    metas = ",\n".join(f"({q(k)}, {q(v)})" for k, v in meta.items())
    _sql_text(port, dbname,
              f"INSERT INTO _columns VALUES\n{rows};\n"
              f"INSERT INTO _tables VALUES\n{tabs};\n"
              f"INSERT INTO _meta VALUES\n{metas};\n", as_postgres=as_postgres)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true",
                   help="build a scratch database, run the DDL, drop it")
    g.add_argument("--create", action="store_true", help="create the real database")
    g.add_argument("--markdown", action="store_true", help="print doc/denoise-database.md")
    ap.add_argument("--tablespace", type=Path, default=None,
                    help="directory for a dedicated tablespace, e.g. /data/scmd/pg")
    a = ap.parse_args(argv)

    if a.markdown:
        print(markdown())
        return 0

    cfg = load_host_config()
    if not cfg.db.enabled:
        raise SystemExit(
            f"{cfg.name} declares no [db] block. This is deliberate — see `scmd.common.paths."
            "DbConfig` — so add one to its host TOML or run this on a host that has a server.")
    port, dbname = cfg.db.port, cfg.db.dbname
    sql = ";\n".join(ddl()) + ";"

    if a.check:
        _psql(["-c", f"DROP DATABASE IF EXISTS {SCRATCH}"], port=port)
        r = _psql(["-c", f"CREATE DATABASE {SCRATCH}"], port=port)
        if r.returncode != 0:
            raise SystemExit(f"could not create the scratch database:\n{r.stderr.strip()}")
        try:
            _sql_text(port, SCRATCH, sql)
            _seed_doc_tables(port, SCRATCH, meta={"doc_version": str(DOC_VERSION),
                                                  "scratch": "true"})
            n = _sql_text(port, SCRATCH, "SELECT count(*) FROM _columns;", tuples=True).strip()
            print(f"DDL accepted by the server: {len(ddl())} statements, "
                  f"{len(TABLES)} tables, {n} documented columns.")
        finally:
            _psql(["-c", f"DROP DATABASE IF EXISTS {SCRATCH}"], port=port)
        return 0

    exists = _sql_text(port, "postgres",
                       f"SELECT 1 FROM pg_database WHERE datname = '{dbname}';",
                       tuples=True).strip()
    if exists:
        raise SystemExit(
            f"{dbname} already exists on port {port}. This tool does not migrate and has no "
            "--force: dropping a table that holds a campaign's labels is not something a flag "
            "should be able to do. Drop it by hand if that is really what you want.")

    ts = ""
    if a.tablespace:
        name = "scmd_data"
        have = _sql_text(port, "postgres",
                         f"SELECT 1 FROM pg_tablespace WHERE spcname = '{name}';",
                         tuples=True).strip()
        if not have:
            a.tablespace.mkdir(parents=True, exist_ok=True)
            subprocess.run(["sudo", "-n", "chown", "postgres:postgres", str(a.tablespace)],
                           check=True)
            subprocess.run(["sudo", "-n", "chmod", "700", str(a.tablespace)], check=True)
            _sql_text(port, "postgres",
                      f"CREATE TABLESPACE {name} LOCATION '{a.tablespace}';")
        ts = f" TABLESPACE {name}"

    if not _sql_text(port, "postgres",
                     f"SELECT 1 FROM pg_roles WHERE rolname = '{cfg.db.user}';",
                     tuples=True).strip():
        _sql_text(port, "postgres", f"CREATE ROLE {cfg.db.user} LOGIN;")
    _sql_text(port, "postgres", f"CREATE DATABASE {dbname} OWNER {cfg.db.user}{ts};")
    # From here the OWNER connects, not postgres, so every object is owned by the user the
    # campaign will actually run as.
    _sql_text(port, dbname, sql, as_postgres=False)
    _seed_doc_tables(port, dbname, as_postgres=False, meta={
        "doc_version": str(DOC_VERSION),
        "created_by": "tools/db/init_denoise_db.py",
        "host": cfg.name,
        "schema_tables": ",".join(TABLES),
    })
    print(f"created {dbname} on port {port}{' in ' + str(a.tablespace) if ts else ''}: "
          f"{len(TABLES)} tables, {len(column_docs_rows())} documented columns.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
