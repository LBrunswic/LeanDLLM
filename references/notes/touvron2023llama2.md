# touvron2023llama2 — Llama 2: Open Foundation and Fine-Tuned Chat Models

Hugo Touvron, Louis Martin, Kevin Stone, et al. (GenAI, Meta)
arXiv preprint (2023) · arXiv:2307.09288 · fetched 2026-12-23 · `pdf/2307.09288.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md` — "practice" table.** One token budget (2T)
  for every model size from 7B to 70B, so the tokens-per-parameter ratio ranges over an order of
  magnitude within one family — evidence that production budgets are set by data and cost, not by a
  per-size optimum.

## Verified quotes

> "Specifically, we performed more robust data cleaning, updated our data mixes, trained on 40% more
> total tokens, doubled the context length, and used grouped-query attention (GQA) to improve
> inference scalability for our larger models." — §2

> "We trained on 2 trillion tokens of data as this provides a good performance–cost trade-off,
> up-sampling the most factual sources in an effort to increase knowledge and dampen
> hallucinations." — §2.1

> "We observe that after pretraining on 2T Tokens, the models still did not show any sign of
> saturation." — Figure 5

> "Token counts refer to pretraining data only." — Table 1

**Transcribed from Table 1** (not a checked quote): Llama 2 7B, 13B, 34B, 70B, each on **2.0T**
tokens. Tokens per parameter **[d]**: ~286, ~154, ~59, ~29.

## Caveats
- `grattafiori2024llama3` (§1) describes Llama 2's corpus as "1.8T tokens", against this paper's
  2.0T. The two numbers may count different things (corpus vs tokens trained); this report quotes
  the Llama 2 paper's own 2.0T for the training budget.
- "Up-sampling the most factual sources" means some repetition, but the paper gives no per-source
  epoch table (unlike `touvron2023llama`).
- **Scale:** decoder-only AR, 7B–70B, natural language + code. No formal mathematics.
