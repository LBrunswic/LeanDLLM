# liu2025ddpd — Think While You Generate: Discrete Diffusion with Planned Denoising (DDPD)

Sulin Liu, Juno Nam, Andrew Campbell, Hannes Stärk, Yilun Xu, Tommi Jaakkola, Rafael Gómez-Bombarelli
MIT / Oxford / NVIDIA Research · ICLR 2025 · arXiv:2410.06264 · fetched 2026-08-03 · `pdf/2410.06264.pdf`

## Substantiates
- **whitepaper §8.1 and R5/R9 — decoding order when the label space is not homogeneous.** The
  library records the open problem as "the top-probability-*margin* criterion is ill-posed across the
  joint `[vocab ; pointer]` softmax, so **R9 blocks R5**". DDPD is the structural answer nobody in the
  library had: **factor the decision.** The planner emits *one scalar logit per position* whose
  target is a well-posed binary question — is this position corrupted? — and the denoiser emits the
  `S`-way distribution. A scalar per position is comparable across positions no matter how
  heterogeneous the value distributions are.
- **C3 — and this is the sharper contribution.** Remark 3.2 is the formal statement of why an
  absorbing-state masked diffusion cannot repair itself, which is the mechanism behind
  `yu2026revise`'s *preservation bias* (held) and `frkovic2026remasking`'s flip-flops.
- **§6** — the uniform / substitution forward process, i.e. the "plausible-but-wrong replacement"
  arm `chen2026augmentation` (held, agent D's) argues for.

## Verified quotes
> "the planner selects which positions to denoise next by identifying the most corrupted positions in
> need of denoising, including both initially corrupted and those requiring additional refinement"
> — Abstract

> "Under this perspective, masked diffusion (Eq. (8)) can be interpreted as a denoiser-only
> modeling paradigm with a fixed planner" — Remark 3.2

> "which assumes that mask tokens represent noise while actual tokens represent clean data. This
> planner is optimal under the assumption of a perfect denoiser, which rarely holds in practice. When
> the denoiser makes errors, this approach does not provide a mechanism for correcting those
> mistakes." — Remark 3.2

> "where the denoiser outputs S logits and the planner outputs a single logit per dimension." — §4

> "Additionally, RDM uses the denoiser's prediction confidence as a heuristic [15, 36, 8] for
> determining which tokens to denoise first." — §5

> "we note that DDPD incurs 2 NFE v.s. 1 NFE per step in denoiser-only approaches, an extra cost we
> pay for planning." — §6

The comparison is run against denoiser-only baselines that are either 2× larger or take 2× the
steps, and:

> "Our findings show that spending compute on planning is more effective than doubling compute on
> denoising when cost is a factor." — §6

And the finding that decides which variant SCMD would want, from the deliberately *undertrained*
arm (text8, 86M, training cut 750k → 20k iterations to emulate a compute-limited setting):

> "With only 20k steps, using separate planner and denoiser performs comparably to DFM at 750k, while
> the single model suffers mode collapse due to larger approximation errors, highlighting the
> benefits of faster separate learning." — §6

> "An imperfect planner has a greater impact, shifting the quality-diversity Pareto front." — §6

## Caveats
- **Unconditional generation throughout** — text8 (86M, character level), OpenWebText (SEDD-small
  90M / SEDD-medium as the denoiser plus a separately trained 90M planner, 400k iterations at batch
  512), ImageNet 256² tokens. No conditioning encoder, no premise set, no correctness oracle, and
  every language metric is generative perplexity under an external LM, which is a fluency proxy.
- **The framework is derived for *uniform* diffusion**, where every position holds a real token and
  "which position is corrupted" is genuinely unknown. Under SCMD's absorbing process the planner's
  question is trivially answered for *masked* positions (they are all noise) — the non-trivial part
  DDPD adds is deciding which *already-committed* position to re-corrupt, which SCMD's forward
  process never trains for. Adopting DDPD in full means changing SCMD's forward process; adopting
  only the *scalar planner head* over masked positions does not, and the paper does not measure that
  restricted variant.
- **2 NFE per sampling step.** SCMD's 32/64-step budget becomes 64/128 network evaluations, which
  lands directly on §5.4's PENDING throughput figures. The paper's claim is that this is still the
  better use of the compute, but that comparison was made against a denoiser-only baseline at
  750k-iteration convergence, not under SCMD's 21.5-hour pilot wall clock.
- On text8 with *fully trained* models the single-network variant beat the separate planner+denoiser
  (compounded approximation error outweighed the burden-splitting); the separate-model advantage
  appears only in the undertrained arm. Which side of that line SCMD's pilot sits on is unknown.

## What it settles for SCMD
1. **Question (e) has a structural answer, and it is cheaper than calibrating a mixed softmax.**
   A confidence criterion read off SCMD's joint `[vocab ; pointer]` head compares a probability
   normalised over ~16k vocabulary entries with one normalised over 64 slots — different label-space
   sizes, different entropy scales, no reason for the argmax to be comparable. **A separate scalar
   planner logit per canvas position sidesteps the comparison entirely**, is one extra output channel
   on the decoder, and has a proper training target derived from the ELBO rather than a heuristic.
   This is the concrete P4 recommendation the "R9 blocks R5" row has been missing.
2. **Remark 3.2 should be quoted in §6 verbatim, because it states C3's limit precisely.** SCMD's C3
   claims masked diffusion makes verifier-guided repair *native*. Remark 3.2 says the masked
   formulation is a denoiser-only paradigm whose fixed planner is optimal **only under a perfect
   denoiser**, and that when the denoiser errs there is no correction mechanism at all. C3 is
   therefore a claim about the *sampler SCMD chooses to add*, not about the objective it trains — and
   the objective as specified provides no gradient for the repair behaviour. `wang2025remdm` and
   `peng2025pathplanning` (both held) are the sampler-side answers; this is the reason they are
   needed.
3. **It prices the "plausible-but-wrong corruption" arm.** Under uniform/substitution noise the model
   must learn *detection* as well as *correction*, and DDPD's whole contribution is that a single
   network does this badly enough to need a factorisation. So the answer to "is a D3PM-style uniform
   arm worth an ablation for SCMD?" is: **not on its own** — it costs a second learning problem and
   its measured payoff arrives only with the planner attached. (See `clark2020electra` for the
   independent, and much cheaper, negative result on plausible replacement.)
4. **The undertrained result is the one that describes SCMD.** 20k iterations, separate models,
   "comparably to DFM at 750k" — a 37× training-compute equivalence from splitting the task. SCMD's
   pilot is compute-limited by construction. If a planner head is ever tried, it should be tried in
   the pilot, not deferred to the main run.
