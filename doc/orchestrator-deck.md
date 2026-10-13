# SCMD fleet — the week ahead · 2026-10-13 (19:05Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Re-planned 2026-10-13 19:05Z on node1 by a new orchestrator session (the role was taken with `--force` at 18:43Z: the previous holder's process was gone and its session offline). Earlier passes are in git
history (`doc/orchestrator-deck.md` on `main`); the 12 Oct deck is `scmd-orchestrator-2026-10-12.html`.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — needs an OK before it launches. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **5 of 6 cards are working** (ws-rtx5080-bottom is retired, your call of 2026-09-21).
  - **[S43h] arms 1–2** run on all four 5080s: `lean_core_shown` on third, `init_shown` on top.
  - **X-066 (tree-train's flat control)** runs on ws-rtx4090 since 15:05Z.
- **node1's GPU is idle until ~19:30Z, then takes the `init_shown` epoch-16 reads** (~19:30–20:30Z).
  They moved back from ws-rtx4090, off X-066's card (reader v3, pid 2825370).
- **X-067 is approved (A1, 18:49Z) but not launched.** The permission check blocked the relaunch. It
  waits on you, and every hour of waiting comes off its window before the Thu 14:30Z cut.
- **[S43h] arm 3 (`none_deep`) starts by itself** on third GPU1 (~Thu 14:00Z) and top GPU0
  (~Thu 21:00Z); both one-shot launchers are alive. Ends ~Sun–Mon (design estimate 3.9–4.2 d).
- **Epoch-100 draws for arms 1–2** follow tree-train's Thu 14:30Z deadline: s2 on ws-rtx4090, s1 on node1.
- **Unfilled from Thu–Fri:** top GPU1 and third GPU0. Nothing designed targets a 16 GB card after [S43h].

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **X-067's launch** (A1 APPROVED 18:49Z, recorded `51df1bd`; the relaunch was blocked by the permission check). For reference, A1: Implementation only: `compile_model` now also compiles `decode_tree` (`a0cda85`), and eager flex training is refused on CUDA. The 15:05Z OOM was eager FlexAttention materialising full scores. Fixed smoke: **10.01 GB, 689 ms/step**. The config hash, objective, legality tables, estimator, rules, samplers, population and flat models are unchanged (`tests/fixtures/tree_train_prereg.json` `amendments[0]`; write-up `doc/tree-train/a1-oom-2026-10-13.md`). The host-RSS alarm was a summing artifact: 19.22 GB summed VmRSS vs **5.23 GB PSS** (`e4fad85`), so no sidecar change is in A1 | node1, from your OK → Thu 14:30Z (~42 h if OK'd by 20:00Z) | ~1–2 h of A1's window per hour of delay | Your signature covers the code at `e10a0c1`. A code change under a signed run is yours to admit. |
| 2 | **What fills top GPU1 and third GPU0 from Thu–Fri** | 2 × 5080 | — | Nothing designed targets a 16 GB card after [S43h]. |
| 3 | **Third GPU0's heat** (86–91 °C; the owner's daemon caps it 12:00–01:00Z) | — | slower s1 | The box owner's. |
| 4 | **Tree-train's four flat pre-flights** (4+7, 3+4, 6+5, AR; ~5–8 min each). Blocked: no host admits their tiers, and `configs/ar40m-v5e.toml` is still being built. Your rulings at ~19:05Z settled the design (K = 500 ratified; timeout counts as rejected, A2; natural AR for X-074; 6+5 runs now) | node1, ~30 min, once admitted | — | The tree-train session adds the admission. |
| 6 | **[S43h] arm 3's timeout margin.** Its queues set `timeout_s = 432000` (5 d) against a 3.9–4.2 d estimate projected from node1's 4090: about 1.2×, X-043's exact case. If a 5080 runs slow, the supervisor kills the run and the card stays dark until someone resumes it (`--resume` keeps the epochs). Raising the timeout changes no rule, but the queue sits in the signed arm-3 checkouts | third GPU1 / top GPU0, Sun–Mon | a dark card for hours if it fires | A change to a signed launch. |
| 7 | **Where `pm/v5e-postmortem-actions` (`0763a70`) lands.** It adds the `v5e-score` refusal and `v5e-draw`'s full-shape pre-flight. It is based on `v5e/s43h-arm3`, so merging it into `main` would bring 212 commits and 1,618 files, `gates.toml` and reports included, with conflicts; not merged. [S43h]'s draw hosts need it in their checkouts before Thursday's epoch-100 draws | node1 + ws-rtx4090 draws, Thu | — | A v5e-lineage integration. |
| 5 | **The register split**: X-065…X-078 on `exp/tree-train`, X-079 on main. The tree-train session will merge it into main if you say so | — | — | A merge into main. |

**Recommendation:** launch X-067 after the epoch-16 reads (~20:30Z). Then node1 gets ~1.75 days of it before the s1 draws need it.

---

## 3 · What changed since the 15:30Z pass

- **X-067's OOM is diagnosed and fixed** in the code-tree session's ≤90-min bite on node1.
  - Cause: eager FlexAttention in `decode_tree`. Fix: `6ccffea`, merged `a0cda85`; smoke at 10.01 GB / 689 ms.
  - `run_until` now logs PSS beside summed RSS (`e4fad85`).
  - **A1 is recorded PROPOSED** (`04e47c9`, 17:53Z). X-067 does not relaunch before your OK.
  - **node1's GPU has been idle since ~17:55Z** (found empty 18:44Z).
- **No host rebooted.** Uptimes: ws-rtx4090 48 d, top 63 d, third 20 d, node1 10 d.
- **The orchestrator role changed hands.** The 15:30Z holder's process (pid 2947568) was gone; the role was
  taken with `--force` at 18:43Z (logged in `/data/scmd/pm/ORCHESTRATOR.log`).
- **Nothing launched, finished or died** on the five working cards since 15:30Z.
- **19:00Z, on your word:** A1 approved and recorded (`51df1bd`, origin/exp/tree-train); the relaunch was
  blocked by the permission check. `pm/v5e-postmortem-followup` (`198622a`, docs and tools) merged: `main` = `5779c07`.
  The `init_shown` epoch-16 reads moved to node1 (v3 armed 19:03Z; v2 stopped by its STOP file, kept as `.v2.sh`).
- **Tree-train specification now belongs to the "Tree-based training" session**, briefed 19:00Z.
- **Your post-mortem rulings (~19:00Z), relayed by its session — off the open list:**
  - (6) `l1seq` is the default sampler for every v5e campaign pre-registered from now on, not v6. [S43h] stays as signed: headline on the original sampler, `l1seq` beside it.
  - (1) `v5e-score` refuses without `--population` and `--r9` (branch `pm/v5e-postmortem-actions`, not merged yet). [S43h]'s R9 file is `/data/scmd/data/s43h_v1/r9/r9_at_construction.json`; the epoch-100 scoring this role writes will pass it.
  - (2) The [S43f] report's Corrections section is merged (`b42e920`).
  - (5) Checked, and the claim holds: every v5e run starts from the `init_seed = 0` draw. No code change.
  - (4) The X-043 duration guard is merged (`pm/x043-queue-duration`, `ce84319`; 66 queue/supervisor tests pass). Queue schema 2 is required for plan/queue files dated 2026-10-16 or later.

---

## 4 · What is not claimed

- **No result is read by this role** beyond arm 1's epoch-16 stop-clause readings (0.6938 / 0.6891,
  in the 15:30Z deck), which the stanza routes to you.
- **A1's smoke figures (10.01 GB, 689 ms/step) are the code-tree session's**, quoted from `a0cda85`;
  this role did not re-run the smoke. `l1seq160_1000` is quoted only through the post-mortem.
- **Arm 3's per-run time (3.9–4.2 d) is the design's derivation** from the 4090 probe and [S43f]'s
  5080 rate, not a 5080 measurement.
- **Every other end time is derived** from sibling runs on the same cards.
- **The agenda:** the calendar connector loads, but its account (`chopinsatiess@gmail.com`) cannot see
  `coloc.fourcade@gmail.com`; no events are created rather than writing to a calendar you do not read.
