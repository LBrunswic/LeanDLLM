# li2025tokdrift — TokDrift: When LLM Speaks in Subwords but Code Speaks in Grammar

Yinxi Li, Yuntian Deng, Pengyu Nie (University of Waterloo)
2025 · arXiv:2510.14972 · fetched 2026-08-17 · `pdf/2510.14972.pdf`

## Substantiates

- **The empirical case that "less naive than syntactic tokenization" is the right instinct, measured
  rather than argued.** BPE segments are learned from statistics, not grammar, so two semantically
  identical snippets tokenize differently over superficial differences — whitespace, identifier
  naming. TokDrift applies semantics-preserving rewrites to create variants differing *only* in
  tokenization and measures the behavioural change across nine code LLMs including models over 30B.
  The framing generalises directly: if a subword tokenizer is a lossy, grammar-blind encoding of
  program structure, then a *structural* channel beside it is buying back something real.
- **It locates the damage, which is the part that matters for SCMD's design.** The analysis puts the
  origin in the **early embeddings**, where subword segmentation fails to capture grammar token
  boundaries. That is the same locus S5 addressed for Lean by isolating a pre-token-final `)` —
  paying 3.40% of the token budget to raise `span_align_frac` from 0.9609 to 0.9967 — and it is the
  outside evidence that the 3.40% was buying something rather than tidiness.
- **It is the tier's honest counter-case to the whole enterprise.** If naive subword tokenization of
  Lean source were already adequate, a structural signature would be redundant. TokDrift is the
  measurement that says it is not — and it is also the measurement that says the effect persists at
  30B, so scale is not the fix.

## Verified quotes

The mechanism, abstract:

> "on subword tokenizers, such as byte-pair encoding (BPE), learned from mixed natural language text and programming language code but driven by statistics rather than grammar. As a result, semantically identical code snippets can be tokenized differently depending on superficial factors such as whitespace or identifier" — abstract

The instrument, abstract:

> "a framework that applies semantic-preserving rewrite rules to create code variants differing only in tokenization. Across nine code LLMs, including large ones with over 30B parameters, even" — abstract

**Where the damage is**, abstract:

> "shows that the issue originates in early embeddings, where subword segmentation fails to capture grammar token boundaries. Our findings identify misaligned tokenization as a hidden obstacle to reliable code understanding and generation, highlighting the need for grammar-aware tokenization for future code LLMs." — abstract

The concrete example, Figure 1:

> "Example of tokenization misalignment. Adding a space between dot" — Figure 1 caption

The framing, §1:

> "subwords and syntax means that LLMs do not always process code in the units that programmers or compilers would expect." — §1

## Caveats

- **Scale and setting: nine general-purpose code LLMs, decoder-only, 2025, on mainstream programming
  languages.** SCMD trains its own tokenizers (`ms16k`/`ms32k`, Metaspace + layout codec, measured
  3.8206/4.0888 chars per token) on Lean alone rather than on mixed natural language and code, which
  is *not* the setting the paper's diagnosis is drawn from. Some of the drift it measures comes from
  the mixed-corpus provenance SCMD does not share.
- **The rewrites are semantics-preserving in the source language, and Lean is
  indentation-sensitive** — the whitespace half of their rewrite class is not freely available here,
  and GAP-TOK-001 exists precisely because a whitespace-destroying tokenizer cannot emit compilable
  Lean at all. SCMD's exposure to this failure mode is therefore different in kind, not just in
  degree.
- **"Even large models" is a robustness claim about the *effect existing*, not a quantified scaling
  curve.** Cite the persistence, not a magnitude.
- **The paper prescribes grammar-aware tokenization and does not build one.** The prescription is
  where lane I.5 stops and the candidate menu starts.
