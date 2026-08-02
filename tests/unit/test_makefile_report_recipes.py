"""A `report-*` recipe must be able to emit a RED report. WR-45, made structural.

S8b measured two failing rows and produced no report at all, because `report-S8b` ran its
measurement passes INSIDE the report chain. Every pass ends
`return 1 if any(m["verdict"] == "fail" for m in ms) else 0` — which is right, a failing row must
not be scripted past — and make stops a recipe at its first non-zero line. So the report became
unreachable at exactly the moment there was something to report, which is the inverse of the
project's central discipline: `status` is computed, and a RED is committed rather than repaired
away (S7 is the precedent, and it could only commit because `report-S7` starts from a
`measurements.json` that a SEPARATE target already wrote).

The rule this pins: **a `report-*` recipe may only merge measurements and emit.** Anything that
produces a measurement belongs to its own target, run first, whose exit code the operator reads.

The exemption list is deliberate and is not a way to keep the rule quiet. Five inherited recipes
still chain a measurement pass; all five belong to stages that are green, so the trap is latent
rather than sprung, and rewriting a green stage's committed evidence chain is not this test's job.
Naming them here keeps them counted — the same reason the legacy tokenizer stays pinned by a
negative test rather than deleted. A NEW report recipe is safe by default: it has to be added to
this list on purpose.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

MAKEFILE = Path(__file__).resolve().parents[2] / "Makefile"

#: Recipes whose measurement pass predates WR-45. Each is a latent instance of the same trap: it
#: will abort before emitting on the day its stage measures a failing row.
EXEMPT = {
    "report-S0b": "runs tools/measure/s0b_env.py — S0b green",
    "report-S2": "chains `make corpus` — S2 green",
    "report-S3": "chains `make deps` and s3-measure — S3 green",
    "report-S4": "chains `make tok-holdout` — S4 green",
    "report-S5": "chains `make tok-repl` — S5 green",
}

#: What a compliant recipe line may do: emit, merge already-written measurements, or check usage.
ALLOWED = (
    re.compile(r"\$\(MAKE\)\s+report\b"),
    re.compile(r"merge-measurements\b"),
    re.compile(r"^@?test\s+-n\b"),
    re.compile(r"^@"),                      # echo/usage guards, which cannot produce a measurement
)


def _recipes() -> dict[str, list[str]]:
    """`target -> recipe lines`, for every `report*` target. A tab starts a recipe line."""
    out: dict[str, list[str]] = {}
    current: str | None = None
    for raw in MAKEFILE.read_text(encoding="utf-8").splitlines():
        if raw.startswith("\t"):
            if current:
                out[current].append(raw.strip())
            continue
        if raw.startswith(" ") or not raw.strip():
            continue
        m = re.match(r"^([A-Za-z0-9_.-]+):(?!=)", raw)
        current = None
        if m and m.group(1).startswith("report"):
            current = m.group(1)
            out.setdefault(current, [])
    return out


def _continued(lines: list[str]) -> list[str]:
    """Join backslash continuations, so a wrapped `$(MAKE) report` is judged as one command."""
    joined, buf = [], ""
    for ln in lines:
        buf = f"{buf} {ln[:-1].strip()}" if ln.endswith("\\") else f"{buf} {ln}".strip()
        if not ln.endswith("\\"):
            joined.append(buf)
            buf = ""
    if buf:
        joined.append(buf)
    return joined


def test_the_makefile_still_has_report_recipes():
    """A parser that silently matches nothing would make every assertion below vacuous."""
    found = _recipes()
    assert len(found) >= 8, f"parsed only {sorted(found)}"
    assert "report-S8b" in found and "report-S14" in found


@pytest.mark.parametrize("target", sorted(set(_recipes()) - set(EXEMPT) - {"report"}))
def test_a_report_recipe_only_merges_and_emits(target):
    """No measurement pass inside a `report-*` chain — it would abort before emitting a RED."""
    for cmd in _continued(_recipes()[target]):
        assert any(p.search(cmd) for p in ALLOWED), (
            f"{target} runs `{cmd}`, which is not a merge or an emit. A measurement pass here "
            f"aborts the recipe on a failing row and the report is never written (WR-45). Give it "
            f"its own target and run that first, or add {target} to EXEMPT with the reason.")


def test_the_exempt_recipes_still_exist_and_still_chain_a_pass():
    """An exemption that no longer applies is a stale exemption. If one of these was rewritten to
    the compliant shape, drop it from `EXEMPT` rather than leaving the list overstating the trap."""
    found = _recipes()
    for target in EXEMPT:
        assert target in found, f"{target} is exempt but no longer exists"
        cmds = _continued(found[target])
        assert any(not any(p.search(c) for p in ALLOWED) for c in cmds), (
            f"{target} no longer chains a measurement pass — remove it from EXEMPT")
