# kohli2026loop — Loop, Think, & Generalize: Implicit Reasoning in Recurrent-Depth Transformers

Harsh Kohli, Srinivasan Parthasarathy, Huan Sun, Yuekun Yao
COLM 2026 (per the paper header; arXiv:2604.07822v2) · `pdf/kohli2026loop.pdf`

**Tier: T2** — The PDF header states "Published as a conference paper at COLM 2026". Code is released (OSU-NLP-Group GitHub). Seeds were checked (App. I: 2 runs; App. F: 5 seeds for default init). There are an iso-FLOP vanilla control and a deeper-vanilla control (App. G). Points against: a single synthetic task family, small models, and conclusions read from heatmaps without tabulated variance.
**Relevance: 2** — Q3, on whether *effective depth* in the generating stack bounds multi-hop composition, and what parameter-shared depth buys over plain depth. No encoder-decoder and no diffusion model.
**Read:** full text (§1–7, App. A–C, F–J).

## Summary
Implicit k-hop reasoning over a synthetic knowledge graph is tested with no CoT and a single-token answer. The input is the head entity plus k relation tokens; the target is the tail entity. Decoder-only GPT-2-style models are compared: vanilla, and looped/recurrent-depth (a 4-layer block repeated R times, zero-initialised output projections).

**Systematic generalization** (composing atomic facts never seen inside a composition during training):
- Vanilla models fail, including an iso-FLOP 8-layer model.
- Loops with R ≥ 2 succeed, after a three-stage grokking process.

**Depth extrapolation** (training on up to k hops, testing deeper):
- The learnable hop depth grows with training recurrence.
- Raising inference-time recurrence extends generalization beyond the training depth, up to an "overthinking" limit.
- Dynamic (Poisson) training recurrence works best.

## Key points
- [V] Task and metric: implicit multi-hop composition over parametric knowledge, scored as accuracy of the single predicted tail-entity token. Input `<e_h><r_1>…<r_k>` (§3.1).
- [V] Model: decoder-only GPT-2 block with "an embedding dimension of 768, 12 attention heads and a recurrent block of 4 transformer layers". Effective depth D = L × R (§4, App. C).
- [P] Size: the parameters are not stated. A 4-layer, 768-dim block is ~28M non-embedding parameters (my estimate, standard 12·d² per layer), so it sits inside the 40–100M band only after embeddings.
- [V] Systematic generalization: the vanilla R = 1 model "completely fails"; R = 4 converges in 2k epochs and R = 2 in 7k (§5.2, Fig. 3).
- [V] An iso-FLOP 8-layer vanilla model with matched effective depth "fails to achieve non-zero systematic generalization regardless of training time" (§5.2). **Same effective depth, untied weights, zero OOD composition.** The mechanism (App. E): on OOD inputs the vanilla model recovers the bridge entity only at "layer 7+", too late for the second hop.
- [V] Learnable in-distribution recursion depth by training recurrence (L = 4, fixed R):

  | training R | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | dynamic |
  |---|---|---|---|---|---|---|---|---|---|
  | hops learned | 2 | 6 | 9 | 10 | 12 | 13 | 16 | 16 | 22 |

  (Fig. 5 panel titles)
- [P] Reading the table: with 4·R effective layers, the learnable hop depth grows sub-linearly in effective depth (16 effective layers → 10 hops; 32 → 16 hops). It saturates between R = 7 and R = 8.
- [V] The authors restate prior work that "the learnable recursion depth of a transformer is bounded by the depth of its layers" (§6.2).
- [V] Deeper vanilla models (8/16/24 layers) "often achieve better ID generalization" beyond the 2–3 hops of the 4-layer baseline, but "still do not exhibit OOD generalization to more complex samples" (App. G, Fig. 14).
- [V] Extrapolation needs enough training recurrence: inference-time scaling "only emerges for R > 4". On matched data up to 12 hops, "R = 6 extrapolates up to 14-hop, while R = 8 reaches 19-hop" (§6.3, Fig. 7).
- [V] Overthinking: for R = dynamic, iterations beyond 15 do not improve OOD performance. The logit margin peaks, then declines with more iterations (§6.3, Fig. 8).
- [V] Default Gaussian initialisation gives inconsistent results across runs and seeds. Zero-initialising the c_proj output projections is what makes recurrence stable (App. F).
- [P] Bearing on the target project: the generating stack needs effective serial depth that grows with composition depth. Weight-tied iteration of the same stack (loosely analogous to repeated denoising passes) can substitute for distinct layers *only if* the per-iteration computation is reusable. Untied depth stores facts per layer and fails to compose them out of distribution. This is an inference, not tested on enc-dec or diffusion models.

## Verified quotes
> "For most experiments, we use an embedding dimension of 768, 12 attention heads and a recurrent block of 4 transformer layers."

> "We find that the vanilla transformer (i.e. R = 1) completely fails when the task requires combining unfamiliar atomic facts, while even the simplest R = 2 recurrence achieves non-trivial generalization performance."

> "R = 4 converges with 2k epoch, while R = 2 takes 7k."

> "We compare against an iso-FLOP 8-layer vanilla transformer with matched effective depth. The vanilla model exhibits only two training stages and fails to achieve non-zero systematic generalization regardless of training time"

> "on OOD data, the vanilla model only recovers the bridge at much deeper layers (layer 7+), and the target never becomes decodable."

> "R=1 (ID 2-hop)"

> "R=2 (ID 6-hop)"

> "R=3 (ID 9-hop)"

> "R=4 (ID 10-hop)"

> "R=5 (ID 12-hop)"

> "R=6 (ID 13-hop)"

> "R=7 (ID 16-hop)"

> "R=8 (ID 16-hop)"

> "R=dynamic (ID 22-hop)"

> "the learnable recursion depth of a transformer is bounded by the depth of its layers"

> "These results show that deeper vanilla models often achieve better ID generalization and can go beyond the 2-hop or 3-hop generalization observed in the 4-layer vanilla baseline."

> "the vanilla models still do not exhibit OOD generalization to more complex samples"

> "Notably, this scaling effect only emerges for R > 4, suggesting that sufficient training-time iterations are a prerequisite for benefiting from increased inference-time computation."

> "R = 6 extrapolates up to 14-hop, while R = 8 reaches 19-hop"

> "increasing iterations beyond 15 for the R=dynamic does not improve OOD performance"

> "our experiments are intentionally small-scale and focused."

## Methods and evidence
- Data / setting:
  - Systematicity: a knowledge graph with |E| = 2000 and |R| = 200 (40k atomic facts, 95/5 ID/OOD split, 273.6k inferred training facts), using absolute position embeddings (APE).
  - Extrapolation: a permutation knowledge graph with |E| = 200 and |R| = 10, k up to 40, with a curriculum over k gated at 95%, using no position embeddings (NoPE).
- Baselines: vanilla 4-layer, an iso-FLOP vanilla 8-layer, and vanilla 8/16/24 layers.
- Evaluation: token accuracy on held-out k-hop facts (750 per k for extrapolation). 2 seeds for the main extrapolation runs and 5 seeds for the default-init check. Results are mostly read from heatmaps.
- Artifacts: code at github.com/OSU-NLP-Group/Loop-Think-Generalize.

## Limitations and caveats
- The authors concede (App. A): one task family; small scale; structured tokens with a tiny vocabulary; no distractors and no natural-language variation. They do not claim transfer to LLMs.
- No width-vs-depth comparison at matched parameters. Looping adds compute, not parameters, so this paper speaks to *effective depth* and weight tying, not the depth/width split.
- The answer is a single token read off the final position, so the "generating stack" is the whole decoder over the input. Reading and generating are not separated.
- No tables with variance; claims are read off Figures 5, 7 and 14.

## Contradictions and tensions
- [[petty2023impact]]: Petty finds depth helps lexical but not structural generalization. Here, untied extra depth (8–24 layers) also fails at out-of-distribution composition, while tied recurrence succeeds. Both point to depth alone being insufficient for systematic composition. Petty's limitations section itself proposes Universal-Transformer weight sharing as the alternative.
- [[tian2024physics]]: consistent. Both find the hop or dependency distance a model resolves internally grows with depth layer by layer (bridge entity at shallow layers, target deeper; nece(A) for far parameters in deeper layers).
- [[yehudai2025compositional]]: consistent with depth needing to scale with composition depth. Yehudai's construction uses *identical* layers, which is exactly a looped transformer (and Yehudai cites looped transformers as universal).

## Open questions
- Does tied recurrence in a *bidirectional* masked-diffusion denoiser, or across denoising steps, give the same systematic-composition benefit?
- What is the parameter-matched comparison: a looped 4-layer model at width w vs an untied 8-layer model at width w/√2?

## Leads for next round
- cited: Saunshi et al. 2025, "Reasoning with latent thoughts: on the power of looped transformers". Looped models at the same effective depth gain reasoning and lose memorization/perplexity, at Pile scale (250B tokens).
- cited: Wang et al. 2024a, "Grokked transformers are implicit reasoners". Yao et al. 2025, on curriculum k-hop depth (the "learnable depth bounded by layers" claim).
- cited: Geiping et al. 2025 (Huginn recurrent-depth 3.5B); Zhu et al. 2025 (Ouro); Csordás et al. 2024 (MoEUT); Fan et al. 2025 (looped transformers and length generalization).
- term: "recurrent-depth / looped transformer", "effective depth", "depth extrapolation", "overthinking", "adaptive halting (KL + entropy)".
- term: "Universal Transformer" for small-scale enc-dec parsing (also raised by Petty).
