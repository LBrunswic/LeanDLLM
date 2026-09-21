# wu2025fastdllm — Fast-dLLM: Training-free Acceleration of Diffusion LLM by Enabling KV Cache and Parallel Decoding

Chengyue Wu et al. (NVIDIA) · arXiv:2505.22618 · `pdf/2505.22618.pdf`

## Substantiates
- **whitepaper §6 (Sampling)** — the confidence-thresholded parallel decoding that makes 32–64-step
  sampling practical, and the inference-cost side of the §9 eval budget.

## Verified facts
- Training-free: block-wise approximate **KV cache** for bidirectional diffusion models, plus
  **confidence-aware parallel decoding** (decode in parallel only tokens above a confidence
  threshold, to avoid the dependency breakage that naive parallel decoding causes).

## Caveats
- The confidence threshold exists because **parallel unmasking degrades quality** when tokens are
  mutually dependent — the same limitation `zhong2026parallelism` measures at scale. SCMD's §9
  Average-Finalization-Parallelism diagnostic will be measuring exactly this tension; a model with
  high AFP may be paying for it in pass@1.
- KV caching for a bidirectional encoder is *approximate*, so speedups are not free of quality cost.

## Theorem 1 — verbatim (added 2026-08-22 for `doc/theory-superposition-demasking.md`; the note
## previously paraphrased and the theorem is load-bearing there)

Framing (main text, §Parallel Decoding):

> "A critical question, however, is: When is it theoretically justifiable to decode tokens in parallel using independent
> marginals, despite the true joint distribution potentially containing dependencies?"

Setup: `p_θ(·|E)` the model's conditional PMF given `E` (prompt + previously generated tokens);
parallel decoding draws from the product of marginals `q(X|E) = Π_j p_j(X_ij|E)`.

> "Theorem 1 (Parallel Decoding under High Confidence). Suppose there exists a specific sequence of tokens 𝑥* ="
> [(x_i1,…,x_in) such that for each j, p_j(X_ij = x_ij|E) > 1 − ε.] Then, if `(n+1)ε ≤ 1`:
> "This means that greedy parallel decoding (selecting argmax 𝑞) yields the same result as greedy sequential decoding"
> [(selecting argmax p), and the bound is tight: for ε > 1/(n+1) counterexamples exist.]

Distance bounds (same theorem, part 2): total variation `D_TV(p,q) < ((3n−1)/2)·ε`; forward KL
`D_KL(p‖q) < (n−1)(H_b(ε) + ε ln(|V|−1))`.

The proof is the Bonferroni/union bound — Appendix A:

> "We want to show 𝑝(𝑥* |𝐸) > 𝑝(𝑧|𝐸) for all 𝑧 ̸= 𝑥* . Using the Bonferroni inequality:"

`p(x*|E) ≥ 1 − Σ_j ε'_j > 1 − nε`, while any `z ≠ x*` has `p(z|E) ≤ ε`; `1 − nε ≥ ε` ⇔
`(n+1)ε ≤ 1`. Their Remark 1 scopes it: "The theorem holds for an idealized p_θ" possessing a
well-defined joint. Operational rule in the paper: sort confidences, decode the largest `n` with
`(n+1)(1 − c_(n)) < f` (factor hyperparameter; default threshold 0.9 in experiments).

**Caveat for SCMD (the bridge `doc/theory-superposition-demasking.md` §2 states):** ε here is a
per-position MARGINAL confidence. Under a mode-superposition target (several acceptable proofs),
the marginals at mode-DISCRIMINATING positions are flat by construction — m = 2 equiprobable modes
give ε ≈ 0.5 there, so Theorem 1's largest safe parallel set is n = 1 and the theorem is vacuous
exactly where the proof's mode is decided. The theorem and the superposition failure mode are
duals, not competitors.
