# SCMD fleet — the week ahead · 2026-11-12 (00:05Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session b4b5d23f; previous deck in git history.
The campaign-level picture is `doc/v6-campaign/v6-campaign-deck.pdf` (6 Nov).

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by itself. **Outlined** =
proposed. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **The site rebooted on 11 Nov.** top rebooted twice (~17:10Z, 22:07Z); third crash-looped (A8 and A4 relaunched
  3× each, 18:01–19:09Z, each dying within ~15 min) and rebooted 23:49Z; ws-rtx4090 is unreachable from node1 since.
  node1 lost contact with the site 18:10Z–23:52Z.
- **top recovered**: A6's trunk relaunched by the watcher at 23:54Z from step 66,768 (2 of 3 relaunches in 24 h
  used); A2's 1× draws died at 79,519 of 153,760 records — the prefix is set aside, a 470-target tail + C1 is queued
  after A5's draws, and node1 assembles prefix + tail (it refuses unless the overlap is byte-identical). A5's 1×
  draws run on GPU1 since 23:53Z.
- **Measured on top**: a 5080 draws at 0.998 s/candidate, 1.63× node1's 4090 (specialist), so the GPU1 chain
  (A5 → A2 tail + C1 → class term) is ~3.8 days if top stays up.
- **The risk now is the site's stability, not the queue**: a trunk loses at most one checkpoint interval per reboot;
  a draw loses everything since its last prefix and costs an assembly.
- **Chained, starting by themselves** (maintainer rulings 10 Nov): top GPU1 A2 draws → **A5 1× draws** →
  **the class-term measurement** (A1 1× at n = 64 on a 5080, ruling (a)); ws-rtx4090 after A5 → **A0 [S50b] 3×**;
  node1 after A2 → **A1 [S50b] 3×** (ruling: 3× on 4090s). A node1 puller brings each finished draw set home
  (manifest last); five verify supervisors wait on node1's CPU.
- **A6 took four pre-flights today**, each failure a real defect the V6b specialist fixed: r1 a NoiseError at build;
  r2 a CUDA illegal memory access — the orchestrator's GPU bisect localised it to compile + flex only, a BlockMask
  rebuilt inside the compiled decoder at the wrong canvas length; r3 a dynamo recompile limit (encode_dv guarded on
  the batch dict's Python lists); **r4 OK: 13.20 GB peak of 16.6 at micro-batch 8, 1,131.8 ms/step** — so no
  micro-batch change and no 24 GB card is needed (D6 closed).
- **The site**: ws-rtx4090 and top never rebooted (the outage was network). A0 and A1 had finished epoch 90
  unseen (5 / 7 Nov); top sat idle 3–5 days. **third** rebooted 3× today and dropped after a relaunch: A4
  (364,408) and A8 (339,562) are stopped, relaunches capped (D5).
- **Probe**: a 5080 draws a different sample from a 4090 (298 of 1,280 records byte-identical; 487 by emitted
  ids) — the class term is real; ruling (a) measures it.

## 2 · Decisions that fill the gaps

| decision | card · when | cost | why it is the maintainer's |
|---|---|---|---|
| **D5 — third**: a physical check (cooling fault on record; it reboots under load) before training resumes there; or move A4/A8's trunks to top/node1 | third ×2 · when checked | A4/A8 need ~3–4 days each to epoch 90 | hardware on site; moving a training arm is the maintainer's |
| **D3 — the site**: top rebooted twice and third crash-loops (11 Nov); ws-rtx4090 unreachable. Is someone restarting them, or is it power? | top ×2, third ×2, ws-rtx4090 | each reboot costs a draw its progress since the last prefix | on site |
| **D4 — node1 after A2's epoch 90** (Sat 14): A6's trunk if top has not taken it, else a read | node1 · Sat 14 → | 1.4–3.6 days | ordering of arms |
| ~~[S50b] 3× placement~~ **RULED 10 Nov: 4090s when they free** (A0 ws-rtx4090, A1 node1) | — | — | — |
| ~~Card class~~ **RULED 10 Nov: (a) measure the 4090/5080 term** | — | — | — |
| ~~D6 — A6's memory~~ **closed: r4 fits 16 GB at micro 8 (13.20 GB peak)** | — | — | — |
| Owed from before: the [S50] signature and population `--final` | — | — | — |

**Recommendation:** D5 — have third checked before any more relaunches; if that is days away, move A4's trunk
(the larger arm, 364k of 745k) to node1 after A2 on Sat 14.

## 3 · What changed since the 9 Nov 09:30Z deck

- **Found finished**: A1 epoch 90 (5 Nov 14:20Z) and A0 epoch 90 (7 Nov 22:42Z) on top; A5 past 1× on ws-rtx4090.
- **Launched on top** (from v6/gen1b, staged with sha checks): A2's 1× draws on GPU1 (probe ok 15 min, ptr16 ok,
  headline running); A6 pre-flight r1 (failed at build) and r2 (failed at step 0) on GPU0.
- **Rulings**: card class (a), 3× on 4090s. A6's 4 refused keys (A), implemented; population check rc 0.
- **Armed**: A5 1× draws and the xhost re-draw on top GPU1; A0 3× on ws-rtx4090; A1 3× on node1; the second-wave
  puller; verify supervisors for A0/A1 3×, A2/A5 1× and the xhost read (A0's text controls started).
- **Watcher**: froze twice on a hung ssh to third (16:29–17:56Z and again after); restarted as v4 with ssh
  keep-alive and a 900 s per-call timeout. third's relaunches capped by hand.
- A2's ptr16 record copied to node1's campaign (sha OK).
- **A6 trunk launched** on top GPU0 at 21:26Z (aa2b486 queue, code 8cd4ffc) and added to the watcher (v5).

## 4 · What is not claimed

- **No [S50] figure has been read.** Four arms' 1× draws are verified and unscored; A2's and A5's are not drawn.
- Every ETA is derived; the 5080 rate for A6 is a sibling estimate including stops.
- Two `EXPERIMENTS.md` registers (X-0xx and NEG-x) still live on different branches; this branch carries X-0xx.
