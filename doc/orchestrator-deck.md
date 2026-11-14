# SCMD fleet — the week ahead · 2026-11-14 (15:00Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session b4b5d23f; previous deck in git history.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by itself. **Outlined** =
proposed. **Grey** = unfilled, reason on hover. Every ETA is derived from a measured rate or a design estimate.

**What the chart says.**

- **5 of 6 cards are working.** ws-rtx4090 is unreachable since 11 Nov (Jiaming is working on it).
- **node1**: A2 reaches epoch 90 ~17:00Z today; **A1's [S50b] 3× draws start by themselves** after it (~1 day).
- **top** (stable since 11 Nov): GPU0 trains **A6, now past 1×** (epoch 90 ~Sat 21); GPU1 draws the **class-term
  re-draw** (to ~Sun 15 06:30Z), then **A6's 1× read** once the V6b specialist emits it.
- **third crash-loops but advances**: 4 reboots on 13–14 Nov, roughly every 5–9 h under load. Net progress is only
  **~13k steps/day for A8 and ~18k/day for A4**, so at this rate **A8 needs ~29 days and A4 ~19 days** to epoch 90 —
  the slowest arms of the read by far (D5).

## 2 · Decisions that fill the gaps

| decision | card · when | cost | why it is the maintainer's |
|---|---|---|---|
| **D5 — A4 and A8 off third?** At ~13–18k steps/day they finish in 19–29 days. On node1 (after A1's 3×, ~Sun 15 17:30Z) one of them would finish in ~3.5–4 days [d, 0.9 s/step] | node1 from Sun 15 | node1 unavailable for reads for ~4 days | moving a training arm across card classes; the trunk resumes from its checkpoint |
| **D3 — third's hardware** (cooling fault on record; GPU0 ran ~80 °C at 150 W) and **ws-rtx4090's network** | site | — | on site |
| A0's 3× draws: ported to ws-rtx4090, which is down. Re-emit for node1 if it is still down Sun 15? | node1 after A1 3× | 36.9 card-h | competes with D5 for node1 |
| Owed: the [S50] / [S50b] signatures and population `--final` | — | — | — |

**Recommendation:** D5 — move **A4** (tree, 340k steps left) to node1 after A1's 3× draws, keep A8 on third, and
draw A0's 3× on ws-rtx4090 when it returns.

## 3 · What changed since the 12 Nov 00:05Z deck

- **Done on top GPU1**: A5's 1× draws (ok 13 Nov 10:03Z) → A2's tail + C1 (ok 14 Nov 13:20Z) → xhost started.
- **A2's 1× assembled on node1** (prefix + tail; the assembler refuses unless the overlap is byte-identical) and verified.
- **A6**: trunk to 233,688 ok (05:59Z), **1× cooldown ok (12:08Z, step 250,380)**, trunk-rest running; the
  bucket-key cache (b835671) is in.
- **third**: 4 reboots; the watcher relaunched A8/A4 until capped (3 per 24 h); relaunched by hand at 14:47Z
  on the maintainer's "continue the experiments on the 5080s".
- **Routed to the V6b specialist** (not read here): the A2 and A5 interim `score-S50-mathlib` jobs exited 1; A0's
  3× `floor-p2m` hit its 30-min timeout beside A2's training; A6's 1× read queues requested.

## 4 · What is not claimed

- **No [S50] or [S50b] figure has been read.** Interim score jobs ran inside the specialist's verify queues; their
  outputs are the specialist's to read.
- third's per-day rates are net of crashes over 46–56 h windows — a crash rate, not a measured step time.
- Two `EXPERIMENTS.md` registers (X-0xx and NEG-x) still live on different branches; this branch carries X-0xx.
