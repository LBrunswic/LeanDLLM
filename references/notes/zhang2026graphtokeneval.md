# zhang2026graphtokeneval — Revisiting Graph-Tokenizing Large Language Models: A Systematic Evaluation of Graph Token Understanding

Zhongjian Zhang, Yue Yu, Junping Du (Beijing University of Posts and Telecommunications),
Mengmei Zhang, Xiao Wang, Chuan Shi
2026 · arXiv:2605.03514 · fetched 2026-08-17 · `pdf/2605.03514.pdf`

## Substantiates

- **The adversarial entry for lane I.3, and the one that stops the review from recommending
  Graph2token on enthusiasm.** Six representative graph-tokenizing LLMs are evaluated with an
  instrument built to ask whether the graph tokens are being *used*, and the finding is that they
  are not fully understood: models are over-sensitive or over-insensitive to instruction changes and
  **rely heavily on text for reasoning**. A structural channel that the model routes around is a
  channel that costs tokens and buys nothing — which is a failure mode SCMD can actually check for,
  because `ptr_frac_gold` already exists as a precedent for measuring whether a channel is being
  read at all.
- **It is the direct methodological warning for how SCMD would evaluate a signature channel.** The
  project has been bitten by exactly this shape before: GAP-RUNS-016, where main-150M trained for
  263,800 steps reading every pointer label as an ordinary token while `ptr_frac_gold = 0.0` sat in
  the store unread. A signature channel needs its own gold-control from the first step, and this
  paper is the outside evidence that "the tokens are present and attended to" is not the same as
  "the tokens are used".
- **Its second finding is the subtle one**: graph tokens *do* preserve task-relevant information and
  *do* receive attention across layers, yet their utilisation varies by model and by instruction
  variant. Presence, attention and use are three different things, and only the third matters.

## Verified quotes

The challenge, abstract:

> "a widely recognized paradigm, Graph-Tokenizing LLMs (GTokenLLMs) compress complex graph data into graph tokens and treat them as prefix tokens for querying LLMs, leading many to believe that LLMs can understand graphs more effectively and efficiently. In this paper, we challenge this belief" — abstract

The instrument, abstract:

> "we formalize a unified framework for GTokenLLMs and propose an evaluation pipeline, GTEval, to assess graphtoken understanding via instruction transformations at the format and content levels." — abstract

**The three findings**, abstract:

> "Existing GTokenLLMs do not fully understand graph tokens. They exhibit over-sensitivity or over-insensitivity to instruction changes, and rely heavily on text for reasoning" — abstract

> "Although graph tokens preserve task-relevant graph information and receive attention across LLM layers, their utilization varies across models and instruction variants" — abstract

> "Additional instruction tuning can improve performance on the original and seen instructions, but it does not fully address the challenge of graph-token understanding, calling for further improvement." — abstract

Restated as the paper's own contribution list, §1:

> "Existing GTokenLLMs do not fully understand graph tokens, exhibiting either over-sensitivity or over-insensitivity to instruction changes, and relying heavily on textual attributes for reasoning." — §1

## Caveats

- **Scale and setting: six instruction-tuned graph-token LLMs on text-attributed graph benchmarks,
  2026.** The evaluation is built around *instruction* transformations, which presupposes an
  instruction-following model. SCMD has no instructions, no prompt, and no natural-language
  interface — its "instruction" is a fixed geometry. So GTEval as an instrument does not port.
- **"Rely heavily on text for reasoning" is diagnosed in a setting where the nodes carry rich
  textual attributes** (paper titles, abstracts). SCMD's premise slots also carry text — the rendered
  statement — so the failure mode is structurally available here, but the balance of information
  between the two channels is completely different and unmeasured.
- **A 2026 preprint** with no refereed venue recorded at archiving time; treat its findings as a
  well-designed negative result rather than a settled one.
- **It evaluates *soft* graph tokens produced by a projector.** SCMD's shipped signature channel is
  hard tokens in `ms16k`, which is a different object; the warning transfers as "measure whether the
  channel is used", not as "this specific failure will occur".
