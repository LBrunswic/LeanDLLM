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
| [NEG-1](#neg-1) | **SCMD 200-epoch periodic negation vs control, 2 seeds/arm** | SPECIFIED | **~11.2 GPU-days** | node1 | NEG-0 |
| [NEG-2](#neg-2) | AR branch, 4 arms at epoch 8 | **BUILT · QUEUED · DEFERRED** | ~11 GPU-h | node1 only | maintainer, 2026-09-19 |
| [NEG-3](#neg-3) | regularisation comparators (wd 0.8, late dropout) | SPECIFIED | 2 × horizon | node1 | NEG-1's horizon choice |

**Programme priority, set by the maintainer 2026-09-19: SCMD quality is the target.** The
autoregressive comparison is deferred. Weight negation is to be tested thoroughly *as a
regularisation method*, and the headline is a long run — 200 epochs with several perturbations
along the way. **Two seeds per arm, decided 2026-09-20**: four runs rather than two, because
`[S30]`'s promotion rule — the sign agreeing across every seed — is the only screen selection rule
this project has ever used, and it is unavailable at one seed.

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

**PROVENANCE, 2026-09-20.** The `random init` and `SCMD @ep100` columns re-derive from the two
committed artifacts, all twelve cells to the printed digit. **The `AR @ep100` column has no
artifact** — a sweep of `/home/maxbrain` and `/data` found none — so it is UNSOURCED, and findings
(3) and (4) rest on it. Re-running it is 25 s and needs no card; per the maintainer it is owed, not
required. `doc/negation-restart.md` §2 carries the detail and the arm-selection consequence.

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
degrade the measurement, it would delete it. The crossing is **693 steps after** a fire, not either
side of one: at the fire itself the shadow still has full magnitude, and it is the approach to
`d^n = 0.5` that destroys it.

**What is NOT in one sign frame, and this file understated it until 2026-09-20.** Adam's moments
are carried across the same flip *unchanged*, and branch mode forces that. `exp_avg_sq` is
sign-invariant and carrying it is right; `exp_avg` is not, and negating it is not the fix either,
because the mirror argument needs the loss to be odd in those coordinates and GELU is not. The
result is a transient of known shape and unknown size after every fire, present in the arm and
absent from the control. `doc/negation-restart.md` §4 carries the full statement and names the
per-step update-norm column as the instrument that prices it.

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

**Cadence — pre-register before launching.** Proposed: `every_steps = 52760` (20 epochs),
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
is not. Nine fires, nine transients in the arm and none in the control. Read the arm's update-norm
column across a firing step against the control's at the same step; that prices it, and it is
report-only.

**THE LR SCHEDULE IS A FIRST-ORDER CONFOUND AND MUST BE CHOSEN DELIBERATELY — AND THE FINDING
THIS ROW USED TO ARGUE FROM HAS BEEN WITHDRAWN.** Until 2026-09-20 this paragraph cited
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
because under the scoring this experiment uses it does not. Three options, and none is a default:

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

**Cost.** 527,600 steps per run. The S17 SCMD arm realised 33.67 h of compute for 263,800 steps
[m], so **≈ 67 h ≈ 2.8 days per run**, and at four runs **≈ 11.2 GPU-days** — its wall clock was
37.55 h for those same 100 epochs because of the Xid 79 fault, so budget ~3.2 days wall per run and
~13 days for the set. At one checkpoint per two epochs that is 100 × 940 MB = **94 GB per run**,
**376 GB for the four**, against 47 TB free on node1. The runs cannot co-reside on the card and go
sequentially. **Two seeds is the minimum, not the ambition:** `config/gates.toml` leaves
`n_seeds_min` unpinned on purpose, with two pre-registration documents disagreeing (2 per arm
against ≥3) and the file's own comment that pinning it there *"would settle a maintainer's budget
question by typing"*. This row takes `[S30]`'s two-seed minimum. A third seed stays the maintainer's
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
- **The offline pass covers every retained checkpoint of every run**, not a sample — key 1 is a
  slope and key 4 is admissible only if the curve exists for every arm.

**Config.** Include `configs/pilot40m-round.toml` rather than `pilot40m.toml`: it already carries
the two-epoch checkpoint cadence and the in-loop `[eval]` block, and `pilot40m.toml`'s own
`config_hash` is the finished R4 arms' provenance and must not move. Declare
`schedule_total_steps`, `schedule_shape`, `decay_frac`, `decay_shape` and the whole `[perturb]`
table **even where they stay at their defaults** — `apply_overrides(strict=True)` refuses to create
a key that the TOML has not got, so an undeclared key cannot be reached by `--set` and the failure
lands at launch rather than at review. `run.epochs = 200`.

**PRE-REGISTERED READ — rewritten 2026-09-20, and the old one is stated so the change is visible.**
This row previously read *"`min_e loss(neg1-negX) < min_e loss(neg1-ctl)` → the result"*. That
statistic is withdrawn for three reasons, each of which is already settled elsewhere in this repo.

1. **The project has pre-registered a refusal of best-epoch selection.** `[S34.promotion]`:
   *"EVERY ARM DRAWS AT ITS FINAL CHECKPOINT … **Not the held-out-loss-best epoch** … a per-arm
   best-epoch rule picks the metric first and the winner second, which is the move WR-20 refuses."*
   It also names the only admissible companion form, which this row now uses.
2. **The resolution is not there.** `doc/heldout-curves.md` says of the very minimum this row was
   built on: *"the honest statement is not 'the minimum is at epoch 88'; it is the minimum lies
   somewhere in the 69-epoch hole."* The gap between that best and its neighbour is 5.4e-05,
   against a measured three-seed control spread of ~2.5e-03 and a single pass's unpaired standard
   error of ~1.3e-02 — the argmin is being read one to two orders of magnitude below the
   instrument.
3. **An argmin is biased toward whichever arm is noisier.** The minimum of ~100 near-tied noisy
   points sits below the true level by an amount that grows with the arm's variance, and the
   negation arm carries nine injected recovery transients the control does not. That bias points
   at "the result" for free.

**The decision key.** Δ is the arm-minus-control paired difference within a seed, on held-out loss,
**scored on the EMA** — the object the run deploys and the object whose absence retired the P17 LR
finding. Both members of a pair are scored under one `design_sha`, offline, full population.

| # | quantity | role |
|---|---|---|
| 1 | the **late-window slope** of each run's held-out curve, and the arm/control **slope ratio** | **primary.** `trend()` already computes it with `se`/`t`/`r2`, and a slope over 16 evenly spaced epochs divides the noise by 18.4, so it resolves where no single pair does. `obs_c2_ratio` already reduces C2 to exactly this ratio of two late-window slopes — which is this experiment's own question, so the instrument is reused rather than invented |
| 2 | Δ at the **final** checkpoint | **fixed-step key**, honouring `[S34.promotion]`'s draw-at-final rule. One pre-registered step, chosen before any number exists |
| 3 | the paired per-epoch Δ curve with `se_delta` and `pairing_gain` | report-only. `paired()`'s common random numbers are what make a small Δ readable at all |
| 4 | raw `min_e` for every run, and the epoch it falls at | report-only companion, admissible **only** in the form `[S34.promotion]` permits: computed for every arm under one `design_sha`, reported *beside* key 2 and never replacing it |
| 5 | the between-seed spread of each condition | report-only, and it is the floor the others are read against |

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

**DISCLOSED LIMITATION OF THE PROGRAMME'S ORDERING, recorded 2026-09-20.** The sentence above says
this row can answer the programme cheaply — and this row runs **last**, after ≈11.2 GPU-days have
been spent on NEG-1. That is an inversion and it is not defended here; it is the consequence of the
maintainer's 2026-09-19 priority (SCMD quality first) plus the 2026-09-20 decision to leave the
ordering as it stands. What it costs, stated so nobody has to reconstruct it later: if NEG-1
separates, it will have been measured against a `wd = 0.1` control that the literature says is
under-regularised, so "negation is a regulariser" and "negation beats the regularisers we should
have been using" will not be distinguishable from NEG-1 alone — which is already this row's stated
purpose, now with a price attached. The two comparators are one `--set` each and could have been
arms 3 and 4 of NEG-1 against its shared controls; that option was considered and declined. It
remains available to anyone re-planning this programme before NEG-1 launches.
