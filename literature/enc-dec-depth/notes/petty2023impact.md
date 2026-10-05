# petty2023impact — The Impact of Depth on Compositional Generalization in Transformer Language Models

Jackson Petty, Sjoerd van Steenkiste, Ishita Dasgupta, Fei Sha, Dan Garrette, Tal Linzen
NAACL-HLT 2024 (arXiv 2023) · doi:10.18653/v1/2024.naacl-long.402 · arXiv:2310.19956 · `pdf/petty2023impact.pdf`

**Tier: T2** — Peer-reviewed (NAACL 2024). The parameter-matched depth/width design is clean, and the paper reports a confound correction (equal-perplexity checkpoints, equal in-distribution loss). Points against: Table 3 is a single run per condition, and the captions disagree about seeds. No code or checkpoints are released. Most of the "41M" budget is embedding (derived below). The abstract's "shallower than typical" recommendation does not hold at the 41M class.
**Relevance: 3** — Q3 (does depth in the generating stack matter for composition at ~40M; where does it saturate) and Q1 (how a decoder-only depth maps to an enc-dec split). The 41M class matches the target project's pilot size.
**Read:** full text (§1–8, App. A Tables 2–3). Table 3 had to be reconstructed from a column-scrambled text layer; the per-class sequences below are verified as printed.

## Summary
The paper asks whether depth, as opposed to size, improves compositional generalization. Depth is traded against feed-forward width at constant total parameters in three classes (41M, 134M, 374M), with d_model = d_attn held fixed so attention capacity is constant. The models are decoder-only causal LMs pretrained on C4 for 1M steps (~131B tokens), then fine-tuned 10k steps on COGS, COGS-vf, GeoQuery and English passivization. Results:
- Deeper is better for both perplexity and out-of-distribution exact match, but returns diminish fast.
- Perplexity is optimal at 5 / 12 / 24 layers for the three classes, and degrades once d_ff < d_model.
- Generalization saturates at 4–6 layers (COGS) or 2–4 layers (COGS-vf, GeoQuery), independent of size.
- Structural generalization (deeper nesting) is not fixed by depth at any size.
- The depth benefit survives correction for pretraining perplexity and in-distribution loss.

## Key points
- [V] Task and metric: compositional generalization. Out-of-distribution full-sequence exact-match accuracy after fine-tuning, on semantic parsing (COGS, COGS-vf, GeoQuery) and English passivization (§2.2.2, §3.2).
- [V] Design: depth traded against d_ff at constant total params, with d_model = d_attn fixed per class. 41M uses d_model 512 and 8 heads, with d_ff = 4779 / 2048 / 1138 / 682 / 409 / 227 / 97 for 1–7 layers (§2.1, Table 2).
- [V] The models are **decoder-only causal LMs**. "Following Wang et al. (2022)", a decoder-only model gets half as many total layers as its enc-dec counterpart (§2.1 fn. 1). This is the paper's only mapping to an enc-dec split.
- [V] 41M C4 validation perplexity, 1–7 layers: 45.7, 31.1, 29.3, 28.8, 28.8, 29.1, 29.6. The text calls the 5-layer model optimal (it ties the 4-layer). The single-layer / optimal ratio is 1.59 at 41M, 1.86 at 134M and 1.99 at 374M (§3.1, Table 3).
- [V] Optimal depth by perplexity grows with size: 5 layers (41M), 12 (134M), 24 (374M) (§3.1).
- [V] Perplexity worsens once d_ff < d_model (§3.1, Fig. 3b).
- [P] At 41M, d_ff drops below d_model (512) between 4 layers (682) and 5 layers (409), so the perplexity optimum sits right at d_ff ≈ d_model. That is a 4–5× narrower feed-forward ratio than the 1/4 standard (Table 2).
- [V] 41M, out-of-distribution exact match by depth 1–7:

  | task | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
  |---|---|---|---|---|---|---|---|
  | COGS | 12.4 | 58.2 | 63.1 | 68.5 | 63.4 | 68.4 | 72.3 |
  | COGS-vf | 25.7 | 78.3 | 80.8 | 82.5 | 82.5 | 82.6 | 83.0 |
  | GeoQuery | 68.2 | 76.4 | 79.6 | 78.6 | 76.8 | 77.5 | 77.1 |
  | Passivization | 0.00 | 9.88 | 26.2 | 28.0 | 89.9 | 74.1 | 78.3 |

  (Table 3)
- [P] At 41M the curves are non-monotone and **COGS does not clearly saturate**: the deepest 7-layer model is best (72.3). GeoQuery peaks at 3 layers. Passivization jumps from 28.0 to 89.9 between 4 and 5 layers, then falls back to 74–78 (Table 3, single run).
- [V] Saturation thresholds are "low and constant across model sizes": 4–6 layers for COGS, 2–4 for COGS-vf and GeoQuery. The authors tie saturation to the complexity of the output representation (§3.2).
- [V] Depth does **not** fix structural generalization: "even deep models at the largest model size systematically fail to generalize structurally". The depth benefit is "largely limited to the easier lexical generalization cases" (§3.2, Fig. 5; single run).
- [V] With equal-perplexity checkpoints, deeper models still generalize better "up through six layers" (134M, COGS, single run). The advantage also holds at equal in-distribution loss (§3.3, Fig. 6b, 7b).
- [V] Training latency grows linearly with depth at constant parameters. The cause is sequential dependency across layers, with only a slight FLOP increase (§4, Fig. 8).
- [P] Derived: by the paper's own N = n_layers·M + 2·d_model·n_vocab with M = 2·d_model·d_ff + 4·d_model·d_attn, the 41M layer stack is only ≈5.9M (1 layer) to ≈8.0M (7 layers) parameters. That leaves ≈33–35M (≈80%) in embeddings, which implies a ~32k vocabulary; n_vocab is not stated (§2.1, Table 2). **The "41M" class is a ~6–8M-non-embedding transformer**, not a 40M body. Transfer to a 40–50M model with a small vocabulary is therefore weaker than the label suggests.
- [V] Related-work pointer: Mueller et al. (2022) found that reducing depth hurt compositional generalization more than reducing width "for pretrained encoder-decoder models" (§6).
- [P] Nothing here separates depth in a generating stack from depth in an input-reading stack: all models are single-stack decoder-only LMs (§2.1).

## Verified quotes
> "Bolded variants are the baseline models whose hyperparameters were taken from Kim and Linzen (2020) and Raffel et al. (2019)."

> "following Wang et al. (2022) we consider decoder-only models with half as many total layers as their encoder-decoder variants."

> "1 2 3 4 4779 2048 1138 682"

> "5 409"

> "6 227 7 97"

> "𝑑model = 𝑑attn = 512, 𝑛heads = 8"

> "For 41M-parameter models the ratio between the perplexity of the single-layer model and that of the optimal (5-layer) model is 1.59; for the 134M-parameter models, the ratio is 1.86; and for the 374M-parameter models, the ratio is 1.99."

> "the optimal 41M-parameter model in our setup has 5 layers, while the optimal 134Mparameter model has 12; among 374M-parameter models, the 24-layer model had the best performance."

> "model performance begins to worsen once 𝑑ff becomes smaller than 𝑑model"

> "45.7 31.1 29.3 28.8 28.8 29.1 29.6"

> "12.4 58.2 63.1 68.5 63.4 68.4 72.3"

> "25.7 78.3 80.8 82.5 82.5 82.6 83.0"

> "68.2 76.4 79.6 78.6 76.8 77.5 77.1"

> "0.00 9.88 26.2 28.0 89.9 74.1 78.3"

> "These threshold depths are low and constant across model sizes, but vary by dataset: 4–6 layers for COGS, and 2–4 layers for COGS-vf and GeoQuery."

> "We find that even deep models at the largest model size systematically fail to generalize structurally (Figure 5); the benefit of ... depth is largely limited to the easier lexical generalization cases."

> "Even when fine-tuning checkpoints with equal validation perplexity, deeper models still generalize better than shallower models do up through six layers."

> "Data is from a single run per condition."

> "Mean over 5 runs shown with error bars."

> "We pretrain each model for 1M steps, resulting in a total training dataset of roughly 131B tokens."

> "Mueller et al. (2022) found that reducing depth was more harmful than reducing width for pretrained encoderdecoder models."

> "with a given total parameter budget, transformers can be made shallower than is typical without sacrificing performance."

## Methods and evidence
- Data / setting: C4 pretraining, context 1024, batch 128, 1M steps (~131B tokens). Fine-tuning 10k steps at batch 128, reported at the end of fine-tuning with no early stopping. Implemented in t5x.
- Baselines: within-class depth sweep. Each class is anchored on Kim & Linzen (2020) or T5-base/large layer-internal hyperparameters.
- Evaluation: out-of-distribution exact match. Figures 2 and 4 claim 5 runs with error bars / 95% CI, but Table 3 and Figures 5–7 are explicitly single runs. No significance tests on the depth contrasts.
- Artifacts: no checkpoints or code released (Ethics statement).

## Limitations and caveats
- The authors concede: they do not study attention heads; parameter-matching forces depth/width trade-offs (Universal Transformers would be the alternative); lexical items in pretraining may confound generalization; fine-tuning only, no in-context learning.
- **The abstract's headline recommendation exceeds the evidence at the 41M class.** The abstract says transformers "can be made shallower than is typical". At 41M the optimum (4–5 layers by perplexity, 5–7 by COGS / passivization) is *deeper* than the 2-layer Kim & Linzen-derived baseline (d_ff 2048 is the n=2 row, consistent with T5-small internals). The bolding that marks baselines in Table 2 is lost in the text layer, so the baseline row is inferred from d_ff = 2048. ⇒ `claims_exceed_evidence=true` (mild).
- The seed count is inconsistent between captions (5 runs vs a single run). Every number in Table 3, including all 41M figures, is single-run, and the passivization curve's 28.0 → 89.9 → 74.1 swing is the kind of instability a second seed would test.
- At 41M about 80% of parameters are embeddings (derived above). Depth is therefore being traded inside a ~6–8M body, which narrows how far the result transfers to a 47M model with a 16k vocabulary.
- These are decoder-only causal LMs on natural-language semantic parsing with short outputs. No bidirectional or diffusion decoder, and no input stack separate from the generating stack.

## Contradictions and tensions
- [[tian2024physics]]: Petty finds composition benefits saturating at 2–6 layers at constant size. Tian finds grade-school-math reasoning accuracy jumps from 4 to 8 layers and keeps (slowly) improving to 16–20 layers at constant size. The likely split is by task: Petty's tasks are single-pass semantic parsing with bounded nesting, while Tian's need multi-step dependency resolution ("reasoning length").
- [[kohli2026loop]]: Kohli shows the learnable k-hop depth of a vanilla transformer is bounded by its layer count. That is consistent with Petty's finding that structural (deeper-nesting) generalization is not solved by moderate extra depth.
- [[yehudai2025compositional]]: theory says the depth needed scales with the composition-tree depth. Petty's structural-generalization failure (deeper relative-clause nesting than seen in training) is the empirical face of that bound.
- [[li2022competition]], [[wang2023codet5]]: both put depth in the decoder by design without ablation. Petty supplies the only controlled depth-vs-width evidence here, and it is single-stack.

## Open questions
- Does the 41M saturation point move when the embedding share is small (e.g. a 16k vocabulary, so ~80% of parameters sit in the body)?
- In an enc-dec or bidirectional denoiser, does the depth benefit attach to the generating stack, the input stack, or total depth? Petty's footnote halving rule is an assumption, not a measurement.

## Leads for next round
- cited: Mueller et al. 2022, "Coloring the Blank Slate: Pre-training Imparts a Hierarchical Inductive Bias to Sequence-to-sequence Models" (Findings ACL 2022). It reports that reducing depth hurts more than reducing width **in pretrained enc-dec models**, the most direct enc-dec evidence pointed to here.
- cited: Murty et al. 2023, "Characterizing Intrinsic Compositionality in Transformers with Tree Projections" (ICLR 2023): deeper *encoders* are more tree-like.
- cited: Wang et al. 2022, "What language model architecture and pretraining objective works best for zero-shot generalization?" (ICML 2022): the source of the decoder-only = half the enc-dec layers convention.
- cited: Tay et al. 2021, "Scale Efficiently" (deep-narrow downstream); Brown et al. 2022, "Wide attention is the way forward for Transformers?"; Gromov et al. 2024, "The unreasonable ineffectiveness of the deeper layers".
- term: "feed-forward ratio d_model/d_ff", "parameter-matched depth–width trade-off", "structural vs lexical generalization (COGS)".
- author: Jackson Petty / Tal Linzen (NYU). Follow-ups on depth and hierarchical generalization.
