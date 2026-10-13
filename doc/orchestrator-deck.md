# SCMD fleet — the week ahead · 2026-10-13 (15:30Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Re-planned 2026-10-13 15:30Z on node1. Earlier passes are in git
history (`doc/orchestrator-deck.md` on `main`); the 12 Oct deck is `scmd-orchestrator-2026-10-12.html`.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — needs an OK before it launches. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **5 of 7 cards are working.**
  - **[S43h] arms 1–2** run on all four 5080s: `lean_core_shown` on third, `init_shown` on top.
  - **X-066 (tree-train's flat control)** runs on ws-rtx4090 since 15:05Z.
- **node1's GPU is idle after X-067's smoke ran out of memory** (15:05Z). The code-tree session has a
  ≤90-min diagnosis bite granted there (~17:00Z). **X-067 relaunches only when you approve its
  implementation amendment** (section 2).
- **[S43h] arm 3 (`none_deep`, signed 12:35Z) starts by itself on the 5080s as they free**: third GPU1
  ~Thu 14:00Z and top GPU0 ~Thu 21:00Z, ending ~Sun–Mon (design estimate 3.9–4.2 d).
- **Epoch-100 draws for arms 1–2** run on ws-rtx4090 (s2, from Thu 14:35Z) and node1 (s1, from
  ~Thu 21:00Z), after tree-train stops at its Thu 14:30Z deadline.
- **Unfilled from Thu–Fri:** top GPU1 (after `init_shown` s2) and third GPU0 (after `lean_core_shown`
  s1, which is clock-capped by day). Nothing designed targets them yet. **hyperlolipop** is your
  workstation.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **X-067's implementation amendment.** Coming from the code-tree session once its fix and equivalence test exist: compile `decode_tree` (its cross-attention runs eager and materialised a 3.44 GB score tensor at micro 8), and memory-map the 8.4M-node sidecar (host RSS 18.5 GB vs flat's 1.4 GB). No rule, config or objective changes, per that session | node1, from its OK → Thu 14:30Z | — | Your signature covers the configuration at `e10a0c1`. A code change under a signed run is yours to admit. |
| 2 | **What fills top GPU1 and third GPU0 from Thu–Fri** | 2 × 5080 | — | Nothing designed targets a 16 GB card after [S43h]. |
| 3 | **Third GPU0's heat** (86–91 °C; the owner's daemon caps it 12:00–01:00Z) | — | slower s1 | The box owner's. |
| 4 | **Tree-train's open design rulings**: X-074 eos/pad, X-075 6+5, K = 500, timeout scoring | — | — | Design. |
| 5 | **The register split**: X-065…X-078 on `exp/tree-train`, X-079 on main | — | — | A merge. |

**Recommendation:** 1 as soon as the code-tree session sends the equivalence result. Then node1 gets
~1.5 days of X-067 before the draws need it.

---

## 3 · What changed since the 11:35Z pass

- **[S43h] epoch-16 stop clause, arm 1: both seeds pass.** `lean_core_shown` s2 **0.6891**, s1
  **0.6938**, bar 0.5. All four checks pass, and the files are in `/data/scmd/data/s43h_v1/ptr/`.
  - `init_shown`'s two reads (~19:30–20:00Z) now run on ws-rtx4090, because node1's GPU is X-067's.
  - **A cross-host check** re-read s2's epoch-16 checkpoint on ws-rtx4090: **0.6891348088531187 on
    both hosts, identical to full precision**.
- **[S43h] arm 3 amended and signed** (`bf45da4`; label fix `2a87870`, its own tier `pilot_v5e_deep`
  → arm `none_deep`).
  - **Its 16 GB fit was measured today on node1's idle 4090** under torch 2.11, the 5080s' version:
    peak reserved **10.43 GB** at K = 128, step **1.23×** `none`'s there. Under `scmd` (torch 2.10)
    the probe crashed in Inductor; that log is kept.
  - **Layout A (your choice)**: placed at `9237d80`. Admission is on exactly third GPU1 and top GPU0
    (pinned by test); 4,994 passed / 0 failed. The deep view is staged on both boxes (manifest
    `d2e08f40`), separate `~/LeanDLLM-s43h-arm3` checkouts are clean, and `supervisor check`
    passes. Two one-shot launchers wait for each card's arm-1/2 **final checkpoint**.
- **Tree-train launched at ~15:02Z on your "Sign prereg, launch now".** The signature is recorded at
  `exp/tree-train` `9f4db53`.
  - **X-066 runs on ws-rtx4090** from its own `~/LeanDLLM-treerun` at `e10a0c1` (11.6 GB VRAM, host
    RSS 1.4 GB).
    - **A defect caught before it ran**: the shipped ws-rtx4090 queue put `run_until`'s STOP and RSS
      paths under `/data`, which doesn't exist there. The first write would have killed the wrapper and
      left the trainer running past its deadline.
    - Launched from a host-path copy outside the checkout. The code-tree session fixed the queue and
      hardened `run_until` (`970b7aa`).
  - **X-067's smoke OOMed on node1** at step 32 (19.9 GB allocated + 3.44 GB requested on a 24 GB
    card), and `on_fail = stop` cancelled the pilot. The diagnosis is in decision 1.
- **`l1seq160` is complete.** All 1,000 targets were scored at 12:13Z (key `l1seq160_1000`) and read
  by the post-mortem session (§4c of its post-mortem). Its recommendation to you: the sequential
  sampler becomes the default for v5e campaigns pre-registered from now on, and [S43h] stays as
  signed. That's yours when you read §4c.
- **v6b is done**: full-scale parity, all four stages byte-identical to P5. Its scratch on third
  (171 GB) waits for your word.
- **The arm-3 view's CPU work is done** (oracle 1,930/1,930, every [S43e] row passes). Its guard
  tripped once at a normal clock, and had a 33-min window where it could not freeze (disclosed).

---

## 4 · What is not claimed

- **No result is read by this role** beyond the stop clause's own readings above, which the stanza
  routes to you. `l1seq160_1000` is quoted only through the post-mortem.
- **Arm 3's per-run time (3.9–4.2 d) is the design's derivation** from the 4090 probe and [S43f]'s
  5080 rate, not a 5080 measurement.
- **Every other end time is derived** from sibling runs on the same cards.
- **The agenda:** the calendar connector does not load in this session; no events are created.
