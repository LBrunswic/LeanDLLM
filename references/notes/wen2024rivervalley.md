# wen2024rivervalley — Understanding Warmup-Stable-Decay Learning Rates: A River Valley Loss Landscape Perspective

Kaiyue Wen, Zhiyuan Li, Jason Wang, David Hall, Percy Liang, Tengyu Ma (Stanford University · TTIC)
arXiv preprint · arXiv:2410.05192 · fetched 2026-09-16 · `pdf/2410.05192.pdf`

*(Added 2026-09-16 with Tier K. The archived copy carries no venue header, so none is claimed here.)*

## Substantiates
- **P17's WSD arm (`LrSchedule` shape `"wsd"`) — the mechanism.** The stable high-LR phase makes
  progress *along* a low-curvature "river" while oscillating across steep "hill" directions; the
  decay removes the oscillation and reveals the progress. So the loss plateau during the stable phase
  is not lack of progress, and the decay is where it is cashed in.
- **The decay fraction is not a sensitive knob** near 10%, which is why P17 treats `decay_frac` as a
  shape parameter rather than a sweep axis.

## Verified quotes

> "we conjecture that pretraining loss exhibits a river valley landscape, which resembles a deep
> valley with a river at its bottom. Under this assumption, we show that during the stable phase, the
> iterate undergoes large oscillations due to the high learning rate, yet it progresses swiftly along
> the river." — Abstract

> "During the decay phase, the rapidly dropping learning rate minimizes the iterate's oscillations,
> moving it closer to the river and revealing true optimization progress." — Abstract

> "the performance is relatively insensitive to the precise fraction of time spent decaying as long
> as it is near 10% and the decay does not start shortly after a coincidental loss spike." — §1

## Scale validated at
LLMs from 0.1B to 1.2B parameters (single-pass pretraining), a 124M GPT-2 on OpenWebText for the
landscape probes, and a bi-gram toy task where the river valley provably emerges.

## Relevance to SCMD P17
- Single-pass pretraining only. Under ~100 epochs the "river" is a training-loss object; the decay may
  cash in *memorisation* as readily as progress, which is why P17 reads the arm on held-out content
  loss and the t = 1 pointer metrics, not training loss.
- Pairs with `hu2024minicpm` (10% decay suffices) and `hagele2024cooldown` (1−sqrt matches cosine),
  and with `dremov2025cooldown` for the cooldown's `β2`.

Quotes re-derive with: `pdftotext -q references/pdf/2410.05192.pdf - | grep -n '<phrase>'`.
