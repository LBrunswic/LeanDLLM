# SCMD fleet — the week ahead · 2026-09-22

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** (what each GPU does for the next seven days) ·
**decisions that fill the gaps** · **what changed** · **what is not claimed**. What each experiment
*is* and what it found is in the companion document, **`experiments-overview.html`** — one slide per
experiment.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself (queued, no decision needed). **Outlined** = proposed — designed work the orchestrator would
place there, which needs your OK. **Grey** = unfilled, and the reason is on hover. Hover any block
for its dates and the basis of its times; the table under the chart lists every block.

**What the chart says.**

- **Through Wednesday the fleet is full.** 6 of 7 cards are working; the 4090 picked up noise-curriculum
  seed 2 at 11:23Z today, by its launcher, the moment its held-out pass completed.
- **From Wednesday 23 the fleet empties.** third GPU1 frees ~02:25Z Wed, top GPU1 ~06:10Z Wed (if the
  X-053 gate runs there, otherwise ~21:45Z tonight), third GPU0 ~23:15Z Wed, top GPU0 ~06:25Z Thu.
  **By Thursday morning four 5080s have nothing designed and unblocked to run** — section 2 is what
  would fill them.
- **node1 is booked to Friday night** by the schedule round (sequential by design) and could take
  the noise curriculum's 100-epoch pair from Saturday.
- **hyperlolipop is dark all week.**

---

## 2 · Decisions that fill the gaps

Ordered by how much card-time each one fills. Each is designed work; what it needs is a placement
decision, because its design named a different card or needs a result first.

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **Score each schedule-round arm on the 4090 as it finishes** (X-029 Wed, X-031 Thu, X-030 Sat) | 4090, ~8 h each | a 47 GB copy + 7.7 h per arm | same basis as your 22 Sep OK for `sched-ep50`; the queue names node1 |
| 2 | **Run the X-053 gate on top GPU1 tonight** | top:1, ≤ 8 h | 2 checkpoints copied from node1 | its queue names node1, busy to Fri; held-out loss is card-independent |
| 3 | **Place X-052's 100-epoch pair** once the screen reads (~Thu 06:25Z) — node1 from Sat, or two 5080s from Thu | node1 Sat–Mon, or 2 × 5080 | ~2 × 1.6 d | which pair runs is the pre-registered rule's; where it runs is yours |
| 4 | **If the X-053 gate passes: its three 100-epoch arms** on the three free 5080s from Thu | third:0, third:1, top:0 | ~2 d each | the gate decides whether they run; the card choice is yours |
| 5 | **The schedule round's secondary key** (verified pass@32 on the complement) | hyperlolipop (verification) + a GPU (draws) | no queue exists | the round calls it required; nobody has designed its draw |
| 6 | X-027's fork, X-048's voided trigger, X-035's deferral | hyperlolipop / none | — | unchanged from earlier decks |

**Recommendation:** 1 and 2 now (cheap, designed, the same kind of move you already approved), and
decide 3 and 4 together on Thursday morning when the screen and the gate have both read.

---

## 3 · What changed since the last deck

**11:35Z pass** (the 09:30Z plan held; every ETA moved by under 25 minutes):

- **Completed:** `s37-v3-pilot-s1`'s held-out scoring on the 4090, 50/50 at 11:22Z (X-054). The box
  has been up 26 days, so this is a completion, not a stop.
- **Started by itself:** the noise-curriculum screen's seed 2 on the 4090 at 11:23Z. Its one-shot
  launcher fired as designed. This block has gone from *tinted* to *solid*.
- **No decision recorded yet** on section 2's items 1 and 2. They stay outlined.
- **The orchestrator role was re-registered with `--force`** after a context clear. The worktree is
  the same and the session id is new; the log records the handover.

**09:30Z pass:**

- **ws-rtx5080-bottom is retired** (your decision, 21 Sep: "jiaming takes over on it"); **ws-rtx5080-third
  is provisioned** in its place (setup green on both cards, `edbd0f6`).
- **Completed:** the v2 half of the held-out family, all 8 arms (`s37-k16-pilot-s1` finished 02:45Z on
  third after being moved off bottom).
- **Launched on your "Both" (09:00Z):** `sched-ep50`'s scoring on top GPU0 — its first launch drew the
  wrong evaluation slate (`--epoch` defaults to the run's last epoch, and epoch is in the design);
  caught from the printed design line and relaunched with `--epoch 99`, now paired with its control.
  The noise-curriculum screen: seed 0 running on third GPU0, seeds 1 and 2 queued behind the passes
  on top GPU0 and the 4090.
- **The two-register collision is resolved** (`main` merged the negation campaign); the held-out family
  is **X-054** in the shared register.

---

## 4 · What is not claimed

- **No result is read here.** Six completed artifacts wait for their campaigns: `sched-ep50` (being
  scored), `s37-k8-pilot`, `s37-tuned-pilot-s1`, `s37-k16-pilot`, `s37-v2-control-s1`, `s37-k16-pilot-s1`.
- **Every "proposed" block is a proposal.** Nothing outlined in the chart runs until you say so.
- **Times more than a day out are derived.** Each block's basis says whether it is measured on the
  card, taken from a sibling job, or the design's own estimate.
- **The noise-curriculum screen runs from an unmerged branch** (`800988a`). Its own node1 queue for
  seed 0 must not also be drained, or seed 0 runs twice. GAP-M5-014 (no bitwise resume) applies.
