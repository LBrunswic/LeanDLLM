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


# ══ WR-50: the tree restates stage state, and `SCOREBOARD.md` is the authority for it ════════════
#: `| **S8b** | **A** | **BUILT** … RED on two rows … |` — stage, track, state. The state cell is
#: everything after the second pipe, because it is prose and its shape is deliberately not fixed.
STATE_ROW = re.compile(r"^\|\s*\*{0,2}(S(?:1[0-8]|[0-9])[bc]?)\*{0,2}\s*\|[^|]*\|(?P<state>[^|]*)\|")
#: `| S8b | M2 dataset | RED | … |` — `tools/scoreboard.py index` writes it, status in column 3.
BOARD_ROW = re.compile(r"^\|\s*(S(?:1[0-8]|[0-9])[bc]?)\s*\|[^|]*\|\s*(?P<status>\S+)\s*\|")


def _scoreboard() -> dict[str, str]:
    """stage -> computed status, from the one file `plan/plan.md` names as the authority."""
    board = REPO / "reports" / "SCOREBOARD.md"
    out = {}
    for line in board.read_text(encoding="utf-8").splitlines():
        if (m := BOARD_ROW.match(line)):
            out[m.group(1)] = m.group("status")
    assert len(out) >= 10, f"parsed only {len(out)} rows from SCOREBOARD.md"
    return out


def test_no_plan_document_calls_a_stage_green_that_the_scoreboard_does_not():
    """The dangerous direction, and the one an executing agent acts on.

    `plan/plan.md` tells whoever executes a stage to read three things, and two of them are prose in
    this tree; the third is `SCOREBOARD.md`, which the plan's own authority table names as the
    authority for whether a stage is green. Prose that says green over a computed RED sends an
    agent into a phase whose dependency never passed — and `green` here is computed precisely so
    that it cannot be asserted by writing it down.
    """
    board = _scoreboard()
    checked, wrong = 0, []
    for path in sorted(PLAN.glob("**/*.md")):
        for line in path.read_text(encoding="utf-8").splitlines():
            m = STATE_ROW.match(line)
            if not m or m.group(1) not in board:
                continue
            checked += 1
            state, status = m.group("state"), board[m.group(1)]
            says_green = re.search(r"\bgreen\b", state) and not re.search(r"\bnot green\b", state)
            if says_green and status != "green":
                wrong.append(f"{path.relative_to(REPO)}: {m.group(1)} reads green, "
                             f"SCOREBOARD computes {status} — '{state.strip()}'")
    assert checked >= 5, f"only {checked} stage-state rows matched a SCOREBOARD row"
    assert not wrong, "plan prose contradicts the computed scoreboard:\n  " + "\n  ".join(wrong)


def test_a_phase_document_names_the_red_its_own_stage_landed_on():
    """The completeness direction, on the document `stage-audit` audits the work against.

    S8b is why this exists: it measured two failing rows, `plan/P3-dataset/objective.md` named one
    of them, and `plan/plan.md`'s index row named neither — so the tree's own summary said "BUILT"
    for a stage the scoreboard computes RED (WR-50, and WR-46 one level up). A phase's
    `objective.md` is the acceptance criteria of record, so it is the file held to naming it; the
    index row is held only to the weaker property above, because it is a one-line summary of a
    whole phase and cannot carry every row.
    """
    board = _scoreboard()
    missing = []
    for path in sorted(PLAN.glob("*/objective.md")):
        for line in path.read_text(encoding="utf-8").splitlines():
            m = STATE_ROW.match(line)
            if not m or board.get(m.group(1)) != "RED":
                continue
            if not re.search(r"\bRED\b", m.group("state")):
                missing.append(f"{path.relative_to(REPO)}: {m.group(1)} is RED on SCOREBOARD and "
                               f"its own phase document does not say so — '{m.group('state').strip()}'")
    assert not missing, "\n  ".join(missing)
