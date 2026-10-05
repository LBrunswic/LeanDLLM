# yehudai2025compositional — Compositional Reasoning with Transformers, RNNs, and Chain of Thought

Gilad Yehudai, Noah Amsel, Joan Bruna
NeurIPS 2025 (per the paper footer; arXiv:2503.01544v2) · `pdf/yehudai2025compositional.pdf`

**Tier: T2** — Peer-reviewed (the PDF footer reads "39th Conference on Neural Information Processing Systems (NeurIPS 2025)"). It is a theory paper with proofs in the appendices. The lower bound is conditional on TC0 ≠ NC1, and the upper bounds are explicit constructions with hardmax attention and log precision. No experiments, so nothing is measured about what training finds.
**Relevance: 2** — Q3/Q4 (theory): the minimum depth a single forward pass needs for a k-level composition, and the depth-vs-serial-steps trade-off (CoT ≈ more passes). The construction uses **no attention masking**, i.e. a bidirectional stack, which is the relevant regime for a masked-diffusion denoiser.
**Read:** full text, §1–7. Proofs in App. A were skimmed.

## Summary
The paper defines Compositional Reasoning Questions (CRQs): trees whose leaves carry vectors and whose internal nodes answer by argmax-dot-product over their children's answers. Boolean formula evaluation is a special case, so CRQ is NC1-hard. It proves:
- A transformer of depth L−1 (embedding dim O(d + log n)) solves every CRQ of tree depth ≤ L. All sub-questions at one tree level are solved in a single layer, in parallel.
- Constant-depth, polynomial-size, log-precision transformers cannot solve all CRQs, assuming TC0 ≠ NC1. Depth must grow with tree depth.
- RNNs need O(log n) hidden size with a favourable input order, and O(n) with an adversarial one.
- Constant-depth transformers with n CoT tokens suffice, while O(log n) CoT tokens do not.

None of the three architectures dominates.

## Key points
- [V] Task: CRQ, a tree-structured composition (e.g. Boolean formula evaluation, nested arithmetic). The tree structure is supplied through positional encodings (each node carries its id, its parent id, and its depth). The metric is exact solvability, a theoretical expressivity claim (§3.1, §4.1).
- [V] Upper bound (Thm 4.1): depth L−1 suffices for CRQs of depth ≤ L, with embedding dimension O(d + log n). One layer solves all sub-questions at one tree level, so the **depth needed tracks the composition depth, not the input size** (§4.1).
- [V] Lower bound (Thm 4.3): under TC0 ≠ NC1, no constant-depth transformer of polynomial size with O(log n) precision solves all CRQs of size n. For a balanced binary tree, log(n) layers suffice and a constant number does not (§4.2).
- [V] The construction stacks *identical* layers ("We construct each layer of the transformer to be exactly the same"). It is therefore a looped transformer in effect (§4.1).
- [V] The model has no attention masking (and no layer norm). The lower bounds are said to hold with masking and layer norm too (§3.2). The construction is bidirectional: a parent attends to its children wherever they are in the sequence.
- [V] Trade-off: constant-depth transformers with n CoT tokens (one per sub-question) solve CRQs, while O(log n) CoT tokens are insufficient (§6, Thm 6.1).
- [P] Mapping to "serial steps the generating stack can perform": a k-level composition needs about k serial layer applications in one pass (k−1 by Thm 4.1). Alternatively, the serial steps can be moved into extra generated tokens or passes (CoT). For an iterative denoiser, extra denoising passes are in principle another way to supply serial steps, but **this paper does not analyse diffusion**. That reading is mine.
- [V] Related work flagged: Chen et al. [2024] prove "L-layer decoders are strictly weaker than L + 1-layer decoders for the task of function composition" (causal masking) (§2).
- [V] Limitation the authors state: "our work only considers the expressiveness point of view". Optimisation and generalization are left open (§7).

## Verified quotes
> "Theorem 4.1. For any L, n ∈ N there exists a transformer T with depth L − 1 and embedding dimension O(d + log(n)) that solves all CRQs with at most n nodes and depth at most L."

> "the transformer is able to solve all the sub-questions in the tree of the same depth with just one layer."

> "Theorem 4.3. Under the assumption that TC0 ̸= NC1 , for any L ∈ N and polynomial P (x), there exists n ∈ N such that no transformer with depth L, a number of parameters that is smaller than P (n) and O(log(n)) bit-precision can solve all CRQs of size n."

> "There exists a transformer that can solve all CRQs of this shape with log(n) layers, but not with a constant number of layers."

> "We construct each layer of the transformer to be exactly the same."

> "For simplicity, we do not use layer normalization or attention masking (though the lower bounds like Theorem 4.3 generally hold against ... models that include them)."

> "For transformers with chain of thought, our construction uses n CoT tokens for input size n."

> "we know that transformers need more than logarithmically many CoT tokens to solve CRQs."

> "Our results indicate that although transformers are highly parallelizable, they must be deep to be able to solve CRQs; in particular, the depth must scale with the depth of the CRQ tree."

> "prove that L-layer decoders are strictly weaker than L + 1-layer decoders for the task of function composition."

> "Second, our work only considers the expressiveness point of view"

## Methods and evidence
- Data / setting: theoretical. Hardmax single-head attention plus ReLU MLPs, log-bit precision, structure-aware positional encodings. The softmax extension is approximate (error ε).
- Baselines: comparison across architectures (deep transformer, RNN, transformer with CoT) on resource scalings (Table 1).
- Evaluation: proofs (App. A–F). No empirical component.
- Artifacts: none needed.

## Limitations and caveats
- The lower bound is conditional (TC0 ≠ NC1) and worst-case over all CRQs. Real proof terms need not hit the worst case.
- The tree structure is handed to the model through positional encodings. Parsing it from a flat sequence costs extra O(log n) depth (§4.2, end).
- Expressivity is not learnability. [[kohli2026loop]] and [[petty2023impact]] show trained models can fail to *use* available depth compositionally.
- Says nothing about width/depth at matched parameters, about encoder vs decoder, or about small-scale constants.

## Contradictions and tensions
- [[tian2024physics]]: agrees in direction. Tian refuses the literal "t steps needs depth t". Yehudai's construction is exactly one layer per tree level, but it is only an upper bound; the lower bound is asymptotic.
- [[kohli2026loop]]: consistent. The learnable hop depth is bounded by layer count, and identical (tied) layers suffice in the construction. Kohli finds tied layers are what make the composition generalize.
- [[petty2023impact]]: Petty's structural-generalization failure (deeper nesting than trained) fits a depth-scales-with-tree-depth requirement. Petty's few-layer saturation on lexical cases is consistent, because those cases do not deepen the tree.

## Open questions
- Does an iterative bidirectional denoiser (T passes of an L-layer stack) obtain ~T·L serial composition steps, as looped transformers do, or does re-masking/discretisation between passes break the chain?
- What tree depth do proof terms in the target corpus actually have? That fixes the minimum depth or passes on this account.

## Leads for next round
- cited: Chen, Peng & Wu 2024, "Theoretical limitations of multi-layer transformer" (arXiv:2412.02975): an L vs L+1 layer separation for function composition in decoders.
- cited: Merrill & Sabharwal 2023c/2025, "The parallelism tradeoff" and "A little depth goes a long way: The expressive power of log-depth transformers" (arXiv:2503.03961) (log-depth expressivity). Sanford, Hsu & Telgarsky 2024b, "Transformers, parallel computation, and logarithmic depth"; Sanford et al. 2024a (arXiv:2405.18512), transformers and graph tasks at log depth / k-hop induction.
- cited: Feng et al. 2024, "Towards revealing the mystery behind chain of thought" (arithmetic needs CoT at constant depth). Giannou et al. 2023, "Looped transformers as programmable computers".
- cited: Amiri et al. 2025, a finite-precision Ω(n) CoT lower bound.
- term: "NC1-hard", "TC0", "Boolean formula evaluation problem", "log-depth transformer", "diffusion/denoising steps as serial computation" (search for theory of masked-diffusion expressivity vs depth).
