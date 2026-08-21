# muendler2025constraineddiffusion — Constrained Decoding of Diffusion LLMs with Context-Free Grammars

Niels Mündler, Jasper Dekoninck, Martin Vechev (Department of Computer Science, ETH Zurich)
2025 · arXiv:2508.10111 · fetched 2026-08-17 · `pdf/2508.10111.pdf`

## Substantiates

- **The single most directly integrable mechanism found in this pass, and it is aimed at SCMD's
  largest measured defect.** The pilot's own audit records that SCMD fails to produce parseable Lean
  on **3.15–3.86× as many draws** as the matched AR arm, and names that as the largest identified
  cause of the pass@1 deficit (0.10750 against 0.18125). This is the first constrained decoding
  method for **diffusion** models under context-free grammars — not a port of an autoregressive
  technique, but a construction for the setting where positions are filled *in no particular order*.
- **The reduction is what makes it work for a denoiser, and it is the part to understand.**
  Constrained decoding is reduced to **additive infilling** — can this partial output, with holes,
  be completed to a valid word? — which is exactly the question a masked-diffusion sampler faces at
  every step, and which no autoregressive prefix-based constrainer can answer. That is then reduced
  to deciding whether the intersection of the target language with a *regular* language (the
  possible completions) is empty, with an efficient emptiness test for CFLs.
- **It states the gap it fills, and the gap is where SCMD sits.** Prior work constrains diffusion
  LMs **only to regular languages**; CFG constraining had not been applied to the multi-region
  infilling or diffusion paradigms at all. Lean's tactic sublanguage has nesting (brackets, `⟨…⟩`,
  `[…]`, `by` blocks) that a regular language cannot express, so the regular-only prior work would
  not have been enough.
- **The rejection loop is cheap to state and cheap to reason about**: intersect the CFG with the
  regular language of completions of the *updated* input; if empty, reject the proposal and sample
  again. SCMD's sampler already ranks and commits per position (`scmd/model/sample.py`), and
  GAP-M3-005 is precisely a *missing legality rule* at commit time — a drawn `<pad>` at a
  content-argmax position is committed, absorbed and render-deleted, one-sided and total across
  194/800 draws, **none of which succeeds**.

## Verified quotes

The contribution and the reductions, abstract:

> "present the first constrained decoding method for diffusion models, one that can handle formal languages captured by context-free grammars. We begin by reducing constrained decoding to the more general additive infilling problem, which asks whether a partial output can be completed to a valid word in the target language." — abstract

> "This problem also naturally subsumes the previously unaddressed multiregion infilling constrained decoding. We then reduce this problem to the task of deciding whether the intersection of the target language and a regular language is empty and present an efficient algorithm to solve it for context-free languages." — abstract

The result, abstract:

> "Empirical results on various applications, such as C++ code infilling and structured data extraction in JSON, demonstrate that our method achieves near-perfect syntactic correctness while consistently preserving or improving functional correctness. Importantly, our efficiency optimizations ensure that the computational overhead remains practical." — abstract

**The gap in prior work**, §2.1:

> "constrain DLMs specifically, but only to regular languages. To our knowledge, constrained decoding with CFGs has not yet been applied to the MRI or DLM paradigms." — §2.1

> "to regular languages, but can thus not handle important applications, such as C++ or JSON. No prior work supports multi-region infilling (MRI) or diffusion LLM (DLM) constraining with CFGs." — §1

The mechanism at a step, §1:

> "method then intersects the CFG with the regular language containing all possible completions of the updated input" — §1

> "If the proposal intersection is empty, the proposal is rejected and a new proposal is sampled. Otherwise, it is accepted and the decoding continues with the updated partial output" — §1

> "This intersection is non-empty if and only if a valid completion exists." — §1

The engineering that makes emptiness tractable, §1:

> "We first show that the language of possible completions is a regular language, enabling standard formal language operations to generate the intersection language. We then address the cubic size of the intersection language by applying optimizations for size reduction, such as employing a custom normal form." — §1

## Caveats

- **Scale and setting: C++ code infilling and JSON extraction with off-the-shelf diffusion LLMs
  (LLaDA-class), 2025.** Neither task is theorem proving and neither language is Lean; "near-perfect
  syntactic correctness" is a property of their grammars on their benchmarks.
- **It needs a context-free grammar, and Lean does not have one.** Lean 4's parser is
  recursive-descent plus Pratt with a **mutable token table** — `notation`, `macro` and `open` can
  turn a valid identifier into a keyword *inside a file* — so no static CFG for Lean exists. What
  may exist at SCMD's frozen pin (`fabf563a`, v4.31.0) is a grammar for the *tactic-block
  sublanguage the corpus actually uses*; S26 measured all 83 frozen base tactics as single tokens in
  `ms16kt` and `scmd/tok/complete.py:50` already excludes the query forms. Establishing soundness
  of such an approximation is work, and the dossier treats it as the gating question rather than an
  assumption.
- **The intersection is cubic before optimisation**, and their optimisations are for their grammars.
  A Lean tactic grammar's cost is unmeasured and would land in the sampler's inner loop, where
  SCMD's throughput is already the binding constraint on any eval campaign.
- **It constrains a token vocabulary.** SCMD's decoder emits over the augmented `[vocab; pointer]`
  space with `V + K_max` outputs frozen in the shard schema, and R9 records pointer/vocab logit
  competition as an open risk. A constrainer that masks only the vocabulary half would silently
  leave the pointer half unconstrained — the interaction is unaddressed here and is the second thing
  the dossier must state.
- **A public implementation exists** (`eth-sri/constrained-diffusion`), which is why it is proposed
  for Tier D — pinned and read, not installed.
