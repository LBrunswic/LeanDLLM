# SCMD fleet — the week ahead · 2026-11-01 (00:45Z)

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
- **node1 runs X-093's full run**: prescreen 3.4 h and training 4.2 h done (far under budget); the test-eval draw runs to
  ~14:30Z ±3 h [owner], the pool draw ~1 h, then the **X-094 GPU pilots r2** (~5.5 h). X-093's read.json ~19:30Z.
- **ws-rtx4090 draws the flat variants**: X-074 s1 and s2 drawn and verified; X-071 s1 drawing since 19:45Z; to ~Tue 3 Nov.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **The [S50]/[S50b] signature** (draft `doc/v6-gates-draft-2026-10-19.toml` on gen1): Holm family, decision_stratum all vs 8+, min_abs_gain 0.02, bridge at 1×, tree gold control per slice | **needed by ~Sat 31 Oct 06:30Z** (A1's 1× read) | — | Your signature. |
| 2 | **X-094's Hammer groups 3–4** (paper budget ~61 h + P2M ~44 h of node1 CPU; wall-clock budget, so they need a quiet node1) | node1 CPU after X-093 (~Sun 1 Nov) | ~4.5 CPU-days | Priority vs the X-094 main round. |
| 3 | **node1's memory**: Memtest86+ still owed | — | an overnight with node1 dark | Hardware, and when. |

**Recommendation:** 1 — the first gen-1 read lands Saturday morning.

---

## 3 · What changed since the 30 Oct 12:45Z deck

- **third REBOOTED Sat 31 Oct ~13:25Z** (no shutdown record) and killed A8 and A4; both cards sat dark ~11 h until found at
  00:37Z. Both had an intact checkpoint at step 115,948 (13:03/13:11Z); the NUL-tailed metrics files are quarantined and the
  live ones truncated at the last complete line; both trunks resumed 00:38Z. Their 1x checkpoints move ~12 h later.
- **A1's 1x read draws run on node1** since 15:38Z (verify beside on the CPU); **A0's 1x checkpoint exists** (cd1x ok 00:31Z), so
  its draws follow A1's. **A4/A8's 1x draws move to ws-rtx4090** after the flatvar draws (your draw-host relaxation, `feec713`/
  `48e1dfb` on gen1). **X-094's five GPU pilots r2 all finished ok** (15:38Z).
- **X-093 READ** (owner, report-only): pass@1 +0.009 [+0.006, +0.013] against a predicted >= +0.05 — not met; coverage traded
  (pass@32 -0.022). In main's register (`461f82b`).
- **ws-rtx4090's disk**: per your instruction, its ~/scmd/runs is being copied to node1 where node1 lacks a file, and each run
  dir deleted on ws-rtx4090 only after node1 is verified to hold every file (X-071/X-072 kept while the flatvar draws read them).


- **X-093 run1 COMPLETE** (~09:45Z): all 5 GPU and 7 CPU jobs ok; its pre-registered read is the owner's (V6 tree).
- **A1's 1× checkpoint exists** (cd1x ok 06:18Z); its trunk-rest is training. The [S50] read's draws are being specified by the V6b
  specialist — **your [S50]/[S50b] signature is what the READ waits on**.
- **X-074 read** (WP-M, report-only): flat AR beats flat diffusion by +0.053 pass@32 [+0.034, +0.074]; with K7/K8 the 2×2 says
  generation ORDER dominates representation. `~/Dropbox/LeanDLLM-literature/scmd-x074-read-2026-10-31.md`.
- **X-094 GPU pilots r2 running on node1**: DSP-nc and Kim-1.7 ok; DSP-cot, Pyth-4, Goe-8 next (~15:30Z).
- **third GPU0 has a cooling fault** (78–79 °C at fan 50%, ~41 h of SW thermal slowdown; GPU1 60 °C): A8 ~15% slower per token,
  results unaffected (step-indexed). The fix is physical — the host owner's.


- **A8's phase 2 (+FLT/NS/Euler) advanced at step 53,000 by trigger** (15:12Z 30 Oct): 0 compile events, allocated 10.34 GB;
  ms/step +31% (1,028 → 1,347, the full mixture's longer rows), which moves A8's end to ~Tue 10 Nov [d]. A4 runs faster than its
  pre-flight (0.90 s/step) → ~Sat 7 Nov.
- **X-093** trained 200 steps in 4.2 h; its eval draw runs since 18:28Z. Training reward rose after step ~90 (in-sample, not the read).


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
