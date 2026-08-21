# chvalovsky2019enigmang — ENIGMA-NG: Efficient Neural and Gradient-Boosted Inference Guidance for E

Karel Chvalovský, Jan Jakubův, Martin Suda, Josef Urban (Czech Technical University in Prague)
CADE-27 2019 · arXiv:1903.03182 · fetched 2026-08-17 · `pdf/1903.03182.pdf`

## Substantiates

- **The canonical statement of ENIGMA's feature vocabulary, and the one to cite for candidate C2.**
  `jakubuv2017enigma` introduces walks of length 3; this paper *names and enumerates* the feature
  families, and the naming matters because two of them are different depth-k objects over the same
  tree. **Vertical** features are top-down walks of length 3 — depth along the term. **Horizontal**
  features are a cut *across* one node's children — breadth at a single depth. SCMD's `DiscrTree`
  key path is closer to vertical and carries no horizontal information at all; the arity suffix in
  `Name/arity` is the only breadth signal it has.
- **`doc/signature-tokenization.md` §3 — the cost axis.** The paper's whole framing is that
  hand-crafted features are cheap and end-to-end neural encoders are expensive *inside a prover's
  inner loop*. SCMD's version of that axis is `signature_keys.py`'s measured **1,285.8 premises/s
  with no elaboration**, which is what makes a structural code affordable at corpus scale; a learned
  encoder (menu candidate **C6**) sits on the other side of exactly this line.
- **It is also the honest counterweight.** The paper's own result is that removing hand-crafted
  features in favour of a learned recursive network is *promising and not yet practical*, which is
  the reading the review should carry rather than "learned beats engineered".

## Verified quotes

The feature families, §3.1 — the passage that defines vertical and horizontal:

> "The original ENIGMA" — §3.1

> "uses term-tree walks of" — §3.1

> "length 3 as features, while the second version" — §3.1

> "reaches better results by employing various additional features." — §3.1

> "Vertical Features are (top-down-)oriented term-tree walks of length 3. For example, the unit clause P (f (a, b)) contains only features (P, f, a) and (P, f, b)." — §3.1

> "Horizontal Features are horizontal cuts of a term tree. For every term" — §3.1

The two-method framing, §1:

> "designed (handcrafted) clause features. The second method removes the need for manually designed features, and instead uses end-to-end training of recursive neural networks. Such architectures, when implemented naively, are typically expensive and may be impractical for saturation-style ATP." — §1

And why feature choice is load-bearing at all:

> "properties of clauses called features, and to encode these clause features by a fixed-length numeric vector. Various machine learning methods can handle numeric vectors and their success heavily depends on the selection of correct clause features." — §3

## Caveats

- **Scale and setting: first-order saturation proving in E, evaluated on Mizar-derived problems.**
  Not a language model, not a retrieval task, no held-out corpus in SCMD's sense. Everything here is
  a representation claim; no number transfers.
- **"Expensive" is measured against a prover's given-clause loop**, where the model is called on
  every generated clause, millions of times per proof attempt. SCMD calls a premise encoder once per
  premise per example, and `signature_keys.py` already shows the whole cited universe costs 85.7 s.
  The cost verdict does **not** transfer, and reading it as one would wrongly rule out C6.
- **The vertical/horizontal split is not ablated against each other.** The paper reports that "the
  second version reaches better results by employing various additional features" as an aggregate;
  it does not isolate horizontal features' contribution, so the review may say horizontal features
  exist and are unmeasured here, not that they are worth *n* points.
