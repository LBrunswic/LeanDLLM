"""WR-56: every measurement artifact's red rows must be named, not just the assemble pass's.

`test_data_assemble_measure.py`'s `test_a_failing_row_is_named_by_an_open_gap_in_that_stages_ledger`
made WR-46 structural — *"every failing row must be named by an OPEN entry in that stage's gap
ledger, or the suite goes red"* — and its second line fixes its reach at ONE file:
`$data_root/data/assemble_v1/measurements.json`. Six stages have since shipped measurement passes
writing the same `{key, measured, target, tol, source, verdict}` row shape (`s9-measure` …
`s15-measure`), and node1's `s9_v1` carries a failing row today. The rule held for it — but by the
working thread's own discipline, which is precisely what the guard was written to stop relying on.

So: one walk over `$data_root/data/*/measurements.json`, each artifact attributed to the gate
block(s) that judge it, and `unnamed_failing_rows` — the same function the per-artifact test calls,
IMPORTED rather than restated, so the two can never drift apart — applied to every one. The
per-artifact version stays, because it runs where the pass runs. (`tests/unit` is not a package;
the cross-module import resolves through rootdir insertion, as `test_report_freeze.py` already
does for `test_report_queries`.)

ATTRIBUTING AN ARTIFACT TO A STAGE is the only machinery this adds, and it has three rungs, tried
in order: `SUMMARY.json`'s `detail["stage"]` where the pass records it (`assemble_v1`, which two
gate blocks write into); the `s<N>_v1` directory convention every pass since S9 follows; and an
explicit map for the six directories that predate it. An artifact that resolves to no stage is a
failure only when it HAS a failing row — otherwise a new pass directory would turn the suite red
for existing, which buys less than it costs. With a red row in it, the failure is the right one and
says so: record `detail["stage"]`, or add the directory below.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from test_data_assemble_measure import unnamed_failing_rows

pytestmark = pytest.mark.measure

#: `s9_v1`, `s15_v1` — every measurement pass since S9 names its directory after its own stage
#: (`scmd/model/cli.py`'s `S9_DIR`/`S10_DIR`, `scmd/train/cli.py`, `scmd/report/cli.py`,
#: `scmd/eval/cli.py`). Nothing enforces the convention, which is why the map below still exists.
STAGE_DIR = re.compile(r"^s(\d+[b-h]?)_v\d+$")

#: The directories that predate the convention, each mapped to the gate block(s) whose thresholds
#: judge its rows. Read off the `Makefile`'s `report-S*` recipes, which are what merge an artifact
#: into a stage: `report-S6` takes f2 + shards, `report-S7` bm25 + nearmiss, `report-S7b` hyp,
#: `report-S8b` f2 + shards + assemble. Two entries are genuinely plural, and that is not a
#: weakness of the map — one artifact really is read by two reports.
LEGACY_STAGES: dict[str, tuple[str, ...]] = {
    "f2_v1": ("S6", "S8b"),
    "bm25_v1": ("S7",),
    "nearmiss_v1": ("S7",),
    "assemble_v1": ("S8", "S8b"),
    "hyp_v1": ("S7b",),
    "goldhyp_v1": ("S7b",),
}

#: Anti-vacuity floor. WR-56 names seven artifacts that must be covered (assemble plus the six
#: `s*-measure` passes); a host that has run the corpus passes at all has more. A glob that matches
#: nothing is how a structural test dies without going red.
MIN_ARTIFACTS = 5


def _stages_for(d: Path) -> tuple[str, ...]:
    """Which gate block(s) judge this artifact's rows. Empty when nothing here can tell."""
    summary = d / "SUMMARY.json"
    if summary.is_file():
        stage = (json.loads(summary.read_text(encoding="utf-8")).get("detail") or {}).get("stage")
        if stage:
            return (str(stage),)
    if (m := STAGE_DIR.match(d.name)):
        return (f"S{m.group(1)}",)
    return LEGACY_STAGES.get(d.name, ())


def test_every_measurement_artifact_names_its_failing_rows_in_a_gap_ledger(host_cfg):
    """WR-46's guard, pointed at every artifact instead of at the one it was opened about.

    A gate that fires on a host the author is not watching and is recorded nowhere is the failure
    the `xfail`+GAP-id rule exists to prevent, and the guard's whole value is that it fires on the
    day. Six of the seven artifacts it should cover sat outside it, and the seventh was the one that
    already had an audit finding attached — so this is the generalisation the next stage needs,
    written while all seven passes still emit the same row shape.
    """
    data = Path(host_cfg.data_root) / "data"
    artifacts = sorted(p for p in data.glob("*/measurements.json")) if data.is_dir() else []
    if not artifacts:
        pytest.fail(
            f"the `measure` tier is selected and {data}/*/measurements.json matched nothing. Run "
            "the measurement passes on this host — a missing artifact for a SELECTED tier is a "
            "session error, not a skip.")
    assert len(artifacts) >= MIN_ARTIFACTS, (
        f"only {len(artifacts)} measurement artifact(s) under {data}; WR-56 names seven that must "
        f"be covered. Either the passes have not run here or the walk stopped matching them.")

    unattributed, unnamed = [], []
    for p in artifacts:
        rows = json.loads(p.read_text(encoding="utf-8"))
        stages = _stages_for(p.parent)
        if not stages:
            if any(m.get("verdict") == "fail" for m in rows):
                unattributed.append(
                    f"{p} has a failing row and resolves to no stage — record the gate block in "
                    f"SUMMARY.json's detail['stage'], or add {p.parent.name!r} to LEGACY_STAGES")
            continue
        unnamed += unnamed_failing_rows(stages, rows)

    assert not unattributed + unnamed, "\n  ".join(unattributed + unnamed)
