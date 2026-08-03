# yang2022mutransfer — Tensor Programs V: Tuning Large Neural Networks via Zero-Shot Hyperparameter Transfer

Greg Yang, Edward J. Hu, Igor Babuschkin, Szymon Sidor, Xiaodong Liu, David Farhi, Nick Ryder,
Jakub Pachocki, Weizhu Chen, Jianfeng Gao (Microsoft · OpenAI)
NeurIPS 2021 workshop / arXiv 2022 · arXiv:2203.03466 · fetched 2026-08-03 · `pdf/2203.03466.pdf`

## Substantiates
- **whitepaper §8.1, `peak LR 6e-4 (47M) / 3e-4 (145M)`** — SCMD's plan is exactly the μTransfer
  workflow (tune on the pilot, run the main) *without* the parametrisation that makes it valid.
- **§8.1, `dropout 0.0/0.1` and `wd 0.1`** — Table 1 explicitly lists regularisation HPs as **not**
  μTransferable, which matters more for SCMD than for most projects because repetition makes
  regularisation the load-bearing HP.

## Verified quotes

> "Hyperparameters That Can Be µTransferred, Not µTransferred, or µTransferred Across, with a few
> caveats discussed in Section 6.1. * means empirically validated only on Transformers, while all
> others additionally have theoretical justification. µTransferable Not µTransferable µTransferred
> Across optimization related, init, parameter multipliers, etc regularization (dropout, weight
> decay, etc) width, depth*, batch size*, training time*, seq length*" — Table 1

Read as a table: **μTransferable** = optimizer-related (LR, momentum, Adam betas), init, parameter
multipliers. **NOT μTransferable** = regularisation — *dropout and weight decay*. **Transferred
across** = width, depth, batch size, training time, sequence length.

**This is the finding that most constrains SCMD's plan.** SCMD intends to settle its recipe on
pilot-40M and run main-150M. Under μP it may carry the LR; it may **not** carry the dropout rate or
the weight decay, and those are exactly the two knobs `xue2023repeat` shows are decisive under
100-epoch repetition — and `xue2023repeat` also shows the *larger* model needs *more* of them.

> "we obtain near optimal HPs on a large model without directly tuning it at all!" — §1

> "by transferring pretraining HPs from a model of 13M parameters, we outperform published numbers of
> BERT-large (350M parameters), with a total tuning cost equivalent to pretraining BERT-large once;
> 2) by transferring from 40M parameters, we outperform published numbers of the 6.7B GPT-3 model,
> with tuning cost only 7% of total pretraining cost." — §1

The **13M → 350M** result is the closest analogue to SCMD's 47M → 145M — a 27× width-ratio jump
against SCMD's 3×. The ratio is not the risk; the parametrisation is.

> "Empirically, we find that for language modeling on Transformers, HPs generally transfer across
> scale dimensions if some minimum width (e.g. 256), depth (e.g., 4), batch size (e.g., 32), sequence
> length (e.g., 128), and training steps (e.g., 5000) are met, and the target scale is within the
> "reasonable range" as in our experiments." — §6.1

SCMD's pilot clears every one of these floors: width 512, depth 4/6, batch 64, `Ly = 384`, ~301k
steps. The pilot is a *valid* proxy by the paper's own criteria — if it is parameterised in μP.

> "While the exact optimum can shift slightly with increasing scale, this shift usually has very
> small impact on the loss, compared to SP (Figs. 1 and 3(left))." — §6.1

> "the best initialization standard deviation does not seem to transfer well across depth (2nd row,
> 3rd column), despite having a stabler optimum across width. In addition, while our results on
> width, batch size, sequence length, and training time still hold for post-layernorm (Fig. 17),11
> the transfer across depth only works for pre-layernorm Transformer." — §6.1

SCMD is **pre-norm** (whitepaper §5), so the depth half of its 4/6 → 6/8 jump is inside the
supported case. But init std is called out as *not* transferring across depth, and SCMD changes
depth and width together.

> "in practice (e.g. our results in Section 7.3) we find that fixing initialization standard
> deviation while tuning other HPs works well when transferring across depth." — §6.1

The practical workaround, stated by the authors: freeze init std, tune the rest.

> "initialization does not transfer well across depth, and depth transfer generally still does not
> work for post-layernorm Transformers." — §9, *Venues of Improvement*

> "it will be interesting to study if there's a way to transfer regularization HPs as a function of
> both the model size and data size" — §9

An **open problem in the paper itself**, and it is exactly SCMD's problem.

> "In this work, we primarily focus on hyperparameter transfer with respect to training loss. In
> settings where regularization is not the bottleneck to test performance, as in all of our
> experiments here, this also translates to efficacy in terms of test loss. In other settings, such
> as finetuning of models on small datasets, µTransfer may not be sufficient" — §1

**The scoping sentence that decides whether μP helps SCMD.** μTransfer is validated where
"regularization is not the bottleneck". A 100-epoch run over 31.6M tokens is by construction a
setting where regularisation *is* the bottleneck.

## Caveats
- Standard decoder-only / encoder-decoder Transformers and ResNets, **single-pass**, on Wikitext-2,
  IWSLT14, BERT and GPT-3 data. The width transfer has a theoretical justification (infinite-width
  limit); **depth, batch size, training time and sequence length transfer are empirical only** and
  starred as such in Table 1.
- SCMD is not currently in μP. Adopting it is a real code change (per-tensor LR and init multipliers,
  a `1/fan_in` attention scale rather than `1/sqrt(fan_in)`), and the paper's *values* do not
  transfer to a non-μP model. Half-adopting μP is worse than not adopting it.
- Nothing here covers a **pointer head** or a two-source output softmax. The output-layer
  multiplier is one of the four HPs swept, which is the closest analogue, but a bilinear scorer over
  encoder memory is a different object from a tied vocab head.
- No repeated data, no diffusion objective, no verified-pass@1 metric anywhere.
- The 6.7B/13B headline was run in FP16 with the baseline not re-run in FP32; the authors flag this
  themselves. The small-scale ablations (Fig. 4, 5 seeds) are the load-bearing part for SCMD.
