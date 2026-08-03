# Tier G.4 review — pretraining design, consolidated

**Reviewed 2026-08-03**, branch `kb/nn-pretraining`, against the merged tree at the moment the
parent's pass-3 bib merge landed.

> **45 notes reviewed · 555 verbatim fragments checked against the archived PDFs · 0 unreproducible ·
> 0 notes edited · 16 Tier G.5 notes cross-checked (217 further fragments, 0 unreproducible) ·
> 11 contradictions found, 9 real (regime differences, each named) and 2 internal-staleness
> defects · 8 of §8.1's 15 hyperparameter lines are contradicted by the library and 2 are
> unsupported by anything · R4's pre-registered gate is measured here to have 17–28% power at its
> own pre-registered minimum effect.**

Scope: the 45 Tier G.4 keys (33 merged + 12 pass-3), with Tier G.5 cross-checked but not
line-reviewed. This is a review and consolidation of existing entries; no new papers were acquired.
Nothing in `references/scmd.bib`, `references/INDEX.md`, `CLAUDE.md`, `whitepaper.md`,
`config/gates.toml` or `tests/` was touched — problems found in those files are **reported in §8**,
not fixed.

The two centrepieces are **§4 (the §8.1 line-by-line audit)** and **§5 (R4's statistical
adequacy)**. If you are executing P4 and read nothing else, read §2, §4 and §5.

---

## 1. Quote verification

### 1.1 The real test, run twice

`python -m pytest tests/unit/test_refs_quotes.py -q`

| run | when | parametrized keys | result |
|---|---|---|---|
| first | before the parent's pass-3 bib merge landed | 190 | **191 passed** |
| second | after the merge (mid-review) | 242 | **243 passed** |

The bib grew under the review — 190 → 242 PDF-backed keys — which is why the run was repeated. In
the second run **all 45 lane keys and all 16 Tier G.5 keys are parametrized and green**; the
standalone key→eprint fallback the brief allowed for was written but proved unnecessary.

### 1.2 Lane-scoped count, using the test's own extractor

Driving `_verbatim_fragments` / `_found_in_pdf` directly over the lane's key list:

| set | notes | notes with no verbatim quote | fragments checked | unreproducible |
|---|---|---|---|---|
| **G.4 (45 keys)** | 45 | **0** | **555** | **0** |
| G.5 cross-check (16 keys) | 16 | 0 | 217 | 0 |

Every note in the lane carries at least one quote, so the anti-vacuity floor is not doing hidden
work here. The lane alone (555) exceeds `MIN_CHECKED_FRAGMENTS = 100` five-fold; the floors are due
a raise, which is the merger's call, not this review's.

### 1.3 The hole the test has, audited by hand

`test_refs_quotes.py` deliberately skips fragments below `MIN_FRAGMENT = 24` normalised characters,
and splits on `NON_PROSE` runs. Across the lane that discards **153 short fragments, 55 of which
contain digits** — which is exactly the class where a numeric transcription error would hide. Every
one of the 55 was inspected; 6 carry a load-bearing figure and were verified by hand against the
PDF:

| key | fragment the test skipped | verified |
|---|---|---|
| `li2025steplaw` | `1.79N -0.713 D0.307 (1) B(D)`, `0.58D0.571` | ✅ `pdftotext … 2503.04715.pdf` lines 96–97, verbatim |
| `loshchilov2019adamw` | `0.025 and`, `0.05) across SGDW and AdamW.` | ✅ line 765: *"normalized weight decay values were also very similar (e.g., λnorm = 0.025 and λnorm = 0.05) across SGDW and AdamW"* |
| `hu2024minicpm` | `1.21 L6.24` | ✅ lines 197–198, the reflowed `bs = 1.21×10⁹/L^6.24` |
| `zhang2024criticalbatch` | `93.20`, `621.341` | ✅ present in §3.2/§3.3 |
| `hochlehnert2025soberlook` | `1 by 2.5-3.3 percentage points.` | ✅ §3.2 |
| `chen2026augmentation` | (not a quote — a caveat-prose claim) `β2 = 0.999`, `warmup 100`, `wd 0.033` | ✅ Table 5 in the PDF: `AdamW / 0.9, 0.999 / 10−8 / 6 × 10−4 / Constant / 1−√· / 100 (linear) / 0.033` |

The remaining 49 are split debris (`', 2'`, `'1'`, `'(1 -'`, page-reference tails) and carry no
claim.

**Verdict: zero unreproducible fragments in the lane, and zero transcription errors.** No note was
edited. Two prior passes each claimed 0/157 and 0/133; this review's independent 0/555 over the
merged set is consistent with both and additionally covers the 33 first-pass entries neither pass-2
nor pass-3 re-checked.

---

## 2. The warmup / β2 contradiction — resolved

### 2.1 The arithmetic, verified

`ma2021warmup`'s rule is quoted correctly and reproduces from `pdf/1910.04209.pdf`:

> "with a sensible default being linear warmup over 2/(1 − β2) training iterations" — Abstract, line 28
> "we suggest performing linear warmup over τ = 2 · (1 − β2)−1 iterations" — §4.2, lines 488–492

| β2 | `2/(1−β2)` |
|---|---|
| **0.95 (SCMD)** | **40** |
| 0.98 | 100 |
| 0.9976 | 833 |
| 0.9988 | 1,667 |
| **0.999** | **2,000** |

`marek2025smallbatch`'s half-life rule, recomputed independently (`t½ = (B·T)·ln½/ln β2`):

| recipe | tokens/step | β2 | second-moment half-life |
|---|---|---|---|
| GPT-3/nanoGPT (source of the 0.95) | 524,288 | 0.95 | **7.08 M** |
| SCMD, decoder positions (64 × 384) | 24,576 | 0.95 | **0.332 M** — 21.3× shorter |
| SCMD, supervised positions (`E[t]=½`) | 12,288 | 0.95 | **0.166 M** — 42.7× shorter |
| SCMD, decoder positions | 24,576 | **0.9976** | 7.089 M — restores the anchor |
| SCMD, supervised positions | 12,288 | **0.9988** | 7.094 M — restores the anchor |

**Both rules and both arithmetics check out exactly.** CLAUDE.md's "inconsistent by 50×" is correct
(2,000 / 40 = 50).

### 2.2 The new fact this review adds, which changes the recommendation

CLAUDE.md and `notes/ma2021warmup.md` both point at `chen2026augmentation` as the recipe where
`2/(1−β2)` returns 2,000 — "which is exactly what `chen2026augmentation` uses at 150M on 100 epochs
of a fixed corpus". **The antecedent is the β2, not the warmup, and the sentence reads the other
way.** Verified in `pdf/2606.16246.pdf` Table 5: `chen2026augmentation` runs **β2 = 0.999 with 100
linear warmup steps**, i.e. it violates `ma2021warmup`'s own rule by 20× — in the direction of
*less* warmup.

That removes the closest-regime endorsement from the "raise β2, keep warmup 2,000" option. The
library's warmup evidence, gathered:

| source | scale / regime | warmup, as stated | as a fraction of the run |
|---|---|---|---|
| `ma2021warmup` | rule, scale-free derivation | 40 at β2=0.95 | — |
| **`chen2026augmentation`** | **150M, 100 epochs, fixed corpus — SCMD's regime** | **100 steps** | ~0.2% |
| `dangelo2024weightdecay` | GPT-2 124M, 50k steps | 400 | 0.8% |
| `kosson2024warmup` | GPT-2 124M, batch 480 | 250 (5% of 5,000) | 5% |
| `wortsman2023proxies` | 2.4M–300M, 1e5 steps | 5,000 | 5% |
| `bergsma2025d2z` | 111M–1.7B, µP | 10% of total | 10% |
| `zhang2024criticalbatch` | 85M–1.2B, batch 2¹¹–2¹³ | 25% of `t_Chin` | 25% |
| `gupta2023rewarm` | 410M, re-warm sweep | *"does not significantly alter performance"* | — |
| **SCMD as specified** | 47M/145M, 100 epochs | **2,000** | **0.66%** |

The spread is 40 → 75,000 steps, and it is **not noise: it tracks batch size**, which is
`kosson2024warmup`'s §8 mechanism (*"larger batch sizes are more likely to exceed the critical
batch size early in training"*) and `wortsman2023proxies`' Figure 5 (longer warmup buys LR
headroom). SCMD's effective batch is **64 examples / ~12,288 supervised positions**, an order of
magnitude below every source above except `chen2026augmentation`'s 1.05 M-token step, which is
itself 43× larger than SCMD's.

### 2.3 Recommendation

**Take `β1 = β2 = 0.99`, warmup 500 steps, and sweep the peak LR — not the warmup — in the pilot.**
The evidence chain, in order of strength:

1. **`β1 = β2` is the only *measured* prescription in the lane at SCMD's parameter scale.**
   `orvieto2025secretsauce`: 265 runs at 160M in the headline figure plus 582 total with the LR
   re-tuned inside every `(β1, β2)` cell, 44 more at 410M. *"we recommend adopting [β1 = β2] as the
   default setting for Adam for training language models at similar data and parameter scales"*;
   *"the optimal [β2] … The higher [β1], the higher [β2]"*; and, verified at line 559 of the PDF,
   **"Note that the standard setting (0.9, 0.95) is quite suboptimal here"** — SCMD's exact pair,
   named at 410M.
2. **The *level* should rise, and 0.99 is where three arguments overlap.** `marek2025smallbatch`'s
   half-life rule wants 0.9976–0.9988 to restore the GPT-3 anchor; `orvieto2025secretsauce` measures
   its optima with `β1 = β2` in the 0.95–0.99 band at batches 21–86× larger than SCMD's;
   `chen2026augmentation` runs 0.999 at 43× SCMD's batch. **0.99 sits inside all three and is the
   most conservative move that is not the status quo.** Its `2/(1−β2)` is **200 steps**.
3. **Warmup 500, not 2,000 and not 40.** `ma2021warmup` at β2=0.99 gives 200; `chen2026augmentation`
   at SCMD's exact regime uses 100; `gupta2023rewarm` finds warmup *length* is not what matters,
   the peak is. 500 is ~2.5× the rule — deliberate slack for `wortsman2023proxies`' LR-headroom
   role, which no rule prices — and is 0.17% of a 301,400-step run. **The 1,500 steps saved are not
   the point; the point is that 2,000 currently follows from no rule, no measurement, and no
   comparable recipe.**
4. **What `marek2025smallbatch`'s token-half-life rule changes**, asked explicitly by the brief: it
   is the *only* argument that pushes β2 **up** rather than down, and it is the one whose premise
   SCMD most clearly satisfies (a genuinely small batch). But its unit — "tokens" means *loss
   terms* — makes SCMD's step 12,288 supervised positions, not 24,576 decoder positions and
   certainly not the 5,248 encoder positions per example. Under the supervised reading the rule
   wants 0.9988; under the decoder reading, 0.9976. **The rule is anchor-dependent** — against
   `chen2026augmentation`'s 727 M-token half-life it would want 0.99988 — so it fixes a *direction*
   robustly and a *value* weakly. That is why the recommendation lands at 0.99 rather than at the
   rule's own 0.998.

**What must not happen:** re-pinning warmup without re-pinning β2, or vice versa. They are one
decision, and the commit that touches `[S9.thresholds]` should say which coherent pair it takes.
The two coherent pairs are `(β1=β2≈0.99, warmup ≈200–500)` — recommended — and `(β2=0.95, warmup
≈40–100)` — cheaper, internally consistent, and the one `orvieto2025secretsauce` names suboptimal.

**What the current spec is:** `whitepaper.md` §8.1 line 1283–1285 — `β=(0.9, 0.95), eps=1e-8,
wd=0.1`, `warmup 2,000 optimizer steps`. `config/gates.toml` pins **neither β nor warmup**: the only
related key is `[S11.thresholds] lr_at_warmup_end = 3e-4  # §8.1, step 2000`, which encodes 2,000
implicitly through a scheduler assertion. **Moving warmup therefore requires editing `S11`'s
threshold comment, not a `S9` beta key that does not exist** (see §8.2).

---

## 3. Lane consolidation, axis by axis

Every recommendation carries its validation scale, regime and objective. Transfer is priced in §6.

### 3.1 Optimiser

**Settled: keep fused AdamW. The optimiser is not where SCMD's margin is, and three sources agree
from three directions.**

- `wen2025optimizers` (130M–1.2B, 11 optimizers, one tuning protocol): matrix preconditioners give
  **1.4× at 0.1B falling to 1.1× at 1.2B**; *"many claimed speedups stem from insufficient
  hyperparameter tuning"*.
- `liu2025muon` (399M–822M, compute-optimal): 2× — but *"Muon only requires about 52% training FLOPs
  … under compute-optimal setting"*, and SCMD is ~100× from compute-optimal in unique tokens/param.
- `marek2025smallbatch` (30M, batch sweep): SGD/Adafactor/Adam/Muon **land together at small batch**;
  *"At small batch sizes, all optimizers achieve similar loss; at large batch sizes, the gap between
  optimizers grows."* SCMD's batch is 64 examples.
- `choi2019comparisons` supplies the structural reason: AdamW is the general case in the inclusion
  hierarchy and, tuned, does not lose to its specialisations.

**The tuning-protocol confound is the finding, not the ranking.** `choi2019comparisons`: *"the
hyperparameter search space may be the single most important factor explaining the rankings … we
show that these results can be contradicted when hyperparameter search spaces are changed."* This
lands on R4 (§5.4), not on the optimiser choice.

**One free assertion worth taking:** `liu2025muon` — *"AdamW's update RMS is usually around 0.2 to
0.4."* A logged update RMS outside that band means something is wrong with β2, ε or clipping. It is
also the constant that makes §3.10's swamping estimate computable.

**`eps = 1e-8` is now defended, on the axis anyone has measured.** `everett2024exponents` names the
failure (epsilon underflow), predicts it, and measures it: *"if the gradient scale drops below the
size of epsilon then epsilon dominates the gradients"*, with gradient norms approaching 1e-8 *"for
1.2B parameter models"*. **It is a width phenomenon and it bites near 1.2B; SCMD is 47M/145M at
d=512/768.** `choi2019comparisons`' open flag (*"the onus is on empirical studies that fix ε = 10⁻⁸
to defend that choice"*) is closed in the narrow sense. The exposure that remains is SCMD's own and
is measured nowhere: the `1/t` NELBO weight makes the gradient scale span orders of magnitude
*within* a run, so the statistic that matters is the norm **stratified by `t`**, not its mean.

### 3.2 Peak LR and its transfer

**This is the largest single discrepancy in §8.1, and it is a factor of 2–10.**

`li2025steplaw` (3,700 models, ~1M H800-hours), `η = 1.79·N^(−0.713)·D^(0.307)`, recomputed here
from the verified Eq. (1):

| tier | N (non-emb) | η at D = 31.6M unique | η at D = 3.16B processed | **SCMD spec** |
|---|---|---|---|---|
| pilot-40M | 38.6M | **1.40e-3** | **5.76e-3** | 6e-4 |
| main-150M | 119.6M | **6.25e-4** | **2.57e-3** | 3e-4 |

Every reading puts SCMD low. The *ratio* is right: Step Law's pilot/main ratio is
`(38.6/119.6)^(−0.713) = 2.24` against SCMD's chosen 2.00. **SCMD guessed the scaling almost exactly
and the level almost certainly wrong.** `wen2025optimizers` independently: `peak LR 6e-4` from the
GPT-3 recipe *is the named under-tuned baseline*, worth ~2× at 100–130M, with 4e-3–8e-3 found at
520M.

Second, independent estimate: `shen2024powerscheduler`'s `γ = 4.6·T^(−0.51)`. Both are single-pass
AR fits under µP, both extrapolate to SCMD, and `D`/`T` is undefined for a 100-epoch run — the
unique-vs-processed ambiguity moves the answer by 4× (LR) and 10.4× (γ). **Neither formula can be
adopted; both say the same direction.**

**Transfer.** `yang2022mutransfer` Table 1: LR is µTransferable, regularisation is not, and
transfer is validated *"In settings where regularization is not the bottleneck"* — which a 100-epoch
run over 31.6M tokens is by construction not. `lingle2024mutransfer` names three failure modes and
SCMD is exposed to all three (trainable LayerNorm affine, `1/√D` attention scale, `torch.optim.AdamW`
coupled decay). `wang2025adamwwd` closes it: *"the original µP paper (Yang et al., 2022) did not
examine AdamW"*, and µP's LR transfer **breaks in AdamW** unless λ scales with model size.
**SCMD is not in µP and should not half-adopt it.** The usable substitute is `mccandlish2018noisescale`'s
result that noise scale is model-size-invariant *at equal loss*, which makes the *batch* half of the
transfer sound even where the LR half is not.

**Recommendation:** sweep peak LR over `{6e-4, 1.2e-3, 2.4e-3}` in a 20-epoch pilot smoke, per arm,
and re-pin from the measurement. Do not adopt a formula. See §3.6 — this decision is coupled to the
clipping rule.

### 3.3 LR schedule

**Genuinely undetermined. The two axes disagree and SCMD is extreme on both.**

| axis | source | verdict | scale / regime |
|---|---|---|---|
| tokens | `bergsma2025d2z` | Linear-D2Z > WSD > **cosine-10×** > InvSqrt > Constant | 111M–1.7B, single pass, µP |
| tokens | `hagele2024cooldown`, `hu2024minicpm` | WSD ≈ cosine, cooldown 5–20% | 124M–210M / 9M–170M, single pass |
| tokens | `ibrahim2024continual` §7.3 | cosine ≈ constant-then-anneal, *"all methods reach similar final validation loss"* | 405M/300B, single pass, from random init |
| **epochs** | **`defazio2024linear`** Table 4a | **cosine LOSES below 30 epochs and WINS at 30** | CIFAR-10 |
| epochs | `defazio2024linear` Table 4b | linear ≥ cosine by 0.002–0.014 nats, **no error bars** | 117M–3.5B C4, 10k steps |
| — | `chen2026augmentation` | WSD, no cosine arm | **150M, 100 epochs, fixed corpus** |

`defazio2024linear`: *"the cosine schedule begins to under-perform the linear decay schedule … when
training for less than 30 epochs"* — i.e. **cosine's advantage is what long training buys, and SCMD
runs 100 epochs.** Its LM arm's margins (0.002–0.014 nats, unreplicated) are at or below the seed
floor `picard2021seed` predicts.

Two corrections that remove the easy answers:

- **WSD's free lunch is refuted.** `shen2024powerscheduler`: *"although the WSD scheduler could, in
  theory, continue in the stable phase forever, the optimal learning rates are different for
  different amounts of training tokens … the WSD scheduler still faces the same issue as the cosine
  scheduler."* A P4 paragraph reading "WSD, so the step count does not matter" repeats a refuted
  claim.
- **A schedule swap moves the peak.** `hagele2024cooldown`: *"the optimum lies slightly below at
  half of the optimal cosine maximum LR."* Swapping to constant+cooldown while keeping 6e-4/3e-4
  runs ~2× hot.

`singh2025infiniteschedule` adds the only evidence in the library that the flexibility is not bought
in loss — *"even in this pre-training phase, rapid annealing in the case of infinite schedule yields
a lower validation loss compared to the cosine schedule"* — but that is one sentence, one dataset,
one seed, 440M AR, in a paper about distribution shift SCMD does not have.

**Recommendation:** keep cosine→3e-5 as the default. If P4 wants to change it, do it **inside the
pilot**, cosine→3e-5 against linear→0 at matched peak and matched steps, **≥2 seeds per arm**, read
on verified pass@1 — because at 117M the published margin is smaller than the seed spread. The one
real reason to prefer a constant-plateau shape is **operational, not statistical**: node1 has been
crash-looping, a cosine commits to 301,400 steps, and a restart re-entering a constant phase has
nothing to re-warm (`gupta2023rewarm` §4.4, `ibrahim2024continual` §7.3).

### 3.4 Weight decay and its normalisation

**`wd = 0.1` is defensible at the pilot and half-strength at main, and the pilot is the tier R4
fires on.**

`loshchilov2019adamw` App. B.1, verified at line 629: `λ = λ_norm·√(b/(B·T))`, **T is the epoch
count** — the only rule in the library carrying it, and SCMD is at T=100. PyTorch decays by `lr·wd`,
so the paper's `λ` = `peak_lr × wd_torch`. Recomputed against **corpus_v2's 192,836** (the notes use
corpus_v1's 182,250; the conclusion is unchanged):

| tier | peak LR | wd | paper's λ | **λ_norm [d]** | measured optima |
|---|---|---|---|---|---|
| pilot-40M | 6e-4 | 0.1 | 6.0e-5 | **0.0329** | `λ_norm ∈ {0.025, 0.05}` |
| main-150M | 3e-4 | 0.1 | 3.0e-5 | **0.0165** | — 2× below the band |

Holding `λ_norm` fixed across tiers needs **`wd = 0.2` at main-150M**. As it stands the pilot→main
step changes the regularisation strength *by accident*, as a side effect of halving the LR.

`wang2025adamwwd`'s timescale reading agrees and sharpens it: `τ_iter = 1/(ηλ)` is **16,667 steps
(τ_epoch = 5.5) at pilot and 33,333 (τ_epoch = 11.1) at main** — the two tiers sit at different
timescales with the same λ, and *"the optimal weight decay increases with model width under µP
scaling of learning rate."*

**Three live contradictions on this line, all real:**

1. **`kim2026infinitecompute` says `wd = 0.1` is 8–32× too small** for the data-constrained regime:
   its tuned table is `wd = 0.8` at 150M and 1.6–3.2 above, with *"the optimal weight decay is 30×
   larger than standard practice"*. Regime: fixed 200M-token corpus, 8–16 epochs, decoder-only AR.
   This is SCMD's regime on the data axis and not on the epoch axis — and note its optimal **epoch
   count falls to 16**, not 100.
2. **`xue2023repeat` measured `wd` on top of dropout under repetition and got `Nan`** (Table 4, one
   cell, T5 enc-dec MLM, 2²⁷ tokens × 2⁸ epochs). SCMD runs `wd 0.1` *and* decoder dropout 0.1 —
   the exact cell. One cell, no diagnosis: instrument, do not act.
3. **`wortsman2023proxies` §3.2.2 says SCMD's λ is not the λ these papers mean.** PyTorch couples
   decay to the LR schedule (`θ ← θ − s_t·η(∆ − λθ)`), so **SCMD's `wd 0.1` decays with the cosine
   and is effectively ~0 by the end** — the opposite of what `bergsma2025d2z`'s timescale account
   wants, since weight decay's role is late. Their independent-decay λ is 1e-4; their coupled λ is
   0.1, and *"the two numbers are not comparable"*. `lingle2024mutransfer` §4.2.8 corroborates from
   the transfer side and adds the cheap workaround: no weight decay in the proxy sweep, decay in the
   target run.

`bergsma2025d2z` defends 0.1 for a different reason entirely — *"λ=0.1 emerges as good default
setting because, in synergy with a comfortable LR, λ=0.1 corresponds to an appropriate EMA
timescale"* — and `dangelo2024weightdecay` adds a third role: bf16 stability, *"weight decay
prevents divergence for LR 0.001 and enables stable bfloat16 training"*, with `clip 1.0` on in every
diverging run. **Weight decay is doing three different jobs in three different papers and SCMD's
spec records none of them.**

**Recommendation:** make weight decay one axis of the pilot's regularisation sweep
(`{0.1, 0.3, 0.8}`) crossed with decoder dropout, give the AR arm the same sweep, and record whether
`torch.optim.AdamW`'s coupled convention is intended. Set `wd = 0.2` at main if `λ_norm` is to be
held fixed — and say so, rather than inheriting 0.1 twice.

### 3.5 Effective batch and critical batch size

**SCMD's batch 64 is ~9× below every fitted critical batch, and the configuration is the one
`marek2025smallbatch` §5 names as the thing not to do.**

- `zhang2024criticalbatch`: `B* = 93.20·N^0.47` → **~570 sequences at 47M**, Chinchilla-optimal.
  And `B* = 621.341·N^0.087` at fixed data → **1.10× from 47M to 145M**. **Batch is the one
  hyperparameter SCMD can carry pilot→main essentially unchanged.**
- `li2025steplaw`: `B = 0.58·D^0.571` → **11,111 tokens at D = 31.6M**, 154,081 at D = 3.16B.
  SCMD's ~12,288 supervised positions/step sits **exactly on the unique-data reading** and 12.5×
  below the processed one.
- `mccandlish2018noisescale`: SCMD is almost certainly `B ≪ B_noise`, i.e. step-bound, not
  noise-bound — and the estimator is nearly free in the accumulation loop SCMD already has
  (`B_small` = micro-batch grad norm, `B_big` = accumulated). *"The critical batch size typically
  increases by an order of magnitude or more over the course of training"*, so a batch fixed at 64
  for 100 epochs is right at most once.

**Real contradiction, and it is live at P4.** `marek2025smallbatch`: *"We therefore recommend
avoiding gradient accumulation unless training on multiple devices with multiple model replicas"* —
SCMD has one device, one replica, so the exemption does not apply, and accumulation also costs the
gradient buffer. Against that, `morishita2017minibatch`: *"the largest mini-batch size that could be
loaded into the memory was the best"* (2017, LSTM NMT, batch ≤ 64). And against **both**,
`gates.toml`'s 2026-08-03 DEVIATION block: the pilot now peaks at **21.95 GB of node1's 24** at
`Lp = 80`, so the micro-batch must *fall*, which forces accumulation *up* to hold effective batch
64. **The memory constraint decides this, not the literature** — and `marek2025smallbatch`'s own
criterion (*"the smallest batch size that maximizes model throughput"*) is a measurement P4 must
take on node1 rather than a value to copy.

**`morishita2017minibatch` supplies one free constraint on `scmd.data`**: *"in the case of using
Adam, the learning curves greatly depend on the sorting method, but in the case of using SGD there
was little effect."* SCMD reshuffles per epoch, which is the good condition. Any future
padding-saving change that groups examples by a shared property (same file, same `|deps|`, bucketed
length) reintroduces their `TRG` sort, whose measured cost was convergence speed *and* final
accuracy, **under Adam specifically**.

### 3.6 Gradient clipping and spike control

**`grad_clip 1.0` buys nothing at SCMD's current LR and fails at the LR §3.2 recommends. These are
one decision.**

`kumar2025zclip` Table 2 (1B LLaMA, 50B tokens, one seed):

| peak LR | train loss, `c = 1.0` | train loss, adaptive | HellaSwag, fixed | adaptive |
|---|---|---|---|---|
| **3e-3** | **5.14** | **2.14** | **25.60** (chance) | **50.82** |
| 1e-3 | 2.34 | 2.18 | 43.01 | 49.30 |
| 5e-4 | 2.27 | 2.24 | 45.27 | 45.62 |
| 1e-4 | 2.46 | 2.46 | 33.92 | 34.12 |

Read the bottom half as the null it is. The mechanism is stated and is not exotic: *"The distribution
of gradient norms evolves over time—often decreasing in central tendency as the model converges"*, so
a constant threshold that clips correctly at step 1,000 under-clips at step 100,000.
**`li2025steplaw` puts SCMD's peak 2–10× low; raising it toward 1.4e-3–5.8e-3 walks straight into
the band where `c = 1.0` stops converging.**

Two further instruments, both cheap:

- `wortsman2023proxies` (2.4M–300M — SCMD's band): **max attention logit ≥ 1e4 predicted divergence
  in every case they saw**, and the output-logit divergence (`log Z`) is a *late*-training failure
  that `z-loss` with coefficient 1e-4 resolves. Under 100 epochs "late" is a multi-day stretch.
- `takase2025spike`: *"stabilizing the pre-training process requires two conditions: small sublayers
  and large shortcut"*, the second met by scaling embeddings by `√d` or putting a LayerNorm after
  the embedding lookup. **§5/§8.1 record no embedding scale.** *"such scaling is missing from recent
  implementations"* is a description of SCMD's spec. Caveat: this interacts with SCMD's **tied**
  vocab head, which the paper does not cover, and is R9's surface.

**SCMD-specific caveat nobody has measured:** the `1/t` NELBO weight is unbounded as `t → 0.001`, so
SCMD's gradient-norm distribution is **heavier-tailed by construction** than any AR study's. A
z-score threshold calibrated on AR norms would clip legitimate low-`t` steps.

**Recommendation, ascending cost:** (1) log the pre-clip gradient-norm series and its running
mean/variance from step 0 — free, and `defazio2024linear`'s refinement procedure,
`wortsman2023proxies`' divergence detector and `kumar2025zclip`'s z-test all want the same series;
(2) **stratify by `t`** before trusting any global statistic; (3) only then reconsider `c = 1.0`, and
only in the same commit that moves the peak LR.

### 3.7 EMA — decay, batch scaling, post-hoc, and which checkpoint

**`EMA 0.999` at batch 64 averages over ~0.35 of one epoch, and SCMD's data distribution has a
period of exactly one epoch. That is the finding; the fix is post-hoc EMA.**

- `busbridge2023scaleema`, the only decay↔batch *rule*: `ρ̂ = ρ^κ` for `B̂ = κB`. A large-batch
  0.999 quoted at 1024 becomes **0.999937 at batch 64** — a ~16,000-step horizon covering ~5.3
  epochs. SCMD's literal 0.999 is 1,000 steps, half-life 693 ≈ 0.23 epochs.
- `karras2024posthocema`, the only source treating EMA as a **diffusion** hyperparameter on a
  **generation** metric: optima at `σ_rel` 9–13% of training time, *"deviating from the common
  optimum of 13% is detrimental"*. At 301,400 steps that is a horizon of **~27k–39k steps,
  ρ ≈ 0.99996–0.99997 [d]** — two to three orders longer than the spec. Cross-modality
  extrapolation: a hypothesis, not a value.
- `moralesbrotons2024ema`: the EMA *"requires less learning rate decay"*, and in their runs it
  **peaks at ~75% of training and then deteriorates** as the LR decays onto zero. **The best EMA
  checkpoint is not the last one**, which makes "which checkpoint does R4 evaluate" a real question.
- `ajroldi2025averaging` (124M transformer, AdamW): the EMA's advantage is **large mid-run and
  ~nothing at the end** — *"we observe only minimal benefits in terms of final validation
  perplexity"* — and *"both excessively small and excessively large horizons can be suboptimal"*.
  Its grid tops out at β = 0.99; SCMD's 0.999 is extrapolated from it.

**Two contradictions, both real and both resolved by regime:** `hagele2024cooldown` reports EMA
*worse* than windowed SWA (one line, no decay stated) while `ajroldi2025averaging` says they match
*once β and ν are tuned jointly* — the later, larger study wins. And `zhang2024criticalbatch` finds
`constant+EWA` matches cosine *"especially for large batch sizes"* while `hagele2024cooldown` finds
averaging does not close the gap at smaller batch — consistent if averaging substitutes for decay
only once per-step gradient noise is already low, **which is an argument that SCMD needs the decay,
not just the EMA.**

**Recommendation: adopt post-hoc EMA and stop guessing.** `karras2024posthocema`: *"In practice, a
few dozen snapshots is more than sufficient for a virtually perfect EMA reconstruction."* P5's
checkpointer should write two pre-integrated power-function averages beside the raw weights; the
cost is disk, not compute, and it strictly dominates the `M`-fixed-shadow ladder because it also
answers profiles nobody thought of at launch. On a host that has been crash-looping and where the
pilot is now **2.39 days** (§8.1), answering "which EMA?" without a second run is worth the disk.

**Corollary confirmed at the longer horizon:** at a ~30k-step horizon the per-step EMA increment is
~3e-5 relative, still ~500× above fp32's 6e-8 resolution. **The float64 EMA shadow is
over-provisioned** (1.16 GB at main tier) — a choice, not a necessity, and the first thing to
reconsider if VRAM binds, with Kahan-in-fp32 as the cheaper equivalent (`zamirai2021bfloat16` §3.2).

**Unanswered anywhere, searched by two passes:** EMA under a *periodic* data distribution. The
literature selects the decay against a step count (`busbridge2023scaleema`) or total training length
(`karras2024posthocema`), never against a data period. **Genuine gap, and it is SCMD's.**

### 3.8 Dropout under repetition

**`0.1` in the decoder is on the right side of the evidence and matches no measured optimum;
`0.0` in the encoder is the better-defended half.**

| condition | source | verdict |
|---|---|---|
| single pass, plentiful data | `liu2025dropdropout` (BERT MLM + Pythia AR), `xue2023repeat` | dropout **hurts** at p=0.1 and 0.3 |
| heavy repetition | `xue2023repeat` (T5 enc-dec MLM, 2²⁷ × 2⁸) | dropout **helps, +1.2**, optimum **0.2–0.3** |
| diffusion, overfitting visible | `karras2024posthocema` §4 | helps at large sizes, **harmful at small** |
| data-constrained, tuned jointly | `kim2026infinitecompute`, `xu2026dataconstrained`, `gao2025whatmakes` | **weight decay is the bigger lever** |

`xue2023repeat`'s sign flip is exact: **−0.9 with plentiful data (64.5 → 63.6), +1.2 with repeated
data (61.7 → 62.9)**. SCMD sits in the repetition row. But its measured optimum is 0.2–0.3 at
Large/XL, and `karras2024posthocema` found dropout *harmful* in a small diffusion model — **two
sources push opposite ways on the same knob and the spec's 0.1 matches neither.**

Two SCMD-specific facts that neither source prices, both pushing toward *less* dropout: (a) SCMD
**resamples distractors every epoch**, so ~98% of the encoder's 5,248 positions are a fresh draw
each epoch — training-time augmentation in `chen2026augmentation`'s exact sense, at a scale far
beyond anything it tests; (b) `xue2023repeat`'s repetition is *literal*, SCMD's is not.

Free implementation detail worth taking: `xue2023repeat` Insight (9) — dropout off for the first
2¹⁵ of 2¹⁹ steps (**6.25%**) performs comparably and learns faster early. That is a
`dropout_start_step` and costs nothing.

**Recommendation:** make decoder dropout one axis of the pilot sweep (`{0.0, 0.1, 0.25}`) crossed
with weight decay, and **give the AR arm the same sweep** — see §5.4.

### 3.9 Precision

**The one numerics conclusion in the tier that should be treated as settled, and it is favourable.**

- `kumar2024precision` (465 runs to 1.7B): *"we use a BF16 model as the 'infinite-precision' model,
  finding no real difference if we use an FP32 model"*. **bf16 autocast costs nothing.**
- `zamirai2021bfloat16` decomposes where 16-bit hurts: *"nearest rounding for model weight updates is
  the sole convergence and model accuracy bottleneck"*, and *"if we store model weights in 32-bit
  precision without rounding during weight updates … the attained model accuracy matches 32-bit
  training."* That is **exactly SCMD's configuration**, stated as a measured decomposition.
- `micikevicius2018mixed` gives the mantissa arithmetic: FP16's 10 mantissa bits swamp at a
  weight:update ratio of `2^11 = 2048`; **bf16's 7 give `2^8`–`2^9` = 256–512**, so bf16 is 4–8×
  *more* prone, because it buys range with mantissa. With `|w| ≈ 1/√768 = 0.036` and AdamW update
  RMS ≈ 0.3, swamping begins around **`lr ≲ 2.3e-4` [d]** — which the cosine crosses roughly
  two-thirds of the way through the pilot and ~80% of the way through main.
- `zamirai2021bfloat16` Theorem 1 reaches the same place from a convergence bound whose floor
  **grows as the step size shrinks** — *"the opposite of the usual effect of diminishing the step
  size"*.

**Two independent arguments, same conclusion: the bf16 half of §8.1 is free and the fp32-master half
is doing all the work — for most of SCMD's cosine tail, silently, with no NaN and no gradient-norm
signal.** A standing reason never to trade the master copy for VRAM.

### 3.10 Repeated data — SCMD's actual regime

**This is the axis SCMD lives on, and the five sources on it do not agree. Reconciled:**

| source | what it measures | regime | verdict for SCMD |
|---|---|---|---|
| `muennighoff2023scaling` (held elsewhere) | `R_D* ≈ 513` — repeated tokens retain value | ≥1B, single-corpus repeats | **provenance now disputed** |
| `kim2026infinitecompute` | tuned optimum: **16 epochs at 150M**, wd 0.8 | 200M-token corpus, AR | *"These experiments disagree with the functional form of the decay-based scaling law in Muennighoff et al. … Their work … removes most runs that overfit when fitting their scaling law"* |
| `hernandez2022repeated` | **double descent with a peak in the middle**; copying damaged **3× more** than test loss | 800K–800M AR, 90% repeated | instrument, do not predict |
| `xue2023repeat` | dropout +1.2 under repetition; wd on top → `Nan` | T5 enc-dec MLM, 2⁸ epochs | closest objective |
| `chen2026augmentation` | unaugmented AR **bottoms out at epoch 16** and rises for 84 more | **150M, 75M tokens, 100 epochs** | closest regime |

**They reconcile like this.** `kim2026infinitecompute` and `chen2026augmentation` agree
independently that an **AR** model in this regime is done around epoch 16 — which is not a
contradiction of `muennighoff2023scaling` so much as a demonstration that its fit dropped the runs
that show it. `hernandez2022repeated` supplies the *shape* (non-monotone, peak in the middle) and
says the harmful region moves with model size, so SCMD's 100× repetition of 100% of the corpus is
**inside the region measured dangerous at 800M and outside every region measured for a smaller
model** — a reason to instrument, not a prediction. `xue2023repeat` says the mitigation is dropout
and that it mitigates without removing the penalty.

**Three things fall out, all free:**

1. **The R4 prediction is about trajectory shape, not endpoints.** If C2 is right, the diffusion
   arm's advantage appears as *still improving at epoch 100*, not as a lower loss at epoch 16.
   **Both arms' full trajectories must be logged and plotted.** A comparison of final numbers could
   miss the effect or attribute it to the wrong cause. `vicentino2026controlled` (G.5, single-author,
   one seed — treat as one observation) reports exactly this asymmetry at 123M/163M: *"AR converges
   faster and begins overfitting by step 14,000, while MDLM converges more slowly and is still
   improving at step 20,000."*
2. **A free supervisor condition.** `hernandez2022repeated`: *"the peak performance hit coincides
   with where the train loss on the repeated data approaches zero."* For SCMD, **train loss IS the
   loss on repeated data**, so the train-loss→0 crossing while held-out loss turns up is the
   published early-warning signature, and P5's metric store already emits both.
3. **A warning aimed precisely at SCMD's architecture.** Repetition damages **copying 3× more** than
   test loss (induction heads 32% vs 15% in effective-model-size terms). **SCMD's pointer head is
   mechanically a copying head.** If the damage concentrates the same way, validation loss will
   understate it ~2× — and R4's gate is pass@1, which for once cuts in SCMD's favour, since pass@1
   would see the damage that loss hides.

**Nothing in the library tunes wd/dropout/LR for a *diffusion* arm under repetition.** That remains
open.

### 3.11 Loss normalisation under accumulation

A specification risk, not a stability risk — and the null hypothesis has moved.

- `naveriani2026asrdlm` is the only archived head-to-head of the three normalisers **inside a
  masked-diffusion model**: *"Sample-level normalization weights each Monte Carlo sample equally,
  whereas global normalization weights each predicted token equally. As shown in Figure 3, they
  significantly improve WER over sequence-length normalization"* — measured 4.73% → 4.59%.
  **Load-bearing caveat: this is a score, not a gradient**, and it is taken at a fixed `t = 0.5`, so
  it never exercises the low-`t` end where SCMD's `1/t` weight is unbounded.
- `morishita2017minibatch` states SCMD's exact worry — *"the scale of the losses will vary greatly
  from mini-batch to mini-batch, which could be potentially detrimental to training"* — tests it, and
  reports a null: *"Mini-batch units do not effect to the training process."*

Together: **which objective am I optimising** is open; **will this diverge** is answered no. P5's
1e-5 accumulation-exactness test checks *equivalence*, not correctness — both normalisers pass it.
The pre-registration should read "per-example, per `sahoo2024mdlm` eq. (10), and here is the measured
alternative we are declining, and why."

---

## 4. §8.1 audited line by line

**Centrepiece 1.** Every hyperparameter `whitepaper.md` §8.1 (lines 1268–1300) states, against the
library. "Contradicts" means a source measures a different value in a regime it argues is
comparable; "bounds" means the source constrains it without naming a replacement.

| # | §8.1 line | value | library verdict | key · figure |
|---|---|---|---|---|
| 1 | optimiser | AdamW, fused | **SUPPORTS** | `wen2025optimizers` (alternatives 1.4×→1.1× with scale), `marek2025smallbatch` (all optimizers tie at small batch), `choi2019comparisons` (inclusion hierarchy) |
| 2 | β1 | 0.9 | **CONTRADICTS** | `orvieto2025secretsauce`: *"we recommend adopting [β1 = β2]"*, 582 tuned runs at 160M; *"(0.9, 0.95) is quite suboptimal"* at 410M |
| 3 | β2 | 0.95 | **CONTRADICTS ×3** | `ma2021warmup` (inconsistent with warmup 2,000 by **50×**); `marek2025smallbatch` (**21–43×** shorter half-life than the recipe it came from → wants 0.9976–0.9988); `orvieto2025secretsauce` (measured suboptimal) |
| 4 | eps | 1e-8 | **SUPPORTS** (newly) | `everett2024exponents`: underflow is a *width* phenomenon, gradient norms reach 1e-8 near **1.2B**; SCMD is 47M/145M. Closes `choi2019comparisons`' flag |
| 5 | weight decay | 0.1 | **CONTRADICTS ×2, BOUNDS ×2** | `kim2026infinitecompute` (tuned **0.8** at 150M, *"30× larger than standard practice"*); `loshchilov2019adamw` (λ_norm 0.0329 pilot / **0.0165** main vs measured band 0.025–0.05 → **wd 0.2 at main**); `wortsman2023proxies` (PyTorch's coupled λ decays with the cosine — different quantity); `xue2023repeat` (`Nan` with dropout) |
| 6 | peak LR | 6e-4 pilot / 3e-4 main | **CONTRADICTS ×2** | `li2025steplaw`: **1.4e-3–5.8e-3** pilot, 6.2e-4–2.6e-3 main → **2–10× low**; `wen2025optimizers`: 6e-4 *is* the named under-tuned GPT-3 baseline, ~2× available at 100–130M. *Ratio* 2.0 vs Step Law's 2.24 — **supported** |
| 7 | schedule | cosine → 3e-5 | **UNDETERMINED** | token axis says linear-D2Z (`bergsma2025d2z`); **epoch axis says cosine wins above 30 epochs** (`defazio2024linear` Table 4a) and SCMD runs 100. Nobody has measured ≤150M on a fixed corpus over many epochs. `hagele2024cooldown`: a swap needs **half** the peak |
| 8 | final LR | 3e-5 | **BOUNDS** | `hagele2024cooldown`: *"annealing to zero can hurt [downstream] metrics"*; the decay *ratio* differs between SCMD's tiers (1/20 vs 1/10) with no stated reason; `li2025steplaw`: the final-LR choice **moves the optimal peak** |
| 9 | warmup | 2,000 steps | **CONTRADICTS ×3** | `ma2021warmup` (**40** at β2=0.95); `chen2026augmentation` (**100** at 150M/100 epochs — SCMD's regime, verified Table 5); `gupta2023rewarm` (*"the amount of tokens used for warm-up does not significantly alter performance"*). Counterweights point the other way: `wortsman2023proxies` 5,000, `zhang2024criticalbatch` 25% — **both at 10²–10³× SCMD's batch** |
| 10 | grad clip | 1.0 | **BOUNDS** | `kumar2025zclip`: null at ≤5e-4, **non-convergence at 3e-3** — i.e. it fails exactly at the LR row 6 recommends. `dangelo2024weightdecay`: `clip 1.0` was on in every diverging run weight decay then fixed |
| 11 | precision | bf16 autocast + fp32 master | **SUPPORTS ×3** | `kumar2024precision` (bf16 = infinite-precision reference over 465 runs); `zamirai2021bfloat16` (*"sole … bottleneck"* is the weight update, fp32 masters match fp32 training); `micikevicius2018mixed` (bf16 swamps at 2⁸–2⁹, so masters rescue **~2/3 of the pilot's cosine tail [d]**) |
| 12 | EMA | 0.999, evaluate the EMA | **SUPPORTS the "evaluate it", CONTRADICTS the value** | `karras2024posthocema` (evaluating the EMA is right for a diffusion sampler; `σ_rel` 9–13% → **ρ ≈ 0.99996 [d]**, 2–3 orders longer); `busbridge2023scaleema` (large-batch 0.999 → **0.999937** at batch 64); `moralesbrotons2024ema` (**the best EMA checkpoint is not the last one**); `ajroldi2025averaging` (its grid stops at 0.99) |
| 13 | dropout | 0.0 enc / 0.1 dec | **enc SUPPORTS, dec CONTRADICTS** | enc: `liu2025dropdropout` masked/bidirectional arm prefers p=0, and SCMD's encoder input is already resampled per epoch. dec: `xue2023repeat`'s repetition optimum is **0.2–0.3**, `karras2024posthocema` finds dropout **harmful in a small diffusion model** — spec matches neither |
| 14 | effective batch | 64 (micro 32 × accum 2) | **BOUNDS ×3** | `zhang2024criticalbatch` **B\* ≈ 570** sequences at 47M (~9× above); `li2025steplaw` **B = 11,111 tokens** ≈ SCMD's 12,288 supervised (on the unique-data reading); `marek2025smallbatch` **recommends against accumulation on one device** — but `gates.toml`'s 21.95 GB peak forces it |
| 15 | epochs | 100 | **CONTRADICTS (for the AR arm)** | `kim2026infinitecompute` tuned optimum **16 at 150M**, falling with size; `chen2026augmentation` unaugmented AR bottoms at **epoch 16 of 100**. Both are AR; C2 is the claim that diffusion is different, and R4 is the test |

### 4.1 §8.1 values with nothing behind them

Three, and they are not the same kind of nothing:

- **`eps = 1e-8` — now defended**, by `everett2024exponents`, on the width axis. But **no source in
  the library measures epsilon against a `t`-dependent loss weight**, which is SCMD's actual
  exposure. Genuine gap; the cheap instrument is a supervisor assertion (log `min` gradient norm per
  `t`-bucket, assert ≥ 100×`eps`).
- **The two tiers' *different decay ratios* (1/20 pilot, 1/10 main)** follow from holding the floor
  at 3e-5 while halving the peak. No source defends this; `hagele2024cooldown` says peak and final
  LR *"should be set (and ideally swept over) independently"*. **Unsupported and almost certainly
  unintentional.**
- **The embedding scale.** `takase2025spike`'s condition (2) requires embedding std ≈ 1, met by a
  `√d` multiplier or a post-embedding LayerNorm; **§5/§8.1 record neither.** Not contradicted — just
  absent, in a spec that also ties the vocab head to the token embedding, which is the interaction
  R9 is about.

### 4.2 The pre-registration hole

**`config/gates.toml` pins no threshold for optimiser, β1, β2, eps, weight decay, peak LR, warmup
length, grad clip, EMA decay, or dropout.** The only related keys are:

```
[S11.thresholds]
lr_at_warmup_end = 3e-4   # §8.1, step 2000      <- encodes warmup 2000 AND peak LR 3e-4, implicitly
lr_floor         = 3e-5
ema_rel_err_max  = 1e-6   # a correctness check on the EMA recurrence, not a choice of decay
[S12.thresholds]
grad_norm_is_preclip = true
```

So thirteen of the fifteen §8.1 lines live **only in whitepaper prose**, outside the
pre-registration discipline this project applies to everything else. That is not an argument for
pinning them all — some should stay swept — but it does mean **P4 can change them without any file
recording that they moved**, which is the failure `gates.toml` exists to prevent. The commit that
re-pins peak LR / β / warmup should add them as a `[S9.thresholds]` block with the DEVIATION prose
the file already uses for the throughput pins.

---

## 5. R4's statistical adequacy

**Centrepiece 2. R4 is the kill gate, and as pinned it has 17–28% power at its own pre-registered
minimum effect.**

### 5.1 What is actually pinned

`config/gates.toml` `[S17]` — the R4 gate — is more specific than §9's prose:

```
mcnemar_p_max          = 0.01
pass1_gap_pp_min       = 2.0        # pre-registered effect-size guard
novel_premises_gap_pp_min = 0.0
n_theorems_min         = 1000
n_samples              = 64
deps_removed_ratio_max = 0.20  /  deps_removed_abs_pp_max = 5.0
shuffle_identical_frac_min = 0.995  /  opaque_rel_drop_max = 0.25
```

The comment states the reasoning: *"Unpaired SEs at n=1000, p~0.3 are ~1.45 pp each, so an unpaired
3-sigma rule would demand ~6 pp and discard a real win. Pairing is free … and McNemar uses it."*
**Pairing is the right move and the reasoning is sound as far as it goes. What it omits is that
McNemar's power depends on the discordance rate, not on the marginal accuracies** —
`card2020power` §3.1: *"the relevant data generating process … can be specified in terms of the
expected difference in accuracy between the models, ∆acc, and Pa, the expected proportion of
examples for which the models will have the same outcome."*

### 5.2 The power computation

Using Connor's exact McNemar sample-size form,
`n = [z_{α/2}√ψ + z_β√(ψ−δ²)]² / δ²`, with ψ the discordance rate (fraction of targets exactly one
arm proves), δ the pass@1 gap, α = 0.01 two-sided (the gate's own value), power 0.80:

**n required:**

| ψ | δ = 2 pp (the gate's floor) | 3 pp | 5 pp | 10 pp |
|---|---|---|---|---|
| 0.05 | 1,457 | 646 | 231 | 55 |
| 0.10 | **2,917** | 1,295 | 464 | 114 |
| 0.15 | **4,377** | 1,944 | 698 | 172 |
| 0.20 | 5,837 | 2,592 | 931 | 231 |
| 0.25 | 7,296 | 3,241 | 1,165 | 289 |

**At the pinned `n = 1000`:**

| ψ | MDE at 80% power | **achieved power at the gate's own 2 pp floor** |
|---|---|---|
| 0.05 | 2.41 pp | 0.600 |
| 0.10 | 3.41 pp | **0.282** |
| 0.15 | 4.18 pp | **0.173** |
| 0.20 | 4.83 pp | 0.122 |
| 0.25 | 5.40 pp | 0.095 |

**The two clauses `mcnemar_p ≤ 0.01` and `pass1_gap ≥ 2.0 pp` are jointly satisfiable at n = 1000
only if ψ ≤ 0.0343** — i.e. only if the two arms agree on **96.6%** of targets. Two provers sharing
a corpus, a tokenizer and an encoder *will* agree on the easy targets and the impossible ones, so
high agreement is plausible; but ψ ≤ 3.4% at pass@1 in the 5–20% band would mean the discordant cell
holds ~34 targets total, of which the win must be 20-vs-14 or better. **Nothing in the gate records
this constraint, and it is the constraint that decides whether the gate can fire.**

Two directional consequences:

- **A 2 pp true effect will almost certainly be recorded as "no effect"** — the gate's own floor is
  below its own MDE at every plausible ψ. That is R4 failing to fire on a real result.
- **`card2020power`'s Type-M warning is the mirror image and is the dangerous one for a kill gate:**
  *"If an experiment does show significant improvement on a dataset such as MRPC, the potential for
  Type-M error should make us skeptical that this improvement will generalize."* An underpowered
  experiment that *does* clear its threshold has, conditionally, **overestimated** the effect. R4
  authorises a 6.2-day main run.

### 5.3 What R4 needs, quantified

**Eval-set size.** `miller2024errorbars`' formula
`n = (z_{α/2}+z_β)²(ω² + σ_A²/K_A + σ_B²/K_B)/δ²` gives the same shape; with `K = 64` samples per
target the resampling terms are divided by 64 and are near-negligible, so ω² — the discordance — is
the binding term, exactly as above.

**Supply is not the constraint.** `reports/S8b-M2-dataset.json`: the file split holds out **9,817
test declarations** and the `novel_premises` split **9,641**. So n can be raised to ~5,000 without
touching the splits.

**Cost is the constraint, and it is affordable.** At `verify_per_s_min = 8.0`:

| n | checks (× 64 samples) | one arm | both arms |
|---|---|---|---|
| 1,000 (pinned) | 64,000 | 2.2 h | 4.4 h |
| 2,000 | 128,000 | 4.4 h | 8.9 h |
| **4,377** (80% power at 2 pp, ψ=0.15) | 280,128 | 9.7 h | **19.5 h** |

**Verification runs on CPU concurrently with GPU training.** Going from n = 1,000 to n = 4,377 costs
~15 CPU-hours and converts a 17%-power gate into an 80%-power one. **This is the single
highest-value, lowest-cost change available to R4.**

**Clustering makes it worse and nobody has priced it.** `miller2024errorbars` §2.2: *"the cluster
adjustment in our real-world example is far from trivial (up to 3X)."* SCMD's eval set is clustered
by construction — targets are drawn from mathlib **files**, and theorems in one file share imports,
notation and premises. An SE inflation factor `f` multiplies required `n` by `f²`:

| f | n at ψ=0.15, δ=2 pp |
|---|---|
| 1.0 | 4,377 |
| 1.5 | 9,848 |
| 2.0 | 17,507 |
| 3.0 | 39,391 |

At f ≥ 1.5 the required n **exceeds the entire held-out split**. **The honest response is not to
chase n but to raise δ**: pre-register the gate at a 5 pp effect (n ≈ 700–1,200 unclustered,
~2,500 at f=1.5) and say so, rather than to leave a 2 pp floor the design cannot resolve.
`card2020power`: *"proper experiment design requires specifying these parameters in advance of data
collection."*

### 5.4 Seeds — three variance sources, one of which is already closed

| source | evidence | SCMD's exposure | status |
|---|---|---|---|
| **pretraining seed** | `sellam2022multiberts` — 25 BERT-Base (110M, masked) seeds; original BERT falls **outside** the 25-seed range on 2 of 10 tasks, **in both directions**. `picard2021seed` — 10⁴ seeds, σ = 0.20–0.23 pts, **max−min 1.3–1.8 pts ≈ ±4σ** | **one run per arm** | **OPEN — the expensive one** |
| eval-set size | `miller2024errorbars`, `card2020power` | n = 1000, ψ unstated | **OPEN — §5.3** |
| **decoding seed** | `hochlehnert2025soberlook` — Pass@1 std **5–15 pp** over 20 seeds; *"Bootstrapping over 30 runs … should be considered a minimal standard"* | **already n_samples = 64** | **CLOSED — see below** |

**Correction to the pass-3 handoff.** Its Finding 5 lists the decoding seed as an unaddressed
exposure ("the sampler is stochastic; R4 reads pass@1 at k = 1"). **It is addressed.** `[S17]` pins
`n_samples = 64`, and pass@1 via `chen2021codex`'s estimator at k=1 is `c/n` — the mean over 64
independent decodes per target. That is **more than double** `hochlehnert2025soberlook`'s K ≥ 30
minimal standard, per target. What survives of the argument is narrower and still real: the
**temperature and unmasking rule** must be swept **per arm**, same budget, both reported — *"a
more reproducible estimate is associated with significant drops in measured performance"*, and
temperature alone moves accuracy by up to 15 points. A matched AR baseline evaluated at the
diffusion arm's temperature is not matched (`choi2019comparisons` at decoding time).

**The pretraining-seed budget has become 2.7× more expensive and neither prior pass knows it.**
Both handoff documents price 3 seeds/arm at "~5.4 days", derived from §8.2's 21.5-hour pilot.
`config/gates.toml`'s 2026-08-03 DEVIATION block re-pins the pilot at **41.9 epochs/day = 2.39 days
for 100 epochs**, and records that the two arms **cannot share the 24 GB card** (21.95 GB peak), so
they run sequentially:

| seeds per arm | runs | GPU-days |
|---|---|---|
| 1 (as planned) | 2 | **4.8** |
| 2 | 4 | **9.5** |
| **3** | 6 | **14.3** — *not 5.4* |

**Recommendation: 2 seeds per arm (9.5 GPU-days), not 3.** `agarwal2021precipice` makes that a
method rather than a shortfall — *"As a practical solution that is easily applicable with 3-10 runs
per task, we identify three statistical tools"* — but its own floor is 3, and at 2 the honest
output is a spread, not an interval. The trade is explicit: 9.5 days buys the ability to say
"diffusion beat AR by X against a seed spread of Y"; 4.8 days buys a number that
`sellam2022multiberts`' opening sentence says is *"a property of two artifacts, not of two
procedures"*.

**Report format, from `agarwal2021precipice`, and it is free once the runs exist:**

1. **Stratified bootstrap over targets *and* seeds jointly**; report a 95% interval on the pass@1
   difference. McNemar stays as one line beside the interval, not as the verdict.
2. **Average probability of improvement** — *"how likely it is for X to outperform Y on a randomly
   selected task"*. For a two-arm gate this is the most legible statistic available: it is literally
   what "beats a matched autoregressive baseline" means in words, needs no effect-size assumption,
   and degrades gracefully at N = 2–3.
3. **`mollersen2025multiplicity`'s guard**: R4 is a pre-registered, single, directional comparison —
   the one shape multiplicity does not corrupt — **provided it is decided before the five §9
   ablations are read** and is not silently replaced by "the best ablation beat AR". The good news:
   *"dependency and non-identical θs reduce the bias"*, and SCMD's variants share a corpus, an
   encoder and a tokenizer, so they are strongly dependent. The bad news: *"multiplicity
   considerations must be treated with full attention starting at m = 2"*, and the bias scales as
   `√(θ(1−θ)/n)` — **so a small eval set makes the winner's-curse bias larger too**. Same cause,
   same fix as §5.3.

**An R4 that fires on a difference smaller than its own interval has not fired.**

### 5.5 What "matched" must mean

Five sources, five different constraints, and **they cannot all be satisfied at once. §9 must say
which match it is making.**

| source | constraint | consequence for SCMD |
|---|---|---|
| `vicentino2026controlled` (123M/163M, one seed — treat as one observation) | *"The MDLM model has 31.6% more parameters than the AR model … the MDLM requires a timestep embedding module … adding parameters with no AR counterpart"* | §9 says "same premise encoder, same parameter count, one flag" — **three constraints, at most two can hold** |
| `nie2025smdm` (IsoFLOP, to 1.1B) | *"MDMs still require approximately 16 times more computational resources than ARMs"*; *"The optimal size of MDMs is approximately half that of ARMs"* | a **parameter-matched** pair puts the AR arm nearer its own optimum. Direction is *against* SCMD's hypothesis — the safe direction for a kill gate, but it is not "matched" |
| `nie2025smdm` (the architectural match to copy) | *"the encoder's self-attention does not use a causal mask. All other architectural settings … remain consistent in both models"*; same tokenizer both arms | adopt verbatim |
| **`xu2026dataconstrained`** | at `wd = 0.1` diffusion wins 3.60 vs 3.88; **with weight decay tuned the AR arm wins 3.42 vs 3.48** | **one hyperparameter, held at the same "matched" value in both arms, decides the direction of the headline** |
| `choi2019comparisons` | *"the hyperparameter search space may be the single most important factor explaining the rankings"* | a matched AR baseline that inherits the diffusion arm's LR, wd, β2 and warmup **is not matched** |
| `peng2025dlmefficiency` | report **FLOPs per generated proof** and **throughput under a fixed resource constraint**, not "same parameter count" | and note its measurement that DLM throughput degrades most with a **long prompt and short generation** — SCMD's 5,248-position encoder / 384-position decoder is that corner exactly |
| `xue2025anyorder` (G.1) | the AR/MDM comparison is architecturally confounded | §9 already concedes the fixed-order AR baseline is the weaker test |

**`xu2026dataconstrained` is the one that can invalidate R4 outright**, and it is the same fact as
§3.4 and §3.8: SCMD's `wd = 0.1` is the untuned value this paper identifies as *the confound*, and
SCMD plans to hand it to both arms. **If the diffusion arm carries dropout and a weight decay the AR
arm does not get to re-tune, R4 is manufacturing its own result.**

**The affordable form of compliance is one shared tuning axis, not a grid.** Sweep **peak learning
rate** independently per arm — the one hyperparameter every source in this tier agrees dominates —
with the same budget, and report both. That costs 3 short smoke runs per arm at 20 epochs (§9's own
smoke tier, `[S16]`), not 6 full pilots.

---

## 6. Transfer, priced

Every recommendation with its validation scale, data regime and objective, and whether it reaches a
47M/145M encoder–decoder masked-diffusion model, 100 epochs on a repeated 31.6M-token corpus, one
4090.

| recommendation | validated at | regime | objective | transfers? |
|---|---|---|---|---|
| **keep AdamW** | 30M–1.2B | single pass | AR CE | **yes** — the small-batch tie (`marek2025smallbatch`, 30M) straddles SCMD |
| **β1 = β2 ≈ 0.99** | 160M / 410M | single pass, Chinchilla | AR CE | **partly** — batch 21–86× larger; the *relation* is measured, the *level* is a rule |
| **warmup 500** | 40 (rule) / 100 (150M, 100 ep) / 5,000 (2.4M–300M) | mixed | mixed | **partly** — the spread tracks batch size, and SCMD's is the smallest; `chen2026augmentation` is the only same-regime datum |
| **sweep peak LR, do not adopt a formula** | 3,700 models to 1B / 130M–1.2B | single pass | AR CE | **direction only** — `D` is undefined at 100 epochs (4× swing), and the `1/t` weight changes the gradient scale |
| **keep cosine unless the pilot says otherwise** | 111M–3.5B (tokens) / CIFAR-10 (epochs) | single pass | AR CE / vision | **undetermined** — the epoch-axis measurement is *vision*, the token-axis is AR; SCMD's cell is unmeasured |
| **wd 0.2 at main if λ_norm is held** | CIFAR-10 / ImageNet32×32 | multi-epoch | image classification | **rule only** — the formula carries `T`, which is why it is quoted; the λ_norm band is a vision measurement |
| **sweep wd {0.1, 0.3, 0.8}** | 150M–1.4B | fixed 200M-token corpus, 8–16 ep | AR CE | **strong** — closest data regime in the library; epoch count differs 6× |
| **post-hoc EMA, σ_rel-parameterised** | ImageNet-512 | single pass | **image diffusion, FID** | **methodologically yes, numerically no** — the only generation-metric EMA evidence, wrong modality |
| **EMA horizon ≫ 0.999** | ResNet/ViT/CTC (rule); EDM (values) | single pass | classification / FID | **rule yes** (`ρ̂=ρ^κ` is a trajectory-preservation theorem); **values no** |
| **bf16 + fp32 masters** | 465 runs to 1.7B; FP16 vision/speech | single pass | AR CE / vision | **yes** — the mantissa argument is arithmetic; two independent lines agree |
| **decoder dropout sweep {0, 0.1, 0.25}** | T5 250M–2.8B, 2⁸ epochs | **repeated** | **enc-dec MLM** | **strong** — closest architecture *and* objective in the lane; not diffusion |
| **log grad norms, stratified by `t`** | 1B (ZClip), 2.4M–300M (proxies) | single pass | AR CE | **instrument yes, thresholds no** — the `1/t` weight makes SCMD's distribution heavier-tailed by construction |
| **2 seeds/arm + bootstrap intervals** | 110M masked (25 seeds); RL suites | — | classification / RL | **method yes, magnitudes no** |
| **n ≈ 2,500–4,400 eval targets** | derived here from `card2020power`/`miller2024errorbars` | — | — | **yes** — it is arithmetic on SCMD's own pinned α, δ and n |

**Resting only on ≥1B single-pass decoder-only AR evidence, and flagged as such:** `liu2025muon`'s
2× (399M–822M, compute-optimal); `bergsma2025d2z`'s schedule ranking (≥610M, µP);
`kumar2025zclip`'s clipping table (one 1B model, one seed, no error bars);
`shen2024powerscheduler`'s `γ` fit (µP, single pass); `takase2025spike`'s observed divergences (all
≥1.7B — the *conditions* are architectural and scale-free, the *spikes* are not);
`nie2025smdm`'s 16× (to 1.1B). None of these should move a spec line on its own.

**Below or straddling SCMD's scale, and therefore the load-bearing entries:**
`marek2025smallbatch` (30M validated at 124M), `wortsman2023proxies` (2.4M–300M — SCMD's exact
band), `sellam2022multiberts` (110M, masked, bidirectional), `hu2024minicpm` (0.009B–0.17B batch
law), `chen2026augmentation` (150M, 100 epochs, fixed corpus), `kim2026infinitecompute` (150M
tuned), `liu2025dropdropout` (110M BERT MLM), `ajroldi2025averaging` (124M transformer),
`kosson2024warmup` and `dangelo2024weightdecay` (124M).

---

## 7. The P4/P5 decision surface

### 7.1 P4 must decide, and the evidence says

| # | decision | evidence | recommendation | confidence |
|---|---|---|---|---|
| 1 | **β1/β2 + warmup as one pair** | §2 | `β1 = β2 = 0.99`, warmup 500; record the alternative declined | **high** — the status quo is inconsistent under a rule and named suboptimal by a measurement |
| 2 | **peak LR, and grad clip in the same commit** | §3.2, §3.6 | sweep `{6e-4, 1.2e-3, 2.4e-3}` in a 20-epoch smoke, **per arm**; log pre-clip norms stratified by `t` from step 0; touch `c = 1.0` only if the peak moves | **high on the coupling, low on the value** |
| 3 | **R4's eval-set size and effect-size floor** | §5.3 | raise `n_theorems_min` to ≥2,500 (≈9 CPU-hours more per arm) **or** raise `pass1_gap_pp_min` to 5.0 — and pre-register ψ | **high** — it is arithmetic on the gate's own constants |
| 4 | **seeds per arm** | §5.4 | 2 (9.5 GPU-days), report a stratified-bootstrap interval and the average probability of improvement | **medium** — the cost is 2.7× what the handoffs stated |
| 5 | **what "matched" means** | §5.5 | copy `nie2025smdm`'s architectural match; sweep peak LR **per arm**; report FLOPs/proof; state which of the three matches §9 makes | **high** |
| 6 | **weight decay at main** | §3.4 | 0.2 if `λ_norm` is held fixed; sweep `{0.1, 0.3, 0.8}` at pilot; record whether PyTorch's coupled convention is intended | **medium** |
| 7 | **encoder mask representation** | (G.1/G.2, restated because it gates the ms/step re-pin) | check `flex_attention` / `(B·K, Lp)` reshape **before** re-deciding model size | **high** |

### 7.2 P5 must build

- **The gradient-norm series, logged pre-clip and stratified by `t`, from step 0.** One series,
  four consumers: `kumar2025zclip`'s z-test, `wortsman2023proxies`' divergence detector,
  `defazio2024linear`'s schedule refinement, and `everett2024exponents`' epsilon-underflow assertion
  (`min` norm per `t`-bucket ≥ 100×`eps`).
- **Post-hoc EMA snapshots.** Two pre-integrated power-function averages beside the raw weights;
  the cost is disk, not compute (`karras2024posthocema`).
- **The repetition supervisor condition.** Train-loss→0 crossing while held-out loss turns up
  (`hernandez2022repeated`). Free — the store already emits both.
- **Both arms' full loss trajectories, plotted, not just endpoints** (§3.10).
- **`B_simple` in the accumulation loop.** One extra `.norm()` per micro-step
  (`mccandlish2018noisescale`); measure it **with and without** the `1/t` weighting, or the diffusion
  variance and the data variance cannot be separated.
- **The loss-normaliser pre-registration**, naming which of the three (§3.11) is the objective and
  which measured alternative is being declined. The three differ by a scalar per example, so all
  three can be computed from one forward pass and logged together from step 0.
- **Bitwise resume including the scheduler**, with a performance justification and not only a
  reproducibility one (`gupta2023rewarm` §4.4: the transient survives with the data held fixed, so it
  is optimizer dynamics).

### 7.3 Genuinely undetermined — do not manufacture an answer

1. **The schedule at ≤150M on a fixed corpus over many epochs.** The token axis and the epoch axis
   disagree, SCMD is extreme on both, and the crossover has never been measured in SCMD's cell.
2. **EMA under a periodic data distribution.** Searched by two passes with six phrasings; nothing
   exists. The literature selects the decay against a step count or a total length, never against a
   data period, and SCMD's is exactly one epoch.
3. **Regularisation tuned for a *diffusion* arm under repetition.** `gao2025whatmakes` decomposes
   the advantage, `xu2026dataconstrained` tunes the *AR* arm. Neither produces a recipe.
4. **Loss normalisation at *gradient* time for a masked-diffusion objective.**
   `naveriani2026asrdlm` measures it at scoring time; nobody measures it at gradient time.
5. **Adam's `ε` against a `t`-dependent loss weight.** Instrumentable cheaply, expensive to discover
   late.
6. **The discordance rate ψ between a diffusion prover and a matched AR prover.** Unmeasurable
   before the smoke run, and it is the parameter R4's power turns on. **Measure it at `[S16]`'s
   20-epoch smoke and re-pin `[S17]` before the full pilots.**

---

## 8. Problems found in files this review may not edit

Reported, not fixed. Each is checkable.

### 8.1 Stale wall-clock figures (highest impact)

`config/gates.toml`'s 2026-08-03 DEVIATION block re-pins the pilot at **41.9 epochs/day → 2.39 days
for 100 epochs**, and records that the two R4 arms cannot co-reside on the 24 GB card. Not yet
propagated:

- `CLAUDE.md`: *"**pilot-40M** (47.0M params, 100 epochs in 21.5 h)"* and *"a multi-day pilot-40M"*.
- `whitepaper.md` §8.2 line 1300: *"100 epochs in **21.5 hours**"* — flagged as inheriting §5.4's
  supersession, so this one is honest, but the number is 2.7× wrong.
- `whitepaper.md` §11: P2 *"2 × 21.5 h"*; total *"~1 week, of which 43 hours is GPU"* — the true
  figure is 4.8 GPU-days for one seed per arm.
- **Both G.4 handoff documents** price 3 seeds/arm at "~5.4 days"; the correct figure is **14.3**.

### 8.2 `[S11.thresholds]` steps are computed from corpus_v1

`steps_per_epoch = 2848  # §8.1 [d] = ceil(182250 / 64)` and `total_steps = 284800`. Against
corpus_v2's 192,836 the correct values are **3,014** and **301,400** (+5.8%). The file's own S9
DEVIATION comment already says examples/epoch moved; S11's pins have not followed. `lr_at_warmup_end`
and `lr_floor` are unaffected, but any schedule pinned to `total_steps` is 5.8% short.

### 8.3 The library states steps/epoch two different ways

`notes/busbridge2023scaleema.md` computes against **2,848** steps/epoch (corpus_v1);
`notes/wang2025adamwwd.md`, `notes/ajroldi2025averaging.md` and `notes/bergsma2025d2z.md` against
**3,013** (corpus_v2, floor rather than ceil — the exact value is 3,014).
`notes/karras2024posthocema.md` uses **284,800** total steps. All the *conclusions* survive; the
arithmetic disagrees by 5.8% across four notes in one lane. Not a quote error, so not edited.

### 8.4 An ambiguous antecedent that has propagated

`notes/ma2021warmup.md`: *"2,000 is the value the rule returns at β2 = 0.999 — which is exactly what
`chen2026augmentation` uses at 150M on 100 epochs of a fixed corpus."* The antecedent is the β2.
`chen2026augmentation` uses **100** warmup steps (verified, Table 5), not 2,000 — it violates
`ma2021warmup`'s rule by 20× in the *opposite* direction. The sentence invites the reading that the
closest-regime run endorses warmup 2,000; it does not. **This materially weakens option 2 of the
warmup fork** (see §2.2). CLAUDE.md's own phrasing of the same finding is correct and unambiguous.

### 8.5 One note's summary line is stale after pass 3

`notes/wortsman2023proxies.md`: *"Their defaults match SCMD's `β2 = 0.95`, `eps 1e-8`, `clip 1.0`
exactly — the one part of §8.1 this lane found nothing against."* Pass 3 added
`orvieto2025secretsauce` (β2) and `kumar2025zclip` (clip 1.0), both of which bear against exactly
those lines. The quoted material is verbatim and correct; only the editorial gloss is out of date.
Not a transcription error, so not edited.

### 8.6 §8.1's decay ratio differs between tiers with no stated reason

Pilot 6e-4 → 3e-5 is 1/20; main 3e-4 → 3e-5 is 1/10. `hagele2024cooldown` says peak and final LR
*"should be set (and ideally swept over) independently"*, and `li2025steplaw` says the final-LR
choice moves the optimal peak. The asymmetry looks like an artefact of holding the floor fixed while
halving the peak.

### 8.7 Coverage-matrix rows the merger should add

Beyond the pass-3 list: **§8.1 warmup** has no row despite three contradicting sources; **§9/R4
statistical adequacy** has no row at all, and after §5 it is the highest-value one in the table
(primary `card2020power` / `miller2024errorbars`, bounds `agarwal2021precipice` /
`mollersen2025multiplicity` / `sellam2022multiberts` / `hochlehnert2025soberlook`).

---

## 9. Review method

- `python -m pytest tests/unit/test_refs_quotes.py -q`, twice (before and after the parent's bib
  merge landed): 191 passed, then **243 passed**.
- The test's own `_verbatim_fragments` / `_found_in_pdf` driven directly over the 45 lane keys and
  the 16 G.5 keys: **555 + 217 fragments, 0 unreproducible**.
- An independent sweep of the 153 fragments the test's `MIN_FRAGMENT = 24` floor discards, isolating
  the 55 containing digits; the 6 load-bearing ones verified by hand with
  `pdftotext -q references/pdf/<id>.pdf - | grep -n`.
- All 45 lane notes read in full; the 16 G.5 notes read for the R4 and "matched" surfaces.
- `whitepaper.md` §8.1/§8.2/§9/§10/§11 and `config/gates.toml` `[S9]`, `[S11]`, `[S12]`, `[S14]`,
  `[S15]`, `[S16]`, `[S17]`, `[S18]` read directly.
- Every arithmetic claim in §2, §3.2, §3.4, §3.7, §5 and §8 recomputed from the sources' own stated
  formulae rather than copied from the notes: `2/(1−β2)`; the token half-life
  `t½ = (B·T)·ln½/ln β2`; Step Law `η = 1.79N^(−0.713)D^(0.307)` and `B = 0.58D^(0.571)`;
  AdamW's `λ = λ_norm√(b/BT)`; `τ_iter = 1/(ηλ)`; the EMA scaling rule `ρ̂ = ρ^κ`; Connor's McNemar
  sample size `n = [z_{α/2}√ψ + z_β√(ψ−δ²)]²/δ²`; and the run/eval budgets from `gates.toml`'s
  re-pinned `41.9 epochs/day` and `verify_per_s_min = 8.0`.
- Scratch under `$CLAUDE_JOB_DIR/tmp/g4review/`. **Notes edited: none.**
