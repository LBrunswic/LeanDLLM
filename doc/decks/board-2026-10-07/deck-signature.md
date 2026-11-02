# Board — 2026-10-07 (b) · the decision the amendment actually asks for

<!-- The first deck put §E, the two items the amendment holds BEFORE its signature. Both are now
     ruled. This slide states the signature itself, which that pass omitted. -->

## BD-033 — Is `[S43f]` signed as amended, so the v5e pilot launches?

**The ask.** Do we (a) **sign** `[S43f]` as amended — committing the six-arm pilot, ~12 card-days —
(b) **sign with changes to the three proposed pins**, or (c) **not yet**?

**Where this came from.** `[S43f]` was signed on 2026-10-04, before anything ran. Its own text says a
change to the model or the objective re-opens it, and both changed since — by your rulings. The
amendment lists every change with its evidence so the block can be re-signed. Nothing has launched:
no arm started, no draw was made on any checkpoint. You have already ruled the two items the
amendment held before this signature (`locals_dense` and the dynamic-vocabulary redesign both land
after the pilot). This is the signature itself, which the board pass did not state.

**Terminology.**
- `[S43f]` — the pre-registered block that authorises the pilot: arms, seeds, decision rule and stop
  condition, fixed before anything runs so the result cannot be read after the fact.
- **the pilot** — six training runs: three `n_core` variants (none / lean_core / top100) × two seeds,
  ~2.0 days each, one per card across five boxes; ~12 card-days.
- `n_core` — how many of the most common premises get a dedicated vocabulary row instead of a
  pointer: 0, 164 or 100. The three arms are exactly this knob.
- **the pins** — three values currently set only by a program default, which the amendment proposes
  writing into the block so a later edit cannot move the headline silently.
- `[S43e]` — the stage report certifying the training view: 39 measured rows, all passing. It is
  what "the view is green" refers to.
- `draw_host` — which machine every sample is drawn on. It matters because two cards give
  different draws from the same checkpoint, so a drifting host would make arms incomparable.
- `locals_dense` / **the dynamic-vocabulary redesign** — the two items of the amendment's §E, both
  ruled earlier today to land after this pilot rather than before it (first deck, BD-019/BD-020).
- `pad_weight` / `eos_terminator` — how much the loss charges for the run of filler tokens after a
  proof ends, and whether the model gets an explicit end marker. Weight 0.1 rather than 1 stops
  the filler tail dominating the objective.
- `sampler_steps` — how many denoising steps a draw takes (proposed 32). `sampler_temperature` —
  how much randomness each step uses (proposed 0.7); 0 would make every draw of a checkpoint
  identical.
- **re-signature** — the block's comment header is amended, the pins are committed, the host files
  gain their tiers with a guard test flipped, and the supervisors start.

**Example.** The five changes being signed over, each already ruled or measured:

| | signed 2026-10-04 | now |
|---|---|---|
| A1 geometry | pilot-40M width and depth | `pilot_v5e`: 2 encoder + 9 decoder layers, Lt 1,024 / Ly 512 / slot 256 packed, K 128, H 1,024, V_tok 2,560 (+ `n_core` 0 / 164 / 100), **47,488,513 params** — your ruling of 2026-10-05 |
| A2 objective | MDLM NELBO, `<pad>` weight 1 | `eos_terminator = true`, `pad_weight = 0.1` — your ruling of 2026-10-07 ("We can train longer") |
| A3 days | probe pending; fallback if > 2.4 d | **~2.0 d / 100 epochs on a 5080, ~1.5 d on the 4090 [d]** — under 2.4, so `epochs = 100` stands and the fallback does not fire |
| A4 population | `test1000_population_sha = ""` | `6d09b412…`, drawn FINAL on the training view (print 802 / term 198) |
| A5 the view | "the Phase B view" | `545a1e67…`, 161,461 train rows, `[S43e]` GREEN |

And the three pins: `ConfidenceSampler` with `sampler_steps = 32`, `sampler_temperature = 0.7`;
`draw_host` = node1's RTX 4090 for every draw of every arm and checkpoint; headline draws pass
`--n 160` explicitly, the default staying 64.

**Options.**

| | what it does | cost | what it buys | what it loses | reversible? |
|---|---|---|---|---|---|
| **(a) signed** | A1–A5 become the amended block, the pins land, supervisors start. | ~12 card-days; six cards busy ~2 days each | the pilot runs; the `n_core` question gets its answer; D1–D7 and `locals_dense` get a baseline to be read against | the cards are committed — a mid-flight change voids the arms that already ran | the spend is not; the block is re-openable before launch only |
| **(b) signed, pins changed** | Same, with the sampler, host or draw count you name instead. | same | the same, with the headline fixed to values you chose rather than a program default | nothing beyond (a) | same |
| **(c) not yet** | Six staged cards stay idle until whatever is missing lands. | the idle time | whatever the held item is worth | ~2 days per day held, across six cards | yes |

**Recommendation.** **(a)**, because every limb the block conditions on is now either ruled by you or
measured: the two §E holds are ruled, A3 came in under its own fallback threshold so no clause fires,
`[S43e]` is green on the view A5 names, and the decision rule, arms, seeds, stop-clause value and
validity bounds are all **unchanged** from the 2026-10-04 signature. The one finding that would
change it: any of the three pins being wrong for what you want the headline to mean — which is
exactly why they are a separate option rather than folded into (a).

**Not claimed.** This slide does not re-establish A1–A5; it reports them from the amendment, which
carries their evidence. A3's day figures are **derived** from a measured 696 ms/step at the view's K
mix, not measured end to end over 100 epochs. The stop clause
(`pointer_emission_ratio_epoch16_min = 0.5`) has never been read at the pilot tier — the micro tier
clears it by ~4k steps, and whether the 2+9 tier follows that curve is what the clause tests, so it
could fire. RV-07's own 2×2 rule failed for every arm at 672 / 2,520 steps; that failure is recorded
and nothing here reads it as a pass. Nobody has measured whether the pilot's results transfer to the
redesigned vocabulary that BD-020 schedules after it.
