# darcet2024registers — Vision Transformers Need Registers

Timothée Darcet, Maxime Oquab, Julien Mairal, Piotr Bojanowski (Meta AI · Inria)
ICLR 2024 · arXiv:2309.16588 · fetched 2026-08-03 · `pdf/2309.16588.pdf`

## Substantiates
- **whitepaper §5.2 and the G.2 second pass's F6 residual 2 — the *remedy* half of the `<pad>` sink
  question.** SCMD's encoder contains ~2,600 content-free positions per example, and its decoder
  cross-attends over all of them. This is the paper that adds explicit scratch tokens so the model
  stops recycling *content* positions for that role, and ablates the number of them.
- **§5.1 — what a bidirectional stack does with redundant positions.** A ViT is a bidirectional
  transformer over a fixed-length field with learned absolute positions; of everything in the
  library it is the architecture whose *positional* setup most resembles SCMD's encoder slot.

## Verified quotes

> "The artifacts correspond to high-norm tokens appearing during inference primarily in
> low-informative background areas of images, that are repurposed for internal computations. We
> propose a simple yet effective solution based on providing additional tokens to the input sequence
> of the Vision Transformer to fill that role." — abstract

> "We observe that they are tokens with roughly 10x higher norm at the output and correspond to a
> small fraction of the total sequence (around 2%). We also show that these tokens appear around the
> middle layers of the vision transformer, and that they only appear after a sufficiently long
> training of a sufficiently big transformer." — §1

> "We measure the proportion of tokens with norm larger than 150 at 2.37%." — §2.1

### The three probes that identify what the recycled positions are

> "High-norm tokens appear where patch information is redundant. To verify this, we measure the
> cosine similarity between high-norm tokens and their 4 neighbors right after the patch embedding
> layer … We observe that high-norm tokens appear on patches that are very similar to their
> neighbors. This suggests that these patches contrain redundant information and that the model could
> discard their information without hurting the quality of the image representation." — §2.1

> "We train a linear model to predict the position of each patch token in the image, and measure its
> accuracy. We note that this position information was injected in the tokens before the first ViT
> layer in the form of absolute position embeddings. We observe that high-norm tokens have much lower
> accuracy than the other tokens" — §2.1

> "We observe that the high-norm tokens have a much higher accuracy than the other tokens (Table 1).
> This suggests that outlier tokens contain more global information than other patch tokens." — §2.1

### The hypothesis and the fix

> "large, sufficiently trained models learn to recognize redundant tokens, and to use them as places
> to store, process and retrieve global information. Furthermore, we posit that while this behavior
> is not bad in itself, the fact that it happens inside the patch tokens is undesirable." — §2.2

> "we explicitly add new tokens to the sequence, that the model can learn to use as registers. We add
> these tokens after the patch embedding layer, with a learnable value, similarly to the [CLS] token.
> At the end of the vision transformer, these tokens are discarded" — §2.2

> "We train several models with and without this modification and observe that the outlier tokens
> disappear from the sequence entirely." — §1

### How many

> "We train DINOv2 ViT-L/14 models with 0, 1, 2, 4, 8 or 16 registers … we qualitatively study the
> attention maps and observe that the visible artifacts disappear when adding at least one register.
> … There seems to be an optimal number of registers for dense tasks, and adding one brings most of
> the benefit … On ImageNet, however, performance improves when using more registers. In all our
> experiments, we kept 4 register tokens." — §3.2

> "We see that using register not only does not degrade performance, but even improves it by a slight
> margin in some cases." — Table 2 caption

## Caveats
- **Vision, not language.** DINOv2 / OpenCLIP / DeiT-III at ViT-L and ViT-g scale, self-supervised
  and supervised image objectives. Nothing here is a language model and nothing is masked diffusion.
  The transferable part is the *mechanism* (a bidirectional stack recycles low-information positions
  for internal state) and the *shape of the fix*, not any number.
- The artifacts "only appear after a sufficiently long training of a sufficiently big transformer" —
  the paper's own scaling ablation puts them at ViT-L and above. **SCMD's pilot is 47M.** This is the
  same qualification `gu2025attentionsink` reaches from the data-scale side, and it is the main
  reason this is a contingency and not a design change.
- The "redundant patches" being recycled are still *content*; SCMD's `<pad>` is not content at all,
  so the harm the paper measures (local patch information discarded) has no direct analogue —
  SCMD would be *losing nothing* by letting the pads be recycled. The register argument therefore
  applies to SCMD only in the un-padded configuration.
- 4 registers is a choice, not an optimum; the optimum differs between dense tasks and ImageNet and
  the paper says so.

## What it settles for SCMD

1. **It closes the loop opened by `bondarenko2023quantizable` #2 with a concrete, cheap
   construction.** If P4 un-pads the encoder (F2's ~20–25% throughput argument), the no-op targets
   vanish and the model must recycle something. The fix that is measured to work is: **append `N`
   learnable register tokens to the encoder memory that the decoder may cross-attend to and that
   carry no premise**. At `Lp = 80` and `K = 64`, `N = 4` costs 4 of 5,248 memory positions
   (0.08%) and `4 × d = 2,048` parameters. That is materially cheaper than gated attention on every
   layer, and it is the option SCMD should prefer *if* the un-padded configuration is chosen.
2. **It predicts exactly where SCMD's recycling would land, which makes the prediction falsifiable.**
   The paper's criterion is *redundancy with neighbours* measured right after the embedding layer.
   In SCMD's encoder the most redundant positions by far are (i) `<pad>`, and (ii) the shared
   boilerplate of the rendered Lean type — `∀ {α : Type*} [inst : ...]` prefixes that recur across
   nearly every slot. **So a second cheap P4 diagnostic falls out: the output-norm histogram over
   encoder positions, bucketed by `is_pad` and by within-slot index.** If a small set of positions
   sits at ~10× the median norm, SCMD is in this regime; if not, the pilot is below the scale where
   it happens, which is what §1's own scaling caveat predicts.
3. **A caution about reading the position table.** The paper measures that recycled tokens *lose*
   their absolute-position information — a linear probe for position does much worse on them. SCMD
   spends 40,960 parameters on the within-slot position table (`wang2021posbert`); if a fraction of
   slot positions is being recycled as scratch, that table's effective coverage is smaller than its
   size. This is one more reason the position-probe diagnostic in `he2021deberta` #2 is worth the
   one line it costs.
