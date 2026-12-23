# How large a model can a corpus pretrain? The tokens-per-parameter ratio in theory and practice

*Literature report for the ICML paper's page-1 figure. Written 2026-12-23 on node1, branch
`paper/icml-v6-fig1`. Author of record: Leo Brunswic. The sources are archived as
`references/INDEX.md` Tier O (21 new entries) plus eight entries the library already held. Every
number from a paper was checked against the archived PDF. Quotes reproduce through
`tests/unit/test_refs_quotes.py`; formulas and table cells were transcribed by hand, and each note
says which is which. **[d]** marks a quantity derived here rather than stated by a source. The
machine-readable rules are in `paper/icml/data/tpp_rules.json`.*

## 1. The question

The figure plots two curves against calendar quarter. One is the amount of public Lean source, which
grew roughly 100× during 2026 (about 85 MB to about 9 GB of `.lean` files; a separate measurement is
re-deriving that). The other is **the size `N` of the largest model one could pretrain from scratch
on that Lean code alone**. The second curve is the first one pushed through a rule `N = f(U)`, where
`U` is the number of **unique** Lean tokens. This report chooses `f`.

The literature does not hold a single `f`. It holds three, because "how large" depends on what is
held fixed.

1. **Compute-optimal (fixed compute `C ≈ 6ND`, unlimited fresh data).** For a given compute budget,
   this gives the `N` and the number of training tokens `D` that minimise loss. The answer is a
   ratio `D/N` (tokens per parameter). It says nothing about unique data, because it assumes every
   token is seen once.
2. **Data-constrained (fixed unique data `U`, repetition allowed).** This gives the best `N` (and
   number of epochs) when `U` is the binding constraint. This is the regime of the figure: by
   construction, the Lean corpus is all the data there is.
3. **Inference-aware or over-trained (fixed deployment cost).** This gives the best `N` when the
   model will serve many requests, so a smaller model trained longer is cheaper overall. It
   describes what labs actually ship, and it gives *smaller* models than regimes 1 and 2 would.

A tokens-per-parameter "rule" for the figure is therefore a statement in regime 2, borrowing its
ratio from regime 1. Regime 3 is the practice band that shows how far real models sit from it.

## 2. Theory

### 2.1 Kaplan et al. (2020): the model should grow faster than the data

`kaplan2020scaling` fitted power laws for loss in `N`, `D` and `C` over GPT-2-style models trained
on WebText2. Its allocation result is `N_opt ∝ C^0.73` and `D_opt ∝ C^0.27`: "As the computational
budget C increases, it should be spent primarily on larger models" (§1.1). Under this law the
compute-optimal tokens-per-parameter ratio **falls** as compute grows. Two of its choices matter
later. `N` excludes "all vocabulary and positional embeddings" (§1.3). And the runs stop "significantly
short of convergence" (§1.1).

Kaplan also states the only rule in this literature written directly as a data requirement. The
overfitting penalty depends on `N^0.74/D`, so early stopping avoids overfitting while
`D ≳ 5×10^3 · N^0.74` (Eq. 4.4, transcribed). The paper's own example is that "models smaller than
10^9 parameters can be trained with minimal overfitting" on the 22B-token WebText2 (§4.2).
Inverting gives `N ≤ (U/5000)^1.35` **[d]**. That is very conservative at small `U`: 20M tokens
supports only about 80K non-embedding parameters.

### 2.2 Chinchilla (2022): scale both equally, about 20 tokens per parameter

`hoffmann2022chinchilla` reversed the allocation using three independent estimation methods, each
fitted on single-epoch MassiveText:

| approach | method | `a` in `N_opt ∝ C^a` (Table 2) |
|---|---|---|
| 1 | fix model sizes, take the minimum over training curves | 0.50 |
| 2 | IsoFLOP profiles: vary `N` at fixed `C` | 0.49 |
| 3 | fit `L(N,D) = E + A/N^α + B/D^β` to all final losses | 0.46 |

With `a ≈ b ≈ 0.5` the ratio is roughly constant. Table 3 projects 400M → 8.0B tokens, 1B → 20.2B,
10B → 205.1B and 1T → 21.2T, which is 20.0–22.4 tokens/param **[d]**. The 70B Chinchilla model was
trained "on 1.4 trillion tokens" (§1). **20 tokens per parameter** is the number everyone quotes,
and it comes from Approaches 1 and 2.

### 2.3 The Kaplan/Chinchilla discrepancy is resolved, and the replication confirms ~20

Two 2024 papers explain why Kaplan's 0.73 differs from Chinchilla's 0.50, and they agree that the
gap is methodological.

- `pearce2024reconciling` attributes most of it to "Kaplan counting non-embedding rather than total
  parameters, combined with their analysis being performed at small scale". Simulating Chinchilla
  under Kaplan's conditions recovers a "local power law scaling coefficient of 0.78, close to
  Kaplan's 0.73" (Fig. 1). The paper recommends total parameters.
- `porian2024resolving` reproduces Kaplan's law experimentally, then removes three factors one at a
  time: last-layer (head) FLOPs, a warmup period "too long for smaller models", and untuned optimiser
  hyperparameters, including AdamW β2 at small batch. The exponent moves from 0.835 to 0.497. The
  compute-optimal ratio becomes nearly constant at **14–16 tokens/param** (Table 1, transcribed).
  Counter to Chinchilla's hypothesis, a matched cosine decay is not needed.

`besiroglu2024chinchilla` re-fitted Chinchilla's Approach 3 from data extracted from the paper's
figures. It found the published constants "inconsistent with their first two estimation methods"
because the optimiser "stopped before convergence". Its corrected fit "implies an optimal ratio of
around 20 tokens per parameter, which is consistent with" Approaches 1–2. The point estimate is 25.6,
with a band of 4–40 tokens/param for models at ≥10^26 FLOP. The published Approach-3 constants would
have implied about 70 (transcribed; the sentence is split across columns and is not a checked quote).
**The ~20 ratio stands, with a factor-of-two uncertainty either way.**

### 2.4 The ratio is not a constant of nature

Three results show that the ratio moves with data, schedule and recipe, which matters when the data
is Lean.

- **Data quality.** `bi2024deepseekllm` (DeepSeek LLM, §3) fitted the same law on three datasets and
  found that "as data quality improves, the model scaling exponent a gradually increases". Its
  exponents are 0.450 on early in-house data, 0.524 on the current in-house data and 0.578 on
  OpenWebText2 (Table 4, transcribed). Higher-quality data therefore favours larger models per token.
  `porian2024resolving` §5.1 conjectures instead that the 0.578 reflects repeated data in the small
  OpenWebText2. That reading points the same way for a small, clean corpus like Lean.
- **Schedule.** `hu2024minicpm` measured the law with warmup–stable–decay checkpoints and concluded
  that "the data size should be 192 times larger than the model size on average, as opposed to 20
  times in Hoffmann" (§4.5). Its caveats are written into the note: 192 lies beyond the largest point
  it measured (60N), `N` is non-embedding, and the fitted `η = −0.10` makes the ratio drift with
  compute.
- **A lab's own fit.** `grattafiori2024llama3` ran IsoFLOP experiments from 40M to 16B parameters.
  At 3.8×10^25 FLOPs they predict "a 402B parameter model on 16.55T tokens", which is **about 41
  tokens/param [d]**.

The fitted compute-optimal ratio therefore spans roughly **14 to 41** in the careful studies, and up
to 192 under one schedule. 20 is the centre of the defensible range, not a measured property of Lean.

### 2.5 Data-constrained scaling: Muennighoff et al. (2023)

`muennighoff2023scaling` is the paper that answers regime 2 directly. Its experiments range "up to 900
billion training tokens and 9 billion parameter models", and its fitted runs span 1 to 500 epochs
(App. A). It replaced `D` and `N` in the Chinchilla loss with *effective*
quantities that decay under repetition (Eqs. 5–6, transcribed):

    D' = U_D + U_D · R_D* · (1 − exp(−R_D / R_D*)),    R_D = epochs − 1
    N' = U_N + U_N · R_N* · (1 − exp(−R_N / R_N*)),    R_N = N / U_N − 1

Here `U_N` is "the compute-optimal number of parameters for U_D" (§3). The fitted constants are
`R_N* = 5.309743` and `R_D* = 15.387756` (App. A). The paper calls them the "half-life" of repeated
data and of excess parameters. Its C4 fit (Eq. 17, transcribed) sets `U_N = 0.051 · U_D`, so the
compute-optimal size for `U` unique tokens is `U/19.6`: the Chinchilla ratio again. The empirical
headlines are:

- "training with up to 4 epochs of repeated data yields negligible changes to [loss]" (abstract).
  For example, an 8.7B model at four epochs finishes "with only 0.5% higher validation loss than the
  single-epoch model" (§6).
- "Meaningful gains from repeating data can be made up to around 16 epochs" (§6), which is
  `1 + R_D*`.
- "excess parameters decay faster in value than repeated data" (§5). The efficient frontier
  therefore puts extra compute into epochs before parameters.

**There is no finite optimum at infinite compute [d].** Both effective quantities are bounded
(`D' → 16.4·U`, `N' → 6.3·U_N`), and the fitted loss decreases monotonically in both. With unlimited
compute the fit always prefers a larger model, although the gain vanishes. Turning the fit into a
model-size rule therefore needs one of three stopping points.

1. **"Repeats count as fresh" (4 epochs).** Up to four epochs, `D' ≈ 4U`. Applying the 20 ratio gives
   `N = 4U/20 = U/5`. This is compute-efficient: it is the Chinchilla model for a budget of `4U`
   tokens, at a measured loss cost of about 0.5%.
2. **The parameter half-life.** At `R_N = R_N*`, the excess parameters are worth on average
   `1 − 1/e` of compute-optimal ones. Then `N = (1 + R_N*)·U_N = 6.31 × 0.051 · U = 0.322 · U`, i.e.
   **~3.1 unique tokens per parameter [d]**. This applies the paper's own "half-life" reading to
   parameters; the paper does not state this number.
3. **The paper's own trained optimum.** At 9.3×10^21 FLOPs and 25B unique tokens, the
   data-constrained frontier recommended **6.34B parameters on 242B tokens (9.7 epochs)**, against
   Chinchilla's 8.67B on 178B (Figure 1, transcribed). Despite having "27% fewer parameters", the
   recommended model won on loss and downstream tasks (§5). That is **3.9 unique tokens per parameter
   [d]**, between the first two stopping points.

Beyond the half-life the loss still moves, at absurd cost. At 100M unique tokens the paper finds "the
best loss to be at around 20-60× more parameters and epochs, which corresponds to spending around
7000× more FLOPs" (§5), i.e. 140M–420M parameters for 100M tokens.

### 2.6 Repetition has a price, and the monotone form hides part of it

Four results bound how far the Muennighoff picture can be trusted.

- `hernandez2022repeated` finds "a strong double descent phenomenon, in which repeated data can lead
  test loss to increase midway through training". A small fraction of heavily repeated data degrades
  "an 800M parameter model … to that of a 2x smaller model". The damage falls hardest on copying,
  which matters for a corpus that is mostly proofs to be reproduced.
- `xue2023repeat` measures multi-epoch degradation in encoder-decoder T5 under a token budget. It
  finds that larger models are hurt more, and that dropout (0.2–0.3) is the one regulariser that
  reliably helps.
- `kim2026infinitecompute` (ICLR 2026) shows that with standard regularisation, "the models start
  overfitting and loss starts increasing". It notes that this disagrees with Muennighoff's monotone
  form, whose authors' work "removes most runs that overfit when fitting their scaling law". With weight
  decay tuned 30× above the 0.1 default, its 200M-token runs still find that "the 1.4B model performs
  worse than the 600M model", and "increasing the parameter count 10× improves the loss by less than
  0.1". So the best regularised AR model at `U = 200M` is about 3U parameters, and the curve is
  nearly flat around it.
- `chen2026augmentation` (150M parameters on 75M tokens) sees standard AR reach "its minimum loss …
  at epoch 16, after which loss increases monotonically". That is the Muennighoff half-life arriving
  as a cliff rather than a plateau.

The practical reading: **up to ~4 epochs is safe for AR. Up to ~16 epochs is useful with care.
Beyond that the model size worth training depends on regularisation more than on any fitted
ratio.**

### 2.7 Masked diffusion tolerates far more repetition

`prabhudesai2025diffusion` fitted the same data-constrained law to masked-diffusion and AR models on
C4 (25–100M unique tokens, 7M–2.5B parameters, up to 800 epochs). It finds `R_D*` of "512.85,
compared to just 31.93 for autoregressive models". Its Figure 5 says that repeated data is as good
as new "up to ≈4 epochs" for AR and "up to ≈100 epochs" for diffusion. At 100M unique tokens,
"diffusion achieves its best loss at 500 epochs, while AR model reach its best at just 50" (§3.1). The
diffusion `R_N*` is 1,265.65 against AR's 55.16 (Table 1b, transcribed), so diffusion's excess
parameters barely decay either. The paper does not print its fitted `A, B, α, β`, so a closed-form
diffusion optimum cannot be rebuilt from it alone.

`ni2025quokka` provides that optimum directly. Its Table 4 answers "given a fixed unique data budget
and unbounded compute, what is the optimal allocation of model size and training epochs?". The rows
are 10M → 41M parameters (247 epochs), 100M → 95M (356), 1B → 222M (569) and 10B → 518M (910). Over
that range the parameter column is a single power law to within 1%:

    N_opt ≈ 41M · (U / 10M)^0.367        [d]

Tokens per parameter therefore *rise* with `U`, from 0.24 at 10M to 4.5 at 1B **[d]**, because the
optimum spends compute on epochs. The authors warn that "the fitted contours tend to overshoot epochs
and underestimate model size". The same group's `ni2025superdata` measures a "Crossover" at which
diffusion overtakes AR once unique data is limited, on code as well as text. `xu2026dataconstrained`
complicates the comparison: with the AR arm's weight decay tuned, most of diffusion's advantage
closes (AR 3.42 against diffusion 3.48 at 257M). Diffusion's tolerance of repetition is real. How
much of it is specific to diffusion, rather than regularisation an AR model could also have, is
contested.

## 3. Practice: what real models used

Shipped models sit far from every optimum above, and almost always on the *small-model* side. Ratios
are tokens seen per total parameter unless stated otherwise. All are derived from the stated `N` and
`D` **[d]**.

| model | params | tokens seen | tokens/param | unique tokens, epochs | source |
|---|---|---|---|---|---|
| Chinchilla | 70B | 1.4T | 20 | single epoch | `hoffmann2022chinchilla` |
| LLaMA 7B / 65B | 6.7B / 65.2B | 1.0T / 1.4T | 149 / 21.5 | ≤ 2.5 epochs per source | `touvron2023llama` |
| Llama 2 7B / 70B | 7B / 70B | 2.0T | 286 / 29 | not stated | `touvron2023llama2` |
| Llama 3 405B | 405B | 15.6T | 38.5 | not stated | `grattafiori2024llama3` |
| Llama 3 8B | 8B | ">15T" (model card only) | ~1,875 (**unverified**) | not stated | model card; the paper gives no 8B token count |
| DeepSeek LLM 7B / 67B | 7B / 67B | 2T | 286 / 30 | not stated | `bi2024deepseekllm` |
| Qwen3-0.6B / 8B / 32B | nominal | 36T (all sizes) | 60,000 / 4,500 / 1,125 | not stated; part synthetic | `yang2025qwen3` |
| Gemma 2 2B / 9B / 27B | 2.6B / 9.2B / 27.2B | 2T / 8T / 13T | ~770 / ~870 / ~480 | not stated; 2B/9B distilled | `gemmateam2024gemma2` |
| Phi-3-mini | 3.8B | 3.3T | ~870 | not stated | `abdin2024phi3` |
| SmolLM2 135M / 1.7B | 135M / 1.7B | 2T / 11T | ~14,800 / ~6,500 | ~2 epochs overall; 4–5 per dataset | `allal2025smollm2` |
| TinyLlama | 1.1B | 3T | ~2,700 (~860 per unique) | ~950B × ~3 epochs | `zhang2024tinyllama` |
| MiniCPM 1.2B / 2.4B | non-embedding | 1.1T | ~920 / ~460 | not stated | `hu2024minicpm` |
| StarCoder2 3B / 7B / 15B | 3B / 7B / 15B | 3.1T / 3.5T / 4.1T | 1,030 / 500 / 273 | 622B / 658B / 913B unique; 4.98 / 5.31 / 4.49 epochs | `lozhkov2024starcoder2` |
| DeepSeek-Coder 1.3B–33B | 1.3B–33B | 2T (87% code) | 1,540–61 | not stated | `guo2024deepseekcoder` |

Mistral 7B is omitted because its technical report does not disclose a token count.

Two papers turn this practice into theory. `sardana2024beyond` adds inference cost to the Chinchilla
objective: "LLM researchers expecting reasonably large inference demand (~1B requests) should train
models smaller and longer than Chinchilla-optimal". Across 47 models trained at 10–10,000 tokens per
parameter, "loss does not plateau". `gadre2024overtraining` defines the token multiplier `M = D/N`
and finds that over-training from `M = 20` to 640 shifts the loss offset without changing the
compute exponent. Over-training is therefore predictable, not pathological. Both are single-epoch.
The open models above are regime 3. Nothing in them says a pure-Lean corpus could support *more*
than the data-constrained rules allow. They show that the industry routinely trains *smaller* than
the data supports.

**The data-constrained precedent is code.** StarCoder2 is the clearest case of a lab hitting the
unique-data wall. The Stack v2 holds "900B+ unique tokens", and StarCoder2 says: "Following
Muennighoff et al. (2023), we repeat data for around four to five epochs". The 15B model thus sits at
61 unique tokens per parameter **[d]**. SmolLM2 likewise keeps most datasets near the "recommended
4–5 epoch threshold". This is the strongest practice-side evidence for using ~4 epochs as the
repetition budget in the headline rule.

### 3.1 How much Lean have Lean models seen?

None of the open Lean provers is pretrained on Lean. Lean enters at continued-pretraining or
post-training scale, on top of a generic base:

- In `guo2024deepseekcoder`'s cleaned 2023 GitHub crawl, **Lean is 0.52 GB in 68k files, 0.07%** of
  the code (Table 1, transcribed). That crawl predates the completed mathlib4 port and plausibly
  includes Lean 3. See §6 for why this matters to the figure's starting value.
- `shao2024deepseekmath`, the base of the DeepSeek provers, continues a 7B model on 500B tokens. Of
  these, 4% is AlgebraicStack (a 10.3B-token formal-and-scientific-code corpus) and no Lean count is
  given.
- `xin2024deepseekprover` (V1) reports its mathlib-derived proof data as **0.238B tokens**, against
  3.108B of autoformalised statements (Table 2, transcribed). This is the only mathlib token count
  found in the literature.
- `xin2024deepseekproverv15` continues pretraining on a corpus "focused on formal languages … such as
  Lean, Isabelle, and Metamath" of unstated size, then runs SFT on 9B tokens.
  `ren2025deepseekproverv2` builds its 7B on V1.5-Base and its 671B on DeepSeek-V3-Base.
- `lin2025goedelv2` (8B/32B) is SFT plus RL on Qwen3. `wang2025kimina` is RL from Qwen2.5-72B
  after a ~20K-example cold start, and states that Lean 4 is under-represented in pretraining
  corpora.

So the figure's question, *how large a model the public Lean corpus can pretrain on its own*, has
not been asked by any published system. Every prover borrows its capacity from trillions of generic
tokens. That gap is presumably the figure's point, and it is why the rule must come from the
data-constrained theory rather than from prover practice.

## 4. The small, single-domain case: SCMD's A5

SCMD's A5 is a 47,744,513-parameter **autoregressive** model (`configs/ar40m-v6.toml`, run arm
`ar`; the draw manifests record `run_arm: ar`). It was trained for 90 epochs on the v6b view, which
has 529,986 trainable rows at 8,282 steps per epoch (`RESULTS.md` §3.3). Its token counts are
estimated here, not measured on the training set **[d]**:

- **Context tokens.** Each row's encoder input (target plus premise slots) has a mean of 3,769 to
  6,376 tokens of the `cst2k_v6` tokenizer across the five held-out slices
  (`/data/scmd/data/x097/token_cost/per_target.jsonl`, `n_ours`). Taking ~5,000 as the training
  mean gives ~2.6×10^9 context tokens per epoch and ~2.4×10^11 over 90 epochs, about **5,000
  tokens processed per parameter**. These are not unique Lean: the same premise statements recur
  across rows as slots.
- **Supervised tokens.** A5's emitted proofs average 20 to 99 `cst2k_v6` ids per draw by slice
  (mathlib 51.8; the epoch-90 draws). At ~50 per row, the loss is taken on ~2.7×10^7 tokens per
  epoch, about **0.55 per parameter per epoch** and ~50 over 90 epochs.

Against the rules:

- At 90 epochs, A5 is far beyond the AR safe zone (4 epochs) and the AR half-life (16). Under
  `muennighoff2023scaling` the later repetitions should be worth little. A5 nonetheless trains and
  generalises to held-out libraries at that repetition. That is consistent with
  `chen2026augmentation`'s observation that corrupted or re-presented views keep a model productive
  far past epoch 16. SCMD's re-presentation comes from slot names randomised per epoch and
  distractor draws, so a row is not an identical repeat.
- None of the published rules is fitted on a premise-conditioned objective, where most of the
  input is context and the loss sits on a few dozen tokens per row. Plotting A5 on an AR line as if
  the rule applied would therefore be a category error. A5 is evidence that the question "how big a
  model can this corpus train" has a task-dependent answer, not a point on the curve.

The point for the figure: the rules measure a corpus by its unique tokens under plain
next-token prediction. That makes them the right yardstick for "what could be pretrained on public
Lean alone", and a conservative one, since objectives that re-present data stretch them.

## 5. Rules for the figure

Each rule maps unique Lean tokens `U` to parameters `N`. The illustrative columns use `U = 2×10^7`
and `U = 2.2×10^9`. These are **illustrative only [d]**: they assume about 4 bytes per token, which
is roughly the 4.09 chars/token that `ms32k` measures on mathlib (`reports/S4-M4-tokenizer.md`),
applied to the ~85 MB and ~9 GB endpoints. The figure should use the re-measured token counts.

| id | rule `N(U)` | regime | sources | N at 2e7 | N at 2.2e9 | role |
|---|---|---|---|---|---|---|
| `muennighoff_4ep` | `U / 5` (= 4U/20) | AR, data-constrained, compute-efficient | `muennighoff2023scaling` + `hoffmann2022chinchilla`; practice `lozhkov2024starcoder2`, `allal2025smollm2` | 4.0M | 440M | **headline** |
| `chinchilla_1ep` | `U / 20` | AR, compute-optimal, single epoch | `hoffmann2022chinchilla`, `besiroglu2024chinchilla`, `porian2024resolving` | 1.0M | 110M | **band low** |
| `muennighoff_halflife` | `0.322 · U` (= (1+R_N*)·0.051·U) **[d]** | AR, data-constrained, compute-rich | `muennighoff2023scaling` | 6.4M | 710M | **band high** |
| `quokka_dlm_optimum` | `41M · (U/10M)^0.367` **[d]** | masked diffusion, unbounded compute | `ni2025quokka` | 53M | 300M | context |
| `prabhudesai_100ep` | `5 · U` (= 100U/20) | masked diffusion, "100 epochs ≈ fresh" | `prabhudesai2025diffusion` + `hoffmann2022chinchilla` | 100M | 11B | context (envelope) |
| `starcoder2_practice` | `U / 61` | practice, data-constrained code | `lozhkov2024starcoder2` | 0.33M | 36M | context |
| `kaplan_overfit` | `(U / 5000)^(1/0.74)` | AR, early stopping, non-embedding | `kaplan2020scaling` | 0.07M | 42M | context |

**Recommended headline: `N = U/5`.** It is derived from two statements that are each directly
sourced and replicated: about 20 tokens/param is compute-optimal (Chinchilla, confirmed by the
replication, and Porian's 14–16 is close), and up to about 4 epochs repeated data is about as good as
new (Muennighoff, with 0.5% measured loss cost at 8.7B). It is the one rule practitioners already
follow when they run out of code (StarCoder2, SmolLM2). It is also **conservative** against the
paper's own data-constrained optimum (`U/3.9`), so the headline does not overstate what a pure-Lean
corpus supports. It requires no extrapolation in epochs and no diffusion-specific claim.

**Recommended band: `U/20` to `0.322·U`.** The lower edge, Chinchilla single-epoch, is what a corpus
supports if repetition is refused entirely. The upper edge, Muennighoff's parameter half-life, is
the size beyond which, in the fitted law, extra parameters return less than `1 − 1/e` of their value.
Both edges are linear in `U`, so the band is a constant factor of 16 wide on a log axis and never
crosses the headline. Muennighoff's 25B-unique trained optimum (`U/3.9`) falls inside it.

**Diffusion lines, if the figure wants them.** The Quokka optimum is the defensible diffusion line.
It is a joint optimum over size and epochs fitted on masked-diffusion models, valid for 10M–10B
unique tokens, which covers the whole Lean range. It lies *above* the AR band at small `U` (53M
against 6.4M at 2×10^7). It crosses `U/5` near 1.2B unique tokens and lies below it above that
**[d]**. A reader would read that crossing as "diffusion helps most when data is scarcest", which is
`ni2025superdata`'s crossover finding. The `5U` envelope should not be plotted as a model size: it
applies an AR ratio to diffusion and ignores both diffusion's 2–5× higher compute-optimal ratio
(`ni2025quokka`) and the saturation of the parameter term.

**Why AR for the headline.** The rule should match the model family the figure speaks for. For a
paper whose comparisons are autoregressive, the AR data-constrained rule is the honest one. If the
figure instead makes a claim about masked diffusion, swap the headline for `quokka_dlm_optimum` and
keep the AR band as the reference.

## 6. Caveats

- **None of these rules was fitted on Lean.** Every ratio, `R_D*` and `R_N*` above comes from
  natural-language web text (MassiveText, C4, WebText2, RefinedWeb) or general code.
  `references/DISCREPANCIES.md` already logs that C2's repetition tolerance was fitted on natural
  language. `bi2024deepseekllm` shows the optimal allocation moves with data quality, and Lean is
  unusually clean, repetitive in structure and deduplicated by construction (one canonical library).
  The direction of the correction is unknown, and the figure should say "rule fitted on natural
  language" in its caption or footnote.
- **Token counts depend on the tokenizer, and bytes are not characters.** `ms32k` gives 4.09
  characters per token on mathlib and `ms16k` 3.82; a GPT-2 or Llama tokenizer would differ. Lean
  source is UTF-8 with many multi-byte symbols, so bytes per token exceed characters per token. A
  rule linear in `U` inherits this uncertainty one-for-one. The figure should state the tokenizer.
- **"Unique" must mean deduplicated.** Public Lean contains many copies and forks of mathlib.
  Muennighoff's `U` is unique tokens. Counting forks as unique data inflates `U`, and a repeated fork
  is exactly the "repeated data" the rules penalise.
- **The starting point needs a sanity check.** `guo2024deepseekcoder` reports 0.52 GB of cleaned Lean
  source in a GitHub crawl from early 2023, six times the ~85 MB the figure starts from in 2025. The
  difference may be Lean 3 (mathlib3 and its forks), a language-detection difference, or
  deduplication scope. The Lean-growth measurement should reconcile it before the figure is final.
- **Total or non-embedding parameters.** Kaplan and MiniCPM count non-embedding parameters,
  Chinchilla total. `pearce2024reconciling` attributes most of the historic discrepancy to exactly
  this. At the small end of the Lean range the embedding share is large: SCMD's ms16k puts 17.8% of
  the pilot's parameters in the embedding **[d]**. Use total parameters with the 20 ratio.
- **Loss, not capability.** Every fit optimises validation loss. `ni2025superdata` shows downstream
  accuracy can keep rising after validation loss overfits, and the library's `lourie2025unreliable`
  warns that scaling laws transfer poorly to downstream tasks. "Largest model one can pretrain" is a
  statement about loss.
- **Compute is not free.** The upper band and the diffusion lines assume compute is available to run
  many epochs. At `U = 2.2×10^9`, `N = 0.322·U` at 16 epochs is about `6 × 7.1×10^8 × 3.5×10^10 ≈
  1.5×10^20` FLOPs **[d]**, which is modest. Quokka's diffusion optimum at about 600 epochs is of
  order 10^21 **[d]**. Neither is binding for a figure about feasibility, but the caption should not
  imply single-GPU training at the top of the band.

## Sources

Tier O (new, `references/INDEX.md`): `kaplan2020scaling`, `porian2024resolving`,
`pearce2024reconciling`, `besiroglu2024chinchilla`, `bi2024deepseekllm`, `sardana2024beyond`,
`gadre2024overtraining`, `touvron2023llama`, `touvron2023llama2`, `grattafiori2024llama3`,
`yang2025qwen3`, `gemmateam2024gemma2`, `abdin2024phi3`, `allal2025smollm2`, `zhang2024tinyllama`,
`lozhkov2024starcoder2`, `guo2024deepseekcoder`, `shao2024deepseekmath`, `xin2024deepseekproverv15`,
`lin2025goedelv2`, `wang2025kimina`.

Already in the library, with tokens-per-parameter sections added on 2026-12-23:
`hoffmann2022chinchilla`, `muennighoff2023scaling`, `prabhudesai2025diffusion`, `ni2025quokka`,
`hu2024minicpm`, `xin2024deepseekprover`, `ren2025deepseekproverv2`. Cited unchanged:
`hernandez2022repeated`, `xue2023repeat`, `kim2026infinitecompute`, `chen2026augmentation`,
`ni2025superdata`, `xu2026dataconstrained`, `lourie2025unreliable`.
