# SCMD fleet — the week ahead · 2026-10-16 (12:05Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Re-planned 2026-10-16 12:05Z on node1 by orchestrator session
79eac270, which took the role at 11:35Z from 71bc10f5 (heartbeat 35 h old, so no `--force`). Earlier
passes are in git history; the 13–15 Oct decks are `scmd-orchestrator-2026-10-1{3,4,5}.html`.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — needs an OK before it launches. **Grey** = unfilled, reason on hover.
The grey bars at the left edge of each 5080 and both 4090s are this morning's dark hours.

**What the chart says.**

- **6 of 6 working cards are busy again, since 11:52Z.** Every card was dark this morning: the
  three workstations lost power Thursday ~15:55Z, and node1 was waiting for checkpoints that stopped
  with them. All four trainers resumed from their last checkpoints at 11:39–11:40Z.
- **Today the [S43h] arm-1/2 trainers finish** — lean_core_shown s1 ~14:12Z, init_shown s2 ~16:46Z,
  init_shown s1 ~18:43Z (measured, median step time). Each 5080 then starts its next job by itself:
  X-075 4+7, X-075 6+5, and arm 3's second seed.
- **The two 4090s draw [S43h] until Saturday midday.** node1 started with an interim group, because
  no headline checkpoint was ready yet. Headline groups take over as each one lands. Then the tree-train
  tails start by themselves: X-067 on node1 (~Sat 12:05Z), X-066 on ws-rtx4090 (~Sat 12:25Z).
- **The draws slipped ~17 h, and that lands on X-067.** Its fixed Sunday 15:30Z deadline now cuts s2
  after ~20 h, and node1 is unfilled from then until arm 3's draws on Tuesday 02:10Z (decision 1).
- **From Monday the 5080s free one by one**: third GPU0 Mon 14:15Z, third GPU1 Tue 02:09Z, top GPU1
  Tue 02:30Z, top GPU0 Tue 10:50Z. None has a next job queued. The tree-train session owns the ladder's
  next rungs (decision 3).

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **X-067 s2's deadline: Sun 15:30Z → Tue ~02:00Z.** One `--deadline` in `2026-10-13-node1-x067-tail-s2.toml` (both jobs). s2 then finishes (~Mon 20:00Z [d]) instead of being cut ~20 h in. Asked of the tree-train session on the 15th; no change has landed on any branch | node1 Sun 15:30Z → Tue 02:10Z | none: arm 3's s1 draws cannot start before Tue 02:09Z anyway | The queue is the tree-train session's design; yours if they do not answer. |
| 2 | **Re-run LeanPTX's timing phase** once its lead fixes `bench.py:257`. It failed after 39 s (`.view` on a non-contiguous tensor), so the fp32 flash-vs-SDPA cases you folded in produced nothing. Cert, a1 and the sweeps completed. Needs ~1 h, exclusive. Best window: node1 Sun 15:30Z if 1 is declined, otherwise a draw-group boundary | node1, ~1 h | delays the next [S43h] group by ~1 h | Outside SCMD, and on node1's card. |
| 3 | **The 5080s from Monday**: X-075's next rung (3+4), X-074 (natural AR, CODE PARTIAL: the scorer cannot yet tell its draws from X-066's), or second seeds of 4+7/6+5. Nothing is queued past each current job | third GPU0 Mon 14:15Z, third GPU1 / top GPU1 Tue ~02:00Z, top GPU0 Tue 10:50Z | ~3–3.4 d per rung [d] | The tree-train session picks arms. Yours is the order. |
| 4 | **[S43h]'s sequential read** (report-only; its owner ranks it below headline and interim). Proposed on ws-rtx4090 Mon 16:00Z → Tue 08:00Z, which delays nothing | ws-rtx4090, ~16 h | X-068 starts on that card ~16 h later, if its smoke has passed by then | You ranked the tree arms first on the 4090s. |

**Recommendation:** 1, yes. It costs nothing, and without it ~35 h of node1 go dark. 4, yes, in its window. 2 when the fix lands.

---

## 3 · What changed since the 15 Oct 00:20Z pass

- **Site power loss, Thu 2026-10-15 ~15:55Z.** The journals of `ws-rtx5080-third`, `ws-rtx5080-top`
  and `ws-rtx4090` all end between 15:54:31Z and 15:55:01Z with no shutdown sequence, and all three
  booted at 20:04–20:07Z. node1 did not reboot (up 12 days). Every job on the three hosts died, and
  their resume guards died with them. **Nothing restarted for ~20 h.**
  - killed mid-run: lean_core_shown s1 at e96, init_shown s1 at e88, init_shown s2 at e91, arm 3
    `none_deep` s1 at e2 (it had started 13:23Z). lean_core_shown s2 had **completed** (Thu 13:19Z).
  - **the seed-2 lean_core_shown headline draw** was cut at 173 of 1,000 targets. Its `draws.jsonl`
    existed with **no `manifest.json`**. The v2 launcher checked `draws.jsonl`, so on a restart it would
    have **skipped it as drawn**. Quarantined, not deleted:
    `ws-rtx4090:~/scmd/quarantine/s43h-leancore-shown-s2-e100-PARTIAL-173of1000-no-manifest-powerloss-2026-10-15T1554Z`.
    The ssh session carrying that draw had already dropped by 16:50Z, and the launcher stopped then.
- **Repaired and relaunched, 11:39–11:52Z:**
  - **all four trainers resumed** on their own cards, from their own checkouts at the run's recorded start sha
    (`2653fc8` / `9237d80`, clean). Each log reads `resumed at step N` at the expected step. The first
    `supervisor check` passed for each.
  - **three `metrics.jsonl` had a NUL block** (2,148 / 359 / 2,580 bytes) where the pre-crash tail
    had been. The resume's first record sat right after it. The store's reader raises `CorruptRecord` on
    such a line, so any later rebuild or report would have failed. The NULs were **overwritten with spaces
    in place**: same length, no offset moved, no record dropped, safe beside the trainer's `O_APPEND`. Every
    line now parses. Offsets and pre-repair hashes: `/data/scmd/pm/orch-nulfix-2026-10-16.jsonl`. No other
    JSONL on the three hosts has a NUL byte.
  - **resume guard v2** (`orch-s43h-resume-guard.v2.sh`) installed beside each trainer. v1 hard-coded
    `cd ~/LeanDLLM-v5e`, so the guard on arm 3 would have resumed it from a checkout that is not its start sha. v2 takes
    the code dir and refuses on a sha mismatch. The armed top-GPU0 arm-3 launcher was re-armed as
    `orch-s43h-arm3-launch.v3.sh` to install v2.
  - **draws re-armed** as `orch-s43h-draws.v3.sh {1,2}`, which replaces the headline and interim launchers. Same
    cards (`draw_hosts`), the same clean `ce412a8` checkout, the same arguments. Three changes: a group is done only
    when its `manifest.json` exists; the drawer runs **detached** on its host and is polled, so a
    dropped ssh no longer kills it; and it draws an interim group while no headline checkpoint is ready,
    with headline first at every boundary. The owner's "interim after headline" is a priority. No draw
    depends on another's order, and `orch-s43h-verify.sh` still verifies interim only after the four
    headline verdicts.
- **LeanPTX's node1 evaluation ran Thu 14:30–14:45Z, rc=1** (`/data/scmd/pm/orch-leanptx-eval-node1.out`).
  Its timing phase failed (decision 2). The rest completed. The card was idle from 14:45Z.
- **X-066 and X-067 were cut on schedule** at Thu 14:30Z, at e96 and e80. Both are resumable and their
  tails are queued.
- **Register:** X-066, X-067, X-075 and X-079 carry dated status lines. X-067's description still said
  "not started".

---

## 4 · What is not claimed

- **No result is read by this role.** LeanPTX's rc and the path to its output go to its lead. The
  failure's mechanism is quoted from its traceback, and nothing in its result files was opened.
- **"Power loss" is an inference**: three hosts, one site, abrupt journal ends inside 30 s of each other,
  and a ~4 h gap before the boots. No UPS or facility record was consulted.
- **Times: today's trainer ends are measured** (median step time over the last 3,000 steps, 11:58Z,
  partly from before the crash). **Every later time is derived.** Draws come from [S43f]'s sibling
  durations on the same card (node1 6.7 h, ws-rtx4090 6.85 h per headline arm, ~2.7 h per interim group).
  Arm 3 s2 on top uses s1's measured rate on third. The X-075 rungs come from the pre-flight × 1.31.
- **The arm-3 draw launchers are not written yet.** Their blocks are tinted because they need no
  decision (`draw_hosts`), but they will not start by themselves until the next pass writes them
  (v3 copies, before Tue 02:00Z).
- **`score-headline` is expected to exit rc=1** until arm 3 is drawn (campaign-wide `runs_complete`).
- **The agenda is back:** `coloc.fourcade@gmail.com` is reachable this pass. 13 events (marked free, prefixed `SCMD ·`) sit at each ETA from today to Tue 20 Oct. Each carries its ETA basis, launcher and warnings. Past passes created none.
- **The power loss's cost** is ~20 h × 6 cards of wall time and four checkpoint-to-crash tails (15–40 min
  each), recomputed on resume. No checkpoint was lost or corrupted.
