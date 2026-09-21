# P14 — grounding

Where every claim in this phase's other three documents comes from.

## In-repo evidence

| claim | source |
|---|---|
| the truncated schedule, and its three affected comparisons | `doc/training-retrospective.md` §5; GAP-RUNS-019 on `reports/gaps/S17.json`; `tests/unit/test_training_retrospective.py` |
| `total_steps` is a config property `--steps` never touches | `scmd/train/run.py:415`, `:1330` |
| `betas`/`eps` hardcoded and absent from `_SCHEMA` | `scmd/train/loop.py:274-275`; `scmd/train/run.py:106-119` |
| decoder dropout: specified 0.1, had NO implementation until 2026-08-09, `A-provenance.tex:40` recorded 0.1 as shipped | `tests/unit/test_model_dropout.py`; `scmd/model/layers.py`; now reachable as `optim.dropout_dec`, default 0.0 and bitwise-inert |
| 42 provenance rows: 18 supported · 10 contested · 7 contradicted · 5 inconsistent · 2 untested | `doc/techreport/sections/A-provenance.tex` |
| "did we train long enough" is closed for both arms | `doc/heldout-curves.md`; `tests/fixtures/heldout_curves.json` |
| the ambient floor 0.2650 and its 53/147 decomposition | GAP-M7-007; `doc/pass1-audit.md`; `tests/fixtures/ambient_baseline.json` |
| MICRO is 11,086,337 params, 21.3% of pilot FLOPs, 39.0% embedding share | `configs/micro.toml`; `tests/unit/test_micro_tier.py` |
| `micro` is laptop-only | `config/hosts/hyperlolipop.toml:61` vs `config/hosts/node1.toml:51` |
| the sampler axis is P8's, pre-registered first | `plan/P8-gate/sampler-screen.md`; `tests/fixtures/sampler_screen_prereg.json` |
| pre-registration by timestamp is not by mechanism | WR-71, `WORK_REVIEW.md` |
| "the full budget is always spent" | `scmd.model.sample.overfit_batch`'s docstring |
| the sweep artifacts and their `se_unpaired` | `$data_root/data/sweeps/{lr,warmup}.json`; `$data_root/metrics.sqlite3` |

## Literature

Keys as in `references/scmd.bib`; read the note before quoting a number, and read the **scale** line
before transferring one — most of this lane is decoder-only AR at ≥1B on single-pass data, and SCMD
is none of those.

| axis | supports | complicates |
|---|---|---|
| β₂ / warmup coupling | `ma2021warmup` (`2/(1−β₂)` → 40 at 0.95, 2,000 at 0.999); `marek2025smallbatch` (21–43× shorter token-memory than the recipe it came from) | `wortsman2023proxies` validates β₂ = 0.95 as-is |
| peak LR | `li2025steplaw` (closed-form optima; SCMD 2–10× low); `wen2025optimizers` (names "AdamW w/ lr 6e-4" — SCMD's spec value — as its under-tuned baseline) | both are AR-fitted; the `1/t` weight changes gradient scale, and that defence is untested |
| schedule | `bergsma2025d2z` (Linear-D2Z > Cosine-D2Z > WSD > cosine-10×, margin growing as batch falls); `hagele2024cooldown` | loss improves toward zero while downstream can worsen |
| weight decay | `xu2026dataconstrained` (**the AR-vs-diffusion verdict inverts when wd is tuned per arm**); `kim2026infinitecompute` (optimum ~30× larger); `wang2025adamwwd` (torch's coupled decay anneals wd with the cosine) | `MATCHED_FIELDS` forbids per-arm variation — F-1, F-8 |
| dropout under repetition | `xue2023repeat` (−0.9 with plentiful data, **+1.2 under repetition**, optimum 0.2–0.3, T5 enc-dec under MLM at 2⁸ epochs) | the NaN cell with wd |
| EMA | `busbridge2023scaleema` (0.999@1024 ↔ 0.999937@64, so 0.999 is ~16× short at batch 64); `moralesbrotons2024ema` | its ~1,000-step horizon is shorter than the 2,638-step epoch and sits inside the 2,000-step warmup — F-6 |
| epochs | `ni2025quokka` (data-constrained fit → ~62M params / ~297 epochs); `muennighoff2023scaling` (AR ceiling ~4 epochs; **measured here: 8**) | the matched-schedule rule forces one count on both arms — F-2 |
| `t` sampling | `jia2025stablemdm` (i.i.d. is the "Pareto-worst unbiased sampler"); `kingma2021vdm` | MDLM's own App. D.3 already stratifies — F-15 |
| depth / width | `raffel2020t5`, `tay2022scale`, `turc2019wellread`, `liu2024mobilellm` | **`narang2021modifications` is the null hypothesis**: 223M enc-dec under span corruption, iso-parameter, 5 seeds, depth 6→24L spans 0.026 nats *non-monotone* — less than one activation change |
| selecting on loss | `tay2022scale`'s perplexity inversion — 143M beats 223M downstream on the *worse* pre-training loss | this is clause 1 of the selection rule, not a footnote |
| seeds | `wang2026blockwise` (4M–134M, 8 seeds, frequent optimisation failures — MICRO's band) | one seed per arm is what R4 currently has; the reporting half is the G.7 row below |
| HP search methodology | **Tier G.7, landed 2026-08-09** — `bergstra2012randomsearch` (grid vs random; the low-effective-dimensionality mechanism, and the indictment of `BATCHES`' coordinate shape); `li2018hyperband`, `jamieson2016successivehalving`, `li2020asha`, `falkner2018bohb` (multi-fidelity and the budget threshold); `snoek2012practicalbo`; `smith2017lrrange` (**the one search runnable tonight**) | `turner2021bbo` contradicts Bergstra head-on and both are held; `li2020asha`'s gains are a PARALLELISM result this phase cannot use — one GPU, arms in sequence |
| seeds, and reporting one of them honestly | `bouthillier2021accounting` (more variance SOURCES beat more seeds, at 51× less compute — the evidence behind clause 2's noise floor); `dodge2019showyourwork` (expected performance as a function of BUDGET, which is how a one-seed-per-arm result should be reported) | both are reporting changes, not compute; neither makes a single seed sufficient |
| searching the schedule itself | `jaderberg2017pbt`; `swersky2014freezethaw` for curve extrapolation over the 32 checkpoints already on disk | PBT needs a concurrent population and SCMD has one GPU; freeze-thaw's prior assumes decaying curves and both arms' held-out curves turn and rise |
| μP / transfer instead of search | `yang2022mutransfer` — **Table 1: regularisation HPs are NOT μTransferable**, so what the pilot settles about wd/dropout cannot be carried to main | `lingle2024mutransfer`, `everett2024exponents` |

## Findings and recommendation rows this phase discharges

`doc/techreport/sections/08-gaps.tex` and `09-recommendations.tex`:
**F-1** (row 5, per-arm regularisation) · **F-4** (16, selection only on verified pass@1) ·
**F-5** (8, β₂ → ≈0.998) · **F-6** (13, EMA ladder) · **F-7** (12, WSD/cooldown + LR re-tune) ·
**F-8** (15, wd coupling + four stability instruments) · **F-9** (17, encoder-deep arm) ·
**F-12** (19, TUPE-untied) · **F-15** (18, low-discrepancy `t`) · **F-19** (21, the generation-2
programme — its search tier landed 2026-08-08; the remainder is warm-up measured before the sweep is
sized, weight reuse ranked first, and the written selection rule, which is now `objective.md`).

**Not discharged and not this phase's**: F-13, F-14 and the sampler half of F-10 belong to
`plan/P8-gate/sampler-screen.md`.

## Re-derivation

```bash
# the truncated-schedule mechanism, from LrSchedule itself — no store, no GPU
SCMD_TIERS=unit python -m pytest tests/unit/test_training_retrospective.py -q

# the two committed rankings and their peak-LR endpoints (laptop; artifacts live at $data_root)
python3 -c "import json;d=json.load(open('/media/maxbrain/DATA/scmd/data/sweeps/lr.json'));
print([(a['arm'],a['heldout']['union']) for a in d['arms']])"
sqlite3 -readonly /media/maxbrain/DATA/scmd/metrics.sqlite3 \
  "select run_id,max(step),lr from step_metric where run_id like 'sweep%' group by run_id"

# the tier's own guardrails
SCMD_TIERS=unit python -m pytest tests/unit/test_micro_tier.py -q

# the plan-view
python tools/sweep.py --batch lr --steps 4000 --dry-run
```
