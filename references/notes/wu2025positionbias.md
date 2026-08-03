# wu2025positionbias — On the Emergence of Position Bias in Transformers

Xinyi Wu, Yifei Wang, Stefanie Jegelka, Ali Jadbabaie (MIT LIDS / MIT CSAIL / TU Munich)
ICML 2025 · arXiv:2502.01951 · fetched 2026-08-03 · `pdf/2502.01951.pdf`

## Substantiates
- **whitepaper §5.1 — question (d) at the mechanism level.** `liu2024lostinmiddle` names the effect,
  `hsieh2024foundinmiddle` decomposes the attention it rides on; this paper identifies *what
  architectural components produce it*, which is the only way to know whether SCMD inherits it.
  The two named causes are the **causal mask** and **relative positional encodings**. SCMD's encoder
  has neither, and its decoder has no causal mask.
- **§5.2 / R5, R10** — it also derives attention sinks and in-context order sensitivity from the same
  framework, so it is the source that ties `gu2025attentionsink`, `liu2024lostinmiddle` and
  `lu2022fantastically` to one mechanism instead of three coincidences.

## Verified quotes

> "Recent studies have revealed various manifestations of position bias in transformer architectures,
> from the" [ ] "lost-in-the-middle" [ ] "phenomenon to attention sinks, yet a comprehensive
> theoretical understanding of how attention masks and positional encodings shape these biases
> remains elusive. This paper presents a graph-theoretic framework for analyzing position bias in
> multi-layer attention." — abstract

> "We uncover two key insights: First, causal masking inherently biases attention toward earlier
> positions, as tokens in deeper layers attend to increasingly more contextualized representations of
> earlier tokens. Second, we characterize the competing effects of the causal mask and relative
> positional encodings, such as the decay mask and rotary positional encoding (RoPE): while both
> mechanisms introduce distance-based decay within individual attention maps, their aggregate effect
> across multiple attention layers—coupled with the causal mask—leads to a trade-off between the
> long-term decay effects and the cumulative importance of early sequence positions." — abstract

> "Through the graph-theoretic view, our first result states that for a causal mask G, as tokens in
> deeper layers attend to increasingly more contextualized representations of earlier tokens, the
> context of each token converges exponentially toward the first token in the sequence." — §4.1

**Theorem 4.1's premise is "let G be the causal mask", and the conclusion is about depth.** Neither
holds in SCMD. The encoder's attention graph is a disjoint union of 64 complete graphs on 80 nodes;
the decoder's is complete on `Ly = 384` and complete bipartite into the memory. There is no directed
acyclic structure for contextualisation to accumulate along.

### The controlled experiment, and the arm SCMD is in

> "We then evaluate two types of attention masks: no mask (G is complete) and causal, and three types
> of PEs: No PE" [Kazemnejad et al., 2023] ", absolute sinusoidal PE (sin PE)" [Vaswani et al., 2017]
> ", and relative PE using RoPE. For evaluation, we construct six types of test sets as described in
> Section 5.1, each with 10, 000 sequences." — §5.2

> "Notably, in the left subplot, the causal mask without PE demonstrates a clear position bias toward
> the first position compared to the no mask without PE. This indicates that the causal mask indeed
> introduces a notion of position." — §5.2

> "Observe that, compared with no mask, the causal mask without PEs indeed introduces a sense of
> position across all cases." — App. K.3

**The `no mask` + `No PE` cell is the negative control, and it is the cell SCMD's encoder occupies
along the cross-slot dimension.** It is the arm with no measurable positional preference — which is
what "structurally permutation-invariant" is supposed to mean, measured rather than asserted.

> "Interestingly, when comparing this behavior to the case shown in Figure 3, we note that the
> "lost-in-the-middle" phenomenon only emerges when the training sequences are biased toward both the
> beginning and the end" — App. K.3

> "This suggests that specific types of positional bias in the training data could also play a
> crucial role in shaping how the model learns to process and prioritize positions within a
> sequence." — App. K.3

**Lost-in-the-middle needs two ingredients: a mechanism (causal mask and/or relative PE) *and* a data
distribution that rewards the ends.** SCMD lacks both. Its `BASE` is shuffled per example, so the
gold premise's slot index is uniform by construction — the data cannot be biased toward any position
even in principle. **That is the cleanest available statement of answer (d): the position half of
`liu2024lostinmiddle` is removed twice over, architecturally and distributionally.**

**But the framework also says where a residual would live, and it is not zero.** The paper's own
Appendix K.2 finds RoPE producing a lost-in-the-middle pattern in a deep-layer regime *even without
positional bias in the training data*, and Appendix K.2/K.3 note that residual connections make the
depth↔bias relationship **non-monotonic**. SCMD has residual connections and a learned absolute
table over `0..79` inside each slot. **So the prediction for SCMD is: no cross-slot bias, a possible
within-slot head/tail bias, and no theory covering it** — the within-slot table is absolute, not
relative, and this paper analyses the causal-mask and relative-PE cases.

## Caveats
- **The experiments are 1–2 layer attention networks on a synthetic retrieval task**, 10,000
  sequences per test set, averaged over five runs. They are theory validations, not language-model
  measurements. The paper is explicit that it "reproduce[s] position biases observed in real-world
  LLMs" qualitatively.
- **Assumptions A1–A2 bound the weight norms**; Theorem 4.1 is an asymptotic-in-depth statement
  (`t → ∞`) about a stochastic-matrix product. SCMD is 4–8 layers per stack. The direction is
  informative; "exponentially" is not a rate anyone has instantiated at SCMD's depth.
- **No masked-diffusion arm, no encoder-decoder arm, no cross-attention analysis.** SCMD's decoder
  reads a 5,248-position memory through cross-attention, which is a bipartite graph the framework
  could handle but does not.
- The paper does not measure the *cost* of position bias on any downstream metric; it explains where
  the bias comes from. For magnitudes, `liu2024lostinmiddle` and `hsieh2024foundinmiddle`.
