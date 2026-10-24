# SCMD fleet — the week ahead · 2026-10-24 (14:45Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session 8134b68f. Earlier decks are in git history.

**Your instructions.** **"Pending evaluations first, then you chose the next training"** (2026-10-22) · **"Finish X-075
first"** (2026-10-23) · **"K7/K8 tail first on ws-rtx4090; X-068 at `preorder`"** (2026-10-24) · *"Schedule as needed."* · *"leverage what we have."*

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by itself.
**Outlined** = proposed. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **4 of 7 cards work.** third is out of service (two abrupt stops on 10-23). hyperlolipop is your workstation.
- **K7/K8 inputs land ~Wed 28 [d], split across both 4090s as you ruled.** node1: X-066 s1 (now) → X-067 s2 → X-068 s1.
  ws-rtx4090, after X-068 s2 trains (~Sun 22:00Z): X-066 s2 → X-068 s2. X-067 s1 is already drawn.
- **Stage B (WP-M's science-audit probes, ~100–150 card-h)** runs entirely on node1 from ~Wed 15:00Z (strict one-card
  pairing, WP-M's choice), registered as **X-090**. Its queues are reviewed, regenerated at schema 2 and committed (`834a42a`), and its chain is armed. ws-rtx4090 is
  its overflow card only. The confirmation queue follows the screen's results.
- **X-074 (matched flat AR, the 2×2's missing cell) is queued**, at WP-M's Stage C request: s1 on top GPU1 from ~Wed 03:00Z,
  s2 on ws-rtx4090 from ~Wed 23:30Z (preemptible for Stage B). Both are trained by ~Sat 31 [d].
- **X-075 completes on top GPU1 ~Sun 18:40Z** (the 3+4 s1 rescue resumed exactly at its checkpoint). X-071 s1 → s2 → X-072 s1 on top GPU0.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **node1's CPU** during tree draws: other sessions' v6 CPU work slowed the X-067 s1 draw ~22% on 10-23 (load 40 / 32 cores). It is quiet now (load ~2). Stage B and K7 verification will each want an 8-worker REPL pool there. | node1, tree draws to ~Wed 15:00Z | hours of K7 slip | It arbitrates between sessions. |
| 2 | **third's hardware:** two abrupt stops on 10-23 under dual-GPU load, after 10-16's four. A PSU / power-connector check, given node1's 12VHPWR history. | 2 × 5080 | — | The owner's hardware. |
| 3 | **Tree printing for scoring:** `v5e-print-trees` exists only on `v6/wp-i-tree` (Lean v4.34). K7/K8 cannot be read without it. | blocks the read ~Wed 28 | CPU ≤ 16 h [design] | Tree-train's code. |
| 4 | **WP-M's suggestion to report K7 by gold-length bucket** (its finding: 0.000 on all 404 targets ≥ 24 tokens under the block sampler, so a tree-vs-flat null there is unreadable). It would be report-only beside the signed rule. | — | — | A scorer extension (tree-train's) and, beyond report-only, your signature. |
| 5 | **X-074's read** needs an explicit-pairing scorer (v5e-score can't tell X-074 from X-066), and its draws need node1 after Stage B. | ~Sat 31 onward | — | Its scorer belongs to WP-M or tree-train. |

**Recommendation:** 3 is now the critical path: printing must exist by ~Wed 28 or the drawn inputs wait.

---

## 3 · What changed since 23 Oct 17:15Z

- **node1 CPU — WP-O's v6b encode-view build (your held-out DESIGN A, ruled today) is running since 18:14Z**, about 21 h
  [d, v6a's measured pipeline], so it finishes ~Sun 15:00Z. It started now so that it finishes before the CPU-bound K7
  tree draws resume (~Mon 12:50Z). Limits: MemoryMax 40 GB, CPUs 12–31, nice 10, frozen checkout `769e45c`; queue on main
  `c923ef2`. **Freeze, relayed for gen1's integrator:** nothing may change `scmd/data/view/*.py` on the line that merges
  WP-O until the build finishes. The view records the frozen checkout's code_sha, and gen1 must merge WP-O's view code
  unchanged, or gate runs refuse the view (V07-05). I don't know who integrates gen1.

- **K7: X-067 s1's tree draw is complete** (12:50Z): 160,000 `ok`, 25.3 h, 0.569 s/candidate overall. The CPU contention
  eased overnight. X-066 s1's flat draw follows on node1.
- **Your rulings (≈14:40Z):** ws-rtx4090 takes the K7/K8 tail before Stage B, and X-068 is drawn at `preorder`.
  - **ws-rtx4090:** a queue (`2021578`) draws X-066 s2 (moved off node1), then X-068 s2, chain-armed on X-068 s2's epoch 100.
  - **node1:** `orch-k7-swap.sh` replaces the r2 queue's last job (X-066 s2) with X-068 s1. X-068 s1's checkpoint was
    copied from ws-rtx4090, sha256 equal.
  - **Plumbing check:** a CPU draw of X-068 s1 at `preorder` passed (4/4 `ok`, `init_seed 1`).
- **A dead code path in my init-seed fix:** it looked for the flag at `payload.init_seed_from_run`, but the trainer writes
  it at `payload.spec.init_seed_from_run`. The `--config` fallback kept every manifest correct (`init_seed = seed`, source
  "config"). Fixed and tested on all four K7 runs (`4fc246e`). The running queue is unchanged.
- **X-075 rescue:** 3+4 s1 resumed on top GPU1 exactly at step 184,179. X-068 s2 and the X-075 queue launched on schedule.
- **WP-M → Stage B:** you set aside the v6b 7-day plan for the science audit. Stage B is placed after the K7/K8 tail. Its
  two K7 findings are relayed as decision 4, unverified by me.

## 4 · What is not claimed

- **No K7/K8 result exists.** Reading it also needs tree printing, verification, the tree gold control, and X-068's two seeds.
- **Every time after now is derived** from each run's measured rate. Tree-draw times assume node1's CPU stays near today's load (~2); at 10-23's load 40 they ran ~22% slower.
- **The X-075 cross-host resume** landed at the exact step. Its first post-resume epoch is not separately checked.
- **Stage B's cost** is WP-M's own derived estimate (~54 card-h for the screen). Its stratified pilot (P0b) runs first and re-prices it.
- **The calendar is not updated:** `coloc.fourcade@gmail.com` is not reachable from this session.
