# SCMD fleet — the week ahead · 2026-11-10 (18:50Z)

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

- **3 of 6 cards are working** (top GPU1 since 18:43Z; top GPU0's A6 pre-flight FAILED at 18:57Z before step 1 — a `NoiseError` building the in-loop evaluator, t (32,) for a 31-row batch; routed to the V6b specialist): node1 (A2 → epoch 90 ~Sat 14 16:45Z) and ws-rtx4090 (A5 → epoch 90 ~Fri 13
  12:50Z), both derived from measured step rates.
- **The "outage" was mostly network.** ws-rtx4090 and top never rebooted (up 25 days). A5 trained straight
  through it. **A0 and A1 had finished epoch 90** (7 Nov 22:42Z and 5 Nov 14:20Z), so **top's two cards
  sat idle for 3–5 days unseen**. Top dropped off the network again at ~18:10Z today.
- **third is unstable**: three reboots today (16:54, 17:06, 17:18Z), then unreachable again 4 minutes after the
  watcher relaunched A4. A4 (364,408) and A8 (339,562) are stopped; I capped their relaunches.
- **top is filled since 18:43Z** from the V6b specialist's queues (v6/gen1b dac902e): GPU0 runs **A6's
  400-step pre-flight**; GPU1 runs **A2's 1× read draws** (44.8 card-h design estimate), behind a 20-minute
  probe that measures whether a 5080 reproduces node1's draws record for record. Staged first: a clean
  checkout, A6's view (48 files sha-identical), the 85 GB release subset (from ws-rtx4090 over the LAN) and A2's
  trunk checkpoint (sha-identical).
- **A6's trunk is not queued**: the specialist measured its micro-batch assembly at 153 ms vs A0's 10.8 ms
  (≈3 weeks for the trunk at today's code) and its encoder activations at 2–3.25× A0's. Two value-preserving
  fixes are being built; if A6 still does not fit 16 GB, micro-batch 4 × accum 16 (a matched field) or a
  24 GB card is the maintainer's call (D6).

## 2 · Decisions that fill the gaps

| decision | card · when | cost | why it is the maintainer's |
|---|---|---|---|
| **D5 — third**: a physical check (cooling fault on record; it reboots under load) before training resumes there; or move A4/A8's trunks to top/node1 | third ×2 · when checked | A4/A8 need ~3–4 days each to epoch 90 | hardware on site; moving a training arm is the maintainer's |
| **D3 — the site network**: top keeps dropping off ZeroTier | top ×2 | — | on site |
| **D4 — node1 after A2's epoch 90** (Sat 14): A6's trunk if top has not taken it, else a read | node1 · Sat 14 → | 1.4–3.6 days | ordering of arms |
| **The [S50b] 3× reads of A0 and A1** — their checkpoints exist; drawing them before [S50b] is signed follows the 1× precedent (drawn under S43f) | any card | ~1.4 day each, bf16 + cap | the signature is owed |
| **D6 — A6's memory**, only if the fixes do not bring it under 16 GB: micro 4 × accum 16 (micro_batch is a matched field) or a 24 GB card | top GPU0 or node1/ws-rtx4090 | — | changes a matched field, or reorders 24 GB cards |
| Owed from before: the [S50] signature and population `--final` | — | — | — |

**Recommendation:** D5 — have third checked before any more relaunches; if that is days away, move A4's trunk
(the larger arm, 364k of 745k) to node1 after A2 on Sat 14.

## 3 · What changed since the 9 Nov 09:30Z deck

- **Found finished**: A1 epoch 90 (5 Nov 14:20Z) and A0 epoch 90 (7 Nov 22:42Z), both on top — **both
  [S50b] 3× checkpoints exist.**
- **A5**: never stopped; cd1x done, so its 1× read checkpoint exists; trunk at 480,356.
- **Watcher defect**: its relaunch ssh to third hung for 1 h 27 min (16:29–17:56Z) when third rebooted
  mid-command, which froze the whole loop (top, ws-rtx4090 and node1 unwatched). I killed the hung ssh; the
  loop resumed. **Not fixed**: the watcher's ssh has no keep-alive; a fix needs a restart of the watcher.
- **third capped**: 3 entries appended to each of its queues' relaunch state, logged in the watcher's log; remove
  them to re-enable.
- A2's 1× checkpoint copy to top started and broke when top dropped (to resume).
- Ruling (A) implemented by the V6b specialist; A6's population check passes; v6/gen1b (64651f4) is the
  second-wave integration branch.

## 4 · What is not claimed

- **No [S50] figure has been read.** Four arms' 1× draws are verified and unscored; A2's and A5's are not drawn.
- Every ETA is derived; the 5080 rate for A6 is a sibling estimate including stops.
- Two `EXPERIMENTS.md` registers (X-0xx and NEG-x) still live on different branches; this branch carries X-0xx.
