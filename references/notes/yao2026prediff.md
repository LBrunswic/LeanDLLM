# yao2026prediff — PreDiff-LM: Pretrained Discrete Masked Diffusion Language Modeling with Hybrid Attention

Zhengtao Yao, Runhao Li, Xupeng Chen, Jiayi Cheng, Chenqian Le, Michael Yue, Jesson Wang, Siheng Wang,
Guang Yang, Haoyan Xu, Chenhao Wei, Zhengqing Yuan, Youran Shen, Yanfang Ye, Junhao Dong
USC / NYU / Columbia / Berkeley / Stevens / Notre Dame / NTU · arXiv preprint 2607.25157 (Jul 2026) · fetched 2026-08-03 · `pdf/2607.25157.pdf`

## Substantiates
- **R4 — a third independent matched AR-vs-masked-diffusion comparison at equal scale**, after
  `vicentino2026controlled` and `xu2026dataconstrained` (both held). Same data, same adaptation
  compute, same 355M backbone: **AR 18.9 PPL, diffusion 28.7 PPL.** The AR arm wins by 9.8 PPL.
- **R11 — the AR→diffusion adaptation multiplier, measured.** `gong2025diffullama` (held) established
  that the conversion works; this puts a number on what from-scratch training forgoes:
  **8K steps vs ~350K to reach the same perplexity, 24 GPU-hours vs 480.**
- **whitepaper §5.1 — attention structure over the conditioning block**, a live disagreement with
  SCMD's fully-bidirectional encoder (though under an initialisation SCMD does not use).

## Verified quotes
> "PreDiff-LM preserves causal attention within the observed prompt while allowing full bidirectional
> attention within the masked target. Under a matched GPT-2 Medium, WikiText-103, 90K-step setup,
> this hybrid mask improves unconditional perplexity from 34.1 to 28.7 and MAUVE from 0.71 to 0.78
> over uniform bidirectional attention with the same AR initialization." — Abstract

> "Pretrained initialization reduces the steps required to reach perplexity below 50 from about 350K
> to 8K, although a compute-matched fine-tuned AR model remains stronger at equal scale (18.9 versus
> 28.7)." — Abstract

> "The matched fine-tuned GPT-2 Medium control is stronger at 18.9 PPL. We therefore claim a
> substantial improvement among the evaluated diffusion models, not equal-scale AR superiority. The
> same pattern holds across scale (Table 8): the gap to the matched AR control shrinks from 14.1
> points at Small to 2.0 at Large, while no fine-tuned XL control is available." — §4.2

> "This work isolates attention adaptation as a component of converting pretrained causal
> transformers into masked diffusion language models." — §7

Setup, verbatim, because the scale matters more than the result:

> "WikiText-103 (Merity et al., 2018), AdamW (lr=5" … " weight decay 0.01), effective batch size 256,
> sequence length 256, bfloat16, 8" … " NVIDIA RTX PRO 6000 GPUs with DDP." — §4.1

> "Generation uses 32 denoising steps unless stated otherwise." — §4.1

**Table 1 — WikiText-103 unconditional, mean ± std over four seeds where available:**
GPT-2 Medium zero-shot (AR) 28.9 · **GPT-2 Medium fine-tuned (AR) 18.9** · MDLM 51.2 ± 0.6 ·
DiffuGPT 42.8 ± 0.5 · Dream-style control (uniform bidirectional) 34.1 ± 0.4 ·
**PreDiff-LM-M 28.7 ± 0.3** · with objective adaptation 26.9.

## Caveats
- **Every diffusion arm here is initialised from a pretrained AR checkpoint. SCMD trains from
  scratch.** The paper's central mechanism — keep the prompt causal because the reused weights were
  learned under causal attention — has *no* rationale under random initialisation, and the paper says
  so. **Do not read the 34.1 → 28.7 result as an argument against SCMD's bidirectional encoder.**
- WikiText-103, sequence length 256, 90K steps, unconditional generation, PPL/MAUVE. Not a
  correctness oracle, not conditional generation, not code.
- Preprint with fifteen authors across seven institutions and a narrowly framed contribution; the
  external diffusion baselines "differ in parameter count and training budget" by the authors' own
  admission, so only the two *matched* controls (Dream-style and the fine-tuned AR) carry weight.
  Four seeds with std is better practice than most of this literature.
- The 14.1 → 2.0 scale trend is read off Table 8, which contains no fine-tuned XL control; the
  narrowing is measured over Small/Medium/Large only.

## What it settles for SCMD
1. **The AR-vs-diffusion likelihood gap narrows with scale — 14.1 points at Small, 2.0 at Large — so
   SCMD's 47M pilot is the *worst* size at which to run R4 on a likelihood-shaped metric.** This is
   the same direction as `ni2025superdata`'s "the crossover arrives later for smaller models" (held)
   and `tay2022scale`'s upstream/downstream inversion (held), from a third independent setup. **It is
   also the strongest available argument that R4 must be graded on verified pass@1 and never on
   validation NELBO**, because at pilot scale the NELBO comparison is predictably adverse and
   predictably uninformative.
2. **The 44× adaptation multiplier is what SCMD forgoes by training from scratch, quantified.** 8K
   steps vs ~350K, 24 GPU-hours vs 480. SCMD cannot use it — there is no pretrained AR model on
   randomised-name Lean with a `[vocab ; pointer]` head, and R11 already records the risk that a
   cheap AR→diffusion conversion makes the from-scratch case moot. **This entry moves R11 from
   "undemonstrated" to "demonstrated at 355M on natural language, twice"** (with
   `gong2025diffullama`), and the honest §10 reading is that R11's threat is to the *method's
   novelty*, not to SCMD's results.
3. **32 denoising steps is this literature's default too**, which is mild corroboration for §8.1's
   grid — though `benhamu2025ebsampler` (held) prices SCMD's 384/32 = 12-positions-per-step setting
   as outside the good range, and nothing here changes that.
