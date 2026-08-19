"""GAP-RUNS-019: `--steps` caps how many steps run, not what the cosine is scheduled over.

`doc/training-retrospective.md` section 5 records that every LR and warmup comparison this project
owns ran under a truncated schedule, so none of them measures the peak LR of a *completed* one. The
sweep artifacts that prove it live at `$data_root/data/sweeps/`, outside the repo and outside this
tier's reach — so what is checkable here is the MECHANISM, which is entirely in-repo:

    total_steps = steps_per_epoch * epochs          scmd/train/run.py:415   (a config property)
    want = args.steps or (spec.total_steps - step)  scmd/train/run.py:1330  (only how many to RUN)

Nothing joins those two, so a 4,000-step arm of a 100-epoch config completes 1.5% of its cosine and
finishes at >= 99.98% of its peak LR. That is what the sweeps measured.

THIS MODULE ALSO CLOSES HALF OF WR-74. `reports/gaps/S17.json` was read by no test at all, so a gap
entry could name a fix, a blocker and a test without any of the three being real. The ledger checks
below are deliberately general: they apply to every entry, not only to this one.

`unit` tier — no torch, no GPU, no `$data_root`.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from scmd.train.run import RunSpec

REPO = Path(__file__).resolve().parent.parent.parent
LEDGER = REPO / "reports" / "gaps" / "S17.json"
DOC = REPO / "doc" / "training-retrospective.md"
GAP = "GAP-RUNS-019"

#: Anti-vacuity floor. The ledger had 19 entries when this module was written and gains entries as
#: S17 proceeds; a drop means someone deleted a gap rather than transitioning its `state`.
MIN_LEDGER_ENTRIES = 20


def _ledger() -> list[dict]:
    return json.loads(LEDGER.read_text(encoding="utf-8"))


def _entry(gap_id: str) -> dict:
    for e in _ledger():
        if e["id"] == gap_id:
            return e
    raise AssertionError(f"{gap_id} is not on {LEDGER.relative_to(REPO)}")


# ── the ledger itself is now read by something (WR-74) ───────────────────────────────────────────

def test_the_gap_ledger_is_well_formed():
    entries = _ledger()
    assert len(entries) >= MIN_LEDGER_ENTRIES, \
        f"S17's ledger has {len(entries)} entries against a floor of {MIN_LEDGER_ENTRIES}"
    ids = [e["id"] for e in entries]
    assert len(set(ids)) == len(ids), f"duplicate gap ids: {sorted(ids)}"
    for e in entries:
        for field in ("id", "severity", "state", "summary"):
            assert e.get(field), f"{e.get('id', '?')} is missing {field!r}"
        assert re.fullmatch(r"GAP-[A-Z0-9]+-\d{3}", e["id"]), f"malformed id {e['id']!r}"
        # `medium` was added on 2026-08-19: this test arrived on a branch whose ledger held only
        # two grades, and the corpus lineage it was rebased onto has used all three since
        # GAP-M2-020. Widened to the vocabulary the ledgers actually use rather than
        # renaming live entries to fit a test that had never seen them.
        assert e["severity"] in {"major", "medium", "minor"}, \
            f"{e['id']}: severity {e['severity']!r}"
        assert e["state"].startswith(("open-", "fix-", "closed-", "superseded-")), \
            f"{e['id']}: unrecognised state {e['state']!r}"


def test_every_test_a_gap_entry_names_actually_exists():
    """A gap naming a test that does not exist is a gap claiming coverage it does not have."""
    missing = []
    for e in _ledger():
        for rel in re.findall(r"tests/[A-Za-z0-9_/]+\.py", e.get("test", "") or ""):
            if not (REPO / rel).is_file():
                missing.append(f"{e['id']} -> {rel}")
    assert not missing, "gap entries name tests that do not exist:\n  " + "\n  ".join(missing)


# ── the mechanism GAP-RUNS-019 records ───────────────────────────────────────────────────────────

def test_the_gap_is_filed_and_not_yet_closed():
    """The mechanism landed (`fix-implemented-at-S17`); the three rankings measured under it did
    not, and re-running them is P10's work. `closed-` here would claim the sweeps are usable."""
    e = _entry(GAP)
    assert e["state"] == "fix-implemented-at-S17", (
        f"{GAP} reads {e['state']!r}. It may only close when the `lr` and `warmup` batches have "
        f"been re-run under a completed schedule — the mechanism fix does not repair the rankings."
    )
    assert "schedule_total_steps" in e["fix"], f"{GAP}'s fix no longer names the key that closes it"


@pytest.mark.parametrize("cfg", ["configs/micro.toml", "configs/pilot40m.toml", "configs/ar40m.toml"])
def test_total_steps_is_the_full_schedule_not_a_sweep_budget(cfg):
    """The mechanism, stated as an equality. `--steps 4000` does not appear here, and that is the
    whole finding: nothing in `RunSpec` can express "run 4,000 steps AND anneal over 4,000"."""
    spec = RunSpec.load(REPO / cfg)
    assert spec.total_steps == spec.steps_per_epoch * spec.epochs
    assert spec.total_steps == 263_800, (
        f"{cfg} schedules over {spec.total_steps} steps; the retrospective's section 5 argues from "
        f"263,800 and must be re-read if the corpus or the epoch count moves"
    )


def test_a_sweep_budget_leaves_the_cosine_essentially_untouched():
    """4,000 steps of a 263,800-step cosine: the arithmetic behind ">= 99.98% of peak".

    Recomputed from `LrSchedule` itself rather than from the store, so this stays true on any host
    and goes red if the schedule's shape ever changes.
    """
    from scmd.train.loop import LrSchedule

    spec = RunSpec.load(REPO / "configs/micro.toml")
    sched = LrSchedule(peak=spec.peak_lr, floor=spec.floor_lr,
                       warmup_steps=spec.warmup_steps, total_steps=spec.total_steps)
    assert sched.lr(4_000) / spec.peak_lr > 0.9998, (
        "a 4,000-step arm no longer ends near its peak — either the schedule changed or "
        "`schedule_total_steps` has landed, and GAP-RUNS-019's state should move"
    )
    assert sched.lr(spec.total_steps) == pytest.approx(spec.floor_lr), \
        "the cosine no longer reaches its floor"


def test_the_s16_smoke_target_has_the_same_defect():
    """The third affected comparison, and the one that reaches a committed report: `make s16-smoke`
    caps steps against a config that schedules over 100 epochs, so S16's 3e-4-vs-6e-4 arm annealed
    to ~90% of peak rather than to its floor."""
    make = (REPO / "Makefile").read_text(encoding="utf-8")
    block = make[make.index("s16-smoke:"):]
    assert "--steps $(or $(STEPS),60280)" in block, \
        "s16-smoke's step cap moved; re-read the retrospective's section 5 before trusting it"
    spec = RunSpec.load(REPO / "configs/pilot40m.toml")
    assert 60_280 < spec.total_steps, "s16-smoke now runs the whole schedule; the defect is gone"


# ── the document ─────────────────────────────────────────────────────────────────────────────────

def test_the_retrospective_points_rather_than_restates():
    """Its own rule, in its header: each section is one answer and a pointer. The check that keeps
    it honest is that the documents it defers to still exist."""
    body = DOC.read_text(encoding="utf-8")
    for rel in sorted(set(re.findall(r"`(doc/[a-z0-9-]+\.md)`", body))):
        if rel == "doc/training-retrospective.md":
            continue
        assert (REPO / rel).is_file(), f"the retrospective points at {rel}, which does not exist"
    assert GAP not in body or "GAP-RUNS-019" in body


def test_the_retrospective_creates_no_measurement():
    """It is analysis, not evidence — so it must not be reachable from a gate."""
    gates = (REPO / "config" / "gates.toml").read_text(encoding="utf-8")
    assert "training-retrospective" not in gates, \
        "config/gates.toml references the retrospective; it carries no [m] and must not gate"
