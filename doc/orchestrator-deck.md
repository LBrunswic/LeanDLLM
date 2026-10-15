# SCMD fleet — the week ahead · 2026-10-15 (00:20Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Re-planned 2026-10-15 00:20Z on node1 by orchestrator session
71bc10f5 (role taken 2026-10-13 18:43Z). Earlier passes are in git history; the 13 and 14 Oct decks are
`scmd-orchestrator-2026-10-1{3,4}.html`.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — needs an OK before it launches. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **6 of 6 cards are working.** The four [S43h] arm-1/2 trainers finish Thu 12:35–22:00Z (measured from
  median step times). X-066 and X-067 are cut at Thu 14:30Z.
- **Thu → Fri, the 4090s draw [S43h]** for the seed `draw_hosts` gives each card: headline (epoch 100,
  n = 160) and then interim (epochs 50 and 16, n = 64). That is ~25 h per card. Then each card's tree-train
  tail starts by itself: X-066 s2 on ws-rtx4090 (~Fri 16:00Z), X-067 s2 on node1 (~Fri 20:00Z).
- **Thu → Mon, the 5080s train**: arm 3 (`none_deep`) on third GPU1 and top GPU0, and the X-075 rungs
  (4+7, 6+5) on third GPU0 and top GPU1, each starting as its [S43h] predecessor ends.
- **Mon–Tue, arm 3's draws** come to node1 (s1) and ws-rtx4090 (s2).
- **Gaps, all with a filler in sight:** node1 Sun 15:30Z–Mon 03:00Z (X-067 s2's Sunday cut, decision 2);
  ws-rtx4090 Mon 11:00Z–Tue 22:00Z (X-068 once its smoke passes); every 5080 from Sun–Mon (next ladder
  rungs, not yet queued).

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **[S43h]'s sequential-sampler read** (report-only, seed 1, both arms, card-matched to none's l1seq chunks). Its owner puts it below headline and interim, and says no decision depends on it. Placed as **proposed** in windows that delay nothing: node1 Mon 03:00–14:00Z, ws-rtx4090 Sun 19:00Z–Mon 11:00Z. top's 45 chunks (~14 h per arm) come later on a free 5080 | node1 ~11 h, ws-rtx4090 ~16 h | X-068 starts on ws-rtx4090 ~16 h later | You ranked the tree arms first on the 4090s; this read competes with X-068 for that window. |
| 2 | **X-067 s2's deadline.** Its queue cuts at **Sun** 15:30Z because I told the tree-train session arm 3 ends Sunday; it ends ~**Mon** 16:00Z. A renamed Mon-deadline copy lets s2 finish (~Mon 03:00Z). Asked of the tree-train session | node1 Sun 15:30Z → Mon 03:00Z | — | Theirs to write; yours only if they decline. |
| 3 | **[S43h] arm 3's 5-day timeout** against its 3.9–4.2 d estimate (~1.2×, X-043's case) | third GPU1 / top GPU0, Mon–Tue | a dark card for hours if it fires | A change to a signed launch. |

**Recommendation:** 1, yes, in the proposed windows.

---

## 3 · What changed since the 14 Oct 09:50Z pass

- **Four armed launchers could never have fired, and are fixed.** The two [S43h] arm-3 launchers and my two
  X-075 launchers tested "is the predecessor's trainer still alive" with `pgrep -fc 'scmd.train.run…'`
  inside an ssh command string. The remote shell carrying that string matched itself, so "alive" read ≥ 1
  forever (tested: 1 for a run id that does not exist). The fix is `'[s]cmd…'` (tested: 0 / 1). All four were
  stopped through their STOP files and re-armed as `.v2.sh` with identical arguments at 00:00Z. v1 kept
  as `.v1-selfmatch.sh`. Nothing had fired, so nothing was lost; arm 3 would have silently missed Thursday.
- **[S43h]'s draws, verification and campaign are set up**, per its measurement owner (post-mortem session):
  - campaign `s43h_v1`: none's **epoch-100** draws, verdicts (cmp-identical) and floor copied from
    `s43f_v1`. **Not** none's interim jobs, which ran on top (outside `draw_hosts`) and would make every arm UNREAD.
  - headline launchers `orch-s43h-e100-draws.v2.sh {1,2}`, interim launchers `orch-s43h-interim-draws.sh {1,2}`.
    Clean checkouts at `ce412a8` (node1 `~/LeanDLLM-s43h-draw`, ws-rtx4090 `~/LeanDLLM-v5e`), torch 2.11.0
    on both, matching none's draws. v1 of the headline launcher refused on ws-rtx4090's 9-character short sha;
    it refused safely, and v2 prefix-matches.
  - verification `orch-s43h-verify.sh` on node1's CPU (6 workers, [S43f]'s arguments), headline first.
  - **scoring armed** (`orch-s43h-score.sh`, from `~/LeanDLLM-s43h-scoring` at `d3238d0`). The owner's scorer
    fix `129489d` (per-arm validity; an unread arm's `qualifies` reads False with its reason) is merged:
    `v5e/s43h-arm3` fast-forwarded, `orch/s43h-arm3-placement` → `d3238d0`, 29/29 scorer tests. `score-headline`
    runs once all six epoch-100 verdicts exist (~Fri morning [d]); the full score once the interim verdicts exist.
- **The tree-train tails are staged**: `~/LeanDLLM-tt-b91067d` on node1 and ws-rtx4090, and `supervisor check`
  passes for both queues. The draw launchers start them after each card's interim groups.
- **[S43h] arm 2's epoch-16 reads passed** (13 Oct; in the 14 Oct deck). All four arm-1/2 runs are read.
- **CPU:** LeanPTX compiles on third in a 40 GB / 12-core slice. On your go-ahead, its full build peaked at
  35.1 GB. third's two trainers moved +2% (GPU1) and +8% (GPU0, the clock-capped card, so not attributable).
- **LeanPTX's 4090 evaluation is booked** on node1, Thu ~14:30Z → hard stop 19:00Z. The separate flash-vs-SDPA bench was retired 07:52Z on your "fold", and its fp32 cases run first in this evaluation's timing phase
  (your request; the LeanPTX lead's shape: ~3 h, chunkable, <4 GB, exclusive for timing). node1 has no
  flash-attn 2, so its FA2 baseline comes from the laptop or its own env under `~/leanptx`; nothing touches the
  SCMD envs. On your "proceed" its gate is armed (`orch-leanptx-eval-node1.sh`): it runs only a deployed entry script whose sha256 matches the one I record after reading it, after a passing dry run. The interpreter is the `scmd` env read-only, not node1's base python, whose torch is the orphaned user-site tree. [S43h]'s s1 draws start after it (~19:00Z, not 18:45Z).
- **No host rebooted** (uptimes: node1 since 3 Oct, third 23 Sep, ws-rtx4090 26 Aug, top 10 Aug).

---

## 4 · What is not claimed

- **No result is read by this role** beyond the four epoch-16 stop-clause readings, which the stanza
  routes to you. No [S43h] score exists yet; when it lands, its rc and path go to the owner, who reads it. **Expected: `score-headline` exits rc=1** until arm 3 is drawn (~Mon/Tue). The campaign-wide
  `eval.s43h_runs_complete` row fails while `none_deep` has no draws; arms 1–2 are still read on their own
  validity. That is not a fault. Arm 3's score goes into a new out dir the owner will name.
- **Every end time after Thu is derived**: trainer ETAs from the last 3,000 steps' median step time,
  draws from [S43f]'s sibling durations (6.7–7.2 h per arm at n = 160), arm 3 and the X-075 rungs from
  design estimates.
- **The agenda:** the calendar connector's account cannot see `coloc.fourcade@gmail.com`; no events.
- **The register split is closed on `main`** (X-065…X-078 since `b584b92`); `exp/tree-train` itself is not merged.
