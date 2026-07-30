# wu2025fastdllmv2 — Fast-dLLM v2: Efficient Block-Diffusion LLM

Chengyue Wu, Hao Zhang, Shuchen Xue, et al. (NVIDIA) · arXiv:2509.26328 · `pdf/2509.26328.pdf`

## Substantiates
- **whitepaper §1.1** — the base model of Diffusion-Proof, and therefore the evidence for
  "**neither trains from scratch**".

## Verified facts
- "efficiently adapts pretrained AR models into dLLMs for parallel text generation, requiring only
  approximately **1B tokens of fine-tuning**" — a **500×** reduction vs full-attention diffusion LLMs
  such as Dream (580B tokens).
- Block diffusion + complementary attention mask; blockwise bidirectional context without discarding
  the AR training objective.
- Up to **2.5× speedup** over AR decoding; matches or surpasses AR baselines in accuracy.

## Caveats
- **This is the crux of the whitepaper's §1.1 differentiation, and it holds.** Diffusion-Proof's
  "diffusion prover" is an AR-pretrained model converted with ~1B tokens of adaptation — it inherits
  an AR prior. SCMD is from scratch. The distinction the whitepaper claims is real and this reference
  documents it precisely.
- Conversely it is a *risk* for SCMD: Fast-dLLM v2 shows that cheap AR→diffusion adaptation gets you
  most of the way, which means a competitor could add premise conditioning to an adapted model far
  more cheaply than training SCMD from scratch. That is a strategic threat R4 does not cover.
