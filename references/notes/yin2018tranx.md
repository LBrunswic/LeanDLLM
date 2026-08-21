# yin2018tranx — TranX: A Transition-based Neural Abstract Syntax Parser for Semantic Parsing and Code Generation

Pengcheng Yin, Graham Neubig (Language Technologies Institute, Carnegie Mellon University)
EMNLP 2018 (demo) · arXiv:1810.02720 · fetched 2026-08-17 · `pdf/1810.02720.pdf`

## Substantiates

- **The general statement of "grammar as action space", and the cleanest statement of what it
  buys.** The model emits a sequence of *transitions* over an abstract syntax description, so the
  target language's syntax **constrains the output space** and shapes the information flow, rather
  than being something the model has to learn to respect. That is the generic form of what
  `yang2019astactic` does for Coq tactics and what SCMD's decoder does not do at all.
- **The generalisation property is the one that decides whether this could ever apply to Lean.**
  TranX applies to a new meaning representation *by writing a new abstract syntax description* —
  the grammar is external knowledge supplied to the system, not baked into the architecture. For
  SCMD the question is not whether a transition system exists but whether a usable abstract syntax
  description of a Lean tactic block can be written at the frozen pin, which is lane B's B3 question
  arriving from the generation side.
- **It separates two things the dossier must keep apart**: the *representation* of the output (an
  AST under a declared grammar) and the *decoder* that walks it. SCMD could in principle adopt the
  first — emit a linearised transition sequence into its existing flat `Ly` budget — without the
  second, which is the cheap version of C3 and is the one the dossier should price.

## Verified quotes

The two advantages, abstract:

> "system based on the abstract syntax description language for the target MR, which gives it two major advantages: (1) it is highly accurate, using information from the syntax of the target MR to constrain the output space and model the information flow, and (2) it is highly generalizable, and can easily be applied to new types of MR by just writing a new abstract syntax description corresponding to the allowable structures in the MR." — abstract

The result, abstract:

> "Experiments on four different semantic parsing and code generation tasks show that our system is generalizable, extensible, and effective, registering strong results compared to existing neural semantic parsers." — abstract

Its ancestry — Abstract Syntax Networks, archived beside it, §2:

> "the abstract syntax description language (ASDL) framework" — §2

> "An ASN employs a modular architecture, generating an AST using specifically designed neural networks for each construct in the ASDL grammar." — §2

The grammar as external knowledge, §2:

> "Generalization ability" — §2

> "employs ASTs as a general-purpose intermediate meaning representation, and the task-dependent grammar is provided to the system as external knowledge to" — §2

## Caveats

- **Scale and setting: semantic parsing and code generation benchmarks (ATIS, GEO, Django,
  WikiSQL), 2018, small LSTM-class models.** No theorem proving, no dependent types, and the target
  grammars (Python, SQL, lambda calculus for semantic parsing) are static in a way Lean's is not.
- **ASDL grammars are declared once and do not change.** Lean 4's grammar is extended *inside a
  file* by `notation` and `macro`, and even `open` can turn an identifier into a keyword — so
  "just write an abstract syntax description" is not available for Lean in general. What may be
  available is a description of the frozen tactic sublanguage; establishing that is work, not a
  citation.
- **Transition sequences are longer than surface text.** SCMD's decoder budget is `Ly = 384` with a
  measured tail of 0.58–0.69% above it (R6); an AST-transition encoding of the same proof is
  typically longer than its source, so this candidate interacts with the length budget in a way the
  dossier must state rather than assume away.
- **It is autoregressive by construction** — a transition system is a sequential process — and SCMD
  is a masked-diffusion model that emits positions in parallel. Whether a transition sequence can be
  *denoised* rather than *generated left to right* is exactly the open question, and neither this
  paper nor lane B's constrained-decoding work answers it directly.
