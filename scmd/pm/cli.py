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
from typing import Any

from scmd.common.paths import load_host_config
from scmd.pm.jobs import JobState, JobView, comparisons, fmt_duration, job_views, leases, store
from scmd.pm.registers import Portfolio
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


def render_status(p: Portfolio, *, markdown: bool) -> str:
    """The project roll-up: what is red, what is owed, what is still live.

    Ordered by what a reader can act on, not by where the data lives. Red stages first because a
    red stage names a failing row; the work-ahead block last because it is the only section that
    is about a future rather than a state.
    """
    h1, h2 = ("# ", "## ") if markdown else ("", "")
    tbl = _md_table if markdown else _text_table
    out = [f"{h1}Project status — {utc_stamp()}", ""]

    green = [s for s in p.stages if s.status.lower() == "green"]
    out += [
        # Every count below is a property of THIS checkout, so the checkout is named before them.
        # node1 read 48 issues against the laptop's 56 on the day this was written, purely because
        # its tree was six commits behind; both were right, and the comparison was not.
        f"_{p.provenance}_" if markdown else p.provenance,
        "",
        f"{len(p.stages)} stages committed · {len(green)} green · {len(p.red_stages)} RED · "
        f"{len(p.failing_measurements)} failing measurement row(s)",
        f"{len(p.live_issues)} live issues of {len(p.issues)} · "
        f"{len(p.open_findings)} open audit findings of {len(p.findings)}",
        "",
    ]

    if p.red_stages:
        out += [f"{h2}Red stages, and the row each is red on", ""]
        rows = []
        for s in p.red_stages:
            for m in s.failing:
                rows.append([s.stage, s.module, m.key, _fmt(m.measured), f"{m.tol} {_fmt(m.target)}"])
            if not s.failing:
                rows.append([s.stage, s.module, "—", "—", "; ".join(s.status_reasons)[:60] or "—"])
        out += [tbl(["stage", "module", "row", "measured", "bound"], rows), ""]

    live_major = [i for i in p.live_issues if i.is_major]
    if live_major:
        out += [f"{h2}Live issues, major", ""]
        out += [tbl(["id", "sev", "state", "stage", "one line"],
                    [[i.id, i.severity, i.state, i.stage, _one_line(i.summary)]
                     for i in live_major]), ""]

    if p.open_findings:
        out += [f"{h2}Open audit findings", ""]
        out += [tbl(["id", "sev", "stage", "one line"],
                    [[f.id, f.severity, f.stage, f.one_line[:88]] for f in p.open_findings]), ""]

    moved = [i for i in p.issues if i.moved]
    if moved:
        out += [f"{h2}Issues whose state moved after a ledger froze", ""]
        out.append("A stage's ledger is committed with its report and never edited, so a gap that "
                   "moves later reads one way in the old ledger and another in the new. The later "
                   "stage wins; both are shown.")
        out.append("")
        out += [tbl(["id", "now", "from"],
                    [[i.id, f"{i.state} ({i.ledger})",
                      "; ".join(f"{s} ({lg})" for lg, s in i.history)] for i in moved]), ""]

    if p.unmeasured:
        out += [f"{h2}Required measurements with no row in their stage's report", ""]
        out += [tbl(["stage", "key"], [list(x) for x in p.unmeasured]), ""]

    if p.unreported:
        out += [f"{h2}Gated stages with no report — the work ahead", ""]
        out += [tbl(["stage", "title", "required measurements"],
                    [[c.stage, c.title[:52], ", ".join(c.required_measurements) or "—"]
                     for c in p.unreported]), ""]

    out += [
        f"{h2}Where these come from", "",
        "Stage status and every measurement row are read from `reports/<stage>-*.json`, never from "
        "`SCOREBOARD.md` — the scoreboard is generated from the same files, so parsing the "
        "rendering would add a way for the two to disagree. Issues are the gap ledgers, "
        "deduplicated with the later stage winning. Findings are `WORK_REVIEW.md`'s table. Stop "
        "clauses are `config/gates.toml`.",
        "",
        "Whether a `do_not_proceed_if` has FIRED is not computed here. That is a judgement made "
        "against measurements and recorded in `WORK_REVIEW.md`; a register that inferred it from a "
        "keyword match would be inventing an exception report.",
    ]
    return "\n".join(out) + "\n"


def _fmt(v: Any) -> str:
    if isinstance(v, float):
        return f"{v:.6g}"
    return "—" if v is None else str(v)


def _one_line(text: str) -> str:
    """A gap summary's first sentence, un-marked-up. The ledgers are written as paragraphs and a
    register that printed them whole would be unreadable at exactly the width it is read at."""
    flat = " ".join(text.replace("**", "").split())
    cut = flat.split(". ")[0]
    return (cut[:96] + "…") if len(cut) > 96 else cut


def cmd_ptr_band_check(args: argparse.Namespace) -> int:
    """Non-zero if a run's early gold-pointer rate is outside its shard's band. A QUEUE GUARD.

    THE FAILURE THIS EXISTS FOR IS NOT HYPOTHETICAL. `s18-main150m` trained 263,800 steps —
    3.96 days — with `ptr_frac_gold = 0.0` in the store from step 1, and nobody read it: a model
    that could not select a premise at all, discovered at the end (GAP-RUNS-016). The rate is
    predictable from the shard's arrays BEFORE any step runs ([S27]'s recipe: pointer ids /
    (n_examples x Ly), then x[0.2, 5]), so a run outside that band in its first epoch is not a
    slow start, it is a different corpus or a broken label path.

    IT READS, IT DOES NOT MEASURE. `scmd.pm` writes nothing any gate reads; this returns an exit
    code for a queue to act on and prints the number it acted on. The band belongs to the SHARD and
    is passed in rather than looked up, because the caller is a queue that names its own arm.
    """
    from scmd.common.paths import load_host_config
    from scmd.pm.jobs import store

    cfg = load_host_config(args.host or None)
    db = Path(args.db) if args.db else cfg.metrics_db
    with store(db) as con:
        rows = list(con.execute(
            "select ptr_frac_gold from step_metric where run_id = ? and ptr_frac_gold is not null "
            "order by step limit ?", (args.run, int(args.steps))))
    if not rows:
        print(f"REFUSED: no ptr_frac_gold rows for {args.run!r} on {cfg.name} — the run has not "
              "logged a step yet, or it logged none with a pointer rate at all, and the second of "
              "those is GAP-RUNS-016 exactly", file=sys.stderr)
        return 2
    mean = sum(r[0] for r in rows) / len(rows)
    ok = args.lo <= mean <= args.hi
    print(f"{'PASS' if ok else 'FAIL'} ptr_frac_gold {mean:.6f} over the first {len(rows)} steps "
          f"of {args.run} against [{args.lo}, {args.hi}]")
    if not ok:
        print("A rate outside the shard's own x[0.2, 5] band in the first epoch is a corpus or a "
              "label-path fault, not a slow start. The batch stops here rather than spending days "
              "on a model that cannot select premises (GAP-RUNS-016).", file=sys.stderr)
    return 0 if ok else 1


def cmd_status(args: argparse.Namespace) -> int:
    p = Portfolio.load(args.root or None)
    text = render_status(p, markdown=args.markdown)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        print(text)
    return 0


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

    pb = sub.add_parser("ptr-band-check",
                        help="GAP-RUNS-016's guard: is a run's gold pointer rate inside its "
                             "shard's own band, read from the store while the batch is young")
    pb.add_argument("--run", required=True)
    pb.add_argument("--lo", type=float, required=True, help="the shard's x0.2 bound")
    pb.add_argument("--hi", type=float, required=True, help="the shard's x5 bound")
    pb.add_argument("--steps", type=int, default=2638,
                    help="how many leading steps to average — one epoch at the pilot geometry")
    pb.set_defaults(fn=cmd_ptr_band_check)

    st = sub.add_parser("status", help="the project roll-up: red stages, live issues, work ahead")
    st.add_argument("--markdown", action="store_true")
    st.add_argument("--out", default="", help="write here instead of stdout")
    st.add_argument("--root", default="", help="repo root (default: this checkout)")
    st.set_defaults(fn=cmd_status)
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    return int(args.fn(args))


if __name__ == "__main__":
    raise SystemExit(main())
