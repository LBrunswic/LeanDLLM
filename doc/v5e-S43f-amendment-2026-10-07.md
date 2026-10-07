# [S43f] amendment for re-signature — 2026-10-07

`[S43f]` was signed on 2026-10-04, before any arm launched. Its own text says *"a change to the model
or the objective … re-opens this block"*. Both have changed since then, by maintainer rulings. This
document lists every change since that signature, with its evidence, so the block can be re-signed
before launch. **No arm has launched, and no draw has been made on any pilot checkpoint.** The
decision rule, the arms, the seeds, the stop clause's value and the validity bounds are **unchanged**.

## A. What changed (each one already ruled or pre-registered)

| # | item | signed 2026-10-04 | now | authority / evidence |
|---|---|---|---|---|
| A1 | **geometry** | pilot-40M width and depth (PILOT) | `pilot_v5e`: 2 encoder + 9 decoder layers, Lt 1,024 / Ly 512 / slot 256 packed (`slot_pack`, `pool_own`), K 128, H 1,024, V_tok 2,560 (+ n_core 0 / 164 / 100), **47,488,513 params** (none arm) | ruling 2026-10-05, review §8; implementation `fd87879` (review §9) |
| A2 | **objective** | MDLM NELBO, `<pad>` tail weight 1 | `eos_terminator = true`, `pad_weight = 0.1` (`configs/pilot40m-v5e.toml`, all three arms) | ruling 2026-10-07 on review §10 ("We can train longer"); evidence review §11: on the micro tier, two seeds, ratio 0.505 / 0.499 at ~4k steps and 0.637 / 0.620 at 10,080, still rising; commit `5d57e4f` |
| A3 | **days per run** | probe pending; fallback if > 2.4 d on a 5080 | **~2.0 d / 100 epochs on an RTX 5080, ~1.5 d on the 4090 [d]** (696 ms/step at the view's K mix; compiled split 20.9 / 35.4 / 77.9 / 154.7 ms per micro at K 16 / 32 / 64 / 128) | review §10. **Under 2.4, so `epochs = 100` stands** and the fallback does not fire |
| A4 | **population** | `test1000_population_sha = ""` | `6d09b412fe4ad3ac2a2317cc31de2eb6dc1abf0f33c8d30e84d4c7b10b5c4fc5`, drawn FINAL on view 545a1e67 (print 802 / term 198) | the block's own instruction ("filled by the draw, committed before launch"); `0144502` |
| A5 | **the view** | "the Phase B view" | 545a1e67… (`v5e-ml-b5-cst2k-encode3`), 161,461 train rows; `[S43e]` GREEN (evidence `cb04ee744c93530c`) | `78b520f` |

## B. Proposed pins (new keys, nothing loosened) — please confirm or change

| key | proposed | why |
|---|---|---|
| `sampler` | `ConfidenceSampler`, `sampler_steps = 32`, `sampler_temperature = 0.7` | the `v5e-draw` defaults, used in both dry runs; pinned nowhere today, so a later edit could move the headline silently |
| `draw_hosts` | ~~node1 only~~ → **AMENDED 2026-10-07 before any draw** ("Amend: allow other cards"): node1, ws-rtx4090, ws-rtx5080-top, **one card per (checkpoint epoch, seed) group** | the decision rule pairs each arm with `none` at the same seed, so a seed's three arms on one card keeps every paired comparison card-internal (GAP-M7-008); measured draw cost 140 ms/candidate on a 4090 (~67 h on one card, ~34 h spread over two) |
| `draws` CLI | headline draws pass `--n 160` explicitly; the default stays 64 (= `draws_per_target_interim`) | the 64 default is right for epochs 16 and 50 |

## C. Measured and recorded, no change to the block

- **R9 (RV-03).** The real index-token shares are 0.176 / 0.142 / 0.171 against the assumed 0.25.
  Re-solving R9 at those shares puts every arm on the same targets (review §12), so the
  calibration constant stays.
- **Negative control.** A gold proof with no pointer is now excluded rather than scored as its own
  near miss (`6f5dc84`; this was dry run 2's single accepted corruption).
- **Stop clause.** `pointer_emission_ratio_epoch16_min = 0.5` at the pilot's epoch 16, which is about
  40k steps at batch 64. The micro tier passes 0.5 at about 4k steps under the eos objective.
  RV-07's own 2x2 rule, read at 672 / 2,520 steps, failed for every arm; that failure stays recorded
  and nothing reads it as a pass.

## D. Placement (queue files committed, NOT started: `plan/queue/2026-10-07-*-s43f-*.toml`)

| card | run |
|---|---|
| ws-rtx5080-top GPU0 / GPU1 | none seed 1 / lean_core seed 1 |
| ws-rtx5080-third GPU0 / GPU1 | top100 seed 1 / none seed 2 |
| ws-rtx4090 | lean_core seed 2 |
| node1 (RTX 4090) | top100 seed 2; then draws (per group) and every Lean verification |

## E. Open before launch (the maintainer's)

1. **`locals_dense`** (scmd-bench `lead/compaction` 3b8a077). Adopting it changes `database_id`,
   which means re-emitting the view and cst2k encode, re-running `[S43e]`, and redoing A4 and A5.
   **It must be decided before this signature**, because a yes voids A4 and A5.
2. **The dynamic-vocabulary redesign** (constitution/lean df38a08). It would re-open the model.
   Proposed: after the pilot.

## F. To sign

When you reply "signed" (with any changes to B), one commit lands three things: the block's comment
header (A1–A5 and B as an AMENDED 2026-10-07 paragraph), B's keys in `[S43f.thresholds]`, and the
launch commit's host-file tiers (with the guard test flipped). The supervisors start after that.

## G. Signed — 2026-10-07

The maintainer: "Signed, pins as proposed" (plan/DECISIONS.md BD-033, via the board pass), confirmed
in this session ("Yes, launch"). One pin was then changed before any draw: `draw_host` became
`draw_hosts` with the per-(epoch, seed) group rule (B above). Bottom was not reinstated; the sixth
run stays on node1 (the maintainer: "We have node1, ws-rtx4090 and ws-rtx5080-top").

## H. After launch, 2026-10-07 (measured, changes nothing above)

- **Cross-card draw identity, the two 4090s.** Seed-2 group, epoch-9 checkpoints, 5 targets × 4
  draws × 3 arms. node1 and ws-rtx4090 drew **60 / 60 identical** `(target, draw)` records: the same
  `proof_sha` and the same decode error. Both used env `scmd-t211`, torch 2.11.0+cu128. This is a
  small sample and is not GAP-M7-008's 200-target test, but it is the first measurement on this
  pair at a pinned torch. The per-group rule stands regardless.
- **Sampling under-emits pointers at epoch 9.** The teacher-forced `v5e-ptr` ratio is 0.668
  (top100 s2). In sampled draws the pointer share is 0.038 against a gold share of 0.12, and 9–13
  of every 20 draws are undecodable: each one is a cst2k template hole filled with a non-name
  token. The sampler is pinned and shared by all arms. This is recorded for the epoch-16 and
  epoch-50 readings and is not acted on.
