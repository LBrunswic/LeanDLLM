"""`python -m scmd.pm.cli` — the operations read, as text for a terminal and Markdown for the record.

Markdown rather than HTML as the primary output, and the reason is the delivery chain the
maintainer chose: the file committed into the repo is the source of truth, git diff between two
mornings IS the project's evolution history, and the HTML board and the published page are both
rendered from the same text. A dashboard whose only artifact is a running process has no history at
all, which is the failure `reports/` was built to avoid one module along.

Every number here is read from the metric store at the instant of the call, and nothing is cached.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from scmd.common.paths import load_host_config
from scmd.pm.jobs import JobState, JobView, comparisons, fmt_duration, job_views, leases, store
from scmd.train.metrics import utc_stamp

#: Glyphs, not colour. The board is read over ssh, in a terminal, in a Markdown file and on a
#: published page, and only one of those four has reliable colour.
GLYPH = {JobState.RUNNING: "▶", JobState.COMPLETE: "✓", JobState.STALLED: "‼",
         JobState.ENDED_EARLY: "◼", JobState.UNKNOWN: "?"}


def _rows(views: Sequence[JobView]) -> list[list[str]]:
    rows = []
    for v in views:
        pct = f"{v.progress * 100:5.1f}%" if v.progress is not None else "   —  "
        steps = f"{v.step:,}" + (f"/{v.target_steps:,}" if v.target_steps else "")
        eta = v.eta.finish_at or "—"
        rows.append([
            f"{GLYPH.get(v.state, '?')} {v.state.value}", v.run_id, v.arm, pct, steps,
            (f"{v.epoch}" if v.epoch is not None else "—"),
            fmt_duration(v.eta.seconds_remaining), eta,
            fmt_duration(v.heartbeat_age_s),
        ])
    return rows


_HEAD = ["state", "run", "arm", "done", "steps", "ep", "eta", "finishes (UTC)", "hb age"]


def _text_table(head: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    if not rows:
        return "(no runs in the store)"
    w = [max(len(str(h)), *(len(str(r[i])) for r in rows)) for i, h in enumerate(head)]
    out = ["  ".join(str(h).ljust(w[i]) for i, h in enumerate(head)),
           "  ".join("─" * w[i] for i in range(len(head)))]
    out += ["  ".join(str(c).ljust(w[i]) for i, c in enumerate(r)) for r in rows]
    return "\n".join(out)


def _md_table(head: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    if not rows:
        return "_(no runs in the store)_"
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in rows]
    return "\n".join(out)


def _live_first(views: Sequence[JobView]) -> list[JobView]:
    """What is happening now, then what needs a decision, then history — and newest first inside
    each. A board is read top-down under time pressure, and the row that needs an answer must not
    sit below eight three-day-old smoke probes.

    `needs_attention` outranks the state itself, which is how a run that stopped in the last six
    hours rises above one that stopped on Tuesday without the two being different states.
    """
    rank = {JobState.RUNNING: 0, JobState.STALLED: 1, JobState.ENDED_EARLY: 3,
            JobState.COMPLETE: 4, JobState.UNKNOWN: 5}
    # Two passes over a stable sort, because the two keys want opposite directions: newest-first
    # inside a rank that is ascending. One `sorted` would need a negated timestamp to express it.
    newest_first = sorted(views, key=lambda v: v.created_at, reverse=True)
    return sorted(newest_first,
                  key=lambda v: min(rank.get(v.state, 9), 2 if v.needs_attention else 9))


def _detail_lines(views: Sequence[JobView]) -> list[str]:
    out: list[str] = []
    for v in views:
        # Detail for what is live or needs an answer. Three-day-old probes stay in the table above
        # and out of the prose: a report nobody finishes reading has the same value as no report.
        if not (v.state is JobState.RUNNING or v.needs_attention):
            continue
        dis = v.eta.rate_disagreement
        out.append(f"- **{v.run_id}** ({v.arm}/{v.tier}) — {v.eta.basis}")
        out.append(f"  - liveness: `{v.basis.value}`, heartbeat {fmt_duration(v.heartbeat_age_s)} "
                   f"ago, pid {v.pid}")
        out.append(f"  - target: {v.target_steps:,} steps [{v.target_basis.value}]"
                   if v.target_steps else "  - target: unknown [no start event]")
        if v.eta.step_ms and v.eta.lifetime_step_ms:
            out.append(f"  - rate: {v.eta.step_ms:.1f} ms recent vs "
                       f"{v.eta.lifetime_step_ms:.1f} ms lifetime"
                       + (f" (x{dis:.3f})" if dis else ""))
        if v.last_loss is not None:
            out.append(f"  - last loss {v.last_loss:.6g}"
                       + (f", peak VRAM {v.vram_peak_gb:.3f} GB" if v.vram_peak_gb else "")
                       + f", elapsed {fmt_duration(v.elapsed_s)}")
        out.append(f"  - code: `{v.git_sha[:12]}`" + (" **dirty tree**" if v.git_dirty else ""))
    return out


def render_board(views: Sequence[JobView], comps: Sequence[dict], lease_rows: Sequence[dict],
                 *, host: str, markdown: bool) -> str:
    ordered = _live_first(views)
    table = (_md_table if markdown else _text_table)(_HEAD, _rows(ordered))
    h1 = "# " if markdown else ""
    parts = [f"{h1}Job board — {host} — {utc_stamp()}", "", table, ""]

    detail = _detail_lines(ordered)
    if detail:
        parts += [("## " if markdown else "") + "Live and recent detail", "", *detail, ""]

    if comps:
        parts.append(("## " if markdown else "") + "Pre-registered comparisons (R4)")
        parts.append("")
        crows = [[c["name"], c["metric"], c["verdict"], c["declared_at"],
                  c.get("decided_at") or "—"] for c in comps]
        chead = ["rule", "metric", "verdict", "declared (UTC)", "decided"]
        parts += [(_md_table if markdown else _text_table)(chead, crows), ""]

    held = [x for x in lease_rows if not x.get("released_at")]
    if held:
        parts.append(("## " if markdown else "") + "GPU lease")
        parts.append("")
        for x in held:
            parts.append(f"- `{x['gpu_key']}` held by run `{x.get('run_id') or '—'}` "
                         f"(pid {x.get('pid')}, since {x.get('acquired_at')})")
        parts.append("")

    # The disclosure that keeps the board honest. It is printed every time, not on anomaly, because
    # a caveat that appears only when it bites is a caveat nobody has read when it bites.
    parts += [
        ("## " if markdown else "") + "How these states were decided", "",
        "`status` and `finished_at` are **not read**. No scmd systemd unit exists on node1, so "
        "`ExecStopPost=finalize` has never run: `finished_at` is NULL for every run ever recorded "
        "and `status` reads `running` for all of them, completed and dead alike "
        "(`WORK_REVIEW` WR-71). Liveness here is heartbeat age plus, on-host only, a PID check; "
        "completion is the run reaching the `total_steps` its own `start` event declared.",
        "",
        "A run short of target with a stale heartbeat is reported `ended_early`, and there is no "
        "`dead` state at all: `scmd.train.run --steps N` overrides the target at launch and is "
        "recorded nowhere, so a gone process is equally consistent with a clean early stop and "
        "with `Xid 79`. The three S16 smoke runs are the live example — 60,280 steps of a declared "
        "301,400, each having done exactly what it was asked.",
    ]
    return "\n".join(parts) + "\n"


def cmd_jobs(args: argparse.Namespace) -> int:
    cfg = load_host_config(args.host or None)
    db = Path(args.db) if args.db else cfg.metrics_db
    same = (not args.db) or args.same_host
    with store(db) as conn:
        views = job_views(conn, same_host=same, host=cfg.name)
        comps = comparisons(conn)
        lease_rows = leases(conn)
    text = render_board(views, list(comps), list(lease_rows), host=cfg.name,
                        markdown=args.markdown)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        print(text)
    attention = [v for v in views if v.needs_attention]
    if attention and args.strict:
        print(f"{len(attention)} run(s) need attention: "
              + ", ".join(v.run_id for v in attention), file=sys.stderr)
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m scmd.pm.cli", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="", help="host config name; default: this machine")
    ap.add_argument("--db", default="", help="metric store path (default: the host's)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    jb = sub.add_parser("jobs", help="the job board: liveness and ETA for every run")
    jb.add_argument("--markdown", action="store_true")
    jb.add_argument("--out", default="", help="write here instead of stdout")
    jb.add_argument("--same-host", action="store_true",
                    help="check PIDs even with an explicit --db (default: only without one)")
    jb.add_argument("--strict", action="store_true",
                    help="exit 1 if any run is stalled or dead — for a cron alert")
    jb.set_defaults(fn=cmd_jobs)
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    return int(args.fn(args))


if __name__ == "__main__":
    raise SystemExit(main())
