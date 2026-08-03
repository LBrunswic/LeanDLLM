# fujinuma2026infilling — Unlocking Prompt Infilling Capability for Diffusion Language Models

Yoshinari Fujinuma, Keisuke Sakaguchi
Patronus AI / Tohoku University, RIKEN · arXiv:2604.03677 · fetched 2026-08-03 · `pdf/2604.03677.pdf`

## Substantiates
- **whitepaper §6 conditioning** — SCMD "never corrupts TARGET and BASE". This paper measures what a
  model loses when it is trained that way, in the closest published setting: response-only masking
  during SFT of LLaDA/Dream.

## Verified quotes
> "Masked diffusion language models (dLMs) generate text through bidirectional denoising, yet this
> capability remains locked for infilling prompts. This limitation is an artifact of the current
> supervised finetuning (SFT) convention of applying response-only masking." — abstract

> "To unlock this capability, we extend full-sequence masking during SFT, where both prompts and
> responses are masked jointly." — abstract

> "Our results suggest that training practices, not architectural limitations, are the primary
> bottleneck preventing masked diffusion language models from infilling effective prompts." — abstract

> "prompts remain fully visible while only responses are masked and denoised. As a result, these
> models are trained to denoise responses given clean prompts but never trained to denoise prompts.
> This is not an architectural limitation but a training one: the bidirectional architecture already
> supports prompt-side denoising, yet response-only masking during SFT withholds the necessary
> training signal." — §1

> "We identify that response-only masking during SFT creates a training-inference gap that prevents
> prompt infilling, and introduce full-sequence masking during SFT as the key ingredient to address
> this limitation." — §1, contributions

> "the bidirectional architecture supports prompt infilling, but response-only SFT never provides the
> necessary training signal" — §2.2

> "response-only masking during SFT prevents prompt infilling regardless of architecture" — §2.3

The fix, verbatim:
> "we introduce full-sequence masking that masks the entire sequence X = (P, R). For each training
> example, we sample a masking ratio t ∼ U(0, 1) and randomly select ⌊t × |X|⌋ tokens from the
> sequence to mask, exposing the model to diverse corruption patterns including prompt-only,
> response-only, and full-sequence masking." — §3.1

**Why this lands on SCMD.** SCMD's `TARGET` + `BASE` block is the prompt, and it is never masked in
training. Three consequences, in increasing order of cost:

1. **Unsupervised classifier-free guidance is unavailable** (`nie2025smdm` eq. 7 needs
   `p_θ(x₀ | all-mask condition, x_t)`, a distribution SCMD's model has never been trained on).
2. **The model cannot be asked to complete a partially-specified BASE**, which is exactly the
   deployment scenario for a premise-selection prover whose retriever returns fewer than `K` slots or
   whose `BASE` is under-specified.
3. `paraphrase`/finetuning corpora that vary a premise's *surface form* rely on the encoder having
   seen perturbed conditioning; a never-corrupted encoder is trained on exactly one surface per slot.

The fix is the same shape as `dieleman2022cdcd`'s 10% conditioning dropout and costs one training-time
flag: mask the conditioning on a small fraction of examples.

## Caveats
- **This is about SFT of already-pretrained 7B–8B models (LLaDA, Dream), not from-scratch pretraining
  at 47M.** SCMD's regime is pretraining, where the analogue of "response-only masking" is its
  clean-conditioning design; the mechanism (no training signal ⇒ no capability) is architecture- and
  scale-independent, but the *measured* effect sizes are not.
- The paper's target application is prompt *optimisation* (having the model write its own prompt
  template), which SCMD does not want. What transfers is the negative result about training practice,
  not the positive application.
- It does not measure whether full-sequence masking **costs** anything on the response-only task — i.e.
  it does not answer "is 10% conditioning dropout free for SCMD's primary objective?".
  `dieleman2022cdcd` §4.1 is the only evidence found on that, and says mixing is slightly *better*, at
  a different model class.
- Preprint under review; no venue as of fetch.
