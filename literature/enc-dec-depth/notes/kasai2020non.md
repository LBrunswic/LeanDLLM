# kasai2020non — Non-Autoregressive Machine Translation with Disentangled Context Transformer

Jungo Kasai, James Cross, Marjan Ghazvininejad, Jiatao Gu
ICML 2020 (PMLR 119; the archived arXiv v2 carries the ICML proceedings footer) · arXiv:2001.05136 · `pdf/kasai2020non.pdf`

**Tier: T2** — peer-reviewed at ICML 2020, with code released and seven translation directions against re-implemented CMLM and AR baselines. Single runs, no variance reported. Its DisCo 6-6 arm is reused as a baseline by `lib:kasai2021deepshallow`.
**Relevance: 1** — Q4 only, and only as context. **The paper contains no encoder/decoder split analysis.** Every model is a fixed 6-layer encoder and 6-layer decoder. What it adds is the iteration count, a decoder design with reduced capacity, and NAR-vs-AR quality at that one split.
**Read:** full text (§1–6, Tables 1–7, Figs 2–6).

## Summary
DisCo is a conditional-masked-LM-style non-autoregressive translator. Its decoder predicts *every* target token in one pass, each conditioned on a different random subset of the other reference tokens. This is done with attention masking. To stop information leaking through cycles across stacked layers, keys and values in every decoder layer are projected from the raw word+position embeddings ("contextless"); only the queries carry the previous layer's state. Inference is "parallel easy-first": predict all tokens, rank positions by confidence, then re-predict each position conditioned on the easier ones. It stops when the output stops changing (max T = 10, length beam 5). It matches CMLM mask-predict at 10 iterations with about 3–5.4 average iterations. With distillation it stays below an AR base transformer on most directions. All models use the transformer-base geometry (6+6 layers, d 512, d_ff 2048). Depth allocation is never varied.

## Key points
- [V] Architecture: a standard transformer encoder plus a stack of DisCo decoder layers. Every model, AR and NAR, uses 6 encoder and 6 decoder layers, 8 heads, d_model 512, d_ff 2048 (§2.4, §4.2 Hyperparameters). **No other layer split is trained or reported** (whole paper; checked by searching the text for "layer"/"depth").
- [V] Decoder keys and values are decontextualised in every layer (projected from the embeddings, not from the previous layer), so only queries accumulate depth (§2.3).
- [V] The authors state that contextless keys/values reduce capacity. DisCo gains more from distillation than CMLM does, which they read as consistent with a capacity–distillation link (§5.1, Table 4).
- [V] An AR decoder with contextless keys/values "is able to retain performance" against the original AR decoder (§5.1, Table 5). Within this 6-layer decoder, the contextual K/V path is not what AR quality depends on.
- [V] Iterations: easy-first uses max T = 10; mask-predict runs fixed T = 4 or 10 (§4.1). Easy-first averages 4.82 steps on en→de and 3.10 on ro→en (Table 1), and 5.44 on en→zh (§4.3).
- [V] Quality: easy-first is at least comparable to CMLM at 10 steps with fewer steps on average (§4.3). There is still "a large gap" to the AR teachers on EN-RO (§4.3). ✋ Table 1 (hand-checked against `pdftotext` of the archived PDF): en→de DisCo+Easy-First 27.34 at 4.82 steps, CMLM+Mask-Predict T=10 27.39, AT base + distillation 28.24, AT large teacher 28.60. ro→en: 33.25 / 33.67 / AT base 34.46.
- [V] Speed: 4.6× fewer sequential steps than AR (25.16 tokens vs 5.44 iterations) bought only about a 3× wall-clock speedup at batch size 1 on a V100 (§4.4).
- [V] Long sentences need more iterations to converge, so the adaptive iteration count tracks difficulty (§5.2, Fig. 6).
- [V] Fixed left-to-right or right-to-left decoding orders "yield much degraded performance" relative to easy-first ordering (§5.2, Table 7). The order of finalisation matters to an iterative decoder.

## Verified quotes
> "6 layers for both the encoder and decoder, 8 attention heads, 512 model dimensions, and 2048 hidden dimensions"

> "We use a standard transformer as an encoder and stacked DisCo layers as a decoder."

> "In other words, we decontextualize keys and values in stacked DisCo layers."

> "The DisCo transformer uses contextless keys and values, resulting in reduced capacity."

> "the DisCo transformer benefits more from distillation compared to the CMLM under the same mask-predict inference"

> "The results (Table 5) show that it is able to retain performance even in autoregressive models regardless of distillation"

> "For parallel easy-first, we set the max number of iterations T = 10 and use T = 4, 10 for constant-time mask-predict."

> "Our DisCo transformer with the parallel easy-first inference achieves at least comparable performance to the CMLM with 10 steps despite the significantly fewer steps on average (e.g., 4.82 steps in en→de)."

> "DisCo + Easy-First requires only 3.10 steps, and CMLM + Mask-Predict with 4 steps achieves similar performance of 33.27"

> "yields 34.63 points, a gain of 1.4 BLEU improvement over Ghazvininejad et al. (2019) in en→zh despite the average of 5.44 steps"

> "the autoregressive model with distillation performs comparably to the transformer large teacher in en→de (28.24 vs. 28.60)"

> "Nonetheless, we still see a large gap between the autoregressive teachers and our NAT results in both directions from EN-RO"

> "The average length of generated sentences in the autoregressive model was 25.16 (4.6x steps compared to 5.44 steps), but we only gained a threefold speedup from DisCo."

> "we see that long sentences tend to require more iterations to converge."

> "We evaluate two alternative orderings: left-to-right and right-to-left. We see that both of them yield much degraded performance."

## Methods and evidence
- Data / setting: WMT14 EN-DE (4.5M pairs), WMT16 EN-RO (610K), WMT17 EN-ZH (20M), WMT14 EN→FR (36M). BPE. Every model is trained on sequence-level distillation from an AR teacher (large for EN-DE/ZH/FR, base for EN-RO).
- Baselines: CMLM + mask-predict (re-implemented, T = 4/10), LevT and other published NAT results, AR transformer base with and without distillation.
- Evaluation: BLEU (SacreBLEU for en→zh). Average of the 5 best checkpoints. Single training run per configuration, no variance or seeds. Wall-clock speed at batch 1 on one V100.
- Artifacts: code released (github.com/facebookresearch/DisCo).

## Limitations and caveats
- **No depth-allocation evidence.** The only split is 6-6. The DisCo 12-1 vs 6-6 comparison that bears on Q4 is in the follow-up paper `lib:kasai2021deepshallow`, not here.
- The DisCo decoder is not a standard transformer decoder (its K/V are contextless), so per-layer capacity is lower than in CMLM. Any later split result using DisCo arms carries that confound.
- Every model is distilled from an AR teacher, so the decoder's multimodality burden is artificially reduced. SCMD has no teacher.
- Abstract vs tables: "competitive, if not better" holds against CMLM (Table 1). Against AR base + distillation, DisCo is below on every reported direction (e.g. 27.34 vs 28.24 en→de). "significantly reducing decoding time" is relative to CMLM at T = 10. Proportionate overall, so `claims_exceed_evidence` is not set.
- Translation sentences of about 25 tokens, max 10 iterations. SCMD's canvas is far longer and runs more steps.

## Contradictions and tensions
- Consistent with [[lib:kasai2021deepshallow]], same first author and codebase. That paper re-runs DisCo at 12-1 and finds it loses 0.6 BLEU against 6-6 on EN→DE, while AR 12-1 ≈ AR 6-6. This paper supplies the 6-6 baseline configuration and the iteration regime (≈3–5.5 average iterations, max 10) under which that finding was obtained. It does **not** independently confirm the split result.
- Adds a nuance to round 1's "iterative decoders need decoder depth" consensus: DisCo's decoder already gives up the contextual K/V path, and the authors attribute its larger distillation gain to reduced capacity. If anything, that suggests decoder capacity is binding for NAR. The evidence is indirect (an interaction with distillation, not an ablation).
- No tension with [[sedykh2026not]]. That paper finds full depth matters mid-trajectory in unconditional MDLM; this paper's easy-first iterations converge in about 3–5 steps and give no per-step depth data.

## Open questions
- Would a deeper DisCo decoder reduce the iteration count needed to converge (depth vs iterations as substitutes, cf. [[yehudai2025compositional]])? Not tested.
- Does contextless K/V become a bottleneck as decoder depth grows? Not tested.

## Leads for next round
- term: "contextless keys and values", "parallel easy-first", "disentangled context", "length beam", "adaptive iterations / dynamic halting".
- cited: Ghazvininejad et al. 2019 (Mask-Predict / CMLM) — the canonical CMLM. Check whether its appendix varies decoder depth. Gu et al. 2019b (Levenshtein Transformer). Zhou et al. 2020 (distillation complexity vs model capacity in NAT) — a possible capacity-vs-depth link. Ghazvininejad et al. 2020b. Saharia et al. 2020 (Imputer).
- author: Jungo Kasai (the 2021 deep-shallow follow-up is already `lib:`). Marjan Ghazvininejad.
