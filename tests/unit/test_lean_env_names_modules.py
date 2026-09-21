"""What `env-names` imports for a source, and what it refuses to.

TWO DEFECTS ARE PINNED HERE, both measured on the corpus_v3 sweep of 2026-08-13/14 and both fixed by
the same change.

**The table held one file's closure.** `_lib_modules` returned `[Foo]` whenever `Foo.lean` existed
beside the `Foo/` tree, on lake's convention that the root file imports the library. Most root files
do not. `scmd.lean.deps.resolve` answers `None` for a token absent from the `NameUniverse`, so a
name missing from the table is a LOST dependency and not an ambient one — silently, into
`deps.jsonl`. Over the 46 tables the sweep had written, 12,985 of 55,431 declarations (23.4%)
belonged to modules absent from their own source's table; `leanbridge`'s root file is
`import LeanBridge.Example` and its table has 379,233 `Mathlib.*` rows and zero `LeanBridge.*` rows.

**`import Mathlib` beside the source broke 17 of 79 sources.** 11 have no mathlib in their workspace
(`unknown module prefix 'Mathlib'`); 6 collide with it on a backported declaration (`import PFR`
after `import Mathlib`). Both then land in Lean's empty-environment fallback.

Importing every module of the source, and only those, fixes both: a source file can only cite names
in its own import closure, so the union over its modules is a provable superset of what any of its
files can name — mathlib names included, arriving with their true `Mathlib.*` module tag.

The third thing pinned here is that **a missing root olean is not damage**. hawkrobe/linglib's
lakefile is ``lean_lib Linglib where globs := #[.submodules `Linglib]``, and `.submodules` builds
the tree and never the root module: after a clean `lake build Linglib` (6,648 jobs, exit 0, measured
2026-08-14) `Linglib.lean` exists and `Linglib.olean` does not, by design. The root must therefore
be a CANDIDATE that the olean filter may drop, and the drop must not be reported as a partial build.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import pytest

from scmd.lean import ambient as ambient_mod
from scmd.lean import cli as cli_mod
from scmd.lean.cli import _lib_modules, cmd_env_names
from scmd.lean.repl import ReplResult, ReplSession


@dataclass
class _Src:
    package_root: str
    subdir: str = "Foo"
    name: str = "foo"

    @property
    def module_root(self) -> Path:
        return Path(self.package_root) / self.subdir


def _tree(tmp_path: Path, *, root_file: bool, leaves: tuple[str, ...],
          built: tuple[str, ...] | None = None) -> _Src:
    """A workspace: `leaves` are dotted module names whose `.lean` exists; `built` get an `.olean`.

    `built=None` means "everything named in `leaves`, plus the root if it has a file" — the ordinary
    fully-built case.
    """
    src = _Src(package_root=str(tmp_path))
    if root_file:
        (tmp_path / f"{src.subdir}.lean").write_text("-- root\n", encoding="utf-8")
    for mod in leaves:
        p = tmp_path / (mod.replace(".", "/") + ".lean")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("-- leaf\n", encoding="utf-8")
    if built is None:
        built = (*leaves, *((src.subdir,) if root_file else ()))
    lib = tmp_path / ".lake" / "build" / "lib" / "lean"
    lib.mkdir(parents=True, exist_ok=True)
    for mod in built:
        o = lib / (mod.replace(".", "/") + ".olean")
        o.parent.mkdir(parents=True, exist_ok=True)
        o.write_bytes(b"\x00")
    return src


# ══ _lib_modules ═════════════════════════════════════════════════════════════════════════════════
def test_the_root_module_and_every_leaf_are_returned_together(tmp_path):
    """The defect, stated as a test: a root file must not REPLACE the tree.

    `BET.lean` imports 3 of its 16 modules and comments out 12, so a root-only list is 3/16ths of
    the library's names — and the 13 that are missing resolve to `None`, i.e. vanish.
    """
    src = _tree(tmp_path, root_file=True, leaves=("Foo.Bar", "Foo.Bar.Baz", "Foo.Qux"))

    assert _lib_modules(src) == ["Foo", "Foo.Bar", "Foo.Bar.Baz", "Foo.Qux"]


def test_an_intermediate_file_beside_its_own_directory_is_one_module(tmp_path):
    """`Foo/Bar.lean` beside `Foo/Bar/` is itself importable and is emitted once, not twice."""
    src = _tree(tmp_path, root_file=False, leaves=("Foo.Bar", "Foo.Bar.Baz"))

    assert _lib_modules(src) == ["Foo.Bar", "Foo.Bar.Baz"]


def test_a_source_with_no_root_file_still_returns_its_tree(tmp_path):
    src = _tree(tmp_path, root_file=False, leaves=("Foo.A", "Foo.B"))

    assert _lib_modules(src) == ["Foo.A", "Foo.B"]
    assert "Foo" not in _lib_modules(src), "no `Foo.lean`, so `Foo` is not a nameable module"


def test_a_root_file_with_no_tree_is_the_whole_list(tmp_path):
    src = _tree(tmp_path, root_file=True, leaves=())

    assert _lib_modules(src) == ["Foo"]


def test_a_source_with_neither_root_file_nor_tree_is_empty(tmp_path):
    assert _lib_modules(_Src(package_root=str(tmp_path))) == []


# ══ the command ══════════════════════════════════════════════════════════════════════════════════
class _FakeSession(ReplSession):
    """The real `ReplSession`, with only the process replaced.

    `import_mathlib` — the code that composes the header, which is what these tests read — is the
    real method. A hand-written stand-in would test a copy of the thing under test.
    """

    last: _FakeSession | None = None

    def __init__(self, paths=None):  # noqa: D107 - test double
        self.sent: list[dict] = []
        self._base_env = None
        _FakeSession.last = self

    def __enter__(self) -> _FakeSession:
        return self

    def __exit__(self, *exc: object) -> bool:
        return False

    def send(self, payload, *, timeout_s=None):  # type: ignore[override]
        self.sent.append(dict(payload))
        return ReplResult(True, raw={"env": 1, "messages": []}, elapsed_s=0.0)

    @property
    def header(self) -> str:
        return self.sent[0]["cmd"]


@pytest.fixture
def harness(tmp_path, monkeypatch):
    """`run(src) -> (rc, header|None, stderr)` for `cmd_env_names`, with no Lean and no host config.

    Everything outside the module-selection logic is stubbed: the host config, the source selection,
    the session's process and the dump. What is NOT stubbed is `_lib_modules`, `unbuilt_modules`,
    the call site's filter, `ReplSession.import_mathlib`, or `NameUniverse` — those are the code
    under test. The universe is REAL and loads the rows `_dump` wrote, because the own-module
    refusal reads it and a stand-in would test a copy of the predicate rather than the predicate.

    `rows` defaults to one row under the source's own module, which is what a healthy dump produces.
    Pass rows attributed elsewhere to get the empty-environment case.
    """
    out = tmp_path / "names.tsv"
    state: dict[str, list[tuple[str, str, str]]] = {"rows": [("A", "Foo", ".")]}

    def _dump(session, env, path, **kw):
        Path(path).write_text(
            "".join(f"{n}\t{m}\t{f}\n" for n, m, f in state["rows"]), encoding="utf-8")
        return Path(path), len(state["rows"])

    monkeypatch.setattr(cli_mod, "ReplSession", _FakeSession)
    monkeypatch.setattr(ambient_mod, "dump_env_names", _dump)

    def run(src: _Src | None, rows: list[tuple[str, str, str]] | None = None):
        if rows is not None:
            state["rows"] = rows
        cfg = SimpleNamespace(name="test", data_root=str(tmp_path))
        monkeypatch.setattr(cli_mod, "_paths", lambda a: (SimpleNamespace(), cfg))
        monkeypatch.setattr(cli_mod, "_select_source",
                            lambda a, c, p: (p, (src,) if src is not None else ()))
        _FakeSession.last = None
        args = SimpleNamespace(host="", source=(src.name if src else ""), names=str(out))
        rc = cmd_env_names(args)
        sess = _FakeSession.last
        return rc, (sess.header if sess is not None and sess.sent else None)

    return run


def test_a_selected_source_is_imported_without_import_mathlib(harness, tmp_path, capsys):
    """DEFECT 1. `import Mathlib` beside the source is wrong for 17 of 79 configured sources — 11
    have no mathlib in the workspace, 6 collide with it on a backported declaration — and Lean's
    answer to both is a near-empty environment reported as success."""
    src = _tree(tmp_path, root_file=True, leaves=("Foo.A", "Foo.B"))

    rc, header = harness(src)

    assert rc == 0
    assert header == "import Lean\nimport Foo\nimport Foo.A\nimport Foo.B"
    assert "import Mathlib" not in header


def test_the_snippets_own_dependency_is_imported_because_mathlib_no_longer_carries_it(harness,
                                                                                      tmp_path):
    """`DumpEnvNames.lean` is `#eval show CoreM Unit from do`, and `CoreM` lives in the toolchain's
    `Lean` library, which `import Mathlib` used to supply transitively. Dropping Mathlib took it
    with it: 9 of 79 sources died at `DumpEnvNames.lean:59:11` with `Unknown identifier 'CoreM'`,
    each a library that does not itself import `Lean`. It leads the header — a toolchain module
    present in every workspace at the REPL's own version, so unlike `Mathlib` it cannot collide
    (the collisions there were sources re-declaring mathlib lemmas; a source re-declaring a core
    `Lean.*` constant could not compile). Its names land under module `Lean.*`, outside every
    configured `premise_prefixes`, so they stay ambient exactly as they were."""
    src = _tree(tmp_path, root_file=True, leaves=("Foo.A",))

    rc, header = harness(src)

    assert rc == 0
    assert header.splitlines()[0] == "import Lean"
    assert header.count("import Lean\n") == 1, "exactly once, and first"


def test_the_plain_mathlib_table_still_imports_mathlib(harness):
    """The no-`--source` case is corpus_v2's own table and must not move."""
    rc, header = harness(None)

    assert rc == 0 and header == "import Mathlib"


def test_a_partially_built_source_imports_what_is_built_and_reports_the_rest(harness, tmp_path,
                                                                            capsys):
    """DEFECT 2's consequence. `unbuilt_modules` refuses if ANY named module lacks an olean, which
    was right for a one-module root list and would refuse every partially-built source once the
    list is the whole tree — `game` is 226 of 415 unbuilt, `leancert` 100 of 270. The built ones are
    imported, the skipped ones are counted and named, so a partial build is visible in the sweep
    record instead of silent."""
    src = _tree(tmp_path, root_file=True, leaves=("Foo.A", "Foo.B", "Foo.C"),
                built=("Foo", "Foo.A"))

    rc, header = harness(src)
    err = capsys.readouterr().err

    assert rc == 0
    assert header == "import Lean\nimport Foo\nimport Foo.A", \
        "only the modules with an olean are imported, beside the snippet's own `Lean`"
    assert "skipping 2 of 4" in err
    assert "2 tree module(s) unbuilt" in err and "PARTIAL BUILD" in err
    assert "Foo.B" in err and "Foo.C" in err, "the skipped modules are named, not just counted"
    assert "importing 2 of 4" in err


def test_a_submodules_glob_library_is_not_reported_as_damaged(harness, tmp_path, capsys):
    """The linglib shape: ``globs := #[.submodules `Linglib]`` builds the TREE and never the root,
    so a fully-built source has a root `.lean` and no root `.olean`. Measured 2026-08-14 — 6,648
    jobs, exit 0, `Linglib.olean` absent by design. It must import the tree (the old root-only
    branch returned `["Linglib"]`, the one module guaranteed absent) and the report must not read as
    a partial build, because nothing is wrong."""
    src = _tree(tmp_path, root_file=True, leaves=("Foo.A", "Foo.B"), built=("Foo.A", "Foo.B"))

    rc, header = harness(src)
    err = capsys.readouterr().err

    assert rc == 0
    assert header == "import Lean\nimport Foo.A\nimport Foo.B"
    assert "root module Foo is not built" in err and "NORMAL" in err
    assert "PARTIAL BUILD" not in err, "a .submodules glob's missing root is not a partial build"


def test_a_source_with_nothing_built_is_refused(harness, tmp_path, capsys):
    """The guard `9bcd8b6` landed, kept: importing an absent module SUCCEEDS against an empty
    environment, so a source with no oleans at all must refuse rather than dump 0 of its names."""
    src = _tree(tmp_path, root_file=True, leaves=("Foo.A",), built=())

    rc, header = harness(src)
    err = capsys.readouterr().err

    assert rc == 2
    assert header is None, "nothing is imported and no session is opened against an empty env"
    assert "NONE of the 2 module(s)" in err and "lake build Foo" in err


def test_a_source_with_no_modules_at_all_is_refused(harness, tmp_path, capsys):
    rc, header = harness(_Src(package_root=str(tmp_path)))

    assert rc == 2 and header is None
    assert "no importable module found" in capsys.readouterr().err


def test_a_header_of_nothing_is_refused_rather_than_sent():
    """`with_mathlib=False` with no `extra` would establish an empty environment and report success
    — the exact failure the probe exists for, arriving through the composition instead."""
    s = _FakeSession()
    with pytest.raises(ValueError, match="needs `extra`"):
        s.import_mathlib(extra="", with_mathlib=False)
    assert s.sent == []


# ══ the table is checked against the source it claims to describe ════════════════════════════════
def test_own_modules_in_table_reads_public_and_private_rows_under_the_sources_tree(tmp_path):
    """Private declarations count. The question is whether the environment held the source at all,
    not whether it held anything another module may cite — and a source whose own rows are all
    private still loaded. `from_rows` files those under `private_modules`, so reading only
    `modules` would call such a source empty."""
    from scmd.lean.ambient import NameUniverse
    from scmd.lean.cli import own_modules_in_table

    u = NameUniverse.from_rows([("Nat.succ", "Init.Prelude", "."),
                                ("Foo.pub", "Foo.A", "t"),
                                ("Foo.priv", "Foo.B", "p"),
                                ("Other", "Foobar.C", ".")])

    assert own_modules_in_table(_Src(package_root="/w", subdir="Foo"), u) == {"Foo.A", "Foo.B"}, (
        "`Foobar.C` must not count: the prefix is `Foo.`, not the bare string `Foo`")


def test_a_table_with_none_of_its_own_source_is_refused_though_the_import_succeeded(harness,
                                                                                    tmp_path,
                                                                                    capsys):
    """DEFECT 3, and the one the probe cannot see. `ReplSession.import_mathlib` asks `#check Nat`,
    chosen when the header was `import Mathlib` plus the source. `import Lean` is now prepended
    unconditionally — it is the dump snippet's own `CoreM` dependency — and `Nat` is in its closure,
    so the probe answers "core is here" for an environment in which none of the source resolved.

    Measured on node1 2026-08-15, both re-run AFTER that fix: `leanbridge` returned rc 0 in 18.49 s
    with a table of exactly 153,759 rows — `Lean` 67,188 + `Init` 47,433 + `Std` 39,138, which is
    `import Lean`'s closure and nothing else — holding ZERO `LeanBridge.*` and ZERO `Mathlib.*`,
    against 2,205 `.lean` files in its tree. `flttest` returned 539,943 rows including `Mathlib`
    and `FLT` and ZERO `FLTTest.*`. Both were recorded `done` by the sweep.

    Nothing downstream can see it: `resolve()` answers None off-table, `build.py` emits the row with
    `deps = ()`, and `sufficiency_violations` compares the shard against that same truncated
    `deps.jsonl`, so `sufficiency_frac` reads 1.0 over rows whose gold premises have no slot.

    Mutated the refusal to `if False:` — this test goes red on the rc and
    `test_a_refused_table_is_moved_aside...` on the quarantine, two of seventeen, and the other
    fifteen stay green.
    """
    src = _tree(tmp_path, root_file=True, leaves=("Foo.A",))

    rc, header = harness(src, rows=[("Nat.succ", "Init.Prelude", "."),
                                    ("Lean.Expr.app", "Lean.Expr", ".")])
    err = capsys.readouterr().err

    assert rc == 2
    assert header == "import Lean\nimport Foo\nimport Foo.A", "the import itself reported success"
    assert "NONE of them come from this source" in err
    assert "lake build Foo" in err


def test_a_refused_table_is_moved_aside_so_no_later_phase_reads_it(harness, tmp_path, capsys):
    """`cmd_resolve_deps` loads `env_names_v1.<source>.tsv` by path and cannot know this one was
    refused. A non-zero exit stops the sweep STEP and leaves the artifact where the next run finds
    it — GAP-M1-008's "v3c tables are DISCARDED rather than reused", one phase earlier. Kept rather
    than deleted, because it is the evidence for the refusal."""
    src = _tree(tmp_path, root_file=True, leaves=("Foo.A",))
    out = tmp_path / "names.tsv"

    rc, _ = harness(src, rows=[("Nat.succ", "Init.Prelude", ".")])

    assert rc == 2
    assert not out.exists(), "the refused table must not be left where the deps phase reads it"
    assert (tmp_path / "names.tsv.rejected").is_file()
    assert "moved to" in capsys.readouterr().err


def test_a_source_that_did_load_is_not_refused_for_being_small(harness, tmp_path, capsys):
    """The bar is ZERO own rows, not a coverage fraction. Five of v3d's 77 sources are barely BUILT
    (`leanmlir` 0.16 of its `.lean` tree, `interop` 0.22, `bet` 0.25, `game` 0.46, `tomathlib` 0.57)
    while their tables cover every module that HAS an olean — correct tables of partial libraries,
    which a fraction bar would fail. Gating a fraction would also be WR-20's move: the distribution
    (median 0.972 over 77) was measured before any bar was written."""
    src = _tree(tmp_path, root_file=True, leaves=("Foo.A", "Foo.B", "Foo.C"))

    rc, _ = harness(src, rows=[("Nat.succ", "Init.Prelude", ".")] * 9 + [("Foo.x", "Foo.A", "t")])

    assert rc == 0
    assert "own_modules" in capsys.readouterr().out, "coverage is reported, never gated"
