"""GAP-M2-023 option (a): the corpus stops where the name table stops.

Extraction walks `.lean` FILES and the REPL elaborates from source, so a module with no compiled
`.olean` extracts happily and contributes declarations. `cmd_env_names` cannot import that module —
`unbuilt_modules` filters it out precisely because importing an unbuilt module is not possible — so
its declarations are absent from the source's own name table, `resolve()` answers None for them, and
the dependency is dropped from `deps.jsonl` SILENTLY. `sufficiency_violations` then compares the
shard against that same truncated artifact, so `shard.sufficiency_frac` reads 1.0 over rows whose
gold premises were removed.

Decided by the maintainer 2026-08-18, before any corpus_v3 example count existed. These tests pin
the screen and, more importantly, the ONE case in which it must not fire.
"""

from __future__ import annotations

from pathlib import Path

from scmd.common.paths import CorpusSource
from scmd.data.cli import _unbuilt_modules


def _source(name: str, root: Path, subdir: str) -> CorpusSource:
    return CorpusSource(name=name, library_root=root, package_root=root, subdir=subdir,
                        rev="c" * 40, toolchain="leanprover/lean4:v4.31.0",
                        premise_prefixes=(f"{subdir}.",))


def _olean(root: Path, module: str) -> None:
    p = root / ".lake" / "build" / "lib" / "lean" / (module.replace(".", "/") + ".olean")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"\x00")


def test_a_module_without_an_olean_in_a_built_workspace_is_named(tmp_path):
    """The screen's whole job: within a workspace that plainly WAS built, say which modules were
    left out of it."""
    root = tmp_path / "lib"
    (root / "Foo").mkdir(parents=True)
    _olean(root, "Foo.Built")
    src = _source("foo", root, "Foo")
    got = _unbuilt_modules({"Foo.Built": str(root / "Foo" / "Built.lean"),
                            "Foo.NotBuilt": str(root / "Foo" / "NotBuilt.lean")}, [src])
    assert got == frozenset({"Foo.NotBuilt"})


def test_a_workspace_with_no_build_tree_at_all_is_not_judged(tmp_path):
    """THE CASE THAT MUST NOT FIRE, and the reason the screen is scoped rather than universal.

    A missing `.lake/build/lib/lean` is not evidence that a source's modules are unbuilt; it is
    evidence that this instrument cannot see. Answering "all of them" would DELETE the source from
    the corpus silently — the exact failure the accounting identity and this whole phase exist to
    prevent — and it would do it to every synthetic fixture and every checkout built somewhere else.

    A source that genuinely has no build IS a real condition, and it is already named where a reader
    meets it: `config/sources/v3-exclusions.json`'s `unbuildable_library`, with a reason, in a
    committed file. Mutated to judge unconditionally: the five `cmd_build` seam tests die with
    `SplitError: one side is empty (0 train, 0 test)`, which is what this prevents.
    """
    root = tmp_path / "nobuild"
    (root / "Bar").mkdir(parents=True)
    src = _source("bar", root, "Bar")
    assert _unbuilt_modules({"Bar.Anything": str(root / "Bar" / "Anything.lean")}, [src]) \
        == frozenset()


def test_the_two_olean_rules_agree(tmp_path):
    """`scmd.data.cli._unbuilt_modules` restates `scmd.lean.cli.unbuilt_modules`' path join rather
    than importing it, because that module is a CLI whose import pulls argparse and the whole Lean
    surface into a build that may be running `--pure`. Duplication is only safe while it is pinned,
    so the two are compared on the same workspace here. If the olean layout ever moves, one of them
    will be edited and this goes red rather than the corpus silently losing every block.
    """
    from scmd.lean.cli import unbuilt_modules

    root = tmp_path / "lib"
    (root / "Foo").mkdir(parents=True)
    _olean(root, "Foo.Built")
    src = _source("foo", root, "Foo")
    mods = ["Foo.Built", "Foo.NotBuilt", "Foo.Deep.Nested"]
    theirs = set(unbuilt_modules(src, mods))
    ours = _unbuilt_modules({m: str(root / Path(*m.split(".")[1:]).with_suffix(".lean"))
                             for m in mods}, [src])
    assert ours == theirs == {"Foo.NotBuilt", "Foo.Deep.Nested"}
