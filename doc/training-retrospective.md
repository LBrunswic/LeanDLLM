# The first round of training, reviewed

**This document is analysis of measurements, not evidence.** It creates no `[m]` figure, moves no
threshold, states no stage status, and satisfies no `required_measurement`. `config/gates.toml`
remains the authority on thresholds, `reports/SCOREBOARD.md` on status, `reports/*.json` on `[m]`
figures and `reports/gaps/*.json` on gap state.

It exists because the evidence answering three questions — *what was successful*, *did we train long
enough*, *how well chosen are the hyperparameters* — is real, is committed, and is scattered across
six `doc/` files, a 42-row LaTeX provenance table, a 19-entry gap ledger and two sweep artifacts that
live outside the repo. **Every section below is one answer and a pointer. Nothing is restated.**

§5 is the exception: it is a finding, made while writing this document, that is recorded nowhere else.

---

## 1 · What was successful

**C2 was measured for the first time, and it points the way the claim predicts.**

| | useful epochs | degradation, epochs 85–100 |
|---|---:|---:|
| SCMD | ≥ 85, plateau thereafter | +1.2447e-04/ep |
| AR | **8** | +1.8274e-03/ep |

**14.7×** on the degradation rate, **≥10×** on useful epochs. Until 2026-08-08 the project's own
evidence for C2 was zero — it had been a citation (`prabhudesai2025diffusion`,
`muennighoff2023scaling`) since the whitepaper was written. Read `doc/heldout-curves.md` §4 for the
measurement and its three bounds; the fixture is `tests/fixtures/heldout_curves.json` and
`tests/unit/test_heldout_curves.py` re-fits the OLS rather than reading a stored slope.

**Two other things worked and are worth naming**, because a retrospective that lists only the
disappointing results misdescribes the round. The pipeline is end-to-end real: two matched 47.2M arms
trained 100 epochs (33.67 h and ~34.5 h), and the SCMD arm emits Lean that a verifier accepts —
**83 verified candidates over 27 distinct targets** of 800 drawn, 13 of them differing from gold
byte-for-byte, i.e. routes the model found rather than reproduced (`doc/pass1-successes.md`). And the
instrument that made §2 answerable — `scmd/eval/heldout.py`, common random numbers by construction,
`design_sha` resumability, an autocast-drift refusal — was built and used inside a week of the
question being asked.

## 2 · Did we train long enough?

**Closed, for both arms, in opposite directions. Neither answer is "train longer".**

| | best held-out | at epoch 100 | overshoot |
|---|---|---|---|
| SCMD | 0.223555 @ ep 88 | 0.225133 | **+0.71%** |
| AR | 0.202621 @ **ep 8** | 0.422439 | **+108.49%** |

Both arms' **training** loss was still falling at epoch 100 (SCMD to 0.109827, AR to 0.001332) while
both arms' **held-out** loss was rising — opposite signs, both highly significant. The AR arm's
held-out loss is **317×** its training loss: memorisation with no ambiguity left in it.

Two consequences that are not optional to carry:

- **The SCMD arm's true minimum is unobservable.** `ckpt.retain = 16` destroyed epochs 17–84 on both
  arms, and **14.2%** of SCMD's total descent happened inside that hole with no witness. "The minimum
  is at epoch 88" is not supported — 88 beats 85 by 5.4e-05. What is supported: past its optimum by
  85, and flat. GAP-RUNS-012.
- **This reverses `doc/review-2026-08-08.md` §3**, which read three *training-set* signals and
  concluded the SCMD arm looked under-trained. The signals were not wrong; the inference from them
  was, and it is the exact inference that having no held-out loss made unavoidable. The correction is
  already inline at that document's §6 — recorded here, not repeated.

Full reading: `doc/heldout-curves.md` §2–§3. GAP-RUNS-011, GAP-RUNS-012.

## 3 · What the loss result does not buy

C2 is a **loss** result. R4 is a **pass@1** gate, and on pass@1 the round reads against SCMD.

- **AR wins by 7.375 pp** (0.18125 vs 0.10750), McNemar b=6/c=17, exact **p = 0.0347**.
- Against AR's **best-epoch** checkpoint — the honest comparison, pre-registered at
  `plan/P8-gate/objective.md:97` before either arm ran — the gap is 4.625 pp with **p = 0.0002**.
  Strictly worse for SCMD.
- **A zero-parameter policy beats both arms.** One tactic word closes **0.2650** of the same 200
  targets; `by aesop` alone 0.2250. GAP-M7-007.
- **24.25% of SCMD draws were dead before Lean saw them** — 194 of 800 leave content alive after
  their first `<pad>`, which `render_proof` deletes; **none of the 194 succeeds**, and the AR arm has
  zero such draws by mechanism. GAP-M3-005.

**The gap between §1 and §3 is the single most important thing this round produced**, and it is not
a contradiction: `prabhudesai2025diffusion`'s critical-compute fit is a validation-loss crossover
while R4's gate is pass@1, and `references/DISCREPANCIES.md` logged that mismatch as an unsourced
risk long before either could be measured. It has now been observed once, in one project, on one pair
of runs. That is `references/OPEN.md` **R-2**.

Readings: `doc/r4-pilot-comparison.md`, `doc/pass1-audit.md`, `doc/pass1-successes.md`. The sampler
half is `plan/P8-gate/sampler-screen.md`, pre-registered 2026-08-09, and is **not** this document's
subject.

## 4 · How well chosen are the hyperparameters?

**They were not chosen. Almost none of them, and not by this corpus.**
`doc/techreport/sections/A-provenance.tex` grades 42 rows:

| verdict | n |
|---|---:|
| supported | 18 |
| contested | 10 |
| **contradicted** | **7** |
| **inconsistent** | **5** |
| **untested** | **2** |

So **14 of 42 are contradicted, internally inconsistent, or untested**, and 24 of 42 are contested or
worse. Three structural facts behind that table matter more than the counts:

**(a) Three hyperparameters could not be set at all.** `betas` and `eps` were hardcoded at
`scmd/train/loop.py:274-275` and absent from `_SCHEMA` (`scmd/train/run.py:106-119`) — unreachable
from TOML *and* from `--set`. So β₂ = 0.95, the row the provenance table marks **inconsistent** (it
implies warmup ≈ 40 under `ma2021warmup`'s own `2/(1−β₂)`, against the shipped 2,000 — a 50× gap),
was not merely unswept; it was unsweepable. **Reachable as of 2026-08-09** through the `_OPTIONAL`
schema tier, declared in `configs/micro.toml` and nowhere else so that no existing `config_hash`
moves. `--set optim.beta2=0.998` now works, and F-5 has an instrument.

**(b) Decoder dropout was specified at 0.1, did not exist, and the provenance table recorded it as
shipped.** As of the morning of 2026-08-09, `grep -rn "nn.Dropout\|F.dropout" scmd/` returned
**nothing** — there was no dropout module anywhere in the model. §8.1 specifies 0.0 encoder / 0.1
decoder, and `A-provenance.tex:40` lists *"dropout, decoder & 0.1 & contested"*, i.e. the value
column asserted a number for a feature that was absent. No GAP id, no gate row and no WR finding
disclosed it. It matters more than a missing knob usually would: `xue2023repeat` measures dropout at
**−0.9 with plentiful data and +1.2 under repetition** on a T5 encoder-decoder under MLM at 2⁸
epochs — SCMD's regime almost exactly — so the one setting where the literature says dropout flips
sign was the one this project could not express.

> **Implemented the same day.** `DecoderLayer` now carries an `nn.Dropout` on all three residual
> branches, reached by `optim.dropout_dec` through `ScmdConfig`. It defaults to **0.0**, and
> `tests/unit/test_model_dropout.py` proves the three properties every committed figure depends on:
> at p = 0 it is **bitwise identity**, it **draws nothing from the generator** (so `[S11]`'s bitwise
> resume holds), and it carries no parameters or buffers (so counts, `state_dict` keys and existing
> checkpoints are unmoved). **This changes nothing about the completed round** — both arms trained
> without it — and it does not make the axis tunable for R4, because `MATCHED_FIELDS` forbids
> varying regularisation per arm. It makes the axis *measurable*, which it was not.

**(c) The matched-pair rule makes some of this unfixable rather than merely unfixed.**
`weight_decay = 0.1` on both arms is graded **contradicted**: `xu2026dataconstrained` measures the
AR-vs-diffusion verdict *inverting* when wd is tuned per arm. But `MATCHED_FIELDS` forbids varying it
per arm, so a correct sweep result on this axis may be unusable by R4 as specified. That is a
pre-registration question, not a tuning question.

The full register — every hyperparameter against provenance, μTransferability, whether R4 may vary it
per arm, and what this corpus has ever measured about it — belongs in
`references/train/notes/hyperparameters.md`. `A-provenance.tex` is the source; `08-gaps.tex` F-1…F-20
is where each becomes a proposal.

## 5 · The two sweeps already ran, and both rankings answer a different question than the one asked

**New, 2026-08-09, and recorded nowhere else.** The sweep artifacts are not in the repo because they
live at `$data_root/data/sweeps/` — which is why `find . -name "*sweep*"` looks empty and why this
went unnoticed.

```
/media/maxbrain/DATA/scmd/data/sweeps/lr.json                 4 arms x 4,000 steps, 2026-08-09T03:01
/media/maxbrain/DATA/scmd/data/sweeps/warmup.json/warmup.json 3 arms x 4,000 steps, 06:07
```

| batch | held-out union, lower is better |
|---|---|
| `lr` | 1e-4 0.50872 · 3e-4 0.47806 · 6e-4 0.43404 · **1e-3 0.41968** |
| `warmup` | 40 0.48146 · **400 0.46451** · 2000 0.47941 |

**The mechanism.** `total_steps = steps_per_epoch × epochs` is a property of the config
(`scmd/train/run.py:415`) and `--steps` never touches it (`run.py:1330`) — it caps how many steps
*run*, not what the cosine is scheduled over. `configs/micro.toml` declares 100 epochs, so
`total_steps = 263,800` and a 4,000-step arm completes 1.5% of its schedule. Verified in the store:
every arm's final LR is **≥ 99.98% of its peak**.

```
sweep-lr-lr1e3   step 4000  lr 9.9986e-4   (peak 1e-3)
sweep-lr-lr3e4   step 4000  lr 2.9996e-4   (peak 3e-4)
```

**What each ranking therefore is.** The `lr` batch ranked *descent speed at constant near-peak LR
over 1.5 epochs*. That is a real quantity and the spread (0.089) is ~4× the artifact's own
`se_unpaired` (0.0210), so it is resolved — as a ranking of **that**. It is not an answer to "which
peak LR for a 100-epoch cosine", because high LR wins early and loses late, and the winner sits at
the **grid edge** with nothing bounding it from above. The `warmup` batch has both problems: it
compared warmup *fractions* of 1% / 10% / 50% of the budget against 0.015% / 0.15% / 0.76% in the
real run — `warmup2000` spent half the sweep warming up — and its spread (0.0169) is **inside**
`se_unpaired`. As reported it is unresolved.

**It reaches further than the sweeps.** `make s16-smoke` passes `--steps 60280` against the same
100-epoch config, so **S16's 3e-4-vs-6e-4 comparison never annealed either** (LR ≈ 2.7e-4 at its
end). That is the row `A-provenance.tex` calls *"the only recipe row with a run behind it"*. The two
LR comparisons this project owns disagree in direction — S16 at 60,280 steps prefers 3e-4, the micro
sweep at 4,000 prefers 6e-4 and 1e-3 above it — and neither measures the peak LR of a completed
schedule.

**What this is and is not.** It is **not** a bug in `LrSchedule` or in `--steps`: decoupling them is
correct for `--resume`, which runs a slice of a longer schedule. It is a defect in using `--steps` as
a *sweep budget* while the config declares a 100-epoch schedule. The repair is a
`schedule_total_steps` key, not a change to `--steps`. The artifacts honestly stamp
`not_a_measurement`, so nothing pre-registered is affected — but both rankings should be **retired as
inputs to any decision**, and `A-provenance.tex`'s peak-LR row needs the qualification.

**The mechanism was repaired the same day** (GAP-RUNS-019, `fix-implemented-at-S17`):
`optim.schedule_total_steps` now reaches `LrSchedule`, `tools/sweep.py` sets it per arm, and a
4,000-step arm ends at its floor (3e-05) instead of at 2.999611e-04. It arrived through an
`_OPTIONAL` schema tier declared in `configs/micro.toml` and nowhere else, so no existing
`config_hash` moved. **The three rankings are not repaired by it** — re-running them is P10, and
`make s16-smoke` still carries the defect by design, because repairing *that* means moving
`configs/pilot40m.toml`'s hash and the finished arms depend on it.

Three consequences, none of them taken here:

1. `A-provenance.tex`'s peak-LR row and `08-gaps.tex`'s F-5/F-7 need §5's qualification — routed to
   the `techreport-sync` skill, which owns the LaTeX.
2. The existing rankings should not be re-run as-is; they will reproduce the same transient.
3. **Keep both artifacts.** They are this section's evidence, and deleting them would leave the
   finding as prose with nothing behind it.

---

## What this round changes about how to spend the next one

Not decisions — the decisions are the maintainer's — but the four things the sections above make
hard to argue with:

- **Longer training is not available.** §2 closed it for both arms.
- **The headline objective has a 26.5 pp floor under it** that neither arm clears, and ~24% of one
  arm's draws are structurally dead. Both are being addressed on the sampler axis
  (`plan/P8-gate/sampler-screen.md`), not by retraining.
- **The optimizer has never been tuned on this corpus, and until `schedule_total_steps` exists it
  cannot be** — which makes that key the cheapest unblocking change in the training half.
- **The largest untested lever is the one the literature is loudest about**: regularisation under
  100× repetition. Dropout now exists but defaults to 0.0 and has never been run at any other value;
  weight decay is matched across arms by a rule, and `xu2026dataconstrained` measures the
  AR-vs-diffusion verdict *inverting* when it is tuned per arm; and `yang2022mutransfer` Table 1 says
  neither transfers from pilot to main anyway. So the axis is now measurable at the search tier and
  still not adoptable by R4 without a pre-registration change — those are two different problems and
  only the first one moved.
