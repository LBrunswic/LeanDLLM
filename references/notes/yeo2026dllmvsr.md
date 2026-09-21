# yeo2026dllmvsr — Diffusion Large Language Models for Visual Speech Recognition

Jeong Hun Yeo, Chae Won Kim, Hyeongseop Rha, Yong Man Ro (Integrated Vision Language Lab, KAIST)
EMNLP 2026 (accepted, per arXiv comments) · arXiv:2605.28456 (v2, Sep 2026) · fetched 2026-09-16 · `pdf/2605.28456.pdf`

*(Added 2026-09-16 with Tier K. Cross-domain — lip reading — and held for one measurement: what
happens to model-chosen length when padding is excluded from the loss.)*

## Substantiates
- **P17's "never set pad loss to zero" rule** (`pad_weight = 0` is refused in code). The paper's
  Stage-1 model is trained on transcript tokens plus the single following EOS **with padding
  positions excluded**. At oracle length it is the best model in the ablation (WER 17.8% with
  USR 2.0); when the model must choose the length itself its WER is **275.0%** (188.0% with
  AV-HuBERT). Adding Stage 2 — full-canvas training including PAD — brings implicit-length WER back to
  **20.5%** (23.1%). Table 3; all single runs.
- **A supervised EOS is not enough on its own**: Stage 1 does train the EOS token, and length still
  fails — the pad positions are what teach the canvas where content is *not*.

## Verified quotes

> "In the first stage, we exclude padding positions and train on the transcript followed by an EOS
> token." — §3.2.1

> "Under oracle-length decoding, the Stage-1-only model achieves 21.9% WER with AV-HuBERT and 17.8%
> with USR 2.0. Under implicit-length decoding, its WER is 188.0% and 275.0%, respectively. After
> Stage 2 training, WER under the same implicit-length decoding setting is 23.1% with AV-HuBERT and
> 20.5% with USR 2.0." — §5.3

> "Recent observations suggest that excessive padding loss can reduce sample efficiency and cause
> generation instability in DLLMs" — §1 (citing `xie2025dreamcoder`)

> "Due to computational cost, each configuration is trained once, and all reported WER results are
> from a single run unless otherwise stated." — Appendix, Training

## Scale validated at
Dream-7B as decoder with LoRA (r = 16), frozen USR 2.0 Huge / AV-HuBERT Large visual encoders, ~61M
trainable parameters; LRS3 (and LRS2, WildVSR); canvas `T = 32`; Stage 1 42K steps, Stage 2 4K steps
fine-tuned from Stage 1. **Single seed per configuration.**

## Relevance to SCMD P17
- The strongest evidence found for the lower bound on `pad_weight`, and it is two-sided: the paper
  itself was motivated by pad loss being *too heavy* (it cites Dream-Coder), and its fix is staging,
  not a weight — so it constrains `pad_weight > 0` without saying where in `(0, 1]` to sit.
- WER above 100% means insertions dominate: the length failure is over-generation, the mirror of
  `kim2025rainbowpadding`'s early termination.
- Short transcripts on a 32-slot canvas, fine-tuning a 7B model; SCMD's 384-slot, from-scratch,
  91.3%-pad canvas is further along the same axis.

Quotes re-derive with: `pdftotext -q references/pdf/2605.28456.pdf - | grep -n '<phrase>'`.
