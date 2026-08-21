# P9 — gate details

> **`config/gates.toml` `[S18]` is authoritative.** Values below are snapshots.

## `[S18]` — main-150M, 100 epochs, EMA, full eval

| | |
|---|---|
| required tiers | `all` |
| required measurements | `run.epochs_per_day`, `run.peak_vram_gb`, `eval.pass1_file`, `eval.pass1_novel_premises` |

| key | role |
|---|---|
| `epochs_per_day` ± `epochs_per_day_tol_frac` | **25.28 ± 10%** — re-pinned three times: 41.9 at `Lp = 32`, 16.2 at P4's `Lp = 80` (2026-08-03, node1), **22.13** with the adopted stack (2026-08-04), **25.28** on 2026-08-05 over GAP-RUNS-004's 168,807-row hold-out. That last one WOULD have gone red left alone — 25.28 against [19.9, 24.3] at the tighter 10% is +4.0% past the ceiling — and the 100-epoch calendar goes 4.52 → **3.96 days**. **41.9 is now the *pilot's* number at `Lp = 80` unoptimised**, so a sentence quoting any of these without its `Lp` *and* its stack is ambiguous, not merely stale |
| `peak_vram_gb_max` | **13.870** — micro-8 measured 12.609 + 10%; was 14.863 (13.512 + 10%) unoptimised and 15.2 at `Lp = 32`. Measured at micro-batch **8** on both sides: main-150M does not fit at 16, and `configs/main150m.toml` moved to 8 × 8 on 2026-08-04 (WR-61). Timing at the ladder's free choice would have given micro-16 (23.104 GB, 91.4% of the card) and pinned a configuration nothing runs |
| `leanhammer_calibration` | 0.43 — **a calibration line, not a threshold** |

**`do_not_proceed_if`** — as ORIGINALLY written: *"S17 did not pass — the four R4 conditions pinned
by `test_the_r4_gate_encodes_all_four_conditions`. **No exceptions** — this is the 4.52-day spend."*
(the calendar figure moved 2.4 → 6.19 → 4.52 → 3.96 days with the re-pins above; the quote here was
stale by one re-pin — WR-109). **THAT LIMB IS REPLACED** in `config/gates.toml` by the 2026-08-11
executive decision retiring R4 (pre-registration row 16), and the SEQUENCING limb the decision added
("starts only after the corpus_v3 pilot completes on the card") was itself REVERSED on 2026-08-12
(row 18). What still stops the run, verbatim from the block: *"`epochs_per_day` outside its ±10%
band, `peak_vram_gb_max` exceeded, or loss not decreasing by epoch 5 (`[S16]`'s clause shape)."*
The two pre-spend limbs were read before the launch and passed (25.18 epochs/day in [22.752, 27.808],
12.611 GB against 13.870 [m] node1 2026-08-12); the run then reported 14.206 GB, so the VRAM limb
fired at step 2 and the row **ships RED** (GAP-RUNS-015). `config/gates.toml` is authoritative; this
file is a snapshot and was one decision behind it from 2026-08-11 to 2026-08-16.

---

## `leanhammer_calibration` is not a pass/fail bar

It is 43.0% from `zhu2025premise`, and §9 attaches two qualifications that must travel with it:

1. **It is an upper bound, not a realised score.**
2. **Its premises are kernel-level; ours are source-level.**

Neither is a hedge. R7 measures the second gap directly — a `simp` proof whose source names zero
premises consumes 16 constants, and the default simp set is 97,393 lemmas, 27% of the premise
universe, free through one admissible token. The two numbers count different things, and a report
that omits that is asserting a comparison the evidence does not support.

The key exists so the line is **drawn on the chart with its caveats attached**, not so a run can pass
or fail against it.

---

## Two measurements, both splits, and why `novel_premises` is required

`eval.pass1_file` and `eval.pass1_novel_premises` are both required measurements. Reporting only the
file split would let a memorisation result look like a generalisation result — the same asymmetry
condition 3 of the R4 gate guards at P8, carried into the main run.

---

## What must re-derive before this phase is done

```bash
python tools/scoreboard.py verify reports/      # every committed report, EXIT=0
```

The run's own report, the frozen dashboard for the run, and every earlier report still re-deriving.
`SCOREBOARD.md` is regenerated on every emit precisely so an earlier regression is visible while you
work on a later stage.

---

## S30/S31 — the WL-channel campaign (added 2026-08-21)

`config/gates.toml` `[S30]`/`[S31]` are authoritative for every threshold; this digest only says
what the stages are for. **S30** builds and instruments the campaign's two channels — signature
DiscrTree keys beside the premise text (the `doc/graph-tokenizer-wl.md` recommendation, realised
as the `ms16ks` artifact + `corpus_v2_ms16ks` sibling) and the premise-slot dependency graph
(`slot_adj`, premise↔premise edges only: the target's own dep row IS `gold_deps`, so drawing it
would be leakage, and a unit test is the gate row) — then ranks 7 equal-step micro arms on
held-out gold-premise pointer MRR. **S31** runs the three promoted 100-epoch pilot arms beside
the resurrected [S28] control (pre-registration row 27). Transfer is decided on the MRR mechanism
key; adoption additionally needs pass@32 non-inferiority; every pass@k row is required and
unbarred ([S24]'s design). A firing of either stage's clause stops the campaign, not the record.
