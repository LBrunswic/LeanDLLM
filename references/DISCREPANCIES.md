# Citation audit — SCMD whitepaper v1.0

Every external claim in `whitepaper.md` was checked against the primary source, working from the
archived PDFs in `pdf/`, not from abstracts or search snippets. Findings below, worst first.

**Headline: no citation is fabricated.** All 11 arXiv IDs in Appendix B resolve to real papers,
including the four post-cutoff ones (`2606.19315`, `2606.12594`, `2605.16829`, `2601.15593`). Every
load-bearing number — 43.0%, R_D\* 513/32, 6M/303M/13B, `C_crit ≈ 192·U^2.174` — is confirmed
verbatim in the source. The defects are in *attribution, framing, and completeness*, not invention.

Items marked ✅ **APPLIED** were fixed in `whitepaper.md`. The pre-correction text is preserved at
`whitepaper.v1.0.orig.md`.

---

## 1. §2.2 — the 8192→4096 context wall is misattributed ✅ APPLIED

**Whitepaper said:** "SCMD does not inherit Pythagoras-Prover's 8192→4096 context wall, because that
wall belonged to a 4B model."

**Source says** (`leang2026pythagoras`, §5):
> "Pythagoras-Prover-4B converges stably at the 8,192-token context used throughout this work,
> whereas the same setting **destabilises diffusion training**, producing sustained high gradient
> norms well past warm-up; reducing the context budget to 4,096 tokens recovers stable convergence.
> To isolate this effect, we re-train the **autoregressive** Pythagoras-Prover-4B at the matched
> 4,096-token context and **observe a large performance drop**, indicating that a clear bottleneck is
> the context length forced by the diffusion regime."

The cause given is the **diffusion objective's instability as target length grows** — not parameter
count. The paper explicitly controls for size by re-training the *same-size AR* model at 4096 and
finding it also degrades. So the whitepaper's escape argument ("it was a size problem, and we are
smaller") is not supported by its own source. This is the most substantive defect found: it retires a
risk that the source does not retire.

**Note this cuts against §5.2's confidence** that `Ly = 384` and the block-diffusion scale-up path
are safe. Length-driven diffusion instability is a live risk at any size and belongs in §10.

## 2. §1 claim C3 — "the only architecture that can do localised proof repair" is overstated ✅ APPLIED

`first2023baldur` (ESEC/FSE 2023) repairs whole proofs with an **autoregressive** model conditioned
on the proof assistant's error message, gaining +8.7% of theorems over Thor. AR provers demonstrably
repair. The mechanical claim ("an AR decoder cannot repair a token without regenerating everything
after it") is true; the architectural claim ("the only architecture that *can*") is not.

C3's defensible form is about **locality and cost**: re-denoise exactly the failing span, with
bidirectional context, using the same network and no second model. Both Diffusion-Proof
(`dLLM-Corrector-7B`) and Baldur need a separately trained repair model — that is the real
comparison, and it survives.

## 3. §1 C2 / §2.3 — two different R_D\* values are conflated ✅ APPLIED

**Whitepaper said:** "autoregression saturates by ~4–15 epochs (R_D\* ≈ 32)".

Three numbers from two papers are fused into one parenthetical:
- **~4 epochs** — `muennighoff2023scaling`: "training with up to 4 epochs of repeated data yields
  negligible changes to loss".
- **15** — `muennighoff2023scaling`'s fitted `R_D* = 15.387756` (reported as 15.4 ± 7.3).
- **32** — `prabhudesai2025diffusion`'s *own independent AR re-fit*, 31.93.

Each is correct in isolation, but the sentence is internally inconsistent: R_D\* = 32 implies a
*longer* useful repetition horizon than 15, so "saturates by ~4–15 epochs" understates the very
figure it cites. §2.3 compounds this by using **15** ("the same arithmetic for AR (15 epochs) gives
N ≈ 24M") while §1 quotes 32 — using 32 would give N ≈ 50M, doubling the AR baseline's data-matched
size and weakening the 6.7× asymmetry claim in §1 C2.

**`muennighoff2023scaling` is the origin of R_D\* and was not cited anywhere.** Now added.

Also note `R_D = epochs − 1` in that paper's notation, so R_D\* = 15.4 means ~16.4 epochs.

## 4. §9 — the 43.0% comparison is looser than the whitepaper admits ✅ APPLIED

`zhu2025premise` confirms 43.0% verbatim, but with two qualifications the whitepaper omits:

- **It is an upper bound, not a score.** The paper's table footnotes it "*Performance upper bound,
  excluding errors." LeanHammer's realised results are **33.3%** (large model, cumulative) and
  **37.3%** (accumulated over model sizes). The whitepaper's "43.0% is the number to beat" reads as a
  rival system's headline; it is what LeanHammer reaches when *handed* perfect premises.
- **The premise sets are constructed differently.** LeanHammer's ground truth is the union of
  premises in the compiled **proof term** — kernel-level, i.e. definition **(b)** in whitepaper §3.1.
  SCMD deliberately chooses definition **(a)**, source-level. So the two "sufficiency" assumptions
  are not the same assumption. The whitepaper's existing caveat ("different premise-set
  construction") is right but understated — this is the specific reason.
- The paper separately warns its ReProver comparison is confounded because ReProver's ground truth is
  *next-tactic* premises while LeanPremise's is *whole-proof*. Any SCMD/ReProver comparison inherits
  this.

For scale context, `ren2025deepseekproverv2` reports **88.9% on MiniF2F-test** — a different
benchmark (competition problems, not library lemmas), so not comparable to 43.0%, but worth stating
so SCMD's contribution reads as architecture/efficiency rather than absolute SOTA.

## 5. §9 — the pass@32 eval budget assumes the biased estimator ✅ APPLIED

**Whitepaper said:** "pass@32 over ~1,000 held-out theorems is ~32,000 kernel checks … 1–2 hours".

That is n = k = 32. `chen2021codex`, which defines the metric, explicitly rejects this:
> "computing pass@k in this way can have high variance. Instead, to evaluate pass@k, we generate
> n ≥ k samples per task (in this paper, we use n = 200 and k ≤ 100) … and calculate the unbiased
> estimator"

At n = 64 for k = 32 the budget doubles to ~64,000 checks and 2–4 hours. Since kernel checks cost
1–5 s each (vs Codex's cheap unit tests), this is a real cost decision, not a footnote.

**⚠ CORRECTED 2026-08-02 — this entry is where an error entered the repo, and it propagated.** It
originally concluded "the unbiased estimator needs **n > k**", three lines under its own quote of
Codex saying `n ≥ k`. That constraint is not in the paper: Appendix A says unbiasedness holds "with
any number of samples n", classes the `n = k` degenerate case (Kulal et al.'s empirical estimate) as
unbiased, and Codex's reference implementation evaluates it (`if n - c < k: return 1.0`). What Codex
calls biased is the plug-in `1 − (1 − p̂)^k`. The claim reached `references/notes/chen2021codex.md`,
`whitepaper.md` §9 at four sites, and `plan/P7-eval/`. All are repaired; the **operational**
conclusion — budget n = 64 — stands, restated as the variance argument it always was. The lesson is
the one this file exists for: an audit entry is prose, and prose that restates a quoted constraint
can restate it wrong.

## 6. A3 — the strongest published challenge to C1/C2 is uncited ✅ APPLIED (as a §9 note)

`du2026a3` — "Autoregressive Models Rival Diffusion Models at ANY-ORDER Generation"
(arXiv:2601.13228) — argues AR models reformulated for any-order prediction match or beat diffusion
while keeping flexible decoding.

Bearing on the project: **§9's matched AR baseline is a fixed-order decoder.** R4 is the kill gate,
and it is decided by that baseline. If any-order AR is the real competitor, beating a left-to-right
AR decoder does not settle C1/C2. This does not refute SCMD — A3 is evaluated on QA / commonsense /
infilling, not combinatorial assembly over a presented set, and not in the repeated-epoch
data-constrained regime C2 is about — but the gate should know about it.

Per the agreed scope this is logged rather than expanded into a counter-evidence survey. A note was
added at §9; whether to add an any-order AR arm to the baseline is your call.

## 7. §1 claim C1 — the margin is task-dependent ✅ APPLIED

`ye2025beyond` confirms the sentence almost verbatim ("the 6M diffusion model outperforms both the
303M GPT-2 model trained from scratch and the pretrained 13B LLaMA model"), and all three parameter
counts. But:

| task | 6M MGDM | 303M GPT-2 | 13B LLaMA |
|---|---|---|---|
| Sudoku | **100** | 20.7 | 32.9 |
| Countdown-4 | **52.0** | 41.3 | **51.1** |

On Countdown-4 the win over 13B LLaMA is **0.9 points**. "Beat" is fair in aggregate; it is not
uniform dominance. Also: MGDM's gain is partly from its subgoal-imbalance reweighting, which SCMD
does not adopt — so SCMD does not automatically inherit this margin.

## 8. Appendix B — two titles are wrong, three references were missing ✅ APPLIED

- **`2606.12594`** was listed as "Pythagoras-Prover-Diffusion". Actual title: *"Pythagoras-Prover:
  Advancing Efficient Formal Proving via Augmented Lean Formalisation"*. It is an **AR-first family**
  (4B and 32B autoregressive); the diffusion variant is a **prototype** included for a controlled
  comparison across decoding paradigms. Calling it a diffusion-on-Lean paper overstates its
  commitment — though it does *not* undermine §1.1's point, since the diffusion arm is still a
  fine-tune, not from scratch.
- **`2605.16829`** was listed as "Constrained Diffusion for Code". That is the method acronym (CDC);
  the title is *"Constrained Code Generation with Discrete Diffusion"*.
- **`sahoo2024mdlm` (MDLM, arXiv:2406.07524) was absent** despite §6 and §8.1 being built on its
  parameterisation. Added.
- **`xin2025realprover`** was named in §1.1 with no arXiv ID. Added (2505.20613).
- **`arriola2025blockdiffusion`** (BD3-LM, 2503.09573) and **`wu2021int`** (2007.02924) were referred
  to descriptively ("block diffusion", "à la INT") without IDs. Added.

## 9. `C_crit ≈ 192 · U^2.174` — verified correct, provenance added ✅ APPLIED

Flagging this because it **looks** wrong and is not. `prabhudesai2025diffusion` §3.3 states:

> "The linear fit in log-log space is: log10 (U ) = 0.460 · log10 (C) − 1.050, so
> Ccrit (U ) = 2.12 × 10^1.956 · U 2.174 ."

`2.12 × 10^1.956 = 191.6`, with **U in raw tokens** — so the whitepaper's `192` is the paper's own
constant, not a rescaling. Independent re-derivation from the fit:
`log10(C) = (log10(U) + 1.050)/0.460 = 2.174·log10(U) + 2.283` → `C = 10^2.283 · U^2.174 = 191.7 · U^2.174`. ✔

Downstream arithmetic checks out: `192 × (3.16e7)^2.174 = 3.87e18` (whitepaper: ≈3.9e18 ✔) and
`1.33e19 / 3.87e18 = 3.44` (whitepaper: ~3.4× ✔).

The exact fit equation is now quoted in §7.2 so a future reader can verify without re-deriving.

*(An intermediate web lookup during this audit misreported the fit as `−7.052` / `2.12 × 10^15`,
which made the constant look 13 orders of magnitude off. The archived PDF settles it. This is the
reason the library stores PDFs rather than trusting retrieved summaries.)*

---

# Second pass — the risk-surface audit, 2026-08-01

Items 10–13 come from a pass over §10's *uncited* risks rather than over the whitepaper's external
claims. They are marked **⏳ NOT APPLIED** rather than ✅ APPLIED: `CLAUDE.md`'s rule is that
whitepaper amendments ride along with the stage that measures them, and every one of these belongs to
a stage that has not run. The reference library carries them now so the stage does not have to
rediscover them. **Do not apply these to `whitepaper.md` outside the stage named in each item.**

## 10. §9 / §10 R4 — a matched AR-vs-diffusion result in Lean exists, and the library never extracted it ⏳ NOT APPLIED — rides with S16/S17

The single most relevant published evidence for R4 was on disk in `pdf/2606.12594.pdf` from
2026-07-29 and appears nowhere: `grep -rn "63.25\|86.1\|74.6" references/ whitepaper.md CLAUDE.md`
was empty before this item.

**Whitepaper said:** nothing. §9 names `du2026a3` as the challenge to the *framing* and
`ren2025deepseekproverv2` as scale context. It cites no head-to-head.

**Source says** (`leang2026pythagoras`, §2.4 / Figure 5):

> "At pass@32 on MiniF2F-Test, Pythagoras-Prover-Diffusion-4B
> attains 63.25% with a block size of 32, demonstrating that diffusion-style iterative refinement is a
> viable decoding strategy for Lean proof generation; it trails the autoregressive
> Pythagoras-Prover-4B (86.1%) by roughly 23
> points."

**Read the figure before quoting the sentence.** Figure 5 has *three* bars, labelled
`Pythagoras-Prover`, `Pythagoras-Prover*` and `Pythagoras-Prover* (diffusion)`, valued **86.1%**,
**74.6%** and **63.2%**. The caption defines the star:

> "∗ denotes the setting where training tokens are restricted to 4096 and evaluation is
> performed solely at 8192 tokens."

and the body performs the control explicitly:

> "To isolate this effect, we re-train the autoregressive Pythagoras-Prover-4B at the
> matched 4,096-token context and observe a large performance drop,
> indicating that a clear bottleneck is the context length forced by the diffusion regime. A residual
> gap in favour of the
> autoregressive variant remains, which we attribute to the relative maturity of autoregressive
> foundation models: the
> Qwen backbone has been pretrained and post-trained far more extensively under the AR objective than
> under any
> diffusion objective, so the AR initialisation we fine-tune from is itself a stronger prior for Lean
> than its diffusion" — §2.4

So the prose's "roughly 23 points" compares diffusion against the **unrestricted** AR arm, while the
paper's own context-matched control gives **74.6 − 63.2 = 11.4 points**. ✔ Both numbers are the
paper's; only one of them is a matched comparison.

**Why this matters to R4, in both directions.** It is the closest published answer to R4's question —
same corpus, same harness, same 4B scale, in Lean — and diffusion loses. But the paper decomposes
its own gap into two causes, and **neither transfers to SCMD**:

- *Context length.* The binding constraint is an 8,192-token context that destabilises diffusion
  training. SCMD's decoder is `Ly = 384`, and set-conditioning is precisely the design that removes
  the need for a long context: `BASE` is presented, not recalled.
- *Backbone maturity.* The residual is attributed to fine-tuning from a Qwen backbone pretrained
  under the AR objective. SCMD is from scratch, so there is no AR-pretrained prior for the AR arm to
  inherit and the diffusion arm to lack. `notes/leang2026pythagoras.md` already recorded this
  argument; what it lacked was the numbers it explains.

**Proposed edit, for S16/S17 to apply with its own measurement in hand:** a §9 paragraph giving all
three figures, naming the context-matched 11.4-point gap as the honest comparison, and stating the
two reasons SCMD's setting differs. Writing "diffusion trails AR by 23 points in Lean" without the
control would overstate the case as badly as item 1 understated its own.

## 11. §5.3 and §10 R9 — "no precedent" is too strong, in two places ⏳ NOT APPLIED — rides with S9

**Whitepaper said**, at `whitepaper.md:599` (§5.3):

> "trained under a `1/t`-weighted masked objective, has no precedent we can cite."

and at `whitepaper.md:890` (§10, R9's action column):

> "rescale pointer logits at init; ablate a separate pointer-vs-vocab gate; no literature precedent to
> fall back on"

**Source says** (`see2017pointergen`, §2.2):

> "Next, pgen is used as a soft switch to choose between generating a word from the vocabulary by"

> "P(w) = pgen Pvocab (w) + (1 − pgen ) ∑i:w =w ati"

and (`merity2017pointersentinel`, Figure 1):

> "g is the mixture gate which uses the sentinel to dictate how much"

R9's own named remedy — *"ablate a separate pointer-vs-vocab gate"* — is a standard mechanism with
two well-known constructions, nine and ten years old. What has no precedent is the *conjunction*:
pointers emitted at arbitrary positions **in parallel**, mixed with vocab tokens in one softmax,
under a `1/t`-weighted masked diffusion objective. The sentence is right about the setting and wrong
about the remedy.

**Proposed edit:** narrow both strings to name the conjunction, and cite the two precedents for the
gate. **Both loci must move together** — correcting §5.3 and leaving R9, or the reverse, makes the
whitepaper contradict itself. `merity2017pointersentinel`'s construction is the cheaper ablation: a
sentinel is one extra column in `ptr_k` and leaves the `V + K_max` output dimension the shard schema
freezes untouched. Note it also moves S9's pre-registered init-pointer-mass band
`[0.5, 2.0] × K/(V+K)`, whose denominator changes when a sentinel joins the pointer softmax — so the
band must be re-derived before the ablation, not after.

## 12. §5.1 — the ISAB fallback is uncited, and the citation already exists ⏳ NOT APPLIED — rides with S9

**Whitepaper said** (§5.1, the cost-of-this-choice paragraph):

> "an ISAB-style encoder with a small number of inducing points is the fallback, at the cost of exact
> invariance becoming approximate."

ISAB — the Induced Set Attention Block — is `lee2019settransformer`'s own construction, and that key
is already in Tier B and already cited two paragraphs earlier in the same section for the attention
route to invariance. This is a one-word fix and is listed only so it is not lost.

## 13. §5.3 names "LeanPremise", which is not a bib key and not a paper in this library ⏳ NOT APPLIED

**Whitepaper said** (§5.3, on generalisation to unseen premises):

> "This is the failure mode LeanPremise had to solve with dynamic adaptation"

There is no `leanpremise` key in `scmd.bib`, no `notes/leanpremise.md`, and no Appendix B row. The
name resolves to no archived source. The two candidates in the library are `zhu2025premise` (Premise
Selection for a Lean Hammer, whose retriever is the LeanHammer premise server) and `yang2023leandojo`
(ReProver's retrieval-augmented premise selection); `mikula2024magnushammer` is a third possibility
by mechanism but is Isabelle, not Lean.

**Proposed edit:** identify the intended work and replace the bare name with its key, or drop the
clause. A named system with no resolvable citation is the defect this whole file exists to catch, and
it is the only one of its kind remaining in the whitepaper.

---

## Unsourced risks not in §10's risk table

Found while reading the sources; each is a plausible failure mode the whitepaper does not track.
**Not applied to `whitepaper.md`** beyond citations — these are design observations, your call.

| # | risk | source |
|---|---|---|
| a | **`<eos>`/`<pad>` early termination.** `nie2025llada` reports low-confidence remasking terminates early when the model is over-confident on padding. §6 uses fixed `Ly = 384` with a learned `<eos>` and `<pad>` tail plus confidence-ordered unmasking — exactly that configuration. A model that confidently fills the tail truncates proofs. | `nie2025llada` |
| b | **Pointer/vocab logit competition.** §5.3's joint softmax over `[vocab(32,768) ; pointer(64)]` trained under a `1/t`-weighted masked objective has no precedent. `vinyals2015pointer` is autoregressive, one pointer per step; parallel pointer emission under diffusion is untested. | `vinyals2015pointer` |
| c | **No cross-premise composition at encode time.** §5.1 forbids cross-premise attention for exact invariance and a 64× cost win. But two premises that are only useful *together* cannot be jointly encoded — all composition is deferred to decoder cross-attention. `lee2019settransformer` permits inter-element attention while staying equivariant; SCMD's choice is strictly stronger and pays an expressivity cost §5.1 does not discuss. | `lee2019settransformer` |
| d | **Block diffusion is not a free scale-up path.** `arriola2025blockdiffusion`'s central practical finding is high gradient variance requiring data-driven noise schedules. It also reintroduces left-to-right dependence *across* blocks, partially surrendering the bidirectional-repair property C3 rests on. §6 and R6 treat it as a drop-in. | `arriola2025blockdiffusion` |
| e | **BM25 over Lean statements may be too easy.** §7.1's `retrieval-hard` tier is lexical. Lean statements are short, symbol-dense, and share heavy boilerplate; semantically near-identical statements can have disjoint surface tokens. A lexical tier may not be hard. Consider a dense tier (cf. `xin2025realprover`'s LeanSearch-PS). | `robertson2009bm25`, `xin2025realprover` |
| f | **Cheap AR→diffusion adaptation is a strategic threat.** `wu2025fastdllmv2` converts a pretrained AR model to block diffusion with ~1B tokens of fine-tuning (500× less than training a diffusion LLM). A competitor could bolt premise conditioning onto an adapted model far more cheaply than training SCMD from scratch. R4 covers "diffusion loses to AR", not "from-scratch loses to adapted". | `wu2025fastdllmv2` |
| g | **`novel_premises` split not adopted.** `yang2023leandojo` independently identified §7.3's exact leakage mode and mitigates it with a split requiring test proofs to use ≥1 premise never seen in training. For a model with a *pointer head over premises*, this is arguably the sharpest test of R1 memorisation — sharper than file or temporal splits. | `yang2023leandojo` |
| h | **Chinchilla is applied outside its fitted regime.** `hoffmann2022chinchilla` fits ~20 tokens/param on *unique, single-epoch* data. §2.3 applies that ratio to 100× repeated token-presentations of an AR-fitted law, to a masked-diffusion encoder-decoder. The chaining of Chinchilla + repetition tolerance is an assumption neither source licenses. | `hoffmann2022chinchilla` |
| i | **`C_crit` is a validation-loss crossover, not a pass@1 crossover.** §7.2 argues the run sits 3.4× past the point where diffusion overtakes AR. That point is defined by equal *validation loss*. R4's gate is *verified pass@1*. Crossing C_crit does not predict winning the gate. | `prabhudesai2025diffusion` |
| j | **C2's repetition tolerance is measured on natural language.** R_D\* 513 vs 32 is fitted on C4-derived text, not formal mathematics. Whether Lean source — far more templated and self-similar — has the same tolerance is the single largest untested transfer behind C2. | `prabhudesai2025diffusion` |

| k | **`retrieval-hard` distractors are not reliably non-premises.** The tier draws top-scoring **non-dependencies of this target**, which is not the same as "not usable for this target": mathlib carries several routes to one fact and the lexical top-k is where they sit. RocketQA hand-checked the same construction in QA and found 70% of top-ranked unlabelled passages were actually positives. Sufficiency is untouched — adding a usable premise cannot falsify `gold_deps ⊆ BASE` — but §9's `premise_precision` is scored against the gold dep set, so a model that points at a working alternative and verifies is marked imprecise, which is exactly the axis **R2** is read on. | `qu2021rocketqa` |
| l | **§7.1's central assertion was unmeasured.** *"Distractor sampling is the whole experiment … the single largest risk to the validity of the result"* had no citation. GSM-NoOp measures it: one *"seemingly relevant but ultimately inconsequential"* clause costs up to 65%. Filed as a row because the direction of the evidence cuts both ways — SCMD trains on the perturbed distribution, so a good score under distractors is in-distribution and is *not* evidence of the thing GSM-NoOp withholds credit for. | `mirzadeh2025gsmsymbolic` |

**Three of these gained sources in the 2026-08-01 pass. The rows stay as written** — a risk that has
been sourced is not a risk that has been retired, and deleting the row would lose the record of what
was once unsourced.

- **(c)** — *no cross-premise composition at encode time.* Now also bounded by `xue2025anyorder`,
  which shows the encoder-only/decoder-only choice is itself a confound in AR-vs-MDM comparisons;
  §5.1's independent-encoding decision is one arm of exactly that choice. And the ISAB fallback the
  row's own source supplies is **item 12** above — uncited in §5.1 despite the key being in Tier B.
- **(e)** — *BM25 over Lean statements may be too easy.* The row asks for a dense tier; the concrete
  one is now in the library as `mikula2024magnushammer` (contrastive SELECT→RERANK, 433K premises).
  It is a documented option, **not an S7 change** — it needs a trained model, which is outside M2's
  contract. And per S7's own `discriminability_gap`, strengthening this tier moves the experiment
  toward R2's opposite failure. See `SOLUTIONS.md`.
  **Second pass, same day:** the row's premise — that a lexical scorer is a prose transplant — is
  now bounded by `meng2009relevance`. MePo has filtered Isabelle's fact base by *symbol* counts
  since 2009 and weights by symbol rarity, which is idf reached from the ITP side; the instrument is
  not foreign to formal statements. Its score is `m/n`, i.e. full length normalisation — BM25's
  `b = 1` rather than the prose default `0.75` — and it carries **no term-frequency saturation term
  at all**. S7's sweep, which had already run when this was written, reports both shapes
  (GAP-M2-002: `b`'s argmin at the 1 boundary; mean rank improving monotonically in `k1`, so the
  shipped `k1 = 20` disables saturation). That is a **corroboration, not a prediction** — the
  distinction is WR-11's, and saying which it is costs one word.
  Where MePo is genuinely stronger is that it *iterates*: relevance propagates from the goal's
  symbols through accepted facts, which reaches the transitively-related premise a single-shot
  lexical scorer structurally cannot see, and needs no trained model to try.
- **(f)** — *cheap AR→diffusion adaptation.* Promoted to **R11** and sourced there to
  `wu2025fastdllmv2`. `gong2025diffullama` is the general result behind it — 127M to 7B, <200B
  tokens, ICLR 2025 — and is the stronger citation for the claim R11 makes. Neither does premise
  conditioning, so R11 stays a strategic risk rather than a demonstrated one.

**One risk this pass adds, and it is not in §10.** `yu2026revise` reports **preservation bias**: a
masked diffusion model handed back its own output tends to reproduce its incorrect tokens rather than
correct them, and closing that needs sampler-matched post-training rather than a better sampler.
**C3's claim is the absence of a second *model*, which survives; the absence of a second *training
stage* does not, on this evidence.** §9's repair-yield diagnostic would show it as a flat line across
the four rounds, which is a diagnosis available only after a full run — so measure it directly at
S10. Filed here rather than as a lettered row because it bounds a **claim**, not a design choice.

## Also worth knowing (supports the whitepaper)

- **`leang2026pythagoras` supplies an argument §1 does not make.** Its explanation for the residual
  AR advantage is *backbone maturity*: "the Qwen backbone has been pretrained and post-trained far
  more extensively under the AR objective than under any diffusion objective, so the AR initialisation
  we fine-tune from is itself a stronger prior for Lean". A from-scratch design has no such asymmetry
  to overcome. This is direct support for the from-scratch thesis, from a paper the whitepaper cites
  only as prior art. Now noted in §1.1.
- **Diffusion-Proof genuinely has no premise conditioning** — `grep -ci premise` over the full PDF
  returns **0**; the only occurrence anywhere is inside its LeanDojo bibliography entry. §1.1's
  negative claim is verified, not assumed.
- **`karpukhin2020dpr` independently validates §7.1's central assertion.** "How to select negative
  examples is often overlooked but could be decisive", with three tiers (Random / BM25 / Gold) that
  map almost one-to-one onto §7.1's `random` / `retrieval-hard` / `sibling`. The `near-miss` tier has
  no precedent — it is the novel and riskiest one.
  **Second pass, 2026-08-01, and this is a correction rather than an addition.** "No precedent" is
  true of the *retrieval* literature and false of the theorem-proving one. `wu2025alchemy` (ICLR
  2025) mutates every mathlib statement with an invocable theorem — `rw` for an `=`/`↔`, `apply` for
  a `→` — and takes the library from 110k to 6M. What differs is not the operation but the filter:
  Alchemy keeps the mutants that remain provable, `nearmiss.py` keeps only what a bounded battery
  cannot close. That inversion makes it the strongest evidence available *for* the three-sided
  check — §7.1's "silently correct" hazard is somebody else's 6M-example headline result — and the
  operator families do not overlap, so there is nothing to adopt. `xin2024deepseekprover` supplies
  two checks that *are* adoptable: hypothesis rejection (`… : False := by <battery>`, which catches
  the vacuously-true mutant that passes sides 1 and 3) and proving `Γ ⊢ ¬P` for a two-sided
  certificate where side 2 currently returns a timeout. Both are logged in `SOLUTIONS.md`.
- **§6's `1/t` loss weight is exactly right.** `sahoo2024mdlm` eq. (10) gives the continuous-time
  NELBO as `∫ (α′_t/(1−α_t)) log⟨x_θ(z_t,t),x⟩ dt`; under the linear schedule `α_t = 1−t` specified in
  §8.1, `α′_t = −1` and `1−α_t = t`, so the weight is `1/t`. ✔
- **§6's tactic-granular masking is faithfully adopted.** `leang2026pythagoras`: "A whole tactic is
  therefore either masked in full or kept intact; partial masking inside a tactic does not occur",
  and it is "a strict generalisation of token-level masking".

---

# Third pass — what the v1.2 redesign did to this audit's rows, 2026-08-01

The redesign (every slot true, `paraphrase`-as-gold, randomised names, hypothesis-style substrate;
whitepaper amended at `4204f04`) moved four of the rows above. Per this file's standing rule the
rows **stay as written** — a sourced risk is not a retired risk, and rewriting a row loses the
record of what was once believed — so each movement is recorded here instead, worst first.

## Risk (i) — `C_crit` is a validation-loss crossover — now bites harder, on superseded arithmetic ✅ APPLIED (the supersession; the re-derivation rides with S9)

The row's point was that §7.2's "~3.4× past the crossover" predicts a *loss* crossing, not R4's
pass@1. v1.2 adds that the 3.4× itself no longer has valid inputs — **both** factors of
`1.33e19 FLOPs` moved: 182,250 examples was §3.2's v1 parse count and the committed shard is
**160,654** (GAP-M2-001; the `build.py` join landed at `27d5534` — 0.99594 of the dropped blocks
have every missing dep in the bank — and the count returns toward 182,904 only when the corpus is
rebuilt on node1, behind the `Lp` decision), and 2,560
token-presentations/example was `Lp = 32`, where the committed shard sits at 64 (4,608) and the
hypothesis rendering clears its gate at 128 (8,704). §7.2 now carries an explicit supersession
block and quotes no re-derived number before the §5.2 decision fixes `Lp`; the direction is that
cost rises up to ~3× and the run moves *further* past the crossover. The row's caveat is
unchanged and larger: whatever multiple S9 re-derives, it is a multiple of a validation-loss
prediction, read against a pass@1 gate.

## Risk (j) — repetition tolerance was fitted on natural language — the mismatch changed shape ✅ APPLIED (the third limit, §7.2, `4204f04`)

The row said the corpus is the wrong *language* for the `R_D*` fits. v1.2 makes it the wrong
*regime* as well: per-epoch distractor resampling plus randomised slot names means the surface the
model sees repeats even less than v1.1's — but `prabhudesai2025diffusion` and
`muennighoff2023scaling` both fitted **verbatim-repeated** data, so what SCMD actually runs is a
data-augmentation schedule neither fit measured. That cuts in C2's favour informally and against
the fits' authority formally, and §7.2 now states it as **a third limit** beside the two this row
and risk (i) already supplied. The unmeasured transfer is no longer just "Lean vs C4" but
"augmented repetition vs verbatim repetition", and only §9's AR baseline settles either.

## Risk (g) — `novel_premises` split "not adopted" — stale: adopted, built, and clean at S6

The row asked for LeanDojo's split; the whitepaper adopted it (§7.3 calls it *"arguably the
sharpest of the three"* for a pointer-head model, which is the row's own argument) and S6 built all
three splits with **zero leakage on each** (`corpus_id 6776fcb5c8fd4521`, re-derivable with
`make shards`). v1.2 then raised the split's stakes without touching it: randomised names close the
name-memorisation channel R1 worried about, so the premise↔goal *association* memorisation that
`novel_premises` isolates is the channel that remains. The row stays because its residue is real:
the split exists in the corpus; the pass@1 number on it waits for S17.

## Risk (k) — `retrieval-hard` false negatives — the tier's weight nearly doubled, the measurement moved to S16

The row was written when `retrieval-hard`'s endpoint share was 0.35 of a four-tier mixture. v1.2's
endpoint is `(0.10, 0.25, 0.65)` over three tiers — the tier whose top-k is where
`qu2021rocketqa`'s 70%-positive hazard concentrates now fills nearly two-thirds of endpoint slots,
so the false-negative *rate* multiplies into roughly twice the slot mass it did when the row was
filed. The specified treatment sharpened rather than lapsed: sample, do not filter — now **deferred
to S16 and sampled per `k1`**, keyed there before the `k1`/`b` re-decision, because the head of the
ranking is where both the hard negatives and the usable-but-uncited siblings live (GAP-M2-002's
open half, seen twice).

**Reading the second pass after v1.2:** items describing `nearmiss.py`'s battery checks and the
near-miss tier's precedent (item 10's neighbours, the karpukhin bullet's correction, and
`SOLUTIONS.md`'s second-pass rows) describe a construction that is now withdrawn; their v1.2
dispositions — hypothesis rejection retained, `refuted_frac` withdrawn, Alchemy re-read as
`paraphrase`'s direct precedent — are recorded in `SOLUTIONS.md` and §7.1, not by rewriting them
here.

---

## Tier G's own quote audit — seven withdrawals (2026-08-03)

Tier G's 81 notes were written by five parallel research agents and then checked as a whole against
the archived PDFs with `test_refs_quotes.py`'s own normaliser: **822 fragments, 24 initially
failing**. Most were formatting — an agent's connective prose nested inside a `>` block, or a
`pdftotext` layout artifact (footnote marker, figure caption or page header falling mid-sentence),
both repaired with the `[bracket]` insertion convention. **Seven were substantive and the claim was
withdrawn, not repaired.** They are recorded here because a corrected note hides its own history,
and because two of these have already been reported to the maintainer and must be retractable.

| # | key | defect | disposition |
|---|---|---|---|
| G-1 | `wortsman2023proxies` | **Fabricated.** *"a variety of optimizer and model interventions are sufficient to enable stable training at high learning rates. However, some of these interventions may be less effective at scale."* Occurs **zero** times in the PDF, and its second clause points the **wrong way** — the abstract says mitigations employed at large scales are *"equally effective in this regime"*. The note had flagged its own quote "(paraphrase location)" and shipped it inside a `>` block anyway. | Deleted; replaced with two real abstract sentences. The correction is *favourable* to SCMD: large-scale stability interventions do transfer down. |
| G-2 | `henry2020qknorm` | **Misattribution.** The note read *"**this** technique contributes about 0.3 BLEU for an average improvement of 1.1 BLEU"* as QK-Norm's own result. The paper says *"**each** technique"*, in a §2 *Background* passage describing **Nguyen & Salazar (2019)**'s FixNorm/PreNorm/ScaleNorm. One word converted prior work's result into the citing paper's. | Deleted. **Standing finding: this paper never isolates QK-Norm** — its headline +0.928 BLEU is the joint effect of QK-Norm *and* a ScaleNorm→LayerNorm swap, with no arm varying one alone. Any "QK-Norm is worth X BLEU" claim is unsupported by it. |
| G-3 | `liu2024mobilellm` | **Wrong magnitude, units and scale.** Claimed SwiGLU worth "+1.3% at 125M *and* 350M". §2.2.1 reports it only at **125M**, as **+1.3 points** on the 8-task zero-shot reasoning average (42.6 → 43.9). | Quote corrected; the 350M half withdrawn entirely. |
| G-4 | `zhang2025redllm` | **Reversed.** Quoted as *"matching the number of parameters … is arguably unfair"*; the paper says *"**Doubling** model parameters for RedLLM … is arguably unfair"* — the opposite objection. | Corrected. The downstream claim (param-matched and compute-matched verdicts invert) survives, re-sourced to the §5 passage that actually states it. |
| G-5 | `cuconasu2024powerofnoise` | **Three words inserted** — "relevant and *directly relevant and* distracting", manufacturing a three-way distinction the paper does not draw. | Corrected to "relevant and distracting". |
| G-6 | `dieleman2022cdcd` | **Wrong sentence ending** — "…which is *the most useful*" for the paper's "…which is **also relatively straightforward to learn**". Attribution also wrong (§6.4 *Step spacing*, not an unnamed appendix). | Corrected. |
| G-7 | `card2020power` | **Gloss presented as a quote** — *"power analysis should be done prospectively"*; the word *prospectively* occurs in the PDF only inside a bibliography entry's title. | Deleted. The position **is** the paper's and is re-sourced from fn. 2 and Appendix A. |

Two further items were recorded in their notes rather than withdrawn: `chen2024densex` prints
**"Con-Retriever"** where the note had silently corrected it to "Contriever" (restored as-printed,
with the identification noted); and `peng2025pathplanning` **contradicts itself** on the trained
planner's size — §4.5 says 108M, five lines later "the 8M P2 planner", and Table S4 is headed
"P2 (Trained Planner, 8M)". Neither number can be carried as settled.

**The rate is the point.** Five careful agents, each instructed to fetch the PDF and verify the
title page, still produced a ~3% fragment failure rate and four substantive defects across 81
papers. `test_refs_quotes.py` — written 2026-08-02 after the `blanchette2013enctypes` audit — is
what caught every one of them, and it caught them *before* the tier was committed rather than an
edition later.

### The second pass — no withdrawals, and why (2026-08-03)

Tier G was deepened the same day by 64 further entries (17 architecture, 17 context, 14
diffusion-hyperparameter, 16 pretraining), by four agents holding disjoint file territory. **Zero
withdrawals**: every fragment in all 64 notes reproduced against its archived PDF on the first run
of `test_refs_quotes.py` after the bib merge, and the full library now stands at **191 passing
quote tests over 194 notes**.

Two procedural differences account for it, and both are cheap enough to keep. The agents were
instructed to run `pdftotext … | grep` **before** writing a quote rather than to write and then
check, and each was shown the table above — a defect table naming a *fabricated* quote in one's own
lane reads differently from an instruction to be careful. Three agents independently built local
replicas of the test's normaliser to check their own work before handing it over, and each caught
one or two of its own transcription errors (a dropped "We therefore", a word split across a page
break, `×` typed as `x` twice) — those were repaired against the PDF rather than around it, which
is the distinction that matters.

**One caveat on reading this as a method result:** the first pass wrote 81 notes on unclaimed ground
while the second answered specific pre-stated questions against a library that already existed. The
second task is easier to verify as you go. The rate is evidence that the procedure helps, not that
the failure mode is retired.

**A cost this incurred:** `test_refs_quotes.py` now runs **190 s** against the `unit` tier's 90 s
budget, which the suite reports as `TIER BUDGET EXCEEDED` on every run. It is a real signal about a
real regression in suite latency, and leaving it to fire indefinitely trains the reader to ignore
tier warnings. Either the budget is raised deliberately for this tier or the per-PDF `pdftotext`
extraction is cached on disk — **an unactioned recurring warning is the thing this repo's own
conventions exist to prevent.**

### The third pass and its review — no withdrawals, three corrections to *this repo's own prose* (2026-08-03)

The third pass added **54** entries (16 architecture, 13 context, 13 diffusion, 12 pretraining) and
was then reviewed lane-by-lane by four further agents whose brief was consolidation, not
acquisition. **Quote verification came back clean again**: 1,813 fragments re-checked across the
four lanes (G.1 394, G.2 422, G.3 442, G.4 555), **0 unreproducible**, and `test_refs_quotes.py`
now covers all 248 keys — **243 passing quote tests, 2,155 fragments, 233 quoting notes.**

**The review's actual yield was not misquotation. It was three false claims in prose this repo
wrote about its sources** — a class no quote test can see, because every one of them sits in a
paraphrase, an index column, or a summary sentence rather than in a block quote.

1. **§6 misattributed its own masking rationale.** It read that Pythagoras-Prover "reports this is
   what keeps training stable on long Lean proofs". That phrase is the paper's, but it belongs to
   its §2.2 *data-filtering* scheme; its Appendix C.3 says the opposite about masking —
   *"Tactic-based masking therefore inherits the same L- and t-dependence and amplifies it by
   roughly s̄, so the instability is, if anything, more pronounced."* The block quote §6 uses was
   accurate; the sentence framing it inverted the source. **Corrected in §6.** Second-order
   consequence: **`p_tac = 0.5` was presented as adopted and is SCMD's own construction** —
   Pythagoras Eq. (1) masks every tactic with probability `t` and has no mixture, and the library's
   only granularity measurement (`chao2025mdmprime`) runs the opposite way. Recorded as an open P4
   decision rather than an inherited default.
2. **`tay2022scale`'s `Small 32EL` does not hold "the worst pre-training perplexity in the table".**
   Table 4's `Ppl (C4)` is a log likelihood: 32EL is −1.897 and both `Small` (−2.021) and `Mini-8L`
   (−2.056) are below it. The upstream/downstream inversion is real — 32EL at 143M beats 223M
   `Base` downstream, 79.81 vs 79.16, on the worse loss of the two — but the superlative was false.
   **Corrected in `INDEX.md`, `CLAUDE.md` and the note**, which now carries the table extract so the
   claim is checkable in place.
3. **`chao2025mdmprime`'s `substantiates` column read as supporting `p_tac = 0.5`** when the paper
   measures the opposite direction. **Corrected in `INDEX.md` and `CLAUDE.md`.**

Two further corrections were made inside notes by the reviewers and are recorded there with dated
blocks: `chang2023pointer`'s Table 2 had its two perplexity column headers swapped (values right,
labels wrong), and `tay2022scale`'s finding was restated as above.

**Two derived-prose defects are logged, not yet applied**, because each is arithmetic this repo
performed rather than a transcription of a source:

- **`stollenwerk2026oec`'s "50×" pointer/vocab logit-ratio figure assumes a bare bilinear form**,
  while §5.3 specifies `⟨W_q h, W_k pool(β)⟩/√d`. Under the specified head the ratio at
  initialisation is **2.21× at d=512 and 1.80× at d=768**, and it *falls* with width rather than
  being independent of it. A P4 that corrected for 50× would over-correct by roughly 23×.
- **The R4 gate is underpowered against its own thresholds.** With `gates.toml`'s
  `n_theorems_min = 1000`, `mcnemar_p_max = 0.01` and `pass1_gap_pp_min = 2.0`, McNemar's minimum
  detectable effect at 80% power is 3.42 pp at discordance ψ=0.10 and 4.83 pp at ψ=0.20, so the
  achieved power *at the gate's own 2 pp floor* is **28% and 12%** respectively. The two clauses are
  jointly satisfiable only for ψ ≤ 3.4%. Reaching 80% power at 2 pp needs n ≈ 2,900 (ψ=0.10) to
  5,800 (ψ=0.20). **This is a threshold question and therefore the maintainer's**, not a
  documentation fix: choosing n or the effect floor *after* seeing this arithmetic is the move
  WR-20 refuses unless the reasoning is committed with it. Measure ψ at the 20-epoch smoke first —
  it is the only unknown, and it is cheap.

**One correction to the second pass's own note above, measured 2026-08-03 after the third merge.**
It recorded that `test_refs_quotes.py` "now runs **190 s** against the `unit` tier's 90 s budget".
That does not reproduce. With the library 28% larger than when it was written (248 entries, 242
PDFs), the measured figures are:

| | seconds |
|---|---|
| `test_refs_quotes.py`, summed test durations | **33.2** |
| whole `unit` tier, summed test durations | **95.5** |
| `conftest.TIER_BUDGET_S["unit"]` | 90.0 |

So the warning is real but it is **not the quote suite's** — that suite is 35% of the tier and the
tier is over by 5.5 s, which no single file explains. The 190 s figure was probably a cold-page-cache
or cold-`pdftotext` measurement; the test caches extraction per eprint for the session, so a second
run inside one process is much cheaper than the first. **The recommendation stands and its target
moves**: either raise the `unit` budget deliberately, or shave the tier broadly — caching
`pdftotext` output on disk would buy at most ~33 s of the 95.5 s and is no longer the obvious lever.
An unactioned recurring warning is still the thing this repo's conventions exist to prevent.

---

## G-11 — HC and mHC price the same mechanism on different axes, and only one of them names the axis that binds on a single GPU (2026-08-07, Tier G.6)

**Not a defect in either paper, and neither is corrected here.** Both statements are true; they are
about different quantities, and a reader who carries only the first will size this wrong.

`zhu2025hyperconnections` §4, on the `n`-wide residual stream it introduces:

> "The parameters and computational overhead introduced by hyper-connections is negligible"

`xie2025mhc` — the same mechanism, same expansion rate `n = 4`, run at 27B by a different team —
Abstract and §3.2:

> "additionally incurs notable memory access overhead"

> "The analysis reveals that HC increases the memory access cost by a factor approximately
> proportional to n."

**The reconciliation.** HC's sentence is a **parameter and FLOP** claim and is correct as such: the
mixing matrices are `n × n` per layer, which is nothing. mHC's is a **memory-traffic** claim, and it
is the one that binds, because the residual stream is read and written every layer and `n`-fold I/O
does not appear in a FLOP count at all. mHC §3.2 names two further costs HC's sentence also does not
cover — retained activations for the learnable pre/post/res mappings, "often necessitating gradient
checkpointing", and `n`-fold pipeline-parallel communication. DeepSeek's measured figure after a
dedicated kernel programme (TileLang fused mixed-precision kernels, selective recomputation, DualPipe
overlap) is **6.7% additional wall-clock at `n = 4`**.

**Why this is worth a row rather than a footnote.** It is the exact shape of the mistake this
project's own GPU knowledge base was built to stop — `references/gpu/notes/optimizations.md` scores
every proposed change on four axes *of which three are not speed*, and its own worst rediscovery
(finding 23, the A–D probe group) was a memory-versus-compute confusion. A reader who sizes HC from
the origin paper's "negligible" would budget zero for the thing that costs 6.7% at DeepSeek's level
of engineering effort and an unknown multiple of that in a naive PyTorch implementation on one 4090.
**The rule the row states: for any residual-stream-widening proposal, price memory traffic
separately, and treat a FLOP-and-parameter "negligible" as silent on it.**

**Disposition: ✅ APPLIED at the point of entry.** Both notes carry the other's figure —
`notes/zhu2025hyperconnections.md` refuses the sentence without mHC beside it, and
`notes/xie2025mhc.md` reads the 6.7% as a floor. `INDEX.md` Tier G.6 states it in both rows. Nothing
in `whitepaper.md` or `config/gates.toml` quotes either number, and nothing should until something
is measured on node1.

**A second, smaller provenance note, recorded so it is not rediscovered.** Two entries in Tier G.6 —
`dandachi2026gomhc` and `lyubinin2026tbpmhc` — are **unrefereed preprints**, one single-author with
no institutional affiliation. They are held for a *mathematical* claim (the parameterisation cost
menu for doubly stochastic matrices), which is checkable in principle, not for an empirical one.
Both notes carry the flag in their first paragraph and both state that no number from them may reach
`whitepaper.md` or `config/gates.toml`. `deepseekai2026v4` is a third kind of source — a preview
technical report with no matched ablation — and its note says it licenses "this survives a production
run", never an effect size, and that it is the **same team** as `xie2025mhc`, so it is adoption
rather than independent replication.

---

## I-1 — the term-representation literature says "anonymise the symbols" four times and measures the opposite once, and the two are about different node classes (2026-08-17, Tier I)

**Not a defect in any of the papers, and none is corrected here.** All five statements are true.
They are about different things, and a reader who carries only one side will size SCMD's randomised
slot names wrong in whichever direction they read first.

**Side one — four entries recommend name-invariance, and two obtain it by construction.**

`jakubuv2020enigmaanon`, §3, on abstracting *function and predicate symbols* by arity:

> "We develop a feature anonymization method based on symbol arities."

`olsak2019property`, abstract, on giving the network no labels at all:

> "by nodes in the graph, without giving the network any knowledge of the original labels. We provide additional links between such nodes that allow the network to recover the meaning and therefore correctly embed such nodes irrespective of the given labels."

— and it reports recovering **65% of the symbol names** from structure alone. `wang2017deepgraph`
and `fokoue2023ensemble` make the same move for *variables*: replace the name with an edge to the
binder, or anonymise it outright, and lose nothing the graph does not already encode.

**Side two — the lane's one controlled ablation measures a large cost for exactly that.**

`paliwal2019graphrepr`, §5.2, holding architecture fixed and varying only the graph:

> "Variable blinding, which initializes every token representing a variable name to the same (trained) embedding, allows us to evaluate the importance of human-assigned variable names. Even though constant values are not altered and"

> "the expressions remain semantically equivalent after variable blinding, removing variable names causes a significant drop in performance. This suggests that human-chosen variable names are important and should not be discarded, even when the resulting formula is semantically equivalent."

Table 2, proofs closed on the validation set at 12 hops: subexpression sharing **49.95%**,
subexpression sharing + variable blinding **37.36%**. A 12.6-point drop.

**The reconciliation.** Three distinctions, and each one matters on its own:

1. **Different node classes.** `jakubuv2020enigmaanon` anonymises *function and predicate symbols*
   — the constants. `paliwal2019graphrepr` blinds *variables*, leaving constants untouched, and says
   so in the quoted sentence. They are not the same operation and neither paper claims otherwise.
2. **Different mechanisms for the same word.** `paliwal2019graphrepr`'s blinding *deletes* the name
   while keeping distinct nodes; `wang2017deepgraph`'s rewiring *preserves co-reference* by making
   identity an edge. `ivanov2018anonymouswalk` makes the difference formal: recording a walk's
   pattern of first occurrences reconstructs a bounded-radius subgraph **exactly**, so
   name-invariance and information loss are separable and are routinely conflated.
3. **Different information sources.** HOL Light's variable names are human-chosen and carry
   convention (`n` for a natural, `s` for a set). SCMD's slot names are **randomised by design**
   since 2026-08-01, so the signal `paliwal2019graphrepr` measures being destroyed does not exist in
   SCMD's inputs at all.

**What it means for SCMD, stated so it is not misread in either direction.** SCMD has already paid
this cost — it is a consequence of the randomisation decision, not a new risk the review discovered
— and the consequence is that anything recovering name-like signal is worth *more* here than in a
named setting. Lean's `DiscrTree` compounds it: `star` is 0.65305 of the emitted key path
(`tests/fixtures/signature_keys.json`) and it is the *deleting* kind of anonymisation, not the
rewiring kind. `kaliszyk2012flyspeck` §5 states precisely what that costs — "total normalization to
just one generic variable name removes also the information that the variables in a particular
subterm were (not) equal" — over a typed library, which is the closest setting on record.

**Why this is worth a row rather than a footnote.** Because the vote count is misleading. Four
entries recommend anonymisation and one measures its price, and counting them the obvious way gets
the wrong answer: the four are assertions or constructions, the one is a controlled ablation with an
effect size, and they are not in contradiction. A future session reading only Tier I's I.1 and I.2
row summaries would conclude that anonymisation is free. It is not, and the 12.6 points is the only
number anyone has put on it.

**Disposition: ✅ APPLIED at the point of entry.** All five notes carry the tension.
`notes/paliwal2019graphrepr.md` states the pre-paid reading; `notes/jakubuv2020enigmaanon.md` and
`notes/olsak2019property.md` both point here; `notes/fokoue2023ensemble.md` says explicitly that
four assertions do not outvote one measurement. `INDEX.md` Tier I flags it in the
`paliwal2019graphrepr` row. **Nothing in `whitepaper.md` or `config/gates.toml` quotes any of these
numbers, and nothing should** — the SCMD-side question is unmeasured, and
`doc/signature-tokenization-literature.md` §4 names the instrument that would measure it.

---

## J-1 — the constrained-decoding literature reports gains, and its own critics measure that an incomplete constrainer is worse than none (2026-08-17, Tier J)

**Not a defect in any paper, and none is corrected here.** Both sides are true and they are about
different conditions. A reader who carries only the first will adopt a constrainer for SCMD on the
strength of four papers that never tested the condition SCMD would be in.

**Side one — four independent 2025–26 papers constrain diffusion decoding and report improvement.**

`muendler2025constraineddiffusion`, abstract:

> "Empirical results on various applications, such as C++ code infilling and structured data extraction in JSON, demonstrate that our method achieves near-perfect syntactic correctness while consistently preserving or improving functional correctness."

`ugare2024syncode` reports the autoregressive version of the same claim, abstract:

> "that SynCode eliminates all syntax errors and significantly outperforms state-of-the-art baselines."

`jin2026epic` and `zhang2026lookahead` each report improvement over those baselines in turn.

**Side two — two papers measure the conditions under which constraining *hurts*.**

`biagiola2026alignment`, abstract — the condition:

> "target languages, two constrainers, enforcing types and syntax during decoding, and we study how language models react to varying levels of incompleteness. On three benchmarks, when the constrainer is incomplete, unconstrained decoding significantly outperforms constrained decoding in terms of functional correctness."

> "Incompleteness pushes the model into low-probability regions of the program space, causing the generation to frequently time out,"

and the size of the addressable problem, §1:

> "Indeed, only about 6% of compilation errors in generated TypeScript code are purely syntactic,"

`park2024grammaraligned`, abstract — the cost even when the constrainer is *correct*:

> "GCD techniques (and in general constrained decoding techniques) can distort the"

> "distribution, leading to outputs that are grammatical but appear with likelihoods that are not proportional to the ones given by the LLM, and so ultimately are low-quality."

**The reconciliation.** Three distinctions.

1. **Completeness is a property of the grammar you supply, and the papers on side one supply
   complete ones.** JSON and C++ have static, published grammars. Lean 4 does not: its parser is
   recursive-descent plus Pratt over a **mutable token table**, and `notation`, `macro` and `open`
   can turn a valid identifier into a keyword inside a file. Any Lean grammar SCMD could write is a
   *sublanguage approximation* and therefore incomplete by construction — which is
   `biagiola2026alignment`'s condition, not the side-one papers'.
2. **The two sides measure different quantities.** Side one measures syntactic correctness and
   reports functional correctness preserved or improved; `park2024grammaraligned` measures the
   *likelihood* of the sampled outputs under the model. Both can hold at once, and for a project
   whose ranking key is verified **pass@32+** the second is the one that binds — the 2026-08-11
   retirement of R4 rested on reading SCMD as a diversity method.
3. **Neither critic has audited the diffusion papers.** `biagiola2026alignment` and
   `park2024grammaraligned` both evaluate *autoregressive* constrainers. None of the four diffusion
   entries reports an incompleteness study, and ASAp — the published repair for distributional
   distortion — is prefix-based and therefore unavailable to a denoiser. So the intersection of the
   two literatures is empty, and that emptiness is the finding.

**Why this is worth a row rather than a footnote.** Because the vote count is misleading in the same
way `I-1`'s was. Four papers report gains and two report the failure conditions, and counting them
gets the wrong answer: the four tested a condition SCMD cannot be in, and the two tested the
condition SCMD would be in but on a different model class. A future session reading only Tier J's
J.2 row summaries would conclude that constrained decoding is a safe win for the 3.15–3.86×
parse-failure ratio. It is not established to be.

**Disposition: ✅ APPLIED at the point of entry.** All six notes carry the tension;
`notes/muendler2025constraineddiffusion.md` states the Lean-grammar limit in its caveats,
`notes/biagiola2026alignment.md` and `notes/park2024grammaraligned.md` each point at the other, and
`INDEX.md`'s Tier J.2 rows flag both critics. **Nothing in `whitepaper.md` or `config/gates.toml`
quotes any of these numbers, and nothing should** — `doc/integration-candidates.md` names the
measurement that would settle it: pass@1 **and** pass@32 under one checkpoint, with and without the
constraint, both required to improve.

---

## J-2 — three independent approaches to bound variables in e-graphs in two years, none benchmarked against the others (2026-08-17, Tier J)

**A smaller provenance note, recorded so it is not mistaken for a settled choice.** Putting a lambda
term into an e-graph was an open problem until 2025, and it now has three answers.

`schneider2025slottedegraphs` (PLDI 2025), abstract — the problem, and slots as the answer:

> "heart is the e-graph data structure, that space-efficiently represents equal sub-terms uniquely. An important open problem in this context is extending this efficient representation to languages featuring (bound) variables."

`tiurin2025categoricalegraphs`, abstract — the second answer, and its own comparison:

> "data structures called equality graphs (e-graphs). Despite their numerous advantages, until recently e-graphs lacked native support for variable binding, limiting their applicability to programming languages."

> "Our approach, specifically designed for lambda calculi, is compared and contrasted with slotted e-graphs"

`zucker2026liftingegraphs`, abstract — the third, via thinning bitvectors:

> "canonical variables in an e-graph. The lifting e-graph has a baked-in notion of functional lifting combinator. It is implemented by fattening the usual integer identifiers with thinning bitvectors, lift-pulling smart constructors, and a special thinning-aware union find"

**The reconciliation.** There is nothing to reconcile — no two of them report a comparison on a
shared benchmark, and the third is an unrefereed single-author preprint held for its mechanism only,
under the same rule Tier G.6's two parameterisation preprints are held under. What the three
together establish is a *fact about maturity*: the capability is two years old, no design has won,
and there is no Lean-side implementation of any of them.

**Why this is worth a row.** Because it is the difference between an adoption and a build. The
dossier prices candidate C4 as a build for this reason and for one more: all three are lambda
calculus, and Lean's binders carry dependent types, universe parameters and instance-implicit
information — 263,696 of the 766,826 binders SCMD censused are `instImplicit`. Whether a slot
discipline extends to `Π`-types is addressed by none of them.

**Disposition: ✅ APPLIED at the point of entry**, in all three notes and in `INDEX.md`'s Tier J.3
rows. No number from any of them reaches `whitepaper.md` or `config/gates.toml`.
