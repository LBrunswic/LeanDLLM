# SCMD fleet — the week ahead · 2026-10-13 (01:55Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** (what each GPU does for the next seven days) ·
**decisions that fill the gaps** · **what changed** · **what is not claimed**. Re-planned 2026-10-13
01:55Z on node1 by the orchestrator session that took the role on 12 Oct 12:49Z. The 12 Oct deck
(`scmd-orchestrator-2026-10-12.html`) holds that day's full account.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — designed work that needs an OK before it launches. **Grey** =
unfilled, and the reason is on hover.

**What the chart says.**

- **4 of 7 cards are working, all on `l1seq160`** (X-064's pass@128 re-read with the sequential
  sampler). **67 of 100 chunks were done at 23:43Z**, at ~4 an hour, so the end is **Tue 13 Oct
  ~07:00–09:00Z** (derived). Verification has caught up, with 0 pending. The 200-target scores
  landed at 17:03Z.
- **X-062 is retired; [S43h] replaces it** (your ruling, 13 Oct). Third's two cards are free, and
  nothing is placed on them until [S43h] is signed.
- **[S43h] is drawn in outline from an assumed signature at Wed 00:00Z.**
  - Arms 1–2 (`lean_core_shown`, `init_shown`, 4 runs) train on third and top for ~2.5 d.
  - Their draws then run on node1 and ws-rtx4090 Fri–Sat, the only cards the pre-registration
    allows.
  - **Arm 3 (`none_deep`, 3–4 d) is deliberately unplaced** (section 2, decision 2).
- **From Tuesday ~08:00Z to [S43h]'s start, node1, ws-rtx4090 and top are dark.** The tree-based
  DLLM specifications you expect tonight are the candidate fill.
- **node1's CPU is shared.** Cores 0–15 run scmd-lead's v6a build, whose heavy steps reach their
  60 GiB cap. Cores 16–31 run the code-tree build (a 24 GB slice with an automatic freeze service)
  and the post-mortem session's CPU work (≤24 GB, one job at a time). Both pause on memory stalls
  above 10%, and both must yield by 07:30Z for `l1seq160`'s merge step.
- **hyperlolipop is dark all week**: your workstation.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **Sign [S43h]** when its draft is complete. It cannot land yet: arm 3's view id is a placeholder, the measurement list is not written, and the CPU smoke, the unit suite and the `bd0f6dd` cherry-pick are pending | third + top from signature (arms 1–2); node1 + ws-rtx4090 Fri–Sat (draws) | 4 runs × ~2.3–2.8 d, plus 2 × ~3–4 d for arm 3 | It is a pre-registration. The draft is `doc/v5e-S43h-draft-2026-10-13.md` (post-mortem session). |
| 2 | **Where arm 3 (`none_deep`) trains.** The draft proposes node1 + ws-rtx4090. But every [S43h] draw is pinned to those two cards, so 3–4 d of training there would hold arms 1–2's draws until ~day 4. Options: (a) train it on the 5080s after arms 1–2, if its ~1.7× slot tokens fit 16 GB (unmeasured); (b) train it on the 4090s and accept the draw delay; (c) stagger | 5080s Fri→ (a) or 4090s (b) | a ~1.5 d delay to arms 1–2's reading under (b) | It trades the time to arms 1–2's reading against arm 3's start. Training is not card-bound, but the draft names cards. Recommendation: (a), decided once the view's step time and peak memory are measured at its freeze. |
| 3 | **What runs on node1, ws-rtx4090 and top from Tue ~08:00Z until [S43h] starts** | 4 cards, ~16 h each, or longer if signing slips | — | The tree-based DLLM specs land tonight, and their first arms are the candidates. |
| 4 | **Replace [S43f]'s `score/` with the rescore.** You approved this on 12 Oct; this session's permissions blocked it | — | none | The command is in section 4. |
| 5 | **The experiment register is split across branches.** X-062's row is now on main too, marked superseded. X-056…X-061 remain on three worktree branches | — | — | A merge decides which is canonical. |

**Recommendation:** 1 as soon as arm 3's view freezes. Then 2(a) if the 16 GB fit holds, which keeps
node1 and ws-rtx4090 free for draws all week.

---

## 3 · What changed since the 12 Oct 23:45Z pass

- **X-062 retired (your ruling: "S43h replaces S43g", 13 Oct ~01:45Z).** The [S43g] marker was never
  created. At ~01:50Z the orchestrator stopped X-062's two held supervisors on third (pids
  1095091/1095092), so a stray marker can no longer start it. Their unused resume queues are in
  `third:~/scmd/quarantine/x062-retired-2026-10-13/`. Code and list stay on `orch/v5e-foundation-pilot`.
  The register now carries X-062 as **SUPERSEDED by [S43h]**.
- **[S43h] is drafted** by the post-mortem session. It has three arms, each against [S43f]'s reused
  `none`:
  - `lean_core_shown`: the 164 constants shown as slots, with a static id;
  - `init_shown`: 1,164 Init constants shown the same way;
  - `none_deep`: `none` on a view that also shows structure fields, owners, instances and depth-2
    ancestors.

  Status: code for arms 1–2 is on `v5e/core-shown` with 182 targeted tests and an inert proof. Both
  lists resolve with 0 misses, and R9 at construction is in band (0.045 and 0.033). The draft is
  unsigned and nothing is placed.
- **CF-18 confirmed and fixed** (`exp/tree-train` `bd0f6dd`, `scmd/train/{ckpt,loop,run}.py`). Before
  it, every resumed flat run restarted its masking stream at the seed. A run that never resumes is
  byte-identical either way; the orchestrator read the diff, and the code-tree session confirmed it.
  [S43f]'s resumed runs were affected, `none` s2 among them. The post-mortem's first assessment is
  "doesn't move D7" (reasoning, recorded as a caveat). [S43h] requires the fix on its launch branch.
  So far it is on `exp/tree-train` and `tt3/fix` only.
- **Memory stalls on node1, 01:19–01:32Z** (PSI full avg60 up to 14%), from scmd-lead's v6a build.
  The code-tree slice froze for 11 min, and the post-mortem session killed its smoke and paused.
  Both resumed under their rules. The code-tree session now runs its rule as a service
  (`treetrain-governor`), and its two Lean passes are approved for ~02:30–05:30Z (stop by 07:30Z).
- **Carried from 12 Oct:**
  - `origin/main` carries everything merged that day;
  - 10 idle worktrees were removed;
  - [S43f]'s headline is written up (post-mortem: D7 = `none`);
  - the previous orchestrator's scorer-flag defect is recorded;
  - v6b finished and holds nothing.

---

## 4 · What is not claimed

- **No result is read by this role.** `l1seq160`'s 200-target scores and the [S43f] headline are
  quoted only from the post-mortem's write-up. The 1,000-target scores go to the post-mortem session
  when they land.
- **[S43h]'s blocks are outlines on an assumed signature date.** The draft's arm-3 cost (3–4 d) is
  its own estimate, and the 16 GB fit is unmeasured.
- **The `l1seq160` end is derived** from 8 h of chunk completions.
- **Owed (approved 12 Oct, blocked by this session's permissions):** on node1,
  `cd /data/scmd/data/s43f_v1 && cp -a score score.unread-orig-2026-10-11 && cp -a postmortem/score-rescored/. score/`.
- **The agenda:** this session's calendar connector does not load. The previous orchestrator's
  events stand, and no new event exists for `l1seq160`'s end or for [S43h].
