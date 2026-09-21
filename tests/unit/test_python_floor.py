"""The declared `requires-python` floor, enforced instead of stated.

`pyproject.toml` says `requires-python = ">=3.11"` and explains why (tomllib is stdlib from 3.11).
Nothing checked it. On 2026-09-21 exactly one file in the tree broke it — `scmd/report/s27.py`
carried a NEWLINE INSIDE AN F-STRING REPLACEMENT FIELD, which is PEP 701 and therefore 3.12+ — and
the way it surfaced is the reason this file exists: the laptop's 3.11 interpreter could not import
the module, which took `tests/unit/test_report_s27.py` down at COLLECTION, which stopped the whole
suite. One line of syntax cost every test on that host.

WHY NOT `ast.parse(..., feature_version=(3, 11))`, WHICH IS THE OBVIOUS ANSWER. It does not work:
`feature_version` gates grammar, not the TOKENIZER, and PEP 701 changed the tokenizer. Measured on
3.13 — the offending construct parses clean at `feature_version=(3, 11)` and at `(3, 12)` alike, so
a guard built on it would have passed on the day the defect landed. This checks the token stream
instead, which is where the change actually lives.

The rule is narrow on purpose: a TRIPLE-quoted f-string may span lines on every version, so only a
single-quoted one that spans lines is evidence of 3.12+ syntax.
"""
from __future__ import annotations

import io
import re
import tokenize
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", "build", "dist", ".claude"}


def _python_floor() -> tuple[int, int]:
    text = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    m = re.search(r'requires-python\s*=\s*"[^"]*?(\d+)\.(\d+)', text)
    assert m, "pyproject.toml declares no requires-python — this guard has nothing to enforce"
    return int(m.group(1)), int(m.group(2))


def _sources() -> list[Path]:
    return [p for p in sorted(REPO.rglob("*.py"))
            if not (SKIP_DIRS & set(p.relative_to(REPO).parts))]


def test_the_floor_is_declared_and_is_the_one_this_guard_enforces() -> None:
    assert _python_floor() == (3, 11)


def test_no_module_uses_f_string_syntax_newer_than_the_declared_floor() -> None:
    """A single-quoted f-string spanning lines is PEP 701, i.e. above a 3.11 floor."""
    if _python_floor() >= (3, 12):
        return                                   # the floor moved; this class is legal again
    offenders: list[str] = []
    for path in _sources():
        try:
            toks = list(tokenize.generate_tokens(
                io.StringIO(path.read_text(encoding="utf-8")).readline))
        except (SyntaxError, tokenize.TokenError):
            continue                             # a parse failure is the other test's business
        start: tokenize.TokenInfo | None = None
        for t in toks:
            if t.type == getattr(tokenize, "FSTRING_START", -1):
                start = t
            elif t.type == getattr(tokenize, "FSTRING_END", -2) and start is not None:
                triple = start.string.endswith(('"""', "'''"))
                if not triple and t.end[0] != start.start[0]:
                    offenders.append(f"{path.relative_to(REPO)}:{start.start[0]}")
                start = None
    assert not offenders, (
        "f-string replacement fields spanning a newline are PEP 701 (3.12+), and "
        f"pyproject.toml declares >= {'.'.join(map(str, _python_floor()))}: {offenders}. "
        "Hoist the expression into a local — the string it builds is unchanged.")


def test_every_module_still_parses_on_this_interpreter() -> None:
    """The cheap half, so a syntax error cannot hide behind the narrow rule above."""
    import ast
    bad = []
    for path in _sources():
        try:
            ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            bad.append(f"{path.relative_to(REPO)}:{exc.lineno} {exc.msg}")
    assert not bad, bad
