# SCMD fleet — the week ahead · 2026-10-21 (08:55Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session 8134b68f (took the role 08:28Z; the previous holder's heartbeat
was 14 h stale, so no `--force`). Earlier decks are in git history.

**Your instructions.** *"Schedule as needed."* · [S43h]'s evaluations are the priority · *"tree pilot is needed."* ·
**"leverage what we have"** (2026-10-20).

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by itself.
**Outlined** = proposed, needs an OK. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **6 of 7 cards work again** after 12 h with three of them dark overnight (§3). hyperlolipop is dark on purpose.
- **[S43h] arm 3's min-loss draws land ~14:55Z (node1) and ~17:10Z (ws-rtx4090)** [d, from the epoch-100 draws on the
  same cards]. That is **~8 h later than the last deck said**, because each epoch-100 draw took 10.86 h, not 6.9 h.
  The stanza is fully drawn this evening; verification on node1's CPU follows.
- **Tree arms:** X-067 s2 resumes on node1 ~14:55Z and finishes ~Thu 12:00Z. X-068 s1 resumes on ws-rtx4090 ~17:10Z
  and finishes ~Fri 14:00Z. **Four X-075 rungs train on the 5080s and all four finish Fri 05:30–19:00Z.**
- **Gaps:** node1 from ~Thu 12:00Z, ws-rtx4090 from ~Fri 14:00Z, and **all four 5080s from Friday**. Nothing designed
  fits a 16 GB card after X-075. v6 gen-1 (A0/A1/A6) is CODE PARTIAL on `v6/gen1`, so it cannot fill the gaps yet.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **X-075 6+5 → a 24 GB card** (resume s1 from epoch 2 on node1 after X-067 s2; s2 after it), *or* a smaller micro-batch with accumulation on a 5080 | node1 Thu 12:00Z → ~Sat 01:30Z (s1); s2 another ~61 h | ~61 card-h per seed on a 4090 [design: 892 ms/step pre-flight] | The 2026-10-13 ruling put the ladder on the 5080s, and a micro-batch change alters the design. |
| 2 | **Tree-train: the K7/K8 draw launcher** (X-066 ×2 and X-067 s1 at e100 now; X-067 s2 Thu; X-068 s1 Fri) | node1 Thu+, ws-rtx4090 Fri+ | ~15 card-h per run | Draw parameters are not pinned in any launcher. |
| 3 | **Work for the 5080s from Friday** (X-075's draws go to a 4090 by ruling) | 4 × 5080 from Fri | — | Nothing designed fits 16 GB after X-075. v6's X-088 (A1b, "only on a card that would otherwise idle") is the nearest candidate once v6 is runnable. |
| 4 | **third: was the reboot a request to stop?** `jiaming` ran `sudo reboot` on its console at 20:29Z | — | — | I resumed both runs, which are resumable. If the owner wants the box, `touch ~/scmd/pm/tree-train.STOP` stops them cleanly. |
| 5 | **Tree-train: the pre-existing failing test** `test_compiled_decode_tree_equals_eager…[over0]` (grad 1.17×10⁻⁵ vs 10⁻⁵) | — | — | The tree code's equivalence bar. |
| 6 | **Hold NVIDIA packages** from unattended-upgrade | prevents a repeat | none | Host configuration. |

**Recommendation:** decide 1 today. It is the only thing that fills node1 from Thursday, and 2 is the alternative use of the same slot.

---

## 3 · What changed since 18:45Z yesterday

- **Three cards were dark ~12 h overnight, and no pass caught it until 08:28Z.** That is the cost of a 14-hour gap between passes.
  - **top GPU1: X-075 6+5 s1 died a second time at 20:02Z, of CUDA OOM.** PyTorch had allocated 14.84 GiB and only
    30.91 MiB was reserved but unallocated, under `expandable_segments`. So this was not fragmentation: the rung does
    not fit a 16 GB 5080 at its micro-batch (decision 1). The step-5,046 checkpoint is kept, and s2 was skipped.
  - **third, both GPUs: rebooted at 20:29Z by `sudo reboot` from its console** (user `jiaming`, journal of the previous
    boot). It was an orderly shutdown, not a fault. It killed X-075 3+4 s1 and 4+7 s2 at ~epoch 5.9. Both metrics files
    are clean (0 NUL bytes, every line parses), and the epoch-5 checkpoints (step 12,615) are intact.
- **Repaired and launched 08:30–08:39Z.** Both third queues re-ran (neither had recorded a terminal state) and resumed
  from step 12,615, losing ~32 min each. **X-075 4+7 s1 started from scratch on top GPU1** (`6a80acf` on
  `orch/tt-2026-10-16`). That commit admits `pilot40m-v5e-e4d7` on the card (host file only) and adds the queue. The
  rung had no card since 2026-10-16. Its config and argv are the 2026-10-13 queue's, run under `expandable_segments`.
  Host/queue unit tests: 287 passed.
- **[S43h] arm 3:** both epoch-100 headlines drawn (s1 node1 03:27Z; s2 ws-rtx4090 06:17Z, pulled to node1). Validation
  argmins are s1 epoch 98 and s2 epoch 99 ("all eight runs have an argmin", 04:01Z). The min-loss draws are running.
  node1's CPU is verifying s1's epoch-100 draws (since 03:32Z).
- **No reboot** on node1, ws-rtx4090 or top since 2026-10-15.

---

## 4 · What is not claimed

- **No [S43h] result is read.** The draws exist, and verification and scoring are still to run.
- **Every time after now is derived.** The 5080 ETAs come from each run's own step rate. third GPU0 also has its
  owner's daily 12:00–01:00Z clock cap, which may stretch it.
- **4+7 s1 is not yet past epoch 2**, the point where 6+5 failed. Its sibling 4+7 s2 ran 4 h at ~13.9 GB on a 5080.
- **third's intent is unknown.** One console reboot is not a reason I can read.
