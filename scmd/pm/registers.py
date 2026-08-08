"""The management registers, read out of the files that already are them.

Nothing here is a new source of truth. `plan/plan.md`'s authority table binds this module harder
than it binds a document, because a document that restates a stale number is prose someone may
notice and a *register* that does it is a dashboard nobody will question. So every row carries the
file it came from, and the four authorities are read directly:

    quality + tolerances   reports/<stage>-*.json      `measurements[]`, with verdict
    issues                 reports/gaps/*.json         the gap ledgers
    audit findings         WORK_REVIEW.md              the findings table
    stop clauses           config/gates.toml           `do_not_proceed_if`

`reports/SCOREBOARD.md` is deliberately NOT parsed. It is generated from the same JSONs this reads,
so parsing the rendering instead of the record would add a way for the two to disagree.

THE ONE THING THIS MODULE HAS TO GET RIGHT: A GAP LEDGER IS FROZEN, SO A GAP HAS SEVERAL STATES
────────────────────────────────────────────────────────────────────────────────────────────────
A stage's report and its ledger are committed together and never edited afterwards — that is what
makes them evidence. The consequence is that a gap which moves after a stage ships appears in two
ledgers with two different states, and **ten of them do today**. `GAP-RUNS-004` reads
`open-blocks-S17` in `S16.json` and `fix-landed-at-S17` in `S17.json`; `GAP-F2-001` reads
`open-not-yet-under-test` in `S4.json` and `closed-at-S6` in `S6.json`.

A naive union therefore counts an issue twice and reports the *older* state alongside the newer
one — which is how a register ends up claiming 34 open issues when many are long since resolved.
`latest_state` resolves it the same way the project resolves every other disagreement: the later
stage wins. The earlier rows are kept on the row as `history`, because "this was open at S16 and
landed at S17" is exactly the sentence a weekly review wants.

Ordering uses the stage named INSIDE the state string (`closed-at-S15` is a fact about S15, not
about the S5 ledger that recorded it), falling back to the ledger's own stage when the state names
none.

STATE STRINGS ARE FREE TEXT, AND ARE NOT COLLAPSED TO A BOOLEAN
───────────────────────────────────────────────────────────────
There are seven distinct lifecycles in use — `open-*`, `closed-*`, `superseded-*`, `fix-landed-*`,
`fix-implemented-*`, `fix-written-inert-*`, `closed-by-withdrawal` — and they mean different
things. `GAP-M4-001` is `fix-implemented-at-S7b` and its own ledger prose says *"Open, not
closed"*; `GAP-M1-006` is `fix-written-inert-at-S17` because the repair exists and is switched OFF
so both R4 arms are scored under one verifier. Flattening those into open/closed would erase the
distinction the ledger was careful to record, so `Lifecycle` keeps them and anything unrecognised
becomes `UNCLASSIFIED` rather than being guessed into the nearest bucket.
"""

from __future__ import annotations

import json
import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any, Final

from scmd.report.queries import stage_sort_key

REPO_ROOT: Final[Path] = Path(__file__).resolve().parents[2]

#: `closed-at-S15` -> S15; `fix-implemented-at-S17-preflight-refused` -> S17; `open-escalated-to-S17`
#: -> S17. The trailing free text after the stage is deliberate in the ledgers and is not matched.
_STATE_STAGE: Final[re.Pattern[str]] = re.compile(r"-(?:at|to)-(S\d+[a-z]?)\b")

#: `| [WR-01](#wr-01) | BLOCKER | S3 | one line | **CLOSED** (`f7b676f`) |`
_FINDING_ROW: Final[re.Pattern[str]] = re.compile(
    r"^\|\s*\[(WR-\d+)\]\([^)]*\)\s*\|([^|]*)\|([^|]*)\|([^|]*)\|(.*)\|\s*$", re.M)

#: The leading `**WORD**` of a finding's status cell. Anything else is reported verbatim.
_FINDING_STATUS: Final[re.Pattern[str]] = re.compile(r"\*\*([A-Z][A-Z ]*)\b")


class Lifecycle(StrEnum):
    """What a gap's state string says has happened. See the module docstring on why this is not a
    boolean."""

    OPEN = "open"                     # still live
    CLOSED = "closed"                 # repaired and signed off
    SUPERSEDED = "superseded"         # neither repaired nor dropped — kept as the evidence
    LANDED = "fix-landed"             # the repair is in the shipped path
    IMPLEMENTED = "fix-implemented"   # the repair exists; the ledger has NOT signed it off
    INERT = "fix-written-inert"       # written and deliberately switched off
    UNCLASSIFIED = "unclassified"

    @property
    def is_live(self) -> bool:
        """What a management view must still count. `IMPLEMENTED` and `INERT` are live on purpose:
        a fix nobody signed off, and a fix that is switched off, are both outstanding work."""
        return self in (Lifecycle.OPEN, Lifecycle.IMPLEMENTED, Lifecycle.INERT,
                        Lifecycle.UNCLASSIFIED)


def classify(state: str) -> Lifecycle:
    s = (state or "").strip().lower()
    # Order matters: `fix-landed` and `fix-implemented` both start with `fix`, and
    # `closed-by-withdrawal` must not be read as anything but closed.
    for prefix, life in (("open", Lifecycle.OPEN),
                         ("closed", Lifecycle.CLOSED),
                         ("superseded", Lifecycle.SUPERSEDED),
                         ("fix-written-inert", Lifecycle.INERT),
                         ("fix-implemented", Lifecycle.IMPLEMENTED),
                         ("fix-landed", Lifecycle.LANDED)):
        if s.startswith(prefix):
            return life
    return Lifecycle.UNCLASSIFIED


def _head_of(root: Path) -> tuple[str, bool]:
    """`(short sha, dirty)`. Best effort: a tarball with no `.git` reports `("", False)` rather
    than raising, because the registers themselves read fine without git."""
    import subprocess
    try:
        sha = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=15, check=False)
        st = subprocess.run(["git", "-C", str(root), "status", "--porcelain"],
                            capture_output=True, text=True, timeout=15, check=False)
    except (OSError, subprocess.SubprocessError):
        return "", False
    return (sha.stdout.strip() if sha.returncode == 0 else "",
            bool(st.stdout.strip()) if st.returncode == 0 else False)


def state_stage(state: str, ledger_stage: str) -> str:
    """The stage a state is a fact ABOUT, which is not always the ledger that recorded it."""
    m = _STATE_STAGE.search(state or "")
    if not m:
        return ledger_stage
    named, ledger = m.group(1), ledger_stage
    return named if stage_sort_key(named) >= stage_sort_key(ledger) else ledger


# ══ quality register ═════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class Measurement:
    """One pre-registered row and what it actually measured. PRINCE2's quality register, except
    that the tolerance is in the file rather than in someone's head."""

    stage: str
    key: str
    measured: Any
    target: Any
    tol: str
    verdict: str
    source: str

    @property
    def failed(self) -> bool:
        return self.verdict.lower() == "fail"


@dataclass(frozen=True)
class Stage:
    stage: str
    module: str
    title: str
    status: str
    evidence_id: str
    generated_at: str
    git_head: str
    git_dirty: bool
    measurements: tuple[Measurement, ...]
    status_reasons: tuple[str, ...]
    path: str

    @property
    def failing(self) -> tuple[Measurement, ...]:
        return tuple(m for m in self.measurements if m.failed)


def stages(reports_dir: Path | str | None = None) -> tuple[Stage, ...]:
    """Every committed stage report, in stage order. The JSONs, never `SCOREBOARD.md`."""
    d = Path(reports_dir) if reports_dir else REPO_ROOT / "reports"
    out: list[Stage] = []
    for p in sorted(d.glob("S*-*.json")):
        raw = json.loads(p.read_text(encoding="utf-8"))
        prov = raw.get("provenance", {}) or {}
        stage = str(raw.get("stage", ""))
        out.append(Stage(
            stage=stage, module=str(raw.get("module", "")), title=str(raw.get("title", "")),
            status=str(raw.get("status", "")), evidence_id=str(raw.get("evidence_id", "")),
            generated_at=str(prov.get("generated_at", "")),
            git_head=str(prov.get("git_head", "")), git_dirty=bool(prov.get("git_dirty", False)),
            measurements=tuple(
                Measurement(stage=stage, key=str(m.get("key", "")), measured=m.get("measured"),
                            target=m.get("target"), tol=str(m.get("tol", "")),
                            verdict=str(m.get("verdict", "")), source=str(m.get("source", "")))
                for m in raw.get("measurements", []) or ()),
            status_reasons=tuple(str(r) for r in raw.get("status_reasons", []) or ()),
            path=str(p.relative_to(REPO_ROOT)) if p.is_relative_to(REPO_ROOT) else str(p),
        ))
    return tuple(sorted(out, key=lambda s: stage_sort_key(s.stage)))


# ══ issue register ═══════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class Issue:
    """One gap, resolved across every ledger that carries it."""

    id: str
    severity: str
    state: str
    lifecycle: Lifecycle
    stage: str                                   # the stage the current state is a fact about
    ledger: str                                  # which ledger the current state was read from
    summary: str
    fix: str = ""
    test: str = ""
    blocks: str = ""
    history: tuple[tuple[str, str], ...] = ()    # (ledger, state), older first

    @property
    def is_live(self) -> bool:
        return self.lifecycle.is_live

    @property
    def is_major(self) -> bool:
        return self.severity.lower() in ("major", "critical", "blocker")

    @property
    def moved(self) -> bool:
        """True when an older ledger disagrees with the current state — the sentence a weekly
        review wants, and the reason `history` is kept rather than discarded."""
        return any(s != self.state for _, s in self.history)


def issues(gaps_dir: Path | str | None = None) -> tuple[Issue, ...]:
    """Every gap, deduplicated across ledgers with the later stage winning.

    See the module docstring: ten ids currently appear in more than one ledger, and a union would
    both double-count them and report a superseded state beside the live one.
    """
    d = Path(gaps_dir) if gaps_dir else REPO_ROOT / "reports" / "gaps"
    seen: dict[str, list[tuple[str, Mapping[str, Any]]]] = {}
    for p in sorted(d.glob("S*.json")):
        ledger = p.stem
        for e in json.loads(p.read_text(encoding="utf-8")):
            seen.setdefault(str(e.get("id", "")), []).append((ledger, e))

    out: list[Issue] = []
    for gid, entries in seen.items():
        ranked = sorted(
            entries,
            key=lambda ce: (stage_sort_key(state_stage(str(ce[1].get("state", "")), ce[0])),
                            stage_sort_key(ce[0])))
        ledger, cur = ranked[-1]
        state = str(cur.get("state", ""))
        out.append(Issue(
            id=gid, severity=str(cur.get("severity", "")), state=state,
            lifecycle=classify(state), stage=state_stage(state, ledger), ledger=ledger,
            summary=str(cur.get("summary", "")), fix=str(cur.get("fix", "")),
            test=str(cur.get("test", "")), blocks=str(cur.get("blocks", "")),
            history=tuple((lg, str(e.get("state", ""))) for lg, e in ranked[:-1]),
        ))
    return tuple(sorted(out, key=lambda i: (stage_sort_key(i.stage), i.id)))


# ══ audit findings ═══════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class Finding:
    id: str
    severity: str
    stage: str
    one_line: str
    status: str
    raw_status: str

    @property
    def is_open(self) -> bool:
        return self.status == "OPEN"

    @property
    def is_blocker(self) -> bool:
        return self.severity.upper() == "BLOCKER"


def findings(path: Path | str | None = None) -> tuple[Finding, ...]:
    """`WORK_REVIEW.md`'s findings table.

    Parsed from the table rather than from the per-finding bodies below it, because the table is
    what the audit maintains as the index — and the fifth edition shipped with bodies that
    contradicted it, which is why a re-audit precedes any stage claim.
    """
    p = Path(path) if path else REPO_ROOT / "WORK_REVIEW.md"
    if not p.exists():
        return ()
    out: list[Finding] = []
    for fid, sev, stage, one, status in _FINDING_ROW.findall(p.read_text(encoding="utf-8")):
        raw = status.strip()
        m = _FINDING_STATUS.search(raw)
        out.append(Finding(id=fid, severity=sev.strip(), stage=stage.strip(),
                           one_line=one.strip(), status=(m.group(1).strip() if m else raw[:40]),
                           raw_status=raw))
    return tuple(out)


# ══ stop clauses ═════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class StopClause:
    """A `do_not_proceed_if`. PRINCE2's exception trigger, pre-registered.

    `fired` is deliberately absent. Whether a clause has fired is a judgement made against
    measurements and recorded in `WORK_REVIEW.md`; a register that computed it from a keyword match
    would be inventing an exception report. What this gives is the clause, its stage, and the
    measurements that stage declares — so the reader can see both without being told a verdict.
    """

    stage: str
    title: str
    text: str
    required_measurements: tuple[str, ...]
    required_tiers: tuple[str, ...]


def stop_clauses(gates_path: Path | str | None = None) -> tuple[StopClause, ...]:
    p = Path(gates_path) if gates_path else REPO_ROOT / "config" / "gates.toml"
    raw = tomllib.loads(p.read_text(encoding="utf-8"))
    out = [
        StopClause(stage=k, title=str(v.get("title", "")),
                   text=str(v.get("do_not_proceed_if", "")).strip(),
                   required_measurements=tuple(v.get("required_measurements", []) or ()),
                   required_tiers=tuple(v.get("required_tiers", []) or ()))
        for k, v in raw.items()
        if isinstance(v, dict) and v.get("do_not_proceed_if")
    ]
    return tuple(sorted(out, key=lambda c: stage_sort_key(c.stage)))


# ══ the roll-up ══════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class Portfolio:
    """Everything above, assembled once so a caller cannot read two of them from different trees.

    EVERY COUNT HERE IS A PROPERTY OF THE CHECKOUT, AND `head` IS ON THE OBJECT BECAUSE OF IT.
    The registers read committed files, so two hosts at different commits give different answers to
    "how many issues are live" — node1 read 48 issues and 69 findings against the laptop's 56 and 78
    on the day this was written, purely because its working tree was six commits behind. Both were
    correct about the tree they were looking at, and a number printed without its commit invites
    exactly the comparison that is not valid. Every rendering of a Portfolio prints `head`.
    """

    stages: tuple[Stage, ...] = ()
    issues: tuple[Issue, ...] = ()
    findings: tuple[Finding, ...] = ()
    stop_clauses: tuple[StopClause, ...] = ()
    root: str = ""
    head: str = ""
    dirty: bool = False

    @classmethod
    def load(cls, root: Path | str | None = None) -> Portfolio:
        r = Path(root) if root else REPO_ROOT
        head, dirty = _head_of(r)
        return cls(stages=stages(r / "reports"), issues=issues(r / "reports" / "gaps"),
                   findings=findings(r / "WORK_REVIEW.md"),
                   stop_clauses=stop_clauses(r / "config" / "gates.toml"),
                   root=str(r), head=head, dirty=dirty)

    @property
    def provenance(self) -> str:
        """The one line every rendering must carry. See the class docstring."""
        return (f"{self.root} @ {self.head or 'unknown commit'}"
                + (" (dirty tree)" if self.dirty else ""))

    # ── the four numbers a management view opens with ────────────────────────────────────────────
    @property
    def red_stages(self) -> tuple[Stage, ...]:
        return tuple(s for s in self.stages if s.status.upper() == "RED")

    @property
    def failing_measurements(self) -> tuple[Measurement, ...]:
        return tuple(m for s in self.stages for m in s.failing)

    @property
    def live_issues(self) -> tuple[Issue, ...]:
        return tuple(i for i in self.issues if i.is_live)

    @property
    def open_findings(self) -> tuple[Finding, ...]:
        return tuple(f for f in self.findings if f.is_open)

    @property
    def unmeasured(self) -> tuple[tuple[str, str], ...]:
        """`(stage, key)` for every `required_measurement` with no row in that stage's report.

        This is the check `[S15]`'s docstring describes in prose — a stage whose required row is
        absent is INCOMPLETE, not green — surfaced across the whole project at once rather than one
        report at a time.

        It can only speak about stages that HAVE a report, which is a real blind spot and is why
        `unreported` exists beside it: a stage with six required rows and no report at all scores
        zero here, and reading that as "nothing missing" is the exact inversion this register is
        supposed to prevent.
        """
        have = {(s.stage, m.key) for s in self.stages for m in s.measurements}
        known = {s.stage for s in self.stages}
        return tuple(sorted(
            (c.stage, k) for c in self.stop_clauses if c.stage in known
            for k in c.required_measurements if (c.stage, k) not in have))

    @property
    def unreported(self) -> tuple[StopClause, ...]:
        """Stages that `gates.toml` gates and no report covers — the work still ahead, with the
        rows it owes already named. S17 sits here today, owing six `gate.*` measurements that have
        no implementation anywhere in the repo."""
        known = {s.stage for s in self.stages}
        return tuple(c for c in self.stop_clauses if c.stage not in known)


__all__ = ["Finding", "Issue", "Lifecycle", "Measurement", "Portfolio", "Stage", "StopClause",
           "classify", "findings", "issues", "stage_sort_key", "stages", "state_stage",
           "stop_clauses"]
