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


# ══ S20: multi-source enumeration, splits and identity ═══════════════════════════════════════════
from scmd.common.ids import corpus_id  # noqa: E402
from scmd.data.splits import SplitError, file_split_multi, owning_source  # noqa: E402
from scmd.lean.corpus import corpus_files, corpus_files_by_source  # noqa: E402


def _src(root: Path, name: str, sub: str, rev: str = "0" * 40) -> CorpusSource:
    return CorpusSource(name=name, library_root=root, package_root=root / name, subdir=sub,
                        rev=rev, toolchain="leanprover/lean4:v4.31.0")


def _tree(root: Path, name: str, sub: str, files: list[str]) -> CorpusSource:
    for f in files:
        p = root / name / sub / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("theorem t : True := trivial\n")
    return _src(root, name, sub)


# ── corpus_id: the property that keeps the project's measured history valid ──────────────────────
_BASE = dict(mathlib_rev="fabf563a7c95a166b8d7b6efca11c8b4dc9d911f", repl_commit="0cc6026",
             ambient_version=1, tokenizer_id_="t", build_config={"lp": 80})


def test_a_one_mathlib_source_list_hashes_exactly_what_the_scalar_hashed():
    """`6776fcb5c8fd4521` and `9831f3a0501bc66a` are pinned and every report is keyed to them.

    A refactor that moved either would silently invalidate the project's entire measured history,
    R4's two completed arms included — so the one-source list must not merely *look* equivalent,
    it must hash to the same bytes. `sources` never enters the hashed object in that case.
    """
    assert corpus_id(**_BASE) == corpus_id(**_BASE, sources=[("mathlib", _BASE["mathlib_rev"])])


def test_a_second_source_changes_the_corpus_id():
    """Correctly and unavoidably: a corpus over a different set of libraries is a different task."""
    one = corpus_id(**_BASE, sources=[("mathlib", _BASE["mathlib_rev"])])
    two = corpus_id(**_BASE, sources=[("mathlib", _BASE["mathlib_rev"]), ("pfr", "01c9b666")])
    assert one != two


def test_source_order_is_part_of_the_identity():
    a = corpus_id(**_BASE, sources=[("mathlib", "r1"), ("pfr", "r2")])
    b = corpus_id(**_BASE, sources=[("pfr", "r2"), ("mathlib", "r1")])
    assert a != b, "an ordered list must hash as ordered — the first source is the primary one"


# ── enumeration ──────────────────────────────────────────────────────────────────────────────────
def test_one_source_enumerates_byte_identically_to_the_scalar_call(tmp_path: Path):
    s = _tree(tmp_path, "mathlib", "Mathlib", ["A.lean", "B/C.lean", "B/D.lean"])
    assert [p for _, p in corpus_files_by_source([s])] == corpus_files(s.package_root)


def test_each_source_keeps_its_own_sorted_order_and_the_prefix_is_stable(tmp_path: Path):
    """The mathlib prefix of a multi-source list is the single-source list, which is what lets
    `[S20].holdout_file_count = 408` hold across the change instead of being re-derived."""
    m = _tree(tmp_path, "mathlib", "Mathlib", ["Z.lean", "A.lean"])
    p = _tree(tmp_path, "pfr", "PFR", ["Main.lean"])
    pairs = corpus_files_by_source([m, p])
    assert [x.name for x, _ in pairs] == ["mathlib", "mathlib", "pfr"]
    assert [q for _, q in pairs][:2] == corpus_files(m.package_root)


# ── owning_source: the silent-fallthrough this replaces ──────────────────────────────────────────
def test_a_file_belonging_to_no_source_raises_instead_of_being_undated(tmp_path: Path):
    """The single-library code fell through silently. `temporal_split` computed
    `rel = f.relative_to(root) if f.startswith(root) else f`, so a file outside the one root kept
    its ABSOLUTE path, missed every key in `dates`, was treated as undated, sorted oldest and landed
    in TRAIN — a held-out-by-date file quietly training, with no error and no log line."""
    m = _tree(tmp_path, "mathlib", "Mathlib", ["A.lean"])
    with pytest.raises(SplitError, match="belongs to no configured corpus source"):
        owning_source(tmp_path / "elsewhere" / "X.lean", [m])


def test_the_longest_matching_package_root_wins(tmp_path: Path):
    """A package root can sit INSIDE another source's workspace — `<ws>/.lake/packages/mathlib` is
    under `<ws>` — which is exactly the layout a first-party library plus its deps produces."""
    outer = CorpusSource(name="ws", library_root=tmp_path, package_root=tmp_path,
                         subdir="Ws", rev="0" * 40, toolchain="tc")
    inner = CorpusSource(name="mathlib", library_root=tmp_path,
                         package_root=tmp_path / ".lake" / "packages" / "mathlib",
                         subdir="Mathlib", rev="0" * 40, toolchain="tc")
    f = tmp_path / ".lake" / "packages" / "mathlib" / "Mathlib" / "A.lean"
    f.parent.mkdir(parents=True)
    f.write_text("theorem t : True := trivial\n")
    assert owning_source(f, [outer, inner]).name == "mathlib"
    assert owning_source(f, [inner, outer]).name == "mathlib", "order must not decide it"


# ── file split ───────────────────────────────────────────────────────────────────────────────────
def test_the_file_split_holds_out_each_source_separately(tmp_path: Path):
    """Per-source, NOT one shuffle over the concatenation: a global shuffle would renumber mathlib's
    holdout and `[S20].holdout_file_count = 408` would go red for a reason unrelated to mathlib."""
    m = _tree(tmp_path, "mathlib", "Mathlib", [f"M{i}.lean" for i in range(40)])
    p = _tree(tmp_path, "pfr", "PFR", [f"P{i}.lean" for i in range(40)])
    decl_files = {f"d{i}": str(q) for i, (_, q) in enumerate(corpus_files_by_source([m, p]))}

    both = file_split_multi(decl_files, [m, p])
    held = {decl_files[d] for d in both.test}
    # 40 // 20 = 2 per source, so 4 total, and both libraries are represented.
    assert len(held) == 4
    assert any("/Mathlib/" in h for h in held) and any("/PFR/" in h for h in held)

    # mathlib's own held-out set is unchanged by pfr's presence — the property the gate rests on.
    only_m = {k: v for k, v in decl_files.items() if "/Mathlib/" in v}
    assert ({decl_files[d] for d in file_split_multi(only_m, [m]).test}
            == {h for h in held if "/Mathlib/" in h})


# ══ the admission rubric ═════════════════════════════════════════════════════════════════════════
# `source_admit.py` is the producer `[S19]`'s eight `required_measurements` did not have. Its whole
# job is arithmetic over two committed JSONs, which is what makes `cohort_re_derives` checkable —
# so these tests pin the arithmetic, not the ecosystem.
import source_admit as sad  # noqa: E402

_GATES = Path(__file__).resolve().parents[2] / "config" / "gates.toml"


def _s19_thresholds() -> dict:
    import tomllib
    return tomllib.loads(_GATES.read_text(encoding="utf-8"))["S19"]["thresholds"]


def _audit_row(**kw) -> dict:
    base = dict(full_name="x/y", revision="d" * 40, ok=True, proof_decls=0, sorry_proof_decls=0,
                sorry_frac=0.0, counted_bytes=0, counted_files=0, staging_bytes=0,
                generated_bytes=0, oversize_files=[], oversize_bytes=0)
    return base | kw


def test_admission_counts_proofs_not_the_ratio():
    """Pre-registration change 15. A repo is judged on the proofs it HAS.

    `teorth/analysis` is the case the old rule and the new one disagree about in principle: 2,537
    theorems at a 0.481 `sorry` rate is 1,317 real proofs, which under "all proofs are admitted"
    is content. The ratio bar rejected it for a property that costs nothing to carry.
    """
    g = _s19_thresholds()
    analysis = _audit_row(proof_decls=2537, sorry_proof_decls=1220, sorry_frac=0.481)
    assert sad.usable(analysis) == 1317
    assert sad.admit(analysis, g)[0], "the yield rule admits a textbook's proved half"
    assert analysis["sorry_frac"] > g["source_sorry_frac_max"], "…which the ratio bar refused"


def test_a_repo_with_no_proofs_is_still_rejected():
    """The bar that does the work, and the one the cohort's tooling actually fails.

    `LSpec` audits at 0 usable declarations and `aesop` at 5 — a test framework and a tactic
    library. `source_sorry_frac_max` cannot see either: a repo with no theorems has a `sorry` rate
    of exactly zero and sails through.
    """
    g = _s19_thresholds()
    lspec = _audit_row(proof_decls=0, sorry_proof_decls=0, sorry_frac=0.0)
    ok, why = sad.admit(lspec, g)
    assert not ok and "usable_proof_decls 0" in why


def test_a_failed_audit_is_never_admitted():
    """`ok = False` must not reach the acquisition list however good its other fields look.

    A fetch timeout leaves every count at its default, and defaults are zero — so this would be
    rejected by the yield bar anyway. It is asserted separately because the two reasons are
    independent, and a future rubric that admits on some other field must not inherit a hole.
    """
    g = _s19_thresholds()
    broken = _audit_row(ok=False, error="fetch timeout >600s", proof_decls=99999)
    ok, why = sad.admit(broken, g)
    assert not ok and "audit failed" in why


def test_oversize_files_is_a_list_and_reading_it_as_a_count_is_silent():
    """`SourceAudit.oversize_files` holds `"path (n B)"` strings. `sum()` over them raises, but any
    truthiness test succeeds — so a repo with 420 oversize files would report `1`."""
    assert sad.n_oversize(_audit_row(oversize_files=["a (1 B)", "b (2 B)"])) == 2
    assert sad.n_oversize(_audit_row(oversize_files=[])) == 0
    assert sad.n_oversize(_audit_row(oversize_files=7)) == 7, "an already-counted field passes through"


def test_the_committed_admitted_list_re_derives_from_the_committed_audit():
    """`cohort_re_derives`, one layer up: the acquisition list is a FUNCTION of the two JSONs.

    An acquisition list that cannot be recomputed is a hand-picked list wearing a tool's name. This
    recomputes it and compares membership, so a hand edit to the committed file is a red test.
    """
    root = Path(__file__).resolve().parents[2] / "config" / "sources"
    audit = json.loads((root / "v4.31-audit.json").read_text())
    admitted = json.loads((root / "v4.31-admitted.json").read_text())
    g = _s19_thresholds()

    want = {s["full_name"] for s in audit["sources"] if sad.admit(s, g)[0]}
    assert {r["full_name"] for r in admitted["admitted"]} == want
    assert len(want) + len(admitted["rejected"]) == audit["audited"]
    # `audited_ge_admitted`: an admission with no measurement behind it is the stop clause's case.
    assert audit["audited"] >= len(want)


def test_the_admitted_list_is_ordered_so_stopping_early_never_re_selects():
    """Descending usable declarations IS the acquisition rule, which is why no N is pinned.

    A fixed top-N would be a second decision taken after seeing the list; an order is a decision
    taken before it. Any prefix of this list is the best prefix of that length.
    """
    admitted = json.loads((Path(__file__).resolve().parents[2] / "config" / "sources"
                           / "v4.31-admitted.json").read_text())["admitted"]
    counts = [r["usable_proof_decls"] for r in admitted]
    assert counts == sorted(counts, reverse=True)


def test_the_named_controls_are_corpora_and_the_stop_clause_said_otherwise():
    """The first draw of `[S19]`'s control, pinned so the correction cannot be quietly undone.

    The clause called these skeletons — "deliberately incomplete", "statements with no proofs at
    all". Measured through the same `audit_tree`: con-nf has ZERO sorries in 2,844 theorems and
    equational_theories two in 8,617. They are outside cohort A by PIN (v4.21.0-rc3, v4.29.1), not
    by content, which makes them cohort-B acquisition candidates rather than controls. So the row
    that gates is `control_sorry_frac_spread` — does the instrument discriminate — and the admitted
    count is reported.
    """
    p = Path(__file__).resolve().parents[2] / "config" / "sources" / "negative-controls.json"
    if not p.exists():
        pytest.skip("negative-controls.json is emitted by `source_audit.py --repos` (network)")
    g = _s19_thresholds()
    by = {s["full_name"]: s for s in json.loads(p.read_text())["sources"]}

    assert len(by) >= g["control_repos_audited_min"]
    assert by["leanprover-community/con-nf"]["sorry_proof_decls"] == 0
    assert sad.usable(by["teorth/equational_theories"]) > 8_000
    assert sad.usable(by["google-deepmind/formal-conjectures"]) > 1_000, "'no proofs at all' is false"
    assert all(sad.admit(s, g)[0] for s in by.values()), "all four are corpora under the yield rule"

    fracs = [s["sorry_frac"] for s in by.values()]
    assert max(fracs) - min(fracs) >= g["control_sorry_frac_spread_min"], (
        "a pass that populated no field returns one value for every repo; the SPREAD is what "
        "distinguishes measuring from reporting")


# ══ the wiring: every seam is inert for ONE source and correct for two ═══════════════════════════
from scmd.common.paths import read_lake_manifest  # noqa: E402
from scmd.lean.extract import module_name_of  # noqa: E402
from scmd.data.nearmiss import module_path  # noqa: E402


def _pkg(root: Path, name: str, subdir: str, rev: str = "d" * 40) -> CorpusSource:
    return CorpusSource(name=name, library_root=root, package_root=root / ".lake/packages" / name,
                        subdir=subdir, rev=rev, toolchain="leanprover/lean4:v4.31.0")


def test_a_package_absent_from_the_anchor_list_gets_a_bare_filename(tmp_path: Path):
    """THE DEFECT the source list replaces, pinned as a positive control.

    `module_name_of`'s anchor tuple is a closed six-name list — `Mathlib, Batteries, Std, Aesop, Qq,
    Plausible` — and the pinned workspace resolves TEN packages. A path it cannot anchor falls
    through to `p.stem`: a bare filename that is a plausible-looking module name resolving to
    nothing. Silent, and downstream it is a module whose deps never join.
    """
    slt = tmp_path / ".lake/packages/SLT/SLT/Dudley.lean"
    assert module_name_of(slt) == "Dudley", "the legacy walk still returns the bare stem"
    assert module_name_of(slt, sources=[_pkg(tmp_path, "SLT", "SLT")]) == "SLT.Dudley"


def test_module_names_are_unchanged_for_mathlib_with_and_without_sources(tmp_path: Path):
    """The inert half. Every record in `extract_v2/records.jsonl` was written through the anchor
    walk, so a mathlib path must resolve identically by either route or the resume set misses."""
    m = _pkg(tmp_path, "mathlib", "Mathlib")
    p = m.package_root / "Mathlib" / "Logic" / "Lemmas.lean"
    assert module_name_of(p) == "Mathlib.Logic.Lemmas"
    assert module_name_of(p, sources=[m]) == "Mathlib.Logic.Lemmas"


def test_the_longest_package_root_wins(tmp_path: Path):
    """A package vendored underneath another must not be claimed by the outer one — the same
    longest-match rule `owning_source` uses, and for the same reason."""
    outer = _pkg(tmp_path, "mathlib", "Mathlib")
    inner = CorpusSource(name="inner", library_root=tmp_path,
                         package_root=outer.package_root / "vendor" / "inner",
                         subdir="Inner", rev="e" * 40, toolchain="leanprover/lean4:v4.31.0")
    f = inner.package_root / "Inner" / "A.lean"
    assert module_name_of(f, sources=[outer, inner]) == "Inner.A"
    assert module_name_of(f, sources=[inner, outer]) == "Inner.A", "order must not decide it"


def test_module_path_is_the_inverse_and_picks_the_package_by_prefix(tmp_path: Path):
    """`module_path` joined the WHOLE module name onto `mathlib_root`, so `SLT.Dudley` resolved to
    `<mathlib_root>/SLT/Dudley.lean` — a path under the wrong package that does not exist, and the
    caller reads a missing file. The prefix that picks the package is the same one `NameUniverse`
    uses for premise-vs-ambient, so the two cannot disagree."""
    m, slt = _pkg(tmp_path, "mathlib", "Mathlib"), _pkg(tmp_path, "SLT", "SLT")
    assert module_path("SLT.Dudley", m.package_root) == m.package_root / "SLT/Dudley.lean"
    assert module_path("SLT.Dudley", m.package_root, sources=[m, slt]) == \
        slt.package_root / "SLT/Dudley.lean"
    # round trip
    p = module_path("Mathlib.Logic.Lemmas", m.package_root, sources=[m, slt])
    assert module_name_of(p, sources=[m, slt]) == "Mathlib.Logic.Lemmas"


def test_the_lake_manifest_names_packages_the_anchor_tuple_never_did(tmp_path: Path):
    """The workspace already knows what it contains and nothing in `scmd/` had ever asked it."""
    (tmp_path / "lake-manifest.json").write_text(json.dumps({"version": "1.2.0", "packages": [
        {"name": "mathlib", "rev": "f" * 40}, {"name": "SLT", "rev": "2" * 40},
        {"name": "proofwidgets", "rev": "3" * 40}]}))
    got = read_lake_manifest(tmp_path)
    assert got == {"mathlib": "f" * 40, "SLT": "2" * 40, "proofwidgets": "3" * 40}
    assert read_lake_manifest(tmp_path / "nope") == {}, "a Lean-disabled host has no workspace"


def test_a_record_carries_its_library_only_when_there_is_one(tmp_path: Path):
    """corpus_v2's `records.jsonl` must stay byte-identical, so the keys are OMITTED when empty."""
    from scmd.lean.corpus import file_record
    from scmd.lean.extract import FileExtract

    ex = FileExtract(path=tmp_path / "A.lean", module="Mathlib.A")
    plain = file_record(ex, source="theorem t : True := trivial\n", rel_path="Mathlib/A.lean",
                        elapsed_s=0.1, keep_decls=False)
    assert "library" not in plain and "pin" not in plain

    tagged = file_record(ex, source="theorem t : True := trivial\n", rel_path="Batteries/A.lean",
                         elapsed_s=0.1, keep_decls=False, library="batteries", pin="9647daaa8c")
    assert tagged["library"] == "batteries" and tagged["pin"] == "9647daaa8c"


def test_verify_pins_checks_the_workspace_pin_not_the_project_pin(tmp_path: Path):
    """A corpus_v3 source at another toolchain would have failed at session start for correctly
    being what it says it is — the pin is a property of the WORKSPACE, not of the project."""
    from scmd.lean.repl import LeanPaths, verify_pins
    from scmd.common.schemas import PINNED_LEAN_TOOLCHAIN

    (tmp_path / "lean-toolchain").write_text("leanprover/lean4:v4.29.1\n")
    default = LeanPaths(library=tmp_path, repl_dir=tmp_path / "repl")
    assert any("expected" in p and PINNED_LEAN_TOOLCHAIN in p for p in verify_pins(default))

    own = LeanPaths(library=tmp_path, repl_dir=tmp_path / "repl",
                    expect_toolchain="leanprover/lean4:v4.29.1")
    assert not any("lean-toolchain" in p for p in verify_pins(own))


def test_the_env_names_table_is_per_source_and_mathlibs_path_does_not_move(tmp_path: Path):
    """`A` is per-source and CANNOT be merged: at a different toolchain it is a different set, with
    names moving between `Init.*` (ambient, free) and `Mathlib.*` (premise, must occupy a slot). A
    row scored against a foreign `A` can be unprovable from its own BASE while `sufficiency_frac`
    still reads 1.0. mathlib keeps the historic filename so corpus_v2's table does not re-dump."""
    import argparse

    from scmd.lean.cli import _env_names_path

    cfg = type("C", (), {"data_root": tmp_path})()
    args = argparse.Namespace(names="")
    assert _env_names_path(args, cfg).name == "env_names_v1.tsv"
    assert _env_names_path(args, cfg, "mathlib").name == "env_names_v1.tsv"
    assert _env_names_path(args, cfg, "batteries").name == "env_names_v1.batteries.tsv"


# ══ the ambient version: computed from the boundary, never the constant ══════════════════════════
from scmd.lean.ambient import ambient_version_of  # noqa: E402


def test_the_ambient_version_is_computed_and_the_constant_never_moves():
    """`AMBIENT_V1` is BUILT from the `AMBIENT_VERSION` constant, so flipping the constant to 2
    would silently rewrite what `AMBIENT_V1` is while every consumer kept its name — the digest
    `0d7206a64be4000c` is baked into every S15 oracle figure and both of R4's completed arms.
    `[S21].ambient_version = 2` is therefore satisfied through `corpus_id`'s input, computed from
    the premise boundary, with the constant untouched."""
    from scmd.common.schemas import AMBIENT_VERSION

    assert AMBIENT_VERSION == 1, "the constant is load-bearing and frozen"
    assert AMBIENT_V1.digest == "0d7206a64be4000c"
    assert ambient_version_of(("Mathlib.",)) == 1, "the corpus_v1/v2 boundary"
    assert ambient_version_of(("Mathlib.", "Batteries.")) == 2, "any widening is version 2"
    assert ambient_version_of(("Batteries.", "Mathlib.")) == 2, "order does not make it v1"


def test_a_widened_boundary_moves_the_corpus_id_through_the_version():
    """The second of the exactly-two inputs that move `corpus_id` for a two-source build (the other
    is the `sources` list). Asserted apart from `sources` so a regression in either is named."""
    from scmd.common.ids import corpus_id

    v1 = corpus_id(**_BASE)
    v2 = corpus_id(**{**_BASE, "ambient_version": ambient_version_of(("Mathlib.", "Batteries."))})
    assert v1 != v2
    assert corpus_id(**{**_BASE, "ambient_version": ambient_version_of(("Mathlib.",))}) == v1


def test_build_manifest_defaults_keep_the_legacy_path_byte_identical(tmp_path: Path):
    """`build_manifest` with no `ambient_version` and no `sources` must hash what it always hashed —
    the same trick as the `sources` key, stated for the new parameter."""
    from scmd.data.build import LEGACY_CORPORA, build_manifest
    from scmd.common.ids import tokenizer_id as tok_id
    from scmd.data.shard import ShardGeometry
    from scmd.tok.artifacts import artifact_path

    want, spec = next(iter(LEGACY_CORPORA.items()))
    geom = ShardGeometry(vocab_size=16000)
    man = build_manifest(tokenizer_id=tok_id(artifact_path(spec["tokenizer_key"])),
                         mathlib_rev=spec["mathlib_rev"], repl_commit=spec["repl_commit"],
                         geom=geom, split="all", seed=0, build_config=spec["build_config"])
    assert man.corpus_id[:16] == want


def test_audit_tree_audits_a_tree_that_lives_under_a_lake_directory(tmp_path: Path):
    """The skip guard is RELATIVE to the audited root, and this is its positive control.

    The original tested `.lake in p.parts` on the ABSOLUTE path, so auditing any package inside a
    lake workspace — `.lake/packages/batteries/…`, which is where every cohort-A source lives —
    skipped every file and returned all-zero counts with `ok: true`. Found when the batteries
    re-audit at the workspace rev read 0 files for a package with 175. The package's own nested
    `.lake` build tree must still be skipped, which is exactly the relative test.
    """
    pkg = tmp_path / ".lake" / "packages" / "batteries"
    (pkg / "Batteries").mkdir(parents=True)
    (pkg / "Batteries" / "A.lean").write_text("theorem t : True := trivial\n")
    (pkg / ".lake" / "build").mkdir(parents=True)
    (pkg / ".lake" / "build" / "Gen.lean").write_text("theorem gen : True := trivial\n")

    a = sa.audit_tree(pkg, "x/batteries", "f" * 40, 262_144)
    assert a.lean_files == 1, "the source file is seen although the root is under .lake"
    assert a.proof_decls == 1
    assert a.counted_files == 1, "the package's own .lake build tree is still skipped"


def test_the_owner_map_survives_an_explicit_files_list(tmp_path: Path):
    """The CLI enumerates once (for its per-source banner) and passes BOTH `files` and `sources`
    down. The first wiring built the owner map only on the `files is None` branch, so every record
    from a CLI-driven multi-source run carried `library=None` — the provenance the whole exercise
    exists to record, silently absent. Caught 15 records into the first real batteries run.

    What is pinned: the map `extract_corpus`/`resolve_deps_corpus` now build unconditionally from
    `sources` attributes every file, and the module/job key computed through it is the per-source
    one — for an explicit files list too.
    """
    from scmd.lean.corpus import corpus_files_by_source, _owner_of

    m = _tree(tmp_path, "mathlib", "Mathlib", ["A.lean"])
    b = _tree(tmp_path, "batteries", "Batteries", ["B.lean"])
    pairs = corpus_files_by_source([m, b])
    owner = {p: s for s, p in pairs}          # what both passes now build, files list or not

    assert [owner[p].name for _, p in pairs] == ["mathlib", "batteries"]
    keys = [module_name_of(p, m.package_root, sources=_owner_of(p, owner, [m, b]))
            for _, p in pairs]
    assert keys == ["Mathlib.A", "Batteries.B"], keys
    # And a file the map does not know falls back to every source, not to the bare stem.
    stray = b.package_root / "Batteries" / "C.lean"
    assert module_name_of(stray, m.package_root, sources=_owner_of(stray, owner, [m, b])) \
        == "Batteries.C"


# ══ the lexer: every branch advances, and the one that did not is pinned ═════════════════════════
def test_a_lone_guillemet_cannot_hang_the_lexer():
    """`lean_atoms`'s `«` branch broke without advancing when no `»` followed, and the outer loop
    re-read the same character forever — 13 CPU-hours on `Mathlib.Tactic.Linter.Style`, the one
    file in 8,344 with unbalanced guillemets (3 `«`, 2 `»`). A scanner's every branch must advance.

    Guarded by SIGALRM rather than trusted: if the hang comes back, this test dies in 5 s with a
    named failure instead of wedging the suite the way the corpus pass wedged.
    """
    import signal

    from scmd.lean.deps import lean_atoms

    def boom(*a):
        raise TimeoutError("lean_atoms hung on a lone «")

    old = signal.signal(signal.SIGALRM, boom)
    signal.alarm(5)
    try:
        assert [a.text for a in lean_atoms("«x")] == ["«", "x"]
        assert [a.text for a in lean_atoms("a « b")] == ["a", "«", "b"]
        # Balanced guillemets are untouched — the fix is inert on every input that terminated.
        assert [a.text for a in lean_atoms("theorem «weird name» : «T» := foo")] \
            == ["theorem", "«weird name»", "«T»", "foo"]
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)


def test_a_quote_char_literal_desyncs_the_lexer():
    """INVERTED at the fix — GAP-M1-007 is closed and this is now its regression pin.

    The name is the DEFECT's name and is kept on purpose: `reports/gaps/S21.json` and the S23
    report's xfail row both point at this nodeid, and renaming it would break the only trail from
    the ledger to the property. It used to be `xfail(strict=True)`, asserting the desync.

    The mechanism: `'\"'` was three ordinary characters to the old lexer, so its `\"` OPENED the
    string branch and everything to the next real `\"` — here, the end of input — was eaten. Both
    `foo` and `bar` vanished, and in a real file the desync persisted until the quote count
    re-synced, so the atoms it lost were nowhere near the literal.
    """
    from scmd.lean.deps import lean_atoms

    got = [a.text for a in lean_atoms("""'"' foo « bar""")]
    assert "foo" in got and "bar" in got

    # The consequence that made this a correctness question rather than a tidiness one: a `sorry`
    # after a char literal was INVISIBLE to every consumer of this lexer, and `[S21]`'s
    # `emitted_sorry_count_max = 0` is a correctness gate. corpus_v3's new sources are the
    # parser/tactic-heavy libraries where char literals live.
    proof = """by\n  have h : c = '"' := rfl\n  sorry"""
    assert "sorry" in [a.text for a in lean_atoms(proof)]


def test_the_char_literal_scanner_takes_every_escape_form_and_leaks_no_phantom_atom():
    """`charLitFnAux` + `quotedCharCoreFn` (`Lean/Parser/Basic.lean:657-716`), transcribed.

    The old lexer stepped over the opening `'` and then read the literal's CONTENT as the start of
    an identifier, which the closing `'` extended: `'a'` emitted the atom `a'` and `'\\n'` emitted
    `n'`. That is the second half of GAP-M1-007 and the one that reaches mathlib — 15 of the 16
    affected mathlib files are phantom atoms of exactly this shape (`n'`, `_'`, `u0009'`), with no
    quote in sight.
    """
    from scmd.lean.deps import lean_atoms

    for lit in ("'a'", "' '", "'-'", r"'\n'", r"'\t'", r"'\\'", r"'\''", r"'\"'",
                r"'\x41'", r"'A'"):
        assert [a.text for a in lean_atoms(f"foo {lit} bar")] == ["foo", "bar"], lit

    # NOT a literal, so the scanner must fall through rather than swallow: two content characters,
    # and an escape `isQuotableCharDefault` rejects. Falling through is what the lexer did before
    # the fix, which is why these keep their (wrong, pre-existing) phantom atoms rather than
    # gaining new behaviour — the fix is scoped to literals Lean would actually accept. Asserted
    # as EXACT lists: `"bar" in got` passes even when the scanner eats `'ab` and calls it a
    # literal, which is the mutation that closing-quote requirement exists to stop.
    assert [a.text for a in lean_atoms("foo 'ab' bar")] == ["foo", "ab'", "bar"]
    assert [a.text for a in lean_atoms(r"foo '\q' bar")] == ["foo", "q'", "bar"]


def test_a_prime_belongs_to_the_name_and_the_image_notation_survives():
    """The ambiguity the fix had to get right, and the one that would have been worse than the bug.

    An apostrophe in Lean is far more often a name's tail (`foo'`, `Set.union_subset''`) than a
    literal's head, and Lean settles it by POSITION: `tokenFnAux` only reaches its char-literal
    branch at a token start, and inside an identifier `takeWhileFn isIdRest` has already eaten the
    prime. Two notations ride on the same character and are pinned beside the names: `f '' s` is
    `Set.image` and `f ⁻¹' s` is `Set.preimage`, both written constantly in mathlib.
    """
    from scmd.lean.deps import lean_atoms

    assert [a.text for a in lean_atoms("foo' bar'' baz'.mp")] == ["foo'", "bar''", "baz'.mp"]
    assert [a.text for a in lean_atoms("Set.union_subset'' h")] == ["Set.union_subset''", "h"]
    assert [a.text for a in lean_atoms("f '' s")] == ["f", "s"]          # Set.image
    assert [a.text for a in lean_atoms("f ⁻¹' s")] == ["f", "s"]         # Set.preimage
    assert [a.text for a in lean_atoms("Quotient.mk' '' L")] == ["Quotient.mk'", "L"]

    # The `is_id_rest` guard is asserted on the scanner directly, because the only input that
    # distinguishes it is one the outer loop reaches by stepping over a digit — a prime after a
    # digit run, the one place this lexer knowingly diverges from `tokenFnAux` (which WOULD open a
    # literal at `2'a'`). Measured 2026-08-12 by deleting the guard and diffing both lexers over
    # all 19,787 mathlib + batteries + acquired-source files: 0 files change either way, so the
    # guard is defence for the property, not a behaviour anything depends on.
    from scmd.lean.deps import _char_literal_end

    assert _char_literal_end("h.2'a'", 3) == -1
    assert _char_literal_end("c = 'a'", 4) == 7

    # `''` is pinned on `'''`, the one input where it CHANGES the answer: requiring a closing quote
    # already rejects `f '' s` on its own (the character after the pair is a space, not a quote),
    # so the exception is carried for fidelity to `tokenFnAux`'s written condition rather than
    # because the common shape needs it. Lean reads `'''` as the `''` token followed by a prime.
    assert _char_literal_end("'''", 0) == -1


def test_field_notation_on_a_char_literal_is_dot_on_term_like_on_a_string():
    """The dot rule's char-literal half — the false-premise class the literal skip alone opened.

    `dot_on_term` is positional: `prev = src[start-1]`, `before = src[start-2]`. After a STRING
    literal `before` is `\"`, which is not `is_id_rest`, so `\"abc\".length` reads as field notation
    for free. After a CHAR literal `before` is its closing `'`, which IS `is_id_rest` — so once the
    skip landed, `'a'.toNat` read as name-joining and emitted `toNat` as a WRITTEN premise
    reference, which resolves to the real root name `Char.toNat`'s bare form and lands in the
    citation set. Measured before this half landed: 18 regressed sites in 3 acquired sources
    (VCVio 8, Regex 7, verso-manual 3), 8 of them `toNat`. The repair: the literal skip records
    its end, and a dot sitting exactly there is field notation on the literal — routed to
    `dot_on_local`, never resolved, identical to the string case.
    """
    from scmd.lean.deps import lean_atoms

    # The named repro: the field atom must carry dot_on_term=True, never a citation.
    assert [(a.text, a.dot_on_term) for a in lean_atoms("'a'.toNat")] == [("toNat", True)]

    # A dot-CHAIN rides the same flag: the name-joining loop consumes `toNat.succ` as one atom
    # whose dot_on_term is decided once, at the literal boundary.
    assert [(a.text, a.dot_on_term) for a in lean_atoms("'a'.toNat.succ")] == [
        ("toNat.succ", True)]

    # An ESCAPED literal ends on the same closing quote — same routing.
    assert [(a.text, a.dot_on_term) for a in lean_atoms(r"'\n'.toNat")] == [("toNat", True)]

    # The asymmetry is gone: string and char literals now route their field atoms identically.
    assert [(a.text, a.dot_on_term) for a in lean_atoms('"abc".length')] == [("length", True)]

    # And the guard is POSITIONAL, not "any dot after any quote": a primed NAME's field access
    # keeps its established reading (the name-joining loop consumes it whole, no dot_on_term),
    # and the numeric-projection rule underneath is untouched.
    assert [(a.text, a.dot_on_term) for a in lean_atoms("foo'.mp x")] == [
        ("foo'.mp", False), ("x", False)]
    assert [(a.text, a.dot_on_term) for a in lean_atoms("hx.2.trans")] == [
        ("hx", False), ("trans", True)]


# ══ the temporal parser: one repo is one timezone policy, and the parser knew only one ═══════════
def test_the_date_parser_accepts_every_iso_offset_and_normalises_to_utc():
    """mathlib's history is bot-merged UTC, so `%aI` prints `Z` and the old `Z?$` regex had matched
    every line it had ever seen — then matched ZERO of batteries' 1,268 commits (`-04:00`, `+10:00`,
    `+09:00`) and the temporal split died with "is it a git checkout?" on a good checkout.

    Normalisation matters beyond parsing: the cut compares STRINGS, and lexicographic order equals
    chronological order only within one fixed offset. The pinned pair is the inversion —
    lexicographically later, chronologically five hours earlier.
    """
    from scmd.data.splits import _ISO, _utc

    for line, want in [
        ("C2026-06-15T13:35:23Z", "2026-06-15T13:35:23Z"),            # mathlib: byte-identity
        ("C2026-06-15T05:31:20-04:00", "2026-06-15T09:31:20Z"),       # batteries, US east
        ("C2026-06-14T15:43:15+10:00", "2026-06-14T05:43:15Z"),       # batteries, AU
    ]:
        m = _ISO.match(line)
        assert m, line
        assert _utc(m.group(1)) == want

    a = _utc("2026-06-15T01:00:00+10:00")
    b = _utc("2026-06-14T23:00:00-04:00")
    assert a < b, "the string cut must order by INSTANT, not by local wall clock"


# ══ GAP-M1-008: an injected snippet runs in the extracted file's environment, not in mathlib's ═══
def test_injected_lean_snippets_assume_only_core():
    """`ci.isThm` is a MATHLIB helper (`Mathlib/Lean/Expr/Basic.lean`) and it sat in two snippets
    this harness injects into whatever environment the file being extracted happens to have.

    All 175 batteries files failed their decl dump at once, and the run's aggregate rows all read
    PASS — 8,344 files extracted, headers above bar, spans 0. One source contributing zero usable
    blocks, inside a corpus-shaped total. `DumpEnvNames.lean` carried the same helper latently,
    because it runs after `import Mathlib` where the helper happens to be reachable.

    This is the FIXABLE half of caveat 15. The other half — 74 batteries files whose import closure
    carries no Lean metaprogramming API at all, so no snippet can elaborate — is GAP-M1-008's
    bound and no test can lift it.

    Checked lexically rather than by elaboration on purpose: an elaboration check needs a
    core-only Lean workspace, which is precisely the environment we do not have on hand, and the
    defect this guards is a NAME reaching into mathlib. Extend `MATHLIB_ONLY` when the next one is
    found; the point is that finding it costs a grep and not an extraction run.

    COMMENTS ARE STRIPPED FIRST, and the first draft of this test did not strip them — it failed on
    both snippets, whose comments *name* `ci.isThm` precisely to explain why it is gone. A guard
    that cannot tell a fixed defect from its own changelog is a guard nobody can leave switched on.
    """
    from scmd.common.paths import repo_root

    #: Helpers that exist in mathlib and NOT in core Lean. `isThm` is the one that bit; the rest
    #: are the same shape and are listed so a copy-paste of a mathlib idiom is caught at the grep.
    MATHLIB_ONLY = ("isThm", "isDefn", "getUsedConstants'", "isBlackListed", "getEqnsFor?")

    src_dir = repo_root() / "scmd" / "lean" / "lean_src"
    snippets = sorted(src_dir.glob("*.lean"))
    assert snippets, f"no injected snippets under {src_dir} — this guard would pass vacuously"
    for p in snippets:
        text = sa.strip_comments(p.read_text(encoding="utf-8"))
        for helper in MATHLIB_ONLY:
            assert f".{helper}" not in text and f" {helper}" not in text, (
                f"{p.name} reaches for `{helper}`, which core Lean does not define. An injected "
                f"snippet elaborates in the EXTRACTED FILE's environment, so a mathlib-only helper "
                f"makes every non-mathlib file fail its dump at once — and the aggregate summary "
                f"stays green while it happens. Inline the definition, as `ci.isThm` was "
                f"(`match ci with | .thmInfo _ => true`).")


# ══ GAP-M2-016: `measure` is not host-independent, so a green from the wrong host is not one ═════
def test_no_measure_tier_stage_is_green_from_an_unverified_host():
    """The holding guard for GAP-M2-016, until the 3.12/3.13 distractor divergence is diagnosed.

    `test_the_committed_golden_batch_rebuilds_from_the_shard` passes on node1 (3.13.14) and fails
    on hyperlolipop (3.12) against the identical shard — same `corpus_id`, same `array_sha`, one
    differing distractor slot. So "the `measure` tier has run green on both hosts" is a claim with
    a known exception rather than a property, and a `measure`-requiring stage emitted from a host
    where the tier is not known-good would be a green that means something weaker than green.

    `status` is computed and refuses a stage whose required tier FAILED. It has no opinion about a
    stage whose required tier passed on a host where it is known to diverge — which is the hole
    this closes, from the scoreboard side, cheaply, while the mechanism is unknown.

    THE FOUR LEGACY ROWS ARE NAMED RATHER THAN CONDEMNED, and writing this test is what found the
    distinction. S4, S6 and S7b were emitted against an EARLIER `batch_golden.npz` — the current
    fixture landed at `cadb1d6` (2026-08-02) and all three predate it, so their measure greens are
    against a fixture that no longer exists and there is nothing to re-check. **S5 is different and
    is the one genuine exception**: `reports/S5-M4-tokenizer.json`'s provenance carries two runs,
    `hyperlolipop` and `node1`, BOTH with `measure` in `tiers_selected`, generated 2026-08-03 —
    after the current fixture. That hyperlolipop run fails today (verified: golden 1468, rebuilt
    7048, this laptop, Python 3.12.13). Either the laptop ran 3.13 then and has since moved, or the
    green was never reproducible; the ledger records the tension rather than resolving it, because
    resolving it needs a history of the laptop's interpreter that nothing wrote down.
    """
    import re
    import tomllib

    from scmd.common.paths import repo_root

    #: Hosts on which the `measure` tier is known to reproduce the committed fixtures. node1 only,
    #: and that is the finding, not an oversight. Remove this list when GAP-M2-016 closes.
    VERIFIED = {"node1", "node1-v3"}
    #: Greens that predate the current golden fixture (`cadb1d6`, 2026-08-02) or whose exception is
    #: recorded in GAP-M2-016. Dated, reasoned, and finite — a new stage may not join it.
    LEGACY = {
        "S4": "emitted 2026-08-01, before the current batch_golden.npz (cadb1d6, 2026-08-02)",
        "S6": "emitted 2026-08-01, before the current batch_golden.npz",
        "S7b": "emitted 2026-08-02, before the current batch_golden.npz",
        "S5": "emitted 2026-08-03 with measure on BOTH hosts; the hyperlolipop half fails today. "
              "The one genuine exception, recorded in GAP-M2-016 rather than quietly excused.",
    }

    root = repo_root()
    with (root / "config" / "gates.toml").open("rb") as fh:
        gates = tomllib.load(fh)
    board = (root / "reports" / "SCOREBOARD.md").read_text(encoding="utf-8")

    offenders = []
    for line in board.splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) < 9 or not re.fullmatch(r"S\d+[a-z]?", cells[1]):
            continue
        stage, status, host = cells[1], cells[3], cells[7]
        if status != "green":
            continue
        if "measure" not in (gates.get(stage) or {}).get("required_tiers", []):
            continue
        if stage in LEGACY:
            continue
        if not set(host.split(",")) & VERIFIED:
            offenders.append(f"{stage} green from {host}")
    assert not offenders, (
        f"GAP-M2-016: {offenders} — a stage requiring the `measure` tier is recorded green from a "
        f"host where that tier is not known to reproduce (verified: {sorted(VERIFIED)}). Emit it "
        f"from node1, or close the gap. The LEGACY set is dated and closed: a new stage does not "
        f"join it.")
    assert set(LEGACY) <= {c.strip() for line in board.splitlines()
                           for c in [line.split("|")[1] if line.count("|") > 8 else ""]}, (
        "a stage named in LEGACY has left SCOREBOARD.md — drop it from the list rather than "
        "carrying an exemption for a row that no longer exists")


def test_the_s21_block_restates_s6_rows_without_drift():
    """`[S21.thresholds]` restates S6's three rows rather than referencing them, on the stated rule
    that *a gate resolving through another stage's block depends on edits made for another stage's
    reasons*. Good rule, one failure mode: the copies drift.

    `_build_gate("S21")` (the build's real gate resolver) takes `[S21]`'s own copy whenever the
    block declares a key, so a drift would silently judge a v3 build against a bound moved for
    S21's reasons while `make shards` on corpus_v2 keeps S6's. Checked here rather than trusted.
    """
    from scmd.data.cli import _build_gate, _gate_thresholds

    s6, s21 = _gate_thresholds("S6"), _gate_thresholds("S21")
    shared = set(s6) & set(s21)
    assert shared >= {"sufficiency_frac", "leakage_count_max", "near_dup_frac_max"}
    assert all(s6[k] == s21[k] for k in shared), \
        f"S6/S21 restatement drift: {{k: (s6[k], s21[k]) for k in shared if s6[k] != s21[k]}}"

    merged = _build_gate("S21")
    # `cross_library_dup_count_max` was 0 here until 2026-08-18, when it became
    # `cross_library_dup_frac_max = 0.005` — a ROW fraction mirroring `near_dup_frac_max`, moved
    # BEFORE any corpus_v3 example count existed and argued in `[S21.thresholds]`'s own block.
    # Pinned to `near_dup_frac_max` rather than to a literal, because "the same bound as its
    # neighbour" is the whole justification: if one of the two ever moves alone, this fails.
    assert merged["cross_library_dup_frac_max"] == merged["near_dup_frac_max"] == 0.005
    assert "cross_library_dup_count_max" not in merged, \
        "the superseded count bound is gone from the block; a dead threshold left in place is one " \
        "a later reader can mistake for a live one"
    assert merged["emitted_sorry_count_max"] == 0
    for k in shared:
        assert merged[k] == s6[k]
    # And the yield rule rides the same block, so a v3 build sees it and a v2 rebuild does not.
    assert "yield_refuse_below" in merged and "yield_refuse_below" not in _build_gate("S6")


# ══ the yield rule: a RULE, and it must stay one ═════════════════════════════════════════════════
def test_the_yield_rule_is_a_rule_and_not_a_size_target():
    """`[S21.thresholds]`'s yield ladder, and the property that distinguishes it from the thing the
    block right below it refuses.

    `[S8b]` established the shape: commit the RULE while the outcome is unknown, then let the
    measurement select a rung. `Lp` went to 80 that way — "the smallest rung clearing 0.90" was
    committed before the number existed, so taking the next rung was not a judgement call. The
    ladder here is the same move for corpus_v3's size, added after the two-source pilot landed 564
    examples SMALLER than corpus_v2 with no gate in the file that would have noticed.

    What this test defends is the boundary between the two. A rule bounds the RESPONSE to a
    measurement; a target bounds the measurement. If a future edit adds `shard_n_examples_min` — or
    anything else that bounds the count directly — the ladder has become the thing
    `[S21.thresholds]`'s closing block refuses, and the closing block will still be sitting there
    claiming otherwise. That is the failure this catches, because prose cannot.
    """
    import tomllib

    from scmd.common.paths import repo_root

    with (repo_root() / "config" / "gates.toml").open("rb") as fh:
        t = tomllib.load(fh)["S21"]["thresholds"]

    ladder = t["yield_ladder"]
    assert ladder == sorted(ladder) and len(set(ladder)) == len(ladder), \
        f"the ladder must be strictly ascending to name bands: {ladder}"
    assert all(r > 1.0 for r in ladder), \
        f"a rung at or below 1.0 would let a corpus that did not grow clear it: {ladder}"
    assert t["yield_refuse_below"] == ladder[0], (
        "the refusal must sit on the ladder's first rung. A refusal below the bottom rung leaves a "
        "band with no declared consequence, which is where a shortfall gets waved through.")

    # THE RULE MUST NOT HAVE BECOME A TARGET. No key may bound the example count itself.
    forbidden = sorted(k for k in t if "n_examples" in k or "examples_min" in k
                       or "examples_max" in k)
    assert not forbidden, (
        f"{forbidden} bounds `shard.n_examples` directly. `[S21.thresholds]`'s closing block "
        "refuses exactly that — 'a target row would invite choosing the corpus to fit the number' "
        "— and it is still in the file saying so. Either the bound goes, or the block does and the "
        "reversal gets its own pre-registration row.")


def test_the_yield_rule_has_a_pre_registration_row():
    """Every gate that moves gets a row in the PRE-REGISTRATION CHANGES table (WR-12, WR-19), and
    ADDING a refusal is squarely the class that table's own header calls the one that matters:
    a change that moves no number and is invisible to a reader of SCOREBOARD.md.

    The sibling guard `test_every_stage_with_a_deviation_block_appears_in_the_pre_registration_table`
    keys on DEVIATION blocks, and row 17 accompanies none — nothing was re-pinned — so it would not
    have required this row. Hence a direct check.
    """
    import re

    from scmd.common.paths import repo_root

    text = (repo_root() / "config" / "gates.toml").read_text(encoding="utf-8")
    # Sliced exactly as `test_every_stage_with_a_deviation_block_appears_in_the_pre_registration_table`
    # does it: split on the heading FIRST, then on `[S0]`. Indexing from the start of the file finds
    # an `[S0]` that precedes the table and yields an empty slice — which reads as "no stage has a
    # row", i.e. a guard that passes nothing and fails everything.
    table = text.split("PRE-REGISTRATION CHANGES", 1)[1].split("[S0]", 1)[0]
    stages = set(re.findall(r"^# \|[^|]*\| *(S\w+) *\|", table, re.M))
    assert "S21" in stages, (
        "`[S21.thresholds]` gained `yield_ladder`/`yield_refuse_below` and the PRE-REGISTRATION "
        "CHANGES table has no S21 row. A refusal that makes a stage harder to reach is exactly "
        "what the table exists to surface.")
    assert "yield_ladder" in table and "yield_refuse_below" in table, \
        "the S21 row must name the keys it added, so the table is greppable by key"


# ═══════════════════════ S21d discovery — beyond Reservoir (the web sweep) ═══════════════════════
#
# The committed artifacts are `config/sources/web-<date>-{candidates,audit,admitted}.json`, found
# by glob so the date is data rather than a constant these tests would silently pin.

import github_discovery as gd  # noqa: E402

_SOURCES_DIR = Path(__file__).resolve().parents[2] / "config" / "sources"


def _one(pattern: str) -> Path:
    hits = sorted(_SOURCES_DIR.glob(pattern))
    assert hits, f"no committed {pattern} — the S21d web-discovery artifact set is incomplete"
    return hits[-1]


@pytest.mark.parametrize(
    ("toolchain", "cls"),
    [
        ("leanprover/lean4:v4.31.0", "pin_v431"),
        ("leanprover/lean4:v4.31.0-rc2", "pin_v431"),
        ("leanprover/lean4:v4.3.0", "other_pin"),  # v4.3 must NOT prefix-match v4.31
        ("leanprover/lean4:v4.33.0", "other_pin"),
        ("leanprover/lean4:nightly-2026-07-01", "other_pin"),
        ("leanprover-community/lean:3.51.1", "lean3_or_none"),
        ("", "lean3_or_none"),
        (None, "lean3_or_none"),
    ],
)
def test_pin_classification_is_prefix_exact(toolchain, cls):
    assert gd.classify_toolchain(toolchain) == cls


def test_v4_3_cannot_prefix_match_v4_31_by_construction():
    """`v4.31` as a bare prefix would match `v4.310` if such a tag ever existed; the classifier
    matches `leanprover/lean4:v4.31` which `v4.3.0` does not start with. This is the test that
    documents WHY the classifier compares against the full `org/repo:tag` prefix rather than a
    version substring."""
    assert gd.classify_toolchain("leanprover/lean4:v4.3.0") == "other_pin"


def test_the_committed_web_candidates_exclude_everything_reservoir_already_owns():
    """Dedup is the artifact's defining property: a web candidate that is already a Reservoir
    package would re-enter the S19 pipeline through a second door with a second revision."""
    cands = json.loads(_one("web-*-candidates.json").read_text())
    cohort = json.loads((_SOURCES_DIR / "v4.31-cohort.json").read_text())
    controls = json.loads((_SOURCES_DIR / "negative-controls.json").read_text())
    known = {c["full_name"].lower() for c in cohort["candidates"]}
    known |= {s["full_name"].lower() for s in controls["sources"]}
    web = {c["full_name"].lower() for c in cands["candidates"]}
    assert not (web & known), sorted(web & known)[:10]


def test_the_web_candidates_name_their_own_caps():
    """No silent caps: every search shard records total vs retrieved, and the code-search channel
    (hard-capped at 1,000 by the API) must carry an explicit `truncated` flag."""
    cands = json.loads(_one("web-*-candidates.json").read_text())
    for q, meta in cands["queries"].items():
        assert meta["retrieved"] <= 1000, q
        assert "total_count" in meta, q
        if meta["total_count"] > 1000:
            assert meta.get("truncated") is True, q
    cs = cands["code_search"]
    if not cs.get("skipped"):
        assert isinstance(cs.get("truncated"), bool)
    assert cands["counters"]["candidates"] == len(cands["candidates"])


def test_a_paper_pointer_is_recorded_but_never_fed_to_git():
    """The `paper_pointer` class exists so an academic lead whose repo URL lives only inside a PDF
    is kept with its evidence instead of becoming a git-fetch failure row. The audit must draw
    only from classes that name something cloneable."""
    cands = json.loads(_one("web-*-candidates.json").read_text())
    by_name = {c["full_name"]: c for c in cands["candidates"]}
    for c in cands["candidates"]:
        if c.get("pin_class") == "paper_pointer":
            assert c["host"] != "github", c["full_name"]
    audit = json.loads(_one("web-*-audit.json").read_text())
    for s in audit["sources"]:
        cls = by_name.get(s["full_name"], {}).get("pin_class")
        assert cls in {"pin_v431", "other_pin", "unclassified_host"}, (s["full_name"], cls)


def test_the_sweep_found_its_own_recall_anchors():
    """The run-time recall control, pinned: two famous formalization artifacts that
    `language:Lean` structurally cannot see (GitHub labels one HTML, one is Lean inside a
    Rust-project monorepo) and that are NOT Reservoir members. A sweep that misses these is a
    sweep whose non-primary-language channel silently broke."""
    cands = json.loads(_one("web-*-candidates.json").read_text())
    web = {c["full_name"].lower() for c in cands["candidates"]}
    for anchor in ("cedar-policy/cedar-spec", "hrmacbeth/math2001"):
        assert anchor in web, f"recall anchor {anchor} missing from the committed candidates"


def test_audit_tree_reads_the_checkout_toolchain_and_manifest(tmp_path: Path):
    (tmp_path / "lean-toolchain").write_text("leanprover/lean4:v4.31.0\n")
    (tmp_path / "lake-manifest.json").write_text(json.dumps(
        {"packages": [{"name": "batteries", "rev": "b" * 40},
                      {"name": "mathlib", "rev": "a" * 40}]}))
    (tmp_path / "A.lean").write_text("theorem t : True := trivial\n")
    (tmp_path / "Mathlib").mkdir()
    (tmp_path / "Mathlib" / "Copy.lean").write_text("theorem c : True := trivial\n")
    a = sa.audit_tree(tmp_path, "x/y", "0" * 40, 262_144)
    assert a.toolchain == "leanprover/lean4:v4.31.0"
    assert a.manifest_mathlib_rev == "a" * 40
    # The mathlib-shadow instrument: a counted file under a top-level Mathlib/ is vendored
    # library content, not new work — the S21d web-discovery pricing checkpoint's top rows were mathlib4
    # copies reading ~188k "usable" declarations each.
    assert a.vendored_lib_files == 1 and a.counted_files == 2
    bare = tmp_path / "bare"
    bare.mkdir()
    b = sa.audit_tree(bare, "x/z", "0" * 40, 262_144)
    assert b.toolchain is None and b.manifest_mathlib_rev is None
    assert b.vendored_lib_files == 0


def test_the_committed_web_admitted_re_derives_from_its_audit():
    """Same discipline as `test_the_committed_admitted_list_re_derives_from_the_committed_audit`:
    a hand edit to the admitted file is a red test, and the pairing key proves the audit and the
    candidates file belong to one sweep."""
    gate = _s19_thresholds()
    cands = json.loads(_one("web-*-candidates.json").read_text())
    audit = json.loads(_one("web-*-audit.json").read_text())
    admitted = json.loads(_one("web-*-admitted.json").read_text())
    assert cands["retrieved_at"] == audit["web_retrieved_at"] == admitted["web_retrieved_at"]
    want = {s["full_name"] for s in audit["sources"] if sad.admit(s, gate)[0]}
    got = {r["full_name"] for r in admitted["admitted"]}
    assert got == want
    order = [r["usable_proof_decls"] for r in admitted["admitted"]]
    assert order == sorted(order, reverse=True)
    assert admitted["counters"]["admitted"] == len(admitted["admitted"])


def test_a_mismatched_candidates_audit_pair_is_refused(tmp_path: Path):
    """The web analogue of the cohort/audit head check: an audit drawn from one sweep may not be
    admitted against another sweep's candidates."""
    import argparse

    c = tmp_path / "c.json"
    a = tmp_path / "a.json"
    c.write_text(json.dumps({"retrieved_at": "2026-08-11T00:00:00Z", "candidates": []}))
    a.write_text(json.dumps({"web_retrieved_at": "2026-08-10T00:00:00Z", "audited": 0,
                             "sources": []}))
    args = argparse.Namespace(
        gates=Path(__file__).resolve().parents[2] / "config" / "gates.toml",
        web_candidates=c, audit=a, out=tmp_path / "o.json")
    assert sad.web_main(args) == 2
    assert not (tmp_path / "o.json").exists()


# ══ S21d: acquisition, and per-source extraction ═════════════════════════════════════════════════
def _source_at(tmp: Path, name: str, subdir: str) -> CorpusSource:
    return CorpusSource(name=name, library_root=tmp, package_root=tmp, subdir=subdir,
                        rev="0" * 40, toolchain="leanprover/lean4:v4.31.0")


def test_the_root_module_is_added_to_the_leaves_and_never_substituted_for_them(tmp_path):
    """`_lib_modules` decides what `env-names --source` imports, and every module must be nameable.

    THIS TEST ASSERTED THE DEFECT UNTIL 2026-08-14 — `== ["Foo"]` once `Foo.lean` existed, on lake's
    convention that the root file imports the whole library. Most root files do not, so the dumped
    name table held one file's transitive closure: 12,985 of 55,431 declarations (23.4%) over the 46
    tables the corpus_v3 sweep had written belonged to modules absent from their own source's table,
    and a name absent from the table resolves to `None`, i.e. is a LOST dependency rather than an
    ambient one. The root stays in the list — it may import packages the tree does not contain — but
    beside the leaves, never instead of them. An intermediate DIRECTORY is still not importable
    without its own `Foo/Bar.lean`, which is why the walk enumerates `.lean` files.
    """
    from scmd.lean.cli import _lib_modules

    (tmp_path / "Foo").mkdir()
    (tmp_path / "Foo" / "Bar").mkdir()
    (tmp_path / "Foo" / "A.lean").write_text("", encoding="utf-8")
    (tmp_path / "Foo" / "Bar" / "B.lean").write_text("", encoding="utf-8")
    assert _lib_modules(_source_at(tmp_path, "foo", "Foo")) == ["Foo.A", "Foo.Bar.B"]

    (tmp_path / "Foo.lean").write_text("import Foo.A\n", encoding="utf-8")
    assert _lib_modules(_source_at(tmp_path, "foo", "Foo")) == ["Foo", "Foo.A", "Foo.Bar.B"]

    assert _lib_modules(_source_at(tmp_path, "gone", "Gone")) == []


def test_selecting_a_source_narrows_the_workspace_and_an_unknown_name_is_refused(tmp_path):
    """`--source` is how `[S21]`'s one-workspace-at-a-time clause is obeyed: the pass gets THAT
    source's workspace, its pin, and its files — never two olean sets in one process."""
    import argparse

    from scmd.common.paths import GpuConfig, HostConfig
    from scmd.lean.cli import _select_source
    from scmd.lean.repl import LeanPaths

    a = _source_at(tmp_path / "a", "alpha", "Alpha")
    b = CorpusSource(name="beta", library_root=tmp_path / "b", package_root=tmp_path / "b",
                     subdir="Beta", rev="1" * 40, toolchain="leanprover/lean4:v4.31.0")
    cfg = HostConfig(name="h", role="dev", source=tmp_path / "h.toml", data_root=tmp_path,
                     lean=LeanConfig(enabled=True, toolchain_bin=None, library_root=tmp_path / "a",
                                     mathlib_root=tmp_path / "a", mathlib_rev="0" * 40,
                                     toolchain="leanprover/lean4:v4.31.0",
                                     repl_dir=tmp_path / "repl", repl_commit="0cc6026",
                                     sources=(a, b)),
                     gpu=GpuConfig())
    host_paths = LeanPaths.from_host(cfg)

    paths, sources = _select_source(argparse.Namespace(source=""), cfg, host_paths)
    assert paths is host_paths and [s.name for s in sources] == ["alpha", "beta"]

    paths, sources = _select_source(argparse.Namespace(source="beta"), cfg, host_paths)
    assert [s.name for s in sources] == ["beta"]
    assert paths.library == tmp_path / "b" and paths.expect_rev == "1" * 40

    with pytest.raises(SystemExit, match="not configured"):
        _select_source(argparse.Namespace(source="gamma"), cfg, host_paths)
