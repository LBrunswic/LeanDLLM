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

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
PLAN = REPO / "plan"
REPORTS = REPO / "reports"

#: The four support documents, named in `plan/plan.md`'s own table.
SUPPORT = ("objective.md", "caveats.md", "gates.md", "grounding.md")

#: `| **P3** | [dataset](P3-dataset/) | M2 `scmd.data` | S6, S7, S7b, S7c, **S8b**, S8 | …`
#: `P\d+`, NOT `P\d`. The single-digit form silently stopped matching when P10 was added on
#: 2026-08-09: the table gained a row, the parser returned the same ten, and both this module's
#: four-document contract and its stage-ownership check went on describing a nine-phase plan while
#: passing. A parser that narrows in silence is the failure every anti-vacuity floor here guards
#: against, and it reached the parser itself.
PHASE_ROW = re.compile(
    r"^\|\s*\*\*(P\d+)\*\*\s*\|\s*\[[^\]]+\]\((?P<dir>[^)]+?)/?\)\s*\|[^|]*\|(?P<stages>[^|]*)\|")
LINK = re.compile(r"\[(?P<text>[^\]]*)\]\((?P<target>[^)]+)\)")
#: `S8b` / `S0b` / `S16` — the same shape `.githooks/commit-msg` will accept in a subject line.
#:
#: ONE definition, interpolated into the four regexes below. It used to be four copies capped at
#: `S18`, and the cap was invisible until P10 added `[S19]`: `test_every_pre_registered_stage_is
#: _claimed_by_exactly_one_phase` reported the stage as unclaimed, which is true but is not why —
#: no phase row COULD claim it, because the parser could not read the id. A pattern duplicated
#: five times (six, with the commit hook) fails in whichever copy you forget.
#: Longest branch FIRST — alternation is leftmost-first, so `[0-9]` leading makes `S10`
#: match as `S1` and every two-digit stage read as unclaimed. The pre-P10 pattern had
#: `1[0-8]` first for exactly this reason.
#:
#: 2026-09-11: THE SAME CAP, A THIRD TIME. The hand-extended alternation stopped at 39 by
#: construction, and P16 schedules S40-S43 — which would have matched as `S4`, a stage P2 already
#: claims, so `test_every_pre_registered_stage_is_claimed_by_exactly_one_phase` would have failed
#: on a DOUBLE CLAIM and sent the next reader looking at the table instead of at this line. The
#: bound is now two digits rather than a list that needs editing again at S50, which is also what
#: `.githooks/commit-msg` was widened to in the same phase.
#: 2026-09-30: the suffix admits `d` too (`[S43d]`, corpus_v5d); the gated-block regex below agrees.
#: 2026-10-04: `e` and `f` too (`[S43e]` corpus v5e's view and tokenizer, `[S43f]` its first pilot).
_S: str = r"S(?:[1-9][0-9]|[0-9])[b-f]?"
STAGE = re.compile(_S)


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
    assert len(rows) == 17, (
        f"expected seventeen phases in plan/plan.md's table (P0-P13 build, P14 tunes, P15 is the "
        f"2026-09 round, P16 is corpus_v5), parsed {len(rows)}. If this drops, check PHASE_ROW "
        f"before checking the table — the parser has narrowed silently once already."
    )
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
        if (m := re.match(r"^\[(S[0-9]+[b-f]?)\]$", line.strip()))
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
STATE_ROW = re.compile(rf"^\|\s*\*{{0,2}}({_S})\*{{0,2}}\s*\|[^|]*\|(?P<state>[^|]*)\|")
#: `| S8b | M2 dataset | RED | … |` — `tools/scoreboard.py index` writes it, status in column 3.
BOARD_ROW = re.compile(rf"^\|\s*({_S})\s*\|[^|]*\|\s*(?P<status>\S+)\s*\|")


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


# ══ WR-77: the guard above is per-STAGE, and a PHASE can go stale on its own ═════════════════════
#: `| **P8** | [gate](P8-gate/) | runs · **R4** | S16, S17 | … | P5, P6, P7 | not started |` — the
#: same rows `PHASE_ROW` reads, matched loosely because this check wants the LAST cell (the state)
#: rather than the stage cell, and the state's shape is deliberately unfixed.
PHASE_INDEX_ROW = re.compile(r"^\|\s*\*{0,2}(P[0-9])\*{0,2}\s*\|")
#: `> **Stages:** S16, S17 · **Depends on:** P5, P6, P7 · **State:** not started`
OBJ_STATE = re.compile(r"\*\*State:\*\*(?P<state>.*)")
STAGE_ID = re.compile(rf"\b{_S}\b")


def _emitted() -> set[str]:
    """Stages with a committed report — the cheapest possible evidence that work happened."""
    return {p.name.split("-")[0] for p in (REPO / "reports").glob("S*.json")}


def test_no_phase_reads_not_started_when_one_of_its_stages_has_emitted_a_report():
    """WR-77. Two documents read "not started" against an emitted S16 and a finished 100-epoch arm.

    The stage-level guard above could not see it: it matches rows keyed by a STAGE id, and both
    stale claims were keyed by a PHASE — `plan/plan.md`'s P8 index row and
    `plan/P8-gate/objective.md`'s `**State:**` line. A phase state is prose and deliberately
    unfixed in shape, so the only mechanical thing worth asserting is the one that actually went
    wrong: a phase cannot be "not started" once one of its own stages has a committed report.

    Deliberately weak in the other direction. It does not check that the state is ACCURATE — no
    string can be derived for "SCMD arm complete, AR arm running" — only that the strongest
    falsifiable claim in it is not contradicted by a file on disk.
    """
    emitted, stale = _emitted(), []
    assert emitted, "no committed reports found — the glob moved"

    for line in (PLAN / "plan.md").read_text(encoding="utf-8").splitlines():
        if not PHASE_INDEX_ROW.match(line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4:
            continue
        phase, stages, state = cells[0], set(STAGE_ID.findall(cells[3])), cells[-1]
        if "not started" in state.lower() and (stages & emitted):
            stale.append(f"plan/plan.md: {phase} reads 'not started' but "
                         f"{sorted(stages & emitted)} emitted")

    for path in sorted(PLAN.glob("*/objective.md")):
        for line in path.read_text(encoding="utf-8").splitlines():
            m = OBJ_STATE.search(line)
            if not m or "not started" not in m.group("state").lower():
                continue
            # The stage list is on the SAME line — `**Stage:** S13 · … · **State:** not started`.
            # Singular and plural both occur, so the ids are read off the line rather than a label.
            stages = set(STAGE_ID.findall(line[:m.start()]))
            if stages & emitted:
                stale.append(f"{path.relative_to(REPO)}: **State:** reads 'not started' but "
                             f"{sorted(stages & emitted)} emitted")

    assert not stale, ("phase state contradicts the reports on disk:\n  " + "\n  ".join(stale))


# ══ WR-50: the tree restates `[m]` figures, and the committed reports are the authority ══════════
#: `` `assemble.k_freq_maxdev` 0.012705 ``, `` `eval.gold_oracle_pass1` = 1.000000 ``,
#: `` `eval.gold_oracle_pass1 = 0.985` `` — a measurement key, then its value, with NOTHING between
#: but whitespace or an `=`. That is deliberately the narrowest idiom in the tree, and it is the one
#: that asserts a CURRENT value: any intervening word ("reads", "then read", "report-only at",
#: "196/200") is narration the parser does not read, and a table cell boundary (`| 0.0041 |`, which
#: is how `gates.md` lays out thresholds) does not match at all. `test_reports_gap_prose.py` made the
#: same trade for the same reason — the general form is not implementable without false positives,
#: and a test that misparses prose is worse than one with narrower reach.
RESTATED = re.compile(r"`(?P<key>[a-z][a-z0-9_]*\.[a-z0-9_]+)`?(?:\s*=\s*|\s+)(?P<val>\d+\.\d+)\b")


def _committed_measurements() -> dict[str, list[tuple[str, float]]]:
    """key -> [(report, measured)] over every committed `reports/S*.json`, numeric rows only.

    A list, not a value: one key legitimately has a row in more than one report — `assemble.
    k_freq_maxdev` is 0.003869 in S8 and 0.012705 in S8b, `premise.under_lp_frac` 0.928054 in S6 and
    0.943914 in S8b — because two stages measured the same thing on two corpora. So the check below
    is "this is one of the committed values for that key", never "this is THE value".
    """
    out: dict[str, list[tuple[str, float]]] = {}
    for jp in sorted(REPORTS.glob("S*.json")):
        for m in json.loads(jp.read_text(encoding="utf-8")).get("measurements", []):
            v = m.get("measured")
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out.setdefault(str(m.get("key")), []).append((jp.name, float(v)))
    return out


def test_an_m_figure_the_plan_restates_matches_the_committed_report_it_cites():
    """The second conjunct of WR-50, and the half `94cf373` did not build.

    `plan/plan.md`'s authority table names `reports/<stage>-*.json` as the authority for *"a measured
    `[m]` figure"* and its own rule for the tree is that every restated number *"is a **snapshot**:
    if it disagrees with the authority, the authority wins and the document is stale — fix it in the
    same commit."* Nothing enforced that: the two tests above read `SCOREBOARD.md`'s status column
    and `gates.toml`'s block names, and neither opens a report. WR-53 is what the hole looks like
    with a live instance in it — `plan/P8-gate/gates.md` restating `111.8 ± 15%` while the
    measurement that superseded it landed with no check between them.

    REACH, stated honestly: this checks the FIVE bare `key value` restatements the tree currently
    carries — `nearmiss.per_example` 1.776, `assemble.k_freq_maxdev` 0.012705 and
    `assemble.tier_mix_maxdev` 0.0390 in `plan/P3-dataset/objective.md`, and
    `eval.gold_oracle_pass1` 1.000000 twice in `plan/plan.md`. It does not read the ± tolerances in
    `gates.md`'s tables (those are thresholds and `test_gates_*.py` owns them), figures written as
    fractions (`197/200`), figures narrated in words, or any number whose key the prose does not
    name. It found a sixth on the day it was written — `plan/plan.md`'s Provenance block restated
    `eval.gold_oracle_pass1 = 0.985` against a committed 1.0, WR-58 having closed underneath it —
    and that line is now narrated rather than asserted, which is the escape hatch and the only one:
    a superseded figure is stated in words. The floor below keeps the reach from silently becoming
    zero.
    """
    committed = _committed_measurements()
    checked, wrong = 0, []
    for path in sorted(PLAN.glob("**/*.md")):
        text = path.read_text(encoding="utf-8")
        for m in RESTATED.finditer(text):
            rows = committed.get(m.group("key"))
            if not rows:
                continue  # no committed numeric row for that key — the stage has not emitted one
            val, dp = float(m.group("val")), len(m.group("val").split(".")[1])
            # The prose rounds (`0.0390` for 0.039, `341.593` for 341.5931969999974), so the test is
            # "rounds to what was written at the precision it was written to", not equality.
            if any(abs(v - val) <= 0.5 * 10 ** -dp + 1e-12 for _, v in rows):
                checked += 1
                continue
            wrong.append(
                f"{path.relative_to(REPO)}:{text[:m.start()].count(chr(10)) + 1}: restates "
                f"{m.group('key')} = {m.group('val')}, and the committed reports say "
                + ", ".join(f"{v} ({name})" for name, v in rows)
                + " — the snapshot is stale, and plan.md's own authority table says the report wins")
    assert not wrong, "plan prose contradicts the committed reports:\n  " + "\n  ".join(wrong)
    assert checked >= 5, (
        f"only {checked} restated [m] figures matched a committed measurement row — the floor is 5. "
        "If the tree deliberately stopped restating them, drop this floor in the same commit.")


#: A phase document restating a gate threshold: `**63.57 epochs/day ± 15%**`, `**11.533**`,
#: `| `epochs_per_day` ± `epochs_per_day_tol_frac` | **63.57 ± 15%** …`. The key is named in prose
#: (`epochs_per_day`, `peak_vram_gb_max`, `*_step_ms`) and the value is the first bolded number
#: after it on the same line.
GATED_KEYS = ("epochs_per_day", "peak_vram_gb_max", "pilot_step_ms", "main_step_ms")


def _gate_thresholds() -> dict[str, list[float]]:
    """key -> every value any stage pins it to. A list, because `[S16]` and `[S18]` both pin
    `epochs_per_day` and legitimately disagree — the check is "one of the committed pins", never
    "the pin", exactly as the report-side check above is."""
    import tomllib

    with (REPO / "config" / "gates.toml").open("rb") as fh:
        gates = tomllib.load(fh)
    out: dict[str, list[float]] = {}
    for block in gates.values():
        if not isinstance(block, dict):
            continue
        for k, v in (block.get("thresholds") or {}).items():
            if k in GATED_KEYS and isinstance(v, (int, float)) and not isinstance(v, bool):
                out.setdefault(k, []).append(float(v))
    return out


#: The three spellings the tree actually uses, verified by reading it rather than assumed:
#:   1. ``| `epochs_per_day` ± `epochs_per_day_tol_frac` | **63.57 ± 15%** …``  (a `gates.md` row)
#:   2. ``| `peak_vram_gb_max` | **11.533** — …``                              (a `gates.md` row)
#:   3. ``**63.57 epochs/day ± 15%**`` / ``**22.13 epochs/day**``              (prose, unit INSIDE
#:      the bold span — which is what made the first draft of this pattern vacuous, since it
#:      required a closing ``**`` before the unit and the tree never writes one)
RESTATED_THRESHOLD = re.compile(
    r"(?:`(?P<k1>epochs_per_day|peak_vram_gb_max|pilot_step_ms|main_step_ms)`"
    r"(?P<tail>[^|\n]*\|[^|\n]*?)\*\*(?P<v1>\d+\.\d+)"
    r"|\*\*(?P<v2>\d+\.\d+)\s+(?P<k2>epochs/day))")


def test_a_gate_threshold_the_plan_restates_matches_config_gates_toml():
    """WORK_REVIEW WR-69, and the class it closes has now recurred three times.

    WR-49 (§5.2 stale after S8b), WR-53 (`[S16]`/`[S18]` unvisited by P4's re-pin) and WR-67 (the
    plan tree and the whitepaper unvisited by the adopted stack's) are one defect: a threshold moves
    in `config/gates.toml` and the documents that restate it do not follow. Each time the remedy was
    a pass over the documents, which is the remedy that does not prevent a fourth.

    TWO CHECKS EXISTED AND NEITHER REACHED HERE.
    `test_an_m_figure_the_plan_restates_matches_the_committed_report_it_cites` compares plan prose
    against `reports/*.json` and says in its own docstring that it *"does not read the ± tolerances
    in `gates.md`'s tables (those are thresholds and `test_gates_*.py` owns them)"* — but no
    `test_gates_*.py` opens a plan document (`grep -rn "read_text\\|open(" tests/unit/test_gates_*.py
    | grep -c plan` is 0). So the plan-side half of thresholds was owned by nobody, and WR-67's live
    instances sat exactly there: `plan/P8-gate/objective.md`'s "42.0 epochs/day ± 15%" against a
    `gates.toml` reading 63.57.

    REACH, stated honestly as its sibling does, and the first draft got it WRONG in the way worth
    recording: the pattern required ``**63.57**`` with a closing ``**`` before the unit, and the
    tree writes ``**63.57 epochs/day ± 15%**`` with the unit inside the bold span — so it matched
    nothing, passed, and was checking air. It was caught by perturbing `plan/P8-gate/objective.md`
    back to the pre-re-pin `42.0` and finding the test still green. **A structural test that has
    never been seen to fail is a claim, not a check.**

    What it reads now: the three spellings the tree actually uses (two `gates.md` table rows and the
    prose form), in `objective.md` and `gates.md` only. It does not read a VRAM cap written without
    its key, a figure narrated in words, or a value inside a "was X, now Y" clause. The floor below
    matters more than the pattern: if the tree stops restating thresholds in a shape this can see,
    the floor goes red rather than the check silently passing on nothing.
    """
    pins = _gate_thresholds()
    checked, wrong = 0, []
    # SCOPED TO THE TWO DOCUMENTS THAT STATE THE LIVE CRITERION, and the scope is principled rather
    # than convenient. `plan/plan.md`'s own table says `objective.md` answers *"what property must
    # hold when I stop"* and `gates.md` *"how is this stage judged"* — those must agree with
    # `config/gates.toml`. `caveats.md` answers *"what will bite me"* and `grounding.md` *"what is
    # this built on"*: both necessarily quote SUPERSEDED values, because every re-pin here is
    # disclosed old-and-new and the history is the point. Running this over `caveats.md` flagged
    # `[S18]` carried … 16.2 epochs/day` — a correct sentence about what P4's block landed — which
    # is the check policing prose it has no business policing.
    live = sorted(set(PLAN.glob("**/objective.md")) | set(PLAN.glob("**/gates.md")))
    assert len(live) >= 18, f"expected two live documents per phase, found {len(live)}"
    for path in live:
        text = path.read_text(encoding="utf-8")
        for m in RESTATED_THRESHOLD.finditer(text):
            key = m.group("k1") or ("epochs_per_day" if m.group("k2") else None)
            val = m.group("v1") or m.group("v2")
            if not key or key not in pins:
                continue
            line = text[:m.start()].count("\n") + 1
            dp = len(val.split(".")[1])
            if any(abs(p - float(val)) <= 0.5 * 10 ** -dp + 1e-12 for p in pins[key]):
                checked += 1
                continue
            # A "was X" clause is provenance, not a claim about the current pin, and the tree keeps
            # them deliberately — every re-pin here is disclosed old-and-new. Only an unqualified
            # restatement is a finding.
            ctx = text[max(0, m.start() - 90):m.start()].lower()
            if "was " in ctx or "~~" in ctx or "superseded" in ctx:
                continue
            wrong.append(
                f"{path.relative_to(REPO)}:{line}: restates {key} = {val}, and config/gates.toml "
                f"pins it to {sorted(set(pins[key]))} — plan.md's authority table says the gate "
                "file wins and the document is stale; fix it in the same commit")
    assert not wrong, "plan prose contradicts config/gates.toml:\n  " + "\n  ".join(wrong)
    assert checked >= 4, (
        f"only {checked} restated thresholds matched a pin — the floor is 4. If the tree "
        "deliberately stopped restating them, drop this floor in the same commit.")


# ══ the green claim keyed by a PHASE, which STATE_ROW anchors past ═══════════════════════════════
#: A bold span: `**S19 GREEN**`, `**S21c DONE (2026-08-11)**`. The tree writes its stage verdicts in
#: bold by convention, which is what makes the claim locatable without parsing prose.
BOLD_CLAIM = re.compile(r"\*\*([^*\n]{2,200}?)\*\*")
#: Words that assert a stage finished well. `BUILT` is deliberately absent — S8b is BUILT and RED,
#: and the tree is right to say so.
DONE_WORD = re.compile(r"\b(GREEN|green|DONE)\b")


def test_no_phase_keyed_row_calls_a_stage_done_that_the_scoreboard_does_not_carry():
    """WR-50/WR-77's remaining gap, and the one the corpus_v3 review walked into.

    `STATE_ROW` anchors on a STAGE id in column 1. `plan/plan.md`'s corpus row is keyed `**P10**`,
    so its cell — which read *"**S21c DONE (2026-08-11)** … corpus_v3_pilot builds GREEN from two
    sources"*, against a stage with NO `reports/S21-*.json` and no SCOREBOARD row at all — was
    invisible to every guard in this file. `test_no_phase_reads_not_started_…` only checks the
    opposite direction, and `test_no_plan_document_calls_a_stage_green_…` never matched the line.

    THE CLAIM IS LOCATED BY THE TREE'S OWN CONVENTION: stage verdicts are written in bold, so a
    bold span carrying both a stage id and a done-word is a verdict, wherever the row is keyed.
    Prose outside bold is not policed — the cell may say "S21d next" and "S21e then" freely.

    A stage the board does not carry at all fails the same way a RED one does, deliberately: the
    project's authority table makes `SCOREBOARD.md` the authority for stage state, and `green` is
    computed precisely so it cannot be asserted by writing it down. An absent row is the absence of
    that computation, which is exactly what "no report was emitted" means.
    """
    board = _scoreboard()
    checked, wrong = 0, []
    for path in sorted(PLAN.glob("**/*.md")):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            # Only rows the stage-keyed guard cannot already see.
            if STATE_ROW.match(line):
                continue
            for span in BOLD_CLAIM.findall(line):
                if not DONE_WORD.search(span):
                    continue
                for sid in set(STAGE.findall(span)):
                    # `S21c` is a plan-level sub-step of gate `[S21]`; fall back to the base id
                    # before concluding the board is silent about it.
                    status = board.get(sid) or board.get(sid.rstrip("bc"))
                    checked += 1
                    if status == "green":
                        continue
                    wrong.append(
                        f"{path.relative_to(REPO)}:{n}: '{span.strip()}' asserts {sid} is done, "
                        f"and SCOREBOARD computes "
                        f"{status or 'NO ROW AT ALL — no report has been emitted for it'}")
    assert checked >= 3, (
        f"only {checked} bold stage verdicts found outside stage-keyed rows — the floor is 3. If "
        "the tree stopped writing verdicts in bold, this guard is blind and must be re-anchored.")
    assert not wrong, ("a phase-keyed row claims a stage is done that the scoreboard does not "
                       "carry:\n  " + "\n  ".join(wrong))
