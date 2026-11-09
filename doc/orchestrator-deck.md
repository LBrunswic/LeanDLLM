# SCMD fleet — the week ahead · 2026-11-09 (09:30Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session b4b5d23f; previous deck in git history.
The campaign-level picture is `doc/v6-campaign/v6-campaign-deck.pdf` (6 Nov).

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by itself. **Outlined** =
proposed. **Grey** = unfilled, reason on hover. Faded = past.

**What the chart says.**

- **1 of 6 fleet cards is working: node1, A2's trunk to epoch 90**, ~Sat 14 17:00Z (derived from 0.924 s/step,
  measured 04:49Z–09:04Z today). A2's **1× read checkpoint exists** (cooldown branch, step 248,460, 04:49Z).
- **ws-rtx4090, top and third are still unreachable** (No route to host, checked 09:22Z). Five trunks wait
  there (A0, A1, A4, A8 to epoch 90; A5 to 1× and on); the node1 watcher resumes each when its host returns.
- **Waiting for a card:** A2's 1× read draws, A6's pre-flight and trunk (pinned at 1059932, needs only its
  admission commit), and A5's read once it reaches 1×. node1 takes the first of these after A2's epoch 90.
- hyperlolipop stays the maintainer's workstation.

## 2 · Decisions that fill the gaps

| decision | card · when | cost | why it is the maintainer's |
|---|---|---|---|
| ~~D1 — pause A2 at 1× to draw its read~~ **RULED 9 Nov: keep training**; the read goes to the first free card | — | — | — |
| ~~D2 — A6's 4 refused init/std keys~~ **RULED 9 Nov: (A) failures for A6**, stated beside each slice | — | — | — |
| **D3 — the remote site** (ws-rtx4090, top, third): power or network restored on site | 5 cards | — | physical access |
| **D4 — what node1 takes after A2's epoch 90** (Sat 14): A6's trunk (starts its 1× clock, ~2.9 days) or A2's 1× read draws (**queues ready**: d6cafa0 on v6/gen1b, 32.7 card-h design estimate + 13.5 CPU-h verify) | node1 · Sat 14 → | A6 ~2.9 days; A2 draws ~1.4 days | an ordering of arms on the only card; only matters if the site is still down |
| Owed from before: the [S50] signature and population `--final`; a successor to X-096 if wanted | — | — | design calls |

**Recommendation:** D4 — A6's trunk first if the site is still down on Sat 14, because it is the longest
pole (no training yet), and A2's draws can follow on any card.

## 3 · What changed since the 8 Nov 17:30Z deck

- **A6's view finished** (capacity + dump ok, 8 Nov 19:19Z, 3.9 min on node1's CPU); the V6b specialist pinned
  A6's config to it (view `a47c185b…`, 534,139 trainable rows, 8,346 steps/epoch, 1× at step 250,380).
- **Cause of the 4 missing keys found** (V6b specialist): A6's tokenizer refuses their label words
  (`xs`, `le_antisymm`, `yield`) under the pre-registered word floor — as designed. **Ruled (A).**
- **A2 reached its 1× checkpoint**: trunk ok 00:28Z, cooldown branch ok 04:49Z, trunk resumed to epoch 90.
- **D1 ruled: keep training.**
- **Ruling (A) implemented** by the V6b specialist (91f5bce draw/score side, dd00678 population check, record `config/measurements/a6_population_refusals.json`); A6's population check re-run: rc 0. New integration branch **v6/gen1b** (64651f4) carries every arm's config for the second-wave draws and the [S50] re-score; **A2's 1× draw + verify queues emitted** (d6cafa0). All unpushed.
- No reboot on node1 (up 22 days).

## 4 · What is not claimed

- **No [S50] figure has been read.** Four arms' 1× draws are verified and unscored; A2's are not drawn;
  A5's 1× state is unknown (its host is down); A6 has not trained.
- Every ETA is derived from a measured step rate.
- Two `EXPERIMENTS.md` registers (X-0xx and NEG-x) still live on different branches; this branch carries X-0xx.
