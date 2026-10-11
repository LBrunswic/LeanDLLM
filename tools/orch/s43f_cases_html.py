"""Render /data/scmd/data/s43f_v1/cases/cases.json as a self-contained HTML dashboard.
Orchestrator (fa1a0335), 2026-10-11. Report-only.   python3 s43f_cases_html.py OUT.html"""
import html
import json
import statistics
import sys
from pathlib import Path

C = Path("/data/scmd/data/s43f_v1")
d = json.loads((C / "cases/cases.json").read_text())
RUNS = ["none.seed1", "none.seed2", "lean_core.seed1", "lean_core.seed2", "top100.seed1", "top100.seed2"]
CLS = ["accepted", "decode error", "parse error", "type mismatch", "name used as a tactic", "unknown name",
       "unsolved goals", "tactic failed", "wrong shape", "other", "timeout"]
COL = {"accepted": "#1a7f37", "decode error": "#8250df", "parse error": "#cf222e", "type mismatch": "#d4a72c",
       "name used as a tactic": "#e16f24", "unknown name": "#bf3989", "unsolved goals": "#0969da",
       "tactic failed": "#54aeff", "wrong shape": "#a475f9", "other": "#8c959f", "timeout": "#24292f"}
E = html.escape


def norm(s):
    return " ".join((s or "").split())


def stack(counts, width=100):
    tot = sum(counts.values()) or 1
    segs = "".join(
        f'<span style="width:{100 * counts[k] / tot:.3f}%;background:{COL[k]}" '
        f'title="{E(k)}: {counts[k]:,} ({100 * counts[k] / tot:.1f}%)"></span>'
        for k in CLS if counts.get(k))
    return f'<div class="stack" style="width:{width}%">{segs}</div>'


def legend():
    return '<div class="legend">' + "".join(
        f'<span><i style="background:{COL[k]}"></i>{E(k)}</span>' for k in CLS if k != "timeout") + "</div>"


arms = {}
for r in RUNS:
    a, s = r.split(".seed")
    arms[r] = json.loads((C / f"score-arm/{a}.seed{s}.epoch100.json").read_text())
summ = json.loads((C / "score-headline/SUMMARY.json").read_text())
M = {m["key"]: m for m in summ["measurements"]}
gl = d["goldlen"]
cc = d["complement_classes"]
tot = d["complement_totals"]
n_all = sum(tot.values())


def hist(vals, bins, color):
    n = len(vals)
    out = []
    for lo, hi in bins:
        k = sum(1 for v in vals if lo <= v < hi)
        out.append(f'<div class="hb"><span style="height:{100 * k / n:.1f}%;background:{color}" '
                   f'title="{k} of {n}"></span></div>')
    return "".join(out)


BINS = [(1, 3), (3, 5), (5, 8), (8, 12), (12, 20), (20, 35), (35, 60), (60, 10 ** 6)]
BL = ["1–2", "3–4", "5–7", "8–11", "12–19", "20–34", "35–59", "60+"]


def card(c, i):
    runs = c["runs"]
    cells = "".join(
        f'<td class="h" style="background:rgba(26,127,55,{min(1, 0.15 + runs[r][1] / 60) if runs[r][1] else 0})">'
        f'{runs[r][1]}</td>' for r in RUNS)
    gold_cited = [b for b in c["base"] if b and b in c["gold"]]
    base = ", ".join(f'<b>{E(b)}</b>' if b in gold_cited else E(b) for b in c["base"])
    acc = ""
    for a in c["accepted"]:
        same = norm(a["text"]) == norm(c["gold"])
        badge = '<span class="b g">= gold</span>' if same else '<span class="b n">differs from gold</span>'
        acc += (f'<div class="att ok"><div class="meta">{a["count"]}× accepted · {badge} · '
                f'{", ".join(E(x) for x in a["runs"])}</div><pre>{E(a["text"])}</pre></div>')
    rej = ""
    for r in c["rejected"][:3]:
        body = f'<pre>{E(r["text"])}</pre>' if r["text"] else ""
        rej += (f'<div class="att bad"><div class="meta"><span class="b" style="background:{COL[r["class"]]}">'
                f'{E(r["class"])}</span> {r["count"]}× · <span class="err">{E(r["reason"][:300])}</span></div>{body}</div>')
    nsolved = sum(v[1] for v in runs.values())
    gwords = len(c["gold"].split())
    kind = c["kind"]
    return f'''
<section class="card {kind}" id="{kind[0]}{i}">
 <header><span class="tag {kind}">{"SUCCESS" if kind == "success" else "FAILURE"} {i}</span>
  <h3>{E(c["target"])}</h3><div class="sub">{E(c["module"])} · stratum: {E(c["stratum"])} ·
  {nsolved} of 960 draws accepted · gold proof {gwords} words · BASE {len(c["base"])} premises</div></header>
 <table class="heat"><tr>{"".join(f"<th>{r.replace('.seed', ' s')}</th>" for r in RUNS)}</tr><tr>{cells}</tr></table>
 <div class="row"><div class="lbl">failure mix over its 960 draws</div>{stack(c["classes"])}</div>
 <div class="lbl">Statement</div><pre class="stmt">theorem {E(c["target"].split(".")[-1])} {E(c["statement"] or "")}</pre>
 <div class="lbl">Gold proof (verifier: {E(c["gold_verdict"] or "?")})</div><pre class="gold">{E(c["gold"])}</pre>
 {"<div class='lbl'>Model proofs Lean accepted (most frequent)</div>" + acc if acc else ""}
 <div class="lbl">Most frequent rejected attempts</div>{rej}
 <details><summary>BASE ({len(c["base"])} premises; bold = cited by the gold proof)</summary><p class="base">{base}</p></details>
</section>'''


succ = [c for c in d["cases"] if c["kind"] == "success"]
fail = [c for c in d["cases"] if c["kind"] == "failure"]
acc_vs_gold = sum(1 for c in succ for a in c["accepted"] if norm(a["text"]) == norm(c["gold"]))

kpi = "".join(
    f'<tr><td>{r.replace(".seed", " seed ")}</td><td>{arms[r]["pass@32_complement"]:.4f}</td>'
    f'<td>{arms[r]["pass@128_complement"]:.4f}</td>'
    f'<td>{arms[r]["verdict_counts"]["accepted"] / 160000:.3f}</td>'
    f'<td>{arms[r]["verdict_counts"]["decode_error"] / 160000:.3f}</td></tr>' for r in RUNS)
gain = M["eval.s43f_paired_gain_ci95.lean_core"]["measured"], M["eval.s43f_paired_gain_ci95.top100"]["measured"]

CSS = """
:root{--fg:#1f2328;--mut:#59636e;--bd:#d1d9e0;--bg:#fff;--pan:#f6f8fa}
@media (prefers-color-scheme:dark){:root{--fg:#e6edf3;--mut:#9198a1;--bd:#3d444d;--bg:#0d1117;--pan:#151b23}}
*{box-sizing:border-box}body{font:14px/1.45 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;color:var(--fg);background:var(--bg);margin:0}
.wrap{max-width:1500px;margin:0 auto;padding:20px 28px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:28px 0 10px;border-bottom:1px solid var(--bd);padding-bottom:4px}
.banner{font-style:italic;color:var(--mut);font-size:12.5px;margin-bottom:14px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:14px}
.panel{background:var(--pan);border:1px solid var(--bd);border-radius:8px;padding:12px 14px}
.panel h4{margin:0 0 8px;font-size:13px;text-transform:uppercase;letter-spacing:.04em;color:var(--mut)}
table{border-collapse:collapse}td,th{padding:3px 8px;text-align:right;font-variant-numeric:tabular-nums}
td:first-child,th:first-child{text-align:left}th{color:var(--mut);font-weight:600;font-size:12px}
.big{font-size:26px;font-weight:700}.mut{color:var(--mut)}
.stack{display:flex;height:16px;border-radius:3px;overflow:hidden;background:var(--bd)}.stack span{display:block;height:100%}
.legend{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:12px;color:var(--mut);margin:6px 0}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px;vertical-align:-1px}
.hist{display:flex;gap:4px;align-items:flex-end;height:90px}.hb{flex:1;height:100%;display:flex;align-items:flex-end}
.hb span{display:block;width:100%;border-radius:2px 2px 0 0}.hl{display:flex;gap:4px;font-size:10.5px;color:var(--mut)}.hl span{flex:1;text-align:center}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:18px;align-items:start}
@media (max-width:1100px){.cols{grid-template-columns:1fr}}
.card{border:1px solid var(--bd);border-radius:8px;padding:12px 14px;margin-bottom:14px;background:var(--bg)}
.card.success{border-left:5px solid #1a7f37}.card.failure{border-left:5px solid #cf222e}
.card h3{margin:2px 0;font-size:15px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;word-break:break-all}
.sub{color:var(--mut);font-size:12px}.tag{font-size:11px;font-weight:700;padding:1px 6px;border-radius:10px;color:#fff}
.tag.success{background:#1a7f37}.tag.failure{background:#cf222e}
.heat{margin:8px 0;width:100%;table-layout:fixed}.heat th{font-size:11px;text-align:center}.heat td.h{text-align:center;border:1px solid var(--bd);font-size:12px}
.lbl{font-size:11.5px;font-weight:600;color:var(--mut);text-transform:uppercase;letter-spacing:.03em;margin:8px 0 3px}
.row .lbl{margin-top:2px}
pre{margin:0;padding:6px 8px;background:var(--pan);border:1px solid var(--bd);border-radius:5px;white-space:pre-wrap;word-break:break-word;
 font:12px/1.4 ui-monospace,SFMono-Regular,Menlo,"DejaVu Sans Mono",monospace;max-height:260px;overflow:auto}
pre.gold{border-color:#1a7f3766}.att{margin:4px 0}.att.ok pre{border-color:#1a7f37aa}.att.bad pre{border-color:#cf222e55}
.meta{font-size:12px;margin:2px 0}.err{color:var(--mut);font-family:ui-monospace,monospace;font-size:11.5px}
.b{display:inline-block;font-size:11px;padding:0 6px;border-radius:8px;color:#fff}.b.g{background:#1a7f37}.b.n{background:#0969da}
details{margin-top:8px}summary{cursor:pointer;color:var(--mut);font-size:12px}.base{font-family:ui-monospace,monospace;font-size:11.5px;color:var(--mut)}
.base b{color:var(--fg)}ul.tight{margin:4px 0;padding-left:18px}ul.tight li{margin:2px 0}
nav a{margin-right:10px;font-size:12.5px;color:#4493f8}
"""

page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>[S43f] success and failure cases — 2026-10-11</title><style>{CSS}</style></head><body><div class="wrap">
<h1>[S43f] v5e pilot — 10 successes, 10 failures</h1>
<div class="banner">Analysis deck. Nothing here moves a <code>config/gates.toml</code> threshold, edits an <code>[m]</code> figure, or emits a report.
Every figure names the artifact it was reduced from: draws <code>/data/scmd/data/s43f_v1/draws/*/*/epoch100</code>, verdicts
<code>verdicts/*/*/epoch100.jsonl</code>, scores <code>score-headline/</code> and <code>score-arm/</code>, cases <code>cases/cases.json</code>
(<code>/data/scmd/pm/s43f_cases.py</code>). Generated 2026-10-11.</div>

<div class="grid">
 <div class="panel"><h4>Headline (epoch 100, 881-target floor complement)</h4>
  <table><tr><th>run</th><th>pass@32</th><th>pass@128</th><th>accepted</th><th>decode err.</th></tr>{kpi}</table>
  <p class="mut" style="margin:6px 0 0;font-size:12px">accepted / decode-error columns are shares of all 160,000 draws of the run (all 1,000 targets).
  Paired two-seed gain over <code>none</code> at pass@32, 95% CI: lean_core [{gain[0][0]:+.4f}, {gain[0][1]:+.4f}],
  top100 [{gain[1][0]:+.4f}, {gain[1][1]:+.4f}]. D7 = <b>none</b>: the score marks it unread because the validity rows
  (population fixture not final; R9 rows) are not met, and none is also the rule's default.</p></div>
 <div class="panel"><h4>Where the 881 complement targets stand</h4>
  <div class="big">{881 - d["never_solved"]} <span class="mut" style="font-size:15px">solved by ≥ 1 of 6 runs</span></div>
  <div class="big" style="color:#cf222e">{d["never_solved"]} <span class="mut" style="font-size:15px">never solved in 960 draws</span></div>
  <p class="mut" style="font-size:12px;margin:6px 0 0">Of the solved: {d["strata_sizes"]["robust (all 6 runs)"]} by all six runs,
  {d["strata_sizes"]["partial (2-5 runs)"]} by 2–5, {d["strata_sizes"]["rare (1 run)"]} by one.
  Of the never-solved, the gold proof verifies on {d["never_solved_gold_ok"]}, so those targets can be proved as rendered.</p></div>
 <div class="panel"><h4>Gold-proof length: what gets solved</h4>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
   <div><div class="mut" style="font-size:12px">solved (n={len(gl["solved"])}), median <b>{statistics.median(gl["solved"]):.0f}</b> words</div>
    <div class="hist">{hist(gl["solved"], BINS, "#1a7f37")}</div><div class="hl">{"".join(f"<span>{b}</span>" for b in BL)}</div></div>
   <div><div class="mut" style="font-size:12px">never solved (n={len(gl["never"])}), median <b>{statistics.median(gl["never"]):.0f}</b> words</div>
    <div class="hist">{hist(gl["never"], BINS, "#cf222e")}</div><div class="hl">{"".join(f"<span>{b}</span>" for b in BL)}</div></div>
  </div><p class="mut" style="font-size:12px;margin:6px 0 0">Bars are shares of each group. Words = whitespace-separated pieces of the decoded gold proof.</p></div>
</div>

<h2>How the draws fail</h2>
<div class="panel">
 <div class="lbl">targets solved by some run — {sum(cc["solved"].values()):,} draws</div>{stack(cc["solved"])}
 <div class="lbl">targets never solved — {sum(cc["unsolved"].values()):,} draws</div>{stack(cc["unsolved"])}
 {legend()}
 <ul class="tight mut" style="font-size:12.5px">
 <li><b>decode error</b> ({100 * tot["decode error"] / n_all:.0f}% of complement draws, {100 * cc["unsolved"]["decode error"] / sum(cc["unsolved"].values()):.0f}% on never-solved targets): the sampled
  token sequence is not a well-formed proof in the view's template grammar (a hole filled by a non-name, a template short of a filler), so it never reaches Lean.</li>
 <li><b>parse error</b>: the text reaches Lean and stops parsing, usually because the proof ends mid-term (<code>:= by rw</code>, an unclosed <code>[</code> or <code>⟨</code>);
  "unexpected token '#eval'" is the verifier's next command arriving inside an unfinished proof.</li>
 <li><b>name used as a tactic</b>: a premise name written where a tactic belongs (<code>by Ideal.absNorm_eq_one_iff</code>).</li>
 <li>Classes come from regular expressions over the verifier's reason text (<code>s43f_cases.py:fail_class</code>). They are coarse, and a reason that matches no pattern counts as <b>other</b>.</li>
 </ul>
</div>

<h2>Selection rule</h2>
<div class="panel" style="font-size:13px">Every case is a target in the 881-target floor complement, meaning no single-tactic baseline closes it.
<b>Successes</b>: targets that ≥ 1 run solved at epoch 100. They are stratified so the page does not show only the easy ones: 4 solved by all six runs, 3 by 2–5 runs, 3 by exactly one run.
<b>Failures</b>: targets that no run solved in its 6 × 160 draws and whose gold proof the verifier accepts.
Targets are drawn uniformly within each stratum with <code>random.Random(20261011)</code>.
The heat strip on each card shows how many of a run's 160 draws were accepted. Rejected attempts are grouped by exact text; the most frequent are shown, with at most one decode error.
Within the successes, {acc_vs_gold} of the accepted proofs shown are the gold proof up to whitespace.
<nav style="margin-top:8px">{"".join(f'<a href="#s{i}">S{i}</a>' for i in range(1, 11))} · {"".join(f'<a href="#f{i}">F{i}</a>' for i in range(1, 11))}</nav></div>

<div class="cols"><div><h2 style="color:#1a7f37">Successes</h2>{"".join(card(c, i) for i, c in enumerate(succ, 1))}</div>
<div><h2 style="color:#cf222e">Failures</h2>{"".join(card(c, i) for i, c in enumerate(fail, 1))}</div></div>
</div></body></html>"""
Path(sys.argv[1]).write_text(page, "utf-8")
print("wrote", sys.argv[1], len(page))
