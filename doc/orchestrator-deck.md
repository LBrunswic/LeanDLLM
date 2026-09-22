# Orchestrator deck — 2026-09-22 09:05Z (07:35Z pass, amended after the maintainer's decision)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Same holder (`6c9b3efe`, node1), re-registered at the start of this pass — its heartbeat had gone
stale overnight (647 min) with no other claimant. **Fleet changes since the 20:40Z deck:**
`ws-rtx5080-bottom` is **retired** (maintainer, 2026-09-21: *"jiaming takes over on it"*) and
**`ws-rtx5080-third` is provisioned** in its place — `66b3966`, `68e2f6f`, `edbd0f6`, `957a263`.

**If you read one thing: on the maintainer's go (09:00Z, "Both") the free cards are filled.** `sched-ep50`'s paired scoring runs on top:0 — after a design-sha trap was caught at launch — and the noise-curriculum screen (X-049…X-051) is placed one seed per card: seed 0 running on third:0, seeds 1 and 2 queued behind the passes on top:0 and ws-rtx4090. **6 of 7 cards working now; 7 of 7 from ~11:20Z.** hyperlolipop is the one dark card.

---

## 1 — Now

**6 of 7 cards working** (maintainer also confirmed at 08:40Z that ws-rtx5080-top "can be used again";
nothing in the repo had recorded it as restricted, and top:1 had carried our pass throughout).

| card | job | campaign | position ~09:00Z | ETA (basis on slide 4) | then |
|---|---|---|---|---|---|
| node1:0 | `sched-wsd` (train) | X-029 | step ~120k / 263,800 | ~03:35Z 23 Sep | `sched-drop01` |
| ws-rtx4090:0 | `heldout_loss s37-v3-pilot-s1` | X-054 `v3` | ckpt 40+/50 | ~11:20Z today | **`tcurr_screen_s2`** (one-shot launcher waiting) |
| ws-rtx5080-top:0 | `heldout_loss sched-ep50 --epoch 99` | **X-032's primary key** | started 08:58Z, 25 ckpts | ~14:25Z today | **`tcurr_screen_s1`** (one-shot launcher waiting) |
| ws-rtx5080-top:1 | `heldout_loss s37-v3-tuned-c` | X-054 `v3` | ckpt 24/50 | ~22:05Z today | nothing |
| ws-rtx5080-third:0 | **`sweep tcurr_screen`** (seed 0) | **X-049…X-051** | arm 1 of 10, started 07:41Z | ~23:15Z 23 Sep | nothing |
| ws-rtx5080-third:1 | `heldout_loss s37-v3-pilot` | X-054 `v3` | ckpt 15+/50 | ~02:20Z 23 Sep | nothing |
| hyperlolipop:0 | — **IDLE** | — | — | — | X-027's fork still open; cannot join a pilot family |

## 2 — Since the 20:40Z pass

**Completed.**
- **`s37-k16-pilot-s1` — 02:45Z, on third:0**, 50/50, artifact `~/scmd/data/heldout_loss/s37-k16-pilot-s1.json`
  on ws-rtx5080-third. Its first 37 checkpoints were scored on bottom and the last 13 on third under
  one design (`6400b145b6c84fa5`); every moved `.pt` matched its `.done` sha256. **With it the `v2`
  half of the held-out family is complete across all eight arms.** 40 minutes past its ETA: third ran
  **1,015 s/ckpt** against the 756 s bottom and top ran — both third cards were busy, and the next
  ETA on that box uses its own rate.
- **`s37-v2-control-s1` — ~21:25Z, on top:0**, artifact on ws-rtx5080-top. Its chain had nothing after
  it, so top:0 has been dark since.

**Moved / launched (21–22:05Z, on the maintainer's "Launch jobs on 5080-third").** `s37-k16-pilot-s1`
off the retired box, and `s37-v3-pilot` off ws-rtx4090's chain (its wrapper stopped, the running pass
untouched). First launch refused in seconds on unstaged corpus inputs — fixed in `68e2f6f`, 280 files
re-verified. Nothing ran on bad data.

**Launched after the maintainer's decision (08:40–09:00Z).**
- **`sched-ep50` scoring → top:0.** 25 checkpoint triples (22 GB) rsync'd from node1 in 1,372 s, 25/25
  `.pt` verified against `.done`. **The first launch printed design `b1d257e4d3c08996` at epoch 49** —
  `heldout_loss.py` defaults `--epoch` to the run's LAST epoch and `epoch` is in the `design_sha`, so a
  50-epoch arm scored by default is not paired with its 100-epoch control. Stopped before it scored a
  row; relaunched with `--epoch 99`, which prints the pre-registered `6400b145b6c84fa5`. X-032's row
  now records the trap. The round's other arms are 100-epoch and do not face it.
- **Noise-curriculum screen, one seed per card as its pre-registration requires**, from the unmerged
  commit `800988a` checked out detached at `~/LeanDLLM-tcurr` on each host (never inside a checkout
  with a running job): seed 0 **running** on third:0 (dry-run matched the fixture: 10 arms, 21,104
  steps; `SCMD_CONFIG_DIR` supplies third's host TOML, which `800988a` predates); seeds 1 and 2 behind
  one-shot launchers that start the sweep when the pass ahead of them exits. The `bool(bad.any())`
  dynamo graph-break warning in its log is benign — the P17 seed-2a sweep printed it 5 times and completed.

**Died.** Nothing. No reboot on any host (uptimes 26–42 days; third 31).

**Repaired in the register.** `main` merged the negation programme (`60dd41d`), **which resolves the
two-register collision** flagged every pass until now: `NEG-0/1/2` are X-033/X-034/X-035 in the one
register. Merging it here surfaced an **id collision**: this branch had drafted the held-out family as
X-048, `main` had meanwhile given X-048 to a different row, and X-049…X-053 are taken on an unmerged
branch — so the family enters the shared register as **X-054**, with a note. Every earlier deck and
calendar entry that says "X-048" for the held-out family means X-054.

---

## 3 — Campaigns

**Schedule round — node1.** `sched-wsd` at 7,637 steps/h, exactly its sibling's rate. `sched-ep50`'s
scoring is **still scheduled nowhere** (slide 5, item 2).

**X-054 — held-out family.** `v2` design: **8 of 8 done.** `v3` design (`310bafee303fa203`): three
passes running — `s37-v3-pilot-s1` 40/50, `s37-v3-tuned-c` 23/50, `s37-v3-pilot` 15/50 — nothing
queued behind them. The family ends ~02:20Z 23 Sep.

**Negation programme — X-033…X-035, now on `main`.** X-033 (the `[perturb]` instrument) **CODE NONE**;
X-034 (the 200-epoch arms) blocked on it; X-035 **CODE READY but deferred by you on 2026-09-19** and
node1-only by design (the source checkpoint's card is part of the pairing). None is placeable.

**Noise curriculum — X-049…X-053, on `worktree-bridge-cse_0137nd…`, unmerged.** Pre-registered before
any run (`97a8df9`, `tests/fixtures/tcurr_prereg.json`); every screen arm CODE READY. The screen is
**three batches — `tcurr_screen`, `_s1`, `_s2` — one seed per card, 10 arms × 21,104 steps each.** No
`tcurr` run exists on any card. The same branch filed **GAP-M5-014: a real `MdlmObjective` run does
not resume bitwise** — which matters for any multi-hour batch on a borrowed box.

**Unchanged:** X-012 / X-048 (`wsd_cooldown_beta2`'s voided trigger), X-027, X-022.

---

## 4 — ETAs, and what each is computed from

| job | ETA | basis |
|---|---|---|
| `sched-wsd` | **~03:35Z 23 Sep** | **measured, this run**: 110,056 steps in 14.41 h = 7,637 steps/h — the same as its completed sibling `sched-ep50` (7,634). The queue's 1.64 d would say ~08:25Z; the run itself now says 03:35Z |
| then `sched-drop01` → `sched-lr1e4` | ≈ 14:15Z 24 Sep → ≈ 00:50Z 26 Sep | sibling basis, chained |
| `s37-v3-pilot-s1` | **~11:20Z today** | **measured**: 1,423 s/ckpt; 10 remain |
| `s37-v3-tuned-c` | **~22:05Z today** | **measured**: 1,957 s/ckpt; 27 remain |
| `s37-v3-pilot` | **~02:20Z 23 Sep** | **measured on this card**: 1,946 s/ckpt; 35 remain |

---

## 5 — Decisions waiting on the maintainer

1. ~~Launch the noise-curriculum screen~~ and 2. ~~`sched-ep50`'s scoring~~ — **decided 09:00Z ("Both") and done**; see slide 2.
3. **X-027's fork** — hyperlolipop still has nothing designed to run.
4. **X-048 (`wsd_cooldown_beta2`)** — its trigger reads a voided instrument; unchanged.
5. **X-035** — deferred by you on 2026-09-19; it will not be drained without you re-confirming.

**Resolved since the last deck:** the two-register collision (by `main`'s merge of the negation
programme), ws-rtx5080-bottom's fate (retired), and the `@reboot` question (moot with the box gone).

---

## 6 — What is NOT claimed

- **The noise-curriculum screen runs from an UNMERGED branch.** If that branch's session also launches it, the run ids collide (`sweep-tcurr_screen*-…`) — the deck for this pass is the record that these three are this role's. Its rows (X-049…X-053) are not yet in the shared register; they arrive when that branch merges. **GAP-M5-014** (no bitwise resume) applies to every arm.
- **Seeds 1 and 2 are not running yet**; their launchers are one-shot and not reboot-persistent.
- **No result is read.** Completed and unread: `sched-ep50`, `s37-k8-pilot`, `s37-tuned-pilot-s1`,
  `s37-k16-pilot`, `s37-v2-control-s1`, `s37-k16-pilot-s1`.
- **X-054's row is this role's**, not a pre-registration; it records what ran, not what it means.
- **The noise-curriculum per-card cost (~40 h) is derived, not measured**: 10 arms × 21,104 steps at
  the 5080 pilot rate implied by `sched-ep50`'s 7,634 steps/h on node1 scaled by the 5080's ~1.4×.
- **No threshold moved, no `[m]` figure was edited, no report was emitted.**
