"""The three enumeration-time screens: the byte cap, the path exclusions, the degenerate proof.

WHY THIS FILE EXISTS SEPARATELY, AND WHAT ITS PREDECESSOR GOT WRONG
───────────────────────────────────────────────────────────────────
A first attempt at these screens shipped a cap test that READ `gates.toml` and compared the result
against a function that reads `gates.toml`. It passed when the function body was replaced by
`return 262_144`, so it pinned nothing at all: both sides moved together. Every test here that
claims a value flows from config proves it by pointing the reader at a DIFFERENT number and
watching the answer follow — see `test_the_cap_is_read_from_the_file_not_baked_into_the_function`,
which is red against a hardcoded literal by construction.

The other three defects that attempt paid for, each with a test here that fails if it returns:

  * skip records that dropped the library name, so two libraries' `Data/Table.lean` were one row;
  * a production path (the CLI hand-off) that no test drove;
  * `max_bytes: 0` reading identically for "disabled" and "the caller never wired the accumulator".

`test_the_screen_is_re_derived_and_not_taken_on_trust` is the one that matters most: it hands
`extract_corpus` an UNSCREENED file list and asserts the excluded file is still not extracted. A
screen a caller can forget to apply is not a screen.
"""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

import pytest

from scmd.common.paths import CorpusSource, repo_root
from scmd.lean.corpus import (CAP_FROM_ARGUMENT, CAP_FROM_DISABLED, CAP_FROM_GATES,
                              CORPUS_SUBDIR, Enumeration, corpus_files, enumerate_sources,
                              extract_corpus, gates_file_bytes_max, is_degenerate_proof,
                              resolve_file_bytes_max)

from test_lean_corpus import FakePool, ok_result  # noqa: E402  (sibling module, shared mock pool)


# ══ helpers ══════════════════════════════════════════════════════════════════════════════════════
def write(root: Path, rel: str, body: str = "theorem t : True := trivial\n") -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body, encoding="utf-8")
    return p


def source(root: Path, name: str, subdir: str, **kw) -> CorpusSource:
    return CorpusSource(name=name, library_root=root, package_root=root / name, subdir=subdir,
                        rev="0" * 40, toolchain="leanprover/lean4:v4.31.0", **kw)


# ══ (a) the per-file byte cap ════════════════════════════════════════════════════════════════════
def test_the_cap_is_read_from_the_file_not_baked_into_the_function(tmp_path: Path):
    """THE TAUTOLOGY THE PREVIOUS ATTEMPT SHIPPED, INVERTED.

    Comparing `gates_file_bytes_max()` against a fresh read of the shipped `gates.toml` proves
    nothing: replace the body with `return 262_144` and both sides still agree. So the reader is
    pointed at a gates file carrying a DIFFERENT number, and the function must return that one —
    which a hardcoded literal cannot do.
    """
    other = tmp_path / "gates.toml"
    other.write_text("[S19.thresholds]\nsource_file_bytes_max = 4321\n", encoding="utf-8")
    assert gates_file_bytes_max(other) == 4321
    # And re-reading after an edit answers the NEW number: the read is cached on `(path, mtime)`,
    # and a cache that could not see an edit would serve a threshold the file no longer carries.
    other.write_text("[S19.thresholds]\nsource_file_bytes_max = 8765\n", encoding="utf-8")
    assert gates_file_bytes_max(other) == 8765


def test_a_gates_file_with_no_pin_raises_rather_than_inventing_a_bound(tmp_path: Path):
    """A missing threshold must not become a default this module chose."""
    empty = tmp_path / "gates.toml"
    empty.write_text("[S19.thresholds]\n", encoding="utf-8")
    with pytest.raises(KeyError, match="source_file_bytes_max"):
        gates_file_bytes_max(empty)


def test_the_shipped_pin_is_the_S19_row_and_moving_it_moves_the_screen():
    """The default cap IS `[S19.thresholds].source_file_bytes_max` and is not a second copy of it.

    This is the tautological comparison the docstring above warns about, and it is kept
    deliberately as the OTHER half: the test above proves the function reads a file, this one
    proves it reads THAT row of THAT file. Together they are non-circular; either alone is not.
    """
    with (repo_root() / "config" / "gates.toml").open("rb") as fh:
        pinned = tomllib.load(fh)["S19"]["thresholds"]["source_file_bytes_max"]
    assert pinned == 262_144, "the [S19] pin moved; the screen's default moved with it"
    assert gates_file_bytes_max() == pinned


def test_a_file_over_the_cap_is_excluded_and_the_one_under_it_is_kept(tmp_path: Path):
    """`file_timeout_for` would give the 56,421,608 B LMFDB table a ~7.6-day REPL budget."""
    write(tmp_path, "lib/Lib/Small.lean", "x" * 100)
    write(tmp_path, "lib/Lib/Dump.lean", "x" * 5_000)
    enum = enumerate_sources([source(tmp_path, "lib", "Lib")], file_bytes_max=1_000)
    assert [p.name for _, p in enum.pairs] == ["Small.lean"]
    assert [(s.path, s.reason, s.size_bytes) for s in enum.skipped] == [
        ("Lib/Dump.lean", "oversize", 5_000)]


def test_a_file_exactly_at_the_cap_is_admitted(tmp_path: Path):
    """`>` and not `>=`: 262,144 is a bound the corpus may reach, not one it must stay under."""
    write(tmp_path, "lib/Lib/Edge.lean", "x" * 1_000)
    enum = enumerate_sources([source(tmp_path, "lib", "Lib")], file_bytes_max=1_000)
    assert [p.name for _, p in enum.pairs] == ["Edge.lean"] and enum.skipped == []


def test_a_zero_cap_says_disabled_rather_than_reading_like_an_unwired_accumulator(tmp_path: Path):
    """THE SILENT THIRD STATE. `max_bytes: 0` was byte-identical between "deliberately off" and
    "the caller never handed the accumulator down", while the docstring claimed no such state."""
    write(tmp_path, "lib/Lib/Dump.lean", "x" * 5_000)
    enum = enumerate_sources([source(tmp_path, "lib", "Lib")], file_bytes_max=0)
    d = enum.as_dict()
    assert d["file_bytes_max"] == 0 and d["file_bytes_max_from"] == CAP_FROM_DISABLED
    assert len(enum.pairs) == 1 and enum.skipped == [], "a disabled cap must admit the dump"


def test_the_cap_provenance_distinguishes_all_three_origins():
    assert resolve_file_bytes_max(None) == (gates_file_bytes_max(), CAP_FROM_GATES)
    assert resolve_file_bytes_max(0) == (0, CAP_FROM_DISABLED)
    assert resolve_file_bytes_max(99) == (99, CAP_FROM_ARGUMENT)


def test_mathlib_enumeration_is_untouched_by_the_screen(tmp_path: Path):
    """corpus_v2's 8,169 paths and `[S20].holdout_file_count = 408` must not move.

    Mathlib's largest file is 75,441 B against the 262,144 B pin and it configures no exclusions,
    so the screened enumeration is the unscreened one. Measured here on a stand-in tree at the real
    cap rather than argued from those two numbers.
    """
    for rel in ["A.lean", "B/C.lean", "B/D.lean"]:
        write(tmp_path, f"mathlib/{CORPUS_SUBDIR}/{rel}", "x" * 75_441)
    s = source(tmp_path, "mathlib", CORPUS_SUBDIR)
    enum = enumerate_sources([s])
    assert enum.file_bytes_max == 262_144 and enum.file_bytes_max_from == CAP_FROM_GATES
    assert [p for _, p in enum.pairs] == sorted((tmp_path / "mathlib" / CORPUS_SUBDIR).rglob("*.lean"))
    assert enum.skipped == []


# ══ (b) path exclusions ══════════════════════════════════════════════════════════════════════════
def test_a_configured_subtree_is_excluded_and_its_siblings_are_not(tmp_path: Path):
    write(tmp_path, "bridge/LeanBridge/ForMathlib/QExpansion/LMFDB/T1.lean")
    write(tmp_path, "bridge/LeanBridge/ForMathlib/QExpansion/LMFDB/deep/T2.lean")
    write(tmp_path, "bridge/LeanBridge/ForMathlib/QExpansion/Real.lean")
    s = source(tmp_path, "bridge", "LeanBridge",
               exclude_paths=("LeanBridge/ForMathlib/QExpansion/LMFDB/",))
    enum = enumerate_sources([s])
    assert [p.name for _, p in enum.pairs] == ["Real.lean"]
    assert {x.reason for x in enum.skipped} == {"excluded_path"}
    assert sorted(x.path for x in enum.skipped) == [
        "LeanBridge/ForMathlib/QExpansion/LMFDB/T1.lean",
        "LeanBridge/ForMathlib/QExpansion/LMFDB/deep/T2.lean"]


def test_a_configured_single_file_excludes_that_file_only(tmp_path: Path):
    write(tmp_path, "pnt/PrimeNumberTheoremAnd/IEANTN/LogTables.lean")
    write(tmp_path, "pnt/PrimeNumberTheoremAnd/IEANTN/LogTablesExtra.lean")
    s = source(tmp_path, "pnt", "PrimeNumberTheoremAnd",
               exclude_paths=("PrimeNumberTheoremAnd/IEANTN/LogTables.lean",))
    enum = enumerate_sources([s])
    assert [p.name for _, p in enum.pairs] == ["LogTablesExtra.lean"]


def test_a_subtree_entry_does_not_prefix_match_a_sibling_with_a_longer_name(tmp_path: Path):
    """`IEANTN/BKLNW/` must not also swallow `IEANTN/BKLNWExtra.lean`. Over-match by bare prefix is
    invisible until someone counts the corpus, which is the class of defect this screen is for."""
    write(tmp_path, "pnt/PrimeNumberTheoremAnd/IEANTN/BKLNW/T.lean")
    write(tmp_path, "pnt/PrimeNumberTheoremAnd/IEANTN/BKLNWExtra.lean")
    s = source(tmp_path, "pnt", "PrimeNumberTheoremAnd",
               exclude_paths=("PrimeNumberTheoremAnd/IEANTN/BKLNW/",))
    enum = enumerate_sources([s])
    assert [p.name for _, p in enum.pairs] == ["BKLNWExtra.lean"]


def test_the_exclusion_path_carries_the_library_prefix_so_it_cannot_match_the_wrong_library(tmp_path):
    """One source's `Data/Table.lean` is not another's. The previous attempt cut the module-tree
    prefix off the skip record's path, so the two were indistinguishable in the report."""
    write(tmp_path, "alpha/Alpha/Data/Table.lean")
    write(tmp_path, "beta/Beta/Data/Table.lean")
    a = source(tmp_path, "alpha", "Alpha", exclude_paths=("Alpha/Data/Table.lean",))
    b = source(tmp_path, "beta", "Beta", exclude_paths=("Beta/Data/Table.lean",))
    enum = enumerate_sources([a, b])
    assert enum.pairs == []
    assert sorted((x.source, x.path) for x in enum.skipped) == [
        ("alpha", "Alpha/Data/Table.lean"), ("beta", "Beta/Data/Table.lean")]


def test_the_four_configured_exclusions_are_the_ones_the_screen_measured():
    """The screen lives in config, and this is what config says. A repo losing its entry — by a
    rename, a merge, or a regenerated source list — is a red test rather than 1.57 GB of LMFDB
    tables reappearing in the corpus with nothing to say why the file count moved."""
    doc = json.loads((repo_root() / "config" / "sources" / "generated-subtrees.json")
                     .read_text(encoding="utf-8"))
    got = {k: sorted(v["exclude_paths"]) for k, v in doc["screens"].items()}
    assert got == {
        "CBirkbeck/LeanBridge": ["LeanBridge/ForMathlib/QExpansion/LMFDB/"],
        "AlexKontorovich/PrimeNumberTheoremAnd": ["PrimeNumberTheoremAnd/IEANTN/BKLNW/",
                                                  "PrimeNumberTheoremAnd/IEANTN/LogTables.lean"],
        "b-mehta/PrimeCert": ["PrimeCert/SmallPrimes.lean"],
    }


def test_the_module_does_not_hardcode_the_excluded_subtrees():
    """They belong in config. A table in the extractor would make "which subtrees are excluded" a
    property of the extractor rather than of the acquisition."""
    src = (repo_root() / "scmd" / "lean" / "corpus.py").read_text(encoding="utf-8")
    for name in ("LMFDB", "BKLNW", "SmallPrimes", "QExpansion"):
        assert f'"{name}' not in src and f"'{name}" not in src, \
            f"{name} is a config value; it must not be a literal the extractor matches on"


# ══ (b2) the linguist-generated screen ═══════════════════════════════════════════════════════════
# `[S19.thresholds].exclude_linguist_generated = true`: `.gitattributes`-marked generated trees are
# excluded WHATEVER THEIR SIZE, and the excluded total is reported. Zero acquired repos ship a
# marking `.gitattributes` at their pins [m] 2026-08-13, so THESE TESTS ARE THE COVERAGE — the
# fixture repo below is the only place the screen's behaviour is ever exercised.
def _linguist_repo(tmp_path: Path) -> "CorpusSource":
    """A fixture repo whose upstream marked its table subtree, the way linguist expects."""
    write(tmp_path, "lib/Lib/Keep.lean")
    write(tmp_path, "lib/Lib/Tables/T1.lean", "x" * 100)          # small: the cap would admit it
    write(tmp_path, "lib/Lib/Tables/T2.lean", "x" * 200)
    (tmp_path / "lib" / ".gitattributes").write_text(
        "Lib/Tables/** linguist-generated\n", encoding="utf-8")
    return source(tmp_path, "lib", "Lib")


def test_a_gitattributes_marked_tree_is_excluded_whatever_its_size(tmp_path: Path):
    """Both table files are far under any cap; the linguist screen must take them anyway."""
    enum = enumerate_sources([_linguist_repo(tmp_path)], exclude_linguist_generated=True)
    assert [p.name for _, p in enum.pairs] == ["Keep.lean"]
    assert sorted((x.path, x.reason, x.size_bytes) for x in enum.skipped) == [
        ("Lib/Tables/T1.lean", "linguist_generated", 100),
        ("Lib/Tables/T2.lean", "linguist_generated", 200)]


def test_the_linguist_screen_reports_the_excluded_byte_total_per_source(tmp_path: Path):
    """The `[S19]` row's own comment: "the excluded total is reported so the exclusion is
    auditable rather than a number that quietly shrank"."""
    enum = enumerate_sources([_linguist_repo(tmp_path)], exclude_linguist_generated=True)
    d = enum.as_dict()
    assert d["exclude_linguist_generated"] is True
    assert d["skipped_by_source"]["lib"]["linguist_generated"] == 2
    assert d["skipped_by_source"]["lib"]["linguist_generated_bytes"] == 300


def test_the_linguist_screen_off_admits_the_marked_tree_and_says_so(tmp_path: Path):
    enum = enumerate_sources([_linguist_repo(tmp_path)], exclude_linguist_generated=False)
    assert len(enum.pairs) == 3 and enum.skipped == []
    assert enum.as_dict()["exclude_linguist_generated"] is False


def test_the_linguist_default_reads_the_S19_row_rather_than_repeating_it(tmp_path: Path):
    """`None` → the gates read. The shipped row is `true`, so the default screens the fixture —
    and the pin half asserts the row itself, so this cannot silently become a module default."""
    import tomllib as _toml

    with (repo_root() / "config" / "gates.toml").open("rb") as fh:
        pinned = _toml.load(fh)["S19"]["thresholds"]["exclude_linguist_generated"]
    assert pinned is True, "the [S19] pre-registration moved; the screen's default moved with it"
    enum = enumerate_sources([_linguist_repo(tmp_path)])
    assert enum.exclude_linguist_generated is True
    assert [p.name for _, p in enum.pairs] == ["Keep.lean"]


def test_the_glob_semantics_are_source_audits_not_a_second_implementation(tmp_path: Path):
    """One definition: the enumeration must exclude exactly what `audit_tree` measures as
    generated, or the audit's `excluded_generated_bytes` and the run's skips describe different
    files. Checked by driving the ACTUAL audit helper over the same fixture."""
    import importlib.util
    import sys

    p = repo_root() / "tools" / "corpus" / "source_audit.py"
    spec = importlib.util.spec_from_file_location("_t_source_audit", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    try:
        spec.loader.exec_module(mod)
        _linguist_repo(tmp_path)
        pats = mod.linguist_generated_globs(tmp_path / "lib")
    finally:
        sys.modules.pop(spec.name, None)
    assert any(rx.match("Lib/Tables/T1.lean") for rx in pats)
    assert not any(rx.match("Lib/Keep.lean") for rx in pats)


# ══ (c) the degenerate-proof screen ══════════════════════════════════════════════════════════════
@pytest.mark.parametrize("body", [
    "by decide", "by decide +kernel", "by native_decide",
    "by\n  decide", "by decide -- a comment",
    "rfl",                              # term-mode := rfl — re-measured on linglib 2026-08-13
])
def test_the_default_screen_is_the_decide_family_plus_term_rfl(body: str):
    """THE NARROWED DEFAULT (2026-08-13): only the closers the linglib measurement covered.

    linglib's pathological tail is 4,584 same-line `by decide`, 944 `by native_decide` and 5,790
    term-mode `:= rfl` [m] re-measured from the pinned checkout — table-dump output. Nothing else
    was measured pathological there, so nothing else is defaulted.
    """
    assert is_degenerate_proof(body)


@pytest.mark.parametrize("body", [
    "by simp [Nat.add_comm]",           # names a premise: that IS the selection task
    "by decide <;> simp",               # two tactics
    "by\n  intro h\n  exact h",
    "Nat.le_refl n",                    # a term-mode citation
    "by norm_num [foo]",
    "by aesop",                         # ambient, but not in the measured degenerate population
])
def test_a_proof_that_selects_anything_is_not_degenerate(body: str):
    assert not is_degenerate_proof(body)


@pytest.mark.parametrize("body", ["by simp", "by norm_num", "by omega", "by trivial", "by rfl",
                                  "trivial"])
def test_the_wide_closers_are_not_degenerate_by_default(body: str):
    """M4's finding, inverted into a pin. Same-line counts across all 68 pinned checkouts
    [m] 2026-08-13: `by omega` 1,911, `by simp` 1,202, `by norm_num` 880 — of which linglib holds
    only 173. In an ordinary mathematics library `by omega` is an ordinary lemma, and deleting
    ~3,800 of them on the authority of one repo's table dump is what the default must not do."""
    assert not is_degenerate_proof(body)


@pytest.mark.parametrize("body,closers", [
    ("by simp", ("simp",)),
    ("by omega", ("omega",)),
    ("by norm_num", ("norm_num",)),
    ("by rfl", ("rfl",)),
    ("trivial", ("trivial",)),          # term-mode, through the same opt-in entry
])
def test_an_explicit_per_source_opt_in_widens_the_screen(body: str, closers):
    """The wide set is reachable, but only by a source that names its closers in config."""
    assert is_degenerate_proof(body, closers)
    # And the no-arguments boundary still holds under the widened set.
    assert not is_degenerate_proof("by simp [Nat.add_comm]", closers)


def test_an_opt_in_closer_outside_the_menu_is_refused():
    """A typo that silently screens nothing is indistinguishable from the screen working."""
    with pytest.raises(ValueError, match="frobnicate"):
        is_degenerate_proof("by decide", ("frobnicate",))


def test_the_matched_closer_key_spells_out_the_mode():
    """`by decide` and `:= rfl` are different populations; the drop counts must not merge them."""
    from scmd.lean.corpus import degenerate_closer

    assert degenerate_closer("by decide") == "by decide"
    assert degenerate_closer("rfl") == ":= rfl"
    assert degenerate_closer("by simp", ("simp",)) == "by simp"
    assert degenerate_closer("by simp") is None


def test_a_declaration_with_no_value_node_is_not_a_degenerate_proof():
    """`structure`, `class` and `axiom` carry `proof_source is None`. Calling those degenerate
    would drop declarations the screen was never aimed at."""
    assert not is_degenerate_proof(None)


def test_the_screen_defaults_off_on_every_source(tmp_path: Path):
    assert source(tmp_path, "lib", "Lib").drop_degenerate_proofs is False


class _Ex:
    """`FileExtract` shaped: `apply_degenerate_screen` reads `.decls` and each `.proof_source`."""

    def __init__(self, proofs):
        self.decls = [type("D", (), {"proof_source": p})() for p in proofs]


def test_an_opted_in_source_drops_the_trivial_declarations_and_keeps_the_rest(tmp_path: Path):
    """The screen's ACTUAL EFFECT, reachable without a REPL. Roughly a third of hawkrobe/linglib is
    this shape — a range, 0.295-0.364 by chunker, never the withdrawn 37.2% (GAP-M2-016)."""
    from scmd.lean.corpus import apply_degenerate_screen

    ex = _Ex(["by decide", "by simp [Nat.add_comm]", "native_decide", "rfl", "by simp",
              "by\n  intro h\n  exact h"])
    dropped = apply_degenerate_screen(ex, source(tmp_path, "lib", "Lib",
                                                 drop_degenerate_proofs=True))
    assert dropped == {"by decide": 1, ":= rfl": 1}, \
        "the decide family and term-mode rfl; `by simp` needs an opt-in, term `native_decide` " \
        "is a citation"
    assert [d.proof_source for d in ex.decls] == [
        "by simp [Nat.add_comm]", "native_decide", "by simp", "by\n  intro h\n  exact h"]


def test_a_source_with_opt_in_closers_drops_them_too_and_counts_per_closer(tmp_path: Path):
    """The per-closer breakdown IS the evidence a future default-widening must cite."""
    from scmd.lean.corpus import apply_degenerate_screen

    ex = _Ex(["by decide", "by simp", "by simp", "by omega", "rfl", "by norm_num [foo]"])
    dropped = apply_degenerate_screen(
        ex, source(tmp_path, "lib", "Lib", drop_degenerate_proofs=True,
                   degenerate_closers=("simp", "omega")))
    assert dropped == {"by decide": 1, "by simp": 2, "by omega": 1, ":= rfl": 1}
    assert [d.proof_source for d in ex.decls] == ["by norm_num [foo]"]


def test_a_source_that_did_not_opt_in_keeps_every_declaration(tmp_path: Path):
    from scmd.lean.corpus import apply_degenerate_screen

    ex = _Ex(["by decide", "rfl"])
    assert apply_degenerate_screen(ex, source(tmp_path, "lib", "Lib")) == {}
    assert len(ex.decls) == 2


def test_closers_on_a_source_whose_screen_is_off_are_refused_not_ignored(tmp_path: Path):
    """Closers that screen nothing are a screen that silently did not run — the S16 getattr
    lesson as a config key. Refused at the screen AND at config load (`_parse_sources`)."""
    from scmd.common.paths import _parse_sources
    from scmd.lean.corpus import apply_degenerate_screen

    ex = _Ex(["by decide"])
    with pytest.raises(ValueError, match="degenerate_closers"):
        apply_degenerate_screen(ex, source(tmp_path, "lib", "Lib",
                                           degenerate_closers=("simp",)))
    ln = {"sources": [
        {"name": "mathlib", "package_root": str(tmp_path / "mathlib"), "rev": "r",
         "toolchain": "t", "subdir": "Mathlib"},
        {"name": "lib", "package_root": str(tmp_path / "lib"), "rev": "r2",
         "toolchain": "t", "subdir": "Lib", "degenerate_closers": ["simp"]},
    ]}
    with pytest.raises(ValueError, match="drop_degenerate_proofs"):
        _parse_sources(tmp_path / "h.toml", ln, tmp_path, tmp_path, tmp_path / "mathlib")


def test_the_corpus_v2_path_is_not_screened_at_all(tmp_path: Path):
    """`src is None` is the single-source scalar shape — mathlib's rows must not move."""
    from scmd.lean.corpus import apply_degenerate_screen

    ex = _Ex(["by decide", "rfl", "by simp"])
    assert apply_degenerate_screen(ex, None) == {}
    assert len(ex.decls) == 3


def test_the_mathlib_source_may_not_opt_in(tmp_path: Path):
    """Screening mathlib's declarations moves corpus_v2's `corpus_id 9831f3a0501bc66a`, which
    `[S20].legacy_corpus_v2_id` pins — and the corpus_v3 freeze is deliberately one-variable. The
    asymmetry is a load error, not a default someone could quietly flip."""
    from scmd.common.paths import _parse_sources

    (tmp_path / "mathlib").mkdir()
    ln = {"sources": [{"name": "mathlib", "package_root": str(tmp_path / "mathlib"),
                       "rev": "r", "toolchain": "t", "subdir": "Mathlib",
                       "drop_degenerate_proofs": True}]}
    with pytest.raises(ValueError, match="9831f3a0501bc66a"):
        _parse_sources(tmp_path / "h.toml", ln, tmp_path, tmp_path, tmp_path / "mathlib")


def test_an_acquired_source_may_opt_in(tmp_path: Path):
    """The other half of the asymmetry: the refusal must be about mathlib, not about the key."""
    from scmd.common.paths import _parse_sources

    ln = {"sources": [
        {"name": "mathlib", "package_root": str(tmp_path / "mathlib"), "rev": "r",
         "toolchain": "t", "subdir": "Mathlib"},
        {"name": "linglib", "package_root": str(tmp_path / "linglib"), "rev": "r2",
         "toolchain": "t", "subdir": "Linglib", "drop_degenerate_proofs": True,
         "exclude_paths": ["Linglib/Data/WALS/"], "degenerate_closers": ["simp", "omega"]},
    ]}
    got = _parse_sources(tmp_path / "h.toml", ln, tmp_path, tmp_path, tmp_path / "mathlib")
    assert got[0].drop_degenerate_proofs is False
    assert got[0].degenerate_closers == ()
    assert got[1].drop_degenerate_proofs is True
    assert got[1].exclude_paths == ("Linglib/Data/WALS/",)
    assert got[1].degenerate_closers == ("simp", "omega")


# ══ the production path ══════════════════════════════════════════════════════════════════════════
def test_the_screen_is_re_derived_and_not_taken_on_trust(tmp_path: Path):
    """A SCREEN A CALLER CAN FORGET IS NOT A SCREEN.

    `extract_corpus` is handed an UNSCREENED list containing both an excluded file and an oversize
    one, exactly as a hand-assembled caller would. Neither may reach the pool. The previous attempt
    filtered in the CLI only, and no test drove that hand-off at all.
    """
    keep = write(tmp_path, "lib/Lib/Keep.lean")
    gen = write(tmp_path, "lib/Lib/Gen/Table.lean")
    dump = write(tmp_path, "lib/Lib/Dump.lean", "x" * 5_000)
    s = source(tmp_path, "lib", "Lib", exclude_paths=("Lib/Gen/",))

    class P:
        mathlib_root = tmp_path / "lib"

    holder: dict = {}

    def factory(cfg):
        holder["p"] = FakePool(cfg, lambda job: ok_result(job))
        return holder["p"]

    stats = extract_corpus(P(), tmp_path / "out", files=[keep, gen, dump], sources=[s],
                           workers=1, pool_factory=factory, progress_every=0, file_bytes_max=1_000)
    assert [j.key for j in holder["p"].seen] == ["Lib.Keep"]
    assert stats.n_requested == 1
    f = stats.filters
    assert f["n_files_skipped"] == 2
    assert f["skipped_by_source"] == {"lib": {
        "oversize": 1, "excluded_path": 1, "linguist_generated": 0,
        "bytes": 5_028, "linguist_generated_bytes": 0}}


def test_the_sources_empty_files_branch_is_screened_too(tmp_path: Path):
    """THE ROUND-2 BYPASS, closed — this is the verifier's exact reproduction.

    `all_files = [p for p in files if not owner or p in owner]`: with `sources=()` the owner map is
    empty, `not owner` is True, and every path passed unscreened — a 5,000,000-byte dump reached
    the pool while `stats.filters` reported `{file_bytes_max: 1000, file_bytes_max_from:
    'argument', n_files_skipped: 0}`. The report claimed a screen the code did not hold; now the
    cap is applied to the caller's own list on that branch, with the same skip accounting.
    """
    keep = write(tmp_path, "lib/Lib/Keep.lean")
    dump = write(tmp_path, "lib/Lib/Dump.lean", "x" * 5_000_000)

    class P:
        mathlib_root = tmp_path / "lib"

    holder: dict = {}

    def factory(cfg):
        holder["p"] = FakePool(cfg, lambda job: ok_result(job))
        return holder["p"]

    stats = extract_corpus(P(), tmp_path / "out", files=[keep, dump], sources=(),
                           workers=1, pool_factory=factory, progress_every=0, file_bytes_max=1_000)
    assert [j.key for j in holder["p"].seen] == ["Lib.Keep"], \
        "the 5,000,000-byte dump must never reach the pool under a 1,000-byte cap"
    assert stats.n_requested == 1
    f = stats.filters
    assert f["file_bytes_max"] == 1_000 and f["file_bytes_max_from"] == CAP_FROM_ARGUMENT
    assert f["n_files_skipped"] == 1, "the report must not claim a screen that was not applied"
    assert f["skipped_sample"] == [{"source": "mathlib", "path": "Lib/Dump.lean",
                                    "reason": "oversize", "size_bytes": 5_000_000}]


def test_the_run_block_names_every_skip_with_its_library_and_a_bounded_sample(tmp_path: Path):
    """A SILENT FILTER IS THE DEFECT IT PROTECTS AGAINST, so the counts reach `SUMMARY.json`.

    Per-source, because "142 files skipped" over 57 libraries locates nothing; and the path sample
    is bounded, because one repo's audit measured 420 oversize files and a summary that grows with
    the corpus stops being read.
    """
    for i in range(25):
        write(tmp_path, f"lib/Lib/Gen/T{i:02d}.lean")
    write(tmp_path, "lib/Lib/Keep.lean")
    s = source(tmp_path, "lib", "Lib", exclude_paths=("Lib/Gen/",))

    class P:
        mathlib_root = tmp_path / "lib"

    stats = extract_corpus(P(), tmp_path / "out", sources=[s], workers=1,
                           pool_factory=lambda cfg: FakePool(cfg, ok_result), progress_every=0)
    f = stats.filters
    assert f["n_files_skipped"] == 25 and f["n_files_admitted"] == 1
    assert len(f["skipped_sample"]) == 20 and f["skipped_sample_truncated"] is True
    assert all(x["source"] == "lib" and x["path"].startswith("Lib/Gen/")
               for x in f["skipped_sample"])
    assert "filters" in stats.as_dict(), "the block must reach SUMMARY.json's run section"


def test_the_degenerate_count_is_reported_per_source_and_zero_is_distinguishable(tmp_path: Path):
    """"No source opted in" and "an opted-in source found nothing trivial" are different facts."""
    write(tmp_path, "lib/Lib/A.lean")
    s_off = source(tmp_path, "lib", "Lib")
    s_on = source(tmp_path, "lib", "Lib", drop_degenerate_proofs=True)

    class P:
        mathlib_root = tmp_path / "lib"

    def run(src):
        return extract_corpus(P(), tmp_path / f"out-{src.drop_degenerate_proofs}", sources=[src],
                              workers=1, pool_factory=lambda cfg: FakePool(cfg, ok_result),
                              progress_every=0).filters

    assert run(s_off)["degenerate_screen_sources"] == []
    assert run(s_on)["degenerate_screen_sources"] == ["lib"]
    for f in (run(s_off), run(s_on)):
        assert f["n_degenerate_dropped"] == 0 and f["degenerate_dropped_by_source"] == {}


def test_the_run_report_carries_per_source_per_closer_drop_counts(tmp_path: Path):
    """M4's durable half: any future widening of the DEFAULT set must argue from these counts, so
    the run has to produce them — keyed by library AND by closer, aggregated across files."""
    write(tmp_path, "lib/Lib/A.lean")
    write(tmp_path, "lib/Lib/B.lean")
    s = source(tmp_path, "lib", "Lib", drop_degenerate_proofs=True)

    class P:
        mathlib_root = tmp_path / "lib"

    def handler(job):
        # What `extract_one` emits after `apply_degenerate_screen`, per file. Two files so the
        # aggregation across records is exercised, not just the copy of one.
        n = {"Lib.A": ({"by decide": 2, ":= rfl": 1}, 3), "Lib.B": ({"by decide": 1}, 1)}[job.key]
        return ok_result(job, library="lib", n_degenerate_dropped=n[1],
                         degenerate_dropped_closers=n[0])

    stats = extract_corpus(P(), tmp_path / "out", sources=[s], workers=1,
                           pool_factory=lambda cfg: FakePool(cfg, handler), progress_every=0)
    f = stats.filters
    assert f["n_degenerate_dropped"] == 4
    assert f["degenerate_dropped_by_source"] == {"lib": {"by decide": 3, ":= rfl": 1}}


def test_the_record_row_breaks_the_drop_down_by_closer(tmp_path: Path):
    """`records.jsonl` alone must re-derive the aggregate — the narrowing had to be argued from
    grep lower bounds for want of exactly this field."""
    from scmd.lean.corpus import file_record
    from scmd.lean.extract import FileExtract

    fx = FileExtract(path=Path("Lib/A.lean"), module="Lib.A")
    rec = file_record(fx, source="theorem t : True := trivial\n", rel_path="Lib/A.lean",
                      elapsed_s=0.1, library="lib", pin="r",
                      degenerate_dropped={"by decide": 2, ":= rfl": 1})
    assert rec["n_degenerate_dropped"] == 3
    assert rec["degenerate_dropped_closers"] == {":= rfl": 1, "by decide": 2}
    clean = file_record(fx, source="x", rel_path="Lib/A.lean", elapsed_s=0.1)
    assert "n_degenerate_dropped" not in clean and "degenerate_dropped_closers" not in clean, \
        "mathlib rows must not grow keys — byte identity of the unscreened path"


def _drive_cli(monkeypatch, tmp_path: Path, argv: list[str], src: CorpusSource) -> dict:
    """Run `python -m scmd.lean.cli extract-corpus …` for real, stopping at the pool.

    Host config, `LeanPaths` and the REPL are the only things stubbed. The parser, the dispatch,
    `cmd_extract_corpus`'s own body and the hand-off into `extract_corpus` are the shipped code —
    which is the seam the previous attempt filtered at and never tested.
    """
    from scmd.lean import cli
    from scmd.lean import corpus as corpus_mod

    class P:
        mathlib_root = src.package_root

    class Cfg:
        name = "testhost"
        corpus_root = tmp_path / "corpus"

        class lean:
            sources = (src,)
            mathlib_rev = "r"
            repl_commit = "c"

    monkeypatch.setattr(cli, "_paths", lambda args: (P(), Cfg()))
    seen: dict = {}
    real = corpus_mod.extract_corpus

    def spy(paths, out_dir, **kw):
        seen.update(kw)
        return real(paths, out_dir, pool_factory=lambda cfg: FakePool(cfg, ok_result),
                    **{k: v for k, v in kw.items() if k != "on_progress"})

    monkeypatch.setattr(corpus_mod, "extract_corpus", spy)
    cli.main(argv)
    return seen


# THE THREE CLI TESTS BELOW ARE LEAN-TIER, AND THE REASON IS THE CLI'S BANNER RATHER THAN ANY
# LEAN WORK THEY DO. `scmd/lean/cli.py:1537` prints `repl @ <revision>` for EVERY subcommand before
# dispatching, and that line resolves `LeanPaths.from_host`, which raises on a host with
# `[lean] enabled = false`. So M1's CLI cannot run at all on a Lean-less host — these tests stub the
# pool, the paths and the config, and still cannot reach the code they are about.
#
# `ReplUnavailable`'s own message prescribes the fix: "A Lean test must be DESELECTED by tier on
# such a host, never skipped at runtime." Found 2026-08-25 by running the unit tier on
# `ws-rtx5080-bottom`, a borrowed GPU host with no toolchain — which is the first time this suite
# had ever been run anywhere Lean was absent. node1 and the laptop both configure Lean, so the
# marker changes nothing there; what it buys is a unit tier that is honest about what it needs.
@pytest.mark.lean
def test_the_cli_hands_the_cap_to_the_extraction_rather_than_only_printing_it(monkeypatch, tmp_path):
    """THE PRODUCTION PATH. Every test in the previous attempt drove the internal argument; none
    exercised the CLI hand-off, so a `--file-bytes-max` that reached the banner and not the run
    would have passed the whole suite."""
    write(tmp_path, "lib/Lib/Keep.lean")
    write(tmp_path, "lib/Lib/Dump.lean", "x" * 5_000)
    s = source(tmp_path, "lib", "Lib")
    seen = _drive_cli(monkeypatch, tmp_path,
                      ["extract-corpus", "--file-bytes-max", "1000", "-w", "1",
                       "--progress-every", "0", "--out", str(tmp_path / "out")], s)
    assert seen["file_bytes_max"] == 1000
    assert [p.name for p in seen["files"]] == ["Keep.lean"], \
        "the CLI's own enumeration must already be screened"


@pytest.mark.lean
def test_the_cli_default_reads_the_S19_pin_rather_than_repeating_it(monkeypatch, tmp_path):
    """`None`, not `262144`: a literal in the parser would be a second copy of the threshold, and
    moving `[S19]` would leave the shipped command on the old bound."""
    write(tmp_path, "lib/Lib/Keep.lean")
    s = source(tmp_path, "lib", "Lib")
    seen = _drive_cli(monkeypatch, tmp_path,
                      ["extract-corpus", "-w", "1", "--progress-every", "0",
                       "--out", str(tmp_path / "out")], s)
    assert seen["file_bytes_max"] is None


@pytest.mark.lean
def test_the_cli_writes_the_screen_into_SUMMARY_json(monkeypatch, tmp_path):
    """The skip counts are not a console line that scrolls away — they are committed beside the
    corpus figures, per source, with a bounded sample of paths."""
    write(tmp_path, "lib/Lib/Keep.lean")
    write(tmp_path, "lib/Lib/Gen/T.lean")
    s = source(tmp_path, "lib", "Lib", exclude_paths=("Lib/Gen/",))
    _drive_cli(monkeypatch, tmp_path,
               ["extract-corpus", "-w", "1", "--progress-every", "0",
                "--out", str(tmp_path / "out")], s)
    doc = json.loads((tmp_path / "out" / "SUMMARY.json").read_text(encoding="utf-8"))
    f = doc["run"]["filters"]
    assert f["n_files_skipped"] == 1
    assert f["skipped_sample"] == [{"source": "lib", "path": "Lib/Gen/T.lean",
                                    "reason": "excluded_path", "size_bytes": 28}]
    assert f["file_bytes_max_from"] == CAP_FROM_GATES


# ══ the emitted source list ══════════════════════════════════════════════════════════════════════
def test_the_emitter_writes_the_configured_screens_into_the_source_blocks(tmp_path: Path):
    """Regenerating the source list must not be able to lose an exclusion."""
    import sys

    sys.path.insert(0, str(repo_root() / "tools" / "corpus"))
    try:
        import acquire
    finally:
        sys.path.pop(0)

    screens = tmp_path / "screens.json"
    screens.write_text(json.dumps({
        "defaults": {"drop_degenerate_proofs": True},
        "screens": {"o/r": {"exclude_paths": ["Lib/Gen/"],
                            "degenerate_closers": ["simp", "omega"]}},
    }), encoding="utf-8")
    rec = acquire.Acquired(full_name="o/r", repo_url="", revision="a" * 40,
                           toolchain="leanprover/lean4:v4.31.0", status="built",
                           workspace="/w", package_root="/w/p", libs=["Lib"])
    out = tmp_path / "sources.toml"
    assert acquire.emit_sources_toml([rec], out, screens) == 1
    text = out.read_text(encoding="utf-8")
    assert 'exclude_paths = ["Lib/Gen/"]' in text
    assert "drop_degenerate_proofs = true" in text
    assert 'degenerate_closers = ["simp", "omega"]' in text


def test_the_emitter_refuses_closers_on_a_repo_whose_screen_is_off(tmp_path: Path):
    """The emitted source would be refused at load; the emitter says so at emit time instead."""
    import sys

    sys.path.insert(0, str(repo_root() / "tools" / "corpus"))
    try:
        import acquire
    finally:
        sys.path.pop(0)

    screens = tmp_path / "screens.json"
    screens.write_text(json.dumps({
        "defaults": {"drop_degenerate_proofs": False},
        "screens": {"o/r": {"degenerate_closers": ["simp"]}},
    }), encoding="utf-8")
    rec = acquire.Acquired(full_name="o/r", repo_url="", revision="a" * 40,
                           toolchain="leanprover/lean4:v4.31.0", status="built",
                           workspace="/w", package_root="/w/p", libs=["Lib"])
    with pytest.raises(ValueError, match="degenerate_closers"):
        acquire.emit_sources_toml([rec], tmp_path / "s.toml", screens)


def test_the_screens_path_is_anchored_to_the_repo_root_not_the_cwd():
    """A bare relative `Path("config/sources/...")` resolves against whatever cwd the operator is
    in — a FileNotFoundError wearing the right filename, or a stale copy in a second checkout."""
    import sys

    sys.path.insert(0, str(repo_root() / "tools" / "corpus"))
    try:
        import acquire
    finally:
        sys.path.pop(0)

    assert acquire.SCREENS_PATH.is_absolute()
    assert acquire.SCREENS_PATH == (
        repo_root() / "config" / "sources" / "generated-subtrees.json")
    assert acquire.SCREENS_PATH.is_file(), "the anchor must land on the committed screens file"


def test_the_emitter_refuses_an_exclusion_whose_module_tree_no_longer_exists(tmp_path: Path):
    """A screen that silently matches nothing is a screen retired by a rename."""
    import sys

    sys.path.insert(0, str(repo_root() / "tools" / "corpus"))
    try:
        import acquire
    finally:
        sys.path.pop(0)

    screens = tmp_path / "screens.json"
    screens.write_text(json.dumps({"defaults": {}, "screens": {"o/r": {
        "exclude_paths": ["Renamed/Gen/"]}}}), encoding="utf-8")
    rec = acquire.Acquired(full_name="o/r", repo_url="", revision="a" * 40,
                           toolchain="leanprover/lean4:v4.31.0", status="built",
                           workspace="/w", package_root="/w/p", libs=["Lib"])
    with pytest.raises(ValueError, match="Renamed/Gen/"):
        acquire.emit_sources_toml([rec], tmp_path / "s.toml", screens)


# ══ backward compatibility ═══════════════════════════════════════════════════════════════════════
def test_corpus_files_still_answers_the_bare_two_argument_call(tmp_path: Path):
    write(tmp_path, "mathlib/Mathlib/A.lean")
    assert [p.name for p in corpus_files(tmp_path / "mathlib")] == ["A.lean"]


def test_an_empty_enumeration_still_reports_its_cap():
    e = Enumeration(pairs=[], skipped=[], file_bytes_max=262_144, file_bytes_max_from=CAP_FROM_GATES)
    d = e.as_dict()
    assert d["n_files_skipped"] == 0 and d["file_bytes_max_from"] == CAP_FROM_GATES


# ══ (b3) the corpus_v3 source ledger ═════════════════════════════════════════════════════════════
# `config/sources/v3-exclusions.json` is the machine-readable half of the freeze's `Disposals
# applied` comment block. The prose cannot fail; these can. See the file's own `_why_this_file_exists`.
def _v3_ledger() -> dict:
    return json.loads((repo_root() / "config" / "sources" / "v3-exclusions.json")
                      .read_text(encoding="utf-8"))


def _v3_sources() -> list[dict]:
    import tomllib
    # node1.toml, not node1-v3.toml: the array moved here when corpus_v3 froze and the
    # per-command opt-in retired. The arithmetic below is unchanged — it is a property of the
    # array, not of which file holds it.
    doc = tomllib.loads((repo_root() / "config" / "hosts" / "node1.toml")
                        .read_text(encoding="utf-8"))
    return doc["lean"]["sources"]


def test_the_emitted_libs_minus_the_recorded_disposals_are_exactly_the_frozen_sources():
    """THE FREEZE'S ARITHMETIC, CHECKED. `acquire.py --emit-sources` produces one block per lib of
    every `built` repo — 82 of them — and the committed array is that minus the maintainer's
    disposals, plus the two workspace sources. Until this test the identity was a comment.

    Mutated by deleting one `[[lean.sources]]` block from node1.toml: red, naming the lib.
    """
    acquired = json.loads((repo_root() / "config" / "sources" / "v4.31-acquired.json")
                          .read_text(encoding="utf-8"))
    emitted = {lib for e in acquired["acquired"] if e["status"] == "built"
               for lib in (e.get("libs") or ())}
    dropped = set(_v3_ledger()["disposals"]["rootless_test_libs"]["libs"])
    configured = {s["subdir"] for s in _v3_sources()}

    assert len(emitted) == 82, "the emitter's output moved; the disposal arithmetic is stated on 82"
    assert dropped <= emitted, "a disposal that names no emitted lib was retired by a rename"
    assert emitted - dropped == configured - {"Mathlib", "Batteries"}
    assert len(configured) == 79


def test_every_deferred_repo_really_was_deferred_and_produced_no_lib():
    """The 8 rc2 repos are listed as disposals for completeness, and the claim that the emitter
    could never have produced them is checkable: `deferred_toolchain` with an empty `libs`."""
    acquired = json.loads((repo_root() / "config" / "sources" / "v4.31-acquired.json")
                          .read_text(encoding="utf-8"))
    by_name = {e["full_name"]: e for e in acquired["acquired"]}

    for repo in _v3_ledger()["disposals"]["deferred_toolchain"]["repos"]:
        e = by_name[repo]
        assert e["status"] == "deferred_toolchain"
        assert not e.get("libs"), f"{repo} produced a lib; it cannot be a deferred disposal"


def test_every_exclusion_names_a_configured_source_and_a_reason_from_the_vocabulary():
    """An exclusion that matches no configured source is an exclusion silently retired by a rename —
    the same failure `emit_sources_toml` raises on for an unclaimed `exclude_paths` entry. The fixed
    vocabulary is what keeps this file from becoming free-text cover for anything that stopped
    working."""
    ledger = _v3_ledger()
    names = {s["name"] for s in _v3_sources()}
    # READ THE VOCABULARY, NEVER RESTATE IT. This set was a 5-term literal here while
    # `EXCLUSION_REASONS` carried 6, so the term the loader accepted (`unbuildable_library`) was one
    # this test rejected — a guard that disagreed with the thing it guards. The JSON's own
    # `_reason_vocabulary` prose had drifted the same way and is corrected in the same commit.
    # `scmd.common.paths` is the single definition; a new term is a diff in one place.
    from scmd.common.paths import EXCLUSION_REASONS

    vocab = set(EXCLUSION_REASONS)

    exclusions = {k: v for k, v in ledger["exclusions"].items() if not k.startswith("_")}
    assert exclusions, "an empty ledger would make the accounting identity vacuous"
    for name, entry in exclusions.items():
        assert name in names, f"{name} is excluded but is not a configured source"
        assert entry["reason"] in vocab, f"{name}: {entry['reason']!r} is not in the vocabulary"
        assert entry["_why"].strip(), f"{name}: an exclusion without a reason is a silent drop"


def test_the_sources_that_currently_yield_nothing_are_not_quietly_pre_excluded():
    """`leanbridge`, `linglib` and `utils` produced nothing when this test was written, and listing
    them would have used the ledger to hide the defect it exists to expose. `env-names` refuses them
    by measurement (`own_modules_in_table`), so each had to be repaired or excluded ON THE RECORD.

    RESOLVED 2026-08-17, in the two opposite directions the original wording left open, which is why
    the assertion is now three clauses instead of one. `linglib` was REPAIRED and is admitted, so it
    must still be absent — the guard's original bite, kept whole for the one source that mattered
    (20,431 parsed pairs, 26% of the new material). `leanbridge` and `utils` were EXCLUDED on the
    record, which is the branch the rule was written to make available, so their presence is
    expected and is checked to carry the measured evidence rather than free text.

    The durable half is the last clause, and it is stronger than what this test asserted before:
    EVERY exclusion's `_why` must cite a number. A source cannot be dropped on "it does not work" —
    the ledger's whole purpose is that a disappearance is evidenced, and prose alone cannot fail.
    That is what would go red if a future session made a red sweep green by editing config.
    """
    ledger = _v3_ledger()
    exclusions = {k: v for k, v in ledger["exclusions"].items() if not k.startswith("_")}

    assert "linglib" not in exclusions, (
        "linglib was repaired, not excluded: its workspace is fully built (2,949 of 2,949 oleans; "
        "only the submodules-glob root is absent, by design) and it passed caveat 25's "
        "pre-registered near-dup pre-flight at 0.040243 against the >0.05 bar. Excluding it here "
        "would drop 26% of corpus_v3's new material and take the yield rule below its own refusal.")

    for name, reason in (("leanbridge", "unbuildable_library"), ("utils", "no_declarations")):
        assert name in exclusions, f"{name} was excluded on the record 2026-08-17; see the ledger"
        assert exclusions[name]["reason"] == reason

    for name, entry in exclusions.items():
        assert re.search(r"\d", entry["_why"]), (
            f"{name}: an exclusion whose `_why` cites no measurement is a silent drop wearing "
            f"prose. State what was counted.")


# ══ (h) the env-names header drop list ═══════════════════════════════════════════════════════════
def test_every_dropped_module_names_a_configured_source_and_carries_its_measurement():
    """A drop list that has drifted off its source is a list that reads as though it still applies.

    `source_module_drops` removes modules from a source's `env-names` IMPORT HEADER, which is the
    one place a single bad module costs a whole source its name table. That makes it exactly the
    kind of file that could quietly narrow the corpus, so every entry must name a configured source
    and state what it measured — an empty list or a missing `_why` raises in the loader.
    """
    from scmd.common.paths import source_module_drops

    drops = source_module_drops()
    names = {s["name"] for s in _v3_sources()}

    assert drops, "an empty drop file would make this test vacuous; linglib needs one"
    for source_name, mods in drops.items():
        assert source_name in names, f"{source_name} has a drop list but is not a configured source"
        assert mods, f"{source_name}: an entry that drops nothing is a claim with no content"
        assert len(set(mods)) == len(mods), f"{source_name}: the drop list repeats a module"
        for m in mods:
            assert m.startswith(source_name[:1].upper()) or "." in m, (
                f"{source_name}: {m!r} does not look like a module name")


def test_the_linglib_drop_list_is_the_measured_collision_set_and_not_a_convenience():
    """linglib carries 26% of corpus_v3's new material, so its drop list is the one that could be
    abused to make a red sweep green. Two properties pin it to the measurement.

    It is SMALL — a collision set, not a subtree someone found inconvenient. And it CONTAINS the
    module the bisect actually caught: `InsertionLieDuality`, which imports cleanly alone and fails
    in company because it re-declares `Coalgebra.Repr.mul`, a name mathlib also declares. If a later
    session widens this list to fix a different problem, both clauses go red.
    """
    from scmd.common.paths import source_module_drops

    mods = source_module_drops()["linglib"]

    assert "Linglib.Core.Algebra.RootedTree.InsertionLieDuality" in mods
    assert len(mods) <= 20, (
        f"{len(mods)} modules dropped from linglib's header. The measured collision set is 10 of "
        "2,948; a list this size is no longer a collision set and needs its own measurement.")
