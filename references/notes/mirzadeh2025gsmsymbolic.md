# mirzadeh2025gsmsymbolic — GSM-Symbolic: Understanding the Limitations of Mathematical Reasoning in Large Language Models

Iman Mirzadeh, Keivan Alizadeh, Hooman Shahrokhi, Oncel Tuzel, Samy Bengio, Mehrdad Farajtabar ·
Apple / Washington State University · ICLR 2025
arXiv:2410.05229 · fetched 2026-08-01 · `pdf/2410.05229.pdf`

## Substantiates

- **whitepaper §7.1 — "distractor sampling is the whole experiment".** §7.1 asserts that a model
  given easy negatives *"learns a shallow topic filter, not proof combinatorics"*, and calls this
  *"the single largest risk to the validity of the result"*. That is a design intuition with no
  citation behind it. GSM-NoOp is the measurement: adding **one** irrelevant-but-plausible clause
  costs up to 65% of accuracy.
- **§10 R2 — "distractors trivially separable"**, and its inverse. This is the external evidence
  that irrelevant context is not a mild perturbation.

## Verified quotes

> "When we add a single clause that appears relevant to the question, we observe significant
> performance drops (up to 65%) across all state-of-the-art models, even though the added clause
> does not contribute to the reasoning chain needed to reach the final answer." — abstract

> "To create the templates, we add seemingly relevant but ultimately inconsequential statements to
> GSM-Symbolic templates. Since these statements carry no operational significance, we refer to them
> as 'No-Op'." — §4.4

> "there is a catastrophic performance decline across all tested models, with the Phi-3-mini model
> experiencing over a 65% drop, and even stronger models such as o1-preview showing significant
> declines." — §4.4

> "We hypothesize that this decline is due to the fact that current LLMs are not capable of genuine
> logical reasoning; instead, they attempt to replicate the reasoning steps observed in their
> training data." — abstract

> "their performance significantly deteriorates as the number of clauses in a question increases."
> — abstract

## What it says about SCMD, in both directions

**In favour of the design.** §7.1's four tiers and its per-epoch resampling exist to make
distractor pressure the training signal rather than an evaluation surprise. GSM-NoOp is what happens
when a model meets that pressure for the first time at test time. SCMD's `K ~ U{8,16,32,64}` also
directly exercises the clause-count axis this paper finds degrades monotonically — for SCMD that
axis is `K`, and §9 already reports pass@1 by `K`.

**Against the interpretation, and this is the load-bearing half.** The paper's conclusion is that
the failure reveals *"in-distribution pattern-matching"* rather than reasoning. SCMD trains **on**
the perturbed distribution — distractors are resampled every epoch (§7.2) — so a good SCMD score
under distractors is in-distribution by construction and is **not** evidence of the thing GSM-NoOp
withholds credit for. What it is evidence of is that the selection task was learned, which is C1's
claim and no more. The ablations that carry the weight remain R1's deps-removed collapse and the
`novel_premises` split (§7.3), not the presence of distractors at training time.

**A calibration for R2, which currently has no scale.** R2's detection is *"near-100% premise
precision with low pass@1"*, with no statement of what a *normal* distractor cost looks like. The
65% figure is a ceiling from an adjacent field: if SCMD's pass@1 barely moves between the `random`
and `retrieval-hard` curricula, the tier is not doing its job — that is the same reading S7's
`discriminability_gap` produces from the retrieval side, arriving from the model side.

## Caveats

- **Grade-school word problems in natural language, few-shot prompted.** Not Lean, not premise
  selection, no formal verifier, and every model tested is a large pretrained LLM. The 65% is not a
  number SCMD can be compared against, and no §9 row should cite it as a bar.
- **A "No-Op" clause and a §7.1 distractor are not the same object.** A No-Op clause is *inserted
  into the problem statement* and is genuinely inert. A distractor occupies a `BASE` slot, and
  `retrieval-hard` draws it from statements that may in fact be usable (`qu2021rocketqa`) — so
  SCMD's negatives are weaker in one sense (they are not part of the question) and stronger in
  another (they are not reliably inert).
- **Contested.** The paper's framing — that LLMs do no genuine reasoning — drew substantial
  published pushback. Nothing above depends on that framing; the quoted measurement is a
  distributional-robustness result and stands independently of what one concludes from it.
