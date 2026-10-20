# SCMD fleet — the week ahead · 2026-10-20 (12:35Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session b4b5d23f (role re-registered 09:40Z). Earlier decks are in
git history.

**Your instructions.** *"Schedule as needed."* · [S43h]'s evaluations are the priority · *"tree pilot is needed."*

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — needs an OK. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **Arm 3 reaches epoch 100 today: ~16:30Z (s1) / ~19:25Z (s2)** [d, archive rates; epochs 92/89 this morning].
- **[S43h] drawn ~Wed 09:15Z, about 5 h earlier than yesterday's plan**: ws-rtx4090 is pre-computing arm 3's
  validation curve now (placement under the standing 4090-evaluation decision), so node1's post-draw passes shrink
  from ~5.8 h to ~0.5 h.
- **X-067 seed 2 is healthy** past its old death step (epoch 41, 683 ms/step); cut 15:00Z, finished Wed–Thu.
- **ws-rtx4090 idled 02:05–09:43Z** (X-066 done, no K7 launcher) and idles again 14:30–19:25Z. Dark: third, hyperlolipop.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **Tree-train: the K7 draw launcher** (X-066 both seeds and X-067 s1 are at epoch 100; the read is paired pass@32 on the 881-target complement, ~15 card-h per run, one card per pair — the draw parameters are not pinned in any launcher) | ws-rtx4090 14:30–19:25Z today and from Wed 09:15Z; node1 later | ~15 h per run | Tree-train's protocol; I will not improvise draw parameters. |
| 2 | **Confirm the recompile-limit wrapper** for X-067 s2 / X-068 | — | none | Tree-train's code. |
| 3 | **The min-loss read needs a scorer extension** | — | ~hours | What is compared. |
| 4 | **Hold NVIDIA packages** from unattended-upgrade | prevents a repeat | none | Host configuration. |
| 5 | **third: retire or repair** | third | — | Hardware. |

**Recommendation:** 1 — the first tree result is ready to read and the 4090 is free for it.

---

## 3 · What changed since 12:30Z yesterday

- **12:35Z — seed 1's prefill is complete and MERGED**: epochs 1–92 measured on ws-rtx4090 match node1 **bit for
  bit** at all 10 epochs node1 had scored (1, 5, 10, 15, 20, 25, 29, 30, 35, 40; equal denominators, same design), so
  the pre-fixed rule passed and the file sits at `val/loss/none_deep.seed1.json` (logged in `orch-s43h-valloss.log`,
  copy in `orch-scratch/s43h-hl/`). Seed 2 is at epoch 18 of 89, ETA ~14:15Z [measured 83 s/checkpoint, copy-bound].
  (The earlier text said 11 overlap epochs; it is 10.)

- **X-067 s2 fixed**: passed step 7,568 (where it died) under the limit-64 wrapper at ~12:50Z Mon; epoch 41 now.
- **X-066 finished** both seeds (s2 at 02:05Z) — register row updated to trained.
- **Launched on ws-rtx4090 (09:43Z): arm 3's validation-curve prefill** — `v5e_heldout_loss.py` unchanged, design
  `6c720421001cf849`, checkpoints streamed (copy 6, measure, delete; 215 GB free). The pilot at epoch 1 is
  **bit-identical** to node1's value (0.5571561409703147). Merge rule fixed before the run: the 4090's points join
  node1's `val/loss/none_deep.seed<s>.json` only if node1's 10 already-scored epochs match within 2×10⁻⁴; otherwise
  they stay scratch and node1 computes the curve as before. Hard stop 19:00Z.
- **No reboot** anywhere.

---

## 4 · What is not claimed

- **Seed 2's prefill is unmerged** until its check passes (~14:15Z).
- **The training-loss batching mechanism** is a lead, not measured.
- **Every time after now is derived.**
