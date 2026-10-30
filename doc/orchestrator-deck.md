# SCMD fleet — the week ahead · 2026-10-30 (12:45Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session b4b5d23f; previous deck in git history.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by itself. **Outlined** =
proposed. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **All 6 fleet cards work.** Four gen-1 arms train: A0 and A1 on top, **A8 and A4 on third** (since 01:15Z, from the fixed
  code; 0 compile events). **A1's 1× checkpoint — the first [S50] read — is ~Sat 31 Oct 06:40Z; A0's ~Sun 1 Nov 00:45Z**
  [measured 23:56Z–12:37Z rates]. (Earlier I gave A0 first at Sat 01:00Z — wrong; A1 is first.)
- **node1 runs X-093's full run** since 09:49Z (smoke r3 read clean; ~2 card-days [owner's estimate]), then the **X-094 GPU
  pilots r2** (card-detection fixed; ~5.5 h). Node1's CPU scores X-093 beside it.
- **ws-rtx4090 draws the flat variants** (X-074 s2 drawn and verified; s1 at 91k/160k) to ~Tue 3 Nov.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **The [S50]/[S50b] signature** (draft `doc/v6-gates-draft-2026-10-19.toml` on gen1): Holm family, decision_stratum all vs 8+, min_abs_gain 0.02, bridge at 1×, tree gold control per slice | **needed by ~Sat 31 Oct 06:30Z** (A1's 1× read) | — | Your signature. |
| 2 | **X-094's Hammer groups 3–4** (paper budget ~61 h + P2M ~44 h of node1 CPU; wall-clock budget, so they need a quiet node1) | node1 CPU after X-093 (~Sun 1 Nov) | ~4.5 CPU-days | Priority vs the X-094 main round. |
| 3 | **node1's memory**: Memtest86+ still owed | — | an overnight with node1 dark | Hardware, and when. |

**Recommendation:** 1 — the first gen-1 read lands Saturday morning.

---

## 3 · What changed since the 30 Oct 00:40Z deck

- **Gen-1 A8 (curriculum) and A4 (tree) on third** (V6b specialist's placement `9b217ce`/`ef84d3f`; pre-flights ok:
  821 / 1,098 ms/step, 9.3 / 9.7 GB). **A8's phase 1 → +Mathlib advanced at step 16,000 by its trigger**: +2.9% ms/step,
  +0.4 GB, 0 compile events.
- **X-093 has a new owner** (the science session, "V6 tree") and **your three rulings are recorded** (`2e6cf09`: prereg signed;
  A2 confidence_init by delegation; A3 reward on the faster WP-S4 verifier, more CPU). Smoke r3: agree 164/164, tt_v1
  cross-check 54/54 → **run1 launched 09:49Z** (queues on main `a170f45`).
- **X-094**: the first GPU pilots all refused the card at 08:16Z (the scmd-hf env had no pynvml → card 'unknown'); fixed
  (`96b8792`, nvidia-smi fallback + a 2-s `card` check that reads all six arms ok on node1); r2 queued behind X-093 run1.
  Claude pilots done on the default account (OPEN-with-file re-pilot too). Hammer groups 1–2 done by 04:56Z.
- **Stage B vb2 re-run complete** (kcap16, kcap8, the kfill128 160-target subset + its verify — all ok).
- node1's GPU was idle 08:17Z–09:49Z (the failed X-094 pilots, until X-093's GO).

---

## 4 · What is not claimed

- **No gen-1, X-093, X-094, flatvar or Stage B result is read here.**
- **Every time after now is derived**, with its basis in the schedule.
