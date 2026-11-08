# SCMD fleet — the week ahead · 2026-11-08 (17:30Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session b4b5d23f; previous deck in git history.
The campaign-level picture (corpus, views, arms, results) is the separate deck
`doc/v6-campaign/v6-campaign-deck.pdf` (6 Nov).

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by itself. **Outlined** =
proposed. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **1 of 6 fleet cards is working: node1, training A2** (step 198,768 at 15:54Z; 1× ~Mon 9 07:00Z, epoch 90
  ~Sat 14 19:30Z, both derived from 0.935 s/step over the last epoch).
- **ws-rtx4090 is now unreachable too** ("No route to host"; its ZeroTier peer is gone). It joins top and
  third, unreachable since ~3–4 Nov. All three are the remote site's boxes, so this reads as a site-level
  outage, not three faults. **A5 (matched AR) was training there**; whether it reached 1× (due ~Sun 8
  01:40Z) is unknown until the box is back. Nothing records when it dropped.
- **Five trunks wait on those boxes:** A0, A1, A4, A8 to epoch 90 (~4–5 days each once back) and A5. The
  node1 autorelaunch watcher (pid 4066024, 6 queues) resumes each from its newest checkpoint when its host
  answers — no action is needed at the site beyond power and network.
- **A6 has no view**: its DV view build stopped at `population-check` on 7 Nov 10:01Z (below). No GPU work
  for A6 this week unless that is ruled.
- hyperlolipop stays the maintainer's workstation.

## 2 · Decisions that fill the gaps

| decision | card · when | cost | why it is the maintainer's |
|---|---|---|---|
| **D1 — A2's [S50] 1× read draws: pause A2's trunk at 1× (Mon 9 ~07:00Z) and draw on node1, or keep training to epoch 90 and draw later** | node1 · Mon 9 → ≥Wed 11 | ≥2 days of node1 (A1's mathlib slice alone took 31.8 h fp32); A2's epoch 90 slips from ~Sat 14 to ≥Mon 16 | it reorders a training arm against its read; node1 is the only card. Pausing is safe — the trunk resumes from its newest checkpoint |
| **D2 — A6's population check**: drop the 4 missing keys from A6's read (and say so in [S50]), or repair the DV encode so they appear | node1 CPU · when ruled | dropping: none; repair: a re-encode only if the repair changes the encode (build-encode took 33.8 h); otherwise population-check + capacity + dump | a population change to a pre-registered read. **The V6b specialist is diagnosing** (17:45Z): all 4 are in the view's universe but their rows were refused as examples; it is re-running the per-row judgement on them and will recommend |
| **D3 — the remote site** (ws-rtx4090, top, third): someone on site to restore power or network | 5 cards | — | physical access |
| Owed from before: the [S50] signature and population `--final`; a successor to X-096 (KL-to-base / expert iteration) if wanted | — | — | the maintainer's design calls |

**Recommendation:** D1 — keep A2 training through Mon and decide at its 1× checkpoint. If the site is still down
on Mon 9, pause A2 and draw its 1× read on node1, because then the read is the critical path. If the site is
back, A2 keeps node1 and the 1× draws go to the first free card.

## 3 · What changed since the 2 Nov 16:20Z deck

- **Finished:** all four 1× read draws (A0, A1, A4, A8), assembled byte-checked and verified (mostly on Vast
  4090s, 1–4 Nov); the A1 torch-2.10/2.11 identity (whole file byte-identical); the bf16 + step-cap controls
  (pass@32 −0.0005 and −0.0007); **X-096 read** (H2: pass@1 +0.021, pass@160 −0.026; owner's read, 6 Nov);
  X-071 and X-072 read.
- **Rentals ended:** credit reached $0; every Vast instance destroyed; the maintainer: "let's use what we have".
- **Launched:** A5 on ws-rtx4090 (5 Nov 09:41Z); A2 on node1 (6 Nov 12:35Z, after R8's clip measurement); the
  DV view build on node1's CPU (5 Nov 10:20Z).
- **Stopped:** the DV view build at `population-check` (7 Nov 10:01Z, rc 1): the view `a47c185b…` lacks 4
  population keys — init `List.getElem_take`, `Std.IsLinearOrder.of_lt`, and 2 in std
  (`/data/scmd/scratch/v6/dv-v6b/population_check.json`). It sat 31 h before this pass found it.
- **Lost contact:** ws-rtx4090 (found 8 Nov 17:28Z).
- Incidents recorded earlier this week: two writers on one path clobbered A1's draws and `ptr/a4` (both
  recovered); a supervisor relaunched with a fresh `--log` re-ran completed jobs (stopped; memory note
  `supervisor-relaunch-fresh-log`).

## 4 · What is not claimed

- **No [S50] figure has been read.** The 1× draws of four arms are verified and unscored; the read waits on
  A2, A5 and A6, the signature, and population `--final`.
- Every ETA here is derived from a measured step rate, not observed; A5's state is unknown.
- D1's draw cost is a floor from one sibling slice, not a measurement of A2's read.
- Two `EXPERIMENTS.md` registers (X-0xx and NEG-x) still live on different branches; this branch carries X-0xx.
