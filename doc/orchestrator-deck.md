# SCMD fleet — the week ahead · 2026-10-22 (22:05Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session 8134b68f. Earlier decks are in git history.

**Your instructions.** **"Pending evaluations first, then you chose the next training"** (2026-10-22) ·
*"Schedule as needed."* · *"tree pilot is needed."* · *"leverage what we have."*

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by itself.
**Outlined** = proposed. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **6 of 7 cards work**, and all six have their next job armed. hyperlolipop is dark on purpose.
- **node1 is drawing the code-tree campaign's epoch-100 headline**: X-067 and X-066, both seeds, at the
  pre-registration's sampler pins. It finishes ~Sat 01:45Z [d, from an 8-target pilot on the card].
- **Next training, my choice as you asked:**
  - **X-068 seed 2** follows seed 1 on ws-rtx4090 (~Fri 18:00Z → ~Sun 22:00Z). K7 and K8 are both unread without it.
  - **X-071 and X-072**, both seeds, take the four 5080s as each X-075 rung reaches epoch 100 (Fri 04:00Z → Sat 04:30Z).
- **Gaps:** node1 from ~Mon 02:00Z, ws-rtx4090 from ~Sun 22:00Z and the 5080s from Sun–Mon. Their next designed work
  (X-069/X-070) waits for X-067 to read, by the workload's own rule.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **X-068's draw policy:** the prereg says `sequential`, but the causal tree-AR model can only decode `preorder` (`tree_sample.py:586`; `tt_score.py:641` reads it at `preorder`). Raised at `9091667`, and I found no ruling. | node1 ~Sat 01:45Z (X-068 s1's e100 draw) | none | It reads a signed pre-registration. |
| 2 | **Tree printing for scoring:** `tt-score` refuses an unprinted tree job, and `v5e-print-trees` exists only on `v6/wp-i-tree` (built for Lean v4.34). | blocks the K7/K8 read, not a card | CPU, ≤ 16 h [design] | Tree-train's code: port or rebuild it at the v5e pins. |
| 3 | **X-075 6+5 on a 24 GB card**, or a smaller micro-batch on a 5080 | node1 or ws-rtx4090 from Sun/Mon | ~61 card-h per seed | Your 10-13 ruling put the ladder on the 5080s. |
| 4 | **[S43h]'s min-loss paired read** needs the owner's scorer extension | — | hours | The [S43h] owner's code. |

**Recommendation:** rule on 1 before Saturday 01:45Z, or node1 idles after the K7 draws until you do.

---

## 3 · What changed since the 21 Oct deck

- **[S43h] is fully drawn, verified and scored.** Verification of every epoch-100 and min-loss group finished 09:16Z,
  and `v5e-score` wrote `/data/scmd/data/s43h_v1/score-final` (rc 0). The verdict is quoted on the experiments deck.
- **X-067 seed 2 completed 100 epochs** on node1 at 18:47Z. node1 then sat in its planned gap for 3 h until your instruction.
- **Evaluations launched (node1, 21:44Z):** the K7/K8 headline draws, in `2026-10-22-node1-k7-draws` (`4005b3d`).
  - **Pilot first.** 8 targets × 160 per sampler on node1: tree 0.080 s and flat 0.234 s per candidate. All 1,280 tree
    draws were `ok`, and the flat draws had 0 undecodable.
  - **The pilot caught a defect that would have voided the read.** Every draw manifest would have recorded
    `init_seed 0`, because a checkpoint's `config_resolved` has no `run` section. `tt-score`'s `distinct_init`
    refusal would then reject the seeds. Training was correct: all six runs' start records say
    `init_seed_from_run: true`. The fix (`277642c`) reads those records, with a test, before any headline draw.
  - **Choices the prereg leaves open**, fixed before any e100 draw existed: batch 32 + `--oom-halve` and draw seed 1,
    the incumbent l1seq160's. X-066's checkpoints were copied from ws-rtx4090 (sha256 equal).
- **Training queued (`5c4776b`):**
  - **X-068 s2** on ws-rtx4090.
  - **X-071 s1/s2 and X-072 s1/s2** on the four 5080s. Each opens with a 400-step GPU smoke (`on_fail = stop`), since
    neither arm has ever run on a GPU.
  - **How they start:** five chain launchers on node1 each fire at a predecessor's epoch-100 checkpoint.
    `orch-tt-5080-chain.sh` gained a `CHAIN_PY` override for ws-rtx4090's anaconda3 (backup kept beside it).
- **X-075 4+7 s1 runs slower than planned** (~0.97 s/step against 0.82), so it lands ~Sat 04:30Z, not Fri 19:00Z.
- **No reboot** on any host since the last deck.

---

## 4 · What is not claimed

- **No K7/K8 result exists.** Reading it also needs the tree printing pass, verification, the tree gold control in the
  campaign directory, and X-068's two seeds.
- **Every time after now is derived.** The draw times come from an 8-target pilot; the full population may differ.
- **X-071 and X-072 have never run on a GPU.** Their smokes are the first test.
- **Unread report-only rows:** the e16/e50 draws (draw counts not pinned) and X-077 are not scheduled.
- **The calendar is not updated:** `coloc.fourcade@gmail.com` is not reachable from this session.
