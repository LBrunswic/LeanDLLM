# rabinovich2017asn — Abstract Syntax Networks for Code Generation and Semantic Parsing

Maxim Rabinovich, Mitchell Stern, Dan Klein (Computer Science Division, UC Berkeley)
ACL 2017 · arXiv:1704.07535 · fetched 2026-08-17 · `pdf/1704.07535.pdf`

## Substantiates

- **The origin of the modular grammar decoder that `yin2018tranx` and `yang2019astactic` both
  descend from**, and the paper that names the property SCMD's decoder lacks: the output must be
  **well-formed**, and a sequence decoder does not account for that. Its decoder's *modular
  structure parallels the structure of the output tree* and is determined dynamically as the tree is
  built.
- **It states the taxonomy of output constraints the dossier needs**, and it is a three-level
  ladder, not a binary: **well-formedness**, **well-typedness**, **executability**. SCMD's own
  `verified` is the same ladder under different names — parses (well-formed), elaborates and is
  admissible against `BASE ∪ A` (well-typed, roughly), closes the goal with acceptable axioms
  (executable). Nothing in SCMD's decoder addresses even the first rung, which is what the measured
  3.15–3.86× parse-failure ratio against the AR arm is.
- **It also names why the problem is hard in the right way**: these tasks are *structured but not
  synchronous* — the output structure diverges from the input structure. SCMD's input is a set of
  `K` premise slots plus a target statement; its output is a proof whose structure is nothing like
  either. That is the same asynchrony, and it is why an encoder-side structural representation
  (lane C's C1) does not by itself fix a decoder-side structural problem (C3).

## Verified quotes

The framework, abstract:

> "partially structured) inputs to well-formed, executable outputs. We introduce abstract syntax networks, a modeling framework for these problems. The outputs are represented as abstract syntax trees (ASTs) and constructed by a decoder with a dynamically-determined modular structure paralleling the structure of the output tree." — abstract

The benchmark result, abstract:

> "dataset for code generation, our model obtains 79.2 BLEU and 22.7% exact match" — abstract

**Structured but not synchronous**, §1:

> "are challenging in part because they are structured (the output must be well-formed) but not synchronous (the output structure diverges from the input structure)." — §1

**The three-rung constraint ladder**, §1:

> "using encoder-decoder frameworks to exploit the sequential structure on both the input and output side. Yet these approaches do not account for much richer structural constraints on outputs—including well-formedness, well-typedness, and executability." — §1

## Caveats

- **Scale and setting: the HearthStone card-to-code benchmark and two semantic-parsing datasets,
  ACL 2017.** BLEU and exact match on small datasets with small models; nothing here transfers as a
  number.
- **It is the oldest entry in this lane and its architecture is superseded** by `yin2018tranx`'s
  transition system and by everything since. It is archived for the framing — the three-rung ladder
  and the structured-but-not-synchronous observation — which is what the dossier reuses.
- **Modular decoders are the opposite of SCMD's design.** SCMD's decoder is one transformer over a
  static `Ly` sequence, and `torch.compile` contributes 1.19× *because* every shape is static. A
  dynamically-determined modular decoder is dynamic shapes by construction, which is a measured cost
  in this project, not a neutral design difference.
- **Nothing here is about proofs.** The nearest ITP instance is `yang2019astactic`, archived beside
  it, which is the entry to cite for anything about tactics.
