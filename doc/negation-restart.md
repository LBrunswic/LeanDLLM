# Weight negation as a regulariser — the instrument, and the AR branch experiment

**Status: instruments built and gated; no arm has trained.** Nothing here moves a threshold, emits
an `[m]` figure, or touches `config/gates.toml`.

> **`plan/EXPERIMENTS.md` is the authority for what runs and in what order; this file is the
> design.** Priority set by the maintainer 2026-09-19: **SCMD quality is the target and the
> autoregressive comparison is deferred.** The headline is **NEG-1** — a 200-epoch pilot-40M run
> with several negation perturbations along it, against a matched control — which needs the in-loop
> `[perturb]` table (**NEG-0**) that §5's relaunch design deliberately avoided building. The
> four-arm AR experiment described in §5 is **NEG-2**: built, queued, and deferred. Read
> `plan/EXPERIMENTS.md` before acting on §5.

> **REVISED 2026-09-20 after a review of this design.** The instruments came through the review
> intact — every stage-0 cell re-derives, the three predicted no-ops measure exactly zero, and the
> bitwise fork gate stands. What did not was the *experiment*. Four things changed and each is
> marked in place below: §2's `AR ep100` column is **unsourced** and now says so; §3 gains the
> learning-rate finding's **withdrawal**, because NEG-1's schedule choice was argued from it and
> this file is where that evidence is surveyed; §4 gains *What is not in one sign frame*, which
> states the EMA/`exp_avg` asymmetry this tool has always had and never disclosed; and NEG-1's
> read moved off a raw argmin onto instruments the repo already owns — that part lives in
> `plan/EXPERIMENTS.md`, not here.
> Two maintainer decisions set the frame: **two seeds per arm** (≈11.2 GPU-days), and **no extra
> screening** — stage 1 is not a prerequisite. **§5 is deliberately NOT rewritten**: it is NEG-2's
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
>    since abandoned that shape — see `plan/EXPERIMENTS.md` — because the repo already
>    pre-registers a refusal of best-epoch selection and because the resolution is not there. The
>    critique applies here too. It is recorded, not applied.
> 2. **The optimizer-frame limitation above applies to all four arms**, and the negation arm fires
>    four times, so it carries four such transients and the three comparators carry none.
> 3. **The arms are one seed each.** NEG-1 went to two seeds per arm so that `[S30]`'s
>    sign-agreement rule is available; NEG-2, if it is ever undeferred, cannot invoke that rule as
>    written.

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
trade and `plan/EXPERIMENTS.md`'s NEG-0 builds the in-loop table instead — resolving all three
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
