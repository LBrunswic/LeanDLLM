# allal2025smollm2 — SmolLM2: When Smol Goes Big — Data-Centric Training of a Small Language Model

Loubna Ben Allal, Anton Lozhkov, Elie Bakouch, Gabriel Martín Blázquez, Guilherme Penedo, Lewis
Tunstall, et al. (Hugging Face) · arXiv preprint, Feb 2025 · arXiv:2502.02737 · fetched 2026-12-23 ·
`pdf/2502.02737.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md`, Practice** — the closest small-model point to
  SCMD's size: **SmolLM2-135M on 2T tokens (~14,800 tokens/param [d])**, 360M on 4T (~11,100),
  1.7B on 11T (~6,500); and the one report in this band that states its **epoch policy** —
  ~two epochs overall, staying near Muennighoff's 4–5-epoch threshold per dataset.

## Verified quotes

> "To attain strong performance, we overtrain SmolLM2 on ~11 trillion tokens of data using a
> multi-stage training process that mixes web text with specialized math, code, and
> instruction-following data." — Abstract

> "SmolLM2-360M (360M parameters, trained on 4T tokens) and SmolLM2-135M (135M parameters, trained
> on 2T tokens)" — §6

> "When building SmolLM2, we trained on 11 trillion tokens (approximately two epochs on our
> collected datasets)" — §4.1

> "Avoiding excessive data repetition, in line with Muennighoff et al. (2023) we aimed to stay close
> to the recommended 4–5 epoch threshold for most datasets." — §4.1

> "limited it to 10% of the total mixture to ensure approximately 4 epochs over 11T tokens with room
> for upsampling in later stages." — §4.2 (StarCoderData, 250B tokens of code)

> "plateaus after 80B tokens (roughly 10 epochs), likely due to data repetition" — (Infi-WebMath4+
> annealing ablation, §3.3 Math data)

> "While this strategy deviates from the Chinchillaoptimal guidelines (Hoffmann et al., 2022), the
> resulting performance gains and reduced inference costs make extended training a worthwhile
> trade-off" — §4

> "Qwen2-1.5B was trained on 7 trillion tokens, Qwen2.5-1.5B on 18 trillion tokens, and Llama3.2-1B,
> derived from a pruned 8B model, was trained using distillation on 9 trillion tokens" — §4

## Caveats
- **This is the most useful practice datum for a single-domain corpus**: code was capped at ~4
  epochs over a 250B-token source, and a math source was seen to plateau at ~10 epochs. Both are
  natural-language/code observations; neither is Lean.
- "Approximately two epochs" is the overall figure; individual high-quality sets are upsampled in
  the annealing stages, so per-source epoch counts vary.
- The 135M/360M models re-ran data ablations at their own length (§6); their epoch policy is not
  separately stated.
- Scale: 135M–1.7B, decoder-only AR (Llama-2 architecture), WSD schedule.
