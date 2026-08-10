"""The corpus_v3 source layer: the Reservoir cohort, the content audit, and the ambient boundary.

WHY THE POSITIVE CONTROLS ARE THE POINT OF THIS FILE
────────────────────────────────────────────────────
Two of the three instruments here report a COUNT that is legitimately zero most of the time —
`generated_files` and `oversize_files` — and a detector that never fires is indistinguishable from
one that is broken. The S16 pre-flight paid for that lesson once already (`EvalHarness._draw`'s
`getattr(obj, "attr", None)` guard SKIPPED and read exactly like a success), so each is exercised
against a case that must trip it. The cohort-wide "0 linguist-generated files" is only evidence
because `test_the_generated_detector_fires_on_a_real_gitattributes` shows the detector can fire.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from scmd.common.paths import CorpusSource, LeanConfig
from scmd.lean.ambient import AMBIENT_V1, DEFAULT_PREMISE_PREFIXES, NameUniverse

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "corpus"))
import source_audit as sa  # noqa: E402
import reservoir_cohort as rc  # noqa: E402


# ══ the ambient boundary ═════════════════════════════════════════════════════════════════════════
def test_the_ambient_digest_survives_the_scalar_becoming_a_tuple():
    """`AMBIENT_V1` describes the corpus_v2 TASK and is history; the refactor must not move it.

    The field went `premise_module_prefix: str` -> `premise_module_prefixes: tuple[str, ...]`, and
    the digest is preserved by keeping the WIRE FORMAT rather than the type: the key stays singular
    and the value is comma-joined, so a one-element tuple serialises byte-identically. Same trick as
    `corpus_id`'s one-source encoding, and the reason both refactors can land inert.
    """
    assert AMBIENT_V1.digest == "0d7206a64be4000c"
    assert AMBIENT_V1.premise_module_prefixes == ("Mathlib.",)


def test_an_undeclared_library_is_silently_ambient_which_is_why_this_is_a_test():
    """THE corpus_v3 hazard. It does not raise, so it has to be asserted.

    A source whose prefix is not declared has its declarations become part of `A` — free, never
    occupying one of K=64 `BASE` slots, no error and no log line. The resulting corpus has empty
    dependency sets for that library and entirely plausible aggregate numbers.
    """
    rows = [("Mathlib.thm", "Mathlib.Order.Basic", "t"), ("PFR.thm", "PFR.Main", "t")]
    narrow = NameUniverse.from_rows(rows)
    wide = NameUniverse.from_rows(rows, premise_prefixes=("Mathlib.", "PFR."))

    assert narrow.is_ambient("PFR.thm") and not narrow.is_premise("PFR.thm")
    assert wide.is_premise("PFR.thm") and not wide.is_ambient("PFR.thm")
    # Widening must not disturb anything already inside the boundary.
    assert wide.is_premise("Mathlib.thm") == narrow.is_premise("Mathlib.thm")


def test_the_premise_boundary_is_the_union_over_sources():
    """A PFR theorem cites mathlib lemmas, so the boundary a row is scored against is the union.

    What is per-source is the NAME TABLE — which constants exist, in which module — because that is
    what differs between two toolchains. The prefix set is global and only ever grows.
    """
    def src(name: str, sub: str) -> CorpusSource:
        return CorpusSource(name=name, library_root=Path("/w"), package_root=Path("/w") / name,
                            subdir=sub, rev="0" * 40, toolchain="leanprover/lean4:v4.31.0")

    cfg = LeanConfig(enabled=True, toolchain_bin=None, library_root=None, mathlib_root=None,
                     mathlib_rev=None, toolchain=None, repl_dir=None, repl_commit=None,
                     sources=(src("mathlib", "Mathlib"), src("pfr", "PFR")))
    assert cfg.premise_prefixes == ("Mathlib.", "PFR.")
    assert cfg.source("pfr") is not None and cfg.source("nope") is None


def test_one_source_reproduces_the_default_boundary_exactly():
    """The inert-refactor property at the boundary layer: one source == what corpus_v2 saw."""
    cfg = LeanConfig(enabled=True, toolchain_bin=None, library_root=Path("/w"),
                     mathlib_root=Path("/w/mathlib"), mathlib_rev="a" * 40,
                     toolchain="leanprover/lean4:v4.31.0", repl_dir=None, repl_commit=None,
                     sources=(CorpusSource(name="mathlib", library_root=Path("/w"),
                                           package_root=Path("/w/mathlib"), subdir="Mathlib",
                                           rev="a" * 40, toolchain="leanprover/lean4:v4.31.0"),))
    assert cfg.premise_prefixes == DEFAULT_PREMISE_PREFIXES


# ══ the content audit's detectors ════════════════════════════════════════════════════════════════
GITATTRIBUTES = """\
equational_theories/Generated/TrivialBruteforce/theorems/*.lean linguist-generated
equational_theories/Generated/FinitePoly/Refutation*.lean linguist-generated
equational_theories/Generated/Equation1.lean linguist-generated
"""


def test_the_generated_detector_fires_on_a_real_gitattributes(tmp_path: Path):
    """Verbatim patterns from `teorth/equational_theories`, which is the canonical case.

    That repo reports 2.65 MB through GitHub's `/languages` API against 9.94 MB in the raw tree,
    because the API applies these marks silently. The consequence for corpus_v3 is that byte counts
    cannot come from that API at all — they have to be measured on a checkout, which is what this
    detector is for. Without this control, the cohort-wide zero would be unfalsifiable.
    """
    (tmp_path / ".gitattributes").write_text(GITATTRIBUTES)
    gen = tmp_path / "equational_theories" / "Generated" / "FinitePoly"
    gen.mkdir(parents=True)
    (gen / "Refutation42.lean").write_text("theorem a : True := trivial\n")
    (tmp_path / "equational_theories" / "Generated" / "Equation1.lean").write_text(
        "theorem b : True := trivial\n")
    (tmp_path / "Handwritten.lean").write_text("theorem c : True := trivial\n")

    assert len(sa.linguist_generated_globs(tmp_path)) == 3
    a = sa.audit_tree(tmp_path, "control", "rev", sa.DEFAULT_FILE_BYTES_MAX)
    assert a.lean_files == 3
    assert a.generated_files == 2, "the marked tree was counted as ordinary source"
    assert a.counted_files == 1 and a.proof_decls == 1


def test_the_oversize_guard_fires_at_the_bound(tmp_path: Path):
    """`CBirkbeck/LeanBridge` would inject LMFDB tables at 56.4 MB a file. The bound is taken from
    mathlib rather than invented: its LARGEST file over all 8,169 is 75,441 bytes."""
    (tmp_path / "big.lean").write_text("-- x\n" + "theorem t : True := trivial\n" * 20_000)
    (tmp_path / "small.lean").write_text("theorem s : True := trivial\n")
    a = sa.audit_tree(tmp_path, "control", "rev", sa.DEFAULT_FILE_BYTES_MAX)
    assert len(a.oversize_files) == 1 and a.oversize_bytes > sa.DEFAULT_FILE_BYTES_MAX
    assert a.proof_decls == 1, "an oversize file must not contribute declarations"


def test_staging_subtrees_are_detected_because_they_are_the_duplicate_vector(tmp_path: Path):
    """Carleson self-reports 9.6k of its 35.6k lines are destined for upstreaming. A lemma proved
    there AND already in mathlib is two examples, one name, two proofs — straight across the
    train/test boundary that `novel_premises` exists to hold."""
    d = tmp_path / "Carleson" / "ForMathlib"
    d.mkdir(parents=True)
    (d / "Extra.lean").write_text("theorem up : True := trivial\n")
    (tmp_path / "Own.lean").write_text("theorem own : True := trivial\n")
    a = sa.audit_tree(tmp_path, "control", "rev", sa.DEFAULT_FILE_BYTES_MAX)
    assert a.staging_files == 1 and 0 < a.staging_bytes < a.counted_bytes


# ══ the lexical pass ═════════════════════════════════════════════════════════════════════════════
def test_comments_do_not_contribute_declarations_or_sorries():
    """A naive file-level `grep sorry` scores 27 of mathlib's own 8,169 files, essentially all of
    them docstrings and tactic documentation. Nesting matters: Lean nests `/- -/`, unlike C."""
    src = sa.strip_comments(
        "/- theorem ghost : True := sorry\n"
        "   /- nested -/ still inside -/\n"
        "theorem real : True := trivial  -- sorry in a line comment\n"
        'def s := "a -- b"\n'
    )
    assert "ghost" not in src and "still inside" not in src
    assert "real" in src
    assert "sorry" not in src
    assert "a -- b" in src, "a `--` inside a string literal must not start a comment"


@pytest.mark.parametrize("decl,is_sorry", [
    ("theorem a : True := by sorry", True),
    ("lemma b : True := by trivial", False),
    ("@[simp] protected theorem c : True := by\n  sorry", True),
    ("theorem d : True := by exact sorryAx _", False),   # not a whole token
    ("theorem e : True := by have my_sorry := 1; trivial", False),
])
def test_sorry_is_matched_as_a_whole_token(tmp_path: Path, decl: str, is_sorry: bool):
    (tmp_path / "f.lean").write_text(decl + "\n")
    a = sa.audit_tree(tmp_path, "control", "rev", sa.DEFAULT_FILE_BYTES_MAX)
    assert a.proof_decls == 1
    assert a.sorry_proof_decls == (1 if is_sorry else 0)


# ══ the cohort selection rule ════════════════════════════════════════════════════════════════════
def _builds(tmp_path: Path, rows: list[dict]) -> Path:
    pkg = tmp_path / "owner" / "pkg"
    pkg.mkdir(parents=True)
    (pkg / "metadata.json").write_text(json.dumps(
        {"name": "pkg", "owner": "owner", "fullName": "owner/pkg", "stars": 1,
         "sources": [{"gitUrl": "https://example.invalid/owner/pkg"}]}))
    (pkg / "builds.json").write_text(json.dumps({"schemaVersion": "1.2.0", "data": rows}))
    return tmp_path


def test_an_as_committed_build_beats_a_newer_one_that_needed_an_update(tmp_path: Path):
    """The rule this got WRONG first, and the bug was not cosmetic.

    `compfiles` has four v4.31.0 builds with `requiredUpdate = true` sitting on top of a clean one
    from 2026-06-17, and `pfr` has the same shape. "Most recent wins" picks the revision whose
    committed manifest does NOT build — so checking it out and building it as committed reproduces
    the manifest, not the build, and the provenance chain has a hole in it. Preferring as-committed
    costs a snapshot a few weeks older, which for a training corpus is nothing.
    """
    root = _builds(tmp_path, [
        {"built": True, "requiredUpdate": True, "toolchain": "leanprover/lean4:v4.31.0",
         "runAt": "2026-07-11T00:00:00Z", "revision": "newer_but_updated"},
        {"built": True, "requiredUpdate": False, "toolchain": "leanprover/lean4:v4.31.0",
         "runAt": "2026-06-17T00:00:00Z", "revision": "older_but_clean"},
    ])
    cands, counters = rc.select(root, "leanprover/lean4:v4.31")
    assert len(cands) == 1
    assert cands[0].revision == "older_but_clean" and cands[0].as_committed
    assert counters["built_at_pin"] == 1 and counters["as_committed"] == 1


def test_a_missing_required_update_field_is_read_as_needing_one(tmp_path: Path):
    """The field arrived in a later schema version. An unknown must not be admitted as if clean."""
    root = _builds(tmp_path, [
        {"built": True, "toolchain": "leanprover/lean4:v4.31.0",
         "runAt": "2026-07-11T00:00:00Z", "revision": "unknown_provenance"},
    ])
    cands, _ = rc.select(root, "leanprover/lean4:v4.31")
    assert len(cands) == 1 and not cands[0].as_committed


def test_a_failed_build_is_not_a_candidate(tmp_path: Path):
    root = _builds(tmp_path, [
        {"built": False, "requiredUpdate": False, "toolchain": "leanprover/lean4:v4.31.0",
         "runAt": "2026-07-11T00:00:00Z", "revision": "did_not_build"},
    ])
    cands, counters = rc.select(root, "leanprover/lean4:v4.31")
    assert cands == [] and counters.get("built_at_pin", 0) == 0
