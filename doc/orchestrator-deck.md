# SCMD fleet — the week ahead · 2026-11-01 (12:40Z)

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

- **All 6 fleet cards work** (scan 12:37Z; no reboot anywhere since third's on Sat 31 Oct). Four gen-1 arms train: A0 and A1
  on top, A8 and A4 on third.
  - **A1** reaches epoch 90 around Thu 5 Nov 14:30Z and **A0** around Sat 7 Nov 23:15Z.
  - **A4** and **A8** run slower since third's reboot (1.12 and 1.17 s/step, measured 00:38Z–12:37Z). Their 1× checkpoints land
    around **Mon 2 Nov 18:00Z** and **19:35Z**, and epoch 90 around **Mon 9 Nov** [d].
- **node1's 1× read draws run 1.34× slower than estimated.** A1's headline draw is at 92,160 of 153,760 after 21 h. It finishes
  around Mon 02:40Z; c1 follows around Mon 11:20Z; then A0's six draws finish around **Fri 6 Nov 15:00Z** [d, the V6b
  specialist's estimate × 1.34].
- **ws-rtx4090** has X-072 s2 drawing (87,033 of 160,000), then X-072 s1, which brings the flat variants to around **Wed 4 Nov
  22:00Z** [4,048 cand/h measured]. A4/A8's 1× draws follow, to around Sat 7 Nov 07:00Z.
- **Outlined: X-096** (your new full fine-tuning arm) is pencilled onto node1 after A0's draws, Fri 6 Nov to around Sun 8 Nov,
  pending your signature.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **Sign X-096's spec §4.** Base X-067 s1. GRPO on the denoiser's weights under the exact `sequential` law. Prompts are held-out rows. Read is X-093's, 881 × 160. H1 = pass@1 ≥ +0.05 with pass@160 down ≤ 0.02; H2 = sharpening with narrowing. Coverage guard on dev pass@32. Spec `b0def57`; Dropbox `scmd-x096-tree-ft-spec-2026-11-01.md`. | node1, Fri 6 → Sun 8 Nov | ~47 card-h [owner, d] + node1 CPU verify | Your hypothesis and your signature. |
| 2 | **Where X-096's ~1 h node1 smoke goes.** Its code lands Mon–Tue, after the A1→A0 hand-off (~Mon 11:20Z). Option (a): wait for Fri. Option (b): pause A0's draw queue for 1 h mid-week; resumable by job, not within one. | node1, ~1 h | 1 h of A0 drawing | Trades read latency for X-096 latency. |
| 3 | **node1 after X-096**: the A0/A1 3× read (epoch 90), X-094's main round, or Hammer groups 3–4 | node1 from ~Sun 8 Nov | days each | Priority between campaigns. |
| 4 | **The [S50]/[S50b] signature** (draft `doc/v6-gates-draft-2026-10-19.toml` on gen1) | the A1/A0 1× READ (its draws end ~Mon/Fri) | — | Your signature. |
| 5 | **Expert-iteration arm** (designed in the X-096 spec, not built) | — | not costed | Whether to build it. |
| 6 | **third GPU0 cooling** and **node1's Memtest86+** | — | physical work / a dark night | Hardware. |

**Recommendation:** 1 and 4 first. For 2, (b), because one hour against a ~100 h A0 sequence costs little and keeps X-096's
start on Friday.

---

## 3 · What changed since the 1 Nov 00:45Z deck

- **X-096 SPECIFIED** in main's register (`ea25670`). You asked for a full fine-tuning arm; the V6 tree session designed it
  (spec and prereg `b0def57` on `rl/x096-tree-ft`, unpushed; prereg unsigned). No code yet.
- **ETAs re-derived from measured rates:**

  | item | was | now |
  |---|---|---|
  | node1's A0 1× draws | ~Wed 4 Nov | ~Fri 6 Nov — draws run 1.34× slower than estimated |
  | ws-rtx4090 flatvar | ~Tue 3 Nov | ~Wed 4 Nov — X-072 s1 still follows s2 |
  | A4 epoch 90 | Sat 7 Nov | Mon 9 Nov — slower since the reboot |
  | A8 epoch 90 | Tue 10–11 Nov | Mon 9 Nov — faster than its phase-2 estimate |

- **ws-rtx4090 offload done** (08:12Z): 69 run dirs copied to node1, verified, and deleted there; 19 GB → 812 GB free.
- No job died; the auto-relaunch watcher has fired nothing since it was armed (00:45Z).

---

## 4 · What is not claimed

- **No gen-1, X-093, X-094, flatvar or Stage B result is read here.** The pass@k slope table I sent you (tree diffusion +0.031
  per doubling of k) is my post-hoc reduction of verified verdicts, not any campaign's read.
- **X-096's cost and every time after now are derived**, with their basis in the schedule. The 1.34× draw slowdown is
  measured on A1's headline draw only; whether it is node1's CPU verify contention is not established.
