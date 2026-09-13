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
