# EXPERIMENTS — the backlog

**What this file is.** One row per experiment that is *specified but not finished*, with its
question, its arms, its cost, and the read that was pre-registered before it ran. It exists so that
a machine coming free can be pointed at the next thing without re-deriving why, and so that an
experiment's framing cannot drift between the session that designed it and the session that runs it.

**What it may NOT do**, because `plan/plan.md`'s authority table says so: it may not state a
threshold (that is `config/gates.toml`), a stage status (`reports/SCOREBOARD.md`), or an `[m]`
figure of its own (`reports/*.json`). Every number below is quoted from one of those, from a
committed artifact, or is marked as an estimate.

**Status vocabulary, used strictly.** `SPECIFIED` — designed, nothing built. `BUILT` — the tooling
exists and its gates pass; no arm has trained. `QUEUED` — a validated `plan/queue/*.toml` exists.
`RUNNING`. `MEASURED` — arms finished and scored. `DEFERRED` — complete enough to run, and
consciously not running; the row says who deferred it and when.

---

## Index

| id | experiment | status | cost | host | blocked on |
|---|---|---|---|---|---|
| [NEG-0](#neg-0) | in-loop `[perturb]` table + `_maybe_perturb` | SPECIFIED | ~1 day of work | any | — |
| [NEG-1](#neg-1) | **SCMD 200-epoch periodic negation vs control** | SPECIFIED | **~5.6 GPU-days** | node1 | NEG-0 |
| [NEG-2](#neg-2) | AR branch, 4 arms at epoch 8 | **BUILT · QUEUED · DEFERRED** | ~11 GPU-h | node1 only | maintainer, 2026-09-19 |
| [NEG-3](#neg-3) | regularisation comparators (wd 0.8, late dropout) | SPECIFIED | 2 × horizon | node1 | NEG-1's horizon choice |

**Programme priority, set by the maintainer 2026-09-19: SCMD quality is the target.** The
autoregressive comparison is deferred. Weight negation is to be tested thoroughly *as a
regularisation method*, and the headline is a long run — 200 epochs with several perturbations
along the way.

---

## The weight-negation programme

### The hypothesis, and how it differs from the paper it comes from

`khalil2025not` (*NoT: Federated Unlearning via Weight Negation*, CVPR 2025 — Khalil, Brunswic,
Lamghari, Li, Beitollahi, Chen) negates the parameters of one early layer of a converged model and
fine-tunes, for federated **unlearning**. Its framework asks a perturbation to be **strong** (C1,
Thm 2) and **resilient** (C2, Thms 1 and 3 — Jacobian control and layer-wise-optimality
preservation). Every table in it reports a *gap to Retrain, minimised*: the claim is "recovers to
the same optimum, cheaper".

**The programme tests something the paper does not claim and did not measure: that perturb-then-
finetune is a REGULARISER for data-scarce repeated-data training.** SCMD's regime is 100 epochs over
168,807 examples; the question is whether periodic perturbation keeps more of those epochs useful.

> `khalil2025not` is a shorthand here and in `scmd/model/negate.py`. It is deliberately **not** a
> `references/scmd.bib` key: a bib key requires a note file, an archived PDF and a row in the
> whitepaper's Appendix B (`test_refs_library.py`), and this paper substantiates nothing in
> `whitepaper.md`. It earns the entry if an arm lands.

### What the library says — read before proposing a variant

- **Zero entries on re-initialisation as a regulariser.** Swept across 260 bib keys and 260 note
  files: no shrink-and-perturb, no Ash & Adams warm-starting, no plasticity/reset literature, no
  SGDR. The idea is genuinely unsourced, which by this project's rules means a literature pass
  before it can ever be cited in the whitepaper.
- **`chen2026augmentation` is the nearest comparator** — 150M params, 75M tokens, **100 epochs**, and
  augmentation used as the regulariser to "enable productive training for hundreds of epochs on the
  same data". Its trade is the thing to beat: *"stronger corruption buys later overfitting and a
  worse floor"*. This programme is the **parameter-space** counterpart of that **input-space**
  result.
- **`xue2023repeat`** (T5 encoder-decoder, masked LM, repeated data — SCMD's own cell) finds dropout
  is the **one** regulariser that survives multi-epoch degradation, and that introducing it *after a
  few epochs* is comparable-or-better. That is the precedent for a *scheduled* regulariser.
- **`xu2026dataconstrained` / `kim2026infinitecompute`** put tuned weight decay at 0.8 (30× SCMD's
  shipped 0.1, and the one hyperparameter `[S37]`'s twelve-arm screen never swept). See NEG-3.

### What is already measured, and needs no repeating

**Stage 0 — the screen** (`make neg-screen`, 25 s, no card). Artifacts at
`$data_root/data/negation/screen-*.json`. Relative L2 of the logits under each arm:

| arm | exact identity | Thm 3 applies | random init | SCMD @ep100 | AR @ep100 |
|---|---|---|---:|---:|---:|
| `enc0-ff-f1` *(primary)* | no | yes | 1.419 | 1.364 | 1.246 |
| `dec0-ff-f1` | no | yes | 1.122 | 23.789 | 1.290 |
| `enc0-att-kv` ≡ `enc0-att-qv` | no | yes | 1.689 | 2.276 | 1.025 |
| `enc0-att-q` | no | yes | 0.021 | 1.038 | 0.791 |
| `emb-tied` | no | **no** | 1.994 | 6.382 | 2.905 |
| `enc0-att-full` / `-qk` / `-vo` | **yes** | — | **0.000** | **0.000** | **0.000** |

Four things it settled. **(1)** In a bias-free transformer a negation of one attention module is
**two bits** — `flip_logits = (q∈S) XOR (k∈S)`, `flip_values = (v∈S) XOR (o∈S)` — so sixteen subsets
give **four** perturbations, and `{q,k}`, `{v,o}`, `{q,k,v,o}` are **exact no-ops**. "Negate the
attention layer" is the natural reading of the recipe and is a perfect identity. **(2)** Negating
`q` and negating `k` are the *same* perturbation; `negate.signature()` canonicalises. **(3)** A
screen at random init cannot rank arms — `enc0-att-q` moves by 50× more on trained weights.
**(4)** `dec0-ff-f1`'s 23.8× on the SCMD arm does **not** transfer to AR (1.29×); it is not a
property of negation.

**The branch gate** (measured 2026-09-18, node1). `negate_ckpt.py --preserve-step` forks a run
mid-trajectory. With `--no-negate`: **660 of 660 tensors bitwise identical** to the source — 132
model, 132 EMA, 396 optimizer — with `step`, `epoch`, `lr`, `ema_n_updates`, `data_position`, `rng`,
`opt_param_groups` and `opt_scalars` all equal. With `--spec enc0-ff-f1`: **exactly two tensors
move**, the parameter and its EMA shadow.

**Why the shadow moves with the parameters**, since it is the subtlest decision in the programme:
the EMA recursion is affine and negation on a coordinate subset is linear, so `EMA(−w) = −EMA(w)`
exactly there. Flip both and the average stays one average in one sign frame. Flip only the
parameters and the shadow's block becomes `d^n·(+w_old) + (1−d^n)·(−w_new)`, which at decay 0.999
passes through approximately zero around step 693 — and §8.1 evaluates the EMA, so that would not
degrade the measurement, it would delete it for ~1,000 steps either side of every fire.

### Built and available

`scmd/model/negate.py` (algebra, catalogue, `apply_`/`apply_to_tensors_`, `signature`,
`output_delta`) · `tools/measure/negation_probe.py` (`screen`, `c1`) · `tools/measure/negate_ckpt.py`
(restart and branch seeds, six refusals) · `configs/ar40m-neg-branch.toml` ·
`tests/unit/test_model_negate.py` (40) · `tests/unit/test_measure_negate_ckpt.py` (8) · `Makefile`
targets `neg-screen`, `neg-c1`, `neg-seed`, `neg-branch`. Design: `doc/negation-restart.md`.
Branch `neg/regulariser`, off `p16/pad-lr`.

---

<a id="neg-0"></a>
## NEG-0 · The in-loop `[perturb]` table — prerequisite for NEG-1

**Status: SPECIFIED.** Designed against `p16/pad-lr`; nothing built.

NEG-2 avoids a training-loop change by relaunching between perturbations. That is right for four
fires and wrong for nine: NEG-1 is a single 200-epoch run, and stitching it out of ten run ids with
a manual seed between each is fragile, splits the in-loop held-out curve across ten artifacts, and
puts nine chances to mistype a step number in the path of a 2.8-day run.

**Shape.** `scmd/train/perturbspec.py`, an exact sibling of `scmd/train/evalspec.py`: a frozen
`PerturbSpec`, a `PERTURB_KEYS` tuple so `RunSpec`'s exact-schema check cannot drift from it, a
`from_mapping` that refuses unknown keys, and `due(step)`. Wired as `Runner._maybe_perturb()` beside
`_maybe_eval()`. Keys: `enabled`, `spec`, `every_steps`, `start_step`, `stop_step`, `at_step_zero`,
`ema`, `reset_optimizer`, `on_error`.

**Four decisions, each with a reason and none of them free.**

1. **`due()` is `(step - start_step) % every_steps`**, not `step % every_steps`, so a branch from an
   arbitrary step cannot land off-phase.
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
## NEG-1 · SCMD, 200 epochs, periodic negation vs a matched control

**Status: SPECIFIED.** The maintainer's priority, set 2026-09-19. Blocked on NEG-0.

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

**Arms.** Two, matched in every field but one:

| arm | `[perturb]` | everything else |
|---|---|---|
| `neg1-ctl` | `enabled = false` | identical |
| `neg1-negX` | `enabled = true`, `spec = "enc0-ff-f1"`, cadence below | identical |

**Cadence — pre-register before launching.** Proposed: `every_steps = 52760` (20 epochs),
`start_step = 52760`, giving **9 fires** at epochs 20, 40, … 180. `enc0-ff-f1` is the primary site
(single site, no maximal element, so Thm 3's hypothesis holds up to the ReLU-like conjecture; and
`gelu(−z) = gelu(z) − z` makes its effect exactly `ffn(x) − f2(f1 x)`).

**THE LR SCHEDULE IS A FIRST-ORDER CONFOUND AND MUST BE CHOSEN DELIBERATELY.** P17 measured
(`doc/p17-lr-schedule.md`) that the shipped 100-epoch cosine passes through the measured LR optimum
at **epoch ~83** and ends at 0.180× it, and that holding η at 0.3× buys **+0.013426 nats** at epoch
49 (58.4 SE) — half of `[S37]`'s best arm of twelve. Two options and neither is a default:

- **A 200-epoch cosine** keeps η high for twice as long. P17's finding is that the schedule is
  already too long, so this spends the whole run on the wrong side of a measured optimum.
- **A 100-epoch-shaped cosine run for 200 epochs** (`optim.schedule_total_steps = 263800`,
  `run.epochs = 200`) puts epochs 100–200 at the 3e-5 floor. A negation at epoch 120 would then have
  to recover at 0.18× the optimal rate, and a perturbation that cannot recover is not a regulariser.
- **WSD** (`optim.schedule_shape = "wsd"` with `decay_frac` / `decay_shape`, implemented at
  `scmd/train/loop.py:217`). This is the literature's choice for exactly this regime —
  `chen2026augmentation` runs 150M × 75M tokens × 100 epochs under WSD and gives the reason
  (a stable-phase checkpoint reusable across decay restarts) — and it is the only one of the three
  that keeps η at a *chosen* constant through the perturbed stretch instead of sweeping it past the
  measured optimum in one direction or parking it below. **Recommended, and it is a choice, not a
  default.**

Mechanism check, because P17's page reads as if it were missing: `schedule_total_steps` **is** wired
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
helps. If negation works, the first alternative explanation to exclude is that it is a clumsy LR
schedule.

**Cost.** 527,600 steps per arm. The S17 SCMD arm realised 33.67 h of compute for 263,800 steps
[m], so **≈ 67 h ≈ 2.8 days per arm, ≈ 5.6 GPU-days for the pair** — and its wall clock was 37.55 h
for those same 100 epochs because of the Xid 79 fault, so budget ~3.2 days wall per arm. At one
checkpoint per two epochs that is 100 × 940 MB = **94 GB per arm** against 47 TB free on node1.
The two arms cannot co-reside on the card and run sequentially.

**Measurement.** `[eval]` on at one scoring per epoch gives 200 in-loop points per arm (design
pinned at `epoch = 0`, `limit = 2048` — internally comparable across arms, and **not** joinable to
any offline curve). Offline `heldout_loss.py` over the retained checkpoints gives the
full-population design for the headline numbers.

**Pre-registered reads.**

| observation | reading |
|---|---|
| `min_e loss(neg1-negX) < min_e loss(neg1-ctl)` | **the result** — negation improves the best the model reaches, not just where it ends |
| control turns and the arm does not, same minimum | negation extends the useful-epoch count. The `chen2026augmentation` result, in parameter space |
| arm is flatter but its floor is worse | the measured trade that paper reports; report the exchange rate, do not call it a win |
| no separation | negation is not a regulariser at this cadence. Record the cadence and the site, because a null at one is not a null at all |

**What this experiment cannot answer.** Whether negation beats a *tuned* regulariser — that is
NEG-3 — and whether the loss gain converts to proofs. The `−1.730 pass@32 per nat` slope makes the
latter a prediction with a number rather than a hope, but converting it needs a verified pass@32
campaign on the two terminal checkpoints.

---

<a id="neg-2"></a>
## NEG-2 · AR branch, four arms at epoch 8

**Status: BUILT · QUEUED · DEFERRED by the maintainer, 2026-09-19** — "I am interested mostly in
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
## NEG-3 · The regularisation comparators

**Status: SPECIFIED.** Horizon follows NEG-1's.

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
