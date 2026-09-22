# Weight negation as a regulariser — the instrument, and the AR branch experiment

**Status: instruments built and gated; no arm has trained.** Nothing here moves a threshold, emits
an `[m]` figure, or touches `config/gates.toml`.

> **THIS FILE IS THE DESIGN AUTHORITY; `plan/EXPERIMENTS.md` IS THE REGISTER.** Part I (§0–§6) is
> the instrument. **Part II**, at the end, is the campaign under its working names — NEG-0, NEG-1,
> NEG-2, NEG-3 — which the register indexes as **X-033, X-034, X-035**, with NEG-3 pointing at X-047
> and, only partly, X-031. Where a register row and this file disagree, this file wins and the row is
> the bug. (Until 2026-09-21 the campaign's design lived in a branch-local backlog that called itself
> the authority; it moved here when the branch merged into the project register, whose rule is that
> rows point.) Priority set by the maintainer 2026-09-19: **SCMD quality is the target and the
> autoregressive comparison is deferred.** The headline is **NEG-1** — a 200-epoch pilot-40M run
> with several negation perturbations along it, against a matched control — which needs the in-loop
> `[perturb]` table (**NEG-0**) that §5's relaunch design deliberately avoided building. The
> four-arm AR experiment described in §5 is **NEG-2**: built, queued, and deferred.

> **REVISED 2026-09-20 after a review of this design.** The instruments came through the review
> intact — every stage-0 cell re-derives, the three predicted no-ops measure exactly zero, and the
> bitwise fork gate stands. What did not was the *experiment*. Four things changed and each is
> marked in place below: §2's `AR ep100` column is **unsourced** and now says so; §3 gains the
> learning-rate finding's **withdrawal**, because NEG-1's schedule choice was argued from it and
> this file is where that evidence is surveyed; §4 gains *What is not in one sign frame*, which
> states the EMA/`exp_avg` asymmetry this tool has always had and never disclosed; and NEG-1's
> read moved off a raw argmin onto instruments the repo already owns — that part is Part II's
> NEG-1.
> **VALIDATED 2026-09-21:** every NEG-1 hyperparameter is now pinned in
> `tests/fixtures/neg1_prereg.json` and re-derived by its test — Part II, NEG-1, opening block.
> Two maintainer decisions set the frame: **two seeds per arm**, and **no extra screening** — stage
> 1 is not a prerequisite. (Priced at ≈11.2 GPU-days when decided; **re-priced to ≈12.9 on
> 2026-09-21** from a measured wall clock that includes the in-loop eval — Part II, NEG-1, Cost.) **§5 is deliberately NOT rewritten**: it is NEG-2's
> live pre-registration, cited twice by `plan/queue/2026-09-18-node1-negation-regulariser.toml`,
> and amending a pre-registration after the fact is the move WR-20 refuses. It gains a disclosure
> note and nothing else.

The source is *NoT: Federated Unlearning via Weight Negation* (CVPR 2025) — Khalil, Brunswic,
Lamghari, Li, Beitollahi, Chen. Every quote is from the maintainer's own LaTeX at
`~/Dropbox/Applications/Overleaf/CVPR2025 - NoT/sec/{4_unlearning_framework,5_not,6_experiments,X_suppl}.tex`.

> **`khalil2025not` is a local shorthand in this document and in `scmd/model/negate.py`, and is
> deliberately NOT a `references/scmd.bib` key.** The library is scoped to evidence for claims in
> `whitepaper.md` — `test_refs_library.py` enforces that a bib key carries a note file, an archived
> PDF and a row in Appendix B — and this paper substantiates nothing there. If an arm below lands,
> it earns the entry then.

---

## 0 · The question, and how it differs from the paper's

NoT's framework asks two things of a perturbation:

| | condition | what proves it |
|---|---|---|
| **C1** | **strong** — pushes parameters far from the optimal set | Thm 2: among perturbations of a layer, negation maximally changes that layer's post-activation output |
| **C2a** | **Jacobian control** | Thm 1: `W(J*, J') ≤ A_ℓ · TV(Y, −Y)` |
| **C2b** | **layer-wise optimality preserving** | Thm 3, *if* `L_neg` is an antichain containing no maximal element and the activations are sigmoid-like, odd or even |

**Every table in the paper reports a gap to Retrain, minimised.** The claim is *recovers to the same
optimum, cheaper* — the LWO appendix is the sharpest form: negate-and-freeze the first layer,
reinitialise everything else, fine-tune → CIFAR-10/CNN test accuracy **82.32%** against Retrain's
**82.32%**, at **4.51e16** FLOPs against **5.81e16**.

**The question here is different and the paper does not ask it: is perturb-then-finetune a
REGULARISER for data-scarce repeated-data training?** SCMD trains ~100 epochs over 168,807 examples.
The literature review below found the application genuinely untested.

---

## 1 · What the architecture does to the recipe

`scmd/model/negate.py` carries this in full. The load-bearing fact is that `MultiHeadAttention` and
`FeedForward` are **bias-free** (`scmd/model/layers.py`), so the following are identities in
arithmetic, not approximations a tolerance could hide.

### A negation of one attention module is two bits, not a subset of four weights

With `y = o( softmax(QKᵀ/√d) · V )`, the effect of negating any `S ⊆ {q, k, v, o}` depends only on

```
flip_logits = (q ∈ S) XOR (k ∈ S)        flip_values = (v ∈ S) XOR (o ∈ S)
```

Sixteen subsets, **four distinct perturbations**. Three consequences:

- `{}`, `{q,k}`, `{v,o}` and `{q,k,v,o}` are all `(F, F)` — **exact no-ops**. "Negate the whole
  attention sublayer" is the most natural reading of the paper's recipe and is a perfect identity
  here. It is the transformer form of the paper's own footnote about a convolution and its
  normalisation cancelling.
- **Negating `q` and negating `k` are the same perturbation**, and so are `v` and `o` — so
  `{q,v}` and `{k,v}` are one arm under two names. The screen found this before the catalogue
  declared it; `negate.signature()` canonicalises and `c1` deduplicates.
- `{q,k,v}` is *not* `{q,k}` plus a free `v`: the uncancelled `v` still flips the value path.

### The fused `kv` weight

`self.kv = nn.Linear(d, 2*d)` and `k, v = kv(x).split(d, dim=-1)`. Negating the **named parameter**
gives you `W_k` and `W_v` together whether or not that is what you meant. `Site(module, "k")` and
`Site(module, "v")` address the row blocks separately; nothing else in this repo does.

### The embedding is tied to the vocab head, which makes it maximal

`scmd/model/scmd.py` — `F.linear(x, self.encoder.emb.weight)`. That makes `encoder.emb` a **maximal
element of the layer poset**, exactly what Thm 3's hypothesis excludes, and the paper's own ViT
ablation saw the empirical shape: negating the positional embedding "resembles natural forgetting
(FT)". It is a **negative control**, not a candidate.

### GELU is not odd — but the FFN has a closed form

Thm 3 does not cover ReLU-like activations; the paper conjectures LWOP there. What *is* exact:
`gelu(−z) = gelu(z) − z`. So negating `f1` alone gives `ffn'(x) = ffn(x) − f2(f1 x)` — strong,
non-degenerate, and writable down. That is why `enc0-ff-f1` is the primary arm.

### The poset is almost a chain, so Thm 3 admits almost no multi-site arm

Two sites in different modules are always comparable; inside a module `o` is downstream of `q/k/v`
and `f2` of `f1`. **The only antichains with more than one element are subsets of one attention
module's `{q, k, v}`.**

---

## 2 · Stage 0 — measured, 25 seconds, no card

```
make neg-screen                                                    # random init, pilot tier
make neg-screen RUN=s17-pilot40m-scmd                              # the SCMD arm's trained weights
make neg-screen RUN=s17-pilot40m-ar CONFIG=configs/ar40m.toml      # the AR arm's
```

Relative L2 of the logits under the perturbation, fp32 forward with fp64 accumulation, pointer block
reported apart from the vocab block.

| arm | expect | exact id | Thm 3 | params | init | **SCMD ep100** | **AR ep100** |
|---|---|---|---|---:|---:|---:|---:|
| `dec0-ff-f1` | effective | no | yes | 2.22% | 1.122 | **23.789** | **1.290** |
| `emb-tied` | weak | no | **no** | 17.77% | 1.994 | 6.382 | 2.905 |
| `pos-dec` | weak | no | yes | 0.42% | 0.121 | 3.051 | 1.925 |
| `enc0-att-kv` ≡ `enc0-att-qv` | effective | no | yes | 1.11% | 1.689 | 2.276 | 1.025 |
| `enc0-att-o` | effective | no | yes | 0.56% | 1.689 | 1.595 | 0.919 |
| `enc0-ff-f1` | effective | no | yes | 2.22% | 1.419 | 1.364 | **1.246** |
| `enc-all-ff-f1` | effective | no | **no** | 8.88% | 1.386 | 1.278 | 0.867 |
| `enc0-att-q` | effective | no | yes | 0.56% | 0.021 | 1.038 | 0.791 |
| `enc0-att-full` / `-qk` / `-vo` | identity | **yes** | — | 1.11–2.22% | **0.000** | **0.000** | **0.000** |

**PROVENANCE OF THIS TABLE, added 2026-09-20 — the two right-hand columns are not alike.** The
`init` and `SCMD ep100` columns were **re-derived** from the committed artifacts
(`$data_root/data/negation/screen-random-init-pilot.json` and
`screen-checkpoint-s17-pilot40m-scmd.json`, node1, torch 2.10.0+cu128): all twelve cells match the
printed digits, including the three exact zeros. **The `AR ep100` column has no artifact.** A sweep
of `/home/maxbrain` and `/data` found no `screen-checkpoint-s17-pilot40m-ar.json` and no file of any
name carrying those figures. The numbers are kept because they were presumably measured by the
command in the block above, but they are **UNSOURCED** and must be read that way — and findings 3
and 4 below rest entirely on them, finding 4 being the sentence that selects the primary arm. The
re-run is 25 seconds and needs no card. Per the maintainer's decision of 2026-09-20 it is **not** a
prerequisite for NEG-1; it is simply owed.

**One corroboration the table contains and the text missed.** At random init `enc0-att-o` also reads
**1.689**, indistinguishable from `enc0-att-kv`/`-qv` — yet those are different perturbations,
`(F, T)` against `(T, T)`. They coincide at init for the reason finding 2 gives: near-uniform
attention logits, so flipping the logits does nothing and only the value path is left. On trained
weights they separate (1.595 against 2.276). The two-bit theorem predicts both the coincidence and
the separation, which is stronger evidence for it than the no-ops alone.

**Four things this stage settled.**

1. **The three predicted no-ops measure exactly `0.000000`** on both arms' trained weights as well as
   at random init. An arm built by negating "the attention layer" would have trained for a day and
   reported that negation is harmless.
2. **A screen at random initialisation cannot rank arms.** `enc0-att-q` reads 0.021 at init and
   1.038 trained — a factor of 50 — because at init the attention logits are near-uniform.
3. **Depth dominance is SCMD-specific.** `dec0-ff-f1` moves the SCMD arm's logits **23.8×** their own
   norm and the AR arm's only **1.29×**. Whatever that is, it is not a property of negation.
   *(Rests on the unsourced column.)*
4. `enc0-ff-f1` is **1.246** on the AR arm — a healthy perturbation at the site Thm 3 actually
   covers. It is the primary arm for the experiment below. *(Rests on the unsourced column, and it
   is the arm-selection sentence. The SCMD column alone would not have chosen it: there
   `enc0-ff-f1` at 1.364 ranks **sixth of the eight distinct non-identity arms** — below
   `dec0-ff-f1` 23.789, `emb-tied` 6.382, `pos-dec` 3.051, `enc0-att-kv` 2.276 and `enc0-att-o`
   1.595, and above only `enc-all-ff-f1` 1.278 and `enc0-att-q` 1.038. Two of the five above it
   are declared weak or negative controls, so among the arms actually in contention it is fourth
   of six; neither reading makes it the leader. The site was chosen on the algebra — single site,
   no maximal element, and
   `gelu(−z) = gelu(z) − z` makes its effect writable down — with the AR magnitude as
   corroboration. Stage 1 (`c1`), which would rank the arms on held-out loss jump rather than on
   logit displacement, has never been run.)*

---

## 3 · The reframing: regularisation, and what the library says about it

**Where the phenomenon is.** `doc/heldout-curves.md`:

| | held-out min | at ep 100 | overshoot | train/held-out |
|---|---|---|---|---|
| SCMD | 0.223555 @ ep 88 | 0.225133 | **+0.71%** | 2.05× |
| AR | 0.202621 @ **ep 8** | 0.422439 | **+108.5%** | **317×** |

The SCMD arm has ~0.7% of loss to recover; the AR arm has 108%. And the AR arm kept a checkpoint at
**every epoch 1–72** (the SCMD arm's 17–84 were deleted by `ckpt.retain = 16`), with epochs 1–16 and
85–100 already scored under design sha `1a178540…`. So the AR arm is both the high-signal testbed
and the cheap one.

**Three findings from a full sweep of the 260-key library.**

1. **Zero entries on re-initialisation as a regulariser** — no shrink-and-perturb, no Ash & Adams
   warm-starting, no plasticity/reset literature, no SGDR. The proposal is genuinely unsourced,
   which by this project's rules means a literature pass before it can ever be cited.
2. **The nearest comparator is `chen2026augmentation`** — 150M params, 75M tokens, **100 epochs**,
   AR minimum at **epoch 16** then monotone degradation, augmentation used as the regulariser to
   "enable productive training for hundreds of epochs on the same data". Its trade is the thing to
   beat: *"stronger corruption buys later overfitting and a worse floor"*. This proposal is the
   **parameter-space** counterpart of that **input-space** result.
3. **Two cheap comparators must be on the board or the result is unreadable.**
   `xu2026dataconstrained`: tuned weight decay takes AR loss 3.88 → 3.42 and *"the previously
   reported AR–dLLM gap is largely explained by insufficient AR regularization"*.
   `kim2026infinitecompute` tunes optimal wd to **0.8** at 150M — 30× SCMD's shipped 0.1, and the
   one hyperparameter `[S37]`'s twelve-arm screen never swept. `xue2023repeat` (T5 encoder-decoder,
   masked LM, repeated data — this project's own cell) finds dropout is the **one** regulariser that
   survives multi-epoch degradation, and that introducing it *after a few epochs* is
   comparable-or-better; `[S37]` tested **constant** dropout only, at 8 epochs, and its own note
   calls that "a lead against dropout, not a verdict".

**A fourth finding, added 2026-09-20, and it is IN-REPO evidence rather than library evidence.**
NEG-1's schedule argument was built on `doc/p17-lr-schedule.md`'s *"holding η at 0.3× buys
+0.013426 nats at epoch 49 (58.4 SE)"*, and therefore on the claim that the shipped cosine is
already too long. **That finding has been withdrawn.** The page does not exist on this branch at
all, and on `p16/pad-lr` — the branch this one was cut from — commit `615f398` replaced it with
*"# The learning-rate finding is WITHDRAWN … an artifact of scoring **raw weights**. It does not
appear on the object a run actually deploys."* Re-run with `--score-ema` over 16 branches at one
design, the gain of `m = 0.3` over `m = 1` is **−0.000783 (SE 1.30e-4, 6.0 SE)** — negative — and
the **EMA minimum sits at the shipped learning rate** while only the raw minimum sits at 0.3×. The
withdrawal commit is **not an ancestor of `neg/regulariser`**, which is why the stale quote
survived here.

Two consequences, and the second is the one to carry. First, no schedule option can now be
recommended on the ground that the shipped one "sweeps past a measured optimum", because under EMA
scoring it does not; the choice in NEG-1 is open on other grounds. Second — and this is a warning
about NEG-1's own design, not about the LR work — **the finding died by being scored on raw weights
instead of the EMA**. NEG-1 evaluates the EMA. Every read it pre-registers must say which object it
is scored on, and the answer must be the same object for both arms at every point on the curve.

**Exposure to state plainly: this can hurt C2.** C2 is "masked diffusion tolerates ~100 epochs of
repeated data where AR saturates far sooner", and `doc/heldout-curves.md` is its only direct
evidence. If a cheap regulariser extends the AR arm's useful epochs, that margin is partly an
artifact of the AR arm being unregularised — which `xu2026dataconstrained` already claims in print.

---

## 4 · Branch mode — `negate_ckpt.py --preserve-step`

The tool has two modes. **Restart** seeds at step 0: the LR schedule restarts, warmup included.
**Branch** seeds at the source's own step, carrying its `data_position` and `RngSnapshot` verbatim —
so the schedule continues, the data order is the control's, the corruption draws are the control's,
and **the only changed variable is the sign of one tensor**. At the AR arm's epoch-8 fork the cosine
is still at **98.8% of peak** (2.9647e-04 against 3e-4), so no schedule restart is needed and the LR
confound that would otherwise dominate a mid-run intervention does not exist.

Branch mode forces `--from raw` and `--keep-optimizer` and refuses six ways
(`tests/unit/test_measure_negate_ckpt.py`): EMA weights, a dropped optimizer, an arm and a control
at once, a missing arm, an exact-identity arm, and — reading the source checkpoint — an LR
discontinuity or an `ema_n_updates` that disagrees with the step.

### The gate, measured 2026-09-18 on node1

Forking `s17-pilot40m-ar@21104` with `--no-negate`:

- **660 of 660 tensors bitwise identical** — 132 model, 132 EMA, 396 optimizer — and `step`, `epoch`,
  `lr`, `ema_decay`, `ema_n_updates`, `data_position`, `rng`, `opt_param_groups` and `opt_scalars`
  all equal. **PRIMARY GATE: PASS.**
- Forking with `--spec enc0-ff-f1`: **exactly two tensors negated**, `model/encoder.layers.0.ff.f1.weight`
  and `ema/encoder.layers.0.ff.f1.weight`, 658 untouched, optimizer moments intact, data position
  and RNG preserved.

That second result is the subtlest part of the design. **The EMA shadow moves with the
parameters.** The recursion `s ← d·s + (1−d)·p` is affine and negation on a coordinate subset is
linear, so `EMA(−w) = −EMA(w)` exactly there: flip both and the average stays one average in one
sign frame. Flip only the parameters and the shadow's block becomes `d^n·(+w_old) + (1−d^n)·(−w_new)`,
which at decay 0.999 passes through approximately zero around step 693 — and §8.1 evaluates the EMA,
so that would not degrade the measurement, it would delete it. (Honest about what it is not: because
GELU is not odd, the flipped shadow is the exact *algebraic* continuation of the average, not the
average of any trajectory the model physically traversed.)

### What is *not* in one sign frame — added 2026-09-20

The paragraph above flips the EMA shadow so the running average stays one average in one sign
frame. **Adam's moments are carried across the same flip unchanged, and branch mode makes that
mandatory.** `--preserve-step` *forces* `--keep-optimizer` and refuses without it. Yet the same
tool's decision 2, in its own module docstring, gives the reason restart mode drops the optimizer
by default: Adam's *"first moment is a direction that, after a sign flip, points into the
perturbation rather than out of it."* Both statements live in `negate_ckpt.py` and they were never
read against each other. The
forcing was argued from a different consideration — dropping moments at 98.8% of peak LR is a
second intervention that would confound the arm — and that argument is sound; it simply does not
address the first one.

**What is and is not symmetric.** `exp_avg_sq` is a running mean of *squared* gradients, invariant
under a sign flip, and carrying it is unambiguously right. `exp_avg` is a running mean of gradients
and is not. But **negating it is not the fix either**, and for exactly the reason this file already
concedes for the EMA: the mirror argument needs `∇L(−w) = −∇L(w)`, which holds only if the loss is
odd in those coordinates, and GELU is not odd. Neither frame is principled. The honest description
is that the first `≈ 1/(1−β₁)` updates after every fire are dominated by a momentum direction
accumulated at a point the perturbation was chosen to be maximally far from — a transient of known
shape, unknown size, present in the arm and absent from the control.

**It is measurable and the instrument already exists.** `cb681e1` added the per-step update-norm
column for a different question. A fire is a step like any other, so the arm's update norm across a
firing step, read against the control's at the same step, prices this transient directly. Until
that is done it is a **disclosed limitation of every negation arm**, and `negate_ckpt.py` now says
so in its own record under `decisions.optimizer_frame`, beside `decisions.ema_shadow`, rather than
leaving it to this page.

**Run on node1 and nowhere else.** `plan/queue/2026-09-07-ws4090-corpus-contrast.toml` records why a
control may not be quoted across boxes: *"two arms trained on different cards differ by arm AND by
card"*. The source checkpoint was written on node1 under torch 2.10.0+cu128 and node1 is still an
RTX 4090 on torch 2.10.0+cu128 — checked, not assumed.

---

## 5 · NEG-2 — the AR branch experiment: four arms, ~11 GPU-hours (DEFERRED 2026-09-19)

> **DISCLOSURE, 2026-09-20 — this section is NOT revised, deliberately.** It is NEG-2's live
> pre-registration and `plan/queue/2026-09-18-node1-negation-regulariser.toml` cites it twice as
> such (*"THE READS ARE PRE-REGISTERED, in `doc/negation-restart.md` s5, before any number
> exists"*). Amending a pre-registration after the fact is the move WR-20 refuses, so the reads
> table, the arm table and the commands below stand exactly as written. Three things must be read
> beside them:
>
> 1. **The reads use a bare argmin against a fixed constant** (`loss_arm(e) < 0.202621`). NEG-1 has
>    since abandoned that shape — see Part II, NEG-1 — because the repo already
>    pre-registers a refusal of best-epoch selection and because the resolution is not there. The
>    critique applies here too. It is recorded, not applied.
> 2. **The optimizer-frame limitation above applies to all four arms**, and the negation arm fires
>    four times, so it carries four such transients and the three comparators carry none.
> 3. **The arms are one seed each.** NEG-1 went to two seeds per arm so that `[S30]`'s
>    sign-agreement rule is available; NEG-2, if it is ever undeferred, cannot invoke that rule as
>    written.
>
> And one stale fact inside the section, left as written: the paragraph below says NEG-1 is "nine
> fires". Validation on 2026-09-21 made it **seven** (Part II, NEG-1).

All four fork `s17-pilot40m-ar` step 21,104 (epoch 8, the measured held-out minimum) and run to
epoch 16, where the control has given back **8.8%** of its minimum. `configs/ar40m-neg-branch.toml`
is the shared vehicle; every arm is a `--set` on it.

| arm | change | why it is on the board |
|---|---|---|
| `ar-e8-ctl` | none (`--no-negate`) | the rigorous control; the already-measured epochs 9–16 corroborate it |
| `ar-e8-neg` | negate `enc0-ff-f1` every 2 epochs | the hypothesis |
| `ar-e8-wd08` | `optim.weight_decay=0.8` | `kim2026infinitecompute`, `xu2026dataconstrained` |
| `ar-e8-drop01` | `optim.dropout_dec=0.1` | `xue2023repeat` — branching at epoch 8 **is** the late-introduction schedule |

**Periodic without touching the training loop.** *(This reasoning is scoped to NEG-2's four fires.
NEG-1 is nine fires inside one 200-epoch run, where ten run ids and ten manual seeds are the wrong
trade and Part II's NEG-0 (X-033) builds the in-loop table instead — resolving all three
hazards below rather than avoiding them.)* The negation arm runs as four segments of two
epochs: `negate_ckpt.py --preserve-step` → train 5,276 steps → repeat. This was chosen over an
in-loop `[perturb]` table because it avoids three real hazards outright — the `torch.compile`
question, `[S11]` bitwise resume across a firing step (`Runner.fit` sits outside the `[S11]`
instrument, which drives `Trainer.fit` from a generated script), and **the involution trap**: a
non-finite step lands on a firing step, `fit` does `continue` without incrementing, the perturbation
fires twice and *silently cancels*, leaving an arm that is its own control with an event log that
says otherwise. Build the in-loop form only if the phenomenon is real.

### Commands

```bash
# 0. the control's unmeasured epochs 17-24 — checkpoints exist, ~72.6 s each, no training
python tools/measure/heldout_loss.py --run s17-pilot40m-ar --config configs/ar40m.toml \
    --draws 2 --micro-batch 32 --epoch 99 --limit 0 \
    --steps 44846,47484,50122,52760,55398,58036,60674,63312 \
    --out /data/scmd/data/heldout_loss/s17-pilot40m-ar-e17-24.json

# 1. the control branch
make neg-branch FROM=s17-pilot40m-ar AT=21104 RUN=ar-e8-ctl NULL=1
python -m scmd.train.run --config configs/ar40m-neg-branch.toml --run-id ar-e8-ctl \
    --steps 21104 --resume

# 2. the comparators (zero new code — both are --set)
make neg-branch FROM=s17-pilot40m-ar AT=21104 RUN=ar-e8-wd08 NULL=1 SET=optim.weight_decay=0.8
python -m scmd.train.run --config configs/ar40m-neg-branch.toml --set optim.weight_decay=0.8 \
    --run-id ar-e8-wd08 --steps 21104 --resume

# 3. the negation arm, four segments of two epochs
make neg-branch FROM=s17-pilot40m-ar AT=21104 RUN=ar-e8-neg-s1 ARM=enc0-ff-f1
python -m scmd.train.run --config configs/ar40m-neg-branch.toml --run-id ar-e8-neg-s1 \
    --steps 5276 --resume
make neg-branch FROM=ar-e8-neg-s1 AT=26380 RUN=ar-e8-neg-s2 ARM=enc0-ff-f1
# ... and so on to epoch 16
```

The `--set` list given to `negate_ckpt.py` **must be byte-identical to the launch's**: the saved
`config_resolved` is what `require_same_config` compares.

### Scoring — and the one way to get a plausible wrong answer

Score every arm offline with **`--config configs/ar40m.toml --epoch 99 --limit 0 --draws 2
--micro-batch 32`**, then **assert
`design_sha == 1a17854012e3cffbf8bba0813811e1d07ca2d070a0fe15debe1875036fbacdf2` before reading a
single number.** `--epoch` defaults to `-1` = "the run's last epoch", which for a 16-epoch branch is
a *different* design and a curve that looks joinable and is not.

The `[eval]` block on the branch config produces a second, **in-loop** curve whose design pins
`epoch = 0` and `limit = 2048`. It is internally comparable across arms and is **not** joinable to
`s17-pilot40m-ar.json`. Both are wanted; they must never share an axis.

### Pre-registered reads, before the numbers exist

| observation | reading |
|---|---|
| `loss_arm(e) < 0.202621` at any e ∈ [9,16] | **the result** — beats the control's global minimum |
| `Δ(e) < 0` throughout but never below 0.202621 | regularisation is real, verdict unchanged; worth a longer horizon, not a headline |
| `Δ(e) ≈ 0` | not a restart, a nudge — C1 fails in the training regime whatever stage 0 measured at fixed weights |
| `Δ(e) > 0` | negation costs. Report it |
| `wd08` or `drop01` beats the negation arm | the programme is answered cheaply — open the weight-decay sweep instead |

---

## 6 · Files

| path | what |
|---|---|
| `scmd/model/negate.py` | the algebra, the catalogue, `apply_`/`apply_to_tensors_` (an involution), `signature`, `output_delta` |
| `tests/unit/test_model_negate.py` | 40 tests; the exact identities, the two-bit theorem, storage preservation, RNG purity |
| `tests/unit/test_measure_negate_ckpt.py` | the six refusals that keep a branch to one manipulated variable |
| `tools/measure/negation_probe.py` | `screen` (stage 0) and `c1` (stage 1) |
| `tools/measure/negate_ckpt.py` | restart and branch seeds |
| `configs/ar40m-neg-branch.toml` | the experiment's shared vehicle |
| `Makefile` | `neg-screen`, `neg-c1`, `neg-seed`, `neg-branch` |

None of the tools can satisfy a `required_measurement`, by construction, and each artifact says so
in its own `provenance.not_an_m_figure`.

---

# Part II — the campaign: NEG-0…NEG-3 (register rows X-033…X-035)

**Moved here 2026-09-21** from the branch-local `plan/EXPERIMENTS.md` it was written in,
when `neg/regulariser` merged into `main` and met the project register — whose rule is that a row
*points* and a design document *decides*. What changed in the move, and nothing else did: each
section is headed with its register ID; "this row" reads "this section"; NEG-1 is **re-priced**
from 11.2 to ≈12.9 GPU-days, gains the **base-config decision** the merge surfaced, and gains
verified pass@32 as a required companion; and NEG-3's ordering disclosure is restated against the
register's X-031 and X-047, one of which turned out to cover it only partly.

<a id="neg-0"></a>
## NEG-0 · X-033 · The in-loop `[perturb]` table — prerequisite for NEG-1

**Register: X-033, `CODE NONE`.** Designed against `p16/pad-lr`; nothing built.

NEG-2 avoids a training-loop change by relaunching between perturbations. That is right for four
fires and wrong for seven: NEG-1 is a single 200-epoch run, and stitching it out of eight run ids with
a manual seed between each is fragile, splits the in-loop held-out curve across ten artifacts, and
puts seven chances to mistype a step number in the path of a 3.2-day run.

**Shape.** `scmd/train/perturbspec.py`, an exact sibling of `scmd/train/evalspec.py`: a frozen
`PerturbSpec`, a `PERTURB_KEYS` tuple so `RunSpec`'s exact-schema check cannot drift from it, a
`from_mapping` that refuses unknown keys, and `due(step)`. Wired as `Runner._maybe_perturb()` beside
`_maybe_eval()`. Keys: `enabled`, `spec`, `every_steps`, `start_step`, `stop_step`, `at_step_zero`,
`ema`, `reset_optimizer`, `on_error`.

**Six decisions, each with a reason and none of them free.**

1. **`due()` is `(step - start_step) % every_steps`**, not `step % every_steps`, so a branch from an
   arbitrary step cannot land off-phase. **And it must say what it does at `step == 0`**, because
   `EvalSpec.due` (`scmd/train/evalspec.py:83-88`) special-cases that step *before* the modulus and
   returns `at_step_zero`. A `start_step` variant inherits an ordering question the sibling does not
   have: with `start_step = 0` the two rules agree, with any other value they do not. Decide it in
   the spec, not in the reader's head.
2. **`at_step_zero` defaults FALSE**, the opposite of `EvalSpec`. Negating a random initialisation is
   a reseed, not a perturbation — stage 0 measures `enc0-att-q` at 0.021 there against 1.038 trained.
3. **`[perturb]` must enter `TrainConfig.resolved()`, and must be omitted at its default.**
   `RunSpec` deliberately keeps `[eval]` out of the checkpoint's config because "an eval changes no
   weight"; that reason is exactly false of a perturbation, and resuming a perturbed run under a
   silently absent `[perturb]` would make one loss curve describe two experiments. The
   omit-at-default mechanism already exists and is proven twice (`objective`,
   `schedule_total_steps`), so every pre-existing checkpoint still resumes.
4. **A failed perturbation kills the run by default** (`on_error = "refuse"`). `_maybe_eval` drops a
   failed evaluator and carries on, because losing a diagnostic costs a curve; losing the
   *intervention* produces a control wearing the arm's name, which is unrecoverable after the fact.
5. **`[perturb]` is EXCLUDED from `MATCHED_FIELDS` and recorded instead.** The contrast is with
   `ptr_aux_weight`, which S30 *added* to that tuple precisely so an objective knob could not differ
   silently between two arms of a pair. A perturbation spec is the opposite case: it is the
   manipulated variable, so requiring it to match would refuse the experiment. But the consequence
   must be stated, because it is a real blind spot — `MATCHED_FIELDS` (`scmd/train/run.py:216`)
   would certify NEG-1's two arms as matched with an empty diff while one of them is being
   perturbed. It also contains **no schedule keys**, so a run whose arms disagreed on
   `schedule_shape` or `schedule_total_steps` would pass the same check. Whatever NEG-1 chooses,
   the queue note asserts the schedule for both arms and the fire log carries the spec.
6. **`reset_optimizer` has stated semantics, not implied ones.** It is the key that decides what a
   fire *is*, and the repo has no precedent to copy: `negate_ckpt.py` offers only whole-state
   carry-or-drop, and nothing anywhere WRITES a moment tensor. The reader that already exists is
   `scmd/eval/graddiag.py`'s `adam_state_from_checkpoint()`, which loads `opt/<idx>/exp_avg` and
   `opt/<idx>/exp_avg_sq` and maps them onto parameters through `loop.param_groups`' ordering —
   any writer must reuse that mapping rather than re-deriving it, because the groups are built by
   module type and tensor rank and an empty group is dropped, so an index is not a name. The spec
   must say, per allowed value, what happens to each of the two moment tensors on the negated
   slices and on every other slice.
7. **The fire's position inside a step is pinned — validated 2026-09-21 against `Runner.fit`.** The
   loop body is `run_step` → *non-finite `continue`* → log → `_maybe_eval` → checkpoint. The fire goes
   **after `_maybe_eval` and before the checkpoint**, at the end of a *completed* step, and that one
   position settles two hazards at once. It is after the `continue`, so a non-finite retry of step
   *s* never reaches it and the step cannot fire twice — **the involution trap is prevented by
   placement**, and the last-fired memo becomes a defence rather than the fix. And it is before the
   checkpoint, so the checkpoint at a fire step holds the *post*-fire state: resume never re-runs a
   step's hooks, so it neither re-fires nor — which is the hazard nobody had written down — **loses**
   the fire. Firing *after* the checkpoint would lose the fire silently on any crash before the next
   checkpoint, because the resumed state would be pre-fire and nothing would fire it again. Two
   consequences to carry: the in-loop point at a fire step is **pre**-fire, and the offline score of
   that step's checkpoint is **post**-fire, which measures C1's jump in the training regime at every
   fire for free.

**Three hazards, one of which is resolved and two of which are the work.**

- **`torch.compile` is a non-issue, and the reason is load-bearing.** `scmd/model/scmd.py`'s
  `compile_model()` does not wrap the module — it reassigns `model.encode` and `model.decode` and
  returns the same `Scmd`. So `named_parameters()` is unprefixed, `state_dict()` is byte-identical
  to an uncompiled run, and `apply_` addresses the real tensors. Dynamo guards on tensor metadata,
  not values. The rule that must hold is **in-place `neg_()`, never `p.data = -p.data`**: under
  `reduce-overhead` (CUDA graph trees) parameters are static inputs keyed by address, and a
  reassignment would replay against the old buffer. `test_model_negate.py` asserts `data_ptr()` is
  unchanged across a flip.
- **`[S11]` bitwise resume does not reach `Runner`.** `scmd/train/cli.py`'s `_LOOP_SCRIPT` builds a
  `Trainer` and calls `trainer.fit()`; `Runner.fit` is never executed by `resume_bitwise()`. The fix
  is to split the mutation from the cadence — `scmd/train/perturb.py:fire(trainer, pspec, slices)`
  holds all three mutations and no policy — and to add a **new adopted row
  `train.resume_bitwise_perturb` beside the existing one**, never over it, with the half-split
  straddling a firing step.
- **The involution trap, which is the subtlest defect in the design.** `Runner.fit` does `continue`
  on a non-finite step *without incrementing `trainer.step`*. Without a `_perturb_last` memo, a
  non-finite step landing on a firing step re-enters at the same step, fires a second time, and —
  negation being an involution — **silently cancels the perturbation**. The arm runs as the control
  and its event log says otherwise.

**Recording.** A `weight_negation` event per fire through `self.handle`: step, epoch, fire index,
arm, `Report.as_dict()`, `Verdict.as_dict()`, the EMA and optimizer modes, and the LR at the fire.
A perturbation invisible to the record is indistinguishable from one that did not fire.

---

<a id="neg-1"></a>
## NEG-1 · X-034 · SCMD, 200 epochs, periodic negation vs a matched control

**Register: X-034, `CODE NONE` — blocked on X-033.** The maintainer's priority, set 2026-09-19.

> **VALIDATED AND PRE-REGISTERED 2026-09-21 — `tests/fixtures/neg1_prereg.json` binds, and it
> supersedes every "open choice" further down this section.** Requested by the maintainer:
> *"Validate the HP choices, register experiments."* Each value below was checked against a
> measurement already in the repo, and `tests/unit/test_neg1_prereg.py` re-derives each one from
> the real config and the real `LrSchedule`, so the pre-registration cannot drift from the run.
>
> | HP | pinned | validated by |
> |---|---|---|
> | base | `configs/pilot40m-tuned.toml` (β₂ 0.999), control `configs/pilot40m-neg1-ctl.toml` | the only base measured to overfit — `doc/lr-review-2026-09-20.md` §6: epoch 50 beats epoch 100 at z = 34.2, where the β₂ 0.95 control improves (z = −18.9) |
> | schedule | WSD, `decay_frac` 0.2, linear | printed from `LrSchedule` over 527,600 steps: cosine-200 puts the fires at 0.98× … 0.12× peak, cosine-100-then-floor parks five at 0.10×, WSD puts every fire at exactly peak |
> | fires | 7, at epochs 20, 40, … 140 | WSD's cooldown begins at step 422,081 = epoch 160.000; a fire at 160 gets zero recovery epochs at peak and one at 180 lands at 0.55× |
> | `reset_optimizer` | `false` | pre-clip gradient norm on the tuned run is 0.135 → 0.25 against a clip of 1.0, so a clip-bound post-fire gradient gives at most ~7.4× → 4.0× the usual step, decaying over the ~1,000-step β₂ horizon — inside P17's no-catapult regime (m ≤ 10) measured on this same run. A reset would give *every* parameter a ~sign(g) step instead |
> | `ema` | flip | EMA horizon 1,000 steps, fire spacing 52,760 |
> | position | after `_maybe_eval`, before the checkpoint | NEG-0 decision 7 — exactly-once under both resume and non-finite retry |
> | seeds | 0 and 1 (`--set seed=1`) | maintainer, 2026-09-20 |
> | scoring | offline under the **control** config at seed 0: design `6400b145b6c84fa5` | `heldout_design` takes `run_seed` from the config, so forwarding the seed would give each seed its own design; this design is the one that measured the base's turn, so every NEG-1 point joins that curve |
>
> **The decision key changed, before any run, and this is why.** It was the late-window slope. Under
> WSD the last 40 epochs are the cooldown, where held-out loss falls from annealing in both arms,
> so a slope there measures the cooldown and not overfitting — a rule reading a quantity that is
> not valid under the configuration it was written for (`experiment-spec` rule 2). The key is now
> the paired Δ at the **final** checkpoint, after an unperturbed 40-epoch cooldown identical in both
> arms, promoted only if negative on both seeds; the recovered pre-fire points carry the
> stable-phase trend as a companion. **And the read is refused** if the control fails to turn — its
> in-loop slope over epochs 144–160 must be positive at t ≥ 3 on both seeds — because then there is
> nothing to regularise.
>
> **Cost, re-derived:** 4 × 77.2 h training ≈ 12.9 GPU-days, plus 15 offline checkpoints × 4 runs ×
> ~9.3 min ≈ 9.3 GPU-hours, **≈ 13.3 GPU-days**; `timeout_s` 417,000 per training job.

**The question.** C2 says masked diffusion tolerates ~100 epochs of repeated data. Does periodic
weight negation keep epochs useful *past* that — and does it improve the best held-out loss the
model reaches, not merely the last?

**Why this is the right target rather than the AR arm.** It is SCMD quality that the project is
about, and the overfitting it would mitigate is measured on both tiers:

| | held-out minimum | at epoch 100 | population | source |
|---|---|---|---|---|
| pilot-40M SCMD | 0.223555 @ ep 88 | 0.225133 (+0.71%) | union | `doc/heldout-curves.md` |
| main-150M SCMD | 0.176714 @ **ep 67** | 0.185782 | **`file` split** | `ceiling_v1/heldout-s29.json` |
| main-150M SCMD | 0.260328 @ **ep 70** | 0.271729 | union | same artifact, 80 checkpoints |

The pilot's late-window slope is **positive and significant** (+1.2447e-04/epoch, t = +12.86) while
its training loss still falls (−6.5877e-04/epoch, t = −24.38). Main-150M turns **earlier** — near
epoch 67–70 on every population — and gives back more by epoch 100. (The two main-150M rows are the
same run read on two populations, and the `file` pair is the one `5114d74` paired against pass@32;
main's steps/epoch is 2,644, not the pilot's 2,638.)
**Continuing is already measured to buy nothing**, so the only way more compute helps is if it
changes basin — which is what a regulariser is for.

**Held-out loss is a legitimate ranking key here, and that is new.** Commit `5114d74`
(2026-09-18) paired held-out loss against verified pass@32 over seven main-150M checkpoints:
**r = −0.928** over all seven, −0.891 over the five converged, slope **−1.730 pass@32 per nat** in
the converged regime. The terminal checkpoint is worse than epoch 67 on *both* metrics, so the
overfitting turn appears in each independently. Before this, ranking a regulariser on loss was a
pragmatic choice; it is now a supported one.

**Arms.** Two conditions × **two seeds** = four runs, matched in every field but one:

| run | seed | `[perturb]` | everything else |
|---|---|---|---|
| `neg1-ctl-s1` | a | `enabled = false` | identical |
| `neg1-ctl-s2` | b | `enabled = false` | identical |
| `neg1-negX-s1` | a | `enabled = true`, `spec = "enc0-ff-f1"`, cadence below | identical |
| `neg1-negX-s2` | b | `enabled = true`, `spec = "enc0-ff-f1"`, cadence below | identical |

A seed pairs a control with an arm: the two members of a pair share data order and corruption
draws, so `paired()`'s common-random-numbers design applies within a pair and the realised
`pairing_gain` on comparable work is ≈9.8×. **Do not pair across seeds.** If the four runs are
split across hosts, seed is confounded with card and that must be disclosed in the record, as
`[S37]` does (`screen_one_seed_per_card`) and as P17 Phase 1's honest-bounds list does in those
words. Four sequential runs on node1 avoid the confound entirely and are the default.

**Cadence — pre-register before launching.** *(Superseded 2026-09-21: `stop_step = 369320`, seven
fires at epochs 20 … 140 — see the validated block above.)* Proposed: `every_steps = 52760` (20 epochs),
`start_step = 52760`, giving **9 fires** at epochs 20, 40, … 180. `enc0-ff-f1` is the primary site
(single site, no maximal element, so Thm 3's hypothesis holds up to the ReLU-like conjecture; and
`gelu(−z) = gelu(z) − z` makes its effect exactly `ffn(x) − f2(f1 x)`).

**HOW THE SITE WAS CHOSEN, disclosed rather than implied.** `enc0-ff-f1` was selected on the
**algebra** — the closed form above, single site, Thm 3's hypothesis intact — with stage 0's logit
displacement as corroboration. Stage 0 measures relative L2 of the logits at fixed weights, which
is condition C1 at a point, not the quantity this experiment is about. **Stage 1 (`c1`, ~1 GPU-hour)
ranks the arms on the held-out loss jump each causes, and it has never been run**; per the
maintainer's decision of 2026-09-20 it is explicitly *not* a prerequisite. On the SCMD column alone
`enc0-ff-f1` ranks **sixth of the eight** distinct non-identity arms (fourth of six once the two
declared weak/negative controls are set aside), so the record should not later claim the site was
chosen by measurement. `doc/negation-restart.md` §2 carries the ordering.

**The two knobs that decide what a fire IS, pinned here because they were previously unstated.**

| key | value | why |
|---|---|---|
| `ema` | flip the shadow on the negated slices | `EMA(−w) = −EMA(w)` on a coordinate subset, so the average stays one average in one sign frame. Leaving it unflipped drives the shadow through ~zero 693 steps later, and the evaluation reads the EMA — that deletes the measurement rather than degrading it |
| `reset_optimizer` | `false` — carry both moments | Resetting at a fire is a *second* intervention, and a different one at every fire since the LR differs; it would also destroy the property that makes the control a control. Carried is the `khalil2025not` recipe (it fine-tunes) and the branch gate's measured behaviour |

**And `reset_optimizer = false` is a disclosed limitation, not a clean choice.** Carrying `exp_avg`
across a sign flip leaves a momentum direction accumulated at a point the perturbation was chosen
to be far from, so the first `≈1/(1−β₁)` updates after each fire are dominated by it. Negating it
instead is not the fix — the mirror argument needs the loss to be odd in those coordinates and GELU
is not. Seven fires, seven transients in the arm and none in the control. Read the arm's update-norm
column across a firing step against the control's at the same step; that prices it, and it is
report-only.

**THE LR SCHEDULE IS A FIRST-ORDER CONFOUND AND MUST BE CHOSEN DELIBERATELY — AND THE FINDING
THIS SECTION USED TO ARGUE FROM HAS BEEN WITHDRAWN.** Until 2026-09-20 this paragraph cited
`doc/p17-lr-schedule.md` for *"the shipped 100-epoch cosine passes through the measured LR optimum
at epoch ~83"* and *"holding η at 0.3× buys +0.013426 nats at epoch 49 (58.4 SE)"*. **Neither
statement is available.** That page does not exist on this branch, and on `p16/pad-lr` — the branch
this one was cut from — commit `615f398` replaced it with *"The learning-rate finding is
WITHDRAWN … an artifact of scoring raw weights."* Re-scored with the EMA, the gain of `m = 0.3`
over `m = 1` is **−0.000783 (SE 1.30e-4)** — negative — and the **EMA minimum sits at the shipped
learning rate**, with only the *raw* minimum at 0.3×. The withdrawal commit is not an ancestor of
this branch, which is how the stale quote survived. The mechanism is worth more than the number:
**the finding died by being scored on raw weights rather than on the EMA**, and NEG-1 evaluates the
EMA.

So the schedule is still a first-order confound and still must be chosen deliberately — but no
option may now be argued for on the ground that the shipped schedule overshoots a measured optimum,
because under the scoring this experiment uses it does not. Three options, and none is a default —
*(decided 2026-09-21: WSD, by validation — see the block at the head of this section)*:

- **A 200-epoch cosine** keeps η high for twice as long. The old objection to it — that this spends
  the whole run on the wrong side of a measured optimum — **is withdrawn with the finding**. What
  remains against it is only that it changes two things at once relative to every previous SCMD
  run, the horizon and the shape.
- **A 100-epoch-shaped cosine run for 200 epochs** (`optim.schedule_total_steps = 263800`,
  `run.epochs = 200`) puts epochs 100–200 at the 3e-5 floor. A negation at epoch 120 would then have
  to recover at 0.18× the optimal rate, and a perturbation that cannot recover is not a regulariser.
- **WSD** (`optim.schedule_shape = "wsd"` with `decay_frac` / `decay_shape`, implemented at
  `scmd/train/loop.py:217`). This is the literature's choice for exactly this regime —
  `chen2026augmentation` runs 150M × 75M tokens × 100 epochs under WSD and gives the reason
  (a stable-phase checkpoint reusable across decay restarts) — and it is the only one of the three
  that keeps η at a *chosen* constant through the perturbed stretch instead of sweeping it in one
  direction or parking it below. **It was "recommended" here on the strength of the withdrawn
  finding; that word is now removed.** What survives is a real argument from the nearest comparator
  in the library and from the shape of the intervention — a perturbation that must recover wants a
  stationary η, not one that differs at every fire — and the maintainer chooses.

Mechanism check, kept because it is independently true and does not depend on the withdrawn page:
`schedule_total_steps` **is** wired
— `scmd/train/loop.py:434`, `schedule_steps = schedule_total_steps or total_steps` — and is omitted
from `resolved()` at its default so every existing checkpoint still resumes. What is true is that
**no shipped config sets it non-zero**, and that like `dropout_dec` it must be *declared* in the
TOML before `--set` will touch it (`apply_overrides(strict=True)` refuses to create a key;
`configs/pilot40m-screen.toml:70` declares it at 0 for this reason). NEG-1's config must declare
`schedule_total_steps`, `schedule_shape`, `decay_frac` and `decay_shape` even where it leaves them
at their defaults.

**Whichever is chosen, both arms use it, and the choice goes in the queue file's note before
launch.** There is also a hypothesis-level tension worth stating: a periodic perturbation
re-injects effective learning, which is the opposite direction from P17's result that lowering η
helps — though that P17 result is now withdrawn, so the tension is weaker than it reads. It does
not vanish: re-injecting effective learning is still a mechanism that an LR change could imitate.
If negation works, the first alternative explanation to exclude is that it is a clumsy LR
schedule, and the cheapest way to exclude it is that **both arms share one schedule and one seed
pairing**, so any LR effect is common and cancels in the paired delta.

**Cost — RE-PRICED 2026-09-21, from 11.2 to ≈12.9 GPU-days.** 527,600 steps per run. The earlier
figure came from the S17 SCMD arm's 33.67 h per 263,800 steps [m], and that run had **no in-loop
eval**. NEG-1 scores one held-out point per epoch, and `.claude/skills/experiment-spec/SKILL.md`
rule 6 prices from a measured wall clock *of that kind of run*: `s37-tuned-pilot` covered the same
263,800 steps in **38.60 h** on node1 with the per-epoch eval on. So **≈ 77 h ≈ 3.2 days per
200-epoch run, ≈ 12.9 GPU-days for four**, before any fault margin (S17 lost 3.9 h of wall to one
Xid 79). Set each job's `timeout_s` from 77 h with margin, never from ms/step — P17 Phase 0k died
at its timeout with its decision arm unwritten (X-043). At one checkpoint per two epochs that is 100 × 940 MB = **94 GB per run**,
**376 GB for the four**, against 47 TB free on node1. The runs cannot co-reside on the card and go
sequentially. **Two seeds is the minimum, not the ambition:** `config/gates.toml` leaves
`n_seeds_min` unpinned on purpose, with two pre-registration documents disagreeing (2 per arm
against ≥3) and the file's own comment that pinning it there *"would settle a maintainer's budget
question by typing"*. This section takes `[S30]`'s two-seed minimum. A third seed stays the maintainer's
call — and it is **not** a call to be made after seeing the first result, which is WR-20's move.

**Checkpoint policy, named because forgetting it is what destroyed the last curve.** `ckpt` takes
`every_steps = 5276` (two epochs), `retain = 100`, `pin_first = 100` — the four-fold extension of
`configs/pilot40m-round.toml`'s policy and its reasoning verbatim: `retain` is a sliding window, so
the shipped `retain = 16` keeps the first and last sixteen epochs and deletes everything between,
which is exactly what left the S17 SCMD held-out curve with a 69-epoch hole and made its minimum
unobservable. NEG-1's read is a statistic over epochs; it cannot be computed on checkpoints that
were deleted.

**Measurement.** `[eval]` on at one scoring per epoch gives 200 in-loop points per run (design
pinned at `epoch = 0`, `limit = 2048` — internally comparable across runs, and **not** joinable to
any offline curve). Offline `heldout_loss.py` over the retained checkpoints gives the
full-population design for every key above. Three requirements that are not optional:

- **Every key is scored on the EMA**, and the record says so per point. The P17 learning-rate
  finding was withdrawn for being a raw-weights artifact; a design that does not state its scoring
  object is one commit from repeating that.
- **One `design_sha` across all four runs**, asserted before a number is read. The in-loop and the
  offline curves are different designs and must never share an axis.
- *(Superseded 2026-09-21: the offline pass is 15 pinned checkpoints per run — seven recovered
  pre-fire, seven post-fire, one final — ≈ 9.3 GPU-hours at ~9.3 min each, where every retained
  checkpoint would have been ~62. The in-loop curve carries the full shape.)* **The offline pass
  covers every retained checkpoint of every run**, not a sample — key 1 is a
  slope and key 4 is admissible only if the curve exists for every arm.

**THE BASE CONFIG WAS AN OPEN PRE-LAUNCH DECISION — added 2026-09-21, and DECIDED the same day by
validation: the tuned base (see the block at the head of this section). Kept because the reasoning
is the evidence.** This
section was written on `configs/pilot40m-round.toml` (`config_hash` `5b1b6b1b79ec881f`), which
inherits β₂ = 0.95. `doc/lr-review-2026-09-20.md` §6 has since measured, on one paired EMA design
(`6400b145b6c84fa5`, 24,029 rows), that the β₂ = 0.95 control **improves** across its second half —
epoch 50 is worse than epoch 100 at z = −18.9 — while `configs/pilot40m-tuned.toml`
(`a14b2ca0cb05cf39`, β₂ = 0.999) **turns at epoch 49** and gives the gain back, epoch 50 better than
epoch 100 at z = 34.2. So:

- **On the β₂ = 0.95 base** there may be no late turn inside 100 epochs for a regulariser to act on.
  `doc/heldout-curves.md`'s +0.71% on the S17 arm is the only evidence of one on that lineage, it
  was read across a 69-epoch hole, and it is a different run on a different design. The 200-epoch
  horizon is what gives this base a chance to turn at all — and a null here would say as much about
  the base as about negation.
- **On the tuned base** the turn is large, early and measured, but the fire schedule changes
  meaning: fires at epochs 20 and 40 land *before* the turn and the rest after it. And the campaign
  then asks the schedule round's question (X-029, X-031, X-032, all on this base), so whichever runs
  second is read against the first.

Neither is a default and this document does not choose. Whichever is chosen, the NEG-1 config
**includes** it rather than editing it — a base's `config_hash` is the provenance of every run
launched from it and `--resume` checks it; `pilot40m-tuned.toml`'s re-resolves byte-identical to
`s37-tuned-pilot`'s store row — and declares the keys below.

**Config.** Include the chosen base (either one already carries the two-epoch checkpoint cadence and
the in-loop `[eval]` block); never edit `pilot40m.toml`, whose `config_hash` is the finished R4
arms' provenance. Declare
`schedule_total_steps`, `schedule_shape`, `decay_frac`, `decay_shape` and the whole `[perturb]`
table **even where they stay at their defaults** — `apply_overrides(strict=True)` refuses to create
a key that the TOML has not got, so an undeclared key cannot be reached by `--set` and the failure
lands at launch rather than at review. `run.epochs = 200`.

**PRE-REGISTERED READ — rewritten 2026-09-20, and the old one is stated so the change is visible.**
This section previously read *"`min_e loss(neg1-negX) < min_e loss(neg1-ctl)` → the result"*. That
statistic is withdrawn for three reasons, each of which is already settled elsewhere in this repo.

1. **The project has pre-registered a refusal of best-epoch selection.** `[S34.promotion]`:
   *"EVERY ARM DRAWS AT ITS FINAL CHECKPOINT … **Not the held-out-loss-best epoch** … a per-arm
   best-epoch rule picks the metric first and the winner second, which is the move WR-20 refuses."*
   It also names the only admissible companion form, which this section now uses.
2. **The resolution is not there.** `doc/heldout-curves.md` says of the very minimum this section was
   built on: *"the honest statement is not 'the minimum is at epoch 88'; it is the minimum lies
   somewhere in the 69-epoch hole."* The gap between that best and its neighbour is 5.4e-05,
   against a measured three-seed control spread of ~2.5e-03 and a single pass's unpaired standard
   error of ~1.3e-02 — the argmin is being read one to two orders of magnitude below the
   instrument.
3. **An argmin is biased toward whichever arm is noisier.** The minimum of ~100 near-tied noisy
   points sits below the true level by an amount that grows with the arm's variance, and the
   negation arm carries seven injected recovery transients the control does not. That bias points
   at "the result" for free.

**The decision key.** *(Superseded 2026-09-21 by the validated block at the head of this
section: under WSD the final-checkpoint Δ is the decision key and the late-window slope is dropped,
because the last 40 epochs are the cooldown. The table below is kept as the design at the time.)*
Δ is the arm-minus-control paired difference within a seed, on held-out loss,
**scored on the EMA** — the object the run deploys and the object whose absence retired the P17 LR
finding. Both members of a pair are scored under one `design_sha`, offline, full population.

| # | quantity | role |
|---|---|---|
| 1 | the **late-window slope** of each run's held-out curve, and the arm/control **slope ratio** | **primary.** `trend()` already computes it with `se`/`t`/`r2`, and a slope over 16 evenly spaced epochs divides the noise by 18.4, so it resolves where no single pair does. `obs_c2_ratio` already reduces C2 to exactly this ratio of two late-window slopes — which is this experiment's own question, so the instrument is reused rather than invented |
| 2 | Δ at the **final** checkpoint | **fixed-step key**, honouring `[S34.promotion]`'s draw-at-final rule. One pre-registered step, chosen before any number exists |
| 3 | the paired per-epoch Δ curve with `se_delta` and `pairing_gain` | report-only. `paired()`'s common random numbers are what make a small Δ readable at all |
| 4 | raw `min_e` for every run, and the epoch it falls at | report-only companion, admissible **only** in the form `[S34.promotion]` permits: computed for every arm under one `design_sha`, reported *beside* key 2 and never replacing it |
| 5 | the between-seed spread of each condition | report-only, and it is the floor the others are read against |
| 6 | held-out-complement **pass@32** on every run's final checkpoint, the ambient floor printed beside it | required companion — loss is the key here and not the headline, and `doc/ceiling-review-2026-09.md` §3.4 records a loss gain costing proofs three times over. The schedule round binds the same caveat on every one of its arms |

**The promotion rule is `[S30]`'s, reused unchanged: the sign of Δ must agree across BOTH seeds.**
Not "beats by X" — sign agreement is the only screen selection rule this project has used, and a
margin chosen now on quantities nobody has measured at 200 epochs would be a number typed rather
than measured. The one bound that does apply is `plan/P14-tuning/objective.md`'s: **a Δ smaller than
the measured seed-noise floor is not a ranking — it is reported as "unresolved at this budget"**,
and key 5 is what measures that floor. There is no three-seed control at 200 epochs anywhere in the
repo, so the floor is measured *by this experiment*, from its own two control runs, and read before
the arms are.

| observation | reading |
|---|---|
| slope ratio < 1 and Δ sign agrees on both seeds | **the result** — negation flattens the late-window degradation. The `chen2026augmentation` result, in parameter space |
| Δ at the final checkpoint negative, sign agreeing, slopes unseparated | negation helps at the end without changing the trajectory's shape. Report both; the second is the weaker claim |
| arm is flatter but its final level is worse | the measured trade that paper reports; report the exchange rate, do not call it a win |
| signs disagree across seeds | **no promotion**, by `[S30]`'s rule, whatever either seed shows alone |
| Δ below the measured seed-noise floor | **unresolved at this budget** — not a null. Record the floor, the cadence and the site |

**What this experiment cannot answer.** Whether negation beats a *tuned* regulariser — that is
NEG-3 — and whether the loss gain converts to proofs. The `−1.730 pass@32 per nat` slope makes the
latter a prediction with a number rather than a hope; the verified pass@32 on all **four** terminal
checkpoints is now companion 6 above rather than a later campaign, so the experiment reports it
even though it cannot decide on it.

---

<a id="neg-2"></a>
## NEG-2 · X-035 · AR branch, four arms at epoch 8

**Register: X-035, `CODE READY`, queued, and DEFERRED by the maintainer, 2026-09-19** — "I am interested mostly in
SCMD quality. The comparison to AR can be deferred."

Everything for it exists: `configs/ar40m-neg-branch.toml`, the 22-job
`plan/queue/2026-09-18-node1-negation-regulariser.toml` (validates clean,
`scmd.pm.supervisor check`, exit 0), and the bitwise gate above. **Nothing has trained.** It is kept
because it is the cheapest place the phenomenon is large, and because its control is nearly free.

Four arms fork `s17-pilot40m-ar@21104` — epoch 8, the AR arm's measured held-out minimum — and run to
epoch 16: `ar-e8-ctl`, `ar-e8-neg` (negate `enc0-ff-f1` every 2 epochs), `ar-e8-wd08`,
`ar-e8-drop01`. **~11 GPU-hours total.** The AR arm turns at epoch 8 and ends **+108.5%** above its
minimum at 317× its training loss, and it kept a checkpoint at *every* epoch 1–72, with epochs 1–16
already scored under design sha `1a178540…`.

Two constraints that survive the deferral and must be re-read before it is ever started:

- **node1 only.** `plan/queue/2026-09-07-ws4090-corpus-contrast.toml`: *"two arms trained on
  different cards differ by arm AND by card"*. The source checkpoint was written on node1 under
  torch 2.10.0+cu128 and node1 is still an RTX 4090 on 2.10.0+cu128 — checked 2026-09-18. A borrowed
  card voids the pairing.
- **Score with `--config configs/ar40m.toml --epoch 99 --limit 0`** and assert the design sha before
  reading a number. `--epoch` defaults to "the run's last epoch", which for a 16-epoch branch is a
  different design and a curve that looks joinable and is not.

**If NEG-1 shows an effect, NEG-2 is what says whether it is about the objective or about
overfitting in general.** That is also its risk: if a cheap regulariser rescues the AR arm, C2's
measured margin (useful epochs ≥85 vs 8, degradation rates 14.7× apart) is partly an artifact of the
AR arm being unregularised — which `xu2026dataconstrained` already claims in print.

---

<a id="neg-3"></a>
## NEG-3 · (X-047, X-031) · The regularisation comparators

**Register: no row of its own.** Weight decay 0.8 is **X-047**; dropout 0.1 is **X-031**, but only
partly — that arm is constant dropout, not late-introduced (see the disclosure at the end of this
section). Both rows name the overlap. They run at **100 epochs on `configs/pilot40m-tuned.toml`**; this
section asked for NEG-1's 200-epoch horizon on NEG-1's base, and that difference is recorded rather
than resolved.

Two arms that are one `--set` each and that the literature says should work:

- **`optim.weight_decay = 0.8`.** `kim2026infinitecompute` tunes the optimum to 0.8 at 150M and 1.6
  at 300M against SCMD's shipped **0.1**; the optimum *rises* with parameter count, so at 47M the
  bracket 0.4/0.8/1.6 straddles it rather than assuming it. `xu2026dataconstrained`: tuned weight
  decay takes AR loss 3.88 → 3.42 and *"the previously reported AR–dLLM gap is largely explained by
  insufficient AR regularization"*. `[S37]` swept lr, warmup, β2, dropout, `p_tac` and
  `ptr_aux_weight` — and not weight decay.
- **`optim.dropout_dec = 0.1`, introduced mid-run.** `xue2023repeat`'s own schedule: dropout off for
  the first ~6% of steps, then on. `[S37]` tested **constant** dropout at 8 epochs (0.1 mixed, 0.2
  worse on all three seeds) and its own note calls that "a lead against dropout, not a verdict" —
  the late-introduction schedule is untested here.

**`dropout_dec` is an optional `[optim]` key and must be DECLARED in the TOML at 0.0 before
`--set optim.dropout_dec=0.1` will resolve** — `apply_overrides(strict=True)` refuses to create a
key the config has not got. `configs/ar40m-neg-branch.toml` declares it for this reason; any new
config for NEG-3 must too. Found by dry-running the arm, which is the only reason it was not a
03:00 failure inside an 11-hour queue.

**Why it matters to the negation result.** A negation arm read against a `wd = 0.1` control
reproduces, on this corpus, the exact confound `xu2026dataconstrained` was written to expose. If
either comparator matches or beats negation, the programme is answered cheaply and the right next
move is a weight-decay sweep, not more perturbation work.

**DISCLOSED LIMITATION OF THE PROGRAMME'S ORDERING — recorded 2026-09-20, restated 2026-09-21
against the register this section merged into.** The paragraph above says a comparator matching
negation answers the programme cheaply, and the maintainer chose on 2026-09-20 to leave the order
as it stood rather than fold the comparators into NEG-1. The merge changed the facts under that
decision, and they are stated here rather than re-decided:

- **Weight decay is X-047**, `CODE READY` and *unscheduled*, and its own row names the harder
  block: `MATCHED_FIELDS` forbids varying `weight_decay` between the arms of a matched pair, so a
  correct result on this axis may not be adoptable without a pre-registration change. So NEG-1 will
  still read against the shipped 0.1 — `xu2026dataconstrained`'s confound, unchanged.
- **Dropout is only partly X-031.** That arm is queued on node1 in the schedule round, so it will
  very likely run *before* NEG-1 — but it is **constant** dropout from step 0 at 100 epochs on the
  β₂ = 0.999 base, and this section wanted it **introduced late**, `xue2023repeat`'s schedule, at
  NEG-1's horizon. No dropout-schedule knob exists anywhere in `scmd/`; the late form is reachable
  only by branching from a checkpoint with `--set optim.dropout_dec`, which is what X-035's
  `ar-e8-drop01` does on the AR arm. **That residue has no row.** Registering it would need a
  design choice this section does not make — the branch step and the base — so it is recorded as
  the gap, not filed as a proposal.

What it costs is unchanged: if NEG-1 separates against a 0.1-weight-decay control, "negation is a
regulariser" and "negation beats the regularisers we should have been using" are not
distinguishable from NEG-1 alone. Folding the two comparators into NEG-1 as arms 3 and 4 remains
available to anyone re-planning this campaign before it launches — at the cost of the
`MATCHED_FIELDS` permission for the weight-decay arm, which is a pre-registration question and not
a code one.
