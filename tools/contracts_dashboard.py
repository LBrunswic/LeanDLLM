"""Certify the module contracts against their evidence, and render the dashboard that reviews them.

WHAT "CERTIFIED" MEANS HERE
───────────────────────────
`spec/SCMDContracts.lean` declares each contract clause, with tags naming its evidence.
`tests/unit/test_spec_contracts.py` checks that every citation still EXISTS. Certification checks
that the evidence still HOLDS. Nothing is certified by being written down:

  * every test a clause cites is run, on the tiers this host has, and its outcome is recorded;
  * a `@measured` row, or the row a `@gate` threshold governs, is read from its committed stage
    report, with its verdict;
  * an `@order` is re-checked against the function's AST, and every other tag is re-resolved;
  * the spec's own tests run too, including the Lean audit: elaboration through M1, and every
    theorem's axioms.

Each clause then gets one level. The first rule that applies wins:

  failing       some cited evidence fails, or a citation no longer resolves
  violated      the code breaks the clause: an open finding (CF-NN), or a cited xfail(strict)
  certified     executable evidence exists and all of it passed
  partial       all evidence that ran passed, but some did not run on the certifying host
  not run       executable evidence exists, and none of it ran on the certifying host
  not in tree   planned, or checked only in another repository or branch
  unchecked     no executable evidence: the cited code exists, or the rule is prose
  uncertified   the clause was added after the last certification

    python tools/contracts_dashboard.py certify [--tiers unit,cpu,lean]
    python tools/contracts_dashboard.py render
    python tools/contracts_dashboard.py check

`certify` runs the evidence in one pytest session, writes `reports/contracts/certification.json`,
then renders the page. `render` re-renders `doc/module-contracts.html` from the spec, the doc and
that record. `check` exits 1 when the committed page is not what `render` would write.

The page is a pure function of those three inputs. It never reads the clock, so a unit test can
compare the committed file with a fresh render, as it does for the clause register.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import socket
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec_contracts as sc  # noqa: E402

REPO = sc.REPO
RECORD = REPO / "reports" / "contracts" / "certification.json"
PAGE = REPO / "doc" / "module-contracts.html"
RAW = REPO / "reports" / "_raw"
RECORD_SCHEMA = 1

#: The spec's own tests. They certify what no single clause cites: that every tag resolves, and
#: that the file elaborates with every theorem resting only on the standard axioms.
SPEC_TESTS = ("tests/unit/test_spec_contracts.py",
              "tests/integration/test_int_lean_spec_contracts.py")
_LEAN_TEST = "tests/integration/test_int_lean_spec_contracts.py::"
LEAN_AUDIT = {
    "elaborates": _LEAN_TEST + "test_the_spec_elaborates_with_no_message_at_all",
    "axioms": _LEAN_TEST + "test_every_theorem_rests_only_on_the_standard_axioms",
    "toolchain": _LEAN_TEST + "test_the_file_was_elaborated_by_the_pinned_toolchain",
}

#: Display order: every view lists levels this way, and the chart stacks them from its baseline
#: in it. The order in which the rules apply is `clause_level`'s, not this one.
LEVELS = ("certified", "partial", "not-run", "unchecked", "not-in-tree", "uncertified",
          "violated", "failing")
LEVEL_LABEL = {"certified": "certified", "partial": "partial", "not-run": "not run",
               "unchecked": "unchecked", "not-in-tree": "not in tree",
               "uncertified": "uncertified", "violated": "violated", "failing": "failing"}
LEVEL_ICON = {"certified": "✓", "partial": "◐", "not-run": "◌", "unchecked": "○",
              "not-in-tree": "–", "uncertified": "·", "violated": "▲", "failing": "✕"}
LEVEL_MEANING = {
    "certified": "executable evidence exists and all of it passed",
    "partial": "all evidence that ran passed; some did not run on the certifying host",
    "not-run": "executable evidence exists, and none of it ran on the certifying host",
    "unchecked": "no executable evidence: the cited code exists, or the rule is prose",
    "not-in-tree": "planned, or checked only in another repository or branch",
    "uncertified": "added to the spec after the last certification",
    "violated": "the code breaks the clause: an open finding, or a known gap under xfail(strict)",
    "failing": "some cited evidence fails, or a citation no longer resolves",
}
AREA_LABEL = {
    "COM": "M0 · identity & schemas", "ALP": "output alphabet", "KER": "sufficiency kernel",
    "SRC": "builder · corpus source", "CON": "corpus constitution", "TOK": "M4 · tokenizer",
    "SHD": "M2 · shard", "ARC": "M3 · architecture", "TRN": "M5 · training",
    "SMP": "sampler", "EVL": "M7 · evaluation", "VER": "M1 · verifier", "SYS": "system seams",
}

#: Evidence kinds whose outcome can certify a clause.
EXECUTABLE = ("test", "measurement", "gate", "order")
#: Tags that describe the clause rather than evidence it.
NOT_EVIDENCE = ("clause", "serves", "headline", "mirror")


# ══ evidence ══════════════════════════════════════════════════════════════════════════════════════
def _nodeid(value: str) -> str:
    """`tests/x.py::Class.test_y` (the tag form) → `tests/x.py::Class::test_y` (pytest's form)."""
    path, _, sym = value.partition("::")
    return f"{path}::{sym.replace('.', '::')}"


def cited_tests(spec: sc.Spec) -> dict[str, list[str]]:
    """Every test node a clause cites, with the clauses that cite it, in a stable order."""
    out: dict[str, list[str]] = {}
    for d in spec.clauses:
        for tag, value in d.tags:
            if tag == "enforced" and value.startswith("tests/"):
                out.setdefault(_nodeid(value), []).append(d.clause)
    return dict(sorted(out.items()))


def _last_line(longrepr: str | None) -> str:
    lines = [ln.strip() for ln in (longrepr or "").splitlines() if ln.strip()]
    return lines[-1][:240] if lines else "failed"


def fold_outcomes(raw: dict[str, Any], nodeids: list[str]) -> dict[str, dict[str, Any]]:
    """Fold the raw evidence log's rows into one outcome per node. A parametrized test is all of
    its cases. A node that neither ran nor was deselected is `missing`."""
    by_base: dict[str, list[dict[str, Any]]] = {}
    for r in raw.get("results", []):
        by_base.setdefault(r["nodeid"].split("[", 1)[0], []).append(r)
    deselected = {n["nodeid"].split("[", 1)[0]: n for n in raw.get("not_run", [])}
    out: dict[str, dict[str, Any]] = {}
    for nid in nodeids:
        rows = by_base.get(nid, [])
        if not rows:
            nr = deselected.get(nid)
            out[nid] = ({"state": "not-run", "tier": nr["tier"], "reason": nr["reason_code"]}
                        if nr else {"state": "missing", "reason": "neither ran nor deselected"})
            continue
        base = {"tier": rows[0]["tier"], "cases": len(rows)}
        failed = [r for r in rows if r["outcome"] == "failed"]
        xpassed = [r for r in rows if r.get("xfail") and r["outcome"] == "passed"]
        if failed:
            out[nid] = {"state": "fail", **base, "reason": _last_line(failed[0].get("longrepr"))}
        elif xpassed:
            out[nid] = {"state": "fail", **base, "reason": "XPASS: the known gap no longer "
                        "reproduces, so the ledger and the clause must move"}
        elif any(r.get("xfail") for r in rows):
            out[nid] = {"state": "gap", **base,
                        "gap": next((r["gap_id"] for r in rows if r.get("gap_id")), None)}
        elif all(r["outcome"] == "passed" for r in rows):
            out[nid] = {"state": "pass", **base}
        else:
            out[nid] = {"state": "skipped", **base}
    return out


def _stems(threshold: str) -> tuple[set[str], set[str]]:
    """Measurement names a threshold key governs. EXACT stems match on the name alone: `x_max` and
    `x_min` govern `x`, and `x_max_fp32` governs `x_fp32`. The LOOSE stem `x` of `x_max_fp32`
    matches only a row whose target is the threshold's value, because `x_max_bf16` governs a
    different row with the same name."""
    exact, loose = {threshold}, set()
    for word in ("_max", "_min"):
        if threshold.endswith(word):
            exact.add(threshold[: -len(word)])
        head, sep, tail = threshold.partition(word + "_")
        if sep:
            exact.add(f"{head}_{tail}")
            loose.add(head)
    return exact, loose - exact


def _same_value(a: Any, b: Any) -> bool:
    numeric = (int, float)
    return isinstance(a, numeric) and isinstance(b, numeric) and float(a) == float(b)


def _row_facts(path: Path, report: dict[str, Any], m: dict[str, Any], repo: Path) -> dict:
    prov = report.get("provenance", {})
    return {"report": str(path.relative_to(repo)), "report_status": report.get("status"),
            "report_generated_at": prov.get("generated_at"), "key": m.get("key"),
            "verdict": m.get("verdict"), "measured": m.get("measured"),
            "target": m.get("target"), "tol": m.get("tol")}


def gate_measurement(ctx: sc.Context, value: str) -> dict[str, Any]:
    """The measurement row a `@gate` threshold governs, from its stage's committed report, or
    `{}` when no row matches."""
    stage, _, rest = value.partition(".")
    exact, loose = _stems(rest.rsplit(".", 1)[-1])
    want: Any = ctx.gates
    for part in value.split("."):
        want = want.get(part) if isinstance(want, dict) else None
    for path in sorted((ctx.repo / "reports").glob(f"{stage}-*.json")):
        report = json.loads(path.read_text(encoding="utf-8"))
        for m in report.get("measurements", []):
            key = str(m.get("key", ""))
            names = {key.rsplit(".", 1)[-1], key.replace(".", "_")}
            if names & exact or (names & loose and _same_value(m.get("target"), want)):
                return _row_facts(path, report, m, ctx.repo)
    return {}


def measured_row(ctx: sc.Context, value: str) -> dict[str, Any]:
    rel, _, key = value.partition("::")
    path = ctx.repo / rel
    if not path.is_file():
        return {}
    report = json.loads(path.read_text(encoding="utf-8"))
    for m in report.get("measurements", []):
        if m.get("key") == key:
            return _row_facts(path, report, m, ctx.repo)
    return {}


def _verdict_state(verdict: Any) -> str:
    if verdict in ("pass", "report-only"):
        return "pass"
    return "fail" if verdict == "fail" else "not-run"


def clause_evidence(d: sc.Decl, ctx: sc.Context, spec: sc.Spec,
                    tests: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """One row per evidence tag, each with a kind and a state. Every tag is re-resolved first: a
    citation that no longer resolves is `missing`, whatever its kind."""
    rows: list[dict[str, Any]] = []
    for tag, value in d.tags:
        if tag in NOT_EVIDENCE:
            continue
        row: dict[str, Any] = {"tag": tag, "value": value}
        why = sc._resolve(ctx, tag, value, d, spec)
        if tag == "enforced" and value.startswith("tests/"):
            row.update(kind="test", **(tests.get(_nodeid(value)) or {"state": "missing"}))
            if why:
                row.update(state="missing", reason=why)
        elif why and tag != "order":
            row.update(kind="citation", state="missing", reason=why)
        elif tag == "enforced":
            row.update(kind="code", state="exists")
        elif tag == "gate":
            m = gate_measurement(ctx, value)
            row.update(kind="gate", state=_verdict_state(m["verdict"]) if m else "threshold", **m)
        elif tag == "measured":
            m = measured_row(ctx, value)
            row.update(kind="measurement", state=_verdict_state(m.get("verdict")), **m)
        elif tag == "order":
            row.update(kind="order", state="fail" if why else "pass",
                       **({"reason": why} if why else {}))
        elif tag == "violated":
            row.update(kind="finding", state="open")
        elif tag == "prose":
            row.update(kind="prose", state="prose")
        elif tag in ("upstream", "branch", "planned"):
            row.update(kind="external", state=tag)
        else:                                    # gap, see, risk: cross-references
            row.update(kind="reference", state="reference")
        rows.append(row)
    return rows


def clause_level(rows: list[dict[str, Any]]) -> str:
    """The clause's level from its evidence rows. The first rule that applies wins."""
    ks = [(r["kind"], r["state"]) for r in rows]
    if any(s in ("fail", "missing") for _, s in ks):
        return "failing"
    if any(k == "finding" for k, _ in ks) or any(s == "gap" for _, s in ks):
        return "violated"
    executable = [s for k, s in ks if k in EXECUTABLE and s != "threshold"]
    if executable:
        if all(s == "pass" for s in executable):
            return "certified"
        return "partial" if "pass" in executable else "not-run"
    if any(k == "external" for k, _ in ks) and not any(k in ("code", "prose") for k, _ in ks):
        return "not-in-tree"
    return "unchecked"


# ══ certify ═══════════════════════════════════════════════════════════════════════════════════════
def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_evidence(nodeids: list[str], tiers: str) -> dict[str, Any]:
    """Run the cited tests and the spec's own tests in ONE pytest session, and return the raw
    evidence log that session wrote. Lean is reached only through the suite's M1 fixtures."""
    before = set(RAW.glob("*.json")) if RAW.is_dir() else set()
    env = {**os.environ, "SCMD_TIERS": tiers, "PYTHONNOUSERSITE": "1"}
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *SPEC_TESTS, *nodeids]
    proc = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True, timeout=3600)
    ours = []
    for p in set(RAW.glob("*.json")) - before:
        raw = json.loads(p.read_text(encoding="utf-8"))
        if SPEC_TESTS[0] in raw.get("pytest_argv", []):
            ours.append((p.stat().st_mtime, p, raw))
    if not ours:
        tail = "\n".join((proc.stdout + proc.stderr).splitlines()[-25:])
        raise RuntimeError(f"pytest wrote no raw evidence log for this run; its output ends:\n{tail}")
    _, path, raw = max(ours, key=lambda t: t[0])
    raw["_path"] = str(path.relative_to(REPO))
    raw["_summary"] = next((ln.strip("= ") for ln in reversed(proc.stdout.splitlines())
                            if re.search(r"\d+ (passed|failed|error)", ln)), "")
    return raw


def _suite_counts(raw: dict[str, Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for r in raw.get("results", []):
        if r["nodeid"].split("::", 1)[0] in SPEC_TESTS:
            key = "xfailed" if r.get("xfail") and r["outcome"] == "skipped" else r["outcome"]
            counts[key] = counts.get(key, 0) + 1
    for n in raw.get("not_run", []):
        if n["nodeid"].split("::", 1)[0] in SPEC_TESTS:
            counts["not run"] = counts.get("not run", 0) + 1
    return dict(sorted(counts.items()))


def build_record(spec: sc.Spec, ctx: sc.Context, raw: dict[str, Any], *, tiers: str,
                 host: str) -> dict[str, Any]:
    nodeids = list(cited_tests(spec))
    outcomes = fold_outcomes(raw, nodeids + list(LEAN_AUDIT.values()))
    clauses = {}
    for d in spec.clauses:
        rows = clause_evidence(d, ctx, spec, outcomes)
        clauses[d.clause] = {"level": clause_level(rows), "decl": d.full, "evidence": rows}
    audit = {k: outcomes[v]["state"] for k, v in LEAN_AUDIT.items()}
    states = set(audit.values())
    theorems = ("proved" if states == {"pass"} else "not-run" if states <= {"not-run", "skipped"}
                else "unproved")
    return {
        "schema": RECORD_SCHEMA,
        "certified_at": raw.get("started_at"),
        "host": host,
        "git": {"sha": raw.get("git_sha"), "dirty": raw.get("git_dirty")},
        "inputs": {"spec_sha256": _sha(sc.SPEC), "doc_sha256": _sha(sc.DOC)},
        "tiers": {"selected": tiers.split(","), "executed": raw.get("tiers_executed", [])},
        "pytest": {"raw_log": raw.get("_path"), "exitstatus": raw.get("exitstatus"),
                   "duration_s": raw.get("duration_s"), "summary": raw.get("_summary", ""),
                   "spec_suite": _suite_counts(raw)},
        "static": {"problems": sc.problems(ctx=ctx), "stale_findings": sc.stale_findings(ctx)},
        "theorems": {"state": theorems, "count": len(spec.theorems), "audit": audit},
        "tests": {nid: outcomes[nid] for nid in nodeids},
        "clauses": clauses,
    }


def write_record(record: dict[str, Any], path: Path = RECORD) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=1, sort_keys=True, ensure_ascii=False) + "\n",
                    encoding="utf-8")


def load_record(path: Path = RECORD) -> dict[str, Any] | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


# ══ render ════════════════════════════════════════════════════════════════════════════════════════
def _e(s: Any) -> str:
    return html.escape("" if s is None else str(s), quote=True)


def _inline(md: str) -> str:
    """The doc's inline markdown, escaped: `code` and **bold** only."""
    out = _e(md).replace("\\|", "|")
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)


def _mark(level: str) -> str:
    return f'<span class="mark lv-{level}" aria-hidden="true">{LEVEL_ICON[level]}</span>'


def _badge(level: str) -> str:
    return f'<span class="badge">{_mark(level)}{_e(LEVEL_LABEL[level])}</span>'


STATE_LABEL = {"pass": "✓ pass", "fail": "✕ fail", "missing": "✕ does not resolve",
               "gap": "▲ known gap", "open": "▲ open finding", "not-run": "◌ not run",
               "skipped": "◌ skipped", "exists": "○ code exists", "prose": "○ prose",
               "threshold": "○ no measurement row", "upstream": "– other repository",
               "branch": "– other branch", "planned": "– planned", "reference": "· reference"}


def _finding_cells(row_md: str) -> list[str]:
    """A findings-register row's cells: id, area, finding, evidence, checked, routing."""
    return [c.strip() for c in re.split(r"(?<!\\)\|", row_md.strip().strip("|"))]


def _finding_text(row_md: str) -> str:
    cells = _finding_cells(row_md)
    return cells[2] if len(cells) > 2 else row_md


def _evidence_detail(row: dict[str, Any], findings: dict[str, str]) -> str:
    kind = row["kind"]
    if kind == "test":
        bits = [f"tier {row['tier']}"] if row.get("tier") else []
        if row.get("cases", 1) > 1:
            bits.append(f"{row['cases']} cases")
        bits += [str(row[k]) for k in ("gap", "reason") if row.get(k)]
        return _e(" · ".join(bits))
    if kind in ("gate", "measurement") and row.get("key"):
        tol = row.get("tol")
        bound = "report-only" if tol in (None, "report-only") else f"{tol} {row.get('target')}"
        return (f"<code>{_e(row['key'])}</code> = {_e(row.get('measured'))} "
                f"(bound {_e(bound)}, verdict {_e(row.get('verdict'))}) in "
                f"<code>{_e(row.get('report'))}</code>, a {_e(row.get('report_status'))} report "
                f"generated {_e((row.get('report_generated_at') or '')[:10])}")
    if kind == "gate":
        return "the pre-registered threshold exists; its stage report has no row for it"
    if row["tag"] in ("violated", "see") and row["value"] in findings:
        return _inline(_finding_text(findings[row["value"]]))
    return _e(row.get("reason", ""))


def _clause_summary(rows: list[dict[str, Any]]) -> str:
    bad = [r for r in rows if r["state"] in ("fail", "missing")]
    if bad:
        return f"{len(bad)} failing: {bad[0]['value']}"
    ex = [r for r in rows if r["kind"] in EXECUTABLE and r["state"] != "threshold"]
    head = (f"{sum(r['state'] == 'pass' for r in ex)} of {len(ex)} checks pass" if ex
            else "no executable evidence")
    open_ = [r["value"] for r in rows if r["kind"] == "finding"]
    open_ += [r["gap"] for r in rows if r["state"] == "gap" and r.get("gap")]
    return head + (f" · open: {', '.join(open_)}" if open_ else "")


_CSS = """
.viz-root{color-scheme:light;--surface-1:#fcfcfb;--page:#f9f9f7;--ink-1:#0b0b0b;--ink-2:#52514e;
--ink-3:#898781;--grid:#e1e0d9;--axis:#c3c2b7;--ring:rgba(11,11,11,.10);--wash:rgba(11,11,11,.04);
--good:#0ca30c;--warning:#fab219;--serious:#ec835a;--critical:#d03b3b;--neutral:#898781;
--light:#c3c2b7;--quiet:#e1e0d9}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{
color-scheme:dark;--surface-1:#1a1a19;--page:#0d0d0d;--ink-1:#ffffff;--ink-2:#c3c2b7;
--ink-3:#898781;--grid:#2c2c2a;--axis:#383835;--ring:rgba(255,255,255,.10);
--wash:rgba(255,255,255,.05);--light:#52514e;--quiet:#383835}}
:root[data-theme="dark"] .viz-root{color-scheme:dark;--surface-1:#1a1a19;--page:#0d0d0d;
--ink-1:#ffffff;--ink-2:#c3c2b7;--ink-3:#898781;--grid:#2c2c2a;--axis:#383835;
--ring:rgba(255,255,255,.10);--wash:rgba(255,255,255,.05);--light:#52514e;--quiet:#383835}
*{box-sizing:border-box}
body{margin:0}
.viz-root{background:var(--page);color:var(--ink-1);min-height:100vh;padding:24px 32px 48px;
font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}
.wrap{max-width:1440px;margin:0 auto}
h1{font-size:22px;margin:0 0 4px}
h2{font-size:16px;margin:0 0 4px;display:inline}
.sub{color:var(--ink-2);margin:4px 0 0}
.muted{color:var(--ink-3)}
code{font:12px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--ink-2);
overflow-wrap:anywhere}
.card{background:var(--surface-1);border:1px solid var(--ring);border-radius:8px;
padding:16px 20px;margin:16px 0}
.head{display:flex;justify-content:space-between;align-items:flex-start;gap:16px}
.theme{background:none;border:1px solid var(--ring);border-radius:6px;color:var(--ink-2);
padding:4px 10px;cursor:pointer;font:inherit;white-space:nowrap}
.meta{display:grid;grid-template-columns:max-content 1fr;gap:3px 16px;color:var(--ink-2)}
.meta span:nth-child(odd){color:var(--ink-3)}
.note{margin:12px 0 0;color:var(--ink-1)}
.kpis{display:flex;flex-wrap:wrap;gap:12px;margin:16px 0}
.tile{background:var(--surface-1);border:1px solid var(--ring);border-radius:8px;
padding:10px 14px;min-width:128px}
.tile .label{color:var(--ink-2);font-size:12px}
.tile .value{font-size:24px;font-weight:600;font-variant-numeric:tabular-nums}
.tile .of{font-size:14px;font-weight:400;color:var(--ink-2)}
.tile.hero{min-width:240px}
.tile.hero .value{font-size:44px;line-height:1.05}
.badge{display:inline-flex;align-items:center;gap:6px;white-space:nowrap}
.mark{display:inline-flex;flex:none;width:16px;height:16px;border-radius:50%;align-items:center;
justify-content:center;font-size:10px;font-weight:700;line-height:1;color:#fff}
.lv-certified{background:var(--good)}
.lv-partial{background:var(--warning);color:#0b0b0b}
.lv-not-run{background:var(--neutral)}
.lv-unchecked{background:var(--light);color:var(--ink-1)}
.lv-not-in-tree{background:var(--quiet);color:var(--ink-2)}
.lv-uncertified{background:var(--surface-1);box-shadow:inset 0 0 0 1.5px var(--neutral);
color:var(--ink-2)}
.lv-violated{background:var(--serious);color:#0b0b0b}
.lv-failing{background:var(--critical)}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;margin:10px 0 14px;color:var(--ink-2)}
.chart{display:grid;grid-template-columns:max-content 1fr max-content;gap:8px 14px;
align-items:center}
.chart .name{color:var(--ink-2);white-space:nowrap}
.chart .name b{color:var(--ink-1);font-weight:600;display:inline-block;width:3.2em}
.track{display:flex;gap:2px;height:18px;border-left:1px solid var(--axis)}
.seg{height:18px;min-width:3px;outline:none;cursor:pointer}
.seg:last-child{border-radius:0 4px 4px 0}
.seg.lv-not-in-tree{background:repeating-linear-gradient(135deg,var(--neutral) 0 1.5px,
var(--quiet) 1.5px 5px)}
.seg:hover,.seg:focus-visible{box-shadow:0 0 0 2px var(--surface-1),0 0 0 3.5px var(--ink-2)}
.chart .n{color:var(--ink-2);font-variant-numeric:tabular-nums;display:flex;gap:10px;
align-items:center;white-space:nowrap}
.chart .n b{color:var(--ink-1);min-width:2ch;text-align:right}
.tip{position:fixed;pointer-events:none;background:var(--surface-1);color:var(--ink-1);
border:1px solid var(--ring);border-radius:6px;padding:6px 10px;font-size:12px;display:none;
box-shadow:0 2px 8px rgba(0,0,0,.14);z-index:10}
.tip b{font-size:14px;margin-right:4px}
details.tv{margin-top:14px;color:var(--ink-2)}
summary{cursor:pointer}
details.card>summary{list-style:none}
details.card>summary::-webkit-details-marker{display:none}
details.card>summary::before{content:"▸ ";color:var(--ink-3)}
details.card[open]>summary::before{content:"▾ "}
table{border-collapse:collapse;width:100%;margin-top:8px}
th,td{text-align:left;vertical-align:top;padding:6px 8px;border-bottom:1px solid var(--grid)}
th{color:var(--ink-2);font-weight:600;font-size:12px}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
tbody tr:hover td{background:var(--wash)}
tr:target td{background:var(--wash);box-shadow:inset 0 -1px 0 var(--ink-3)}
.filters{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:12px 0 4px}
.filters select,.filters input{font:inherit;color:var(--ink-1);background:var(--surface-1);
border:1px solid var(--ring);border-radius:6px;padding:5px 8px}
.filters input{min-width:280px}
.fixed{table-layout:fixed}
.fixed td{overflow-wrap:anywhere}
.ev summary{color:var(--ink-2)}
.ev ul{margin:6px 0 0;padding:0;list-style:none}
.ev li{margin:6px 0;display:grid;grid-template-columns:9.5em 1fr;gap:0 8px}
.ev .st{color:var(--ink-1);white-space:nowrap}
.ev .muted{grid-column:2}
.id code{overflow-wrap:anywhere}
a{color:inherit}
a:hover{text-decoration:underline}
dl.defs{display:grid;grid-template-columns:max-content 1fr;gap:6px 16px;margin:10px 0 0}
dl.defs dd{margin:0;color:var(--ink-2)}
"""

_JS = """
(function(){
  var root=document.documentElement,btn=document.getElementById('theme');
  function dark(){var t=root.getAttribute('data-theme');
    return t==='dark'||(!t&&matchMedia('(prefers-color-scheme: dark)').matches);}
  function label(){btn.textContent=dark()?'light theme':'dark theme';}
  btn.addEventListener('click',function(){root.setAttribute('data-theme',dark()?'light':'dark');
    label();});
  label();
  var tip=document.getElementById('tip');
  function show(el,x,y){tip.textContent='';var b=document.createElement('b');
    b.textContent=el.getAttribute('data-n');tip.appendChild(b);
    tip.appendChild(document.createTextNode(el.getAttribute('data-level')+' · '+
      el.getAttribute('data-area')));
    tip.style.display='block';tip.style.left=(x+12)+'px';tip.style.top=(y+14)+'px';}
  function hide(){tip.style.display='none';}
  var rows=Array.prototype.slice.call(document.querySelectorAll('#clause-table tbody tr'));
  var fl=document.getElementById('f-level'),fa=document.getElementById('f-area'),
      ft=document.getElementById('f-text'),fc=document.getElementById('f-count');
  function apply(){var lv=fl.value,ar=fa.value,q=ft.value.toLowerCase(),n=0;
    rows.forEach(function(r){var ok=(!lv||r.getAttribute('data-level')===lv)&&
      (!ar||r.getAttribute('data-area')===ar)&&(!q||r.textContent.toLowerCase().indexOf(q)>=0);
      r.style.display=ok?'':'none';if(ok)n++;});
    fc.textContent=n+' of '+rows.length+' clauses';}
  document.querySelectorAll('.seg').forEach(function(s){
    s.addEventListener('pointermove',function(e){show(s,e.clientX,e.clientY);});
    s.addEventListener('pointerleave',hide);
    s.addEventListener('focus',function(){var r=s.getBoundingClientRect();show(s,r.left,r.bottom);});
    s.addEventListener('blur',hide);
    function pick(){fl.value=s.getAttribute('data-lv');fa.value=s.getAttribute('data-ar');
      ft.value='';apply();document.getElementById('clauses').scrollIntoView({behavior:'smooth'});}
    s.addEventListener('click',pick);
    s.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();pick();}});
  });
  [fl,fa].forEach(function(el){el.addEventListener('change',apply);});
  ft.addEventListener('input',apply);
  function reveal(){var id=decodeURIComponent(location.hash.slice(1));if(!id)return;
    var el=document.getElementById(id);if(!el)return;
    if(el.style.display==='none'){fl.value='';fa.value='';ft.value='';apply();}
    var d=el.closest('details');if(d)d.open=true;el.scrollIntoView();}
  window.addEventListener('hashchange',reveal);
  apply();reveal();
})();
"""


def render(spec: sc.Spec, ctx: sc.Context, record: dict[str, Any] | None) -> str:
    """The dashboard, from the spec as it is now, the doc's findings register and the last
    certification record. It reads no clock and no environment."""
    record = record or {}
    findings = ctx.findings
    clauses = sorted(spec.clauses,
                     key=lambda d: (sc.AREAS.index(d.clause.split(".")[1]), d.clause))
    rec = record.get("clauses", {})
    level_of = {d.clause: rec.get(d.clause, {}).get("level", "uncertified") for d in clauses}
    counts = {lv: sum(v == lv for v in level_of.values()) for lv in LEVELS}
    total = len(clauses)
    inputs = record.get("inputs", {})
    spec_moved = bool(inputs) and inputs.get("spec_sha256") != _sha(sc.SPEC)
    doc_moved = bool(inputs) and inputs.get("doc_sha256") != _sha(sc.DOC)
    removed = sorted(set(rec) - set(level_of))
    cites: dict[str, list[str]] = {}
    for d in clauses:
        for tag, value in d.tags:
            if tag in ("violated", "see"):
                cites.setdefault(value, []).append(d.clause)
    stale = {m.group(0) for s in record.get("static", {}).get("stale_findings", [])
             if (m := re.match(r"CF-\d{2}", s))}
    thm = record.get("theorems", {})
    tests = record.get("tests", {})
    by_test = cited_tests(spec)

    parts: list[str] = []
    add = parts.append
    add('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>SCMD module contracts: certification</title>'
        f'<style>{_CSS}</style></head><body><div class="viz-root"><div class="wrap">')

    # ── header ───────────────────────────────────────────────────────────────────────────────────
    add('<div class="head"><div><h1>SCMD module contracts: certification</h1>'
        '<p class="sub">Every clause of <code>spec/SCMDContracts.lean</code>, and whether the '
        'evidence it cites still holds. The prose is <code>doc/module-contracts.md</code>. This '
        'page is generated by <code>make contracts-dashboard</code>; re-certify with '
        '<code>make certify-contracts</code>. Do not edit it by hand.</p></div>'
        '<button class="theme" id="theme" type="button">dark theme</button></div>')

    add('<div class="card"><div class="meta">')
    if record:
        git = record.get("git", {})
        tiers = record.get("tiers", {})
        py = record.get("pytest", {})
        suite = ", ".join(f"{v} {k}" for k, v in py.get("spec_suite", {}).items())
        probs = record.get("static", {}).get("problems", [])
        meta = [
            ("certified", f"{_e(record.get('certified_at'))} on <code>{_e(record.get('host'))}"
                          "</code>"),
            ("commit", f"<code>{_e((git.get('sha') or '')[:12])}</code>"
                       + (", with uncommitted changes" if git.get("dirty") else ", clean tree")),
            ("tiers", f"ran {_e(', '.join(tiers.get('executed', [])) or 'none')} "
                      f'<span class="muted">(selected {_e(", ".join(tiers.get("selected", [])))}'
                      ")</span>"),
            ("pytest", f"{_e(py.get('summary') or '—')} "
                       f'<span class="muted">(exit {_e(py.get("exitstatus"))}; the spec\'s own '
                       f"suite: {_e(suite or '—')})</span>"),
            ("citations", "every tag resolves" if not probs
             else f"{len(probs)} do not resolve: {_e(probs[0])}"),
            ("theorems", f"{_e(thm.get('state'))}, {_e(thm.get('count'))} audited"),
        ]
    else:
        meta = [("certified", "never: run <code>make certify-contracts</code>")]
    for k, v in meta:
        add(f"<span>{_e(k)}</span><span>{v}</span>")
    add("</div>")
    if spec_moved or doc_moved:
        moved = " and ".join(n for n, m in (("the spec", spec_moved), ("the doc", doc_moved)) if m)
        add(f'<p class="note">{_badge("partial")} {moved.capitalize()} changed after this '
            'certification. Levels are as certified; clauses added since read '
            '<em>uncertified</em>. Re-run <code>make certify-contracts</code>.</p>')
    if removed:
        add(f'<p class="note muted">Certified clauses that are no longer in the spec: '
            f'{_e(", ".join(removed))}.</p>')
    add("</div>")

    # ── KPIs ─────────────────────────────────────────────────────────────────────────────────────
    n_tests = len(by_test)
    n_pass = sum(tests.get(t, {}).get("state") == "pass" for t in by_test)
    add('<div class="kpis">')
    add(f'<div class="tile hero"><div class="label">Clauses certified</div><div class="value">'
        f'{counts["certified"]}<span class="of"> of {total}</span></div></div>')
    for lv in ("violated", "failing", "partial", "not-run", "unchecked", "not-in-tree",
               "uncertified"):
        if counts[lv] or lv in ("violated", "failing"):
            add(f'<div class="tile"><div class="label">{_badge(lv)}</div>'
                f'<div class="value">{counts[lv]}</div></div>')
    proved = thm.get("count", 0) if thm.get("state") == "proved" else 0
    add(f'<div class="tile"><div class="label">Theorems proved</div><div class="value">{proved}'
        f'<span class="of"> of {len(spec.theorems)}</span></div></div>')
    add(f'<div class="tile"><div class="label">Cited tests passing</div><div class="value">'
        f'{n_pass}<span class="of"> of {n_tests}</span></div></div>')
    add(f'<div class="tile"><div class="label">Findings open</div><div class="value">'
        f'{len(findings) - len(stale)}</div></div>')
    add("</div>")

    # ── chart: clauses per module area, by level ─────────────────────────────────────────────────
    add('<div class="card"><h2>Certification by module</h2><p class="sub">Clauses per area, '
        'stacked by level from the baseline. Hover a segment for its count; click it to list its '
        'clauses below.</p>')
    add('<div class="legend">' + "".join(
        f'<span title="{_e(LEVEL_MEANING[lv])}">{_badge(lv)}</span>'
        for lv in LEVELS if counts[lv]) + "</div>")
    by_area = {a: [level_of[d.clause] for d in clauses if d.clause.split(".")[1] == a]
               for a in sc.AREAS}
    widest = max((len(v) for v in by_area.values()), default=1)
    add('<div class="chart" role="img" aria-label="Clause counts per module area, by level; '
        'the table view below carries the same numbers">')
    for area, levels in by_area.items():
        if not levels:
            continue
        add(f'<div class="name"><b>{area}</b>{_e(AREA_LABEL[area])}</div><div class="track">')
        for lv in LEVELS:
            c = levels.count(lv)
            if c:
                add(f'<div class="seg lv-{lv}" tabindex="0" role="button" '
                    f'style="width:calc({100 * c / widest:.4f}% - 2px)" data-n="{c}" '
                    f'data-level="{_e(LEVEL_LABEL[lv])}" data-lv="{lv}" '
                    f'data-area="{_e(AREA_LABEL[area])}" data-ar="{area}" '
                    f'aria-label="{area}: {c} {_e(LEVEL_LABEL[lv])}"></div>')
        flags = "".join(f'<span class="badge">{_mark(lv)}{levels.count(lv)}</span>'
                        for lv in ("violated", "failing") if levels.count(lv))
        add(f'</div><div class="n"><b>{len(levels)}</b>{flags}</div>')
    add("</div>")
    add('<details class="tv"><summary>Table view</summary><table><thead><tr><th>area</th>'
        + "".join(f'<th class="num">{_e(LEVEL_LABEL[lv])}</th>' for lv in LEVELS)
        + '<th class="num">total</th></tr></thead><tbody>')
    for area, levels in by_area.items():
        if levels:
            add(f"<tr><td>{area} · {_e(AREA_LABEL[area])}</td>"
                + "".join(f'<td class="num">{levels.count(lv)}</td>' for lv in LEVELS)
                + f'<td class="num">{len(levels)}</td></tr>')
    add('<tr><td><b>all</b></td>' + "".join(f'<td class="num"><b>{counts[lv]}</b></td>'
                                             for lv in LEVELS)
        + f'<td class="num"><b>{total}</b></td></tr>')
    add("</tbody></table></details></div>")

    # ── clauses ──────────────────────────────────────────────────────────────────────────────────
    add('<div class="card" id="clauses"><h2>Clauses</h2><div class="filters">'
        '<select id="f-level" aria-label="Filter by level"><option value="">every level</option>'
        + "".join(f'<option value="{lv}">{_e(LEVEL_LABEL[lv])}</option>' for lv in LEVELS)
        + '</select><select id="f-area" aria-label="Filter by area">'
        '<option value="">every area</option>'
        + "".join(f'<option value="{a}">{a} · {_e(AREA_LABEL[a])}</option>' for a in sc.AREAS)
        + '</select><input id="f-text" type="search" aria-label="Search the clauses" '
        'placeholder="search: id, statement, evidence, CF-NN"><span id="f-count" class="muted">'
        "</span></div>")
    add('<table id="clause-table" class="fixed"><colgroup><col style="width:124px">'
        '<col style="width:270px"><col style="width:38%"><col></colgroup><thead><tr>'
        "<th>level</th><th>clause</th><th>statement</th><th>evidence</th></tr></thead><tbody>")
    for d in clauses:
        lv = level_of[d.clause]
        rows = rec.get(d.clause, {}).get("evidence") or [
            {"tag": t, "value": v, "kind": "reference", "state": "reference"}
            for t, v in d.tags if t not in NOT_EVIDENCE]
        summary = _clause_summary(rows) if d.clause in rec else "not certified yet"
        items = []
        for r in rows:
            detail = _evidence_detail(r, findings)
            value = (f'<a href="#{_e(r["value"])}">{_e(r["value"])}</a>'
                     if r["tag"] in ("violated", "see") else _e(r["value"]))
            items.append(f'<li><span class="st">{_e(STATE_LABEL.get(r["state"], r["state"]))}'
                         f'</span><span><code>@{_e(r["tag"])} {value}</code></span>'
                         + (f'<span class="muted">{detail}</span>' if detail else "")
                         + "</li>")
        add(f'<tr id="{_e(d.clause)}" data-level="{lv}" data-area="{d.clause.split(".")[1]}">'
            f"<td>{_badge(lv)}</td>"
            f'<td class="id"><b>{_e(d.clause)}</b><br><code>{_e(d.full)}</code></td>'
            f'<td class="stmt">{_inline(d.statement)}</td>'
            f'<td><details class="ev"><summary>{_e(summary)}</summary><ul>{"".join(items)}'
            "</ul></details></td></tr>")
    add("</tbody></table></div>")

    # ── findings ─────────────────────────────────────────────────────────────────────────────────
    add(f'<details class="card" id="findings" open><summary><h2>Findings</h2> '
        f'<span class="muted">{len(findings)} recorded, {len(stale)} appear fixed</span>'
        '</summary><p class="sub">From <code>doc/module-contracts.md</code> §6. Each is recorded, '
        'not fixed; routing it is the maintainer\'s call.</p><table class="fixed"><colgroup>'
        '<col style="width:84px"><col style="width:76px"><col style="width:34%">'
        '<col style="width:22%"><col style="width:112px"><col></colgroup><thead><tr><th>finding</th>'
        "<th>area</th><th>what</th><th>evidence</th><th>clauses</th><th>suggested routing</th>"
        "</tr></thead><tbody>")
    for fid, row_md in findings.items():
        cells = _finding_cells(row_md) + [""] * 6
        refs = " ".join(f'<a href="#{_e(c)}">{_e(c)}</a>' for c in cites.get(fid, [])) or \
            '<span class="muted">(no clause)</span>'
        state = (f'<br>{_badge("partial")} <span class="muted">appears fixed</span>'
                 if fid in stale else "")
        add(f'<tr id="{_e(fid)}"><td class="id"><b>{_e(fid)}</b>{state}</td>'
            f"<td>{_inline(cells[1])}</td><td>{_inline(cells[2])}</td>"
            f"<td>{_inline(cells[3])}"
            + (f' <span class="muted">({_inline(cells[4])})</span>' if cells[4] else "")
            + f"</td><td>{refs}</td><td>{_inline(cells[5])}</td></tr>")
    add("</tbody></table></details>")

    # ── theorems ─────────────────────────────────────────────────────────────────────────────────
    audit = ", ".join(f"{k} {thm['audit'][k]}" for k in LEAN_AUDIT if k in thm.get("audit", {}))
    add(f'<details class="card" id="theorems"><summary><h2>Theorems</h2> '
        f'<span class="muted">{len(spec.theorems)} declared; last audit '
        f'{_e(thm.get("state", "never run"))}</span></summary><p class="sub">The lean tier '
        'elaborates the file through M1 with zero messages, and requires every theorem to rest '
        'only on <code>propext</code>, <code>Classical.choice</code> and <code>Quot.sound</code>'
        + (f" (audit: {_e(audit)})" if audit else "") + '.</p>'
        '<table class="fixed"><colgroup><col style="width:36%"><col style="width:120px"><col>'
        '</colgroup><thead><tr><th>theorem</th><th>serves</th><th>what it says</th></tr></thead>'
        "<tbody>")
    for d in spec.theorems:
        dash = '<span class="muted">—</span>'
        serves = " ".join(f'<a href="#{_e(v)}">{_e(v)}</a>' for v in d.values("serves")) or dash
        head = ' <span class="muted">headline</span>' if d.values("headline") else ""
        add(f'<tr><td class="id"><code>{_e(d.full)}</code>{head}</td><td>{serves}</td>'
            f"<td>{_inline(d.statement) or dash}</td></tr>")
    add("</tbody></table></details>")

    # ── tests ────────────────────────────────────────────────────────────────────────────────────
    add(f'<details class="card" id="tests"><summary><h2>Cited tests</h2> '
        f'<span class="muted">{n_pass} of {n_tests} passing</span></summary><table class="fixed">'
        '<colgroup><col style="width:120px"><col><col style="width:64px"><col style="width:64px">'
        '<col style="width:200px"></colgroup><thead><tr>'
        '<th>outcome</th><th>test</th><th>tier</th><th class="num">cases</th><th>cited by</th>'
        "</tr></thead><tbody>")
    for nid, cited_by in by_test.items():
        o = tests.get(nid) or {}
        state = STATE_LABEL.get(o["state"], o["state"]) if o else "· not certified yet"
        detail = o.get("reason") or o.get("gap") or ""
        refs = " ".join(f'<a href="#{_e(c)}">{_e(c)}</a>' for c in cited_by)
        add(f'<tr><td class="id">{_e(state)}</td><td><code>{_e(nid)}</code>'
            + (f'<br><span class="muted">{_e(detail)}</span>' if detail else "")
            + f'</td><td>{_e(o.get("tier", ""))}</td>'
            f'<td class="num">{_e(o.get("cases", ""))}</td><td>{refs}</td></tr>')
    add("</tbody></table></details>")

    # ── definitions ──────────────────────────────────────────────────────────────────────────────
    add('<div class="card"><h2>What the levels mean</h2><p class="sub">A clause takes the first '
        'level whose rule applies, in this order: failing, violated, certified / partial / not '
        'run, not in tree, unchecked.</p><dl class="defs">'
        + "".join(f"<dt>{_badge(lv)}</dt><dd>{_e(LEVEL_MEANING[lv])}</dd>" for lv in LEVELS)
        + "</dl></div>")
    add(f'<div class="tip" id="tip" role="status"></div></div></div><script>{_JS}</script>'
        "</body></html>\n")
    return "".join(parts)


def rendered() -> str:
    return render(sc.parse(sc.SPEC.read_text(encoding="utf-8")), sc.Context(), load_record())


# ══ CLI ═══════════════════════════════════════════════════════════════════════════════════════════
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("certify", help="run every cited test and the Lean audit; write the record")
    c.add_argument("--tiers", default="unit,cpu,lean",
                   help="SCMD_TIERS for the evidence run (default: unit,cpu,lean)")
    sub.add_parser("render", help="re-render doc/module-contracts.html from the last record")
    sub.add_parser("check", help="exit 1 when the committed page is not the rendered one")
    args = ap.parse_args(argv)
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))

    if args.cmd == "certify":
        spec, ctx = sc.parse(sc.SPEC.read_text(encoding="utf-8")), sc.Context()
        nodeids = list(cited_tests(spec))
        print(f"certifying {len(spec.clauses)} clauses: {len(nodeids)} cited tests and the spec's "
              f"own suite, SCMD_TIERS={args.tiers}", flush=True)
        raw = run_evidence(nodeids, args.tiers)
        record = build_record(spec, ctx, raw, tiers=args.tiers, host=socket.gethostname())
        write_record(record)
        # Render what was written, not what is in memory: the page is a function of the COMMITTED
        # record, and a JSON round trip reorders keys.
        record = load_record()
        PAGE.write_text(render(spec, ctx, record), encoding="utf-8")
        levels = {lv: sum(c["level"] == lv for c in record["clauses"].values()) for lv in LEVELS}
        print(f"wrote {RECORD.relative_to(REPO)} and {PAGE.relative_to(REPO)}")
        print("  " + ", ".join(f"{LEVEL_LABEL[k]} {v}" for k, v in levels.items() if v))
        print(f"  theorems {record['theorems']['state']}; pytest: {record['pytest']['summary']}")
        return 1 if levels["failing"] or record["theorems"]["state"] == "unproved" else 0

    if args.cmd == "render":
        PAGE.write_text(rendered(), encoding="utf-8")
        print(f"wrote {PAGE.relative_to(REPO)}")
        return 0

    fresh, current = rendered(), (PAGE.read_text(encoding="utf-8") if PAGE.is_file() else "")
    record = load_record()
    if record and record.get("inputs", {}).get("spec_sha256") != _sha(sc.SPEC):
        print("note: the spec changed after the last certification; "
              "`make certify-contracts` re-certifies it")
    if fresh != current:
        print("doc/module-contracts.html is stale: run `make contracts-dashboard`")
        return 1
    print("doc/module-contracts.html is current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
