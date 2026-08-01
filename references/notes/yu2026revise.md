# yu2026revise — Revise, Don't Freeze: Sampler-Matched Training for Self-Correcting Masked Diffusion Language Models

Longxuan Yu, Shaorong Zhang, Yu Fu, Hui Liu, Yue Dong, Greg Ver Steeg
arXiv:2606.01026 · fetched 2026-08-01 · `pdf/2606.01026.pdf`

## Substantiates
- **whitepaper claim C3 — and it bounds it harder than `first2023baldur` does.** C3's defensible
  form is *"the claim is the **absence of a second model** and the **locality of the edit**"*. This
  paper agrees the sampler needs no extra module — and then shows that a base MDLM will not actually
  revise without a post-training procedure, which is a second training stage if not a second model.
- **§6 — the repair loop.** §6 re-masks the enclosing tactic span and re-denoises "conditioned on the
  surviving proof and the error message", up to `r = 4` rounds, with no retraining anywhere in the
  loop. That is precisely the configuration this paper measures and finds wanting.
- **§10** — a failure mode with no current risk id. See caveats.

## Verified quotes
> "but standard samplers commit tokens once revealed, leaving this revision capability unused." — abstract

> "directly revises visible tokens without auxiliary modules remains underexplored. We introduce
> D3IM, a parameter-free sampler derived" — abstract

D3IM is described as giving "direct visible-to-visible revision without additional modules or
auxiliary passes". So the *mechanism* SCMD assumes is real and is parameter-free — the first half of
C3 survives intact.

The second half is the problem:

> "preservation bias: the model tends to reproduce" — abstract

The sentence completes with the model reproducing its own incorrect tokens rather than correcting
them. The remedy is training, not sampling:

> "We address this with SCOPE" — abstract

> "lightweight post-training procedure that simulates D3IM's sampling process. On LLaDA-8B
> at 64 denoising steps, SCOPE+D3IM improves" — abstract

Reported gains on LLaDA-8B are **+13.0 on GSM8K** and **+15.3 on HumanEval**. The mechanism is stated
plainly in §3:

> "We close both gaps with D3IM (§3.1), a directrevision sampler that re-predicts each intermediate
> sequence from current predictions rather than editing the previous state." — §3

> "D3IM provides a mechanism for revision. However, directly applying it to a base MDLM trained" — §3.2

— under the standard objective is what does not work, which is the finding.

## Caveats
- **This is the sharpest published bound on C3 and it should be a risk, not a footnote.** C3 says
  repair is native "because verifier-guided local repair is what the forward process already is".
  Preservation bias says a model trained on the ordinary masked objective will re-emit its own error
  when handed it back. If that transfers to Lean, SCMD's repair loop degrades to four rounds of
  reproducing the same broken tactic, and §9's repair-yield diagnostic (pass@1 before vs after each
  round) is exactly the instrument that would show it — as a flat line. **Not in §10's risk table.**
  Consider adding it, and consider measuring preservation bias directly at S10 rather than inferring
  it from a flat repair curve.
- **The setting is not SCMD's.** LLaDA-8B, natural-language and code benchmarks, 64 denoising steps,
  no verifier in the loop. SCMD re-masks a *verifier-identified* span rather than letting the sampler
  choose, which is a strictly stronger signal than anything measured here — the error position is
  ground truth, not model confidence. Whether that is enough to defeat preservation bias is open, and
  it is a genuinely favourable difference, not a reason to dismiss the finding.
- **SCOPE is a post-training stage SCMD has no budget line for.** §11's plan is train-then-evaluate.
  If preservation bias shows up at S16, the remedy costs a training stage that is not in the 52-hour
  GPU estimate.
