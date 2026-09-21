"""A module that was never compiled must not import SUCCESSFULLY.

THE MECHANISM, measured on node1 2026-08-14 during the corpus_v3 sweep. Lean's `processHeader`
answers an import it cannot resolve with a near-empty fallback `Environment` plus a diagnostic in
the header's OWN `messages`; the pinned REPL (`0cc6026`) threads that value into `Command.mkState`
and never copies it into the JSON reply, whose `messages` describe only the commands AFTER the
header — and when the whole `cmd` is import lines, there are none. The caller therefore sees
`ok=True`, `errors=[]`, and a real environment id for an environment that does not contain `Nat`.

`env-names --source algoleantests` hit exactly this: `AlgoleanTests` is a `[[lean_lib]]` its own
`lakefile.toml` leaves out of `defaultTargets` (it is only the `testDriver`), so `lake build` never
produced its `.olean`. The failure surfaced as `expected token` at `#[]` in `DumpEnvNames.lean:62`
— four frames and one file from the cause — because the dump snippet was elaborated against an
environment with no core `Init` in it. A control confirmed the shape is "module absent" rather than
anything about that source: `import ThisModuleDoesNotExistAtAll` in the same workspace reproduces
it identically.

Two guards, tested here, because they fail at different times and say different things:
  * `unbuilt_modules` is filesystem-only and runs BEFORE the ~10-minute mathlib import is paid for.
    It names the missing module and the `lake build` that fixes it.
  * `ReplSession.import_mathlib`'s probe runs after any import carrying `extra` and proves the
    environment is empty rather than inferring it. It is the general guard: it catches a phantom
    import from any caller, including ones that never consult the filesystem.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytest

from scmd.lean.cli import unbuilt_modules
from scmd.lean.repl import ReplResult, ReplSession


@dataclass
class _Src:
    package_root: str
    subdir: str = "Foo"


def _workspace(tmp_path: Path, built: tuple[str, ...]) -> _Src:
    lib = tmp_path / ".lake" / "build" / "lib" / "lean"
    for mod in built:
        p = lib / (mod.replace(".", "/") + ".olean")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"\x00")
    lib.mkdir(parents=True, exist_ok=True)
    return _Src(package_root=str(tmp_path))


def test_a_library_with_no_olean_is_reported_unbuilt(tmp_path):
    src = _workspace(tmp_path, built=("Foo",))
    assert unbuilt_modules(src, ["Foo"]) == []
    assert unbuilt_modules(src, ["FooTests"]) == ["FooTests"]
    # The real shape: a package whose default target built and whose test driver did not.
    assert unbuilt_modules(src, ["Foo", "FooTests"]) == ["FooTests"]


def test_a_submodule_is_looked_up_at_its_dotted_path(tmp_path):
    """`Foo.Bar.Baz` lives at `Foo/Bar/Baz.olean`, which is the no-root-file case `_lib_modules`
    emits — checking only the top-level name would call a whole missing tree built."""
    src = _workspace(tmp_path, built=("Foo.Bar.Baz",))
    assert unbuilt_modules(src, ["Foo.Bar.Baz"]) == []
    assert unbuilt_modules(src, ["Foo.Bar.Qux"]) == ["Foo.Bar.Qux"]


def test_an_empty_workspace_reports_every_module_rather_than_none(tmp_path):
    src = _workspace(tmp_path, built=())
    assert unbuilt_modules(src, ["A", "B"]) == ["A", "B"]


class _Recorder(ReplSession):
    """A session whose `send` is scripted, so the probe's behaviour is testable with no Lean.

    Deliberately subclasses the real class and overrides ONLY `send`: the logic under test is
    `import_mathlib`'s own, and a hand-written stand-in would test a copy of it.
    """

    def __init__(self, replies):  # noqa: D107 - test double
        self.sent: list[dict] = []
        self._replies = list(replies)
        self._base_env = None

    def send(self, payload, *, timeout_s=None):  # type: ignore[override]
        self.sent.append(dict(payload))
        return self._replies.pop(0)


def _ok(env: int, errors=()) -> ReplResult:
    raw = {"env": env, "messages": list(errors)}
    return ReplResult(True, raw=raw, elapsed_s=0.0)


def test_an_import_whose_environment_cannot_resolve_nat_is_a_failure():
    """The measured phantom: the import replies ok with an env id, and the probe finds no core."""
    empty_env_probe = _ok(0, errors=[{"severity": "error", "data": "Unknown identifier `Nat`"}])
    s = _Recorder([_ok(0), empty_env_probe])

    r = s.import_mathlib(extra="import AlgoleanTests")

    assert not r.ok
    assert "cannot resolve" in (r.error or "") and "AlgoleanTests" in (r.error or "")
    assert "lake build" in (r.error or ""), "the refusal must name the repair, not just the symptom"
    assert s.base_env is None, "a phantom environment must not be remembered as the base env"
    assert s.sent[1]["cmd"] == "#check Nat" and s.sent[1]["env"] == 0


def test_a_real_import_with_extra_modules_is_accepted_and_remembered():
    s = _Recorder([_ok(3), _ok(3)])

    r = s.import_mathlib(extra="import Batteries")

    assert r.ok and r.env == 3 and s.base_env == 3
    assert [p["cmd"] for p in s.sent] == ["import Mathlib\nimport Batteries", "#check Nat"]


def test_a_bare_import_mathlib_is_not_probed():
    """The probe costs a round trip per session, and a bare `import Mathlib` cannot be silently
    absent — nothing downstream would work at all. Corpus passes open a session per job, so this
    is the difference between one probe per source and one per job."""
    s = _Recorder([_ok(7)])

    r = s.import_mathlib()

    assert r.ok and s.base_env == 7
    assert [p["cmd"] for p in s.sent] == ["import Mathlib"], "no probe on the bare import"


def test_an_import_that_fails_outright_is_returned_unprobed():
    """A refusal that is already legible must not be replaced by the probe's wording."""
    s = _Recorder([ReplResult(False, error="boom", elapsed_s=0.0)])

    r = s.import_mathlib(extra="import Whatever")

    assert not r.ok and r.error == "boom"
    assert len(s.sent) == 1, "no probe is sent when the import itself failed"


@pytest.mark.parametrize("probe", [
    ReplResult(False, error="probe timed out", elapsed_s=0.0),
    _ok(0, errors=[{"severity": "error", "data": "unknown constant"}]),
])
def test_any_unhappy_probe_refuses(probe):
    """Both limbs of the guard — a probe that could not run and a probe that ran and errored. A
    check that cannot run is a missing dependency, not a pass (the `gpu24` idle-guard rule)."""
    s = _Recorder([_ok(1), probe])
    assert not s.import_mathlib(extra="import X").ok
