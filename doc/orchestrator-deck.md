# SCMD fleet — the week ahead · 2026-10-20 (18:45Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session b4b5d23f. Earlier decks are in git history.

**Your instructions.** *"Schedule as needed."* · [S43h]'s evaluations are the priority · *"tree pilot is needed."* ·
**"leverage what we have"** (16:20Z, on four idle cards).

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — needs an OK. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **6 of 7 cards work** (only hyperlolipop is dark). third is back in use for resumable X-075 training.
- **[S43h] arm 3 s1 trained (16:34Z) and is drawing on node1; s2 lands ~19:25Z** and draws on ws-rtx4090. With both
  validation curves prefilled, the stanza is drawn ~Wed 09:15Z [d].
- **Tree arms:** X-068 trains on ws-rtx4090 now (smoke passed), X-067 s2 resumes on node1 ~Wed 07:00Z. X-075's ladder
  runs on three 5080s.
- **Gaps:** node1 from ~Thu 04:00Z and ws-rtx4090 from ~Fri 06:00Z — the K7/K8 reads would fill them; no launcher yet.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **Tree-train: the K7/K8 draw launcher** (X-066 ×2, X-067 s1 at e100 now; X-067 s2 Thu, X-068 s1 Fri) | node1 Thu+, ws-rtx4090 Fri+ | ~15 card-h per run | Draw parameters are not pinned in any launcher. |
| 2 | **Tree-train: a pre-existing failing test** — `test_compiled_decode_tree_equals_eager…[over0]`, `ptr.balance` grad 1.17×10⁻⁵ vs bar 10⁻⁵ (CPU), fails on clean `562923f` | — | — | The tree code's equivalence bar. |
| 3 | **Confirm the recompile-limit wrapper** (X-067 s2, X-068) | — | none | Tree-train's code. |
| 4 | **The min-loss read needs a scorer extension** | — | ~hours | What is compared. |
| 5 | **Hold NVIDIA packages** from unattended-upgrade | prevents a repeat | none | Host configuration. |
| 6 | **X-075 on 16 GB cards**: 6+5 OOMed once; 4+7 s2 runs at 13.9 GB on third GPU1 with no allocator setting | top GPU1, third GPU1 | none now | A micro-batch change would alter the design. |

**Recommendation:** 1, then 2 — the tree arms are the next result and both blockers are tree-train's.

---

## 3 · What changed since 12:35Z

- **18:45Z — X-075 6+5 s1 died at 17:32Z of CUDA out-of-memory** on top GPU1 (16 GB 5080), at epoch 2: 15.21 of 15.47
  GiB in use, 1.56 GiB of it reserved-but-unallocated (fragmentation); its 4090 pre-flight peaked at 14.04 GB.
  Relaunched 18:33Z from its epoch-1 checkpoint under `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` (renamed queue
  r2, `e00a166`; no arithmetic change) — now 13.7 GB. Card dark 1 h. If it OOMs again the remedy is a smaller
  micro-batch with accumulation, which is a design change (row 6 below).

- **Idle cards, and why (you asked at 16:16Z).** node1 15:00–16:35Z: my margin before arm 3 s1's epoch 100 was too
  wide. ws-rtx4090 14:17–16:30Z: the prefill finished early and nothing queued fit. third: out of service. All but
  hyperlolipop now work.
- **X-068 moved to ws-rtx4090** (`f9479c0`: host admits `pilot40m-tree-ar`; queues `…x068-now`, `…x068-s1-cont`);
  node1's tail is now X-067 s2 only (`…node1-x067-s2-rest`). GPU smoke **ok** 16:38Z; seed 1 training.
- **third back in use** for resumable X-075: 4+7 s2 on GPU1 (16:31Z); 3+4 s1 on GPU0 relaunched clean at 16:52Z
  (`3b23b4e`, r2) after its run directory turned out to carry **1,002 NUL bytes** from the 16 Oct abrupt stop, with the
  new header appended onto them — quarantined on third, not deleted.
- **X-075 6+5 s1** started on top GPU1 by its chain at 16:32Z.
- **X-067 s2** cut cleanly at 15:00Z (exit 75), checkpoint step 128,673. Both arm-3 validation curves merged (bit-identical).
- **Arm 3 s1 drawing** on node1 since 16:35Z.

---

## 4 · What is not claimed

- **third's stability**: 3 d 6 h without a stop is not a diagnosis; a stop costs ≤ 1 epoch and needs a NUL check
  before any resume.
- **Every time after now is derived.**
