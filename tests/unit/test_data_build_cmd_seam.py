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
    x = seam["rows"]["shard.cross_library_dup_count"]
    assert x["tol"] == "<=" and x["target"] == 0, \
        "a multi-source build with no --stage must be judged by [S21], not rendered report-only"
    s = seam["rows"]["shard.emitted_sorry_count"]
    assert s["tol"] == "<=" and s["target"] == 0
    assert seam["rows"]["shard.source_count"]["measured"] == 2


def test_the_planted_collision_and_sorry_are_the_only_gated_failures(seam):
    """MAJOR 2's repair: the seam itself. `cmd_build`'s own loop must carry EVERY file a name was
    parsed from into `attribute_sources`, and its own `classify_sorry` pass must see every block.

    The round-2 mutation was run against this test and is red: replacing the loop's
    `files_of_decl.setdefault(name, set()).add(d["file"])` with a first-wins collapse
    (`if name not in files_of_decl: files_of_decl[name] = {d["file"]}`) makes `Shared.dup`'s
    batteries file invisible, `cross_library_dup_count` measures 0, and the verdict flips to pass
    — a fully green suite shipping the exact mis-attribution defect 1 named. Dropping the
    `classify_sorry` accumulation does the same to the sorry row.
    """
    x = seam["rows"]["shard.cross_library_dup_count"]
    assert x["measured"] == 1 and x["verdict"] == "fail", \
        "one name declared by both libraries is one cross-source pair, and it must FAIL the gate"
    assert seam["detail"]["cross_source"]["collisions"][0]["decl"] == "Shared.dup"
    assert set(seam["detail"]["cross_source"]["collisions"][0]["sources"]) == \
        {"mathlib", "batteries"}

    s = seam["rows"]["shard.emitted_sorry_count"]
    assert s["measured"] == 1 and s["verdict"] == "fail"
    assert "B.sorry_thm" in seam["detail"]["emitted_sorry"]["decls"]

    failing = {k for k, r in seam["rows"].items() if r["verdict"] == "fail"}
    assert failing == {"shard.cross_library_dup_count", "shard.emitted_sorry_count"}, \
        "the fixture is built so the two planted defects are the ONLY red rows"
    assert seam["rc"] == 1, "a failing gated row must fail the build"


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
