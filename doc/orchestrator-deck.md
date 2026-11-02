# SCMD fleet — the week ahead · 2026-11-02 (00:45Z)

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

- **All 6 owned cards work, plus 6 rented Vast RTX 4090s** (maintainer's Go, 2026-11-01; $3.47/h, $54 credit at 00:37Z).
  The four gen-1 trainings are unchanged. A1 reaches epoch 90 around Thu 5 Nov, A0 around Sat 7, A4/A8 around Mon 9 [d].
- **The 1× read draws now run in parallel on rentals.** Ends, derived from measured rates:

  | draws | ends ~ |
  |---|---|
  | A0 ptr_slots_min | Mon 16:00Z |
  | A0 deps_removed→c1 | Tue 07:00Z |
  | A0 ptr_first→ptr_temperature | Tue 19:00Z |
  | A0 headline | Wed 15:00Z |
  | A1 c1 | Mon 07:00Z |
  | A1 headline | Wed 16:30Z, or ~Tue 13:00Z if node1 takes it (proposed) |
  | A4/A8 | rent themselves Mon ~18:00–19:35Z, end ~Wed–Thu |

- **The rentals are GPU-bound at their hosts' power caps (300–450 W), not CPU-bound.** Batch 32/128/160 all measured
  ~7,200 cand/h at 441 W, so batch stays 32. Per-card rates run 1,900–3,200/h, against node1's ~4,400.
- **ws-rtx4090** draws X-072 s2 (ends ~Mon 05:50Z), then s1 to ~Tue 21:50Z. s1 is back from the rental vx72, which drew
  2,760/h against ws-rtx4090's 4,025/h.
- **node1:** the X-096 R5 smoke runs, then the A1 2.10 completion re-draw (~54 min). After that it is free for the
  proposed A1 headline (torch 2.11), then X-096 if signed.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **Top up Vast credit** | keeps 6–9 rentals running | $54 lasts ~15 h at $3.47/h; ~$150–250 for the 1× + 3× reads | Billing. |
| 2 | **Sign X-096's spec §4** | node1 from ~Tue 13:00Z | ~47 card-h [owner] | Your hypothesis. |
| 3 | **Move the trainings to rented 5090s?** (measured 1.67× a 5080) | campaign ends ~Sat 7 instead of ~Wed 11 Nov [d] | ~$300 | Moves training arms mid-run. |
| 4 | **Push the specialist's local commits** (8188ebb…ab54e6e, 7d78979, 2533b78/773924f/9ebeab5, be02268) | — | — | Your yes. |
| 5 | The [S50]/[S50b] signature · third GPU0 cooling · node1 Memtest | — | — | Unchanged. |

**Recommendation:** 1 tonight; the credit runs out ~Mon 15:30Z otherwise.

---

## 3 · What changed since the 1 Nov 12:40Z deck

- **Rentals adopted.**
  - Provisioning brings a fresh Vast 4090 to ready in ~4–5 min, moving ~80 GB as zstd-parallel rsync.
  - An admission check and a gold control run before any draw. 2 of the first 3 hosts were bad: SSH permissions,
    and a wedged GPU.
  - The V6b specialist added rented-host support: `scmd.eval.admission`, `vast-4090.toml`, one card per job, and a
    `host_term` keyed by class and build.
- **The cross-host control is IDENTICAL.** A rented 4090 at torch 2.11 re-drew X-066 s2 (8 targets × 160) and matched
  ws-rtx4090 on all 1,280 records. The same-build host term is measured zero on that slice.
- **A1 is re-drawn on a 2.11 rental** (your Ok). node1's 2.10 A1 becomes the build-term measurement.
- **INCIDENT (mine).** The va1a puller rsynced the rental's partial A1 file over node1's live 2.10 A1 file at ~22:01Z.
  Same campaign path, two writers.
  - Recovery through the writer's open fd captured 935 of 961 targets: the follower stopped after its first read and I
    did not check that it was still growing.
  - A 32-target same-host re-draw completes it and also measures node1's self-determinism for the first time.
  - Rule now: one live writer per path.
- **Two placements tried and dropped.** Two draw processes per GPU: OOM (one cache fills the card). A bigger batch: no
  gain.
- **5090 training measured:** 702 ms/step against the 5080's 1,174 (1.67×). Rented 4090: 1,092 (1.08×).
- **X-071 read (V6 tree, report-only):** flat block-AR 0.189 vs flat diffusion 0.231 pass@32, −0.041 [−0.057, −0.026].
- **X-096** is CODE PARTIAL (R1–R4 pass on CPU). Its R5 smoke is on node1 now; parity is ok on the card.

---

## 4 · What is not claimed

- **No gen-1, X-072 or X-096 result is read here.** Every rental ETA is derived from 5–6 h of measured rates, and the
  rates swing with the targets drawn.
- **The A1 2.10 build-term measurement is incomplete** until its re-draw and the specialist's assembly check pass.
