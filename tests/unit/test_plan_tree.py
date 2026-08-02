"""The staged plan is a tree of documents, so its cross-references are checkable.

`plan/` replaces a single 19-stage document with ten phase directories, each carrying four support
files. That trade buys locality — an executing agent reads its own phase and stops — and it costs
exactly one thing: a single document cannot have a dangling internal link, and a tree of 41 can.
`CLAUDE.md` already links `plan/plan.md`, `plan/plan.md` links every phase directory, and each
phase's `grounding.md` links `references/notes/*` and `references/lean/notes/*` by relative path
from two directories down. None of that is enforced by anything the repo already runs.

Three invariants, each of which has a named way to break:

  * **every phase in the table has its four documents.** A phase added to the scheduler with no
    `objective.md` is a phase whose acceptance criteria live nowhere, and `objective.md` is what
    `stage-audit` audits the built work against.
  * **every relative link resolves.** The failure is silent for whoever wrote it and total for
    whoever follows it.
  * **every `[S<stage>]` block in `gates.toml` is claimed by exactly one phase.** A stage with
    pre-registered thresholds and no phase owning it is a stage nobody is scheduled to build. The
    converse is deliberately NOT asserted: a planned stage legitimately has no gates block until
    its opening commit lands one, which is the bar-predates-instrument discipline WR-37 verified.

Anti-vacuity floors are asserted on the link and file counts, because a glob that silently matches
nothing is the way a structural test dies without going red.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
PLAN = REPO / "plan"

#: The four support documents, named in `plan/plan.md`'s own table.
SUPPORT = ("objective.md", "caveats.md", "gates.md", "grounding.md")

#: `| **P3** | [dataset](P3-dataset/) | M2 `scmd.data` | S6, S7, S7b, S7c, **S8b**, S8 | …`
PHASE_ROW = re.compile(
    r"^\|\s*\*\*(P\d)\*\*\s*\|\s*\[[^\]]+\]\((?P<dir>[^)]+?)/?\)\s*\|[^|]*\|(?P<stages>[^|]*)\|")
LINK = re.compile(r"\[(?P<text>[^\]]*)\]\((?P<target>[^)]+)\)")
#: `S8b` / `S0b` / `S16` — the same shape `.githooks/commit-msg` will accept in a subject line.
STAGE = re.compile(r"S(?:1[0-8]|[0-9])[bc]?")


def _phase_rows() -> list[tuple[str, str, list[str]]]:
    """(phase, directory, stages) parsed from the scheduler table in `plan/plan.md`."""
    rows = []
    for line in (PLAN / "plan.md").read_text(encoding="utf-8").splitlines():
        m = PHASE_ROW.match(line)
        if m:
            stages = STAGE.findall(m.group("stages"))
            rows.append((m.group(1), m.group("dir"), stages))
    return rows


def test_every_phase_in_the_table_has_its_four_support_documents():
    rows = _phase_rows()
    assert len(rows) == 10, f"expected ten phases in plan/plan.md's table, parsed {len(rows)}"
    missing = [
        f"{phase}: {d}/{doc}"
        for phase, d, _ in rows
        for doc in SUPPORT
        if not (PLAN / d / doc).is_file()
    ]
    assert not missing, "phase documents named by the scheduler but absent:\n  " + "\n  ".join(missing)


def test_every_relative_link_in_the_plan_tree_resolves():
    files = sorted(PLAN.glob("**/*.md"))
    assert len(files) >= 41, f"plan tree shrank to {len(files)} files — floor is 41"

    checked, dangling = 0, []
    for path in files:
        for m in LINK.finditer(path.read_text(encoding="utf-8")):
            target = m.group("target").split("#", 1)[0]
            # `~/.claude/plans/...` is the superseded single-document plan, deliberately outside
            # the repo: it is the historical record editions 1-6 of WORK_REVIEW audited against.
            if not target or target.startswith(("http://", "https://", "mailto:", "~")):
                continue
            checked += 1
            if not (path.parent / target).resolve().exists():
                dangling.append(f"{path.relative_to(REPO)}: [{m.group('text')}]({target})")

    assert checked >= 150, f"only {checked} relative links checked — the floor is 150"
    assert not dangling, "dangling links in the plan tree:\n  " + "\n  ".join(dangling)


def test_every_pre_registered_stage_is_claimed_by_exactly_one_phase():
    owners: dict[str, list[str]] = {}
    for phase, _, stages in _phase_rows():
        for stage in stages:
            owners.setdefault(stage, []).append(phase)

    gated = {
        m.group(1)
        for line in (REPO / "config" / "gates.toml").read_text(encoding="utf-8").splitlines()
        if (m := re.match(r"^\[(S[0-9]+[bc]?)\]$", line.strip()))
    }
    assert len(gated) >= 20, f"only {len(gated)} stage blocks parsed from gates.toml"

    unclaimed = sorted(gated - owners.keys())
    assert not unclaimed, (
        f"stages with pre-registered gates that no phase schedules: {unclaimed}. "
        "A threshold nobody is committed to measuring is a threshold nobody will move honestly."
    )
    doubled = {s: p for s, p in owners.items() if len(p) > 1}
    assert not doubled, f"stages claimed by more than one phase: {doubled}"
