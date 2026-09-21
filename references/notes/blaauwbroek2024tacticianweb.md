# blaauwbroek2024tacticianweb — The Tactician's Web of Large-Scale Formal Knowledge

Lasse Blaauwbroek (Institut des Hautes Études Scientifiques, France)
2024 · arXiv:2401.02950 · fetched 2026-08-17 · `pdf/2401.02950.pdf`

## Substantiates

- **The clearest statement anywhere in this tier of why a graph beats a string for a bound-variable
  language, and it is exactly SCMD's situation.** A name in a term is a *pointer that must be
  resolved*, and resolution is implicit knowledge the reader has to reconstruct. Replace the name
  with an explicit edge to its binder and two consequences follow immediately: the resolution
  procedure disappears, and α-equivalence becomes graph equality. SCMD pays the first cost in
  `scmd/lean/deps.py` (S3's dotted-namespace rule, 16.2% of mathlib mis-resolved by the naive
  reading) and the second in every encoding decision it has taken.
- **"Two terms are equal if and only if their graph encodings are equal (bisimilar)" is the
  losslessness statement candidate C5 rests on**, and it is stronger than `wang2017deepgraph`'s
  because it is an iff over a dependent type theory rather than a construction claim over HOL.
- **It also supplies the review's honest framing device.** The paper explicitly weighs *text vs AST
  vs graph* rather than asserting the graph wins, and it says each has advantages and
  disadvantages. That is the posture the review's candidate menu takes, and citing it here means the
  menu's shape is precedented rather than invented.

## Verified quotes

The dataset and its two encodings, abstract:

> "proof assistant, the platform exports a dataset containing a wide variety of formal theories, presented as a web of definitions, theorems, proof terms, tactics, and proof states. Theories are encoded both as a semantic graph (rendered below) and as human-readable text, each with a unique set of advantages and disadvantages." — abstract

Why names are the problem, §1:

> "One major source of implicit information is the use of names, notations, and variables to reference objects." — §1

> "the variable was bound. Determining which quantifier belongs to n requires a complex name-resolution procedure. This procedure is implicit knowledge. In a graph, we can forego name resolution by replacing the name of a variable with an explicit edge towards their binder." — §1

**The α-equivalence consequence**, immediately after:

> "Such an encoding also eliminates the need for an implicit algorithm to determine if two terms are equal" — §1

> "Two terms are equal if and only if their graph encodings are equal (bisimilar)." — §1

The mono-graph framing, §1:

> "theory now becomes a large mono-graph instead of a collection of loose sentences connected only through implicit conventions." — §1

And the even-handedness the review borrows:

> "Despite the philosophical arguments in favor of a graph-based representation above, there are many other practical reasons for choosing a particular representation. Here, we discuss the relative advantages and disadvantages of representing mathematics as text, abstract syntax trees, or graphs in the context of machine learning research for theorem proving." — §1

## Caveats

- **Scale and setting: Coq, exported through Tactician, 2024.** It is a dataset and platform paper —
  there is no model, no ablation and no effect size in it. Cite it for the representation argument
  and the bisimilarity property; every performance claim in this lane belongs to
  `blaauwbroek2024graph2tac`.
- **The bisimilarity claim is about *their* encoding of *Coq* terms.** Lean's `Expr` has its own
  binder representation (de Bruijn indices already, plus `mdata`, metavariables, universe levels and
  `letE`), so the same property would have to be re-established, not inherited.
- **A graph that is equal iff the terms are equal is maximally *discriminating*, which is the
  opposite of what retrieval wants.** SCMD needs premises that are *similar* to score close, and an
  exact-equality encoding gives no gradient of similarity at all. This is the axis the review must
  keep straight: `blaauwbroek2024hashingcontext` and this paper sit at the lossless end,
  `DiscrTree` keys and WL labels in the middle, and a learned code at the lossy end. Choosing is
  choosing where on that axis SCMD wants to be, and no paper answers it.
- **No token serialisation is proposed.** Same gap as the rest of lane I.2.
