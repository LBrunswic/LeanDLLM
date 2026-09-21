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


# ══ every per-source row the build emits, and the key that never existed ══════════════════════════
def test_a_block_carries_no_library_key_so_the_source_must_come_from_its_file():
    """The defect this pins is a DEFAULT that was also the answer, for as long as there was one
    source.

    `iter_blocks` yields the per-declaration dicts inside `record["decls"]`; `library` is a
    RECORD-level key and is not copied down. So `decl.get("library") or "mathlib"` — what
    `spans_by_source` used from the day it was written — answered `"mathlib"` for every block of
    every corpus, and on corpus_v2 that was correct by accident. `[S25]` wrote that row precisely so
    that *a corpus_v3 source whose extraction lacked spans ships zero-span rows, counted, never
    silent*, and it was silent.

    Found 2026-08-18 by a diagnostic that attributed all 254,894 emitted declarations of a
    67-source probe build to mathlib. Asserted against the artifact rather than argued, because the
    claim is about what a real record contains.
    """
    from scmd.tok.corpus import iter_blocks

    rec = {"library": "batteries", "module": "Batteries.X", "decls": [
        {"full_name": "B.thm", "is_thm": True, "proof_source": "rfl",
         "file": "/w/.lake/packages/batteries/Batteries/X.lean"}]}
    import io
    import json as _j
    from unittest.mock import patch
    with patch("pathlib.Path.open", return_value=io.StringIO(_j.dumps(rec) + "\n")):
        blocks = list(iter_blocks("ignored"))
    assert len(blocks) == 1
    assert "library" not in blocks[0], "if this key ever appears, the resolver below is redundant"
    assert blocks[0]["file"].endswith("Batteries/X.lean"), "the file is the only source signal"


def test_the_source_resolver_attributes_a_block_to_its_own_library(tmp_path):
    """`_source_resolver` is what replaces that default, and it must be right for a NON-bulk source
    — the case the old code could never get wrong-looking, because it always said mathlib."""
    from scmd.data.cli import _source_resolver

    m, b = tmp_path / "mathlib", tmp_path / "batteries"
    for r, sub in ((m, "Mathlib"), (b, "Batteries")):
        (r / sub).mkdir(parents=True)
    srcs = [_source("mathlib", m, "Mathlib"), _source("batteries", b, "Batteries")]
    of = _source_resolver(srcs)
    assert of(str(m / "Mathlib" / "A.lean")) == "mathlib"
    assert of(str(b / "Batteries" / "A.lean")) == "batteries"
    assert of(str(b / "Batteries" / "A.lean")) == "batteries", "memoised, same answer"
    assert of("/nowhere/X.lean") == "?", "an unattributable file is named, not defaulted"


# ══ a repository holds several libraries, and the identity counts libraries ═══════════════════════
def test_siblings_sharing_a_package_root_are_told_apart_by_subdir(tmp_path):
    """The defect that would have refused a corpus that was fine.

    A `[[lean.sources]]` entry is a LIBRARY and a repository holds several: corpus_v3's 79 sources
    come out of 59 package roots, and 31 share one with at least one sibling —
    `Verified-zkEVM__VCVio` alone holds eight. Matching on `package_root` alone gave every one of
    those libraries' files to whichever sibling the loop reached first, so `examples_per_source`
    read ZERO for twelve sources that had emitted thousands of rows between them, and `[S21]`'s
    accounting identity would have named all twelve UNACCOUNTED.

    Measured on the 2026-08-18 probe: 57 attributed sources where 67 had emitted; after the repair,
    66 of 67, and the one genuine absence (`game`) survived — which is the point. A fix that made
    the identity green everywhere would have been a fix that stopped measuring.
    """
    from scmd.data.splits import owning_source

    root = tmp_path / "repo"
    for sub in ("Physlib", "PhyslibAlpha", "QuantumInfo"):
        (root / sub).mkdir(parents=True)
    srcs = [_source(n, root, s) for n, s in
            (("physlib", "Physlib"), ("physlibalpha", "PhyslibAlpha"),
             ("quantuminfo", "QuantumInfo"))]
    for name, sub in (("physlib", "Physlib"), ("physlibalpha", "PhyslibAlpha"),
                      ("quantuminfo", "QuantumInfo")):
        assert owning_source(str(root / sub / "F.lean"), srcs).name == name

    # A file ABOVE every subdir still resolves — the root-only match is kept as a fallback, since
    # for a package's own root module it is the only answer there is.
    assert owning_source(str(root / "Root.lean"), srcs).name in {"physlib", "physlibalpha",
                                                                 "quantuminfo"}


def test_the_identity_is_both_clauses_because_the_sum_alone_can_cancel():
    """`n_sources` counts every library owning an emitted row INCLUDING an excluded one, so a
    required source that vanished and an excluded source that emitted cancel exactly.

    Not hypothetical: the 2026-08-18 probe had `game` emitting nothing and `manual` — excluded
    `not_a_proof_corpus` — emitting one row. 67 + 12 = 79 balanced, and the row would have read
    PASS while printing `UNACCOUNTED: game` in its own reason. Mutated the verdict back to the sum
    alone: red here.
    """
    from scmd.data.cli import _build_gate, build_measurements
    from tests.unit.test_data_build_rows import V3

    gate = _build_gate("S21")
    d = {**V3, "sources": ["mathlib", "batteries", "game", "manual"],
         "source_exclusions": {"manual": "not_a_proof_corpus"},
         "examples_per_source": {"mathlib": 191076, "batteries": 1196, "manual": 1},
         "cross_source": {**V3["cross_source"], "n_sources": 3}}
    r = {m["key"]: m for m in build_measurements(d, gate)}["shard.source_count"]
    assert r["verdict"] == "fail", "game emitted nothing; the sum balancing must not hide it"
    assert "UNACCOUNTED: game" in r["source"]
    assert "EXCLUDED YET EMITTING: manual" in r["source"]
