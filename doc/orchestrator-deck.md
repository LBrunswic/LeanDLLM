# SCMD fleet — the week ahead · 2026-10-23 (17:15Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session 8134b68f. Earlier decks are in git history.

**Your instructions.** **"Pending evaluations first, then you chose the next training"** (2026-10-22) · **"Finish X-075
first"** (2026-10-23 17:00Z) · *"Schedule as needed."* · *"leverage what we have."*

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by itself.
**Outlined** = proposed. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **4 of 7 cards work.** third (both GPUs) is **out of service** after two abrupt stops in 10 h. hyperlolipop is dark on purpose.
- **node1 draws the K7/K8 headline, CPU-starved.** Other sessions' v6 CPU work holds node1's load at 40 on 32 cores. The tree
  sampler is CPU-bound, and the X-067 s1 draw runs at 0.88 s/candidate against 0.72 uncontended. It lands ~Sun 02:40Z [d],
  inside its 48 h timeout only while the average stays below ~1.08 s.
- **X-075 finishes on top GPU1**, as you chose: 4+7 s1 → 3+4 s1 (from epoch 73) → 4+7 s2 (from epoch 65), the ladder
  complete ~Sun 20:00Z [d]. Then X-072 s2.
- **X-071 s2 and X-072 s1 moved to top GPU0** behind X-071 s1 (from ~Sun 15:30Z). X-068 s2 starts on ws-rtx4090 ~18:25Z.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **X-068's draw policy:** the prereg says `sequential`; the causal tree-AR model can only decode `preorder` (`tree_sample.py:586`; `tt_score.py:641`). No ruling found. | ws-rtx4090 from ~Sun 22:40Z | none | It reads a signed pre-registration. |
| 2 | **node1's CPU is oversubscribed** (load 40 / 32 cores, v6 WP-M/WP-D/WP-L work), which slows the CPU-bound tree draws. A CPU budget for node1 while K7 draws, or accept the slip. | node1, now → Fri | days of K7 slip | It arbitrates between sessions. |
| 3 | **third's hardware:** two abrupt stops on 10-23 (02:02Z, 12:01Z) under dual-GPU load, after 10-16's four. It gets no more work until its owner looks. Worth a PSU / power-connector check, given node1's 12VHPWR history. | 2 × 5080 | — | The owner's hardware. |
| 4 | **Tree printing for scoring:** `v5e-print-trees` exists only on `v6/wp-i-tree` (Lean v4.34). | blocks the K7/K8 read | CPU ≤ 16 h [design] | Tree-train's code. |
| 5 | **Draw cost:** K7/K8 needs ~6 draws × 32–44 h on the 4090 class. The batch is fixed for consistency across arms. | — | — | It touches a signed protocol. |

**Recommendation:** 1 by Sunday evening, and 2 now. Every hour of CPU contention is roughly an hour of K7 slip.

---

## 3 · What changed since 11:45Z

- **third stopped abruptly again at ~12:01Z**, 30 minutes after both X-075 runs resumed. The journal ends with no
  shutdown sequence, the metrics files had NUL tails again (2,228 / 3,221 bytes), and no checkpoint was gained. The
  evidence is preserved in third's `~/scmd/quarantine/`, and the live files are truncated.
- **You chose "finish X-075 first".** The two stranded runs' latest checkpoints (3+4 s1 epoch 73, 4+7 s2 epoch 65), run_id
  and metrics were copied third → node1 → top, sha256 equal at each end. Same card class and stack: Python 3.12.14,
  torch 2.11.0+cu128. They resume on top GPU1 after 4+7 s1, then X-072 s2 (`ab7a938`). That card's previous chain to
  X-072 s2 and both chains on third were disarmed before firing.
- **X-071 s2 and X-072 s1 re-placed on top GPU0** behind X-071 s1 (`3aa8035`). X-072 keeps a GPU smoke on that card.
- **You skipped WP-M's GPU pre-flight**: the node1 window is cancelled, and O1/O4 wait for the v6 trunk's launch commit.
  WP-M reports three items for that launch (its findings, not verified here): V02-01 (provenance records the v5e
  tokenizer for v6 runs), V07-02 (a run without `--stop-at-step` overshoots by 2,452 steps) and V04-01 (each epoch start
  idles the leased card ~8–11 min).
- **K7 r2 runs slower than r1** (0.88 vs 0.72 s/candidate). Its GPU often reads 0% while the process sits at ~800% CPU, so
  the tree sampler is CPU-bound and node1's load matters (decision 2).

---

## 4 · What is not claimed

- **No K7/K8 result exists.** Reading it also needs tree printing, verification, the tree gold control, and X-068's two seeds.
- **Every time after now is derived** from each run's measured rate. The K7 times assume today's CPU contention persists.
- **The X-075 resumes on top are the first cross-host resumes of these runs.** Same stack, but the first epoch after resume
  is the check.
- **The calendar is not updated:** `coloc.fourcade@gmail.com` is not reachable from this session.
