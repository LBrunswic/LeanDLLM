#!/usr/bin/env python3
"""The single producer of stage evidence. Runs the suite, emits the report, verifies it.

WHY THERE IS EXACTLY ONE PRODUCER
─────────────────────────────────
Every commit in this repo links a module report and a scoreboard row. If a report could be written
by anything other than a live pytest session, then sooner or later one will be — edited to reflect
what was *meant* to happen — and the audit trail becomes decoration. So:

    emit    runs pytest itself, reads the raw session log conftest.py wrote, and emits <stage>.json
            plus a <stage>.md rendered deterministically FROM that json.
    verify  re-renders the .md from the .json and recomputes each json's evidence_id from its own
            content. A hand-edited report fails. Wired into .githooks/pre-commit.
    index   regenerates reports/SCOREBOARD.md from every stage json — so an M2 regression is visible
            while you are working on M5, instead of each commit's report looking fine in isolation.

`status` IS COMPUTED, NEVER AUTHORED
────────────────────────────────────
`green` requires ALL of: every tier in gates.toml's `required_tiers` appears in `tiers_executed`;
zero failures; zero XPASS (a fixed gap must be recorded, not silently absorbed); no `not_run` with
`reason_code == missing-dep` in a required tier; and every attestation validating. Anything else is
`INCOMPLETE` (a required capability did not run) or `RED` (something failed). Both are loud and both
are distinct from green — which is the point, because "green on the laptop" must never be readable
as "green".

Stdlib only: node1 has bare pytest 9.0.2 and no plugins, so the raw log comes from a
`pytest_runtest_logreport` hook in `conftest.py` rather than from pytest-json-report.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import socket
import subprocess
import sys
import time
import tomllib
from pathlib import Path
from typing import Any, Final

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from scmd.common import ids  # noqa: E402
from scmd.common.schemas import REPORT_SCHEMA  # noqa: E402

REPORTS = REPO / "reports"
RAW = REPORTS / "_raw"
GATES = REPO / "config" / "gates.toml"

MODULE_NAMES = {
    "M0": "harness", "M1": "lean", "M2": "dataset", "M3": "model",
    "M4": "tokenizer", "M5": "training", "M6": "dashboard", "M7": "eval",
    "M9": "rl",
    "runs": "runs", "gate": "gate",
}

GREEN, INCOMPLETE, RED = "green", "INCOMPLETE", "RED"


#: A `DEVIATION` block header: the word opening a comment line. A quotation of the word mid-sentence
#: inside a justification does not match, which is the whole point (WR-59) — `[S9]`'s block quotes
#: the plan document that ordered it, and `[S16]`/`[S18]` name each other.
DEVIATION_HEADER = re.compile(r"\s*#\s*DEVIATION\b")


# ══ helpers ══════════════════════════════════════════════════════════════════════════════════════
def load_gates() -> dict[str, Any]:
    with GATES.open("rb") as fh:
        return tomllib.load(fh)


def _gate_deviations() -> dict[str, int]:
    """`DEVIATION` disclosures per stage, parsed from `config/gates.toml`'s raw text.

    A `DEVIATION` block records a plan criterion that was substituted rather than met as written —
    disclosed at length where the threshold lives (WR-05), and until WR-26 visible nowhere a
    scoreboard reader looks. The blocks are comments, so `tomllib` cannot see them; this reads
    lines instead: a `[S3...]` header names the stage, and a **block header** under it counts one.
    Robust by construction against concurrent edits to the file — an unreadable file counts
    nothing, a malformed line is just a line — because this feeds `render_index`, which `verify`
    re-derives on every reports-touching commit.

    **A block HEADER, not an occurrence** (WR-59). The first version counted every line containing
    the word, and `[S9]`'s single block quotes `plan/P4-model/gates.md` ordering the re-pin *"as a
    DEVIATION block that `SCOREBOARD.md` counts"* — so the counter counted the instruction to count,
    and the S9 row read 2 for one disclosure. That is not a cosmetic slip: the `dev` column's whole
    value is that the number is trustworthy without opening this file, and a count inflatable by
    prose is also deflatable by prose. The blocks are already distinguishable, because a header
    starts its comment line and a quotation never does, so the fix is to anchor the match. Every
    justification that names a sibling block — and `[S16]` and `[S18]` both do — depends on it.
    """
    try:
        text = GATES.read_text(encoding="utf-8")
    except OSError:
        return {}
    counts: dict[str, int] = {}
    stage = ""
    for line in text.splitlines():
        if (m := re.match(r"\s*\[([A-Za-z0-9]+)", line)):
            stage = m.group(1)
        elif DEVIATION_HEADER.match(line) and stage:
            counts[stage] = counts.get(stage, 0) + 1
    return counts


def newest_raw() -> Path:
    files = sorted(RAW.glob("*.json"), key=lambda p: p.stat().st_mtime)
    if not files:
        raise SystemExit(
            f"no raw session log in {RAW}. A report is produced by RUNNING the suite — "
            "use `scoreboard.py emit`, which does that for you."
        )
    return files[-1]


def _report_path(stage: str, module: str) -> Path:
    return REPORTS / f"{stage}-{module}-{MODULE_NAMES.get(module, module)}.json"


def _canonical_for_hash(obj: dict[str, Any]) -> dict[str, Any]:
    """The report minus its own id — otherwise the hash would have to contain itself."""
    return {k: v for k, v in obj.items() if k != "evidence_id"}


# ══ status computation ═══════════════════════════════════════════════════════════════════════════
def compute_status(report: dict[str, Any], gate: dict[str, Any]) -> tuple[str, list[str]]:
    """Returns `(status, reasons)`. Reasons are printed and stored, so a non-green is diagnosable."""
    reasons: list[str] = []
    required = set(gate.get("required_tiers", []))
    if "all" in required:
        required = {"unit", "cpu", "lean", "gpu", "gpu24", "measure"}

    executed: set[str] = set()
    for run in report.get("provenance", {}).get("runs", []):
        executed |= set(run.get("tiers_executed", []))

    t = report.get("tests", {}).get("totals", {})
    if t.get("failed", 0):
        reasons.append(f"{t['failed']} test(s) failed")
    if t.get("xpassed", 0):
        reasons.append(
            f"{t['xpassed']} XPASS — a known gap was fixed but its xfail(strict) marker is still "
            "present. Delete the marker and update the report; an unrecorded fix is as bad as a "
            "hidden gap."
        )
    if t.get("errors", 0):
        reasons.append(f"{t['errors']} collection/setup error(s)")

    missing = sorted(required - executed)
    if missing:
        reasons.append(
            f"required tier(s) {missing} did not execute (executed: {sorted(executed) or 'none'}). "
            "gates.toml declares them for this stage."
        )

    for nr in report.get("tests", {}).get("not_run", []):
        if nr.get("reason_code") == "missing-dep" and nr.get("tier") in required:
            reasons.append(f"required tier {nr['tier']!r} had a missing dependency: {nr['nodeid']}")

    for problem in _attestation_problems(report, required):
        reasons.append(problem)

    for m in report.get("measurements", []):
        if m.get("verdict") == "fail":
            reasons.append(f"measurement {m.get('key')} failed: {m.get('measured')} vs "
                           f"{m.get('target')} (tol {m.get('tol')})")

    # A declared measurement that was never taken must block `green`. Without this a stage could pass
    # its whole test suite, produce none of the numbers `gates.toml` says it exists to produce, and
    # still render green — which is precisely the "green means something weaker than you think"
    # failure the whole reporting scheme is built to prevent. Found while emitting S2, whose tests all
    # passed but whose corpus-wide extraction had not yet run.
    got_keys = {m.get("key") for m in report.get("measurements", [])}
    absent = [k for k in gate.get("required_measurements", []) if k not in got_keys]
    if absent:
        reasons.append(
            f"{len(absent)} required measurement(s) not reported: {absent}. gates.toml declares them "
            "for this stage, so the stage is INCOMPLETE until they are measured."
        )

    if any("failed" in r or "XPASS" in r or "error" in r for r in reasons):
        return RED, reasons
    if reasons:
        return INCOMPLETE, reasons
    return GREEN, reasons


def _inherited_before(run: dict[str, Any], schema: int) -> bool:
    """True iff this run was inherited from a report emitted before `schema` took effect.

    The `historical` marker is attached by `build_report` at carry-forward time, from the previous
    report's own committed `report_schema` — a field covered by that report's `evidence_id`, so
    what the marker asserts is checkable rather than authored. A run without it is either the
    current emission's own (which must attest) or contemporary inherited evidence (ditto), and a
    hand-added marker in a committed report changes its bytes, which `verify` catches through the
    recomputed `evidence_id` like any other edit.
    """
    h = run.get("historical")
    return (isinstance(h, dict)
            and isinstance(h.get("inherited_from_report_schema"), int)
            and h["inherited_from_report_schema"] < schema)


def _attestation_problems(report: dict[str, Any], required: set[str]) -> list[str]:
    """A declared tier must carry something only the real dependency could have produced."""
    problems: list[str] = []
    for run in report.get("provenance", {}).get("runs", []):
        att = run.get("attestation", {})
        executed = set(run.get("tiers_executed", []))
        if "lean" in executed:
            lean = att.get("lean")
            if not lean:
                problems.append("the `lean` tier executed but carries no attestation")
            else:
                wall = float(lean.get("import_wall_s", 0.0))
                # The band is deliberately wide, and the reason is a measurement that contradicted
                # the original: `import Mathlib` takes 13.78 s on a COLD page cache and 1.94-2.66 s
                # once the ~5.8 GB of oleans are resident. A 5 s floor therefore rejected a perfectly
                # real elaboration on a warm machine — it did so on the first S1 report.
                #
                # Wall time was never the strong signal anyway. The unforgeable evidence is
                # `canary_goal`: a real elaborator's rendering of a real goal, checked below. This
                # bound only rules out "no session at all", which registers as ~0.
                if not (0.5 <= wall <= 300.0):
                    problems.append(
                        f"`lean` attestation import_wall_s={wall} is outside 0.5-300 s — measured "
                        "13.78 s cold and ~2 s warm, so this is not a real mathlib import"
                    )
                if not str(lean.get("canary_goal", "")).strip():
                    problems.append(
                        "`lean` attestation has an empty canary_goal — a real elaborator returns a "
                        "goal string, so this cannot be a real session"
                    )
                exp = str(lean.get("repl_commit_expected", ""))
                got = str(lean.get("repl_rev", ""))
                if exp and got and not (exp.startswith(got) or got.startswith(exp)):
                    problems.append(
                        f"REPL revision {got!r} != pinned {exp!r} — master does not compile at "
                        "v4.31.0, so a different revision is not the tested substrate"
                    )
        if "gpu24" in executed:
            gpu = att.get("gpu", {})
            if float(gpu.get("vram_gb", 0)) < 23.0:
                problems.append(
                    f"`gpu24` executed on a {gpu.get('vram_gb')} GB card ({gpu.get('device_name')})"
                    " — throughput and peak-VRAM claims are node1-only"
                )
        if "cpu" in executed and "cpu" in required and not att.get("cpu", {}).get("fixture_sha256"):
            problems.append(
                "the `cpu` tier executed but recorded no fixture sha256s — obtain fixtures through "
                "the `fixture_sha` helper so the report proves which bytes were asserted against"
            )
        # Gated on the report's own schema version, deliberately: reports emitted at schema 1
        # predate the `measure` attestation contract (WR-30), and recomputing their status against
        # today's requirement would flip committed green evidence to INCOMPLETE under `verify` —
        # the exact cascade the embedded-gate rule below exists to prevent. The same exemption has
        # to reach a schema-1 RUN inherited into a schema-2 re-emission — the carry-forward in
        # `build_report` keeps the newest run per host, so re-emitting S5 from node1 keeps the
        # 2026-07-31 hyperlolipop run, and without this a stage first attested before the contract
        # could never again reach green from another host. That run arrives MARKED (`historical`,
        # attached at carry-forward time from the previous report's own committed schema, rendered
        # in the .md) and only the marker exempts: the current emission's run never carries one,
        # so "this emission failed to attest" still blocks green.
        if "measure" in executed and "measure" in required \
                and isinstance(report.get("report_schema"), int) \
                and report["report_schema"] >= 2 \
                and not _inherited_before(run, 2) \
                and not att.get("measure", {}).get("artifact_sha256"):
            problems.append(
                "the `measure` tier executed but recorded no $data_root artifact sha256s — read "
                "corpus artifacts through the `artifact_sha` helper so the report proves which "
                "bytes its figures were derived from (schema-1 reports predate this contract)"
            )
    return problems


# ══ build ════════════════════════════════════════════════════════════════════════════════════════
def build_report(*, stage: str, module: str, plan_item: str, raw: dict[str, Any],
                 gate: dict[str, Any], measurements: list[dict[str, Any]],
                 gaps: list[dict[str, Any]], prev_runs: list[dict[str, Any]],
                 superseded: dict[str, Any] | None = None,
                 prev_report_schema: int | None = None) -> dict[str, Any]:
    results = raw.get("results", [])
    calls = [r for r in results if r["when"] == "call"]
    by_tier: dict[str, dict[str, Any]] = {}
    for r in calls:
        b = by_tier.setdefault(r["tier"], {"passed": 0, "failed": 0, "xfailed": 0,
                                          "xpassed": 0, "duration_s": 0.0})
        outcome = r["outcome"]
        if outcome == "passed":
            b["xpassed" if r.get("xfail") else "passed"] += 1
        elif outcome == "failed":
            b["failed"] += 1
        elif outcome in ("xfailed", "skipped") and r.get("xfail"):
            b["xfailed"] += 1
        b["duration_s"] = round(b["duration_s"] + r["duration_s"], 3)

    totals = {
        "passed": sum(b["passed"] for b in by_tier.values()),
        "failed": sum(b["failed"] for b in by_tier.values()),
        "xfailed": sum(b["xfailed"] for b in by_tier.values()),
        "xpassed": sum(b["xpassed"] for b in by_tier.values()),
        "errors": sum(1 for r in results if r["when"] == "setup" and r["outcome"] == "failed"),
        "not_run": len(raw.get("not_run", [])),
    }

    this_run = {
        "host": raw["attestation"]["host"]["hostname"],
        "python": raw["attestation"]["host"]["python"],
        "platform": raw["attestation"]["host"]["platform"],
        "tiers_declared": raw["tiers_declared"],
        "tiers_executed": raw["tiers_executed"],
        "attestation": raw["attestation"],
        "pytest_argv": raw["pytest_argv"],
        "duration_s": raw["duration_s"],
        "started_at": raw["started_at"],
    }
    # A stage may legitimately be attested by SEVERAL hosts — laptop for unit/cpu/lean, node1 for
    # gpu24/measure. Keep the newest run per host rather than overwriting the whole list.
    #
    # A carried-forward run is another emission's evidence, and it may predate a contract this
    # report's own schema enforces: S5's committed run is schema-1 and ran `measure` before WR-30's
    # attestation existed, so a re-emission from node1 — which stamps the report `REPORT_SCHEMA`
    # (2) — would otherwise hold the inherited run to a requirement younger than the run, and the
    # stage could never again be green from another host. So a run inherited from a pre-current-
    # schema report is MARKED rather than silently skipped: `historical` travels in the report
    # (covered by `evidence_id`, rendered in the .md), `_attestation_problems` exempts only marked
    # runs from contracts introduced after their schema, and `this_run` is built fresh above and
    # never carries the marker — a current emission still attests or blocks green.
    inherited = [dict(r) for r in prev_runs if r.get("host") != this_run["host"]]
    if isinstance(prev_report_schema, int) and prev_report_schema < REPORT_SCHEMA:
        for r in inherited:
            r.setdefault("historical", {
                "inherited_from_report_schema": prev_report_schema,
                "reason": (f"carried forward from a schema-{prev_report_schema} emission; "
                           "attestation contracts introduced at later schemas (the schema-2 "
                           "`measure` artifact hashes, WR-30) bind the re-emission's own runs, "
                           "not this record"),
            })
    runs = inherited + [this_run]

    report: dict[str, Any] = {
        "report_schema": REPORT_SCHEMA,
        "stage": stage,
        "module": module,
        "module_name": MODULE_NAMES.get(module, module),
        "title": gate.get("title", ""),
        "plan_item": plan_item,
        "provenance": {
            "git_head": raw["git_sha"],
            "git_dirty": raw["git_dirty"],
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "runs": runs,
        },
        "tests": {
            "by_tier": by_tier,
            "totals": totals,
            "failures": [{"nodeid": r["nodeid"], "tier": r["tier"],
                          "message": (r.get("longrepr") or "")[:600]}
                         for r in results if r["outcome"] == "failed"],
            "xfails": [{"nodeid": r["nodeid"], "gap_id": r.get("gap_id")}
                       for r in calls if r.get("xfail") and r["outcome"] != "passed"],
            "not_run": raw.get("not_run", []),
            "budget_violations": raw.get("budget_violations", []),
        },
        "measurements": measurements,
        "gaps": gaps,
        "gate": {
            "required_tiers": gate.get("required_tiers", []),
            "required_measurements": gate.get("required_measurements", []),
            "thresholds": gate.get("thresholds", {}),
            "do_not_proceed_if": (gate.get("do_not_proceed_if", "") or "").strip(),
        },
    }
    # OPTIONAL, and rendered only when present, so every committed report re-renders byte-
    # identically without it. A re-emission that replaces an earlier stage report should say so IN
    # the report — the earlier commit's trailer keeps pointing at an evidence_id and test count
    # that resolve to nothing, and the explanation must not live two commits away (WR-32).
    if superseded:
        report["superseded"] = superseded
    status, reasons = compute_status(report, gate)
    report["status"] = status
    report["status_reasons"] = reasons
    report["evidence_id"] = ids.evidence_id(_canonical_for_hash(report))
    return report


# ══ render ═══════════════════════════════════════════════════════════════════════════════════════
def render_md(report: dict[str, Any]) -> str:
    """Deterministic Markdown from the json. `verify` re-runs this and byte-compares.

    Markdown rather than HTML because there is no forge: `git log -p` is the review surface, and a
    Markdown diff is readable there. HTML is reserved for the metric dashboard, where the artifact
    is a visualisation rather than a record.
    """
    r = report
    badge = {GREEN: "green", INCOMPLETE: "INCOMPLETE", RED: "RED"}[r["status"]]
    out: list[str] = [
        f"# {r['stage']} · {r['module']} ({r['module_name']}) — {r['title']}",
        "",
        f"**Status: {badge}** · evidence_id `{r['evidence_id']}` · "
        f"git `{r['provenance']['git_head'][:12]}` (parent of the commit carrying this report)",
        "",]
    # A stage report is generated BEFORE the commit that contains it, so the tree is dirty by
    # construction and `git_head` names the parent. Flagging that as a warning would cry wolf on
    # every stage. Where a dirty tree genuinely invalidates a result is a TRAINING run — a number
    # produced by uncommitted code is attributable to nothing — and `scmd.train` refuses one there.
    if r["provenance"]["git_dirty"]:
        out += ["> Tree was dirty at generation time. Expected for a stage report: the code this "
                "report describes is staged, not yet committed. A *training* run refuses a dirty "
                "tree instead, since its numbers would be attributable to no commit.", ""]
    if r.get("superseded"):
        s = r["superseded"]
        out += [f"> **Superseded by re-emission at `{s.get('commit')}`** — {s.get('reason')}", ""]
    out += [
        f"Plan item: {r['plan_item']}",
        "",
    ]
    if r["status_reasons"]:
        out += ["## Why not green", ""]
        out += [f"- {x}" for x in r["status_reasons"]]
        out += [""]

    out += ["## Tests", "", "| tier | passed | failed | xfailed | xpassed | seconds |",
            "|---|---|---|---|---|---|"]
    for tier in ("unit", "cpu", "lean", "gpu", "gpu24", "measure"):
        b = r["tests"]["by_tier"].get(tier)
        if b:
            out.append(f"| {tier} | {b['passed']} | {b['failed']} | {b['xfailed']} | "
                       f"{b['xpassed']} | {b['duration_s']:.1f} |")
    t = r["tests"]["totals"]
    out += [f"| **total** | **{t['passed']}** | **{t['failed']}** | {t['xfailed']} | "
            f"{t['xpassed']} | |", ""]
    out += [f"Required tiers (gates.toml): `{r['gate']['required_tiers']}`", ""]

    for run in r["provenance"]["runs"]:
        out += [f"### Attested on `{run['host']}`", "",
                f"- tiers executed: `{run['tiers_executed']}` "
                f"(declared `{run['tiers_declared']}`)",
                f"- python {run['python']} · {run['platform']}",
                f"- pytest {' '.join(run['pytest_argv']) or '(no args)'} · "
                f"{run['duration_s']:.1f}s"]
        att = run.get("attestation", {})
        if "lean" in att:
            ln = att["lean"]
            out.append(f"- lean: repl `{ln.get('repl_rev')}` · mathlib "
                       f"`{str(ln.get('mathlib_rev'))[:12]}` · `import Mathlib` "
                       f"{ln.get('import_wall_s')}s · canary goal `{ln.get('canary_goal')}`")
        if "gpu" in att:
            g = att["gpu"]
            out.append(f"- gpu: {g.get('device_name')} · {g.get('vram_gb')} GB · "
                       f"{g.get('matmul_tflops_4096_bf16')} TFLOPS bf16 4096² · "
                       f"torch {g.get('torch')}+cu{g.get('torch_cuda')}")
        if "cpu" in att:
            n = len(att["cpu"].get("fixture_sha256", {}))
            out.append(f"- cpu: {n} fixture(s) hashed")
        if "measure" in att:
            ms = att["measure"]
            out.append(f"- measure: {len(ms.get('artifact_sha256', {}))} $data_root artifact(s) "
                       f"hashed on {ms.get('host')}")
        # OPTIONAL, rendered only when present — committed reports without it re-render byte-
        # identically. An auditor must be able to see WHICH runs are exempt from post-hoc
        # attestation contracts, in the .md as well as the .json.
        if (h := run.get("historical")):
            out.append(f"- **historical run** (inherited from a schema-"
                       f"{h.get('inherited_from_report_schema')} report): {h.get('reason')}")
        out.append("")

    if r["tests"]["failures"]:
        out += ["### Failures", ""]
        for f in r["tests"]["failures"]:
            out += [f"- `{f['nodeid']}` [{f['tier']}]", "", "  ```", ]
            out += [f"  {ln}" for ln in f["message"].splitlines()[:12]]
            out += ["  ```", ""]

    if r["tests"]["xfails"]:
        out += ["### Known gaps (xfail-strict)", ""]
        for x in r["tests"]["xfails"]:
            out.append(f"- `{x['nodeid']}` → {x['gap_id'] or 'no GAP id'}")
        out.append("")

    nr = r["tests"]["not_run"]
    if nr:
        counts: dict[str, int] = {}
        for item in nr:
            counts[f"{item['tier']}/{item['reason_code']}"] = \
                counts.get(f"{item['tier']}/{item['reason_code']}", 0) + 1
        out += ["### Not run", "",
                "Deselected by tier, not skipped. A not-run test is never a pass.", ""]
        out += [f"- {k}: {v}" for k, v in sorted(counts.items())]
        out.append("")

    if r["measurements"]:
        out += ["## Measurements", "",
                "| key | measured | target | tol | source | verdict |", "|---|---|---|---|---|---|"]
        for m in r["measurements"]:
            out.append(f"| `{m.get('key')}` | {m.get('measured')} | {m.get('target', '—')} | "
                       f"{m.get('tol', '—')} | {m.get('source', '—')} | {m.get('verdict', '—')} |")
        out.append("")

    # A gap CLOSED by this stage is rendered separately rather than dropped from the list. Silence
    # is how S1 recorded closing GAP-M1-001 — the entry simply stopped appearing — and an absence
    # is not evidence. Entries with any other state render exactly as they always have, so every
    # already-committed report re-renders byte-identically.
    open_gaps = [g for g in r["gaps"] if not str(g.get("state", "")).startswith("closed")]
    closed_gaps = [g for g in r["gaps"] if str(g.get("state", "")).startswith("closed")]
    if open_gaps:
        out += ["## Open gaps", ""]
        for g in open_gaps:
            out.append(f"- **{g.get('id')}** ({g.get('severity')}) blocks "
                       f"{g.get('blocks')} — {g.get('summary')}")
        out.append("")
    if closed_gaps:
        out += ["## Gaps closed at this stage", ""]
        for g in closed_gaps:
            out.append(f"- **{g.get('id')}** ({g.get('severity')}) — {g.get('summary')}")
            out.append(f"  - closed by: {g.get('closed_by', '—')}")
        out.append("")

    if r["gate"]["do_not_proceed_if"]:
        out += ["## Do not proceed if", "",
                "> " + r["gate"]["do_not_proceed_if"].replace("\n", "\n> "), ""]

    if r["tests"]["budget_violations"]:
        out += ["## Tier budget violations", ""]
        out += [f"- {v}" for v in r["tests"]["budget_violations"]]
        out.append("")

    out += ["---", "",
            "Generated by `tools/scoreboard.py`, which runs the suite itself. "
            "`scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes "
            "the evidence_id, so a hand edit fails.", ""]
    return "\n".join(out)


def render_index(reports: list[dict[str, Any]]) -> str:
    def key(r: dict[str, Any]) -> tuple[int, str]:
        s = r["stage"]
        digits = "".join(c for c in s if c.isdigit())
        return (int(digits or 0), s)

    out = [
        "# SCOREBOARD",
        "",
        "One row per stage. Regenerated by `python tools/scoreboard.py index` on every emit — so a "
        "regression in an earlier module is visible while you work on a later one, instead of each "
        "commit's report looking fine in isolation.",
        "",
        "`green` is COMPUTED: it requires every tier `config/gates.toml` declares for the stage to "
        "have executed, zero failures, zero XPASS, and every capability attestation to validate. "
        "`INCOMPLETE` means a required capability did not run — it is not a milder green.",
        "",
        "A number in `dev` counts the `DEVIATION` blocks `config/gates.toml` discloses for the "
        "stage — a plan criterion substituted or moved rather than met as written. The row's green "
        "is green against the criterion as disclosed there, so read the block before trusting the "
        "row. Parsed from `gates.toml` on every regeneration, never remembered.",
        "",
        "| stage | module | status | dev | tests | tiers executed | hosts | evidence | report |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    deviations = _gate_deviations()
    for r in sorted(reports, key=key):
        t = r["tests"]["totals"]
        tiers: set[str] = set()
        hosts: list[str] = []
        for run in r["provenance"]["runs"]:
            tiers |= set(run["tiers_executed"])
            hosts.append(run["host"])
        order = ("unit", "cpu", "lean", "gpu", "gpu24", "measure")
        tier_s = ",".join(sorted(tiers, key=lambda x: order.index(x) if x in order else 99))
        counts = f"{t['passed']}p"
        if t["failed"]:
            counts += f" **{t['failed']}f**"
        if t["xfailed"]:
            counts += f" {t['xfailed']}x"
        if t["not_run"]:
            counts += f" {t['not_run']}nr"
        md = _report_path(r["stage"], r["module"]).with_suffix(".md").name
        dev = deviations.get(r["stage"]) or "—"
        out.append(f"| {r['stage']} | {r['module']} {r['module_name']} | {r['status']} | {dev} | "
                   f"{counts} | `{tier_s}` | {','.join(sorted(set(hosts)))} | "
                   f"`{r['evidence_id']}` | [{md}]({md}) |")
    out.append("")
    return "\n".join(out)


# ══ trailers ═════════════════════════════════════════════════════════════════════════════════════
def _session_key(run: dict[str, Any]) -> str:
    """The raw-log filename `conftest.py` writes for this run: `reports/_raw/<key>.json`."""
    return f"{str(run.get('started_at', '')).replace(':', '')}-{run.get('host', '?')}"


def render_trailer(report: dict[str, Any], md_rel: str) -> str:
    """The commit-trailer block for a stage, derived from the report's own totals.

    WR-16, WR-22 and WR-43 are one defect three times over: everything around the `Tests:` line is
    generated, but the line itself was retyped from memory — 689 claimed against a report saying
    758 at S8, one session's counts under another session's timestamp at S3. So the whole block is
    printed here and COPIED, never recalled. The session ids name files under `reports/_raw/`,
    which is gitignored, so the counts and hosts printed beside them are the durable record and the
    ids are pointers a reader on the producing host can still follow.
    """
    t = report["tests"]["totals"]
    order = ("unit", "cpu", "lean", "gpu", "gpu24", "measure")
    executed: set[str] = set()
    for run in report.get("provenance", {}).get("runs", []):
        executed |= set(run.get("tiers_executed", []))
    tier_s = ", ".join(sorted(executed, key=lambda x: order.index(x) if x in order else 99))
    required = ", ".join(report.get("gate", {}).get("required_tiers", []))
    counts = (f"{t.get('passed', 0)} passed · {t.get('failed', 0)} failed · "
              f"{t.get('xfailed', 0)} xfailed · {t.get('xpassed', 0)} xpassed")
    if t.get("not_run"):
        counts += f" · {t['not_run']} not_run"
    if t.get("errors"):
        counts += f" · {t['errors']} error(s)"
    lines = [
        f"Tests:      {counts}",
        f"            tiers executed: {tier_s}    required by gates.toml: {required}",
    ]
    for run in report.get("provenance", {}).get("runs", []):
        lines.append(f"            session {_session_key(run)} · "
                     f"{','.join(run.get('tiers_executed', []))} · "
                     f"started {run.get('started_at')}")
    lines += [
        f"Host:       {socket.gethostname()}",
        f"Report:     {md_rel}   evidence_id {report.get('evidence_id')}",
        "Scoreboard: reports/SCOREBOARD.md",
    ]
    return "\n".join(lines)


def _strip_commit_comments(text: str) -> str:
    """Mirror .githooks/commit-msg: drop `#` comment lines and the diff `git commit -v` appends."""
    out: list[str] = []
    for ln in text.splitlines():
        if ln.startswith("#"):
            continue
        if ln.startswith("diff --git "):
            break
        out.append(ln)
    return "\n".join(out)


def _trailer_problems(message: str, totals: dict[str, Any], json_rel: str) -> list[str]:
    """The pure half of `trailer-check`: does this message state the report's totals?

    Lenient by design, because the `Tests:` line legitimately describes the committing session
    (which may be a `unit`-only run) while the report's totals describe the evidence the commit
    carries. The rule is only that a commit CARRYING a report must state that report's passed
    count — and its failed count when non-zero — somewhere in the message. All three recorded
    instances of this defect class fail that rule; none of the honest messages in `git log` do.
    """
    if not re.search(r"^Tests: *\S", message, flags=re.M):
        return []
    problems: list[str] = []
    want = f"{totals.get('passed')} passed"
    if want not in message:
        problems.append(
            f"the staged report {json_rel} reports {totals.get('passed')} passed, and the commit "
            f"message never states '{want}'. A hand-retyped count is how 689 stood in for 758 "
            "(WR-43); copy the block from `scoreboard.py trailer` instead."
        )
    if totals.get("failed"):
        wantf = f"{totals['failed']} failed"
        if wantf not in message:
            problems.append(
                f"the staged report {json_rel} reports {totals['failed']} failed, and the commit "
                f"message never states '{wantf}'. A red report's commit must say so."
            )
    return problems


def cmd_trailer(args: argparse.Namespace) -> int:
    path = _report_path(args.stage, args.module)
    if not path.exists():
        raise SystemExit(f"no report at {path.relative_to(REPO)} — emit the stage first.")
    report = json.loads(path.read_text(encoding="utf-8"))
    print(render_trailer(report, str(path.with_suffix(".md").relative_to(REPO))))
    return 0


def cmd_trailer_check(args: argparse.Namespace) -> int:
    """commit-msg helper. Exit 2 on a counts mismatch; SILENT (exit 0) on everything else.

    Silence is a contract, not laziness: this runs inside a hook on every commit, so an unparseable
    message, an unnamed or unstaged report, or a tooling failure must never block a commit that the
    check cannot actually judge. The check only fires when the commit itself STAGES the report its
    `Report:` trailer names — the case where the message is attesting the evidence it carries.
    """
    try:
        message = _strip_commit_comments(
            Path(args.msg_file).read_text(encoding="utf-8", errors="replace"))
        m = re.search(r"^Report: *(\S+)", message, flags=re.M)
        if not m:
            return 0
        rel = m.group(1)
        if not rel.startswith("reports/") or not rel.endswith((".md", ".json")):
            return 0
        json_rel = re.sub(r"\.md$", ".json", rel)
        md_rel = re.sub(r"\.json$", ".md", rel)
        staged = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=str(REPO),
                                capture_output=True, text=True, timeout=30)
        if staged.returncode != 0:
            return 0
        staged_files = set(staged.stdout.splitlines())
        if json_rel not in staged_files and md_rel not in staged_files:
            return 0
        shown = subprocess.run(["git", "show", f":{json_rel}"], cwd=str(REPO),
                               capture_output=True, text=True, timeout=30)
        if shown.returncode != 0:
            return 0
        totals = json.loads(shown.stdout).get("tests", {}).get("totals", {})
        if not totals:
            return 0
    except Exception:
        return 0
    problems = _trailer_problems(message, totals, json_rel)
    for p in problems:
        print(f"trailer-check: {p}", file=sys.stderr)
    return 2 if problems else 0


# ══ commands ═════════════════════════════════════════════════════════════════════════════════════
def cmd_emit(args: argparse.Namespace) -> int:
    gates = load_gates()
    if args.stage not in gates:
        raise SystemExit(f"stage {args.stage!r} is not declared in config/gates.toml. "
                         f"Known: {[k for k in gates if k != 'schema_version']}")
    gate = gates[args.stage]

    # The gap LEDGER (`reports/gaps/<stage>.json`) is the hand-maintained source and the report
    # embeds a copy of it (WR-39), so when the stage has one, an emission must embed exactly it —
    # checked HERE, before the suite runs and before anything is written. This is also what makes
    # the suite-side tripwire's emission exemption below honest: the operational order is
    # ledger-first (edit the ledger, THEN emit), which means mid-emission the committed report
    # necessarily still embeds the OLD gaps, and the tripwire firing there could only ever turn
    # the one emission that repairs the drift RED. So the tripwire stands down for exactly the
    # stage named in SCMD_EMIT_STAGE, and this refusal enforces the same property at the stronger
    # point: the report that gets written embeds the ledger, or nothing is written at all.
    gaps: list[dict[str, Any]] = []
    if args.gaps:
        gaps = json.loads(Path(args.gaps).read_text(encoding="utf-8"))
    ledger = REPORTS / "gaps" / f"{args.stage}.json"
    if ledger.exists() and gaps != json.loads(ledger.read_text(encoding="utf-8")):
        shown = ledger.relative_to(REPO) if ledger.is_relative_to(REPO) else ledger
        raise SystemExit(
            f"refusing to emit {args.stage}: --gaps {args.gaps or '(none)'} differs from the "
            f"committed ledger {shown}. The ledger is the source — edit it first if the gaps "
            f"moved, then pass --gaps {shown}.")

    if not args.reuse_raw:
        env = dict(os.environ)
        if args.tiers:
            env["SCMD_TIERS"] = args.tiers
        # Names the stage this emission is FOR, so per-stage tripwires that compare a committed
        # report against a hand-maintained source it is about to be regenerated from can stand
        # down for this stage alone (see the ledger refusal above, which covers the exempted
        # property pre-write). Every other stage stays checked, even mid-emission.
        env["SCMD_EMIT_STAGE"] = args.stage
        cmd = [sys.executable, "-m", "pytest", "-q", *args.pytest_args]
        print(f"$ SCMD_TIERS={env.get('SCMD_TIERS', '(default)')} {' '.join(cmd)}", flush=True)
        proc = subprocess.run(cmd, cwd=str(REPO), env=env)
        # A non-zero exit is NOT a reason to skip the report: a RED report is exactly the artifact a
        # failing stage should produce. Only a missing raw log aborts.
        print(f"pytest exited {proc.returncode}", flush=True)

    raw = json.loads(newest_raw().read_text(encoding="utf-8"))

    measurements: list[dict[str, Any]] = []
    if args.measurements:
        measurements = json.loads(Path(args.measurements).read_text(encoding="utf-8"))

    path = _report_path(args.stage, args.module)
    prev_runs: list[dict[str, Any]] = []
    prev_schema: int | None = None
    superseded: dict[str, Any] | None = None
    if path.exists():
        prev = json.loads(path.read_text(encoding="utf-8"))
        prev_runs = prev["provenance"]["runs"]
        # The previous report's own committed schema decides whether its carried-forward runs are
        # `historical` (pre-contract) evidence; an absent field predates versioning and reads as 1.
        s = prev.get("report_schema")
        prev_schema = s if isinstance(s, int) else 1
        superseded = prev.get("superseded")  # a recorded supersession survives a re-emission
    if getattr(args, "superseded_by", "") or getattr(args, "superseded_reason", ""):
        if not (args.superseded_by and args.superseded_reason):
            raise SystemExit("--superseded-by and --superseded-reason go together.")
        superseded = {"commit": args.superseded_by, "reason": args.superseded_reason}

    report = build_report(stage=args.stage, module=args.module,
                          plan_item=args.plan_item or gate.get("title", ""),
                          raw=raw, gate=gate, measurements=measurements, gaps=gaps,
                          prev_runs=prev_runs, superseded=superseded,
                          prev_report_schema=prev_schema)
    REPORTS.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    path.with_suffix(".md").write_text(render_md(report), encoding="utf-8")
    cmd_index(argparse.Namespace())

    shown_path = path.relative_to(REPO) if path.is_relative_to(REPO) else path
    print(f"\n{report['status']}  {shown_path}  evidence_id {report['evidence_id']}")
    for reason in report["status_reasons"]:
        print(f"  - {reason}")
    # The full block, not a reminder of two fields: the `Tests:` line is the one part of a stage
    # commit that used to be retyped from memory, and retyping is how 689 stood in for 758 (WR-43).
    print("\nCommit trailer (copy, do not retype):\n"
          + render_trailer(report, str(shown_path.with_suffix(".md"))))
    return 0 if report["status"] == GREEN else 1


def cmd_supersede(args: argparse.Namespace) -> int:
    """Record, in an already-committed report, that it is a re-emission replacing an earlier one.

    NOT an editing door, and deliberately narrower than `emit`. Everything evidential — tests,
    provenance runs, measurements, gaps, the embedded gate, `report_schema` — is byte-untouched;
    `status` is recomputed and the command REFUSES to proceed if it would change; only the
    `superseded` provenance note is added, and the evidence_id is re-derived by the same tool that
    derived it, so `verify` still passes. The motivating case is WR-32: S5's retrain re-emitted the
    S4 report, and a reader following the S4 stage commit's three-piece link found an evidence_id
    and a test count that resolve to nothing in the tree, with the explanation two commits away.
    Nothing needs re-running to say so in the report itself.
    """
    path = _report_path(args.stage, args.module)
    if not path.exists():
        raise SystemExit(f"no report at {path} — nothing to supersede.")
    obj = json.loads(path.read_text(encoding="utf-8"))
    old_id = obj.get("evidence_id")
    obj["superseded"] = {"commit": args.by, "reason": args.reason}
    status, reasons = compute_status(obj, obj.get("gate", {}))
    if status != obj.get("status"):
        raise SystemExit(
            f"refusing: status would change {obj.get('status')} -> {status} "
            f"({'; '.join(reasons) or 'no reasons'}). supersede records provenance; it must not "
            "alter what the report attests.")
    obj["evidence_id"] = ids.evidence_id(_canonical_for_hash(obj))
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    path.with_suffix(".md").write_text(render_md(obj), encoding="utf-8")
    cmd_index(argparse.Namespace())
    shown_path = path.relative_to(REPO) if path.is_relative_to(REPO) else path
    print(f"superseded note added to {shown_path}\n"
          f"  evidence_id {old_id} -> {obj['evidence_id']}  (status {obj['status']}, unchanged)")
    return 0


def _gate_drift(report: dict[str, Any]) -> str:
    """Has `config/gates.toml` moved since this report was generated?

    Reported as a warning rather than a failure. A tightened threshold does not make an old report
    dishonest — it makes it *obsolete*, which is a different thing needing a different action
    (re-run the stage) than tampering does. Conflating them through one channel would train the
    reader to ignore both.
    """
    try:
        current = load_gates().get(report.get("stage"), {})
    except (OSError, tomllib.TOMLDecodeError):
        return ""
    if not current:
        return "stage no longer declared in gates.toml"
    embedded = report.get("gate", {})
    diffs: list[str] = []
    if sorted(current.get("required_tiers", [])) != sorted(embedded.get("required_tiers", [])):
        diffs.append(f"required_tiers {embedded.get('required_tiers')} -> "
                     f"{current.get('required_tiers')}")
    cur_th, emb_th = current.get("thresholds", {}), embedded.get("thresholds", {})
    for k in sorted(set(cur_th) | set(emb_th)):
        if cur_th.get(k) != emb_th.get(k):
            diffs.append(f"{k} {emb_th.get(k)} -> {cur_th.get(k)}")
    return "; ".join(diffs[:4]) + (" ..." if len(diffs) > 4 else "")


#: The one fixture two stages measure the SAME quantity over ([S15]'s identity clause).
GOLD_FIXTURE_REL = "tests/fixtures/gold_oracle.jsonl"


def _attested_gold_shas(report: dict[str, Any]) -> set[str]:
    """Every sha256 the report's LATEST run attests for the gold-oracle fixture, across tiers."""
    runs = ((report.get("provenance") or {}).get("runs")) or []
    if not runs:
        return set()
    out: set[str] = set()
    for att in (runs[-1].get("attestation") or {}).values():
        sha = ((att or {}).get("fixture_sha256") or {}).get(GOLD_FIXTURE_REL)
        if sha:
            out.add(sha)
    return out


def _measured_value(report: dict[str, Any], key: str) -> Any:
    for m in report.get("measurements", []):
        if m.get("key") == key:
            return m.get("measured")
    return None


#: Basenames a measurement PASS writes rather than reads. They embed `detail["wall_s"]`
#: (`scmd/tok/cli.py`'s `_write_pass`, `scmd/data/cli.py`'s `cmd_build`), so re-running a pass
#: changes their bytes with no input change at all. That is a STALENESS fact, not a tampering one,
#: and it is warned rather than failed for the same reason `_gate_drift` is: conflating the two
#: through one channel trains the reader to ignore both.
#:
#: A DENY-list of outputs, never an allow-list of inputs. An allow-list silently stops covering the
#: next input nobody remembers to add — which is the exact failure being fixed here. A deny-list
#: fails loudly and wrongly when a future output appears, and gets fixed in the commit that adds it.
REGENERATED_ARTIFACT_NAMES: Final[frozenset[str]] = frozenset({"measurements.json", "SUMMARY.json"})


def _attested_artifacts(report: dict[str, Any]) -> dict[str, set[str]]:
    """`$data_root path -> {sha256}` over EVERY run the report carries, across tiers.

    All runs, not `runs[-1]` as `_attested_gold_shas` takes: `build_report` keeps one row per HOST,
    so the list is the current emission plus other hosts' current evidence, never a re-emission
    history. Two runs of one report disagreeing about one path means that report's figures came
    from two corpora, which is a finding in itself.
    """
    out: dict[str, set[str]] = {}
    for run in ((report.get("provenance") or {}).get("runs")) or []:
        for att in (run.get("attestation") or {}).values():
            for path, sha in (((att or {}).get("artifact_sha256")) or {}).items():
                out.setdefault(path, set()).add(sha)
    return out


def cross_report_artifact_problems(
        by_stage: dict[str, dict[str, Any]]) -> tuple[list[str], list[str]]:
    """A `$data_root` path attested by more than one report must carry the same bytes in all of them.

    THE CONVENTION THIS GIVES TEETH TO is the versioned artifact directory. `deps_v3`, `extract_v2`,
    `corpus_v2` — the suffix is load-bearing (`scmd.lean.corpus`'s WR-21 note: "it must never be
    what an unargumented command reads"), and a versioned name is a PROMISE that its contents are
    frozen. Nothing enforced that promise. So corpus_v1 and corpus_v2 are two paths and never
    conflict, a rebuild that bumps the version is invisible here, and a rebuild that overwrites in
    place is exactly the silent swap this catches.

    It is deliberately NOT a substitute for `deps_sha` in `corpus_id`: that stops a NEW corpus from
    impersonating the old one, and this catches an OLD report whose inputs moved after the fact.
    Nor does it catch a report that mixes generations WITHIN one emission — S7 merging a fresh
    `bm25/measurements.json` with a stale `nearmiss/measurements.json` attests one deps sha for
    both, and every report would agree. That case needs the stale rows marked at the source.

    Returns `(problems, warnings)`; see `REGENERATED_ARTIFACT_NAMES` for the split.
    """
    seen: dict[str, dict[str, set[str]]] = {}
    for stage, report in by_stage.items():
        for path, shas in _attested_artifacts(report).items():
            for sha in shas:
                seen.setdefault(path, {}).setdefault(sha, set()).add(str(stage))

    problems: list[str] = []
    warnings: list[str] = []
    for path in sorted(seen):
        by_sha = seen[path]
        if len(by_sha) < 2:
            continue
        rows = ", ".join(f"{sha[:16]}… by {'/'.join(sorted(st))}"
                         for sha, st in sorted(by_sha.items()))
        if Path(path).name in REGENERATED_ARTIFACT_NAMES:
            warnings.append(
                f"{path} is attested with different bytes ({rows}) — it is a measurement pass's own "
                f"output and carries `wall_s`, so this is one report reading a re-run the other has "
                f"not caught up with, not a changed input")
            continue
        problems.append(
            f"{path} is attested as {rows}. A versioned artifact directory is a promise its "
            f"contents are frozen; two reports deriving figures from different bytes at one path "
            f"means one of them describes a corpus that no longer exists. Re-emit the stale stage, "
            f"or bump the directory version so the two corpora are two paths")
    return problems, warnings


def cross_report_problems(by_stage: dict[str, dict[str, Any]]) -> list[str]:
    """`[S15]`'s `oracle_agrees_with_tok_repl_canonical`, enforced where both reports exist.

    `tok.repl_clean_canonical_frac` (S5) and `eval.gold_oracle_pass1` (S15) are ONE quantity —
    same fixture, same `dep_occurrences` configuration, same canonical text, same verifier, and the
    eval path's extra round trip is separately measured exact. The number that stopped P8 sat as a
    PASSING report-only row for two days because the two rows were maintained independently; this
    is the assertion of the identity instead. Enforced only when S15's own embedded gate carries
    the clause (a report predating it is judged by the gate it attests against, exactly as
    `compute_status` does) and when both reports' latest runs attest the SAME fixture bytes —
    across two fixture generations the identity is real but not checkable from the reports alone.
    """
    s5, s15 = by_stage.get("S5"), by_stage.get("S15")
    if s5 is None or s15 is None:
        return []
    if not (s15.get("gate", {}).get("thresholds", {})
            .get("oracle_agrees_with_tok_repl_canonical")):
        return []
    a5, a15 = _attested_gold_shas(s5), _attested_gold_shas(s15)
    if len(a5) > 1 or len(a15) > 1:
        return [f"gold-oracle fixture attested with CONFLICTING sha256s inside one run: "
                f"S5 {sorted(a5)}, S15 {sorted(a15)}"]
    if not a5 or not a15 or a5 != a15:
        return []
    v5 = _measured_value(s5, "tok.repl_clean_canonical_frac")
    v15 = _measured_value(s15, "eval.gold_oracle_pass1")
    if v5 is None or v15 is None:
        return []
    if float(v5) != float(v15):
        return [f"oracle_agrees_with_tok_repl_canonical: S15's eval.gold_oracle_pass1 = {v15} but "
                f"S5's tok.repl_clean_canonical_frac = {v5}, over the same attested fixture "
                f"{sorted(a5)[0][:16]}… — one quantity, two rows ([S15]'s identity clause); "
                f"re-emit the stale report rather than reconciling by hand"]
    return []


def cmd_verify(args: argparse.Namespace) -> int:
    root = Path(args.path)
    jsons = sorted(p for p in root.glob("*.json") if p.name != "scoreboard.json")
    if not jsons:
        print(f"verify: no stage reports under {root} (nothing to check)")
        return 0
    bad = 0
    for jp in jsons:
        try:
            obj = json.loads(jp.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(f"FAIL {jp.name}: not valid JSON ({exc})")
            bad += 1
            continue
        recomputed = ids.evidence_id(_canonical_for_hash(obj))
        if obj.get("evidence_id") != recomputed:
            print(f"FAIL {jp.name}: evidence_id {obj.get('evidence_id')} but content hashes to "
                  f"{recomputed} — the file was edited after generation.")
            bad += 1
            continue

        # Recompute from the report's OWN embedded gate, not from today's gates.toml.
        #
        # This distinction matters and it is easy to get backwards. The embedded gate is covered by
        # `evidence_id`, so it cannot be tampered with; recomputing against it therefore catches a
        # hand-edited status. Recomputing against the *current* gates.toml would instead make every
        # previously-committed report fail the moment a gate is legitimately tightened — reporting a
        # changed threshold and a forged status through the same channel, which makes both
        # unreadable. A drifted gate is a real fact worth surfacing, so it is surfaced separately
        # below, as a warning against the report it invalidates.
        status, reasons = compute_status(obj, obj.get("gate", {}))
        if status != obj.get("status"):
            print(f"FAIL {jp.name}: status is {obj.get('status')} but recomputes to {status} "
                  f"({'; '.join(reasons) or 'no reasons'}) — status is computed, never authored.")
            bad += 1
            continue
        mp = jp.with_suffix(".md")
        if not mp.exists():
            print(f"FAIL {jp.name}: no rendered {mp.name}")
            bad += 1
            continue
        if mp.read_text(encoding="utf-8") != render_md(obj):
            print(f"FAIL {mp.name}: does not match a re-render of {jp.name} — a report is "
                  "generated, not written by hand.")
            bad += 1
            continue

        note = ""
        if (drift := _gate_drift(obj)):
            # NOT a failure: the report is internally honest, it simply attests against a gate that
            # has since moved. Re-running the stage is the fix, and saying which field moved is what
            # makes that actionable.
            note = f"  ⚠ stale gate: {drift}"
        print(f"ok   {jp.name}  [{obj['status']}]  {obj['evidence_id']}{note}")

    objs = []
    for p in jsons:
        try:
            objs.append(json.loads(p.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            pass  # already a FAIL above
    staged = {o.get("stage"): o for o in objs}
    for prob in cross_report_problems(staged):
        print(f"FAIL cross-report: {prob}")
        bad += 1
    art_problems, art_warnings = cross_report_artifact_problems(staged)
    for prob in art_problems:
        print(f"FAIL cross-report: {prob}")
        bad += 1
    for note in art_warnings:
        print(f"⚠    cross-report: {note}")

    idx = REPORTS / "SCOREBOARD.md"
    if idx.exists():
        if idx.read_text(encoding="utf-8") != render_index(objs):
            print("FAIL SCOREBOARD.md is stale — run `scoreboard.py index`.")
            bad += 1
    return 1 if bad else 0


def cmd_index(_: argparse.Namespace) -> int:
    jsons = sorted(p for p in REPORTS.glob("*.json") if p.name != "scoreboard.json")
    objs = [json.loads(p.read_text(encoding="utf-8")) for p in jsons]
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "SCOREBOARD.md").write_text(render_index(objs), encoding="utf-8")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("emit", help="run the suite and write the stage report")
    e.add_argument("--stage", required=True, help="stage id declared in config/gates.toml, e.g. S1")
    e.add_argument("--module", required=True, choices=sorted(MODULE_NAMES))
    e.add_argument("--plan-item", default="", help="one-line description; defaults to gates title")
    e.add_argument("--tiers", default="", help="value for SCMD_TIERS; default inherits the env")
    e.add_argument("--measurements", default="", help="JSON file: list of measurement records")
    e.add_argument("--gaps", default="", help="JSON file: list of open gap records")
    e.add_argument("--reuse-raw", action="store_true",
                   help="use the newest existing raw log instead of running pytest")
    e.add_argument("--superseded-by", default="",
                   help="commit whose re-emission this report supersedes an earlier one at")
    e.add_argument("--superseded-reason", default="",
                   help="why the earlier emission was replaced (rendered in the report)")
    e.add_argument("pytest_args", nargs="*", help="extra args passed through to pytest")
    e.set_defaults(func=cmd_emit)

    s = sub.add_parser("supersede",
                       help="add a superseded-by-re-emission note to a committed report, without "
                            "touching its evidence")
    s.add_argument("--stage", required=True)
    s.add_argument("--module", required=True, choices=sorted(MODULE_NAMES))
    s.add_argument("--by", required=True, help="the commit that performed the re-emission")
    s.add_argument("--reason", required=True, help="why (rendered verbatim in the report)")
    s.set_defaults(func=cmd_supersede)

    v = sub.add_parser("verify", help="re-derive every report and fail on any drift")
    v.add_argument("path", nargs="?", default=str(REPORTS))
    v.add_argument("--staged", action="store_true",
                   help="pre-commit mode: tolerate an empty reports/ directory")
    v.set_defaults(func=cmd_verify)

    i = sub.add_parser("index", help="regenerate reports/SCOREBOARD.md")
    i.set_defaults(func=cmd_index)

    t = sub.add_parser("trailer",
                       help="print the commit-trailer block for a stage from its own report")
    t.add_argument("--stage", required=True)
    t.add_argument("--module", required=True, choices=sorted(MODULE_NAMES))
    t.set_defaults(func=cmd_trailer)

    tc = sub.add_parser("trailer-check",
                        help="commit-msg helper: exit 2 iff the message stages a report whose "
                             "totals it does not state")
    tc.add_argument("msg_file")
    tc.set_defaults(func=cmd_trailer_check)

    args = ap.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
