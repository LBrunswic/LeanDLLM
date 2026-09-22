# Orchestrator deck — 2026-09-22 07:35Z

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Same holder (`6c9b3efe`, node1), re-registered at the start of this pass — its heartbeat had gone
stale overnight (647 min) with no other claimant. **Fleet changes since the 20:40Z deck:**
`ws-rtx5080-bottom` is **retired** (maintainer, 2026-09-21: *"jiaming takes over on it"*) and
**`ws-rtx5080-third` is provisioned** in its place — `66b3966`, `68e2f6f`, `edbd0f6`, `957a263`.

**If you read one thing: 3 cards are dark, and the one campaign with CODE READY arms that fit them —
the noise-curriculum screen, X-049…X-051 — lives on an unmerged branch.** It needs one word from you
(slide 5, item 1).

---

## 1 — Now

**4 of 7 cards working.** (Seven now: bottom's two left the fleet, third's two joined.)

| card | job | campaign | position at ~07:28Z | ETA (basis on slide 4) |
|---|---|---|---|---|
| node1:0 | `sched-wsd` (train) | schedule round arm 1 = **X-029** | step 110,056 / 263,800 | **~03:35Z 23 Sep** |
| ws-rtx4090:0 | `heldout_loss s37-v3-pilot-s1` | **X-054**, `v3` | ckpt 40/50 | **~11:20Z today** — then **idle**, nothing queued behind it |
| ws-rtx5080-top:0 | — **IDLE** since `s37-v2-control-s1` completed (~21:25Z) | — | — | nothing designed and unblocked placed; slide 5 |
| ws-rtx5080-top:1 | `heldout_loss s37-v3-tuned-c` | **X-054**, `v3` | ckpt 23/50 | **~22:05Z today** |
| ws-rtx5080-third:0 | — **IDLE** since `s37-k16-pilot-s1` completed 02:45Z | — | — | same |
| ws-rtx5080-third:1 | `heldout_loss s37-v3-pilot` | **X-054**, `v3` | ckpt 15/50 | **~02:20Z 23 Sep** |
| hyperlolipop:0 | — **IDLE** | — | — | X-027's `l7s1` still blocked on its fork; cannot join a pilot family |

---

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

1. **Launch the noise-curriculum screen (X-049…X-051) on the free cards?** It is the only CODE READY,
   pre-registered, unblocked work that fits them, and its own rule — one seed per card, a whole batch on
   one card — maps onto them exactly: `tcurr_screen` → **third:0**, `_s1` → **top:0**, `_s2` →
   **ws-rtx4090 at ~11:20Z**. Not done unilaterally, for three reasons: its design exists **only on an
   unmerged branch**, whose session may be about to launch it itself (a double launch is the one thing
   this role exists to prevent); the same branch just filed **GAP-M5-014** (no bitwise resume); and it
   is ~40 GPU-hours per card of someone else's campaign. One word and it goes on.
2. **`sched-ep50`'s scoring** — still nowhere. Its queue names node1 (busy to ~23 Sep); held-out loss is
   card-independent, so third:0 or top:0 could take it today if you allow it.
3. **X-027's fork** — hyperlolipop still has nothing designed to run.
4. **X-048 (`wsd_cooldown_beta2`)** — its trigger reads a voided instrument; unchanged.
5. **X-035** — deferred by you on 2026-09-19; it will not be drained without you re-confirming.

**Resolved since the last deck:** the two-register collision (by `main`'s merge of the negation
programme), ws-rtx5080-bottom's fate (retired), and the `@reboot` question (moot with the box gone).

---

## 6 — What is NOT claimed

- **No result is read.** Completed and unread: `sched-ep50`, `s37-k8-pilot`, `s37-tuned-pilot-s1`,
  `s37-k16-pilot`, `s37-v2-control-s1`, `s37-k16-pilot-s1`.
- **X-054's row is this role's**, not a pre-registration; it records what ran, not what it means.
- **The noise-curriculum per-card cost (~40 h) is derived, not measured**: 10 arms × 21,104 steps at
  the 5080 pilot rate implied by `sched-ep50`'s 7,634 steps/h on node1 scaled by the 5080's ~1.4×.
- **No threshold moved, no `[m]` figure was edited, no report was emitted.**
