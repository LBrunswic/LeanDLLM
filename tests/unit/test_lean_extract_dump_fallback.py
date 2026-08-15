"""The decl dump's fallback path, for a module whose own environment has no `Lean.*`.

WHY THIS SUITE EXISTS
─────────────────────
`b6626e8` gave the `env-names` dump snippet its own `import Lean`, because `27e5efb` had dropped
`import Mathlib` and taken `CoreM` with it. The same defect was live in the OTHER snippet —
`DumpModuleDecls.lean`, sent by `scmd.lean.extract` into the environment `run_file` produced — and
it was not fixed there, because that pass receives an environment and cannot add an import to one.

Measured on node1 2026-08-15 over `$data_root/corpus/v3d/extract/records.jsonl`: **235 of 11,478
records contributed ZERO declarations** while looking like ordinary files — batteries 59 of 175,
existentialrules 51 of 51, foam 38 of 38, game 29 of 414, itree 16 of 16, and one mathlib module.
Every one is a module that does not reach `Lean`.

The tests below are written against a scripted session rather than a REPL, so they run in the `unit`
tier. The live half is recorded in `DumpImportedModuleDecls.lean`'s header: in the real environment
of `Batteries.Control.AlternativeMonad`, `CoreM`, `Lean.CoreM` AND `Lean.Environment.const2ModIdx`
all answer "Unknown identifier", which is why the repair is a different environment rather than a
qualified name.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from scmd.lean.cli import _redo_module_filter
from scmd.lean.extract import dump_module_decls
from scmd.lean.repl import ReplResult, ReplSession

pytestmark = pytest.mark.cpu_int

MODULE = "Batteries.Control.AlternativeMonad"

#: What the snippet prints for one declaration. Only the keys the parser reads.
_DECL = {"name": "AlternativeMonad.toMonad", "raw_name": "AlternativeMonad.toMonad",
         "type": "AlternativeMonad m -> Monad m", "is_thm": False, "is_private": False,
         "has_value": True, "decl_start_line": 50, "decl_start_col": 0,
         "decl_end_line": 50, "decl_end_col": 75, "sel_line": 50, "sel_col": 0}


def _emits(n: int) -> dict:
    """A reply body carrying `n` identical `SCMD_DECL` lines and the matching `SCMD_DONE`."""
    body = "\n".join([f"SCMD_DECL {json.dumps(_DECL)}"] * n + [f"SCMD_DONE {n}"])
    return {"env": 7, "messages": [{"severity": "info", "data": body}]}


def _corem_error() -> dict:
    """What the primary snippet actually returns in a module that does not reach `Lean`."""
    return {"env": 7, "messages": [{"severity": "error", "data": "Unknown identifier `CoreM`"}]}


class _ScriptedSession(ReplSession):
    """The real `ReplSession` minus its process; `run`/`header_env` are the real methods.

    Dispatch is on the payload, not on call order, so a test cannot pass by accident of sequencing:
    a payload with no `env` is `header_env`, and the fallback snippet is the one that names
    `getModuleIdx?`.
    """

    def __init__(self, *, primary: dict, fallback: dict | None = None,
                 header_ok: bool = True):  # noqa: D107 - test double
        self.sent: list[dict] = []
        self._base_env = None
        self._primary = primary
        self._fallback = fallback
        self._header_ok = header_ok

    def send(self, payload, *, timeout_s=None):  # type: ignore[override]
        self.sent.append(dict(payload))
        cmd = str(payload.get("cmd", ""))
        if "env" not in payload:
            if not self._header_ok:
                return ReplResult(False, raw={}, error="import failed", elapsed_s=0.0)
            return ReplResult(True, raw={"env": 9, "messages": []}, elapsed_s=0.0)
        if "getModuleIdx?" in cmd:
            assert self._fallback is not None, "fallback was sent but this test scripted none"
            return ReplResult(True, raw=self._fallback, elapsed_s=0.0)
        return ReplResult(True, raw=self._primary, elapsed_s=0.0)

    @property
    def headers(self) -> list[str]:
        return [str(p["cmd"]) for p in self.sent if "env" not in p]

    @property
    def dumps(self) -> list[str]:
        return [str(p["cmd"]) for p in self.sent if "env" in p]


def test_a_module_whose_environment_has_no_corem_recovers_through_the_import_path():
    """THE DEFECT. Without the fallback this module contributes zero declarations, silently."""
    s = _ScriptedSession(primary=_corem_error(), fallback=_emits(48))
    decls, problems = dump_module_decls(s, 7, module=MODULE)

    assert len(decls) == 48
    assert s.headers == [f"import Lean\nimport {MODULE}"]
    # The original complaint SURVIVES. A summary showing only the recovery cannot tell a repaired
    # module from one that never needed repairing.
    assert any("Unknown identifier `CoreM`" in p for p in problems)
    assert any("recovered via import path" in p for p in problems)


def test_the_fallback_selects_by_module_index_because_map2_is_empty_when_imported():
    """The substituted module name must reach the snippet, or it selects the wrong module's rows."""
    s = _ScriptedSession(primary=_corem_error(), fallback=_emits(1))
    dump_module_decls(s, 7, module=MODULE)

    sent = [c for c in s.dumps if "getModuleIdx?" in c]
    assert len(sent) == 1
    assert f"`{MODULE}" in sent[0], "the placeholder was not substituted"
    assert "{MODULE}" not in sent[0], "an unsubstituted placeholder would be a Lean syntax error"


def test_a_healthy_module_never_pays_for_a_second_environment():
    """The common path must be untouched: 11,243 of 11,478 records take it."""
    s = _ScriptedSession(primary=_emits(228))
    decls, problems = dump_module_decls(s, 7, module=MODULE)

    assert len(decls) == 228
    assert problems == []
    assert s.headers == [], "a healthy dump must not build an import environment"


def test_a_module_that_legitimately_declares_nothing_is_not_retried():
    """`import`-only re-exports add no declaration and are not defects.

    The trigger is "produced nothing AND complained", never "produced nothing" — the same
    distinction `zero_yield` draws one phase up. Retrying every empty module would make the common
    case pay for the rare one, and would report a defect where there is none.
    """
    s = _ScriptedSession(primary=_emits(0))
    decls, problems = dump_module_decls(s, 7, module=MODULE)

    assert decls == []
    assert problems == []
    assert s.headers == [], "an empty-but-clean module must not take the fallback"


def test_the_fallback_is_not_reached_without_a_module_name():
    """`module=None` is the pre-`S21e` call shape; it must degrade to the old behaviour, not crash."""
    s = _ScriptedSession(primary=_corem_error())
    decls, problems = dump_module_decls(s, 7)

    assert decls == []
    assert any("Unknown identifier `CoreM`" in p for p in problems)
    assert s.headers == []


def test_a_failed_fallback_import_keeps_both_complaints():
    """A source whose olean is missing cannot be recovered, and must say so twice over."""
    s = _ScriptedSession(primary=_corem_error(), header_ok=False)
    decls, problems = dump_module_decls(s, 7, module=MODULE)

    assert decls == []
    assert any("Unknown identifier `CoreM`" in p for p in problems)
    assert any("fallback header failed" in p for p in problems)


def test_a_truncated_reply_is_still_detected_on_the_recovered_path():
    """`SCMD_DONE n` disagreeing with the parsed count is the truncation detector, and it must
    survive the refactor that split the parser out of `dump_module_decls`."""
    body = "\n".join([f"SCMD_DECL {json.dumps(_DECL)}", "SCMD_DONE 40"])
    s = _ScriptedSession(primary={"env": 7, "messages": [{"severity": "info", "data": body}]})
    decls, problems = dump_module_decls(s, 7, module=MODULE)

    assert len(decls) == 1
    assert any("probably truncated" in p for p in problems)


# ══ --redo-modules, the repair instrument ════════════════════════════════════════════════════════
# GAP-M1-010 was per-MODULE, not per-source: one of the 235 affected records is a single mathlib
# module, and reaching it through `--source mathlib` would re-extract 8,167 files to change nothing.


def _pairs(tmp_path, *names):
    """`(source, path)` pairs whose module names are `names`, under one fake package root."""
    from scmd.common.paths import CorpusSource

    root = tmp_path / "pkg"
    src = CorpusSource(name="pkg", package_root=str(root), library_root=str(root / "Pkg"),
                       subdir="Pkg", rev="", toolchain="")
    out = []
    for n in names:
        p = root / Path(*n.split(".")).with_suffix(".lean")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("", encoding="utf-8")
        out.append((src, p))
    return out


def _args(path):
    return SimpleNamespace(redo_modules=str(path))


def test_redo_modules_narrows_the_enumeration_to_exactly_the_named_set(tmp_path):
    pairs = _pairs(tmp_path, "Pkg.A", "Pkg.B", "Pkg.C")
    listing = tmp_path / "redo.txt"
    listing.write_text("Pkg.A\nPkg.C\n", encoding="utf-8")

    sel = _redo_module_filter(_args(listing), pairs, SimpleNamespace(mathlib_root=None))

    assert sel is not None and len(sel) == 2
    assert {p.stem for _, p in sel} == {"A", "C"}


def test_a_named_module_that_matches_nothing_is_refused_rather_than_skipped(tmp_path):
    """THE REFUSAL. A typo resolving to "extract fewer files, report success" would reproduce the
    silent-zero failure this flag exists to repair."""
    pairs = _pairs(tmp_path, "Pkg.A")
    listing = tmp_path / "redo.txt"
    listing.write_text("Pkg.A\nPkg.Typo\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="Pkg.Typo"):
        _redo_module_filter(_args(listing), pairs, SimpleNamespace(mathlib_root=None))


def test_an_empty_redo_list_is_refused_because_it_would_extract_nothing_and_exit_clean(tmp_path):
    listing = tmp_path / "redo.txt"
    listing.write_text("# only a comment\n\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="names no module"):
        _redo_module_filter(_args(listing), _pairs(tmp_path, "Pkg.A"),
                            SimpleNamespace(mathlib_root=None))


def test_without_the_flag_the_enumeration_is_untouched(tmp_path):
    assert _redo_module_filter(SimpleNamespace(redo_modules=""), _pairs(tmp_path, "Pkg.A"),
                               SimpleNamespace(mathlib_root=None)) is None
