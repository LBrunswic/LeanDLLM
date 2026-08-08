"""M8's registers — the management view over `reports/`, the gap ledgers and `WORK_REVIEW.md`.

The half of this file that matters is the gap dedup. A stage's ledger is committed with its report
and never edited, so a gap that moves after a stage ships exists in two ledgers with two states —
ten of them do today. A register that unions the ledgers double-counts every one of them and prints
the superseded state next to the live one, which is worse than not having a register.

The rest cross-checks the parse against the authorities it claims to read, including one test that
compares what this module derives from the report JSONs against `SCOREBOARD.md`, which it
deliberately does not parse.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from scmd.pm.registers import (
    Lifecycle,
    Portfolio,
    classify,
    findings,
    issues,
    stages,
    state_stage,
    stop_clauses,
)

REPO = Path(__file__).resolve().parents[2]


def write_ledgers(tmp: Path, ledgers: dict[str, list[dict]]) -> Path:
    d = tmp / "gaps"
    d.mkdir(parents=True, exist_ok=True)
    for stage, entries in ledgers.items():
        (d / f"{stage}.json").write_text(json.dumps(entries), encoding="utf-8")
    return d


def gap(gid: str, state: str, **kw) -> dict:
    return {"id": gid, "severity": kw.pop("severity", "major"), "state": state,
            "summary": kw.pop("summary", f"{gid} summary."), **kw}


# ══ the dedup ════════════════════════════════════════════════════════════════════════════════════
def test_a_gap_in_two_ledgers_is_one_issue_and_the_later_stage_wins(tmp_path):
    """GAP-RUNS-004's exact shape: `open-blocks-S17` in S16's frozen ledger, `fix-landed-at-S17` in
    S17's. A union reports two issues, one of them stale."""
    d = write_ledgers(tmp_path, {
        "S16": [gap("GAP-RUNS-004", "open-blocks-S17")],
        "S17": [gap("GAP-RUNS-004", "fix-landed-at-S17")],
    })
    rows = issues(d)
    assert len(rows) == 1
    assert rows[0].state == "fix-landed-at-S17"
    assert rows[0].ledger == "S17"
    assert rows[0].history == (("S16", "open-blocks-S17"),)
    assert rows[0].moved is True
    assert not rows[0].is_live


def test_the_winning_state_is_chosen_by_the_stage_the_state_names_not_the_ledger(tmp_path):
    """GAP-M4-001 reads `closed-at-S15` from BOTH the S5 and S8 ledgers: the state is a fact about
    S15, and ordering by the filename would rank a later ledger's older state on top."""
    d = write_ledgers(tmp_path, {
        "S5": [gap("GAP-X", "closed-at-S15")],
        "S8": [gap("GAP-X", "open-measured-at-S8")],
    })
    rows = issues(d)
    assert len(rows) == 1
    assert rows[0].state == "closed-at-S15", "S15 > S8, even though the S8 ledger sorts later"
    assert rows[0].stage == "S15"


def test_a_state_naming_no_stage_falls_back_to_its_ledger(tmp_path):
    d = write_ledgers(tmp_path, {
        "S4": [gap("GAP-Y", "open-not-yet-under-test")],
        "S6": [gap("GAP-Y", "closed-at-S6")],
    })
    rows = issues(d)
    assert rows[0].state == "closed-at-S6"
    assert state_stage("open-not-yet-under-test", "S4") == "S4"
    assert state_stage("closed-at-S6", "S4") == "S6"


def test_a_state_naming_an_earlier_stage_than_its_ledger_keeps_the_ledger(tmp_path):
    """`closed-by-withdrawal` recorded in S9 must not sort as if it happened at S0."""
    assert state_stage("closed-at-S3", "S9") == "S9"
    assert state_stage("closed-by-withdrawal", "S9") == "S9"


def test_an_unmoved_gap_reports_no_history(tmp_path):
    d = write_ledgers(tmp_path, {"S7": [gap("GAP-Z", "open-measured-at-S7")]})
    rows = issues(d)
    assert rows[0].history == () and rows[0].moved is False


# ══ the lifecycles ═══════════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("state,expected", [
    ("open-measured-at-S16", Lifecycle.OPEN),
    ("open-not-yet-under-test", Lifecycle.OPEN),
    ("closed-at-S15", Lifecycle.CLOSED),
    ("closed-by-withdrawal", Lifecycle.CLOSED),
    ("superseded-at-S7b", Lifecycle.SUPERSEDED),
    ("fix-landed-at-S8b", Lifecycle.LANDED),
    ("fix-implemented-at-S7b", Lifecycle.IMPLEMENTED),
    ("fix-implemented-at-S17-preflight-refused", Lifecycle.IMPLEMENTED),
    ("fix-written-inert-at-S17", Lifecycle.INERT),
    ("something-nobody-has-used-yet", Lifecycle.UNCLASSIFIED),
])
def test_every_state_string_in_use_classifies(state, expected):
    """`fix-landed`, `fix-implemented` and `fix-written-inert` share a prefix, so the order the
    classifier tests them in is load-bearing rather than cosmetic."""
    assert classify(state) is expected


def test_an_implemented_or_inert_fix_still_counts_as_live_work():
    """GAP-M4-001's own ledger says "Open, not closed" of a `fix-implemented` state, and
    GAP-M1-006 is `fix-written-inert` because the repair is switched OFF so both R4 arms are scored
    under one verifier. Neither is finished, and a register that called them done would be telling
    the maintainer they have less work than they do."""
    assert Lifecycle.IMPLEMENTED.is_live and Lifecycle.INERT.is_live
    assert Lifecycle.UNCLASSIFIED.is_live, "an unrecognised state is live until someone reads it"
    assert not Lifecycle.CLOSED.is_live and not Lifecycle.LANDED.is_live


def test_an_unrecognised_state_is_surfaced_rather_than_bucketed(tmp_path):
    d = write_ledgers(tmp_path, {"S9": [gap("GAP-W", "half-done-ish")]})
    row = issues(d)[0]
    assert row.lifecycle is Lifecycle.UNCLASSIFIED
    assert row.state == "half-done-ish", "the raw state is always kept"


# ══ against the real repo ════════════════════════════════════════════════════════════════════════
def test_the_report_jsons_agree_with_the_scoreboard_this_module_refuses_to_parse():
    """`registers.stages()` reads the JSONs; `SCOREBOARD.md` is generated from the same files. This
    is the only test that reads the rendering, and it exists to prove the two cannot drift — which
    is also why the module does not parse the scoreboard for its data."""
    board = (REPO / "reports" / "SCOREBOARD.md").read_text(encoding="utf-8")
    rendered = {m.group(1): m.group(2).strip() for m in
                re.finditer(r"^\|\s*(S\d+[a-z]?)\s*\|[^|]*\|\s*(\w+)\s*\|", board, re.M)}
    derived = {s.stage: s.status for s in stages()}
    assert rendered, "the scoreboard table did not parse; this test's regex is stale"
    assert derived == rendered


def test_the_findings_table_parses_completely():
    """A regex over a 490 KB document silently matching 60 of 78 rows would understate the open
    findings, which is the direction that matters."""
    rows = findings()
    ids = [f.id for f in rows]
    assert len(rows) >= 78
    assert ids == sorted(ids, key=lambda i: int(i.split("-")[1])), "table order is finding order"
    assert len(set(ids)) == len(ids), "no finding is parsed twice"
    assert all(f.status in ("OPEN", "CLOSED", "WONTFIX", "IN FLIGHT") for f in rows), \
        f"unexpected status(es): {sorted({f.status for f in rows})}"


def test_every_red_stage_names_at_least_one_failing_row_or_a_status_reason():
    """A stage that is RED for no stated reason is a report nobody can act on."""
    for s in Portfolio.load().red_stages:
        assert s.failing or s.status_reasons, f"{s.stage} is RED and says why nowhere"


def test_a_gated_stage_with_no_report_is_surfaced_as_work_ahead():
    """S17 gates six `gate.*` rows and has no report. `unmeasured` cannot see it — it compares
    against reports that exist — so reading a zero there as "nothing missing" is the exact
    inversion this register exists to prevent."""
    p = Portfolio.load()
    ahead = {c.stage for c in p.unreported}
    assert "S17" in ahead, "S17 has a do_not_proceed_if and no committed report"
    s17 = next(c for c in p.unreported if c.stage == "S17")
    assert len(s17.required_measurements) == 6
    assert all(k.startswith("gate.") for k in s17.required_measurements)


def test_the_stop_clauses_load_and_every_one_has_text():
    clauses = stop_clauses()
    assert len(clauses) >= 20
    assert all(c.text for c in clauses)
    assert [c.stage for c in clauses][:3] == ["S0", "S0b", "S1"], "stage order, not file order"


def test_the_portfolio_reads_one_tree(tmp_path):
    """Every register from the same root, so two panels of one page cannot describe two checkouts."""
    p = Portfolio.load(REPO)
    assert p.stages and p.issues and p.findings and p.stop_clauses
    assert len(p.live_issues) < len(p.issues), "some issues are resolved"
    assert len(p.open_findings) < len(p.findings)


# ══ the hourly snapshot ══════════════════════════════════════════════════════════════════════════
def test_a_snapshot_records_the_hour_the_store_was_missing_rather_than_writing_nothing(tmp_path):
    """The row for the hour the disk was unmounted is exactly the row a later reader wants. A
    snapshot that raised instead would leave a silent hole where the incident was."""
    from scmd.pm import snapshot

    rec = snapshot.build(root=REPO, db_path=tmp_path / "absent.sqlite3")
    assert rec["store_error"], "a missing store must be recorded, not swallowed"
    assert rec["runs"] == []
    assert rec["portfolio"]["stages"] >= 20, "the management half is independent of the store"


def test_the_history_survives_a_torn_last_line(tmp_path):
    """What a kill -9 mid-fsync leaves. The hours before it are still evidence."""
    from scmd.pm import snapshot

    p = tmp_path / "history.jsonl"
    snapshot.append(p, {"schema": 1, "at": "a"})
    snapshot.append(p, {"schema": 1, "at": "b"})
    with open(p, "a", encoding="utf-8") as fh:
        fh.write('{"schema": 1, "at": "c')
    hist = snapshot.read_history(p)
    assert [h["at"] for h in hist] == ["a", "b"]


def test_a_snapshot_carries_no_threshold_and_no_loss_curve(tmp_path):
    """The store is the authority for curves and `gates.toml` for thresholds. A snapshot that
    copied either would be a second place for them to be wrong."""
    from scmd.pm import snapshot

    rec = snapshot.build(root=REPO, db_path=tmp_path / "absent.sqlite3")
    flat = json.dumps(rec)
    assert "threshold" not in flat and "target_steps" not in flat
    assert set(rec) == {"schema", "at", "host", "git_head", "git_branch", "git_dirty",
                        "store_error", "runs", "comparisons", "portfolio"}


def test_every_count_is_stamped_with_the_checkout_it_came_from():
    """The registers read committed files, so two hosts at different commits give different answers
    to "how many issues are live" — node1 read 48 against the laptop's 56 on the day this was
    written, six commits behind. Both were right about their own tree; a count printed without its
    commit invites the comparison that is not valid."""
    from scmd.pm.cli import render_status

    p = Portfolio.load(REPO)
    assert p.head, "a git checkout must report its HEAD"
    assert p.provenance.startswith(str(REPO))
    for md in (False, True):
        assert p.provenance in render_status(p, markdown=md)


def test_the_portfolio_loads_without_git(tmp_path):
    """A tarball with no `.git` still has reports/ and ledgers; the registers must read it and say
    the commit is unknown rather than raising."""
    (tmp_path / "reports" / "gaps").mkdir(parents=True)
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "gates.toml").write_text("", encoding="utf-8")
    p = Portfolio.load(tmp_path)
    assert p.head == ""
    assert "unknown commit" in p.provenance
