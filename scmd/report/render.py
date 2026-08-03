"""ONE renderer. The live page and the committed report are the same bytes plus one meta tag.

WHY THERE IS NOT A SECOND RENDERER
──────────────────────────────────
The decisive argument for static HTML over a JS dashboard is not the missing installs — it is that
**the rendered output must BECOME the committed report**. A JS-rendered dashboard produces no
artifact, so a second renderer would have to exist for `reports/`, and then "the report" and "the
dashboard" are two claims about one run with nothing to adjudicate between them. `freeze()` calls
this `render()` with `live=False`; the live server calls it with `live=True`. The only difference
those two produce in the output is a `<meta http-equiv="refresh">` line, and that one line is the
entire live mechanism.

THE BADGE IS DERIVED, AND GREEN IS UNREACHABLE FOR AN INCOMPLETE MANIFEST
────────────────────────────────────────────────────────────────────────
`[S13].do_not_proceed_if` names it: *a green badge renders for an INCOMPLETE evidence manifest*.
This module makes that impossible structurally rather than by test. There is no parameter anywhere
in `render()` that carries a status, a colour or a boolean; the only function that can emit the
green class is `_status_badge`, which takes a status STRING and looks it up in a three-entry table;
and the status it is given is `Manifest.status`, a computed property over every committed report's
own counts, combined by `worst_status` so that a single INCOMPLETE stage decides the whole page. To
render a green badge you have to make the evidence green.

ONE TIMESTAMP, ON ONE LINE, AND NOWHERE ELSE
────────────────────────────────────────────
Every committed report would churn if the output carried the wall clock, `scoreboard.py verify`
would diff on noise, and a tool whose diffs are always noisy is a tool people learn to ignore. So
the clock appears exactly once per page, on a line carrying the marker `scmd-generated-at`, and
`stable_text()` blanks that line. Everything else — including every *age* on the page — is measured
against `StoreView.now()`, which for a frozen render is the newest timestamp the STORE contains
rather than the moment of rendering. "Heartbeat 30 s before the last recorded event" is a fact about
the run; "30 s before I rendered this" is a fact about the render, and only the first is committable.

WHAT EACH VIEW IS FOR
─────────────────────
  * run registry — runs, the GPU lease, and heartbeat AGE, because a run whose unit died shows a
    fresh status and a stale heartbeat, and only the second is evidence.
  * live training — loss, the `loss_by_t` small multiples, grad norm under R8's band, MFU against
    §2.2's measured reference line. Finding a smoke run below that line in hour 1 rather than hour
    21 is the entire point of drawing it.
  * `compare.html` — the R4 gate, in token presentations rather than steps, with a verdict box that
    can render `inconclusive`.
  * scoreboard — pass@k × splits × arms, every cell labelled with `n` and its estimator, a naive
    `n = k` cell badged and stripped of the word "unbiased", and §9's five ablations as a fixed
    table with `deps_removed` at the top.
  * risks — §10's R1…R15, each naming the instrument it is read from, including the ones with no
    live instrument at all.
  * modules — per-module test counts WITH the host they ran on, and `not_run` rendered distinctly
    from passed. A page showing 184 green ticks without saying they came from a host with no Lean
    would reintroduce at the presentation layer exactly what the tier contract exists to prevent.
  * env — the attestation record, which is what makes "this tier really ran" checkable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Mapping, Sequence

from scmd.common.ids import sha256_str
from scmd.common.paths import repo_root
from scmd.common.schemas import LP, LT, LY, K_MAX, REPORT_SCHEMA
from scmd.report import charts as C
from scmd.report.queries import (GREEN, INCOMPLETE, MFU_REFERENCE, MFU_REFERENCE_NOTE, RED,
                                 T_COLUMNS, ComparisonView, Manifest, RunView, StoreView,
                                 thresholds)
from scmd.train.metrics import N_T_BUCKETS, utc_stamp

#: The page names. `report.html` is the one `freeze()` commits and the one the server serves at `/`.
PAGE_MAIN: Final[str] = "report.html"
PAGE_COMPARE: Final[str] = "compare.html"
PAGE_SCOREBOARD: Final[str] = "scoreboard.html"
PAGE_MD: Final[str] = "report.md"
PAGES: Final[tuple[str, ...]] = (PAGE_MAIN, PAGE_COMPARE, PAGE_SCOREBOARD, PAGE_MD)

#: The marker on the ONE line per page that carries a clock reading. `stable_text` blanks the whole
#: line, so a byte comparison across two processes is a comparison of everything else.
GENERATED_AT_MARK: Final[str] = "scmd-generated-at"

#: The live mechanism, in full. Not a websocket, not a poller, not a framework: a browser reloading
#: a static page every 15 s, which needs nothing installed on either side and cannot fail in a way
#: that leaves a stale page looking live.
REFRESH_SECONDS: Final[int] = 15

#: Status → CSS class. Exactly one entry can produce the green class, and it is keyed by the GREEN
#: constant, so an INCOMPLETE manifest cannot reach it by any spelling.
_BADGE_CLASS: Final[Mapping[str, str]] = {GREEN: "ok", INCOMPLETE: "warn", RED: "bad"}

_STATIC: Final[Path] = repo_root() / "scmd" / "report" / "static"


def _status_badge(status: str) -> str:
    """The ONLY badge-producing path in this module.

    An unknown status raises rather than defaulting: a default would be a colour chosen for a state
    nobody has thought about, and the safe colour for an unknown state is not one this table
    contains.
    """
    if status not in _BADGE_CLASS:
        raise ValueError(
            f"status {status!r} is not one of {sorted(_BADGE_CLASS)}. A badge is derived from a "
            "computed status; there is no path here that accepts a colour from a caller.")
    return C.badge(status, _BADGE_CLASS[status])


def stable_text(text: str) -> str:
    """The page with its one clock line blanked — what byte-stability is asserted over."""
    return "\n".join("" if GENERATED_AT_MARK in line else line for line in text.splitlines())


@dataclass(frozen=True)
class Site:
    """The rendered pages, keyed by filename. Ordered by `PAGES` so a manifest is byte-stable."""

    pages: Mapping[str, str]

    def digests(self) -> Mapping[str, str]:
        """sha256 per page, over the STABLE text. Two renders of one store agree; a changed number
        does not."""
        return {name: sha256_str(stable_text(text)) for name, text in sorted(self.pages.items())}

    def digest(self) -> str:
        parts = [f"{n}:{d}" for n, d in sorted(self.digests().items())]
        return sha256_str("\n".join(parts))


# ══ small HTML helpers ═══════════════════════════════════════════════════════════════════════════
def _css() -> str:
    """The stylesheet, inlined. `__FONT_STACK__` is substituted from `charts.FONT_STACK` so the
    chart text and the page text cannot drift apart into two font stacks."""
    text = (_STATIC / "dashboard.css").read_text(encoding="utf-8")
    return text.replace("__FONT_STACK__", C.FONT_STACK)


def _doc(title: str, body: str, *, live: bool, generated_at: str, nav_here: str) -> str:
    """A complete standalone document. No `<link>`, no `<script src>`, no font URL, no favicon
    request — everything a browser needs is in these bytes."""
    refresh = (f'<meta http-equiv="refresh" content="{REFRESH_SECONDS}">\n' if live else "")
    nav = " · ".join(
        (f'<strong>{C.esc(label)}</strong>' if page == nav_here
         else f'<a href="{page}">{C.esc(label)}</a>')
        for page, label in ((PAGE_MAIN, "dashboard"), (PAGE_SCOREBOARD, "scoreboard"),
                            (PAGE_COMPARE, "R4 compare")))
    return (
        "<!doctype html>\n"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<title>{C.esc(title)}</title>\n'
        f'<meta name="{GENERATED_AT_MARK}" content="{C.esc(generated_at)}">\n'
        f"{refresh}"
        f"<style>\n{_css()}</style>\n"
        "</head>\n<body>\n"
        f'<nav class="nav">{nav}<span class="mode">{"LIVE" if live else "frozen"}</span></nav>\n'
        f"{body}\n"
        "</body>\n</html>\n"
    )


def _table(headers: Sequence[str], rows: Sequence[Sequence[str]], *, cls: str = "") -> str:
    head = "".join(f"<th>{C.esc(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{C.esc(cls)}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def _kv(pairs: Sequence[tuple[str, str]]) -> str:
    return ('<dl class="kv">'
            + "".join(f"<dt>{C.esc(k)}</dt><dd>{v}</dd>" for k, v in pairs)
            + "</dl>")


def _section(anchor: str, title: str, body: str, *, note: str = "") -> str:
    n = f'<p class="note">{C.esc(note)}</p>' if note else ""
    return (f'\n<section id="{C.esc(anchor)}">\n<h2>{C.esc(title)}</h2>\n{n}{body}\n</section>\n')


def _age(seconds: float | None) -> str:
    if seconds is None:
        return "—"
    s = float(seconds)
    if s < 0:
        # A heartbeat from the future means two hosts disagree about the clock — worth saying, not
        # worth hiding behind a max(0, ...).
        return f"{s:.0f} s (ahead of the reference instant)"
    if s < 90:
        return f"{s:.0f} s"
    if s < 5400:
        return f"{s / 60:.1f} min"
    return f"{s / 3600:.2f} h"


# ══ the views ════════════════════════════════════════════════════════════════════════════════════
def _registry_section(view: StoreView) -> str:
    runs = view.runs()
    if not runs:
        body = ('<p class="empty">No runs registered. The store exists and is readable; nothing '
                'has logged a step yet.</p>')
        return _section("registry", "Run registry", body)
    stale_after = 300.0
    rows: list[list[str]] = []
    for r in runs:
        age = view.heartbeat_age_s(r.run_id)
        late = age is not None and age > stale_after and r.status == "running"
        badge_kind = {"running": "live", "finished": "ok", "failed": "bad", "killed": "bad"}
        rows.append([
            f'<a href="#run-{C.esc(r.run_id)}">{C.esc(r.run_id)}</a>',
            C.esc(r.arm), C.esc(r.tier),
            C.badge(r.status, badge_kind.get(r.status, "warn")),
            C.badge("gate", "ok") if r.is_gate else "",
            C.num(f"run.{r.run_id}.n_params", r.n_params),
            C.esc(r.host),
            (C.badge(_age(age), "bad") if late else _age(age)),
            C.esc(r.created_at),
            C.esc(r.git_sha[:12]) + (" " + C.badge("dirty", "warn") if r.git_dirty else ""),
        ])
    table = _table(["run", "arm", "tier", "status", "", "params", "host", "heartbeat age",
                    "created", "commit"], rows, cls="registry")
    leases = view.leases()
    lease_html = ""
    if leases:
        lrows = [[C.esc(l["gpu_key"]), C.esc(l.get("run_id") or "—"), C.esc(l["host"]),
                  C.num(f"lease.{l['gpu_key']}.pid", int(l["pid"])), C.esc(l["acquired_at"]),
                  C.esc(l.get("released_at") or C.badge("held", "live")), C.esc(l.get("note", ""))]
                 for l in leases]
        lease_html = _table(["gpu", "run", "host", "pid", "acquired", "released", "note"], lrows)
    note = ("Heartbeat AGE, not heartbeat time: a run whose unit died keeps its last status "
            "forever, and only the age says so. `ExecStopPost=finalize` writes a terminal status on "
            "every clean stop, so a `running` row with a stale heartbeat is a real anomaly rather "
            "than an ambiguity.")
    return _section("registry", "Run registry", table + lease_html, note=note)


def _training_section(view: StoreView, rv: RunView) -> str:
    g = thresholds(view.gates, "S9")
    last = rv.last_step
    step_ms_ref = float(g.get("pilot_step_ms", 0.0) or 0.0)
    vram_limit = float(g.get("pilot_peak_vram_gb_max", 0.0) or 0.0)

    head = _kv([
        ("status", C.badge(rv.run.status,
                           {"running": "live", "finished": "ok"}.get(rv.run.status, "bad"))),
        ("steps", C.num(f"run.{rv.run.run_id}.n_steps", rv.n_steps)),
        ("epoch", C.num(f"run.{rv.run.run_id}.epoch", None if last is None else last.epoch)),
        ("loss (last)", C.num(f"run.{rv.run.run_id}.loss_last",
                              None if last is None else last.loss)),
        ("ms/step", C.num(f"run.{rv.run.run_id}.step_ms",
                          None if last is None else last.step_ms)
         + (f' <span class="ref">ref {C.fmt(step_ms_ref)} — [S9] pilot_step_ms</span>'
            if step_ms_ref else "")),
        ("tok/s", C.num(f"run.{rv.run.run_id}.tok_per_s",
                        None if last is None else last.tok_per_s)),
        ("VRAM peak", C.num(f"run.{rv.run.run_id}.vram_peak_gb",
                            None if last is None else last.vram_peak_gb, suffix=" GB")
         + (f' <span class="ref">bound {C.fmt(vram_limit)} GB — [S9]</span>' if vram_limit else "")),
        ("heartbeat age", _age(rv.heartbeat_age_s)),
        ("grad norm is pre-clip",
         C.badge(rv.preclip_verdict, {"preclip": "ok", "postclip": "bad"}.get(
             rv.preclip_verdict, "warn"))),
    ])

    loss = C.band_chart(rv.series["loss"], title="loss")
    # The band on the chart and the ratio in the risk table come from ONE computation, so a reader
    # never has to work out which of two numbers the kill criterion is read from.
    baseline, _peak, ratio_max, _window = view.r8_baseline(rv.series)
    grad_refs: list[C.ReferenceLine] = []
    if baseline is not None:
        grad_refs.append(C.ReferenceLine(baseline, "R8 baseline (median, post-warm-up)"))
        grad_refs.append(C.ReferenceLine(baseline * ratio_max, f"R8 · {ratio_max:g} × baseline",
                                         kind="limit"))
    grad = C.band_chart(rv.series["grad_norm_preclip"], title="grad norm (PRE-clip)",
                        refs=grad_refs)
    mfu = C.band_chart(rv.series["mfu"], title="MFU",
                       refs=[C.ReferenceLine(MFU_REFERENCE, f"§2.2 [m] {MFU_REFERENCE:.2f}")],
                       y_dp=3)
    ptr = C.band_chart(rv.series["ptr_frac_pred"], title="pointer fraction (predicted)",
                       refs=([C.ReferenceLine(rv.series["ptr_frac_gold"].mean or 0.0,
                                              "gold rate")]
                             if rv.series["ptr_frac_gold"].mean is not None else []), y_dp=3)
    minis = "".join(C.small_multiple(rv.series[c], title=f"t-bucket {i}")
                    for i, c in enumerate(T_COLUMNS))

    charts = (f'<div class="charts">{loss}{grad}{mfu}{ptr}</div>'
              f'<h3>loss by t — {N_T_BUCKETS} buckets, small multiples</h3>'
              f'<p class="note">A model that is fine at t ≈ 0.5 and diverging at t → 0.001, where '
              f'§6\'s 1/t weighting is 1000×, shows a FLAT aggregate loss and an exploding grad '
              f'norm. That is R8\'s signature and it is invisible in any single curve, so these are '
              f'ten charts and never one average. An unsampled bucket is NULL, never 0.0.</p>'
              f'<div class="minis">{minis}</div>')

    evals = ""
    if rv.evals:
        # The latest value of every eval metric, beside the run it scored. §9's diagnostic set is
        # open-ended (S12 stores it as EAV for exactly that reason), so this table is generated from
        # whatever the store holds rather than from a fixed column list — a diagnostic P7 adds next
        # month appears here without a change to this file.
        erows = [[C.esc(name), C.num(f"eval.{rv.run.run_id}.{name}", pt.value, dp=4),
                  C.num(f"eval.{rv.run.run_id}.{name}.n", pt.n),
                  C.esc(pt.estimator or "—"),
                  C.num(f"eval.{rv.run.run_id}.{name}.step", pt.step)]
                 for name, pt in sorted(rv.evals.items())]
        evals = ("<h3>latest evals</h3>"
                 + _table(["metric", "value", "n", "estimator", "step"], erows))

    events = ""
    if rv.events:
        erows = [[C.esc(e.get("at", "")), C.esc(e.get("kind", "")),
                  C.esc(str(e.get("payload_json", ""))[:220])] for e in rv.events]
        events = "<h3>recent events</h3>" + _table(["at", "kind", "payload"], erows)

    prov = _kv([("corpus", C.esc(rv.run.corpus_id)), ("config", C.esc(rv.run.config_hash)),
                ("tokenizer", C.esc(rv.run.tokenizer_id)),
                ("shards", C.esc(rv.run.shard_manifest_sha)),
                ("clip norm", C.num(f"run.{rv.run.run_id}.clip_norm", rv.run.clip_norm)),
                ("gpu", C.esc(rv.run.gpu_name or "—")),
                ("geometry", C.esc(f"Lt={LT} · K={K_MAX} · Lp={LP} · Ly={LY} "
                                   f"→ encoder {LT + K_MAX * LP:,} tokens"))])

    note = (f"{MFU_REFERENCE_NOTE} Pre-clip audit: {rv.preclip_reason}")
    return _section(f"run-{rv.run.run_id}", f"Training — {rv.run.run_id}",
                    head + charts + evals + prov + events, note=note)


def _risks_section(rv: RunView) -> str:
    """§10's register for ONE run. Per run and not once per page: R8's ratio, R9's pointer rate and
    R1's ablation are readings of a particular trajectory, and a single table over several runs
    would have to pick one of them silently."""
    kinds = {"fires": "bad", "clear": "ok", "no data": "warn", "no live instrument": "warn"}
    rows = [[C.esc(r.rid), C.esc(r.title), C.esc(r.instrument),
             C.badge(r.state, kinds.get(r.state, "warn")),
             C.num(f"risk.{r.rid}.value", r.value) if r.value is not None else "—",
             C.esc(r.detail)] for r in rv.risks]
    note = ("§10's register, R1–R15. A risk with no live instrument SAYS so rather than rendering "
            "empty: an empty panel and a quiet risk look identical, and only one of them is good "
            "news. R8/R9/R10 read `grad_norm_preclip`, `ptr_frac_pred` and the eval rows named in "
            "`queries.R10_METRICS`.")
    return _section(f"risks-{rv.run.run_id}", f"Risks — {rv.run.run_id}", _table(
        ["", "risk", "instrument", "state", "value", "reading"], rows, cls="risks"), note=note)


def _modules_section(manifest: Manifest) -> str:
    rows: list[list[str]] = []
    for st in manifest.stages:
        tiers = " ".join(
            f'<span class="tier">{C.esc(t)} '
            f'{C.num(f"module.{st.stage}.{t}.passed", int(b.get("passed", 0)))}</span>'
            for t, b in sorted(st.by_tier.items()))
        not_run = " ".join(
            f'<span class="notrun {"lean" if t == "lean" else ""}">{C.esc(t)} '
            f'{C.num(f"module.{st.stage}.{t}.not_run", n)} not run</span>'
            for t, n in st.not_run_by_tier.items())
        status = _status_badge(st.status)
        if st.derivation_disagrees:
            status += " " + C.badge(f"committed {st.status_committed} / derived {st.status_derived}",
                                    "warn")
        rows.append([
            C.esc(st.stage), C.esc(f"{st.module} {st.module_name}"),
            status,
            C.num(f"module.{st.stage}.passed", int(st.totals.get("passed", 0))),
            C.num(f"module.{st.stage}.failed", int(st.totals.get("failed", 0))),
            C.num(f"module.{st.stage}.xfailed", int(st.totals.get("xfailed", 0))),
            tiers + (" " + not_run if not_run else ""),
            " ".join(C.esc(h) for h in st.hosts) or "—",
        ])
    note = ("Test counts are per TIER and carry the host they ran on. A `not_run` count is rendered "
            "distinctly from a pass and is never folded into it — the `lean` ones are highlighted, "
            "because a page showing green ticks that came from a host with no Lean would "
            "reintroduce at the presentation layer exactly what `conftest.py`'s tier contract "
            "exists to prevent. Status is the WORSE of the committed string and this renderer's "
            "own re-derivation from the report's counts.")
    return _section("modules", "Modules", _table(
        ["stage", "module", "status", "passed", "failed", "xfail", "tiers · not run", "host(s)"],
        rows, cls="modules"), note=note)


def _env_section(view: StoreView) -> str:
    recs = view.env_records()
    if not recs:
        return _section("env", "Environment attestation",
                        '<p class="empty">No committed report carries an attestation record.</p>')
    rows: list[list[str]] = []
    for r in recs[:24]:
        att = r.get("attestation", {}) or {}
        host = att.get("host", {}) or {}
        gpu = att.get("gpu", {}) or {}
        lean = att.get("lean", {}) or {}
        bits: list[str] = []
        if gpu:
            bits.append(f"gpu {gpu.get('device_name', '?')} "
                        f"{C.fmt(gpu.get('vram_gb'))} GB")
        if lean:
            bits.append(f"repl {str(lean.get('repl_rev', '?'))[:12]} "
                        f"import {C.fmt(lean.get('import_wall_s'))} s")
        if host.get("torch"):
            bits.append(f"torch {host.get('torch')}")
        rows.append([C.esc(r["stage"]), C.esc(r["module"]), C.esc(r["host"]),
                     C.esc(r["python"]), " · ".join(C.esc(b) for b in bits) or "—",
                     " ".join(C.esc(t) for t in r["tiers_executed"]),
                     C.esc(r["started_at"])])
    note = ("`$SCMD_TIERS=lean` is a string anyone can type, so a declared tier must produce "
            "something only the real dependency could: a real elaborator's goal string, a measured "
            "bf16 TFLOPS that tells node1's card from a laptop's, the sha256 of every fixture "
            "opened. This is that record.")
    return _section("env", "Environment attestation", _table(
        ["stage", "module", "host", "python", "attested", "tiers", "started"], rows), note=note)


def _header(view: StoreView, *, live: bool, generated_at: str) -> str:
    m = view.manifest
    counts = m.counts
    badge = _status_badge(m.status)
    reasons = ""
    if m.status != GREEN:
        bad = [s for s in m.stages if s.status != GREEN]
        items = "".join(
            f"<li>{C.esc(s.stage)} {C.esc(s.module)} — {_status_badge(s.status)} "
            f"{C.esc('; '.join(s.status_reasons) or 'derived from its own counts')}</li>"
            for s in bad)
        reasons = f'<ul class="reasons">{items}</ul>'
    mode = f" · live, refreshing every {REFRESH_SECONDS} s" if live else " · frozen"
    return (
        f'<header>\n<h1>SCMD — {C.esc(view.db_path.name)} {badge}</h1>\n'
        f'<p class="sub">{C.num("manifest.green", counts.get(GREEN, 0))} green · '
        f'{C.num("manifest.incomplete", counts.get(INCOMPLETE, 0))} INCOMPLETE · '
        f'{C.num("manifest.red", counts.get(RED, 0))} RED · report schema {REPORT_SCHEMA} · '
        f'store <code>{C.esc(str(view.db_path))}</code> (read-only)</p>\n'
        f'{reasons}'
        f'<p class="stamp">{GENERATED_AT_MARK}: {C.esc(generated_at)}'
        f'{mode}</p>\n'
        f"</header>\n")


# ══ scoreboard ═══════════════════════════════════════════════════════════════════════════════════
def _scoreboard_body(view: StoreView, run_views: Sequence[RunView]) -> str:
    out: list[str] = []
    for rv in run_views:
        cells = rv.passk
        if cells:
            rows = [[C.esc(c.metric), C.esc(c.split or "—"), C.esc(c.ablation or "headline"),
                     C.num(f"passk.{rv.run.run_id}.{c.name}", c.value, dp=4),
                     C.num(f"passk.{rv.run.run_id}.{c.name}.n", c.n),
                     (C.badge("naive n = k", "bad") + " "
                      if c.is_naive else "") + C.esc(c.estimator_label),
                     C.num(f"passk.{rv.run.run_id}.{c.name}.step", c.step)]
                    for c in cells]
            table = _table(["metric", "split", "ablation", "value", "n", "estimator", "step"],
                           rows, cls="passk")
        else:
            table = '<p class="empty">No pass@k rows for this run yet.</p>'

        arows = [[C.esc(a.ablation),
                  C.num(f"ablation.{rv.run.run_id}.{a.ablation}", a.value, dp=4),
                  C.num(f"ablation.{rv.run.run_id}.{a.ablation}.ratio", a.ratio, dp=3),
                  C.badge(a.verdict, {"pass": "ok", "fail": "bad",
                                      "reported": "info"}.get(a.verdict, "warn")),
                  C.esc(a.note)] for a in rv.ablations]
        atable = _table(["ablation", "value", "× headline", "verdict", "note"], arows,
                        cls="ablations")
        out.append(_section(
            f"scoreboard-{rv.run.run_id}", f"Scoreboard — {rv.run.run_id}",
            table + "<h3>§9's five ablations</h3>" + atable,
            note=("Every cell carries `n` and its estimator. A naive `n = k` pass@k is badged and "
                  "the word that would make it quotable is suppressed: at n = k the estimator "
                  "returns 0 or 1 per problem and carries no information about the sampling "
                  "distribution. `deps_removed` is first and is the only ablation with a "
                  "pass/fail — if withholding the true dependencies does not collapse performance, "
                  "the model is reciting mathlib and every other number here is about recall.")))
    if not out:
        out.append(_section("scoreboard", "Scoreboard",
                            '<p class="empty">No runs in this store.</p>'))
    return "".join(out)


# ══ compare ══════════════════════════════════════════════════════════════════════════════════════
def _verdict_box(cv: ComparisonView) -> str:
    """The verdict, including `inconclusive` as a first-class outcome.

    A UI that offers only pass/fail quietly converts one into the other, and `inconclusive` is the
    honest reading of two arms that did not separate — a different fact from `undecided`, which is
    the absence of a decision rather than a decision that the evidence was flat.
    """
    kinds = {"a_wins": "ok", "b_wins": "bad", "inconclusive": "warn", "undecided": "info"}
    rule_rows = [[C.esc(k), C.num(f"rule.{cv.name}.{k}", v) if isinstance(v, (int, float))
                  else C.esc(v)] for k, v in sorted(cv.rule.items())]
    return (
        f'<div class="verdict {C.esc(kinds.get(cv.verdict, "info"))}">'
        f'<h3>{C.esc(cv.name)} {C.badge(cv.verdict, kinds.get(cv.verdict, "info"))}</h3>'
        + _kv([("metric", C.esc(cv.metric)),
               ("arm A", C.esc(cv.arm_a)), ("arm B", C.esc(cv.arm_b)),
               ("declared at", C.esc(cv.declared_at) + " — BEFORE the runs finished, checked by "
                "the store at declaration and again at decision"),
               ("declared at commit", C.esc(cv.declared_git_sha[:12])),
               ("rule sha256", C.esc(cv.rule_sha[:16])),
               ("decided at", C.esc(cv.decided_at or "—"))])
        + "<h4>the pre-registered rule</h4>"
        + _table(["key", "value"], rule_rows)
        + ("<h4>evidence</h4>" + _table(
            ["key", "value"],
            [[C.esc(k), C.num(f"evidence.{cv.name}.{k}", v) if isinstance(v, (int, float))
              else C.esc(v)] for k, v in sorted(cv.evidence.items())]) if cv.evidence else "")
        + "</div>")


def _compare_body(view: StoreView) -> str:
    cvs = view.comparison_views()
    if not cvs:
        return _section("compare", "R4 — the kill gate", (
            '<p class="empty">No comparison has been declared in this store. '
            '`MetricStore.declare_comparison` writes the rule with its `declared_at`; a verdict '
            'with no pre-registered rule is the thing that table exists to make impossible.</p>'))
    out: list[str] = []
    for cv in cvs:
        panels = "".join(
            C.xy_chart(p.arms, title=p.name, x_label=p.x_label, y_label=cv.metric,
                       key=f"compare.{cv.name}.{p.name.replace(' ', '_')}")
            + f'<p class="note">{C.esc(p.caption)}</p>'
            for p in cv.panels)
        notes = "".join(f'<li>{C.esc(n)}</li>' for n in cv.notes)
        out.append(_section(f"compare-{cv.name}", f"R4 — {cv.name}",
                            _verdict_box(cv) + panels + f'<ul class="caveats">{notes}</ul>'))
    return "".join(out)


# ══ markdown ═════════════════════════════════════════════════════════════════════════════════════
def _md(view: StoreView, run_views: Sequence[RunView], *, generated_at: str) -> str:
    """The same view model, serialised as Markdown.

    Not a second renderer: it reads the identical `RunView`/`Manifest` objects the HTML reads, in
    the same call, so the two cannot describe different runs. What it drops is the charts — a band
    is not expressible in Markdown, and an ASCII approximation of one would be a chart that lies
    about its own resolution.
    """
    m = view.manifest
    lines: list[str] = [
        f"# SCMD dashboard — {view.db_path.name}",
        "",
        f"<!-- {GENERATED_AT_MARK}: {generated_at} -->",
        "",
        f"**status: {m.status}** — {m.counts.get(GREEN, 0)} green, "
        f"{m.counts.get(INCOMPLETE, 0)} INCOMPLETE, {m.counts.get(RED, 0)} RED, "
        f"over {len(m.stages)} committed reports.",
        "",
        "Generated by `scmd.report.render` — the same `render()` that produces the live page, with "
        "`live=False`. Every number below is a query against a read-only handle on "
        f"`{view.db_path}`.",
        "",
        "## Runs",
        "",
        "| run | arm | tier | status | steps | loss | ms/step | heartbeat age | host |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for rv in run_views:
        last = rv.last_step
        lines.append(
            f"| `{rv.run.run_id}` | {rv.run.arm} | {rv.run.tier} | {rv.run.status} | "
            f"{rv.n_steps:,} | {C.fmt(None if last is None else last.loss)} | "
            f"{C.fmt(None if last is None else last.step_ms)} | {_age(rv.heartbeat_age_s)} | "
            f"{rv.run.host} |")
    if not run_views:
        lines.append("| — | — | — | — | — | — | — | — | — |")

    for rv in run_views:
        lines += ["", f"### {rv.run.run_id} — series", "",
                  "| series | min | mean | max | rows | non-finite |", "|---|---|---|---|---|---|"]
        for key in sorted(rv.series):
            s = rv.series[key]
            lines.append(f"| `{key}` | {C.fmt(s.lo)} | {C.fmt(s.mean)} | {C.fmt(s.hi)} | "
                         f"{s.n_rows:,} | {s.n_nonfinite:,} |")
        lines += ["", "Min and max are the true extremes of the full series, not of a sample: the "
                  "downsampling carries `MIN`/`MAX` per bucket, so a one-step spike survives at any "
                  "run length. R8's precursor is spikes.", ""]
        lines += ["| risk | state | reading |", "|---|---|---|"]
        for r in rv.risks:
            lines.append(f"| {r.rid} {r.title} | **{r.state}** | {r.detail} |")

    lines += ["", "## Modules", "",
              "| stage | module | status | passed | failed | not run | host(s) |",
              "|---|---|---|---|---|---|---|"]
    for st in m.stages:
        nr = ", ".join(f"{t}: {n}" for t, n in st.not_run_by_tier.items()) or "—"
        lines.append(f"| {st.stage} | {st.module} {st.module_name} | {st.status} | "
                     f"{st.totals.get('passed', 0)} | {st.totals.get('failed', 0)} | {nr} | "
                     f"{', '.join(st.hosts) or '—'} |")
    lines += ["", "A `not run` count is never folded into `passed`. The `lean` entries are the ones "
              "that matter: they are the tests a host without a REPL could not execute, and the "
              "tier contract exists so they cannot be mistaken for green ticks.", ""]
    return "\n".join(lines) + "\n"


# ══ the renderer ═════════════════════════════════════════════════════════════════════════════════
def render(view: StoreView, *, live: bool, run_ids: Sequence[str] | None = None,
           generated_at: str | None = None) -> Site:
    """Render every page from one read-only view. `live` changes one meta tag and one word.

    `generated_at` exists so a caller can pin the one clock reading (the tests do, and `freeze`
    passes the store's own newest instant); leaving it `None` reads the clock, which is correct for
    a live page and harmless for a frozen one because `stable_text` blanks that line.

    There is no `status`, `badge`, `green` or `ok` parameter, and there never should be: the badge
    is derived from the manifest, which is derived from the committed reports' own counts.
    """
    stamp = generated_at if generated_at is not None else utc_stamp()
    ids = list(run_ids) if run_ids is not None else [r.run_id for r in view.runs()]
    run_views = [view.run_view(r) for r in ids]

    body = _header(view, live=live, generated_at=stamp) + _registry_section(view)
    for rv in run_views:
        body += _training_section(view, rv) + _risks_section(rv)
    body += _modules_section(view.manifest) + _env_section(view)

    main = _doc(f"SCMD — {view.db_path.name}", body, live=live, generated_at=stamp,
                nav_here=PAGE_MAIN)
    scoreboard = _doc("SCMD — scoreboard",
                      _header(view, live=live, generated_at=stamp)
                      + _scoreboard_body(view, run_views),
                      live=live, generated_at=stamp, nav_here=PAGE_SCOREBOARD)
    compare = _doc("SCMD — R4 compare",
                   _header(view, live=live, generated_at=stamp) + _compare_body(view),
                   live=live, generated_at=stamp, nav_here=PAGE_COMPARE)
    md = _md(view, run_views, generated_at=stamp)
    return Site(pages={PAGE_MAIN: main, PAGE_SCOREBOARD: scoreboard, PAGE_COMPARE: compare,
                       PAGE_MD: md})


#: Anything that would make the report depend on a host it is not stored on. Checked over the
#: rendered bytes rather than over the source, because a URL can arrive through a run's `notes`
#: field or a comparison's rule as easily as through a template.
_URL_RE: Final[re.Pattern[str]] = re.compile(r"https?:|(?<![a-z])//[a-z0-9.\-]+\.[a-z]{2,}|url\(")


def external_urls(text: str) -> list[str]:
    """Every external reference in a rendered page. `[S13].external_urls_max = 0`.

    Not a privacy preference: a report that fetches a CDN renders differently in a year and stops
    being evidence, and node1 may have no egress at all. The SVGs carry no `xmlns` for the same
    reason — see `charts.py`.
    """
    return [m.group(0) for m in _URL_RE.finditer(text)]


__all__ = [
    "GENERATED_AT_MARK",
    "PAGES",
    "PAGE_COMPARE",
    "PAGE_MAIN",
    "PAGE_MD",
    "PAGE_SCOREBOARD",
    "REFRESH_SECONDS",
    "Site",
    "external_urls",
    "render",
    "stable_text",
]
