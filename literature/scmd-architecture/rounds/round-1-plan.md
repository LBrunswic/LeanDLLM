# Round 1 plan — architecture and geometry for SCMD

**What the measurements say the search must answer** (`measure/out/`, 2026-09-27, not gated):
- In the target units the median proof is 18 tokens and the median statement 28. 2% of rows hold a
  third of the proof tokens.
- Half of all proof tokens are references (slot pointers or local indices).
- The shipped encoder is 64% of compute, and 67% of its positions are padding.
- 534 of the 1,126 base-alphabet rows occur fewer than 100 times.

**Not re-read.** The curated `references/` library already holds these, and readers cite them:
- Depth, width and shape: `raffel2020t5`, `tay2022scale`, `turc2019wellread`,
  `narang2021modifications`.
- Weight sharing: `reid2021subformer`, `takase2021sharing`, `lee2026loopmdm`.
- Cross-attention and memory: `izacard2021fid`, `dejong2023fido`, `jaegle2022perceiverio`,
  `xiao2019sharedattention`, `michel2019heads`.
- Encoder-decoder against decoder-only: `zhang2025redllm`.
- Diffusion mechanics: `zheng2024timeagnostic`, `kim2025flexmdm`, `arriola2025blockdiffusion`,
  `ghazvininejad2019maskpredict`, `sahoo2024mdlm`.

| # | RQ | query | source | why |
|---|---|---|---|---|
| 1 | Q4 | encoder-decoder diffusion language model efficient training inference | web, arxiv | core: split clean and noisy tokens |
| 2 | Q4 | partition generative modeling masked modeling without masks | web | only-unmasked processing |
| 3 | Q4 | masked diffusion KV caching esoteric language models | web | cheaper denoising steps |
| 4 | Q1 | edit flows / insertion-deletion discrete flow variable length | web, arxiv | length without a fixed canvas |
| 5 | Q1 | sequence packing padding BERT training speedup | web | packing precedent and its measured gain |
| 6 | Q2 | fusion-in-decoder precomputed memory LUMEN GLIMMER FiD-Light | web | cheaper premise memory |
| 7 | Q3 | BabyLM architecture LTG-BERT GPT-BERT data-efficient | web, openalex | small-data architecture changes that helped |
| 8 | Q3 | return of the encoder small language models encoder-decoder | web | encoder-decoder at ≤1B |
| 9 | Q3 | NeoBERT / modern encoder design depth-to-width | web | which modern choices matter for bidirectional models |
| 10 | Q5 | non-autoregressive copy mechanism pointer / Levenshtein transformer | web, arxiv | pointer outputs without left-to-right order |
| 11 | Q5 | type-constrained / grammar-masked decoding for diffusion code models | arxiv | typed heads (curated J.2 covers the general line) |
| 12 | adversarial | masked diffusion limitations small vocabulary parallel sampling error theory | web | evidence against "diffusion suits this task" |
