#!/usr/bin/env python3
"""Corpus v6 campaign status deck -> PDF, in the style of 'Leo Brunswic — selected work'."""
import html, tomllib, datetime as dt
from pathlib import Path

OUT = Path("/tmp/v6pdf")
E = html.escape

CSS = (OUT / "fonts/local.css").read_text() + """
@page { size: 1334px 750px; margin: 0 }
* { box-sizing: border-box; margin: 0; padding: 0 }
body { font-family: 'IBM Plex Sans', sans-serif; color: #1c2a47; -webkit-print-color-adjust: exact; print-color-adjust: exact }
.page { width: 1334px; height: 750px; padding: 88px 89px 50px; background: #f4f2ed; position: relative; overflow: hidden; page-break-after: always }
.page.dark { background: #13203b; color: #e9edf5 }
.kick { font-weight: 600; font-size: 15px; letter-spacing: .16em; text-transform: uppercase; color: #b5631e; margin-bottom: 12px }
.dark .kick { color: #f0a35a }
h1 { font-family: 'Source Serif 4', serif; font-weight: 400; font-size: 40px; line-height: 1.12; color: #13203b; letter-spacing: -.3px; margin-bottom: 26px }
.dark h1 { color: #f3f1ec }
h1.big { font-size: 66px; line-height: 1.12; margin: 6px 0 22px }
.lede { font-size: 18px; line-height: 1.45; color: #4f5a70; max-width: 1110px; margin-bottom: 24px }
.dark .lede { color: #b9c3d6 }
.row { display: flex; gap: 22px }
.col { flex: 1; min-width: 0 }
.card { background: #faf8f4; border: 1.5px solid #d8d3c9; border-radius: 9px; padding: 18px 20px }
.card.blue { background: #e3ebf7; border-color: #2f64bf }
.card.orange { background: #f8e8da; border-color: #c9773a }
.card.grey { background: #e7e4dd; border-color: #a9a59c }
.card .n { color: #b5631e; font-weight: 600; font-size: 15px; margin-bottom: 8px }
.card h3 { font-weight: 600; font-size: 19px; color: #13203b; margin-bottom: 7px; line-height: 1.25 }
.card p, .card li { font-size: 15px; line-height: 1.42; color: #4f5a70 }
.card ul { padding-left: 18px }
.arrow { align-self: center; color: #6b6f78; font-size: 18px }
.stats { display: flex; gap: 22px; margin-top: 30px }
.stat { flex: 1; border-top: 1.5px solid #cfcac0; padding-top: 14px }
.stat .v { font-family: 'Source Serif 4', serif; font-size: 46px; color: #2560c0; line-height: 1.05 }
.stat .v.o { color: #b5631e }
.stat .l { font-size: 15.5px; color: #4f5a70; margin-top: 6px; line-height: 1.35 }
table { border-collapse: collapse; width: 100%; font-size: 14.5px }
th { text-align: left; font-weight: 600; color: #13203b; background: #e9e5dd; padding: 8px 12px; border: 1px solid #d3cec4 }
td { padding: 7px 12px; border: 1px solid #d8d3c9; color: #3d4860; vertical-align: top; line-height: 1.35; background: #faf8f4 }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums }
tr.hl td { background: #e3ebf7 }
.dark th { background: #1e2d4f; color: #f0a35a; border-color: #3a4a6b }
.dark td { background: #13203b; color: #c9d1e0; border-color: #3a4a6b }
.side { border-left: 2.5px solid #b5631e; padding-left: 14px; margin-bottom: 16px }
.side b { display: block; color: #13203b; font-weight: 600; font-size: 16px }
.side span { color: #4f5a70; font-size: 15px; line-height: 1.4 }
.note { border-left: 2.5px solid #b5631e; padding: 2px 0 2px 14px; color: #4f5a70; font-size: 14.5px; line-height: 1.45 }
.code { font-family: 'IBM Plex Mono', monospace; font-size: 13.5px; line-height: 1.55; color: #13203b; background: #faf8f4; border: 1.5px solid #d8d3c9; border-radius: 9px; padding: 14px 18px; white-space: pre }
.pill { display: inline-block; font-size: 13px; font-weight: 600; padding: 3px 10px; border-radius: 20px; margin-right: 6px }
.pill.ok { background: #dff0e8; color: #1f7a5c } .pill.run { background: #e3ebf7; color: #2560c0 }
.pill.wait { background: #f8e8da; color: #a2561a } .pill.down { background: #f4dcdc; color: #a33a3a }
.foot { position: absolute; left: 89px; bottom: 26px; font-size: 12.5px; color: #8a8f99 }
.dark .foot { color: #7f8aa3 }
.pnum { position: absolute; right: 89px; bottom: 26px; font-size: 12.5px; color: #8a8f99 }
.threads { position: absolute; left: 89px; right: 89px; bottom: 80px; display: flex; gap: 22px }
.thread { flex: 1; border-top: 2px solid #7f9fe0; padding-top: 16px }
.thread .n { color: #f0a35a; font-weight: 600; font-size: 16px }
.thread b { display: block; color: #fff; font-size: 20px; margin: 8px 0 6px; font-weight: 600 }
.thread span { color: #b9c3d6; font-size: 15px; line-height: 1.4 }
.kv { display: grid; grid-template-columns: 170px 1fr; row-gap: 9px; column-gap: 14px; font-size: 15.5px; line-height: 1.4 }
.kv .k { color: #8a6a4c; font-weight: 600; font-size: 13px; letter-spacing: .08em; text-transform: uppercase; padding-top: 2px }
.kv .v2 { color: #2f3b55 }
"""

pages = []
def page(kick, title, body, dark=False, big=False, foot=""):
    n = len(pages) + 1
    pages.append(f'<section class="page{" dark" if dark else ""}"><div class="kick">{kick}</div>'
                 f'<h1{" class=big" if big else ""}>{title}</h1>{body}'
                 f'<div class="foot">{foot or "SCMD · corpus v6 campaign · status 6 Nov 2026 · analysis, not evidence: figures name their source; the [S50] read is unread"}</div>'
                 f'<div class="pnum">{n}</div></section>')

def stats(items):
    return '<div class="stats">' + "".join(
        f'<div class="stat"><div class="v{" o" if o else ""}">{v}</div><div class="l">{l}</div></div>' for v, l, o in items) + '</div>'

def cards(items, arrows=False):
    out = []
    for i, (n, h, p, cls) in enumerate(items):
        if arrows and i: out.append('<div class="arrow">→</div>')
        out.append(f'<div class="col card {cls}"><div class="n">{n}</div><h3>{h}</h3><p>{p}</p></div>')
    return '<div class="row">' + "".join(out) + '</div>'

def table(head, rows, num=(), hl=()):
    th = "".join(f'<th class="{"num" if i in num else ""}">{h}</th>' for i, h in enumerate(head))
    trs = "".join('<tr class="%s">' % ("hl" if r_i in hl else "") + "".join(
        f'<td class="{"num" if i in num else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>" for r_i, r in enumerate(rows))
    return f'<table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>'

def kv(pairs):
    return '<div class="kv">' + "".join(f'<div class="k">{k}</div><div class="v2">{v}</div>' for k, v in pairs) + '</div>'

def sides(items):
    return "".join(f'<div class="side"><b>{b}</b><span>{s}</span></div>' for b, s in items)

# ---------------------------------------------------------------- 1 title
pages.append('''<section class="page dark"><div class="kick" style="margin-top:12px">SCMD · Corpus v6 campaign · status 6 November 2026</div>
<h1 class="big">Corpus v6: six arms, one read,<br>and two hosts down</h1>
<div class="lede">Generation 1 of the set-conditioned masked-diffusion prover, re-trained on the certified v6b corpus and
read against its control on verified pass@32 at 1× and 3× training. Status at 13:00Z, 6 Nov 2026.</div>
<div class="threads">
<div class="thread"><div class="n">01</div><b>Corpus v6b</b><span>981,826 certified rows; constants as references</span></div>
<div class="thread"><div class="n">02</div><b>Views</b><span>text · tree sidecar · dynamic vocabulary</span></div>
<div class="thread"><div class="n">03</div><b>Architectures</b><span>seven gen-1 arms around one control</span></div>
<div class="thread"><div class="n">04</div><b>Experiments</b><span>the [S50] read and the side studies</span></div>
<div class="thread"><div class="n">05</div><b>Timetable &amp; results</b><span>every GPU, and pass@k so far</span></div>
</div><div class="foot">Analysis deck: every figure names the artifact it was reduced from; results are quoted from their owners' reads.</div><div class="pnum">1</div></section>''')

# ---------------------------------------------------------------- corpus
page("01 · Corpus v6b · how it is built", "One pin, Lean-native extraction, a certified release",
     '<div class="lede">mathlib, FLT and Navier–Stokes/Euler at Lean v4.34.0 and mathlib <code>5ed2965</code>, with Lean core '
     '(Init, Std) as train-only targets. Built by scmd-bench; v6b has the same content as v6a, rebuilt end to end in Lean.</div>'
     + cards([("1", "Sources", "mathlib · FLT (P2M.Sol.*) · NavierStokes-Euler · Init/Std, one toolchain pin", ""),
              ("2", "Extract", "a linter plugin inside each library's own compile — no second elaboration", ""),
              ("3", "Merge &amp; compact", "Lean executables build closure, text, binders and examples into SQLite", ""),
              ("4", "Certify", "Lean checkers issue a rule certificate; the Rust <i>lc</i> checker agrees on every article both decide", "blue"),
              ("5", "Release", "VALIDATE all green; round trip: 30 of 981,826 rows unjudged (kept, within 0.1%)", "")], arrows=True)
     + stats([("981,826", "rows in release v6b <code>2a5b22d5…</code>", False),
              ("2.20 M", "constants: 500 ambient · 111,863 boundary · 2.08 M target", False),
              ("803.7 M", "expression-DAG nodes; elaboration 144,493 s at 16 jobs", False)]))

page("01 · Corpus v6b · what a row is", "A row is references, never spelled names",
     '<div class="row"><div class="col" style="flex:1.15">'
     '<div class="lede" style="margin-bottom:16px">Every constant in a statement or proof is a reference to a constant id. '
     '<code>every_const_node_is_a_reference</code> passes, with 20.2 M proof references mapped. Locals are renamed to dense canonical names.</div>'
     '<div class="code">row 3 · ADEInequality.admissible_E\'3\n\nstatement  ADEInequality.Admissible (ADEInequality.E\' 3)\n'
     '           -- Admissible = const 5 · E\' = const 11\nproof      Or.inr &lt;| Or.inr &lt;| Or.inl rfl\n'
     '           -- 0 premises · defs 5, 11, 2, 8 · 14 ambient ids (Or …)\n\nin the view  Admissible, E\' → index tokens into BASE slots\n'
     '             holding their signatures, e.g. (x₀ : Multiset ℕ+) : Prop</div></div>'
     '<div class="col">'
     + sides([("Statement and proof", "as expression-DAG ids, plus rendered text with spans tying each head to its constant"),
              ("References", "(constant id, role): premise, definition, instance or projection"),
              ("Ambient theory A", "500 Lean-core constants, no theorems — tactic syntax plus a fixed core"),
              ("Splits, design A", "529,986 trainable · 4,098 evaluated · 21,958 held out of training and scoring; every leakage count is 0")])
     + '</div></div>')

page("01 · Corpus v6b · what a training example is", "From 981,826 rows to 556,042 training examples",
     '<div class="row"><div class="col">'
     + table(["field", "budget", "q50", "q90", "q99"],
             [["TARGET statement", "Lt 1,024", "65", "322", "880"],
              ["PROOF (+ eos)", "Ly 512", "24", "173", "435"],
              ["BASE slot", "Lp 256", "79", "512", "1,798"],
              ["slots per example", "k_max 128", "65", "93", "126"],
              ["gold slots", "—", "3", "15", "31"]], num=(2, 3, 4))
     + '<div style="height:16px"></div><div class="note">Tokenizer <b>cst2k_v6</b>, V = 2,560 (2,257 base + 303 merges), Lean\'s own lexer; names are holes. '
       'Disclosed: 2,405 evaluated rows were in its fit text. 21% of slots exceed Lp and are cut.</div></div>'
     '<div class="col" style="flex:.85">'
     + table(["why a row is not an example", "rows"],
             [["private declaration", "155,341"], ["status not written", "95,279"], ["alpha duplicate", "48,225"],
              ["target over Lt", "38,488"], ["Theorems.* family", "29,512"], ["proof over Ly", "20,627"],
              ["uncertified skip list", "14,601"], ["tokenizer refusals", "15,376"]], num=(1,))
     + '</div></div>')

# ---------------------------------------------------------------- views
page("02 · Views · text", "<i>v6b-ml-cst2k-encode</i>: the view every text arm reads",
     '<div class="lede">The flat token view: TARGET, PROOF and up to 128 BASE slots per example, with the 500-constant ambient core shown.</div>'
     + cards([("Used by", "A0 · A1 · A1b · A2 · A5 · A8", "A4 reads it through the tree sidecar", "blue"),
              ("Identity", "view <code>6e3dd3e5…</code>", "splits <code>687e80a6…</code>; pinned in every v6 config", ""),
              ("Build", "11 h 21 min, peak RSS 33.9 GB", "r1 died (SIGSEGV at row ~580k); r2 finished 26 Oct 03:55Z", "")])
     + stats([("556,042", "training examples", False), ("526,399", "universe constants", False), ("1.9 GB", "on disk · <span class='pill ok'>built</span>", False)]))

page("02 · Views · tree sidecar", "The tree sidecar turns each proof into a syntax tree",
     '<div class="lede">A4 denoises syntax-tree constructors and slots instead of tokens — X-067\'s v5e representation carried to v6. '
     'Drawn trees are printed back to text and verified like any other proof.</div>'
     + cards([("Vocabulary", "500 kinds · 587 constructors", "7,324 slots", "blue"),
              ("Coverage", "555,882 of 556,042 rows", "104 rows have no syntax, 56 no tree row; all five eval populations complete", ""),
              ("Build", "32 min at 4 workers", "after a first build died with a RecursionError (<code>b2a92f0</code>)", "")])
     + stats([("45.2 M", "tree nodes", False), ("1.4 GB", "sidecar size", False), ("1.000", "tree gold control accepts · <span class='pill ok'>built</span>", False)]))

page("02 · Views · dynamic vocabulary", "<i>v6b-…-dv-encode</i>: premises by identity, still building",
     '<div class="lede">Each entity in a row gets a per-row dynamic id (|D| = 2,048, provisional) plus explicit statement, term and local links, '
     'so A6 can point at premises by identity rather than by handle.</div>'
     + cards([("1 · Links sidecar", "built by scmd-bench, 5 Nov", "120,419 rows, sha <code>14a7d7e7…</code>; v6a's did not transfer (119 rows changed proof)", "blue"),
              ("2 · Base &amp; fit", "done", "base view <code>60e2cc58…</code>, 620,260 examples; tokenizer cst2k_v6dv fitted", ""),
              ("3 · Encode", "running since 6 Nov 00:13Z", "then splits, population check, capacity, dump", "orange"),
              ("4 · A6", "config re-pin, pre-flight, a card", "the last arm to reach 1×", "grey")], arrows=True)
     + stats([("~45 h", "whole build on node1's CPU, capped at 40 GB", False), ("~Sat 7 Nov", "view lands [derived]", True),
              ("0", "A6 training steps so far · <span class='pill wait'>blocked on view</span>", False)]))

# ---------------------------------------------------------------- arms
ARMS = [
 ("A0 · control", "pilot40m-v6-none · X-081", "The v5e <i>none</i> recipe on v6b",
  "Set-conditioned masked diffusion: an encoder over the BASE slots, a decoder with cross-attention and a pointer head into the slots.",
  [("Recipe", "WSD schedule, peak LR 3e-4, 8×8 micro-batch, bf16, compile + flex, pad weight 0.1, eos terminator"),
   ("Schedule", "8,282 steps/epoch · 1× = epoch 30 (248,460) · 3× = epoch 90 (745,380)"),
   ("Question", "What does <i>none</i> do on v6 at 1× and 3×, with the 500-constant core shown?")],
  [("47.7 M", "parameters", False), ("1× ✓", "drawn, assembled from 8 parts, verified", False), ("paused", "epoch-90 trunk stopped by the top outage", True)]),
 ("A1 · composition / bridge", "pilot40m-v6-a1 · X-080", "The bridge: no arm is read unless A1 passes",
  "Same model as A0; trains on mathlib + init + std only (201,912 rows), index stream only. A1b (X-088) is its filler control.",
  [("Bridge", "A1's pass@32 on the 805 carried mathlib rows must match v5e's <i>none e100</i> within 0.02"),
   ("Drawn", "1× drawn at torch 2.11; byte-identical to the 2.10 draw over all 153,760 records"),
   ("Question", "Composition and repetition: does training on fewer sources help or hurt?")],
  [("201,912", "training rows (A0: 529,986)", False), ("1× ✓", "drawn and verified", False), ("paused", "epoch-90 trunk stopped by the outage", True)]),
 ("A2 · content-normalised loss", "pilot40m-v6-contentnorm · X-086", "Normalise the loss by content, not padding",
  "pad_norm = content; clip_norm 4.929, measured on A0's checkpoint on node1's GPU under deterministic CUDA (R8).",
  [("Question", "Is the proof-length ceiling partly a pad-diluted denominator?"),
   ("Prediction", "the 9–16 and 17+ length bins move; 1–8 does not"),
   ("Placement", "node1, from 6 Nov 12:35Z; pre-flight 956.5 ms/step, 9.65 GB")],
  [("47.7 M", "parameters", False), ("~Mon 9", "1× checkpoint, 07:30Z [derived]", False), ("~Sat 14", "epoch 90, from 956.5 ms/step [derived]", False)]),
 ("A4 · tree diffusion", "pilot40m-v6-tree · X-082", "Denoise syntax trees, not tokens",
  "Tree decoder (pilot_v6_tree) on the tree sidecar with a frontier policy; pad weight 1.0, no eos.",
  [("Question", "Does X-067's tree representation carry to v6? Read as pass@32 by gold-length bin"),
   ("Controls", "tree corrupt control: 3,552 near misses, 0 accepted, 12 failed to print and count as not accepted (ruling A, 5 Nov)"),
   ("Pointer check", "epoch-16 pointer ratio 0.964 on the tree path (the first read, 0.0003, was the instrument)")],
  [("51.9 M", "parameters (587 constructors, 7,324 slots)", False), ("1× ✓", "drawn in 8 parts, verified", False), ("paused", "epoch 90 stopped by the outage", True)]),
 ("A5 · matched autoregressive", "ar40m-v6 · X-085", "Same size, left to right: does diffusion win?",
  "A causal, left-to-right model with A0's parameter count (matched_ar, natural scoring); pad weight 1.0, no eos.",
  [("Question", "Does masked diffusion beat a matched AR model on v6? The pass@k curve from 1 to 128 decides"),
   ("Context", "on v5e every flat AR arm beat flat diffusion on pass@32 (X-074: +0.053), and tree-AR beat tree diffusion"),
   ("Placement", "ws-rtx4090 from 5 Nov 09:41Z; pre-flight 914.9 ms/step, peak PSS 12.9 GB of 31")],
  [("47.7 M", "parameters, equal to A0", False), ("~Sun 8", "1× checkpoint, 01:40Z [derived]", False), ("~Fri 13", "epoch 90, from 914.9 ms/step [derived]", False)]),
 ("A6 · dynamic vocabulary", "pilot40m-v6-dv · X-083", "Present premises by identity",
  "DV tier (pilot_v6_dv) on the DV view: per-row dynamic ids and links; cross-attention initialised at 0.1 (R21).",
  [("Question", "Do dynamic ids beat handles on pass@32 and on the pointer rows?"),
   ("Blocker", "its view: the v6b links sidecar arrived 5 Nov; the encode step runs to ~Sat"),
   ("Then", "config re-pin, pre-flight, and the first free card")],
  [("47.5 M", "parameters", False), ("~Sat 7", "view lands [derived]", True), ("last", "arm to reach 1×", True)]),
 ("A8 · dependency curriculum", "pilot40m-v6-curriculum · X-084", "Teach the foundations first",
  "Three phases: init + std → + mathlib → + FLT and NS-Euler; a phase advances when the union held-out loss changes by under 0.75% over 3 reads.",
  [("Question", "Does a dependency-ordered curriculum beat the full mixture at matched compute?"),
   ("Observed", "phase 2 advanced at step 53,000; step time rose 31% with the full mixture"),
   ("Drawn", "1× in 8 parts: three rentals and ws-rtx4090, assembled byte-checked")],
  [("47.7 M", "parameters", False), ("1× ✓", "drawn and verified", False), ("paused", "epoch 90 stopped by the outage", True)]),
]
for i, (name, cfg, title, desc, kvs, st) in enumerate(ARMS):
    page(f"03 · Architecture {i + 1} of 7 · {name} · {cfg}", title,
         f'<div class="row"><div class="col card blue" style="flex:.9"><h3>What differs from A0</h3><p>{desc}</p></div>'
         f'<div class="col" style="flex:1.4">{kv(kvs)}</div></div>' + stats(st))

# ---------------------------------------------------------------- experiments
page("04 · Experiments · index", "What the campaign runs, and where each stands",
     table(["id", "what", "state, 6 Nov"],
           [["X-080 · X-081 · X-082 · X-084", "A1, A0, A4, A8 — gen-1 arms", "1× drawn and verified; epoch 90 paused (outage)"],
            ["X-085 · X-086", "A5 matched AR · A2 content-norm", "training on ws-rtx4090 and node1"],
            ["X-083", "A6 dynamic vocabulary", "blocked on its view (~Sat)"],
            ["X-087", "eval-only reads on A0: deps removed, length bins, pointer knobs", "drawn and verified"],
            ["X-088 · X-089", "A1b filler control · A0 second seed", "not placed · after the arms"],
            ["X-090 · X-091 · X-092", "Stage B probes · mention-graph bias · DV entry pointer", "done · code partial · code ready"],
            ["X-093", "GRPO commit policy on frozen tree diffusion", "read: prediction not met"],
            ["X-094 · X-095", "competitor benchmark · Claude arms", "pilots done; main round waits for node1"],
            ["X-096", "full GRPO fine-tune of tree diffusion", "read: H2, sharpening with narrowing"],
            ["perf/draw-speed", "bf16 + step cap for [S50b] draws", "measured: no pass@k cost"],
            ["[S50] · [S50b]", "the gen-1 reads at 1× and 3×", "unsigned; waiting on six arms"]], hl=(9,)))

page("04 · Experiments · the decision", "[S50] / [S50b]: each arm against A0 on pass@32",
     '<div class="row"><div class="col">'
     + sides([("What is drawn", "mathlib 160 draws per target, the other four slices 64; l1seq sampler, T 0.7, 512 steps. [S50b] adds bf16 and abort-after-256"),
              ("Decision", "paired target bootstrap: 95% CI excludes 0 and |gain| ≥ 0.02; Holm over a1, a2, a4, a5, a6, a8 vs a0"),
              ("Bridge", "no arm is read unless A1 matches v5e within 0.02"),
              ("Controls", "gold ≥ 0.99 and corrupt = 0 per view and slice; ≤ 1% unverified")])
     + '</div><div class="col card blue"><div class="n">How the 1× draws were made</div>'
     '<h3>Drawn across 10 GPUs, assembled byte-checked</h3><ul>'
     '<li>node1, ws-rtx4090 and up to 7 rented 4090s, jobs split into parts</li>'
     '<li>cross-card identity: 1,280 of 1,280 records, three times; node1 against itself 959 of 959</li>'
     '<li>torch 2.10 = 2.11 on the whole A1 file; the verifier gave identical verdicts</li>'
     '<li>every assembly refuses unless every overlap is byte-identical</li></ul></div></div>'
     + stats([("4 of 7", "runs drawn and verified at 1×", False), ("0", "figures read: the read waits on A2, A5, A6 and the signature", True),
              ("Thu–Mon", "3× checkpoints, once top and third return [derived]", False)]))

page("04 · Experiments · X-093", "A learned commit order does not convert coverage",
     '<div class="lede">A small policy (~8k parameters, 200 GRPO steps) chooses which drawn hole tree diffusion commits each step. '
     'The model\'s weights never change. Pre-registered prediction: pass@1 at least +0.05.</div>'
     + stats([("+0.009", "pass@1, 95% CI [+0.006, +0.013], against a predicted ≥ +0.05", False),
              ("−0.022", "pass@32: coverage traded away", True), ("−0.030", "pass@160", True)])
     + '<div style="height:26px"></div><div class="note">Training-pool gain ≈ 6× the test gain. Owner\'s read, 31 Oct (V6 tree session). '
       'It motivated X-096: fine-tune the denoiser itself.</div>')

page("04 · Experiments · X-096", "Fine-tuning sharpens tree diffusion and narrows it",
     '<div class="row"><div class="col">'
     '<div class="lede" style="margin-bottom:16px">GRPO on X-067\'s own weights, using the sampler\'s exact per-step law, on 417 held-out prompts. '
     'Maintainer\'s hypothesis H1: the steep pass@k slope converts into pass@1. The coverage guard fired at step 100, so step 50 was tested.</div>'
     + table(["881 test targets", "base", "X-096", "Δ [95% CI]"],
             [["pass@1 (primary)", "0.047", "0.068", "+0.021 [+0.015, +0.028]"],
              ["pass@32", "0.197", "0.180", "−0.017 [−0.027, −0.007]"],
              ["pass@160", "0.268", "0.242", "−0.026 [−0.045, −0.007]"]], num=(1, 2), hl=(0,))
     + '</div><div class="col" style="flex:.75">'
     + sides([("Outcome: H2", "sharpening with narrowing; H1 is not supported"),
              ("Where the gain is", "1–7-token proofs +0.164; 8+ tokens do not move"),
              ("Conversion ratio", "0.096, against X-093's 0.04"),
              ("Next, maintainer's choice", "KL-to-base · expert iteration (designed) · frontier-random rollouts")])
     + '</div></div>')

page("04 · Experiments · perf/draw-speed", "bf16 and a step cap make [S50b] draws 3.5–5.5× faster for free",
     '<div class="row"><div class="col">'
     + table(["check", "result"],
             [["exact sampler fixes vs old code", "byte-identical, 1,280 / 1,280 (twice)"],
              ["step-256 cap", "exact censoring: kept rows identical; 1 of 317 solved targets lost"],
              ["bf16 − fp32, A1 1×", "pass@32 −0.0005 [−0.003, +0.002]"],
              ["bf16 + cap − fp32, v5e none", "pass@32 −0.0007 [−0.004, +0.003]; 338 vs 336 solved"],
              ["verifier drift", "6,672 / 6,672 keys agree"]])
     + '</div><div class="col" style="flex:.6">'
     + stats([("3.5×", "bf16 alone, measured on the full slice", False)]) + stats([("~5.5×", "bf16 + cap [derived]", False)])
     + '</div></div>')

page("04 · Experiments · alongside", "Benchmark, A0's knobs and the probes",
     cards([("X-094 · X-095", "Competitor benchmark", "Tactic floor, LeanHammer, open-weight provers and Claude models on the v5e and v6b test sets. Hammer groups 1–2 and all GPU pilots done; the main round waits for node1.", ""),
            ("X-087", "Eval-only reads on A0", "deps removed, gold-length bins, foundation stratum, three pointer knobs. Pointer-first sampling makes ~12× more degenerate repeated-dot proofs; 6 hung Lean.", "blue"),
            ("X-088 · X-089", "Controls still to place", "A1b filler control; A0's second seed, the generation's only variance estimate.", ""),
            ("X-090 – X-092", "Probes", "Stage B probes on v5e (done); a mention graph as an encoder bias (unsigned); A6's entry-pointer escape (CPU).", "")]))

# ---------------------------------------------------------------- timetable
tt = tomllib.loads(Path("/home/maxbrain/LeanDLLM/.claude/worktrees/bridge-cse_01PYdrmz2vusTL3BuQJdVLMg/doc/v6-campaign/timetable.toml").read_text())
T = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
h0, h1, now = T(tt["meta"]["horizon_start"]), T(tt["meta"]["horizon_end"]), T(tt["meta"]["now"])
W, LW, RH, TOP = 1156, 170, 52, 34
PW = W - LW
X = lambda d: LW + max(0, min(1, (d - h0) / (h1 - h0))) * PW
COL = {"train": "#2560c0", "read": "#c9773a", "x": "#2a9a86", "down": "#a9a59c"}
lanes = tt["lane"]; ri = {l["id"]: i for i, l in enumerate(lanes)}
svg = [f'<svg width="{W}" height="{TOP + RH * len(lanes) + 8}" font-family="IBM Plex Sans" font-size="12.5">']
d = h0
while d <= h1:
    x = X(d)
    svg.append(f'<line x1="{x}" y1="{TOP - 6}" x2="{x}" y2="{TOP + RH * len(lanes)}" stroke="#ddd8cf"/>')
    if (d - h0).days % 2 == 0:
        svg.append(f'<text x="{x + 3}" y="{TOP - 12}" fill="#6b6f78">{d.strftime("%d %b")}</text>')
    d += dt.timedelta(days=1)
for l in lanes:
    y = TOP + RH * ri[l["id"]]
    svg.append(f'<text x="0" y="{y + 22}" fill="#13203b" font-weight="600" font-size="14">{E(l["label"].split(" · ")[0])}</text>')
    svg.append(f'<text x="0" y="{y + 39}" fill="#7a7f89" font-size="12">{E(l["label"].split(" · ")[-1] if " · " in l["label"] else "")}</text>')
for b in tt["block"]:
    y = TOP + RH * ri[b["lane"]] + 9; a, e = X(T(b["start"])), X(T(b["end"]))
    c = COL[b["campaign"]]; op = ".55" if b["state"] == "done" else "1"
    svg.append(f'<rect x="{a}" y="{y}" width="{max(e - a, 3)}" height="{RH - 18}" rx="5" fill="{c}" fill-opacity="{op}"/>')
    lab = b["job"].split(":")[0].split("(")[0].strip()
    if e - a > 70:
        svg.append(f'<text x="{a + 7}" y="{y + 22}" fill="#fff" font-weight="600" font-size="12">{E(lab[:int((e - a) / 7.2)])}</text>')
for g in tt["gap"]:
    y = TOP + RH * ri[g["lane"]] + 9; a = X(T(g["start"]))
    svg.append(f'<rect x="{a}" y="{y}" width="{X(h1) - a}" height="{RH - 18}" rx="5" fill="none" stroke="#b9b4aa" stroke-dasharray="4 3"/>')
xn = X(now)
svg.append(f'<line x1="{xn}" y1="{TOP - 8}" x2="{xn}" y2="{TOP + RH * len(lanes)}" stroke="#13203b" stroke-width="2"/>'
           f'<text x="{xn + 4}" y="{TOP + RH * len(lanes) + 4}" fill="#13203b" font-weight="600">now · 6 Nov 13:00Z</text></svg>')
legend = "".join(f'<span style="margin-right:22px;font-size:14px;color:#4f5a70"><span style="display:inline-block;width:12px;height:12px;border-radius:3px;background:{c};margin-right:6px;vertical-align:-1px"></span>{n}</span>'
                 for c, n in [(COL["train"], "training"), (COL["read"], "[S50] read draws"), (COL["x"], "side experiments"), (COL["down"], "host down"), ("#fff;border:1px dashed #b9b4aa", "nothing placed")])
page("05 · Timetable · every GPU, 27 Oct → 16 Nov", "Ten cards, one outage, and the plan to epoch 90",
     f'<div style="margin:-6px 0 12px">{legend} <span style="font-size:13.5px;color:#7a7f89">faded = past · solid = running</span></div>' + "".join(svg)
     + '<div style="height:10px"></div><div class="note" style="font-size:13.5px">Top and third (all four gen-1 trainings) unreachable since ~3–4 Nov. A0, A1, A4 and A8 need ~3–7 more days to epoch 90 once they return. Rented 4090s carried most 1× draws, 1–4 Nov; none since (maintainer: "use what we have").</div>')

# ---------------------------------------------------------------- results chart
data = [("flat diffusion", "#2a9a86", [14.2, 23.1, 26.2]), ("tree diffusion", "#c9773a", [4.8, 19.9, 25.8]),
        ("tree AR", "#2560c0", [22.2, 30.0, 32.5]), ("flat AR", "#7f9fe0", [20.3, 28.4, 31.4]), ("flat block-AR", "#a9a59c", [12.2, 18.9, 21.9])]
cw, ch, base = 640, 330, 360
s = [f'<svg width="{cw}" height="{base + 40}" font-family="IBM Plex Sans">', f'<line x1="0" y1="{base}" x2="{cw}" y2="{base}" stroke="#a9a59c"/>']
gw = cw / 3; bw = 22
for gi, lab in enumerate(["pass@1", "pass@32", "pass@128"]):
    x0 = gi * gw + (gw - bw * len(data) - 4 * (len(data) - 1)) / 2
    for di, (n, c, v) in enumerate(data):
        h = v[gi] / 35 * ch; x = x0 + di * (bw + 4)
        s.append(f'<rect x="{x}" y="{base - h}" width="{bw}" height="{h}" fill="{c}" rx="2"/>'
                 f'<text x="{x + bw / 2}" y="{base - h - 6}" text-anchor="middle" font-size="11.5" fill="#3d4860">{v[gi]:.1f}</text>')
    s.append(f'<text x="{gi * gw + gw / 2}" y="{base + 26}" text-anchor="middle" font-size="15" fill="#4f5a70">{lab}</text>')
s.append("</svg>")
leg = "".join(f'<span style="margin-right:16px;font-size:13.5px;color:#4f5a70"><span style="display:inline-block;width:12px;height:12px;border-radius:3px;background:{c};margin-right:5px;vertical-align:-1px"></span>{n}</span>' for n, c, _ in data)
page("06 · Results · pass@k", "No v6 figure yet; on v5e, order beats representation",
     '<div class="row"><div class="col" style="flex:1.25">'
     '<div style="font-weight:600;font-size:16px;color:#13203b;margin-bottom:8px">Proof rate on the 881 hard v5e test theorems (%), epoch 100, mean of two seeds</div>'
     f'<div style="margin-bottom:6px">{leg}</div>' + "".join(s) + '</div><div class="col" style="flex:.85">'
     + stats([("+5.3 pts", "flat AR over flat diffusion at pass@32 (X-074, owner's read)", False)])
     + stats([("+2.1 pts", "pass@1 from fine-tuning tree diffusion (X-096), at −2.6 pts pass@160", True)])
     + '<div style="height:20px"></div><div class="note">v6 [S50] / [S50b]: not read, not signed. Bars quote WP-M\'s K7/K8 and flat-variant reads; '
       'the pass@128 values are the orchestrator\'s post-hoc reduction of verified verdicts.</div></div></div>')

# ---------------------------------------------------------------- closing
pages.append('<section class="page dark"><div class="kick">06 · What happens next</div><h1>Six arms to 1×, four to epoch 90, then one read</h1>'
             + table(["item", "when", "depends on"],
                     [["A5 1× checkpoint (ws-rtx4090)", "~Sun 8 Nov 01:40Z", "nothing — training"],
                      ["A2 1× checkpoint (node1)", "~Mon 9 Nov 07:30Z", "nothing — training"],
                      ["A6 view, then pre-flight and training", "view ~Sat 7 Nov; 1× ~3 days after a card frees", "a free card"],
                      ["A0 · A1 · A4 · A8 to epoch 90", "~3–7 days after top and third return", "the two hosts — on site"],
                      ["[S50] 1× read", "after A2, A5, A6 are drawn and verified", "population --final and the signature"],
                      ["[S50b] 3× read (bf16 + cap)", "after the epoch-90 checkpoints", "the bridge reference is ready"]])
             + f'<div class="foot">Sources: plan/EXPERIMENTS.md · doc/v6-campaign/ · owners\' read write-ups in Dropbox · /data/scmd/pm logs</div><div class="pnum">{len(pages) + 1}</div></section>')

doc = f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{"".join(pages)}</body></html>'
(OUT / "deck.html").write_text(doc)
print(len(pages), "pages")
