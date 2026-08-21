# jakubuv2017enigma — ENIGMA: Efficient Learning-based Inference Guiding Machine

Jan Jakubův, Josef Urban (Czech Technical University in Prague)
AITP 2017 / CICM 2017 · arXiv:1701.06532 · fetched 2026-08-17 · `pdf/1701.06532.pdf`

## Substantiates

- **`doc/signature-tokenization.md` §2/§3 — the prior art for a depth-k tokenization of a term, and
  the paper that shows the current scheme is *not* it.** SCMD's signature encoding linearises Lean's
  `DiscrTree` conclusion key path — a single root-to-leaf-ish descent, truncated at depth *k*.
  ENIGMA's features are the *other* depth-k object: the **multiset of all directed root-oriented
  paths of length 3** in the term tree. Same "depth-k", different shape. That is candidate **C2** of
  the review's menu, and this is its origin.
- **The anonymisation question, in embryo.** ENIGMA already substitutes every variable and every
  Skolem symbol with a single special symbol before counting — the same move Lean's `DiscrTree`
  makes with `star`, arrived at independently and for the same reason (an unbounded symbol
  population cannot index a fixed-width feature space). SCMD measures that class at **0.65305** of
  every key path.
- **The consumer is a linear classifier over counts, not a sequence model.** The feature multiset is
  turned into a vector whose *i*-th entry counts occurrences, and LIBLINEAR reads it. That is
  exactly the "bag" consumer `doc/signature-tokenization.md:197` flags as its load-bearing caveat —
  so the bag is not a shortcut this project invented; it is the shape the whole ENIGMA line uses.

## Verified quotes

The feature definition, §3.2:

> "Several choices of clause features are possible" — §3.2

> "In this work we use term walks of length 3 as follows. First we construct a feature vector for every literal L in the clause C. We write the literal L as a tree where nodes are labeled by the symbols from" — §3.2

The variable-and-Skolem collapse, one sentence later — the `star` move:

> "In order to deal with possibly infinite number of variables and Skolem symbols, we substitute all variables and Skolem symbols with special symbols." — §3.2

What is counted:

> "the number of directed node paths of length 3 in the literal tree, provided the trees are oriented from the root. Finally, to construct the feature vector of clause C, we sum the vectors of all literals L" — §3.2

And the extraction is explicitly a multiset, not a sequence:

> "Function features constructs the feature tree of a literal L and collects all directed paths of length 3. It returns the result as a feature multiset" — §3.2

The vector the classifier reads:

> "length vector of natural numbers whose i-th member" — §3.2

> "specifies how often the i-th feature appears in the clause C." — §3.2

## Caveats

- **Scale and setting: first-order clausal logic in a saturation prover (E), on TPTP/Mizar-style
  problems, 2017.** SCMD is dependent type theory, no clausification, no saturation loop, and the
  consumer is a 47M encoder-decoder rather than a linear classifier. Nothing here is a number for
  SCMD; what transfers is the *representation*, which is why this entry exists.
- **Length 3 is asserted, not swept.** The paper gives no ablation over walk length, so "3" is a
  choice this line inherited rather than an optimum anyone measured. Do not read it as evidence for
  a particular *k* in SCMD's depth ladder; `signature_tokens.py` already measures 8/16/24/32 and
  `signature_ranking.py` 4/8/16/32/full, which is a sweep this paper never ran.
- **A clause is not a signature.** ENIGMA characterises clauses *generated during a proof search* in
  order to rank them; SCMD characterises a premise *statement* in order to retrieve it. The objects
  are similar and the tasks are not, and the paper's evaluation (proofs found within a time limit)
  has no analogue here.
- **Recommendation for SCMD: measure C2 before assuming C0 is the depth-k encoding.** The two differ
  in what they preserve — a path multiset keeps branching that a linearised key path flattens — and
  the existing `sig_terms_factory` harness can emit walk triples with no new Lean pass, because the
  key path already carries arity.
