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
