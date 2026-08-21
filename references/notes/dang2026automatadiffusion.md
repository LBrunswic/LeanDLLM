# dang2026automatadiffusion — Constrained Decoding for Diffusion Language Models via Efficient Inference over Finite Automata

Meihua Dang, Stefano Ermon (Stanford University)
2026 · arXiv:2607.07026 · fetched 2026-08-17 · `pdf/2607.07026.pdf`

## Substantiates

- **The theoretical core of lane B, and the sentence SCMD most needs to read before building
  anything here: *masking tokens independently at each position is not enough*.** A masked diffusion
  model samples multiple positions simultaneously from a **fully-factorized mean-field**
  distribution, while a grammar constraint operates *globally* on the whole sequence — so locally
  valid tokens can still combine into an invalid sequence. Any naive per-position legality mask
  bolted onto `scmd/model/sample.py` would be exactly that unsound construction, and this is the
  paper that says so.
- **It gives the sound alternative and it is exact, not approximate.** Sample from the *constrained
  mean-field posterior* — the model's factorized prediction times the indicator that the completed
  sequence satisfies the constraint — by viewing the automaton as a graphical model whose support
  encodes the constraint. Constraint satisfaction **by construction**, for greedy and stochastic
  decoding, under parallel and block-wise schedules.
- **The scope is finite automata, which is the honest bound and also possibly enough.**
  `muendler2025constraineddiffusion` handles full CFGs by a rejection loop; this handles regular
  constraints exactly and cheaply. Whether SCMD's needs are regular is a real question with a real
  answer: GAP-M3-005 — no content after the first `<pad>` — is a **regular** property, and so are
  most of the per-position legality rules a proof emitter wants. The nesting in Lean tactic blocks
  is not. The dossier's job is to say which constraints fall on which side, because the cheap exact
  method covers one side entirely.
- **It is the paper that makes GAP-M3-005 a solved problem rather than a patch.** That gap is
  measured as one-sided and total: 194 of 800 SCMD draws leave content after the first `<pad>`, and
  **none of them succeeds**. As an automaton that is two states.

## Verified quotes

**The mean-field problem**, abstract:

> "break this assumption: they sample multiple positions simultaneously from a fullyfactorized mean-field distribution at each denoising step. In this paper, we present an exact and tractable algorithm for sampling from the constrained mean-field posterior under any constraint expressible as a finite automaton." — abstract

> "Viewing finite automata as graphical models, we obtain tractable representations of the constrained distribution that enable efficient inference. The approach guarantees constraint satisfaction by construction, supports both greedy and sampling-based decoding," — abstract

Stated again as the gap, §1 — the sentence to quote at anyone proposing a per-position mask:

> "dLLMs sample multiple tokens simultaneously from a fully-factorized mean-field distribution at each step. Because constraints operate globally, masking tokens independently at each position is not enough: locally valid tokens can still combine into invalid sequences." — §1

The construction, §1:

> "we introduce an exact and tractable inference algorithm that, at each diffusion step, samples from the constrained mean-field posterior" — §1

> "is the model's fully factorized mean-field prediction, and the indicator enforces the constraint globally on the complete sequence" — §1

> "Viewing the automaton as a graphical model encoding constraint" — §1

> "as its support, we are able to obtain a tractable representation for the constrained mean-field prediction" — §1

> "which enables efficient sampling. Our approach guarantees constraint satisfaction by construction, supports both greedy decoding and stochastic sampling, and applies to parallel and block-wise decoding" — §1

## Caveats

- **Scale and setting: 2026 preprint, off-the-shelf diffusion LLMs on structured-generation
  benchmarks.** No theorem proving; no Lean; the constraints evaluated are the usual JSON/regex
  family.
- **Finite automata only.** Anything requiring balanced nesting — Lean's `⟨…⟩`, `[…]`, `by` blocks,
  bracketed `rw` chains — is outside the class, and that is most of what makes SCMD's output fail to
  parse. Use this for the per-position legality rules; use `muendler2025constraineddiffusion` for
  the grammar, and pay its cost.
- **The constraint is on the token sequence.** SCMD's decoder emits over `[vocab; pointer]` with
  `V + K_max` outputs and renders pointer labels into premise names afterwards, so the *string* the
  grammar would judge is not the sequence the model emits. Reconciling those two alphabets is a real
  design step and no paper in this tier does it.
- **"Exact" is exact for the constrained mean-field posterior**, which is itself an approximation to
  the true joint. It removes the constraint-violation error, not the independence error.
