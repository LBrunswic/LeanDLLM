"""`elaboration_path`: a package's lakefile `leanOptions` reach the REPL without moving a line.

The REPL reads a file, not a lake target, so FLT's 20× heartbeats and
`backward.isDefEq.respectTransparency.types false` never applied — 19 of the first 79 P2M files
failed on the 2026-09-13 GCP run with errors `lake build` does not produce, and 4 of 4 cleared once
the options were applied. These tests pin the property that makes applying them SAFE: every REPL
position is joined to the ORIGINAL source's line index, so no line may move.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytest

from scmd.lean.corpus import elaboration_path

OPTS = ("maxHeartbeats 4000000", "backward.isDefEq.respectTransparency.types false")


@dataclass(frozen=True)
class _Src:
    lean_options: tuple[str, ...] = ()


SRC = """import Mathlib
public meta import P2M.Util
namespace X
theorem t : True := by
  trivial
end X
"""


def _write(tmp_path: Path, text: str) -> Path:
    p = tmp_path / "F.lean"
    p.write_text(text, encoding="utf-8")
    return p


def test_no_options_is_the_file_itself(tmp_path: Path) -> None:
    p = _write(tmp_path, SRC)
    with elaboration_path(p, _Src()) as q:
        assert q == p
    with elaboration_path(p, None) as q:
        assert q == p


def test_options_land_on_the_last_import_line_and_no_line_moves(tmp_path: Path) -> None:
    p = _write(tmp_path, SRC)
    with elaboration_path(p, _Src(OPTS)) as q:
        assert q != p
        got = q.read_text(encoding="utf-8").split("\n")
    want = SRC.split("\n")
    assert len(got) == len(want)
    assert got[1] == want[1] + " set_option maxHeartbeats 4000000" \
        " set_option backward.isDefEq.respectTransparency.types false"
    assert [g for i, g in enumerate(got) if i != 1] == [w for i, w in enumerate(want) if i != 1]
    assert p.read_text(encoding="utf-8") == SRC, "the original file must never be touched"


def test_the_copy_is_removed_even_when_the_body_raises(tmp_path: Path) -> None:
    p = _write(tmp_path, SRC)
    seen: list[Path] = []
    with pytest.raises(RuntimeError):
        with elaboration_path(p, _Src(OPTS)) as q:
            seen.append(q)
            raise RuntimeError("repl died")
    assert seen and not seen[0].exists()


def test_refuses_a_file_with_no_import_line(tmp_path: Path) -> None:
    p = _write(tmp_path, "theorem t : True := trivial\n")
    with pytest.raises(ValueError, match="no import line"):
        with elaboration_path(p, _Src(OPTS)):
            pass


@pytest.mark.parametrize("tail", [" -- why", " /- why -/"])
def test_refuses_a_last_import_line_whose_comment_would_swallow_them(tmp_path: Path, tail: str) -> None:
    p = _write(tmp_path, f"import Mathlib{tail}\ntheorem t : True := trivial\n")
    with pytest.raises(ValueError, match="comment"):
        with elaboration_path(p, _Src(OPTS)):
            pass


def test_host_config_parses_lean_options(tmp_path: Path) -> None:
    from scmd.common.paths import CorpusSource
    assert CorpusSource.__dataclass_fields__["lean_options"].default == ()


def test_smallest_first_is_ascending_and_complete(tmp_path: Path) -> None:
    from scmd.lean.corpus import schedule_files
    files = []
    for name, n in (("a", 50_000), ("b", 10), ("c", 45_000), ("d", 300), ("e", 10)):
        p = tmp_path / f"{name}.lean"
        p.write_bytes(b"x" * n)
        files.append(p)
    got = schedule_files(files, heavy_bytes=40_000, smallest_first=True)
    assert [p.name for p in got] == ["b.lean", "e.lean", "d.lean", "c.lean", "a.lean"]
    default = schedule_files(files, heavy_bytes=40_000)
    assert sorted(default) == sorted(got) and default != got


# ══ per-target contexts: the same options, one layer down ═════════════════════════════════════════
def test_a_source_without_options_keeps_mathlibs_block_byte_identically() -> None:
    from scmd.lean.env_cache import MATHLIB_LEAN_OPTIONS, declaration_context, lean_options_block
    assert lean_options_block(None) == MATHLIB_LEAN_OPTIONS
    assert lean_options_block(_Src()) == MATHLIB_LEAN_OPTIONS
    src = "import Mathlib\nnamespace X\ntheorem t : True := trivial\n"
    assert declaration_context(src, src.index("theorem")) == \
        "import Mathlib\n" + MATHLIB_LEAN_OPTIONS + "namespace X\n"


def test_a_source_with_options_gets_exactly_its_own_and_not_mathlibs() -> None:
    from scmd.lean.env_cache import declaration_context
    src = "import Mathlib\nimport P2M.Util\nnamespace X\ntheorem t : True := trivial\n"
    got = declaration_context(src, src.index("theorem"), src=_Src(OPTS))
    assert got == ("import Mathlib\nimport P2M.Util\n"
                   "set_option maxHeartbeats 4000000\n"
                   "set_option backward.isDefEq.respectTransparency.types false\n"
                   "namespace X\n")
    assert "maxSynthPendingDepth" not in got


@dataclass(frozen=True)
class _NamedSrc:
    name: str
    package_root: Path
    lean_options: tuple[str, ...] = ()


def _row(file: str, library: str | None = None) -> dict:
    r = {"file": file, "char_start": 15, "stmt_source": "theorem t : True", "full_name": "X.t"}
    if library:
        r["library"] = library
    return r


def test_prepare_targets_refuses_a_non_mathlib_row_whose_source_was_not_passed(tmp_path: Path) -> None:
    from scmd.lean.corpus import prepare_targets
    with pytest.raises(ValueError, match="flt_p2m"):
        prepare_targets([_row("P2M/A.lean", "flt_p2m")], tmp_path)


def test_prepare_targets_reads_the_rows_own_source_root_and_options(tmp_path: Path) -> None:
    from scmd.lean.corpus import prepare_targets
    pkg = tmp_path / "flt"
    (pkg / "P2M").mkdir(parents=True)
    (pkg / "P2M" / "A.lean").write_text("import Mathlib\ntheorem t : True := trivial\n", encoding="utf-8")
    got = prepare_targets([_row("P2M/A.lean", "flt_p2m")], tmp_path / "mathlib",
                          sources=[_NamedSrc("flt_p2m", pkg, OPTS)])
    assert got[0]["header"] == ("import Mathlib\nset_option maxHeartbeats 4000000\n"
                                "set_option backward.isDefEq.respectTransparency.types false\n")


# ══ the REPL binary pin and the skeleton switch ═══════════════════════════════════════════════════
def _paths_with_bin(tmp_path: Path, content: bytes, **kw):
    from scmd.lean.repl import LeanPaths
    d = tmp_path / "repl"
    (d / ".lake" / "build" / "bin").mkdir(parents=True)
    (d / ".lake" / "build" / "bin" / "repl").write_bytes(content)
    return LeanPaths(library=tmp_path, repl_dir=d, **kw)


def test_a_binary_whose_digest_differs_from_the_pin_is_refused(tmp_path: Path) -> None:
    import hashlib
    from scmd.lean.repl import available
    good = hashlib.sha256(b"stock").hexdigest()
    ok, _ = available(_paths_with_bin(tmp_path / "a", b"stock", expect_repl_sha256=good))
    assert ok
    ok, why = available(_paths_with_bin(tmp_path / "b", b"patched", expect_repl_sha256=good))
    assert not ok and "different binary" in why


def test_skeleton_without_a_binary_pin_is_refused_at_load(tmp_path: Path) -> None:
    import tomllib
    from scmd.common import paths as P
    src = Path(P.__file__).resolve().parents[2] / "config" / "hosts" / "node1-v5.toml"
    import re
    text = re.sub(r'(?m)^repl_binary_sha256 = .*\n', '', src.read_text(encoding="utf-8"))
    text = text.replace('repl_commit = "bbeedf3"', 'repl_commit = "bbeedf3"\nrepl_skeleton = true', 1)
    bad = tmp_path / "node1-v5.toml"
    bad.write_text(text, encoding="utf-8")
    assert tomllib.loads(text)["lean"]["repl_skeleton"] is True
    with pytest.raises(ValueError, match="repl_binary_sha256"):
        P._parse(bad, "node1-v5")


def test_run_file_sends_skeleton_only_when_configured(tmp_path: Path) -> None:
    from scmd.lean.repl import ReplSession
    sent = []
    for flag in (False, True):
        s = ReplSession.__new__(ReplSession)
        s.paths = _paths_with_bin(tmp_path / str(flag), b"x", skeleton=flag)
        s.send = lambda payload, timeout_s=0, _l=sent: _l.append(payload)
        s.run_file("F.lean", infotree="full")
    assert "skeleton" not in sent[0] and sent[1]["skeleton"] is True
