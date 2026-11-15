# SCMD fleet — the week ahead · 2026-11-15 (09:30Z)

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

- **The whole remote site has been unreachable since 14 Nov ~14:50Z** (~19 h): top, third and ws-rtx4090 all answer
  "No route to host". A6's trunk, the class-term re-draw, A8 and A4 may be running or dead — **unknown**. A6's 1×
  draws (dd64d56) never reached top. The node1 watcher will relaunch the trainers when the hosts answer.
- **node1 carries the campaign alone**: A2 reached **epoch 90** (14 Nov 16:59Z); **A1's [S50b] 3× draws** ran
  5 of 6 jobs ok far faster than the design estimate (mathlib 5.08 h) — C1 ends ~10:00Z.
- **Next on node1: A2's [S50b] 3× draws**, requested from the V6b specialist — its checkpoint is local, so it is
  the one job that needs nothing from the site. Everything after that needs the site back.

## 2 · Decisions that fill the gaps

| decision | card · when | cost | why it is the maintainer's |
|---|---|---|---|
| **D5 — A4 and A8 off third?** At ~13–18k steps/day they finish in 19–29 days. On node1 (after A1's 3×, ~Sun 15 17:30Z) one of them would finish in ~3.5–4 days [d, 0.9 s/step] | node1 from Sun 15 | node1 unavailable for reads for ~4 days | moving a training arm across card classes; the trunk resumes from its checkpoint |
| **D3 — the site**: unreachable since 14 Nov ~14:50Z (all three boxes); third crash-loops under load; ws-rtx4090 down since 11 Nov | 5 cards | every hour down is an hour of A6, A4, A8 and the reads | on site |
| A0's 3× draws: ported to ws-rtx4090, which is down. Re-emit for node1 if it is still down Sun 15? | node1 after A1 3× | 36.9 card-h | competes with D5 for node1 |
| Owed: the [S50] / [S50b] signatures and population `--final` | — | — | — |

**Recommendation:** D5 — move **A4** (tree, 340k steps left) to node1 after A1's 3× draws, keep A8 on third, and
draw A0's 3× on ws-rtx4090 when it returns.

## 3 · What changed since the 14 Nov 15:00Z deck

- **A2 epoch 90** on node1 (all three jobs ok, 16:59Z). **A1 [S50b] 3×** launched by its one-shot at 16:59:53Z;
  5 of 6 draw jobs ok. **P2M floor re-run ok** (68 min, after A2 released node1).
- **Placed on node1** (dd64d56/e9fed7b): A6's 1× verify supervisor (its DV controls first), the P2M floor re-run,
  puller v3 (+ A6's draws and ptr).
- **The site dropped** at ~14:50Z 14 Nov, mid-copy of A6's draw code to top; nothing since.

## 4 · What is not claimed

- **No [S50] or [S50b] figure has been read.** Interim score jobs ran inside the specialist's verify queues; their
  outputs are the specialist's to read.
- third's per-day rates are net of crashes over 46–56 h windows — a crash rate, not a measured step time.
- Two `EXPERIMENTS.md` registers (X-0xx and NEG-x) still live on different branches; this branch carries X-0xx.
