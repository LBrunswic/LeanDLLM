# P4 — caveats · do / don't

This phase has not run yet, so these are inherited constraints and named traps rather than measured
scars. Each says where it came from.

---

### 1. The skeleton is a source of defects, not a source of truth

`/home/maxbrain/LeanAI/research/scmd/model.py` is the starting point and carries **six named
defects**. GAP-M3-001 is the load-bearing one: premises pooled with `xp.mean(1)` over all slots
**including `<pad>`**, and `kpm=None` at every call site. At K=8, **87% of pointer slots are pad
noise competing for probability mass**.

> **Do** port the six fixes deliberately, each with its own test.
> **Don't** treat a passing forward pass as evidence the pooling is right — the skeleton's forward
> pass passes.

---

### 2. Permutation invariance is structural, so measuring it is cheap — and that is exactly why it must be measured

§5.1 is the architecture's central structural claim. If it holds, the test is nearly free; if it
does not, the implementation is not what the paper describes and every downstream comparison is
about a different model.

Three precisions matter and are separately gated: fp64 < 1e-12 (the real claim), fp32 < 1e-5 (what
training sees), and **bf16 joint-argmax agreement == 1.0** (what sampling sees — bf16 will never
give you 1e-5, so the property has to be restated as argmax stability rather than dropped).

§5.3's word "exact" becomes **exact-in-fp32 / argmax-stable-in-bf16** in whitepaper v1.2. That
amendment rides with this stage.

---

### 3. A K-sized parameter axis is invisible until K changes

Assert **reflectively** that no parameter has a K-sized axis. A model that trains fine at K=64 and
silently breaks at K=8 passes every test that does not enumerate parameter shapes.

---

### 4. `<pad>` is a token the model can be confident about

R10: `<pad>` must be excluded from confidence ranking, or an over-confident-on-`<pad>` model
finalises the tail early and the proof is truncated. The S10 test uses a **deliberate stub** that is
over-confident on `<pad>` — do not weaken it to a natural checkpoint, because a natural checkpoint
may simply not exhibit the failure.

---

### 5. The AR arm must differ in exactly one flag

`ScmdConfig.causal`. That is what makes `assert scmd.n_params() == ar.n_params()` meaningful and
what makes §9's "matched baseline" checkable rather than promised.

`xue2025anyorder` is the standing warning: the AR/MDM comparison is **architecturally confounded**
unless the arms are matched this tightly. And `du2026a3` argues that even a perfectly matched
*fixed-order* AR arm is the weaker of the two available tests. Both are P8's problem, but the
matching is built here.

---

### 6. Two published results bound C3, and they are cheap to check here

- **`yu2026revise` — preservation bias.** An MDM hands back its own incorrect tokens unless
  post-trained to revise. One forward pass measures it; a full run diagnoses it as a flat repair
  curve four rounds deep.
- **`first2023baldur`** bounds what repair can do at all.

> **Do** measure preservation bias at S10 and report it against C3's two readings separately.
> **Don't** wait for S15 to notice a flat repair curve.

---

### 7. Throughput and VRAM claims are node1-only

The laptop is a different GPU part with a different power cap and a different torch build
(2.13.0+cu130 against node1's measured 2.10.0+cu128). The `gpu24` tier **refuses an attestation from
a card under 23 GB**, deliberately.

> **Don't** report a ms/step or MFU figure measured on `hyperlolipop`. The gate will not let you,
> and the reason it will not is that the figure would be uncomparable to §2.2's table.

---

### 8. Every `Lp`-derived figure in the whitepaper was marked superseded — **DISCHARGED here**

§5.1, §5.2, §5.4, §7.2 and §8 all carried supersession markers, and **the re-measurements rode with
this stage**. They landed 2026-08-03: §5.4 carries a second table at `Lp = 80` beside the `Lp = 32`
one, §7.2's token-presentation arithmetic is re-derived at 192,836 × 5,632, §8.1/§8.2 carry
companion rows, and §2.3's "VRAM — not binding" is **refuted** rather than re-measured.

**The trap this left behind, and it is the reason to read the `Lp` on any quoted headline:** at
`Lp = 32`, "2.39 days / 41.9 epochs/day" was **main-150M**; at `Lp = 80` it is **pilot-40M**. The
same pair moved down one tier, so a stale sentence is ambiguous rather than obviously wrong.

> **Do** re-measure and add new rows with their own provenance.
> **Don't** alter a figure marked **[m]**. Ever. New measurements are new rows.

---

## Do / don't, condensed

| do | don't |
|---|---|
| Decide `Lp` **first**, and re-pin `[S9.thresholds]` in the same commit | Measure ms/step against a `Lp = 32` pin |
| Assert parameter-shape invariants reflectively | Trust a forward pass to reveal a K-indexed axis |
| Keep `repair.py` on an injected `verify_fn` | Import M1 from M3 for convenience |
| Test R10 with an adversarial stub | Substitute a natural checkpoint |
| Re-report 47.0 / 144.8 after fix 4 adds `+d²` | Carry the skeleton's 46.95 / 144.76 forward unchanged |
| Restate "exact" per dtype | Drop the bf16 claim because it cannot meet an fp32 bound |
