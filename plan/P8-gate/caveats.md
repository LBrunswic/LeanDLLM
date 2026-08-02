# P8 — caveats · do / don't

This is the phase where the project's honesty controls either work or do not. Every caveat here is
about **not letting a result reshape the criterion that judges it**.

---

### 1. R1 is evaluated first, and it is not one of four parallel checks

If deps-removed pass@1 is not ≤ 0.20× headline **and** ≤ 5 pp absolute, the model is reciting
mathlib. In that state the SCMD-vs-AR comparison **is not a valid measurement of anything**, and
running it produces a number that will be quoted.

R1's action is *"stop; fix splits; re-run"*. There is no branch where you report the comparison with
a caveat attached.

---

### 2. Pair the comparison — an unpaired test discards real wins

Paired McNemar on **the same 1,000 theorems**. Pairing is free. An unpaired 3σ rule would demand
~6 pp and throw away a genuine 3 pp win.

---

### 3. The BASE-shuffled arm's *informative* half is the AR one

SCMD's shuffle-invariance is a near-tautology — §5.1's invariance is structural and S9 already
measured it at < 1e-12. Running it only on SCMD produces a meaningless 99.5% and looks like
diligence.

`chen2024premiseorder`: **over 30%** lost to premise permutation alone on models that read premises
as a prompt, amplified as distractors are added. That asymmetry sits **inside** a comparison the
project defends as matched, so the comparison must report it — not a later reader.

> **Do** run every ablation on both arms and report them as pairs.
> **Don't** run an ablation only where you expect it to pass.

---

### 4. The name arm inverted, and the gate key must be renamed with it

Randomised names are the **default** under v1.2, so v1.1's `opaque_names` arm is the baseline and
the informative arm is **real names**. Expected ≈ no change; a large move in either direction is
name-surface sensitivity.

Rename `opaque_rel_drop_max` in the same commit that lands the inversion. A gate key whose name
describes the opposite arm is how a later reader draws the wrong conclusion from a passing row.

---

### 5. Report the AR arm's best-epoch checkpoint

`muennighoff2023scaling` puts AR saturation near **4 epochs**. A matched 100-epoch schedule may be
well past the AR arm's best. The checkpoint is free.

> **Don't** win against a handicapped baseline without saying so. C2 predicts the AR arm saturates —
> that is the *claim*, and it is only evidence if the AR arm was allowed its best shot.

---

### 6. A PASS here is a pass against the weaker of two available tests

§9's baseline is **fixed-order** AR. `du2026a3` argues an any-order arm would make the gate
genuinely decisive; `xue2025anyorder` argues the AR/MDM comparison is architecturally confounded
unless the arms are matched exactly (which `ScmdConfig.causal` is designed to ensure).

The `do_not_proceed_if` clause says this in `gates.toml`. The **report must say it too** rather than
let a green badge overstate it. `pannatier2024sigmagpt` is the optional any-order AR arm if the
budget appears.

---

### 7. `inconclusive` is a verdict, not a failure to decide

It is first-class in the `comparison` table and must be renderable in `compare.html`'s verdict box.
A UI offering only pass/fail will quietly convert one into the other.

---

### 8. Pre-registration only counts if it is committed before the runs finish

Three `comparison` rows with `declared_at` set at S16. This is the same device as `gates.toml`, and
the property WR-11 established: **it cannot be repaired afterwards.** A rule written once the curves
are visible is not a rule.

---

### 9. Two deferred decisions land here, and both can escalate

- **BM25 `k1`/`b` against verified pass@1.** If the smoke's pass@1 is too weak to separate the grid,
  the decision escalates to S17's full campaign **and the report says so**. Do not pick under noise.
- **The `retrieval-hard` false-negative rate**, sampled **per `k1`** — the head of the ranking is
  where both true deps and usable-but-uncited siblings concentrate. **Sample it; do not filter on
  it.** Filtering makes the tier easier in the one direction §7.1 already fears.

---

### 10. R8 and R9 are cheap to catch at S16 and expensive at S17

R8 fires on a sustained grad norm > 5× the post-warm-up baseline; R9 fires when pointer emission
collapses to ~0 or ~100%. Both are visible in the 20-epoch smoke. **Fix them before spending
21.5 h**, which is what the S16 gate exists for.

---

### 11. Throughput pins here were measured at `Lp = 32`

111.8 epochs/day and the VRAM cap both predate S6's `Lp` move. **Re-pin against P4's
re-measurement** — as a disclosed supersession, not a quiet edit.

---

## Do / don't, condensed

| do | don't |
|---|---|
| Evaluate R1 before the comparison | Report a comparison from a model that recites |
| Pair on the same 1,000 theorems | Use an unpaired 3σ rule |
| Run every ablation on both arms, report as pairs | Run an ablation only where it will pass |
| Report the AR arm's best-epoch checkpoint | Compare against a saturated baseline silently |
| State the fixed-order-AR caveat in the report | Let a green badge carry the claim |
| Commit the rule with `declared_at` before the curves exist | Write the rule after |
| Escalate a decision the data cannot make, and say so | Pick under noise |
| Re-pin throughput against the frozen `Lp` | Carry a `Lp = 32` figure into a `Lp = 128` run |
