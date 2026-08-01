# gong2025diffullama — Scaling Diffusion Language Models via Adaptation from Autoregressive Models

Shansan Gong, Shivam Agarwal, Yizhe Zhang, Jiacheng Ye, Lin Zheng, Mukai Li, Chenxin An, Peilin Zhao, Wei Bi, Hao Peng, Jiawei Han, Lingpeng Kong
ICLR 2025 · arXiv:2410.17891 · fetched 2026-08-01 · `pdf/2410.17891.pdf`

## Substantiates
- **whitepaper §10 R11 — and it is the stronger source.** R11 is *"Cheap AR→diffusion adaptation
  outcompetes from-scratch"*, currently sourced to `wu2025fastdllmv2`, which converts an AR model to
  a **block**-diffusion LLM. This paper does the general case — full masked diffusion, 127M to 7B,
  from released open-weight AR models — and is the canonical citation for the claim R11 makes.
- **§1.1** — prior art on "neither from scratch", beside `wu2025fastdllmv2`.
- **C2, obliquely** — the strategic argument. If a competitor can adapt rather than train, the
  data-ceiling advantage C2 rests on is available to them at a fraction of the cost.

## Verified quotes
> "we show that we can convert AR models ranging from 127M to 7B parameters" — abstract

> "less than 200B tokens for training. Our experimental results reveal that these" — abstract

> "on less than 200B tokens. Notably, DiffuGPT outperforms GPT2 in most tasks." — §1

Reported capabilities include in-context learning, code generation and **infilling**, with
DiffuLLaMA described as the state-of-the-art DLM of its time.

**The arithmetic that matters for R11.** SCMD's corpus is 31.6M unique tokens **[m]** and the planned
main run is ~46.7B token-presentations. Adaptation here costs <200B tokens of *training* — an order
of magnitude more raw compute than SCMD's whole run, but on data a competitor already has, against a
base model they did not pay for. The threat R11 names is not that adaptation is cheap in absolute
terms; it is that the from-scratch premium buys nothing a premise-conditioned fine-tune could not.

## Caveats
- **This paper does not do premise conditioning.** The R11 threat is compositional — adaptation plus
  a pointer head plus set conditioning — and no published work does all three. R11 remains a
  strategic risk rather than a demonstrated one.
- **<200B tokens is not "cheap" at SCMD's scale.** `wu2025fastdllmv2`'s ~1B-token figure, which R11
  currently quotes, is the more alarming number and is for block diffusion specifically. Keep both:
  this paper is the general result, `wu2025fastdllmv2` is the cheapest instance.
- **Adapted models inherit AR's data appetite, which is the one place C2 answers back.** The
  adaptation corpus is natural-language-scale. Nothing here shows an adapted model tolerates ~100
  epochs of a 31.6M-token formal corpus, which is the specific claim C2 makes and the specific
  regime R4 tests. Not in §10's risk table as a mitigation, and it arguably should be.
