"""Gap prose must agree with the measurements committed beside it. This is WR-40's lesson.

`tools/scoreboard.py verify` catches drift between a report's `.json` and its `.md`, and between
the file and its own `evidence_id` — but prose carried INSIDE the `.json` (a gap's `summary` and
`fix` strings) is authoritative by fiat and was never checked against the measurement rows sitting
beside it in the same file. GAP-M2-002 shipped quoting the pre-fix BM25 sweep (11,028 at k1=2 …
10,001 at 20, recall@10 0.1965) twenty lines below a committed grid reading 9,397 … 8,698 and a
measurement row reading recall@10 0.2356 — a 15% self-contradiction at `verify` EXIT=0.

The general form — any number in gap prose checked against any measurement key — is not
implementable without false positives: gap prose legitimately restates numbers no key carries
(operator yields, premise counts, per-suffix rates). What IS checkable non-brittle is the two
idioms that actually failed, so those are pinned:

  * a `<value> at k1=<k>` series must agree with `bm25.grid` at `<k>/1.0` in the same report;
  * a `falls to <r> at the selected k1=<k>` recall claim must agree with the `recall@10` figure
    in `bm25.mean_rank_true_deps`'s own source string.

Both scan the committed reports AND the hand-maintained ledgers (`reports/gaps/<stage>.json`),
because the ledger is where the prose lives first and the report is where it is read.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
REPORTS = REPO / "reports"

#: `9,397 at k1=2, 8,901 at 6, 8,783 at 10, 8,698 at 20` — the first pair names `k1=`, the
#: continuations elide it. Requiring `k1=` on the first pair is what keeps this from firing on
#: ordinary prose like "45300 of 87373 attempted".
SERIES = re.compile(
    r"\d[\d,]*(?:\.\d+)? at k1=\d+(?:\.\d+)?(?:, \d[\d,]*(?:\.\d+)? at \d+(?:\.\d+)?)*")
PAIR = re.compile(r"(\d[\d,]*(?:\.\d+)?) at (?:k1=)?(\d+(?:\.\d+)?)")
RECALL_CLAIM = re.compile(r"falls to (0\.\d+) at the selected k1=(\d+(?:\.\d+)?)")
RECALL_ROW = re.compile(r"recall@10 ([0-9]*\.?[0-9]+)")


def _stage_gaps() -> list[tuple[str, dict, list[dict]]]:
    """(name-for-diagnostics, report, gap list) — the report's embedded gaps, then its ledger.

    LEDGERS ARE ENUMERATED IN THEIR OWN RIGHT, not derived from the reports. The first version
    globbed `reports/S*.json` and built the ledger path from each hit, so a ledger belonging to a
    stage with NO committed report was never opened — which is exactly the state a stage is in
    while it is being built, i.e. exactly when its gaps are being written. `reports/gaps/S21.json`
    sat unread for that reason (WR-74's shape on a new stage). A stage with a report is still
    checked against that report; a stage without one is checked for everything that does not need
    it, which is most of this file.
    """
    out = []
    seen: set[str] = set()
    for jp in sorted(REPORTS.glob("S*.json")):
        rep = json.loads(jp.read_text(encoding="utf-8"))
        out.append((jp.name, rep, rep.get("gaps", [])))
        stage = jp.name.split("-")[0]
        ledger = REPORTS / "gaps" / f"{stage}.json"
        if ledger.exists():
            seen.add(ledger.name)
            out.append((f"gaps/{ledger.name}", rep, json.loads(ledger.read_text(encoding="utf-8"))))
    for lp in sorted((REPORTS / "gaps").glob("S*.json")):
        if lp.name not in seen:
            # No report to check the prose against, so the report side is an empty dict: every
            # check keyed to a measurement short-circuits, every check on the gap's own shape runs.
            out.append((f"gaps/{lp.name}", {}, json.loads(lp.read_text(encoding="utf-8"))))
    return out


def _measurement(rep: dict, key: str) -> dict | None:
    return next((m for m in rep.get("measurements", []) if m.get("key") == key), None)


def _prose(gap: dict) -> str:
    return f"{gap.get('summary', '')} {gap.get('fix', '')} {gap.get('superseded_by', '')}"


def test_a_gap_series_quoting_the_grid_agrees_with_the_grid_it_sits_beside():
    """Every `<value> at k1=<k>` pair in gap prose must match `bm25.grid` at `<k>/1.0`, +/- 1.

    +/- 1 because the prose rounds to whole ranks (`8,698` for 8698.15); anything further off is
    not a rounding but a different measurement — WR-40's was off by 1,303 to 1,631.
    """
    checked = 0
    for name, rep, gaps in _stage_gaps():
        grid_row = _measurement(rep, "bm25.grid")
        if grid_row is None:
            continue
        grid = grid_row["measured"]
        grid = json.loads(grid) if isinstance(grid, str) else grid
        for g in gaps:
            for series in SERIES.finditer(_prose(g)):
                for val_s, k_s in PAIR.findall(series.group(0)):
                    key = f"{float(k_s)}/1.0"
                    assert key in grid, (name, g.get("id"), key, sorted(grid)[:4])
                    got, want = float(val_s.replace(",", "")), float(grid[key])
                    assert abs(got - want) <= 1.0, (
                        f"{name} {g.get('id')}: prose says {val_s} at k1={k_s}, the grid beside "
                        f"it says {want} — the series is stale (WR-40)")
                    checked += 1
    # The S7 ledger's GAP-M2-002 series is the corpus this test exists for. If the series is ever
    # deliberately dropped from the prose, drop this floor with it — in the same commit.
    assert checked >= 8, f"expected the GAP-M2-002 series in ledger and report, checked {checked}"


def test_the_committed_report_carries_the_gap_ledger_it_was_emitted_from():
    """`reports/gaps/<stage>.json` is the hand-maintained source; the report embeds a copy at emit
    time. WR-39 is what drift looks like: GAP-M2-004/005 were superseded in the ledger without the
    reports moving, so the committed `.md` kept rendering live `blocks: ['S8']` work for a
    withdrawn tier, against a committed-green S8. An edited ledger must be propagated — by
    re-emission where the stage's tiers can run, or by the render-only path (gaps array replaced,
    status asserted unchanged, evidence_id recomputed, .md re-rendered) where they cannot — in the
    same commit that edits it. This makes the drift a red test instead of an audit finding.

    ONE stage is exempt, only while it is being emitted: `scoreboard.py emit` names it in
    SCMD_EMIT_STAGE for its own pytest run. The propagation order is ledger-first, so mid-emission
    the committed report necessarily still embeds the OLD gaps, and firing here would turn RED
    exactly the suite run that produces the synced report — the tripwire eating its own fix. The
    property is not weakened: `cmd_emit` refuses, before running the suite or writing anything, an
    emission whose --gaps differs from the committed ledger, so the exempted stage's sync is
    enforced at a stronger point than this test can reach, and every other stage stays checked
    even mid-emission.
    """
    emitting = os.environ.get("SCMD_EMIT_STAGE", "")
    checked = 0
    for jp in sorted(REPORTS.glob("S*.json")):
        stage = jp.name.split("-")[0]
        ledger = REPORTS / "gaps" / f"{stage}.json"
        if not ledger.exists():
            continue  # S0…S3 predate per-stage ledgers; their gaps were passed inline at emit time
        if stage == emitting:
            continue  # being re-emitted from its ledger by the emit that launched this very suite
        rep = json.loads(jp.read_text(encoding="utf-8"))
        led = json.loads(ledger.read_text(encoding="utf-8"))
        assert rep.get("gaps", []) == led, (
            f"{jp.name} embeds a different gap list than gaps/{ledger.name} — the ledger moved "
            "without being propagated into the committed report (WR-39). Operational order: edit "
            f"reports/gaps/{stage}.json FIRST, then re-emit the stage where its tiers can run "
            f"(e.g. `make report STAGE={stage} ... GAPS=reports/gaps/{stage}.json`) or run the "
            "render-only sync where they cannot, in the same commit as the ledger edit. During "
            "its own emission the stage is exempt here (SCMD_EMIT_STAGE) and `cmd_emit` refuses "
            "a --gaps/ledger mismatch before writing, so this failure means the ledger moved "
            "OUTSIDE an emission of this stage.")
        checked += 1
    assert checked >= 5, f"expected at least the S4…S8 ledgers, checked {checked}"


def test_a_gap_recall_claim_at_the_selected_k1_agrees_with_the_measurement_row():
    """`falls to <r> at the selected k1=<k>` must equal the row's own `recall@10 <r>`."""
    checked = 0
    for name, rep, gaps in _stage_gaps():
        row = _measurement(rep, "bm25.mean_rank_true_deps")
        if row is None:
            continue
        stated = RECALL_ROW.search(str(row.get("source", "")))
        if not stated:
            continue
        for g in gaps:
            for claim in RECALL_CLAIM.finditer(_prose(g)):
                assert float(claim.group(1)) == float(stated.group(1)), (
                    f"{name} {g.get('id')}: prose says recall@10 falls to {claim.group(1)} at the "
                    f"selected k1, the measurement row says {stated.group(1)} (WR-40)")
                checked += 1
    assert checked >= 2, f"expected the GAP-M2-002 recall claim in ledger and report, checked {checked}"
