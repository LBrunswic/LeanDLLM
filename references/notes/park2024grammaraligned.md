# park2024grammaraligned — Grammar-Aligned Decoding

Kanghee Park, Jiayu Wang (University of Wisconsin-Madison), Taylor Berg-Kirkpatrick, Nadia
Polikarpova (UC San Diego), Loris D'Antoni (University of Wisconsin-Madison)
NeurIPS 2024 · arXiv:2405.21047 · fetched 2026-08-17 · `pdf/2405.21047.pdf`

## Substantiates

- **The adversarial entry for lane B, and the one that bears hardest on SCMD's evaluation
  standard.** Grammar-constrained decoding **distorts the model's distribution**: the outputs are
  grammatical but appear with likelihoods not proportional to the model's own, and are therefore
  *low-quality*. SCMD's ranking key since the 2026-08-09 executive decision is verified **pass@32+**,
  and the retirement of R4 rested on the reading that SCMD is a *diversity* method whose pass@k
  curve saturates more slowly than the AR arm's. A decoder modification that narrows the sampled
  distribution attacks precisely the property the project decided to be measured on. This is the
  risk the dossier must attach to every candidate in lane B, and it is measured rather than argued.
- **It also gives the repair, which is what keeps lane B alive.** ASAp — adaptive sampling with
  approximate expected futures — uses prior sample outputs to soundly over-approximate the future
  grammaticality of prefixes, guaranteeing grammatical output while provably matching the model's
  distribution *conditioned on* the grammar. So the choice is not "constrain and lose diversity" but
  "constrain naively and lose diversity, or constrain correctly and pay for the expected-future
  estimate".
- **It names the problem, which is half of what a dossier is for.** *Grammar-aligned decoding* is
  the thing SCMD would want; *grammar-constrained decoding* is the thing every other entry in this
  lane implements.

## Verified quotes

**The distortion**, abstract:

> "GCD techniques (and in general constrained decoding techniques) can distort the" — abstract

> "distribution, leading to outputs that are grammatical but appear with likelihoods that are not proportional to the ones given by the LLM, and so ultimately are low-quality." — abstract

The problem statement and the algorithm, abstract:

> "We call the problem of aligning sampling with a grammar constraint, grammar-aligned decoding (GAD), and propose adaptive sampling with approximate expected futures (ASAp), a decoding algorithm that guarantees the output to be grammatical while provably producing outputs that match the conditional probability of the LLM's distribution conditioned on the given grammar constraint." — abstract

> "Our algorithm uses prior sample outputs to soundly overapproximate the future grammaticality of different output prefixes." — abstract

The result, abstract:

> "Our evaluation on code generation and structured NLP tasks shows how ASAp often produces outputs with higher likelihood (according to the LLM's distribution) than existing GCD techniques, while still enforcing the desired grammatical constraints." — abstract

Stated as the paper's own framing, §1:

> "introduce a new problem: structured decoding distorts the LLM's learned language distribution, effectively hindering the LLM's capabilities." — §1

## Caveats

- **Scale and setting: autoregressive LLMs on code generation and structured NLP, NeurIPS 2024.**
  ASAp is defined over *prefixes* and uses prior samples to estimate a prefix's expected future
  grammaticality — a notion that presupposes left-to-right generation. A masked diffusion model has
  no prefix; whether the same correction exists for a factorized mean-field posterior is not
  addressed here and is not addressed by `dang2026automatadiffusion` either, which guarantees
  constraint satisfaction rather than distributional alignment.
- **The distortion claim is the transferable part, not the fix.** The dossier should carry "expect
  constrained decoding to narrow the distribution unless something is done about it" as a hazard
  attached to every lane B candidate, and record that the published repair is AR-only.
- **"Low-quality" is measured by likelihood under the model**, not by task success. For SCMD the
  quantity that matters is verified pass@k over *distinct* proofs, which is neither. The right
  falsification test is cheap and named in the dossier: measure pass@1 and pass@32 under the same
  checkpoint with and without the constraint, and require both to improve.
