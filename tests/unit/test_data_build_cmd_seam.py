"""The `cmd_build` seam: the REAL build over a real-shaped multi-source corpus.

Round 2 proved the hazard twice over, and each half is a test here because each was invisible to
every existing test. (1) The `[S21]` block was OFF by default and no committed caller turned it on
(`make shards` passes no `--stage`), so a corpus with cross-library duplicates and `sorry`-bearing
proofs rendered GREEN with `cross_library_dup_count_max = 0` never evaluated. (2) Defect 1's actual
repair site — `cmd_build`'s own `files_of_decl.setdefault(name, set()).add(...)` loop — was
executed by nothing under `tests/`: a first-wins collapse there survived the whole unit suite,
because every `[S21]` test fed `attribute_sources` a hand-built dict.

So these tests run `cmd_build` itself, end to end — records -> shard -> splits -> attribution ->
measurements — over a corpus small enough for the unit tier and shaped like the real one: two
libraries as git checkouts (the temporal split dates each source in its own repo), a name declared
by BOTH libraries, and a `sorry`-bearing proof. The M5 lesson one module over, applied: where a
module has a synthetic and a real source, one test must cross the seam with the real one.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

REV_M = "a" * 40
REV_B = "b" * 40
TOOLCHAIN = "leanprover/lean4:v4.31.0"

#: The statement both libraries declare under ONE name — the upstreamed-lemma vector `[S21]` gates.
DUP_STMT = "theorem Shared.dup (habD : NatD) (hcdD : NatD) : habD = hcdD"


def _decl(name: str, file: Path, module: str, char_start: int, *, stmt: str = "",
          proof: str = "", is_thm: bool = True, pp_type: str = "") -> dict:
    return {"full_name": name, "is_thm": is_thm, "file": str(file), "module": module,
            "stmt_source": stmt, "pp_type": pp_type, "proof_source": proof,
            "char_start": char_start, "char_end": char_start + len(stmt) + len(proof) + 8}


def _thm_stmt(name: str, t: int) -> str:
    """A statement whose shingles are unique to `t`, so nothing is a near-duplicate by accident."""
    return f"theorem {name} (hab{t} : Nat{t}) (hcd{t} : Nat{t}) : hab{t} = hcd{t}"


def _git_commit_all(root: Path) -> None:
    env = {**os.environ, "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z",
           "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z"}
    subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.email=seam@test",
                    "-c", "user.name=seam", "commit", "-q", "-m", "fixture"],
                   check=True, capture_output=True, env=env)


def _host_toml(name: str, data_root: Path, ws: Path, sources: list[tuple[str, Path, str, str]],
               ) -> str:
    blocks = "\n".join(
        f'[[lean.sources]]\nname = "{n}"\npackage_root = "{root}"\nrev = "{rev}"\n'
        f'toolchain = "{TOOLCHAIN}"\nsubdir = "{subdir}"\n'
        for n, root, rev, subdir in sources)
    return (f'[host]\nname = "{name}"\n\n[paths]\ndata_root = "{data_root}"\n\n'
            f'[lean]\nenabled = false\nlibrary_root = "{ws}"\n'
            f'mathlib_root = "{sources[0][1]}"\nmathlib_rev = "{sources[0][2]}"\n'
            f'toolchain = "{TOOLCHAIN}"\n\n{blocks}')


def _run_build(config_dir: Path, host: str, records: Path, deps: Path, out: Path,
               extra: tuple[str, ...] = ()) -> int:
    """The REAL entry point: parsed argv through `build_parser`, then `cmd_build` itself."""
    from scmd.data.cli import build_parser

    args = build_parser().parse_args(
        ["--host", host, "--pure", "build", "--records", str(records), "--deps", str(deps),
         "--out", str(out), *extra])
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("SCMD_CONFIG_DIR", str(config_dir))
        return args.func(args)


@pytest.fixture(scope="module")
def seam(tmp_path_factory):
    """Two-library corpus inputs, plus one completed no-`--stage` build of them.

    44 emitted names on purpose: `novel_premises` holds out `n // 20 = 2` of them, and 2/44 =
    0.04545 sits inside `[S21]`'s inherited 0.05 +/- 0.005 — so of every GATED row in the derived
    build, the only two that fail are the two planted defects, and the assertion can be exact.
    """
    tmp = tmp_path_factory.mktemp("s21seam")
    ws, data_root, cfg_dir = tmp / "ws", tmp / "data", tmp / "config"
    mroot, broot = ws / "mathlib", ws / "batteries"
    (cfg_dir / "hosts").mkdir(parents=True)
    data_root.mkdir()

    mlines, blines = [], []
    for i in range(40):
        f = mroot / "Mathlib" / f"F{i:02d}.lean"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f"-- F{i:02d}\n", encoding="utf-8")
        decls = []
        name, t = f"M.thm{i:02d}", 100 + i
        if i < 8:
            # A premise ABOVE its citing theorem in the same module, so the position filter passes.
            decls.append(_decl(f"M.help{i:02d}", f, f"Mathlib.F{i:02d}", 0, is_thm=False,
                               pp_type=f"Nat{t}",
                               stmt=f"theorem M.help{i:02d} : Nat{t}"))
            proof = f"by\n  exact M.help{i:02d}"
        else:
            proof = "by\n  trivial"
        decls.append(_decl(name, f, f"Mathlib.F{i:02d}", 100, stmt=_thm_stmt(name, t),
                           proof=proof, pp_type=f"Th{t}"))
        if i == 5:
            # mathlib's copy of the name batteries also declares — the planted collision.
            decls.append(_decl("Shared.dup", f, "Mathlib.F05", 300, stmt=DUP_STMT,
                               proof="by\n  trivial", pp_type="ThD"))
        mlines.append({"decls": decls})

    bspec = [("B0", "B.thm_b0", 900, "by\n  trivial"),
             ("B1", "B.thm_b1", 901, "by\n  trivial"),
             ("B3", "B.sorry_thm", 903, "by\n  sorry")]
    for fname, name, t, proof in bspec:
        f = broot / "Batteries" / f"{fname}.lean"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f"-- {fname}\n", encoding="utf-8")
        decls = [_decl(name, f, f"Batteries.{fname}", 100, stmt=_thm_stmt(name, t),
                       proof=proof, pp_type=f"Th{t}")]
        if fname == "B0":
            decls.append(_decl("Shared.dup", f, "Batteries.B0", 300, stmt=DUP_STMT,
                               proof="by\n  trivial", pp_type="ThD"))
        blines.append({"decls": decls})
    _git_commit_all(mroot)
    _git_commit_all(broot)

    records = tmp / "records.jsonl"
    records.write_text("".join(json.dumps(ln) + "\n" for ln in mlines + blines),
                       encoding="utf-8")
    records_single = tmp / "records_single.jsonl"
    records_single.write_text("".join(json.dumps(ln) + "\n" for ln in mlines),
                              encoding="utf-8")
    deps = tmp / "deps.jsonl"
    deps.write_text(json.dumps(
        {"decls": [{"full_name": f"M.thm{i:02d}", "deps": [f"M.help{i:02d}"]}
                   for i in range(8)]}) + "\n", encoding="utf-8")

    (cfg_dir / "hosts" / "s21seam.toml").write_text(
        _host_toml("s21seam", data_root, ws, [("mathlib", mroot, REV_M, "Mathlib"),
                                              ("batteries", broot, REV_B, "Batteries")]),
        encoding="utf-8")
    (cfg_dir / "hosts" / "s21seam1.toml").write_text(
        _host_toml("s21seam1", data_root, ws, [("mathlib", mroot, REV_M, "Mathlib")]),
        encoding="utf-8")

    out = tmp / "out_derived"
    rc = _run_build(cfg_dir, "s21seam", records, deps, out)
    ms = json.loads((out / "measurements.json").read_text(encoding="utf-8"))
    detail = json.loads((out / "SUMMARY.json").read_text(encoding="utf-8"))["detail"]
    return {"tmp": tmp, "cfg_dir": cfg_dir, "records": records,
            "records_single": records_single, "deps": deps,
            "rc": rc, "rows": {r["key"]: r for r in ms}, "detail": detail}


def test_no_stage_on_a_multi_source_build_derives_s21_and_gates_the_two_correctness_rows(seam):
    """MAJOR 1's repair, asserted through the door `make shards` actually uses: no `--stage`.

    Two mutations run against this test, both red. (1) `stage = args.stage or "S6"` at the
    derivation — the pre-fix default resurrected — turns both rows report-only and the `<=`/target
    assertions fail. (2) `_build_gate` alone cannot save it: the report-only branch is a property
    of the GATE dict lacking the bound, so nothing short of selecting `[S21]` gates the rows.
    """
    # The GATED cross-source row is the FRACTION since 2026-08-18; the count stayed, report-only,
    # as its absolute size. Both are asserted, because "the count is present" and "the gate is live"
    # became two different facts on that date and a test that checked only one would now pass while
    # the other rotted.
    x = seam["rows"]["shard.cross_library_dup_frac"]
    assert x["tol"] == "<=" and x["target"] == 0.005, \
        "a multi-source build with no --stage must be judged by [S21], not rendered report-only"
    assert seam["rows"]["shard.cross_library_dup_count"]["tol"] == "report-only"
    s = seam["rows"]["shard.emitted_sorry_count"]
    assert s["tol"] == "<=" and s["target"] == 0
    assert seam["rows"]["shard.source_count"]["measured"] == 2


def test_the_planted_collision_is_RESOLVED_and_the_sorry_is_the_only_gated_failure(seam):
    """MAJOR 2's repair: the seam itself. The pre-build pass must carry EVERY file a name was parsed
    from into `attribute_sources`, and `cmd_build`'s own `classify_sorry` pass must see every block.

    REWRITTEN 2026-08-15 with `dup_resolution = "mathlib_wins"` EXECUTED (maintainer decision, same
    day). `[S21.thresholds]` pre-registered the bound AND the resolution together, and only the
    ranking had ever been implemented — no row was dropped, so a collision blocked the build and
    `dup_resolution` described nothing that happened. It now drops the loser's block, which is why
    `shard.cross_library_dup_count`'s NAME half reads 0 here: the pair does not exist in the corpus,
    rather than existing and being tolerated. The statement half — the same statement under two
    DIFFERENT names, which is what upstreaming renames produce — has no name to resolve by and can
    still fail.

    THE MUTATION GUARD SURVIVES AND IS STRONGER. Replacing the pre-build pass's
    `files_all.setdefault(name, set()).add(d["file"])` with a first-wins collapse makes
    `Shared.dup`'s batteries file invisible, so nothing is resolved: `cross_source_dropped_rows`
    falls to 0 AND `cross_library_dup_count` rises to 1 and goes red. Two rows move instead of one,
    and in opposite directions, so a green suite cannot ship the mis-attribution defect.

    AMENDED 2026-08-19: `B.sorry_thm` is now RESOLVED TOO, by the same kind of rule. Until S21e
    `[S21].emitted_sorry_count_max = 0` was a bound nothing enforced — `sorry_bearing_proof` had no
    caller outside its own test — so this test's planted `sorry` was a defect the build could only
    report, and the corpus_v3 probe reported 450 of them. `cmd_build` now screens `sorry`-bearing
    declarations by NAME before the builder sees them, so the row reads 0 and PASSES. The planted
    block stays where it is: deleting the screen turns it straight back into 1 and red, which is a
    stronger guard than the assertion it replaces, because it is now the SHARD that is asserted to
    be clean rather than the report to be honest about being dirty.
    """
    x = seam["rows"]["shard.cross_library_dup_count"]
    assert x["measured"] == 0 and x["verdict"] == "pass", \
        "the collision is RESOLVED by mathlib_wins, so no cross-source pair remains in the corpus"

    d = seam["rows"]["shard.cross_source_dropped_rows"]
    assert d["measured"] == 1, \
        "and the resolution must be REPORTED — a screen that deletes rows from `shard.n_examples` " \
        "and says nothing is the WR-92 shape"

    s = seam["rows"]["shard.emitted_sorry_count"]
    assert s["measured"] == 0 and s["verdict"] == "pass", \
        "the `sorry` is screened out of the corpus, not tolerated inside it and counted"
    assert seam["detail"]["emitted_sorry"]["decls"] == {}, \
        "and the re-derivation over records must agree: no emitted name carries a `sorry` block"
    assert seam["detail"]["build"]["n_sorry_bearing"] == 1, \
        "the drop is REPORTED — a screen that removes a block and says nothing is the WR-92 shape"
    assert "batteries" in seam["detail"]["examples_per_source"], \
        "batteries still emits its two clean theorems, so the screen removed a block and not a " \
        "source — a source silently reduced to zero is what the accounting identity exists for"

    failing = {k for k, r in seam["rows"].items() if r["verdict"] == "fail"}
    # `shard.yield_vs_v2` (2026-08-16, pre-registration row 22) fails here, and MUST: the seam
    # runs the exact door `make shards` uses, and a two-source build of a handful of examples is
    # not 1.25 x corpus_v2's 192,836. It is not a planted defect — asserted gated (`>=` against the
    # pinned bar) so a future edit cannot quietly turn it report-only on the multi-source path.
    y = seam["rows"]["shard.yield_vs_v2"]
    assert y["tol"] == ">=" and y["target"] == 1.25 and y["verdict"] == "fail", y
    assert failing == {"shard.yield_vs_v2"}, \
        "every planted defect is now resolved by a pre-registered rule the BUILDER executes; " \
        "the yield row fails because a toy corpus is not materially bigger than corpus_v2"
    assert seam["rc"] == 1, "a failing gated row must fail the build"


def test_the_resolution_credits_the_surviving_row_to_mathlib(seam):
    """`mathlib_wins` must keep MATHLIB's block, not whichever the iteration reached first.

    The alphabet would credit `Shared.dup` to batteries, and the row's own advertised self-check
    (`sum(examples_per_source.values()) == n_examples`) still holds under that error, because the
    collapse conserves rows while moving them to the wrong library.
    """
    per = seam["detail"]["examples_per_source"]
    assert sum(per.values()) == seam["detail"]["n_examples"]
    assert seam["detail"]["build"]["n_cross_source_loser"] == 1


def test_an_explicit_single_source_stage_is_refused_on_a_multi_source_corpus(seam):
    """`--stage S6` on a two-library corpus is the silent-green hazard by request, so it is a
    refusal, not a downgrade: under `[S6]` the two correctness rows fall to report-only and a
    contaminated corpus renders GREEN with `cross_library_dup_count_max = 0` never evaluated.
    Mutation run and red: deleting the refusal branch makes both calls complete with the two rows
    report-only, and `pytest.raises` fails on the exit that never happens.
    """
    for stage in ("S6", "S8b"):
        with pytest.raises(SystemExit, match="cross_library_dup_count"):
            _run_build(seam["cfg_dir"], "s21seam", seam["records"], seam["deps"],
                       seam["tmp"] / f"out_refused_{stage}", extra=("--stage", stage))


def test_no_stage_on_a_single_source_build_derives_s6_and_keeps_its_rows_report_only(seam):
    """The other half of the derivation, which is what keeps `make shards` byte-identical: one
    contributing source and no `--stage` selects `[S6]`, whose block pre-registers no bound for
    either quantity — so the rows are stated report-only exactly as the committed corpus_v2 path
    states them, and every gated row passes. Mutation run and red: deriving
    `"S21" if xdup.n_sources >= 1 else "S6"` gates the two rows here and the tol assertions fail.
    """
    out = seam["tmp"] / "out_single"
    rc = _run_build(seam["cfg_dir"], "s21seam1", seam["records_single"], seam["deps"], out)
    rows = {r["key"]: r
            for r in json.loads((out / "measurements.json").read_text(encoding="utf-8"))}
    assert rows["shard.cross_library_dup_count"]["tol"] == "report-only"
    assert rows["shard.emitted_sorry_count"]["tol"] == "report-only"
    assert "only `[S21]` pre-registers" in rows["shard.emitted_sorry_count"]["source"]
    assert rows["shard.source_count"]["measured"] == 1
    assert rc == 0, "a clean single-source corpus under the derived [S6] block must build green"


# ══ the source-accounting identity ═══════════════════════════════════════════════════════════════
# `[S21.thresholds].source_accounting`, approved 2026-08-15 (AMENDMENT item 1, WR-103's own close).
# Until it landed, `shard.source_count` passed no `ok` and rendered `verdict: "pass"` for ANY
# integer, so a corpus built from 48 of 79 frozen sources was exactly as green as one from all 79.
# These tests exist because a gate that cannot go red is not a gate — WR-79's shape.

def _rows(configured, contributing, exclusions, *, accounting=True):
    from scmd.data.cli import _cross_source_rows

    # `row` is a closure inside `build_measurements`; this is its body verbatim
    # (scmd/data/cli.py:1875-1877), which is what `_cross_source_rows` is handed.
    def row(key, measured, target, tol, source, ok=None):
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    detail = {
        "sources": list(configured),
        "source_exclusions": dict(exclusions),
        "examples_per_source": {n: 1 for n in contributing},
        "n_examples": len(contributing),
        "cross_source": {
            "n_sources": len(contributing), "count": 0, "n_rows": len(contributing),
            "n_names": len(contributing), "n_name_collision_pairs": 0, "n_statement_pairs": 0,
            "n_cross_source_extra_rows": 0, "n_intra_source_extra_rows": 0,
            "statement_half_ran": True, "n_statements_read": len(contributing),
            "wall_s": 0.0, "n_dense_indexed": 0, "dup_resolution": "mathlib_wins"},
    }
    gate = {"source_accounting": True} if accounting else {}
    return {r["key"]: r for r in _cross_source_rows(detail, gate, row, "")}


def test_a_source_that_vanishes_silently_turns_the_identity_red():
    """THE DEFECT WR-103 FILED. `linglib` is configured, emits nothing, and is on no ledger."""
    r = _rows(["mathlib", "batteries", "linglib"], ["mathlib", "batteries"], {})

    assert r["shard.source_count"]["verdict"] == "fail"
    assert "linglib" in r["shard.source_count"]["source"], \
        "the row must NAME the unaccounted source; a bare count sends the reader hunting"


def test_a_source_excluded_with_a_reason_satisfies_the_identity():
    """BOTH BRANCHES ARE GREEN. A corpus may legitimately shrink — that is what makes this not a
    size target, and it is the distinction `scmd/data/cli.py:2016-2018` argued the other way."""
    r = _rows(["mathlib", "batteries", "flttest"], ["mathlib", "batteries"],
              {"flttest": "no_declarations"})

    assert r["shard.source_count"]["verdict"] == "pass"
    assert r["sources.excluded_count"]["measured"] == 1
    assert "flttest=no_declarations" in r["sources.excluded_count"]["source"]


def test_an_exclusion_for_a_source_this_build_never_configured_is_not_counted():
    """A two-source pilot does not owe an accounting for the 77 it never enumerated — otherwise the
    identity fails on every partial build for sources that are not in it."""
    r = _rows(["mathlib", "batteries"], ["mathlib", "batteries"],
              {"flttest": "no_declarations", "manual": "not_a_proof_corpus"})

    assert r["shard.source_count"]["verdict"] == "pass"
    assert r["sources.excluded_count"]["measured"] == 0


def test_the_identity_is_report_only_until_the_judging_block_declares_it():
    """`[S6]`/`[S8b]` pre-register no accounting rule, and inventing one here would be this emitter
    deciding a threshold `gates.toml` is the authority on — the same shape the two correctness rows
    already follow."""
    r = _rows(["mathlib", "batteries", "linglib"], ["mathlib"], {}, accounting=False)

    assert r["shard.source_count"]["verdict"] == "pass"
    assert r["shard.source_count"]["tol"] == "report-only"


def test_the_excluded_count_is_emitted_even_when_nothing_is_excluded():
    """`sources.excluded_count` is in `required_measurements`, and a key that appears only sometimes
    makes the stage INCOMPLETE on the builds where it does not."""
    r = _rows(["mathlib"], ["mathlib"], {})

    assert "sources.excluded_count" in r
    assert r["sources.excluded_count"]["measured"] == 0


# ══ `mathlib_wins` as a DROP, not only a rank ════════════════════════════════════════════════════
# `[S21.thresholds]` pre-registered BOTH the bound (`cross_library_dup_count_max = 0`) and its
# resolution (`dup_resolution = "mathlib_wins"`), and only the rank was implemented:
# `cross_source_duplicates` charges `k(k-1)/2` from `multi_source`, which `attribute_sources` builds
# from FILE SETS, gated only on the name being emitted at all — so dropping the loser's rows did not
# lower the count. Measured over the 34 sources extracted by 2026-08-15: 39 names with a
# theorem-and-proof declared by more than one library, >= 41 pairs, `brownianmotion` alone staging
# 27 `CountableSupClosed.*` lemmas already in mathlib.

def _block(name, file, module, stmt="theorem X : True", proof=" := trivial"):
    return {"full_name": name, "is_thm": True, "file": str(file), "module": module,
            "stmt_source": stmt, "pp_type": "True", "proof_source": proof,
            "char_start": 0, "char_end": len(stmt) + len(proof)}


def _emit(blocks, keep_files):
    """`build_examples` over `blocks`, with the join suite's character-code tokenizer."""
    from scmd.data.build import BuildStats, build_examples
    from scmd.data.shard import ShardGeometry
    from tests.unit.test_data_build_join import FakeTok

    st = BuildStats()
    out = list(build_examples(iter(blocks), deps_by_name={}, types={}, tokenizer=FakeTok(),
                              geom=ShardGeometry(vocab_size=16384), stats=st,
                              keep_files=keep_files))
    return out, st


def test_the_losing_block_is_dropped_and_counted_not_merely_out_ranked(tmp_path):
    """The pair must stop existing, not be tolerated. And the drop must be COUNTED — it comes out
    of `shard.n_examples`, which is the WR-92 shape."""
    ml, other = tmp_path / "Mathlib" / "A.lean", tmp_path / "Carleson" / "ForMathlib.lean"
    got, stats = _emit([_block("Shared.lemma", ml, "Mathlib.A"),
                        _block("Shared.lemma", other, "Carleson.ForMathlib")],
                       {"Shared.lemma": frozenset({str(ml)})})

    assert len(got) == 1, "exactly one library's block may survive a resolved collision"
    assert stats.n_cross_source_loser == 1
    assert stats.n_dropped >= 1, "the drop must reach n_dropped, or emit_frac lies"


def test_a_name_only_one_source_declares_is_never_looked_up(tmp_path):
    """The hot path must not pay for the rare case: 39 names of 295,110."""
    f = tmp_path / "Mathlib" / "A.lean"
    got, stats = _emit([_block("Solo.lemma", f, "Mathlib.A")], {"Other.name": frozenset()})

    assert len(got) == 1 and stats.n_cross_source_loser == 0


def test_without_the_map_nothing_is_dropped(tmp_path):
    """Single-source builds pass `keep_files=None`, and corpus_v2 must not move."""
    f = tmp_path / "Mathlib" / "A.lean"
    got, stats = _emit([_block("A.b", f, "Mathlib.A"), _block("A.b", f, "Mathlib.A")], None)

    assert len(got) == 2 and stats.n_cross_source_loser == 0


# ══ corpus_v5c's two build flags (2026-09-25) ════════════════════════════════════════════════════


def _cid(out: Path) -> str:
    return json.loads((out / "manifest.json").read_text(encoding="utf-8"))["corpus_id"]


def test_require_deps_record_drops_exactly_the_rows_whose_base_nobody_computed(seam):
    """A deps file recording `M.thm00`–`M.thm23` (the last sixteen with an EMPTY dep list, which is
    a record) and nothing for the other sixteen mathlib theorems or batteries' two — v5b's
    24,630-row shape. With the flag the unrecorded rows are dropped, counted under their own name,
    and the corpus is a different corpus. (24 kept, not 8: the temporal split needs >= 20 anchor
    files to have a cut position at all.)"""
    deps = seam["tmp"] / "deps_24.jsonl"
    deps.write_text(json.dumps({"decls": [
        {"full_name": f"M.thm{i:02d}", "deps": [f"M.help{i:02d}"] if i < 8 else []}
        for i in range(24)]}) + "\n", encoding="utf-8")
    base, out = seam["tmp"] / "out_24", seam["tmp"] / "out_require"
    _run_build(seam["cfg_dir"], "s21seam", seam["records"], deps, base)
    _run_build(seam["cfg_dir"], "s21seam", seam["records"], deps, out, ("--require-deps-record",))
    before = json.loads((base / "SUMMARY.json").read_text(encoding="utf-8"))["detail"]
    detail = json.loads((out / "SUMMARY.json").read_text(encoding="utf-8"))["detail"]
    assert before["build"]["n_no_deps_record"] == 0          # inert without the flag
    assert detail["n_examples"] == 24
    assert detail["build"]["n_no_deps_record"] == before["n_examples"] - 24
    assert _cid(out) != _cid(base)


def test_only_names_builds_the_keep_list_and_folds_it_into_the_id(seam):
    base = seam["tmp"] / "out_derived"
    keep_names = [f"M.thm{i:02d}" for i in range(22)] + ["B.thm_b1"]
    keep = seam["tmp"] / "keep.txt"
    keep.write_text("\n".join(keep_names) + "\n", encoding="utf-8")
    out = seam["tmp"] / "out_keep"
    _run_build(seam["cfg_dir"], "s21seam", seam["records"], seam["deps"], out,
               ("--only-names", str(keep)))
    detail = json.loads((out / "SUMMARY.json").read_text(encoding="utf-8"))["detail"]
    names = (out / "decls.txt").read_text(encoding="utf-8").split()
    assert sorted(names) == sorted(keep_names)
    assert detail["build"]["n_not_selected"] > 0
    assert _cid(out) != _cid(base)


def test_both_flags_off_leave_the_id_where_it_was(seam):
    """Default-off is the re-derivability contract: a build that passes neither flag must produce
    the id every published corpus was built under."""
    out = seam["tmp"] / "out_again"
    _run_build(seam["cfg_dir"], "s21seam", seam["records"], seam["deps"], out)
    assert _cid(out) == _cid(seam["tmp"] / "out_derived")


def test_a_deps_file_stamped_with_a_narrower_boundary_is_refused(seam):
    """The guard that would have caught canon_v9: its P2M deps were resolved under
    `(Mathlib., P2M.)` while the build declared four prefixes. Here the host declares mathlib AND
    batteries, and a file stamped `Mathlib.` alone must not build; the matching stamp must."""
    rows = [json.loads(ln) for ln in seam["deps"].read_text(encoding="utf-8").splitlines()]
    narrow = seam["tmp"] / "deps_narrow.jsonl"
    narrow.write_text("".join(json.dumps({**r, "premise_prefixes": ["Mathlib."]}) + "\n"
                              for r in rows), encoding="utf-8")
    with pytest.raises(SystemExit, match="REFUSED"):
        _run_build(seam["cfg_dir"], "s21seam", seam["records"], narrow, seam["tmp"] / "out_nar")
    right = seam["tmp"] / "deps_right.jsonl"
    right.write_text("".join(json.dumps({**r, "premise_prefixes": ["Mathlib.", "Batteries."]})
                             + "\n" for r in rows), encoding="utf-8")
    _run_build(seam["cfg_dir"], "s21seam", seam["records"], right, seam["tmp"] / "out_right")
    assert (seam["tmp"] / "out_right" / "manifest.json").is_file()


def test_pointer_rules_v2_is_corpus_identity_and_v1_is_the_published_labels(seam):
    """The label rule changes labels, so it must move the id — and the default must not."""
    from scmd.data.build import build_config_of
    from scmd.data.shard import ShardGeometry
    g = ShardGeometry(vocab_size=16384)
    assert build_config_of(g)["labels"] == "dep_indexed_v1"
    assert build_config_of(g, pointer_rules="v2")["labels"] == "dep_indexed_v2"
    out = seam["tmp"] / "out_v2"
    _run_build(seam["cfg_dir"], "s21seam", seam["records"], seam["deps"], out,
               ("--pointer-rules", "v2"))
    base = seam["tmp"] / "out_derived"
    assert _cid(out) != _cid(base)
    detail = json.loads((out / "SUMMARY.json").read_text(encoding="utf-8"))["detail"]
    assert detail["n_examples"] == seam["detail"]["n_examples"]     # labels move, rows do not


def test_pointer_rules_v3_and_its_references_travel_together_and_are_identity(seam):
    occ = seam["tmp"] / "occurrences.jsonl"
    occ.write_text(json.dumps({"mod": "Mathlib.F00", "n": "M.thm00", "refs": []}) + "\n",
                   encoding="utf-8")
    with pytest.raises(SystemExit, match="needs --resolved-refs"):
        _run_build(seam["cfg_dir"], "s21seam", seam["records"], seam["deps"],
                   seam["tmp"] / "out_v3a", ("--pointer-rules", "v3"))
    with pytest.raises(SystemExit, match="read only by --pointer-rules v3"):
        _run_build(seam["cfg_dir"], "s21seam", seam["records"], seam["deps"],
                   seam["tmp"] / "out_v3b", ("--resolved-refs", str(occ)))
    out = seam["tmp"] / "out_v3"
    _run_build(seam["cfg_dir"], "s21seam", seam["records"], seam["deps"], out,
               ("--pointer-rules", "v3", "--resolved-refs", str(occ)))
    assert _cid(out) not in (_cid(seam["tmp"] / "out_derived"), _cid(seam["tmp"] / "out_v2"))


def test_target_pointers_label_the_statement_and_refuse_a_row_with_no_source(seam):
    """corpus_v5c ruling 2. `M.thm00` cites `M.help00`; an occurrences line says its STATEMENT
    names `M.help00` at the `Nat100` span, so the built target must carry a pointer there. A second
    line for `M.thm01` whose record has no stmt_source is refused, never mislabelled."""
    import json as _json
    from scmd.data.premise import _from_source
    recs = [_json.loads(ln) for ln in seam["records"].read_text(encoding="utf-8").splitlines()]
    # blank one statement so the no-source refusal has something to fire on
    for ln in recs:
        for d in ln["decls"]:
            if d["full_name"] == "M.thm01":
                d["stmt_source"] = ""
    records = seam["tmp"] / "records_v3t.jsonl"
    records.write_text("".join(_json.dumps(ln) + "\n" for ln in recs), encoding="utf-8")
    t0 = _from_source("M.thm00", "theorem M.thm00 (hab100 : Nat100) (hcd100 : Nat100) : hab100 = hcd100")
    s0 = t0.index("Nat100")
    occ = seam["tmp"] / "occ_v3t.jsonl"
    occ.write_text("".join(_json.dumps(r) + "\n" for r in [
        {"mod": "Mathlib.F00", "n": "M.thm00", "refs": [],
         "target_refs": [[s0, s0 + 6, "M.help00"]], "target_cont": []},
        {"mod": "Mathlib.F01", "n": "M.thm01", "refs": [], "target_refs": [], "target_cont": []},
    ]), encoding="utf-8")
    out = seam["tmp"] / "out_v3t"
    _run_build(seam["cfg_dir"], "s21seam", records, seam["deps"], out,
               ("--pointer-rules", "v3", "--resolved-refs", str(occ), "--target-pointers"))
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert man["extra"]["labels"] == "dep_indexed_v3t"
    assert man["extra"]["target_pointers"]["n_pointers"] == 1
    assert man["extra"]["target_pointers"]["n_refused_no_source"] >= 1
    from scmd.data.shard import ShardReader
    r = ShardReader(out, check_geometry=False)
    i = list(r.decls).index("M.thm00")
    V = r.manifest.geometry.vocab_size
    assert [t for t in r.example(i)["target"] if t >= V] == [V + 0]
    assert "M.thm01" not in r.decls


def test_ambient_refuses_an_unstamped_deps_file(seam):
    amb = seam["tmp"] / "amb.json"
    amb.write_text(json.dumps({"constants": [{"name": "inferInstance", "reason": "r"}]}),
                   encoding="utf-8")
    with pytest.raises(SystemExit, match="REFUSED: .*no deps_stamp"):
        _run_build(seam["cfg_dir"], "s21seam", seam["records"], seam["deps"],
                   seam["tmp"] / "out_amb", ("--ambient", str(amb)))


def test_ambient_refuses_a_member_that_is_not_one_token(seam):
    """Article 2 at the build: `Nat.succ_le` is two ms16k tokens (`▁Nat.succ` `_le`), so declaring
    it ambient would make the model spell a name in pieces — refused before the stamp is read."""
    amb = seam["tmp"] / "amb2.json"
    amb.write_text(json.dumps({"constants": [{"name": "inferInstance", "reason": "r"},
                                             {"name": "Nat.succ_le", "reason": "r"}]}),
                   encoding="utf-8")
    with pytest.raises(SystemExit, match="REFUSED: .*1 member.*Article 2.*'Nat.succ_le' encodes to 2"):
        _run_build(seam["cfg_dir"], "s21seam", seam["records"], seam["deps"],
                   seam["tmp"] / "out_amb2", ("--ambient", str(amb)))
