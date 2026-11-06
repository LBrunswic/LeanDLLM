#!/usr/bin/env python3
"""Render `plan/SCHEDULE.toml` as a one-week Gantt chart: one lane per GPU, one bar per job.

    python .claude/skills/main-orchestrator/gantt.py                 # -> doc/fleet-schedule.html
    python .claude/skills/main-orchestrator/gantt.py --fragment F    # also write the bare chart for the deck

WHY IT EXISTS (maintainer, 2026-09-22): "We can't keep scheduling experiment one after the other. The
point of scheduling is to have some visibility ahead." The schedule is DATA (`plan/SCHEDULE.toml`) and
this file only draws it, so a pass re-plans by editing the data rather than by re-drawing a picture.

ENCODING, fixed so a reader learns it once:
  colour  = campaign (categorical slots 1..3 of the dataviz reference palette, fixed order, validated
            light and dark with `validate_palette.js --pairs all`)
  fill    = state: solid = running, tint = committed (starts by itself), outline = proposed (needs OK),
            faded solid = done (past blocks, for history timetables)
  text    = every bar carries its job name when it fits; the table view below carries every bar always,
            because light-mode aqua sits under 3:1 contrast and the palette's relief rule requires it.
Stdlib only. NOT A GATE: nothing here reads or writes gates.toml, reports/, or an [m] figure.
"""
from __future__ import annotations

import argparse
import html
import tomllib
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
# Slot 4 added 2026-10-26 (a fourth campaign: the TRM benchmark on third). The four-colour set was run through the
# dataviz validator on 2026-10-17 in both modes: every check PASSES; light-mode contrast WARNs for slots 3-4 (2.74:1,
# 2.11:1), which obliges visible labels or a table view — the Gantt carries both (block text, the table view).
SLOTS_LIGHT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
SLOTS_DARK = ["#3987e5", "#d95926", "#199e70", "#c98500"]

LABEL_W, TOP, LANE_H, BAR_H, W = 236, 52, 46, 26, 1240


def _t(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _fmt(d: datetime) -> str:
    return d.strftime("%a %d %H:%MZ")


def _dur(a: datetime, b: datetime) -> str:
    h = (b - a).total_seconds() / 3600
    return f"{h:.1f} h" if h < 48 else f"{h / 24:.1f} d"


def render(data: dict) -> tuple[str, str]:
    """Return (style+chart+table fragment, full page)."""
    m = data["meta"]
    h0, h1, now = _t(m["horizon_start"]), _t(m["horizon_end"]), _t(m["now"])
    span = (h1 - h0).total_seconds()
    plot_w = W - LABEL_W - 16
    x = lambda d: LABEL_W + max(0.0, min(1.0, (d - h0).total_seconds() / span)) * plot_w  # noqa: E731
    lanes = data["lane"]
    camps = {c["key"]: (i, c) for i, c in enumerate(data["campaign"])}
    H = TOP + LANE_H * len(lanes) + 14
    row = {ln["id"]: i for i, ln in enumerate(lanes)}
    s: list[str] = [f'<svg class="gantt" viewBox="0 0 {W} {H}" role="img" '
                    f'aria-label="Fleet schedule, {len(lanes)} GPUs, {_fmt(h0)} to {_fmt(h1)}">']
    # day grid + day labels
    d = h0.replace(hour=0, minute=0, second=0)
    while d <= h1:
        if d >= h0:
            gx = x(d)
            s.append(f'<line class="grid" x1="{gx:.1f}" y1="{TOP - 8}" x2="{gx:.1f}" y2="{H - 14}"/>')
            if d + timedelta(hours=12) < h1 - timedelta(hours=2):
                s.append(f'<text class="day" x="{x(d + timedelta(hours=12)):.1f}" y="{TOP - 16}">'
                         f'{d.strftime("%a %d %b")}</text>')
        d += timedelta(days=1)
    # lanes
    for i, ln in enumerate(lanes):
        y = TOP + i * LANE_H
        s.append(f'<line class="lane" x1="0" y1="{y + LANE_H:.1f}" x2="{W}" y2="{y + LANE_H:.1f}"/>')
        s.append(f'<text class="lane-label" x="8" y="{y + LANE_H / 2 - 2:.1f}">{html.escape(ln["label"])}</text>')
        if ln.get("note"):
            s.append(f'<text class="lane-note" x="8" y="{y + LANE_H / 2 + 12:.1f}">'
                     f'{html.escape(ln["note"][:40])}</text>')
    # gaps: stated, not blank
    for g in data.get("gap", []):
        y = TOP + row[g["lane"]] * LANE_H + (LANE_H - BAR_H) / 2
        gend = _t(g["end"]) if g.get("end") else h1
        gx0, gx1 = x(max(_t(g["start"]), h0)), x(min(gend, h1))
        tip = html.escape(f'UNFILLED {_fmt(_t(g["start"]))} → {_fmt(gend) if g.get("end") else "end of horizon"} — {g["why"]}')
        s.append(f'<g class="gap" data-tip="{tip}"><rect x="{gx0 + 1:.1f}" y="{y:.1f}" width="{max(gx1 - gx0 - 2, 0):.1f}" '
                 f'height="{BAR_H}" rx="4"/>' + (f'<text x="{gx0 + 8:.1f}" y="{y + BAR_H / 2 + 4:.1f}">'
                 f'unfilled — needs a decision</text>' if gx1 - gx0 > 190 else '') + '</g>')
    # blocks
    for b in data["block"]:
        a, e = _t(b["start"]), _t(b["end"])
        if e <= h0 or a >= h1:
            continue
        ci, c = camps[b["campaign"]]
        y = TOP + row[b["lane"]] * LANE_H + (LANE_H - BAR_H) / 2
        bx0, bx1 = x(a), x(e)
        w = max(bx1 - bx0 - 2, 2)  # 2 px surface gap between adjacent bars
        tip = html.escape(" · ".join([
            f'{b["job"]} ({b["exp"]})', c["name"], b["state"].upper(),
            f'{_fmt(a)} → {_fmt(e)} ({_dur(a, e)})', b["what"], "basis: " + b["basis"]]))
        s.append(f'<g class="bar s{ci + 1} {b["state"]}" data-tip="{tip}" tabindex="0">'
                 f'<rect class="hit" x="{bx0:.1f}" y="{y - 6:.1f}" width="{w + 2:.1f}" height="{BAR_H + 12}"/>'
                 f'<rect class="mark" x="{bx0 + 1:.1f}" y="{y:.1f}" width="{w:.1f}" height="{BAR_H}" rx="4"/>')
        label = ("proposed: " if b["state"] == "proposed" else "") + b["job"]
        if w > 7.0 * len(label) + 12:
            s.append(f'<text x="{bx0 + 8:.1f}" y="{y + BAR_H / 2 + 4:.1f}">{html.escape(label)}</text>')
        elif w > 60:
            short = label if len(label) * 7 < w - 12 else label[: max(int((w - 18) / 7), 3)] + "…"
            s.append(f'<text x="{bx0 + 8:.1f}" y="{y + BAR_H / 2 + 4:.1f}">{html.escape(short)}</text>')
        s.append("</g>")
    # now line
    if h0 <= now <= h1:
        s.append(f'<line class="now" x1="{x(now):.1f}" y1="{TOP - 30}" x2="{x(now):.1f}" y2="{H - 14}"/>'
                 f'<text class="now-label" x="{x(now) + 4:.1f}" y="{TOP - 30}">now {now.strftime("%H:%MZ")}</text>')
    s.append("</svg>")

    legend = ['<div class="legend">']
    for i, c in enumerate(data["campaign"]):
        legend.append(f'<span><i class="sw s{i + 1} running"></i>{html.escape(c["name"])}</span>')
    legend.append('<span class="sep"></span><span><i class="sw s0 running"></i>running</span>'
                  '<span><i class="sw s0 committed"></i>committed — starts by itself</span>'
                  '<span><i class="sw s0 proposed"></i>proposed — needs your OK</span>'
                  '<span><i class="sw gapsw"></i>unfilled</span></div>')

    table = ['<details class="tableview"><summary>Table view — every block, with the basis of its times</summary>'
             '<table><thead><tr><th>card</th><th>job</th><th>experiment</th><th>state</th><th>start (UTC)</th>'
             '<th>end (UTC)</th><th>length</th><th>basis</th></tr></thead><tbody>']
    lab = {ln["id"]: ln["label"] for ln in lanes}
    for b in sorted(data["block"], key=lambda b: (row[b["lane"]], b["start"])):
        a, e = _t(b["start"]), _t(b["end"])
        table.append(f'<tr><td>{html.escape(lab[b["lane"]])}</td><td>{html.escape(b["job"])}</td>'
                     f'<td>{html.escape(b["exp"])}</td><td>{b["state"]}</td><td>{_fmt(a)}</td><td>{_fmt(e)}</td>'
                     f'<td>{_dur(a, e)}</td><td>{html.escape(b["basis"])}</td></tr>')
    for g in data.get("gap", []):
        ge = _fmt(_t(g["end"])) if g.get("end") else "horizon"
        table.append(f'<tr><td>{html.escape(lab[g["lane"]])}</td><td colspan="3"><em>unfilled</em></td>'
                     f'<td>{_fmt(_t(g["start"]))}</td><td>{ge}</td><td>—</td><td>{html.escape(g["why"])}</td></tr>')
    table.append("</tbody></table></details>")

    css_vars = []
    for mode, slots in (("light", SLOTS_LIGHT), ("dark", SLOTS_DARK)):
        css_vars.append(";".join(f"--s{i + 1}:{c}" for i, c in enumerate(slots)))
    style = f"""<style>
.viz-root{{color-scheme:light;--surface:#fcfcfb;--ink:#0b0b0b;--ink2:#52514e;--muted:#898781;--grid:#e1e0d9;
 --axis:#c3c2b7;--gapfill:rgba(11,11,11,.04);--s0:#52514e;{css_vars[0]}}}
@media (prefers-color-scheme:dark){{:root:where(:not([data-theme="light"])) .viz-root{{color-scheme:dark;
 --surface:#1a1a19;--ink:#fff;--ink2:#c3c2b7;--muted:#898781;--grid:#2c2c2a;--axis:#383835;
 --gapfill:rgba(255,255,255,.04);--s0:#c3c2b7;{css_vars[1]}}}}}
:root[data-theme="dark"] .viz-root{{color-scheme:dark;--surface:#1a1a19;--ink:#fff;--ink2:#c3c2b7;--muted:#898781;
 --grid:#2c2c2a;--axis:#383835;--gapfill:rgba(255,255,255,.04);--s0:#c3c2b7;{css_vars[1]}}}
.viz-root{{background:var(--surface);color:var(--ink);font:13px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif;
 border-radius:10px;padding:14px 16px;position:relative}}
.gantt{{width:100%;height:auto;display:block}}
.gantt .grid{{stroke:var(--grid);stroke-width:1}} .gantt .lane{{stroke:var(--grid);stroke-width:1}}
.gantt .day{{fill:var(--ink2);font-size:12px;text-anchor:middle}}
.gantt .lane-label{{fill:var(--ink);font-size:12.5px;font-weight:600}}
.gantt .lane-note{{fill:var(--muted);font-size:10.5px}}
.gantt .now{{stroke:var(--ink);stroke-width:2}} .gantt .now-label{{fill:var(--ink);font-size:11px;font-weight:600}}
.gantt .bar .hit{{fill:transparent}} .gantt .bar text{{font-size:11.5px;font-weight:600;pointer-events:none}}
{"".join(f".gantt .s{i}.running .mark{{fill:var(--s{i})}} .gantt .s{i}.running text{{fill:#fff}}"
         f".gantt .s{i}.committed .mark{{fill:var(--s{i});fill-opacity:.38}} .gantt .s{i}.committed text{{fill:var(--ink)}}"
         f".gantt .s{i}.proposed .mark{{fill:var(--s{i});fill-opacity:.08;stroke:var(--s{i});stroke-width:1.5}}"
         f".gantt .s{i}.proposed text{{fill:var(--ink)}}"
         f".gantt .s{i}.done .mark{{fill:var(--s{i});fill-opacity:.62}} .gantt .s{i}.done text{{fill:#fff}}" for i in (1, 2, 3, 4))}
.gantt .bar:hover .mark,.gantt .bar:focus .mark{{filter:brightness(1.12)}}
.gantt .gap rect{{fill:var(--gapfill);stroke:var(--axis);stroke-width:1}}
.gantt .gap text{{fill:var(--muted);font-size:11px;font-style:italic}}
.legend{{display:flex;flex-wrap:wrap;gap:6px 18px;margin:0 0 8px;color:var(--ink2);font-size:12px;align-items:center}}
.legend .sep{{width:1px;height:14px;background:var(--axis)}}
.legend .sw{{display:inline-block;width:18px;height:11px;border-radius:3px;margin-right:6px;vertical-align:-1px}}
{"".join(f".legend .sw.s{i}.running{{background:var(--s{i})}}" for i in (0, 1, 2, 3))}
.legend .sw.s0.committed{{background:var(--s0);opacity:.38}}
.legend .sw.s0.proposed{{border:1.5px solid var(--s0)}} .legend .sw.gapsw{{border:1px solid var(--axis);background:var(--gapfill)}}
.tip{{position:fixed;pointer-events:none;max-width:420px;background:var(--surface);color:var(--ink);border:1px solid var(--axis);
 border-radius:6px;padding:8px 10px;font-size:12px;line-height:1.4;box-shadow:0 4px 18px rgba(0,0,0,.25);display:none;z-index:9}}
.tableview{{margin-top:10px;color:var(--ink2)}} .tableview summary{{cursor:pointer;font-size:12px}}
.tableview table{{border-collapse:collapse;width:100%;font-size:11.5px;margin-top:6px;font-variant-numeric:tabular-nums}}
.tableview th,.tableview td{{border-bottom:1px solid var(--grid);padding:4px 6px;text-align:left;vertical-align:top;color:var(--ink)}}
.tableview th{{color:var(--ink2);font-weight:600}}
</style>"""
    script = """<script>
(()=>{const tip=document.createElement('div');tip.className='tip';document.currentScript.parentElement.appendChild(tip);
document.querySelectorAll('.gantt [data-tip]').forEach(g=>{
 const show=e=>{tip.innerHTML=g.dataset.tip.split(' · ').map((p,i)=>i==0?'<b>'+p+'</b>':p).join('<br>');tip.style.display='block';
  const r=e.clientX!==undefined?{x:e.clientX,y:e.clientY}:g.getBoundingClientRect();
  tip.style.left=Math.min((r.x||r.left)+14,innerWidth-440)+'px';tip.style.top=((r.y||r.top)+14)+'px'};
 g.addEventListener('mousemove',show);g.addEventListener('focus',show);
 ['mouseleave','blur'].forEach(ev=>g.addEventListener(ev,()=>tip.style.display='none'));});})();
</script>"""
    title = (f'<div class="gtitle"><b>Fleet schedule — {_fmt(h0)} to {_fmt(h1)}</b> '
             f'<span style="color:var(--muted)">· planned {_fmt(_t(m["generated_at"]))} · source '
             f'<code>plan/SCHEDULE.toml</code></span></div>')
    frag = (style + '<div class="viz-root">' + title + "".join(legend) + "".join(s) + "".join(table)
            + script + "</div>")
    page = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            'content="width=device-width,initial-scale=1"><title>SCMD fleet schedule</title></head>'
            '<body style="margin:0;padding:18px;background:#0d0d0d">' + frag + "</body></html>")
    return frag, page


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--schedule", default=str(REPO / "plan" / "SCHEDULE.toml"))
    ap.add_argument("--out", default=str(REPO / "doc" / "fleet-schedule.html"))
    ap.add_argument("--fragment", default="", help="also write the bare chart (for inlining in the deck)")
    a = ap.parse_args()
    data = tomllib.loads(Path(a.schedule).read_text("utf-8"))
    frag, page = render(data)
    Path(a.out).write_text(page, "utf-8")
    if a.fragment:
        Path(a.fragment).write_text(frag, "utf-8")
    print(f"wrote {a.out} ({len(data['block'])} blocks, {len(data.get('gap', []))} gaps)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
