"""The denoising path, made visible: one self-contained HTML page from one trace artifact.

WHAT IT DRAWS, AND WHY EACH FORM WAS PICKED
───────────────────────────────────────────
Three views, because the maintainer asked three different questions and they do not share a form:

  1. **The denoising path** — an LLaDA-style replay of one draw. The proof block starts all
     `<mask>` and fills in confidence order. This is a *time* view: the ordering is the mechanism
     §6 specifies, so the animation IS the finding rather than a decoration of it. Colour carries
     CONFIDENCE, because the order is already carried by the animation and spending the colour
     channel on it again would double-encode what motion already shows.
  2. **The mask sequence across examples** — a heatmap, one row per example, one cell per position,
     the cell's colour being the step that position was finalised at. This is the view R10 is
     visible in: a `<pad>` cascade eats a row from the right and appears as a bright diagonal, and
     an example doing it while its neighbours do not is exactly what a batch-summed counter hides.
  3. **Gold versus denoised** — position-wise, because in masked diffusion both blocks are `Ly`
     long in the SAME coordinate system. That is not true of the AR arm and is not true of ordinary
     text diffing, and it is why this view can be a simple aligned strip rather than an edit script.

Plus Lean's own answer on the rendered candidate, which is the only view here that is about whether
the proof is RIGHT rather than about how it was built.

THE COLOUR ASSIGNMENTS, STATED SO THEY CANNOT DRIFT
───────────────────────────────────────────────────
One sequential ramp — blue, light to dark — used for magnitude, with its own scale legend in every
panel that uses it, naming what that panel's magnitude is (confidence in view 1, step in view 2).
Correct/incorrect is the reserved STATUS pair, and it never appears as colour alone: every cell
that carries it also carries a glyph, and the table view under each panel carries the same values
as text. The only two-series chart on the page — positions remaining against positions held out of
the ranking — uses categorical slots 1 and 2 with a legend, which is the documented adjacent pair.

NO EXTERNAL URL, FOR THE REASON `charts.py` GIVES
─────────────────────────────────────────────────
`[S13].external_urls_max = 0`. Every byte of CSS and JS is in the page; the only fonts named are
ones the operating system already has. This page is not a gated report, but it is looked at over a
tunnel from a node1 that may be egress-restricted, and a dashboard whose chart library fails to load
is a blank rectangle that reads as "no data".

WHY THE INTERACTION IS IN JAVASCRIPT WHEN `charts.py` DRAWS SVG FROM PYTHON
──────────────────────────────────────────────────────────────────────────
`charts.py` renders committed evidence, and a committed chart must be byte-stable — so it is drawn
once, in Python, with fixed coordinates. This page is a diagnostic instrument: its whole value is
that you can scrub the trajectory, pick an example and hover a cell. Those are things a static SVG
cannot do at all. The two therefore have opposite constraints and are deliberately separate
modules; nothing here is emitted into `reports/`.
"""

from __future__ import annotations

import html
import json
from collections.abc import Mapping
from typing import Any, Final

from scmd.eval.trace import SCHEMA

#: Sequential ramp, blue, light -> dark. Magnitude only; every panel using it states its scale.
RAMP: Final[tuple[str, ...]] = ("#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7",
                                "#3987e5", "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281",
                                "#0d366b")


class RenderError(ValueError):
    """An artifact this renderer will not draw."""


def render(artifact: Mapping[str, Any]) -> str:
    """One trace artifact -> one self-contained HTML page.

    A schema this module does not know is REFUSED rather than rendered. The failure mode being
    avoided is specific: a field that changed meaning between versions draws a picture that is
    wrong in a way nobody can see, because a heatmap has no units on it.
    """
    got = artifact.get("schema")
    if got != SCHEMA:
        raise RenderError(
            f"trace artifact schema {got!r}, this renderer reads {SCHEMA}. Refused rather than "
            "drawn: a renamed field renders as a picture that is wrong with no visible symptom.")
    if artifact.get("kind") != "denoise-trace":
        raise RenderError(f"not a denoise trace: kind={artifact.get('kind')!r}")

    ex = list(artifact.get("examples", ()))
    title = (f"SCMD denoising · {artifact.get('run_id', '?')} · "
             f"step {artifact.get('step', '?'):,}" if isinstance(artifact.get("step"), int)
             else f"SCMD denoising · {artifact.get('run_id', '?')}")
    # `</` is the only sequence that can end the script element early; escaping it is what makes
    # embedding JSON in HTML safe without escaping the whole payload into unreadability.
    blob = json.dumps(artifact, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return (f"<title>{html.escape(title)}</title>\n<style>{_CSS}</style>\n"
            f"{_body(artifact, ex)}\n"
            f'<script id="scmd-trace" type="application/json">{blob}</script>\n'
            f"<script>{_JS}</script>\n")


# ══ the static half ══════════════════════════════════════════════════════════════════════════════
def _tile(label: str, value: str, note: str = "") -> str:
    """A stat tile. Proportional figures — `tabular-nums` on a display number reads loose."""
    n = f'<div class="tile-note">{html.escape(note)}</div>' if note else ""
    return (f'<div class="tile"><div class="tile-label">{html.escape(label)}</div>'
            f'<div class="tile-value">{html.escape(value)}</div>{n}</div>')


def _summary(artifact: Mapping[str, Any], ex: list[Mapping[str, Any]]) -> str:
    """The header tiles. Every one of them is provenance or a count — none is a rate to be quoted.

    `token_acc` is a mean over the drawn examples and says so in its note. A handful of examples
    picked to be looked at is not a sample, and the note is what stops the number travelling.
    """
    n = len(ex)
    acc = (sum(float(e.get("token_acc", 0.0)) for e in ex) / n) if n else 0.0
    ver = sum(1 for e in ex if (e.get("verdict") or {}).get("verified"))
    checked = sum(1 for e in ex if e.get("verdict"))
    s = artifact.get("sampler", {})
    step = artifact.get("step")
    tiles = [
        _tile("checkpoint", f"step {step:,}" if isinstance(step, int) else str(step),
              f"epoch {artifact.get('epoch', '?')} · {artifact.get('run_id', '?')}"),
        _tile("arm / tier", f"{artifact.get('arm', '?')} · {artifact.get('tier', '?')}",
              f"{artifact.get('n_params', 0):,} params" if artifact.get("n_params") else ""),
        _tile("examples", str(n), f"{artifact.get('split', '?')}-split, drawn to be looked at"),
        _tile("denoising steps", str(s.get("steps", "?")),
              f"temperature {s.get('temperature', '?')} · "
              f"pad-excluded {str(s.get('exclude_pad_from_ranking', '?')).lower()}"),
        _tile("token agreement", f"{acc:.1%}", "mean over these examples only — not a measurement"),
        _tile("Lean-verified", f"{ver} / {checked}" if checked else "not run",
              "candidates elaborated in the target's own prefix env"),
    ]
    return f'<div class="tiles">{"".join(tiles)}</div>'


def _body(artifact: Mapping[str, Any], ex: list[Mapping[str, Any]]) -> str:
    host = artifact.get("host", "?")
    created = artifact.get("created_at", "")
    opts = "".join(
        f'<option value="{i}">{html.escape(str(e.get("decl", "?")))}'
        f'{" · draw " + str(e.get("draw")) if e.get("draw") else ""}</option>'
        for i, e in enumerate(ex))
    return f"""
<div class="viz-root">
<header>
  <h1>The denoising path</h1>
  <p class="sub">{html.escape(str(artifact.get('run_id', '?')))} ·
     <span class="mono">{html.escape(str(artifact.get('tier', '?')))}</span> ·
     traced on <span class="mono">{html.escape(str(host))}</span> ·
     {html.escape(str(created))}</p>
  <p class="warn"><strong>Not a measurement.</strong> These examples were drawn to be looked at, not
     sampled to be counted. No figure on this page can satisfy a <span class="mono">
     required_measurement</span>; the gated pass@1 is <span class="mono">[S16]</span>'s pre-registered
     probe and it is not this.</p>
  {_summary(artifact, ex)}
</header>

<div class="filters" role="group" aria-label="Example filter">
  <label for="pick">Example</label>
  <select id="pick">{opts}</select>
  <span class="filters-note">scopes the path and the gold-versus-denoised views; the heatmap
    highlights the same row</span>
</div>

<section id="s1">
  <h2>1 · The denoising path</h2>
  <p class="lede">One reverse trajectory replayed. The block starts every position
    <span class="mono">&lt;mask&gt;</span> and fills in <em>confidence order</em>, which is what §6
    specifies: at each step the sampler finalises its most confident masked positions. Colour is the
    confidence a position carried <em>at the moment it was finalised</em> — the end of the
    trajectory has no confidence, because carry-over has collapsed the distribution onto the
    observed id by then.</p>
  <div class="player">
    <button id="play" class="btn" aria-label="Play or pause">▶ Play</button>
    <input id="scrub" type="range" min="0" max="32" value="0" aria-label="Denoising step"/>
    <output id="stepout" class="mono">step 0</output>
    <label class="chk"><input type="checkbox" id="showdiff"/> mark disagreements with gold</label>
    <label class="chk"><input type="checkbox" id="showpad" checked/> show
      <span class="mono">&lt;pad&gt;</span> tail</label>
  </div>
  <div id="legend1"></div>
  <div id="stage" class="stage" aria-live="polite"></div>
  <div class="statrow" id="s1stats"></div>
  <svg id="chart1" class="chart" role="img"
       aria-label="Positions remaining and positions held out of the ranking, per step"></svg>
  <details><summary>Table view — per step</summary><div id="t1" class="tablewrap"></div></details>
</section>

<section id="s2">
  <h2>2 · The mask sequence across examples</h2>
  <p class="lede">One row per example, one cell per proof position, coloured by the step that
    position was finalised at. Light is early, dark is late. The tail of a proof is
    <span class="mono">&lt;pad&gt;</span>, and R10 holds a masked position whose prediction is
    <span class="mono">&lt;pad&gt;</span> out of the ranking — so a healthy row resolves its
    <em>content</em> early and its <em>tail</em> last, and a row that darkens from the right is the
    cascade that rule exists to prevent.</p>
  <div id="legend2"></div>
  <div class="scrollx"><svg id="heat" role="img"
       aria-label="Finalisation step per position, one row per example"></svg></div>
  <div id="heattip" class="tip" hidden></div>
  <details><summary>Table view — per example</summary><div id="t2" class="tablewrap"></div></details>
</section>

<section id="s3">
  <h2>3 · Gold versus denoised</h2>
  <p class="lede">Position-wise, which is exact rather than approximate here: both blocks are
    <span class="mono">Ly</span> tokens long in the same coordinate system, so position
    <span class="mono">i</span> of the candidate is the position the gold proof's token
    <span class="mono">i</span> was supposed to occupy. Agreement is scored over the gold proof's
    live region only — over all
    <span class="mono">Ly</span> positions it would be dominated by both sides emitting
    <span class="mono">&lt;pad&gt;</span>. The corpus writes no
    <span class="mono">&lt;eos&gt;</span>: a proof block is the proof followed by
    <span class="mono">&lt;pad&gt;</span> to <span class="mono">Ly</span>, so the live region ends at
    the last token <span class="mono">render_proof</span> keeps rather than at a terminator.</p>
  <div class="statrow" id="s3stats"></div>
  <div id="strip" class="strip"></div>
  <div class="striplegend">
    <span><span class="swatch" style="background:var(--good)"></span>✓ matches gold</span>
    <span><span class="swatch" style="background:var(--critical)"></span>✗ differs from gold</span>
    <span><span class="swatch" style="background:var(--text-primary);width:3px"></span>
      the gold proof ends here</span>
    <span>hover a cell for the pair; the table below has every disagreement as text</span>
  </div>
  <div class="sources">
    <div><h3>gold</h3><pre id="goldsrc" class="src"></pre></div>
    <div><h3>denoised</h3><pre id="predsrc" class="src"></pre></div>
  </div>
  <details><summary>Table view — disagreeing positions</summary>
    <div id="t3" class="tablewrap"></div></details>
</section>

<section id="s4">
  <h2>4 · What Lean said</h2>
  <p class="lede">The candidate rendered with every pointer resolved to the <em>real</em> constant
    name and elaborated in the target's true prefix environment — the scope where the gold-proof
    oracle scores 1.000, so a failure here is the model's and not the harness's.</p>
  <div id="lean"></div>
</section>
</div>
"""


# ══ CSS ══════════════════════════════════════════════════════════════════════════════════════════
_CSS: Final[str] = """
*,*::before,*::after{box-sizing:border-box}
.viz-root{
  color-scheme:light;
  --surface-1:#fcfcfb; --plane:#f9f9f7;
  --text-primary:#0b0b0b; --text-secondary:#52514e; --muted:#898781;
  --grid:#e1e0d9; --axis:#c3c2b7; --border:rgba(11,11,11,0.10);
  --series-1:#2a78d6; --series-2:#eb6834;
  --good:#0ca30c; --critical:#d03b3b; --warning:#fab219;
  --mask:#e8e7e1;
  font-family:system-ui,-apple-system,"Segoe UI",sans-serif;
  color:var(--text-primary); background:var(--plane);
  max-width:1280px; margin:0 auto; padding:28px 20px 72px;
  line-height:1.55;
}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{
  color-scheme:dark;
  --surface-1:#1a1a19; --plane:#0d0d0d;
  --text-primary:#ffffff; --text-secondary:#c3c2b7; --muted:#898781;
  --grid:#2c2c2a; --axis:#383835; --border:rgba(255,255,255,0.10);
  --series-1:#3987e5; --series-2:#d95926; --mask:#26261f;
}}
:root[data-theme="dark"] .viz-root{
  color-scheme:dark;
  --surface-1:#1a1a19; --plane:#0d0d0d;
  --text-primary:#ffffff; --text-secondary:#c3c2b7; --muted:#898781;
  --grid:#2c2c2a; --axis:#383835; --border:rgba(255,255,255,0.10);
  --series-1:#3987e5; --series-2:#d95926; --mask:#26261f;
}
.viz-root .mono,.viz-root pre,.viz-root .tok{
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
h1{font-size:26px;margin:0 0 4px;letter-spacing:-0.01em}
h2{font-size:17px;margin:0 0 6px;letter-spacing:-0.005em}
h3{font-size:12px;margin:0 0 6px;color:var(--muted);text-transform:uppercase;
   letter-spacing:0.06em;font-weight:600}
.sub{margin:0 0 12px;color:var(--text-secondary);font-size:13px}
.lede{margin:0 0 16px;color:var(--text-secondary);font-size:13.5px;max-width:84ch}
.warn{font-size:12.5px;color:var(--text-secondary);background:var(--surface-1);
  border:1px solid var(--border);border-left:3px solid var(--warning);
  border-radius:0 8px 8px 0;padding:9px 13px;margin:0 0 20px;max-width:84ch}
section{background:var(--surface-1);border:1px solid var(--border);border-radius:12px;
  padding:20px 22px;margin:0 0 20px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(178px,1fr));gap:1px;
  background:var(--border);border:1px solid var(--border);border-radius:10px;overflow:hidden}
.tile{background:var(--surface-1);padding:12px 14px}
.tile-label{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:0.06em}
.tile-value{font-size:22px;font-weight:600;margin-top:2px;letter-spacing:-0.01em}
.tile-note{font-size:11.5px;color:var(--text-secondary);margin-top:2px;line-height:1.35}
.filters{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:0 0 20px;
  background:var(--surface-1);border:1px solid var(--border);border-radius:10px;padding:10px 14px}
.filters label{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:0.06em}
.filters-note{font-size:11.5px;color:var(--muted)}
select,.btn{font:inherit;font-size:13px;padding:5px 9px;border-radius:7px;
  border:1px solid var(--axis);background:var(--surface-1);color:var(--text-primary)}
.btn{cursor:pointer;min-width:88px}
.btn:hover{border-color:var(--series-1)}
.player{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:0 0 12px}
.player input[type=range]{flex:1 1 260px;min-width:200px;accent-color:var(--series-1)}
.chk{display:flex;align-items:center;gap:5px;font-size:12.5px;color:var(--text-secondary);
  text-transform:none;letter-spacing:0}
output{font-size:12.5px;color:var(--text-secondary);min-width:86px}
.stage{background:var(--plane);border:1px solid var(--border);border-radius:9px;
  padding:14px 16px;min-height:230px;max-height:460px;overflow:auto;
  font-size:12.5px;line-height:2.0;white-space:pre-wrap;word-break:break-word}
.tok{border-radius:2px;padding:0 1px 1px;border-bottom:3px solid transparent}
.tok.m{color:var(--mask);background:var(--mask);border-radius:2px;border-bottom-color:transparent;
  letter-spacing:-0.5px}
.tok.just{background:color-mix(in srgb,var(--series-2) 18%,transparent);
  box-shadow:0 0 0 1px var(--series-2)}
.tok.bad{text-decoration:underline wavy var(--critical);text-underline-offset:2px}
.tok.pad{color:var(--muted);opacity:.45}
.legend{display:flex;align-items:center;gap:10px;flex-wrap:wrap;font-size:11.5px;
  color:var(--text-secondary);margin:0 0 12px}
.ramp{display:flex;height:9px;border-radius:5px;overflow:hidden;width:150px}
.ramp i{flex:1}
.swatch{display:inline-block;width:10px;height:10px;border-radius:3px;
  vertical-align:-1px;margin-right:4px}
.statrow{display:flex;gap:20px;flex-wrap:wrap;font-size:12.5px;color:var(--text-secondary);
  margin:12px 0}
.statrow b{color:var(--text-primary);font-weight:600}
.chart{width:100%;height:180px;display:block;margin-top:6px}
.scrollx{overflow-x:auto;overflow-y:hidden;padding-bottom:4px}
#heat{display:block}
.tip{position:fixed;z-index:9;pointer-events:none;background:var(--surface-1);
  border:1px solid var(--axis);border-radius:7px;padding:7px 9px;font-size:12px;
  box-shadow:0 4px 14px rgba(0,0,0,.18);max-width:320px}
.strip{display:flex;flex-wrap:wrap;gap:2px;margin:8px 0 8px;align-items:center}
.cell{width:9px;height:16px;border-radius:2px}
.edge{width:3px;height:22px;background:var(--text-primary);border-radius:1px;margin:0 3px}
.striplegend{display:flex;gap:16px;flex-wrap:wrap;font-size:11.5px;color:var(--text-secondary);
  margin:0 0 20px}
.sources{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:18px}
.src{background:var(--plane);border:1px solid var(--border);border-radius:9px;
  padding:12px 14px;font-size:12px;line-height:1.6;overflow-x:auto;white-space:pre;margin:0;
  max-height:340px}
details{margin-top:14px}
summary{cursor:pointer;font-size:12.5px;color:var(--text-secondary)}
.tablewrap{overflow-x:auto;margin-top:10px}
table{border-collapse:collapse;font-size:12px;font-variant-numeric:tabular-nums;width:100%}
th,td{text-align:right;padding:4px 9px;border-bottom:1px solid var(--grid);white-space:nowrap}
th{color:var(--muted);font-weight:600;text-align:right}
th:first-child,td:first-child{text-align:left}
td.l,th.l{text-align:left}
.verdict{border:1px solid var(--border);border-radius:10px;padding:14px 16px;margin-bottom:12px;
  background:var(--plane)}
.badge{display:inline-flex;align-items:center;gap:5px;font-size:12px;font-weight:600;
  border-radius:999px;padding:2px 10px;border:1px solid currentColor}
.badge.ok{color:var(--good)} .badge.no{color:var(--critical)}
.errs{margin:10px 0 0;padding:0;list-style:none}
.errs li{background:var(--surface-1);border:1px solid var(--border);border-left:3px solid
  var(--critical);border-radius:0 7px 7px 0;padding:8px 11px;margin-bottom:6px;font-size:12px;
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre-wrap;
  word-break:break-word}
.kv{font-size:12.5px;color:var(--text-secondary)}
.kv b{color:var(--text-primary)}
@media (prefers-reduced-motion:reduce){.tok{transition:none}}
"""


# ══ JS ═══════════════════════════════════════════════════════════════════════════════════════════
_JS: Final[str] = r"""
(function(){
"use strict";
const D = JSON.parse(document.getElementById('scmd-trace').textContent);
const EX = D.examples || [];
const RAMP = ["#cde2fb","#b7d3f6","#9ec5f4","#86b6ef","#6da7ec","#5598e7","#3987e5",
              "#2a78d6","#256abf","#1c5cab","#184f95","#104281","#0d366b"];
const MASK_ID = D.mask_id, PAD_ID = D.pad_id, EOS_ID = D.eos_id;
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

// The ramp is indexed by a fraction in [0,1]. `t` is clamped rather than wrapped: a confidence of
// exactly 1.0 must land on the last step and not back on the first.
function ramp(t){
  if (!isFinite(t)) t = 0;
  const i = Math.min(RAMP.length - 1, Math.max(0, Math.round(t * (RAMP.length - 1))));
  return RAMP[i];
}
const maxStep = EX.length ? Math.max(...EX.map(e => e.steps_taken || 1)) : 1;

// ── token display ───────────────────────────────────────────────────────────────────────────────
// S4's layout codec: `▁` is one space (Metaspace) and `↵<n>` is a newline plus an n-space indent.
// Both markers occur 0 times in mathlib, which is what makes this substitution unambiguous.
//
// THE LEADING METASPACE IS PART OF THE NEWLINE TOKEN. The real artifact tokenises the marker as
// `▁↵2`, not `↵2` — the codec writes ` ↵n ` with spaces around it and BPE merges the leading one in.
// An anchored /^↵(\d+)$/ therefore matched nothing on real data, every newline rendered as literal
// text, and panel 1 was one unbroken wall of tokens. Allow the prefix.
function display(text){
  const nl = /^▁?↵(\d+)▁?$/.exec(text);
  if (nl) return {br:true, text:' '.repeat(Math.min(40, parseInt(nl[1], 10)))};
  return {br:false, text:text.replace(/▁/g, ' ')};
}

function cur(){ return EX[parseInt($('#pick').value, 10) || 0] || EX[0]; }

// ── view 1: the path ────────────────────────────────────────────────────────────────────────────
function drawStage(step){
  const e = cur(); if (!e) return;
  const showDiff = $('#showdiff').checked, showPad = $('#showpad').checked;
  const out = [];
  for (const t of e.tokens){
    // The absorbing property: a position shows its token once the trajectory has reached the step
    // it was finalised at, and `<mask>` before that. No frame is stored — this IS the frame.
    const on = t.s > 0 && t.s <= step;
    if (!showPad && t.i === PAD_ID && on) continue;
    if (t.i === EOS_ID && on && !showPad) { out.push('<span class="tok pad">⏎eos</span>'); continue; }
    if (!on){
      // A FIXED-WIDTH block, not the gold token's width. Sizing the placeholder from `t.gt` was the
      // first version and it leaks the answer: the silhouette of the proof is visible before the
      // sampler has decided any of it, so the animation shows the model converging onto a shape the
      // viewer was already given. The model does not see gold; neither should the frame.
      out.push('<span class="tok m" title="position ' + t.p + ' · masked">██</span>');
      continue;
    }
    const d = display(t.t);
    if (d.br){ out.push('<br>' + '<span class="tok">' + esc(d.text) + '</span>'); continue; }
    const cls = ['tok'];
    if (t.s === step) cls.push('just');
    if (showDiff && t.i !== t.g) cls.push('bad');
    if (t.i === PAD_ID) cls.push('pad');
    // Confidence rides an UNDERLINE, not a fill. Filling every token was the first version and it
    // produced a wall of saturated blue with the proof unreadable inside it — the "thick saturated
    // blocks" anti-pattern exactly. A 3px rule under the token is a small mark, the text keeps its
    // ink, and the ordering still reads as a heat strip along the line.
    const bar = t.i === PAD_ID ? '' : ';border-bottom:3px solid ' + ramp(t.c);
    out.push('<span class="' + cls.join(' ') + '" style="' + bar.slice(1) + '" title="'
             + 'position ' + t.p + ' · step ' + t.s + ' · confidence ' + t.c.toFixed(3)
             + (t.i !== t.g ? ' · gold ' + esc(t.gt) : ' · matches gold') + '">'
             + (esc(d.text) || '·') + '</span>');
  }
  $('#stage').innerHTML = out.join('');
  $('#stepout').textContent = 'step ' + step + ' / ' + (e.steps_taken || maxStep);

  const done = e.tokens.filter(t => t.s > 0 && t.s <= step).length;
  const st = (e.steps || []).find(r => r.step === step);
  $('#s1stats').innerHTML =
    '<span>resolved <b>' + done + '</b> / ' + e.tokens.length + '</span>'
    + (st ? '<span>finalised this step <b>' + st.taken + '</b></span>'
          + '<span>held out of ranking (<span class="mono">&lt;pad&gt;</span>) <b>'
          + st.pad_blocked + '</b></span>'
          + '<span>mean confidence <b>' + st.mean_conf.toFixed(3) + '</b></span>' : '')
    + '<span>carry-over disagreements, this example, whole trajectory <b>'
    + e.would_revise + '</b></span>'
    + '<span>finalised unordered <b>' + e.forced + '</b></span>';
}

function legend1(){
  $('#legend1').innerHTML =
    '<div class="legend"><span>confidence at finalisation</span>'
    + '<span class="mono">low</span><span class="ramp">'
    + RAMP.map(c => '<i style="background:' + c + '"></i>').join('')
    + '</span><span class="mono">high</span>'
    + '<span style="margin-left:14px"><span class="swatch" style="background:var(--mask)"></span>'
    + 'still masked</span>'
    + '<span><span class="swatch" style="background:transparent;'
    + 'box-shadow:0 0 0 1px var(--series-2)"></span>finalised at this step</span></div>';
}

// ── view 1b: remaining vs pad-blocked, per step ─────────────────────────────────────────────────
function drawChart1(){
  const e = cur(); if (!e) return;
  const rows = e.steps || [];
  const svg = $('#chart1'), W = svg.clientWidth || 900, H = 180;
  const L = 46, R = 116, T = 12, B = 26;
  if (!rows.length){ svg.innerHTML = ''; return; }
  const maxY = Math.max(1, ...rows.map(r => Math.max(r.remaining, r.pad_blocked)));
  const x = i => L + (rows.length < 2 ? 0 : i * (W - L - R) / (rows.length - 1));
  const y = v => T + (H - T - B) * (1 - v / maxY);
  const path = key => rows.map((r, i) => (i ? 'L' : 'M') + x(i).toFixed(1) + ' '
                                          + y(r[key]).toFixed(1)).join(' ');
  const ticks = [0, Math.round(maxY / 2), maxY].map(v =>
    '<line x1="' + L + '" y1="' + y(v) + '" x2="' + (W - R) + '" y2="' + y(v)
    + '" stroke="var(--grid)" stroke-width="1"/>'
    + '<text x="' + (L - 8) + '" y="' + (y(v) + 4)
    + '" text-anchor="end" font-size="10" fill="var(--muted)">' + v + '</text>').join('');
  const last = rows[rows.length - 1];
  // Both series end near zero, so their direct labels land on the same pixel and overprint. Nudge
  // them apart when they are closer than a line — the alternative, dropping to a legend box, loses
  // the direct label the anti-patterns file asks for on a two-series chart.
  let ya = y(last.remaining) + 4, yb = y(last.pad_blocked) + 4;
  if (Math.abs(ya - yb) < 14){ const m = (ya + yb) / 2; ya = m - 7; yb = m + 7; }
  svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
  svg.innerHTML = ticks
    + '<path d="' + path('remaining') + '" fill="none" stroke="var(--series-1)" stroke-width="2"/>'
    + '<path d="' + path('pad_blocked') + '" fill="none" stroke="var(--series-2)" stroke-width="2"/>'
    + '<text x="' + (W - R + 8) + '" y="' + ya
    + '" font-size="11" fill="var(--series-1)">still masked</text>'
    + '<text x="' + (W - R + 8) + '" y="' + yb
    + '" font-size="11" fill="var(--series-2)">held out (&lt;pad&gt;)</text>'
    + '<line x1="' + L + '" y1="' + (H - B) + '" x2="' + (W - R) + '" y2="' + (H - B)
    + '" stroke="var(--axis)" stroke-width="1"/>'
    + '<text x="' + L + '" y="' + (H - 8) + '" font-size="10" fill="var(--muted)">step 1</text>'
    + '<text x="' + (W - R) + '" y="' + (H - 8)
    + '" text-anchor="end" font-size="10" fill="var(--muted)">step ' + rows[rows.length - 1].step
    + '</text>';

  $('#t1').innerHTML = '<table><thead><tr><th class="l">step</th><th>finalised</th>'
    + '<th>held out &lt;pad&gt;</th><th>still masked</th><th>mean confidence</th>'
    + '<th class="l">nothing rankable</th></tr></thead><tbody>'
    + rows.map(r => '<tr><td class="l">' + r.step + '</td><td>' + r.taken + '</td><td>'
        + r.pad_blocked + '</td><td>' + r.remaining + '</td><td>' + r.mean_conf.toFixed(4)
        + '</td><td class="l">' + (r.unrankable ? 'yes' : '') + '</td></tr>').join('')
    + '</tbody></table>';
}

// ── view 2: the heatmap ─────────────────────────────────────────────────────────────────────────
const CW = 3, RH = 22, GAP = 4, LBL = 210;
function drawHeat(){
  if (!EX.length) return;
  const ly = EX[0].tokens.length;
  const W = LBL + ly * CW + 16, H = EX.length * (RH + GAP) + 26;
  const svg = $('#heat');
  svg.setAttribute('width', W); svg.setAttribute('height', H);
  svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
  const sel = parseInt($('#pick').value, 10) || 0;
  let s = '';
  EX.forEach((e, r) => {
    const y0 = r * (RH + GAP);
    const nm = e.decl.length > 30 ? e.decl.slice(0, 29) + '…' : e.decl;
    s += '<text x="0" y="' + (y0 + 15) + '" font-size="11" fill="'
       + (r === sel ? 'var(--text-primary)' : 'var(--text-secondary)')
       + '" font-weight="' + (r === sel ? '600' : '400')
       + '" font-family="ui-monospace,Menlo,monospace">' + esc(nm) + '</text>';
    if (r === sel)
      s += '<rect x="' + (LBL - 4) + '" y="' + (y0 - 2) + '" width="' + (ly * CW + 8)
         + '" height="' + (RH + 4) + '" fill="none" stroke="var(--series-2)" stroke-width="2"'
         + ' rx="4"/>';
    // One rect per RUN of equal step, not per position: adjacent positions finalised at the same
    // step are the common case (the quota takes several at once), so this is typically ~steps
    // rects per row instead of Ly and the DOM stays small enough to hover smoothly.
    let i = 0;
    while (i < e.tokens.length){
      let j = i; const st = e.tokens[i].s;
      while (j + 1 < e.tokens.length && e.tokens[j + 1].s === st) j++;
      const t = e.steps_taken > 1 ? (st - 1) / (e.steps_taken - 1) : 0;
      s += '<rect class="hc" data-r="' + r + '" data-p="' + i + '" data-q="' + j
         + '" x="' + (LBL + i * CW) + '" y="' + y0 + '" width="' + ((j - i + 1) * CW)
         + '" height="' + RH + '" fill="' + ramp(t) + '"/>';
      i = j + 1;
    }
    // Where the gold proof ends, as a TICK at the boundary rather than a rule along the tail. The
    // rule was the first version and it was invisible: gold_len is 4-58 of 384, so the "tail" is
    // 85-99% of the row and a 2px line under almost the whole row reads as a border.
    s += '<rect x="' + (LBL + e.gold_len * CW - 1) + '" y="' + (y0 - 3) + '" width="2" height="'
       + (RH + 6) + '" fill="var(--text-primary)" rx="1"/>';
  });
  const yb = EX.length * (RH + GAP) + 12;
  s += '<text x="' + LBL + '" y="' + yb + '" font-size="10" fill="var(--muted)">position 0</text>'
     + '<text x="' + (LBL + ly * CW) + '" y="' + yb
     + '" text-anchor="end" font-size="10" fill="var(--muted)">' + ly + '</text>';
  svg.innerHTML = s;

  $('#legend2').innerHTML =
    '<div class="legend"><span>step finalised</span><span class="mono">first</span>'
    + '<span class="ramp">' + RAMP.map(c => '<i style="background:' + c + '"></i>').join('')
    + '</span><span class="mono">last</span>'
    + '<span style="margin-left:14px"><span class="swatch" style="background:var(--text-primary);'
    + 'width:3px"></span>gold proof ends here — the rest is the '
    + '<span class="mono">&lt;pad&gt;</span> tail</span></div>';

  $('#t2').innerHTML = '<table><thead><tr><th class="l">declaration</th><th>K</th>'
    + '<th>gold tokens</th><th>emitted (live)</th><th>agreement</th><th>steps</th>'
    + '<th>unordered</th><th class="l">Lean</th></tr></thead><tbody>'
    + EX.map(e => '<tr><td class="l"><span class="mono">' + esc(e.decl) + '</span></td><td>'
        + e.k + '</td><td>' + e.gold_len + '</td><td>' + e.pred_len + '</td><td>'
        + (e.token_acc * 100).toFixed(1) + '%</td><td>' + e.steps_taken + '</td><td>'
        + e.forced + '</td><td class="l">' + verdictText(e) + '</td></tr>').join('')
    + '</tbody></table>';
}

function verdictText(e){
  if (e.render_error) return '✗ render error';
  if (!e.verdict) return '—';
  return (e.verdict.verified ? '✓ verified' : '✗ ' + (e.verdict.status || 'failed'));
}

// The hit area is the whole run rect, which is at least CW px wide and RH tall; the tooltip is an
// enhancement and never the only way to read a value — the table view under this panel has all of
// it as text.
(function heatHover(){
  const tip = $('#heattip');
  $('#heat').addEventListener('mousemove', ev => {
    const el = ev.target.closest('.hc');
    if (!el){ tip.hidden = true; return; }
    const e = EX[+el.dataset.r], p = +el.dataset.p, q = +el.dataset.q, t = e.tokens[p];
    tip.hidden = false;
    tip.style.left = Math.min(window.innerWidth - 330, ev.clientX + 14) + 'px';
    tip.style.top = (ev.clientY + 16) + 'px';
    tip.innerHTML = '<b class="mono">' + esc(e.decl) + '</b><br>positions ' + p + '&ndash;' + q
      + '<br>finalised at step <b>' + t.s + '</b><br>confidence '
      + t.c.toFixed(3) + '<br><span class="mono">' + esc(t.t) + '</span>'
      + (t.i === t.g ? ' <span style="color:var(--good)">✓ matches gold</span>'
                     : ' <span style="color:var(--critical)">✗ gold ' + esc(t.gt) + '</span>');
  });
  $('#heat').addEventListener('mouseleave', () => { tip.hidden = true; });
})();

// ── view 3: gold versus denoised ────────────────────────────────────────────────────────────────
function drawDiff(){
  const e = cur(); if (!e) return;
  const n = e.gold_len;
  $('#s3stats').innerHTML =
    '<span>agreement over the gold live region <b>' + (e.token_acc * 100).toFixed(1) + '%</b> ('
    + e.n_match + ' / ' + n + ')</span>'
    + '<span>gold tokens <b>' + n + '</b></span>'
    + '<span>emitted before the <span class="mono">&lt;pad&gt;</span> tail <b>' + e.pred_len
    + '</b>' + (e.pred_len >= e.tokens.length
                ? ' <span style="color:var(--critical)">— never terminated</span>' : '')
    + '</span>'
    + '<span>premises selected <b>' + e.pred_slots.length + '</b> of ' + e.k
    + ' slots, gold cites ' + e.gold_slots.length + '</span>';

  // The union of the two live regions, so an over-running candidate is visible rather than cropped
  // at the gold length — the model not terminating IS the finding at this checkpoint. The gold
  // boundary is marked so "wrong" and "past the answer" are not the same colour with no divider.
  const lim = Math.min(e.tokens.length, Math.max(n, e.pred_len));
  $('#strip').innerHTML = e.tokens.slice(0, lim).map(t =>
    (t.p === n && n < lim
      ? '<div class="edge" title="the gold proof ends here; everything right of this is the '
        + 'candidate running on"></div>' : '')
    + '<div class="cell" style="background:' + (t.i === t.g ? 'var(--good)' : 'var(--critical)')
    + '" title="position ' + t.p + (t.i === t.g ? ' · matches: ' + esc(t.t)
        : ' · got ' + esc(t.t) + ', gold ' + esc(t.gt)) + '">'
    + (t.i === t.g ? '' : '') + '</div>').join('')
    + (lim ? '' : '<span class="kv">no live tokens</span>');

  $('#goldsrc').textContent = e.gold_source || '(none)';
  $('#predsrc').textContent = e.render_error
    ? 'render refused: ' + e.render_error : (e.pred_source || '(empty)');

  const bad = e.tokens.slice(0, lim).filter(t => t.i !== t.g);
  $('#t3').innerHTML = '<table><thead><tr><th class="l">position</th><th>step</th>'
    + '<th>confidence</th><th class="l">emitted</th><th class="l">gold</th></tr></thead><tbody>'
    + (bad.length ? bad.slice(0, 400).map(t => '<tr><td class="l">' + t.p + '</td><td>' + t.s
        + '</td><td>' + t.c.toFixed(3) + '</td><td class="l"><span class="mono">' + esc(t.t)
        + '</span></td><td class="l"><span class="mono">' + esc(t.gt) + '</span></td></tr>').join('')
       : '<tr><td class="l" colspan="5">every position agrees</td></tr>')
    + '</tbody></table>'
    + (bad.length > 400 ? '<p class="kv">' + (bad.length - 400)
       + ' further disagreements not listed</p>' : '');
}

// ── view 4: Lean ────────────────────────────────────────────────────────────────────────────────
function drawLean(){
  if (!EX.some(e => e.verdict)){
    $('#lean').innerHTML = '<p class="kv">No verifier was attached to this trace — it was produced '
      + 'with <span class="mono">--no-lean</span> or on a host with no REPL. The trajectory views '
      + 'above are unaffected; only this panel needed Lean.</p>';
    return;
  }
  $('#lean').innerHTML = EX.map(e => {
    const v = e.verdict;
    if (!v && !e.render_error) return '';
    const ok = v && v.verified;
    const errs = (v && v.errors || []).map(m => '<li>' + esc(m) + '</li>').join('');
    return '<div class="verdict"><div style="display:flex;gap:12px;align-items:center;'
      + 'flex-wrap:wrap"><span class="badge ' + (ok ? 'ok">✓ verified' : 'no">✗ '
      + esc((v && v.status) || 'render error')) + '</span>'
      + '<span class="mono" style="font-size:12.5px">' + esc(e.decl) + '</span></div>'
      + (v ? '<p class="kv" style="margin:9px 0 0">closed <b>' + (v.correct ? 'yes' : 'no')
          + '</b> · admissible <b>' + (v.admissible ? 'yes' : 'no')
          + '</b> · axioms ok <b>' + (v.axioms_ok ? 'yes' : 'no')
          + '</b> · sorries <b>' + v.n_sorries + '</b> · '
          + (v.error_line != null ? 'first error at line <b>' + v.error_line + '</b>, column <b>'
             + v.error_column + '</b> · ' : '')
          + '<b>' + v.elapsed_s + '</b>s'
          + (v.outside_base && v.outside_base.length
             ? '<br>cites outside BASE: <span class="mono">' + esc(v.outside_base.join(', '))
               + '</span>' : '')
          + '</p>' : '')
      + (e.render_error ? '<ul class="errs"><li>' + esc(e.render_error) + '</li></ul>' : '')
      + (errs ? '<ul class="errs">' + errs + '</ul>' : '')
      + '</div>';
  }).join('');
}

// ── the player ──────────────────────────────────────────────────────────────────────────────────
let timer = null;
function stop(){ if (timer){ clearInterval(timer); timer = null; $('#play').textContent = '▶ Play'; } }
function play(){
  const e = cur(); if (!e) return;
  stop();
  if (+$('#scrub').value >= (e.steps_taken || maxStep)) $('#scrub').value = 0;
  $('#play').textContent = '❚❚ Pause';
  timer = setInterval(() => {
    const v = +$('#scrub').value + 1;
    if (v > (e.steps_taken || maxStep)) { stop(); return; }
    $('#scrub').value = v; drawStage(v);
  }, 260);
}

function selectExample(step){
  const e = cur(); if (!e) return;
  stop();
  const last = e.steps_taken || maxStep;
  $('#scrub').max = last;
  // Land on the FINISHED proof, not on a blank block: opening to an all-`<mask>` panel looks like
  // a page that failed to load. Scrub left to watch it build.
  $('#scrub').value = step == null ? last : Math.max(0, Math.min(last, step));
  drawStage(+$('#scrub').value); drawChart1(); drawDiff(); drawHeat();
}

// `#ex=2&s=8` opens on one example at one frame. A trajectory is the kind of thing you point at in
// a message ("look at step 8 of the third one"), and without this the only way to say that is prose.
function fromHash(){
  const h = new URLSearchParams(location.hash.replace(/^#/, ''));
  const ex = parseInt(h.get('ex'), 10);
  if (Number.isFinite(ex) && ex >= 0 && ex < EX.length) $('#pick').value = String(ex);
  const s = parseInt(h.get('s'), 10);
  return Number.isFinite(s) ? s : null;
}
function toHash(){
  location.replace('#ex=' + $('#pick').value + '&s=' + $('#scrub').value);
}

$('#pick').addEventListener('change', () => { selectExample(); toHash(); });
$('#scrub').addEventListener('input', () => { stop(); drawStage(+$('#scrub').value); toHash(); });
$('#play').addEventListener('click', () => timer ? stop() : play());
$('#showdiff').addEventListener('change', () => drawStage(+$('#scrub').value));
$('#showpad').addEventListener('change', () => drawStage(+$('#scrub').value));
window.addEventListener('resize', drawChart1);
window.addEventListener('hashchange', () => selectExample(fromHash()));

legend1(); selectExample(fromHash()); drawLean();
})();
"""


__all__ = ["RAMP", "RenderError", "render"]
