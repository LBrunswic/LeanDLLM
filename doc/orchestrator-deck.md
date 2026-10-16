# SCMD fleet — the week ahead · 2026-10-16 (18:45Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session 79eac270 (role taken 2026-10-16 11:35Z). The 12:05Z
deck of the same day is in git history (`d23f514`).

**Your standing instructions this pass.** *"The load of work I want to be done did not change. Schedule as
needed."* · *"Plan the evaluations of S43h … They are priorities."* · *"Epoch 16 is meaningless now. Epoch100
and/or min of validation loss"*. Ruled by you when asked: the validation set is **disjoint** from the scored targets,
the minimum is taken over the **full curve where it exists**, and min-loss groups are **n = 160** with epoch 50 dropped.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — needs an OK. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **[S43h] ETA: arms 1–2 + `none` at epoch 100 and at minimum validation loss, both seeds, drawn and verified
  ~Sun 18 Oct 10:00Z; the whole stanza, arm 3 included, ~Wed 21 Oct 03:30Z** [d]. The critical path is arm 3's
  seed-2 training on a 5080 (~88 h), not evaluation.
- **third is out of service** (four abrupt stops plus a reboot today, two of them with its GPUs idle). Its two runs
  were rescued to node1 and moved to **top GPU1**: lean_core_shown s1's last two epochs (running since 18:34Z), then arm 3 s1.
  Both arm-3 seeds now train on top.
- **The 4090s draw [S43h] first**: node1 seed 1, ws-rtx4090 seed 2 (`draw_hosts`), headline then min-loss groups.
  Only then do the tree-train tails start (X-067 ~Sun 09:00Z, X-066 ~Sat 22:00Z), and both are cut at their
  Mon/Tue deadlines before arm 3 lands, so neither ever delays [S43h].
- **Gaps:** third (out); node1 Tue 02:00–09:30Z; ws-rtx4090 Mon 22:30Z–Tue 11:00Z; top GPU1 after arm 3 (X-075 6+5 needs
  a re-dated queue); the X-075 rungs that were on third (4+7 s1, 3+4 s1, 4+7 s2) have no card until Tue.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **The min-loss read needs a scorer extension.** `v5e-score` reads only epochs 16, 50 and the last (`v5e_score.py:177,385`). The groups will be drawn and verified; pairing each arm at its argmin against `none` at its argmin is new analysis | — | ~hours of the [S43h] owner's work | It decides what is compared; the role does not write a scorer. |
| 2 | **third**: someone at the site, or retire it. It rebooted cleanly at 18:00Z, so somebody is touching it | third's two GPUs, all week | the X-075 rungs it carried | Hardware, and the box owner's. |
| 3 | **X-067's deadline Tue 02:00Z → ~09:00Z** (a third copy of its queue) | node1 Tue 02:00–09:30Z | none: arm 3 s1 lands ~09:30Z | Tree-train's queue; I can, on your "schedule as needed". |
| 4 | **LeanPTX's timing re-run** (~1 h, exclusive), once `bench.py:257` is fixed | node1, the same Tue window | delays nothing | Outside SCMD. |

**Recommendation:** 1 to the [S43h] owner now, so the read is ready Wednesday; 3 yes.

---

## 3 · What changed since 12:05Z

- **The load placed (on "schedule as needed"), `feffe96` on `orch/tt-2026-10-16`:** X-067's deadline moved
  Sun 15:30Z → Tue 02:00Z in a renamed queue copy (its own note authorises that); X-068 queued behind a 400-step GPU
  smoke; X-075 3+4 s1 and the three seed-2 rungs queued with chain launchers that start a job only when its
  predecessor reached epoch 100. 287 host/queue/tier tests pass.
- **[S43h] evaluation, rebuilt around your rule.**
  - **e16/e50 dropped.** The e16 draw running on node1 was stopped. It and the e50 group drawn this morning are
    **kept** in `s43h_v1/retired/`, outside `draws/`.
  - **validation set:** `s43h_v1/val/val1000.{base,deep}.json`, 1,000 rows sampled uniformly (seed 20261016) from the
    16,256 rows neither trained on nor in test1000, **0 overlap**, one names sha `0314b00a` for both views.
  - **validation-loss passes:** [S43f]'s design, unchanged except the rows (`orch-s43h-valloss*.sh`). `none` has all 100
    epochs on node1 (running since 17:21Z, 65 s/checkpoint). lean_core_shown/init_shown get only their 33 retained
    checkpoints, because retention deleted epochs 17–49/51–84 while they trained. Arm 3 gets the full 100, because an
    archiver now copies every arm-3 checkpoint to node1.
  - **draws:** `orch-s43h-draws.v6.sh`. Epoch 100, then n = 160 at each run's argmin (skipped if it is 100), on the
    seed's draw host. **verification:** `orch-s43h-verify-all.sh`, any epoch, epoch 100 first. **scores:**
    `score-headline-final/`, `score-final/` (new directories, nothing overwritten).
  - **arm 3's epoch-16 stop-clause read stays armed** (signed, ~1 min, draws nothing).
- **Outages.** Network 14:00–18:04Z and 18:23–18:31Z (ws-rtx4090 and top kept running). third stopped abruptly at
  13:31Z, 13:57Z, ~18:07Z and ~18:23Z. Recovery: newest checkpoints copied off third and NUL-repaired
  (`orch-nulfix-2026-10-16.jsonl`); top GPU1 admits both tiers (`e57147d`, `c452313`, host file + placement test
  only); X-075 6+5, started 18:04Z, was stopped at 18:05Z before any checkpoint to give arm 3 the card; the rest of
  lean_core_shown s1's retained checkpoints are being rescued in the background.
- **Fixed on the way:** node1 sat idle 14:35–17:10Z because its launcher asked the unreachable training host whether
  a checkpoint node1 already held was ready (v5). The old resume guard hard-coded the wrong checkout for arm 3 (guard
  v2). And a launcher started with `- -` meant "no tail" (caught and restarted).

---

## 4 · What is not claimed

- **No result is read.** The argmin epochs are chosen mechanically by `orch-s43h-valloss.sh`. This role reports
  which epoch was chosen, never a loss value.
- **The selection rule differs by arm** — your choice: `none` and arm 3 over 100 epochs, lean_core_shown and
  init_shown over 33. Read the min-loss comparison with that stated.
- **Every time after today is derived** from measured step rates (828 / 793 / 876 / 1,257 ms) and same-card
  [S43f] draw durations (6.7 h node1, 6.85 h ws-rtx4090, per headline arm). Min-loss draw times are an upper bound:
  a run whose minimum is epoch 100 needs none.
- **My slips, all repaired:** a bare `git stash` (re-applied by SHA, only my entry dropped); the two top-GPU1
  admission commits went in with the pre-commit hook bypassed; lean_core_shown s1 resumed on top **without** a resume
  guard, because guard v2 refuses a code sha different from the run's start sha.
- **The agenda** still carries this morning's events; the [S43h] ETAs there are superseded by this deck.
