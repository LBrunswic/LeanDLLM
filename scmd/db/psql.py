"""`psql` as the driver: literal quoting, COPY-text encoding, and a scratch database.

WHY A SUBPROCESS AND NOT `psycopg`. `psycopg` is not in the `scmd` environment, and nothing this
package does needs a round trip per row: bulk writes are `\\copy … FROM` a file either way, and a
driver would buy an import-time dependency for what is a handful of statements per load. So every
write here is a script handed to `psql -1 -v ON_ERROR_STOP=1` — one transaction, all or nothing —
and every read is `-tA` text.

COPY TEXT FORMAT is the encoding. A field escapes backslash, tab, newline and carriage return;
`\\N` is NULL; a `bytea` travels as `\\\\x<hex>` (the backslash itself escaped). `tsv_field` is the
one definition and a unit test round-trips it, because a declaration name with a tab in it would
otherwise shift every column after it by one and the load would still "succeed".
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any, Sequence

_ESC = str.maketrans({"\\": "\\\\", "\t": "\\t", "\n": "\\n", "\r": "\\r"})


def q(v: object) -> str:
    """An SQL string literal. For the few values a script inlines; bulk data goes through COPY."""
    return "'" + str(v).replace("'", "''") + "'"


def tsv_field(v: Any) -> str:
    """One COPY-text field. `None` is NULL, `bytes` is `bytea`, `bool` is `t`/`f`, a list is a
    Postgres array literal of its (escaped) elements."""
    if v is None:
        return "\\N"
    if isinstance(v, bool):
        return "t" if v else "f"
    if isinstance(v, (bytes, bytearray, memoryview)):
        return "\\\\x" + bytes(v).hex()
    if isinstance(v, (list, tuple)):
        inner = ",".join('"' + str(x).replace("\\", "\\\\").replace('"', '\\"') + '"' for x in v)
        return ("{" + inner + "}").translate(_ESC)
    return str(v).translate(_ESC)


def tsv_line(values: Sequence[Any]) -> str:
    return "\t".join(tsv_field(v) for v in values) + "\n"


def psql(args: list[str], *, port: int, dbname: str = "postgres", as_postgres: bool = False,
         stdin: str | None = None, host: str | None = None,
         user: str | None = None) -> subprocess.CompletedProcess:
    """`as_postgres` runs as the cluster superuser via `sudo -n` — creating and dropping databases
    only. Everything that touches data runs as the database OWNER, so every object it creates is
    owned by the user a campaign actually runs as."""
    cmd = ["sudo", "-n", "-u", "postgres"] if as_postgres else []
    cmd += ["psql", "-p", str(port), "-d", dbname, "-v", "ON_ERROR_STOP=1", "-q"]
    if host and not as_postgres:
        cmd += ["-h", host]
    if user and not as_postgres:
        cmd += ["-U", user]
    cmd += args
    return subprocess.run(cmd, input=stdin, text=True, capture_output=True)


class PsqlError(RuntimeError):
    pass


def sql_text(port: int, dbname: str, sql: str, *, as_postgres: bool = False,
             tuples: bool = False, single_transaction: bool = False) -> str:
    """Run `sql` from stdin. `tuples=True` gives `-tA` — unaligned, header-free, parseable."""
    flags = (["-tA"] if tuples else []) + (["-1"] if single_transaction else [])
    r = psql([*flags, "-f", "-"], port=port, dbname=dbname, as_postgres=as_postgres, stdin=sql)
    if r.returncode != 0:
        raise PsqlError(f"psql failed on {dbname}:\n{r.stderr.strip()}")
    return r.stdout


def run_script(port: int, dbname: str, script: Path, *, tuples: bool = True) -> str:
    """A script FILE, in ONE transaction (`-1`). `\\copy` inside it reads client-side files, which
    is why a file and not stdin: a script arriving on stdin cannot also `\\copy … FROM STDIN`."""
    flags = (["-tA"] if tuples else []) + ["-1", "-f", str(script)]
    r = psql(flags, port=port, dbname=dbname)
    if r.returncode != 0:
        raise PsqlError(f"psql script {script.name} failed on {dbname} (rolled back):\n"
                        f"{r.stderr.strip()}")
    return r.stdout


def exists(port: int, dbname: str) -> bool:
    return bool(sql_text(port, "postgres",
                         f"SELECT 1 FROM pg_database WHERE datname = {q(dbname)};",
                         as_postgres=True, tuples=True).strip())


class scratch_db:  # noqa: N801 — used as a function: `with scratch_db(...) as name:`
    """A throwaway database carrying the real DDL, owned by `owner`, dropped on exit however the
    block exits. `seed(port, name)` fills the doc tables. What `--check` and every `--self-test`
    run against, so a test of the SQL is a test of the SQL the real database runs.

    A class rather than `@contextlib.contextmanager`: the decorator's wrapper carries contextlib's
    code object under this module's name, which `test_cli_names_resolve` reads as an unresolvable
    global — the reason `scmd.pm.jobs` and `scmd.lean.corpus` avoid it too."""

    def __init__(self, port: int, name: str, *, owner: str, ddl: Sequence[str],
                 seed: Any = None) -> None:
        self.port, self.name, self.owner, self.ddl, self.seed = port, name, owner, ddl, seed

    def __enter__(self) -> str:
        psql(["-c", f"DROP DATABASE IF EXISTS {self.name}"], port=self.port, as_postgres=True)
        r = psql(["-c", f"CREATE DATABASE {self.name} OWNER {self.owner}"], port=self.port,
                 as_postgres=True)
        if r.returncode != 0:
            raise PsqlError(f"could not create scratch database {self.name}:\n{r.stderr.strip()}")
        try:
            sql_text(self.port, self.name, ";\n".join(self.ddl) + ";")
            if self.seed is not None:
                self.seed(self.port, self.name)
        except BaseException:
            self._drop()
            raise
        return self.name

    def __exit__(self, *exc: Any) -> None:
        self._drop()

    def _drop(self) -> None:
        psql(["-c", f"DROP DATABASE IF EXISTS {self.name}"], port=self.port, as_postgres=True)
