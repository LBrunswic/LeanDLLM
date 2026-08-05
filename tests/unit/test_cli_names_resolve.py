"""Every global name a function loads must actually resolve. A whole class of `NameError`, statically.

WHY THIS EXISTS. `scmd.train.cli.cmd_r4_declare` referenced `MetricStore` and imported it nowhere —
every other function in that module imports it locally, and the one that did not was the one the
tests never called. `declare_r4`, the pure function underneath, had five tests. The command wrapping
it had none, so the `NameError` surfaced at 01:52 in the morning, unattended, in a shell chain
between two 7.6-hour training arms, where its only trace was a traceback in a log nobody was reading.
R4's pre-registration silently did not happen.

That is the shape this project is most exposed to: code paths that run once, late, on another host,
with hours of GPU either side. A unit test per command would be better and is not always cheap — a
command that spawns Lean or opens a store cannot simply be called. But the specific failure is
decidable without running anything.

HOW. CPython emits `LOAD_GLOBAL` for a name that is neither local nor a closure cell. A function-local
`from x import Y` binds `Y` as a local, so it compiles to `LOAD_FAST`. Therefore **any `LOAD_GLOBAL`
that is not in the module's globals and not a builtin is a latent `NameError`** — not a heuristic, a
consequence of how the bytecode is produced. The check walks nested code objects too, so
comprehensions, lambdas and inner functions are covered.

What it cannot see: an attribute that does not exist (`MetricStore.for_hsot`), a name that resolves
to the wrong object, or a `getattr` string. Those need the command to run.
"""

from __future__ import annotations

import builtins
import importlib
import pkgutil
import types

import pytest

import scmd

#: Names a module is allowed to load from globals without defining them, because something outside
#: the module body binds them. Kept empty on purpose — every entry is a hole in the check.
ALLOWED: frozenset[str] = frozenset()


def _modules() -> list[str]:
    out = []
    for m in pkgutil.walk_packages(scmd.__path__, prefix="scmd."):
        # `scmd.tok.pure` is the no-dependency second implementation and imports nothing heavy;
        # everything else in the package imports cleanly on a bare interpreter by M0's contract.
        out.append(m.name)
    return sorted(out)


def _code_objects(code: types.CodeType):
    yield code
    for const in code.co_consts:
        if isinstance(const, types.CodeType):
            yield from _code_objects(const)


def _unresolved(mod: types.ModuleType) -> list[str]:
    import dis

    g = set(vars(mod)) | set(dir(builtins)) | ALLOWED
    bad: list[str] = []
    for name, obj in vars(mod).items():
        fn = getattr(obj, "__func__", obj)
        code = getattr(fn, "__code__", None)
        if code is None or getattr(fn, "__module__", None) != mod.__name__:
            continue
        for co in _code_objects(code):
            for ins in dis.get_instructions(co):
                if ins.opname == "LOAD_GLOBAL" and ins.argval not in g:
                    bad.append(f"{mod.__name__}.{name} loads global {ins.argval!r}")
    return bad


@pytest.mark.parametrize("modname", _modules())
def test_every_global_a_function_loads_resolves(modname: str):
    """A `LOAD_GLOBAL` with nothing behind it is a `NameError` waiting for the one call that reaches
    it. Parametrised per module so a failure names the file rather than the package."""
    try:
        mod = importlib.import_module(modname)
    except Exception as exc:                       # an unimportable module is a different test's job
        pytest.skip(f"{modname} does not import here: {type(exc).__name__}")
    bad = _unresolved(mod)
    assert not bad, "unresolvable global name(s):\n  " + "\n  ".join(bad)


def test_the_check_actually_catches_the_bug_it_was_written_for():
    """Anti-vacuity, and it reconstructs the real defect rather than a stand-in.

    `cmd_r4_declare` called `MetricStore.for_host(cfg)` with no import of `MetricStore`. If the
    walker ever stops finding `LOAD_GLOBAL` — a bytecode change, a wrong `__module__` filter — every
    assertion above turns into `assert not []` and passes while checking nothing.
    """
    src = "def cmd(cfg):\n    from scmd.common import ids\n    return MetricStore.for_host(cfg)\n"
    ns: dict = {}
    exec(compile(src, "<probe>", "exec"), ns)          # noqa: S102 - a fixture, not input
    mod = types.ModuleType("probe")
    mod.__dict__.update(ns)
    ns["cmd"].__module__ = "probe"
    assert any("MetricStore" in b for b in _unresolved(mod))

    ns2: dict = {}
    exec(compile("def cmd(cfg):\n    from scmd.train.metrics import MetricStore\n"
                 "    return MetricStore.for_host(cfg)\n", "<probe>", "exec"), ns2)  # noqa: S102
    mod2 = types.ModuleType("probe2")
    mod2.__dict__.update(ns2)
    ns2["cmd"].__module__ = "probe2"
    assert not _unresolved(mod2), "a function-local import binds a LOCAL and must not be flagged"
