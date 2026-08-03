# picard2021seed — torch.manual_seed(3407) is all you need: On the influence of random seeds in deep learning architectures for computer vision

David Picard (LIGM, École des Ponts)
arXiv preprint (v2, 2023-05-11) · arXiv:2109.08203 · fetched 2026-08-03 · `pdf/2109.08203.pdf`

## Substantiates
- **R4 — how large a seed-only difference can be, when you scan enough seeds.** `sellam2022multiberts`
  establishes that pretraining-seed variance exists and gives the statistical machinery;
  this one answers the question SCMD's gate actually turns on: *how big is the largest difference
  attributable to nothing but the seed?* It is the only source in the library that scans **10,000**
  seeds of anything.
- **§9's five ablations and §8.1's run hygiene** — the same argument applies to every arm SCMD reads
  off a single run and reports the best of.

## Verified quotes

> "The conclusions are that even if the variance is not very large, it is surprisingly easy to find
> an outlier that performs much better or much worse than the average." — Abstract

> "the interesting values of this test are the minimum and maximum accuracy among all run (obtained
> at the end of training), which is this case go from 89.01% to 90.83%, that is, a 1.82% difference.
> Such difference is widely considered as significant in the community - to the point of being an
> argument for publication at very selective venues - whereas we know here that this is just the
> effect of finding a lucky/cursed seed." — §4.2

> "On a scanning of [10^4] seeds, we obtained a difference between the maximum and minimum accuracy
> close to 2% which is above the threshold commonly used by the computer vision community of what is
> considered significant." — §5

> "It certainly reduces the variations due to using different seeds, but it does not mitigate it. On
> Imagenet, we found a difference between the maximum and the minimum accuracy of around 0.5%, which
> is commonly accepted as significant by the community for this dataset." — §5

> "The distribution of accuracy when varying seeds is relatively pointy, which means that results are
> fairly concentrated around the mean. Once the model converged, this distribution is relatively
> stable which means that some seed are intrinsically better than others." — §5

> "a 0.5% difference in accuracy could be entirely explained by just a seed difference, without
> having chosen a particularly bad or good seed." — §4.1

> "it has become common practice in computer vision (and to other domains relying heavily on machine
> learning) to report only a single run of the experiment, without testing for its statistical
> validity" — §1

### Table 1 — CIFAR-10, seed scan

| training mode | accuracy mean ± std | minimum | maximum |
|---|---|---|---|
| long (500 seeds) | 90.70 ± 0.20 | 90.14 | 91.41 |
| short (10,000 seeds) | 90.02 ± 0.23 | **89.01** | **90.83** |

**The std is small (0.20–0.23 points) and the range is 1.3–1.8 points — roughly ±4σ.** That gap
between σ and range is the whole point, and it is the number R4 should carry: a single draw is
usually within ±0.5σ of the mean, but the *tails a scan reaches* are several times wider than a
one-σ error bar suggests, and a project that runs each arm once has drawn from that distribution
without knowing where.

## What it does and does not license for R4

- **The direction is unambiguous and applies**: report a seed spread, or report a difference you
  cannot distinguish from a seed. SCMD's R4 is a single pilot-40M against a single matched AR
  baseline. If verified pass@1 differs by a few points, this paper is the reason that is not
  automatically a result.
- **The magnitudes do not transfer, and it would be an abuse to claim they do.** ResNet-18 on
  CIFAR-10 and a pretrained ResNet-50 on ImageNet, image classification accuracy, 25–30 s per run.
  SCMD is a 47M encoder-decoder masked-diffusion prover evaluated on verified pass@1 over Lean
  proofs. **1.82% on CIFAR-10 is not a prediction about SCMD.** What transfers is the structural
  fact that the max−min spread over seeds is several σ, and σ is what a two-run estimate would give.
- **The "black swan" framing is a warning about *searching*, not about *drawing*.** SCMD does not
  scan seeds; it draws one. The relevant risk is therefore the ±4σ range, not the extremum — unless
  someone re-runs a disappointing arm, which is seed search by another name and is the specific
  behaviour this paper exists to shame.
- **`sellam2022multiberts` is the source to cite for the method**; this one is the source to cite
  for the size of the effect and for the fact that pretraining on more data reduces but does not
  remove it — which matters because SCMD's whole design is *less* data, repeated more.

## Caveats
- **Computer vision only, and the title is a joke.** Nothing here is a language model, a
  transformer, a generation metric, or a from-scratch run at 47M–145M.
- **It measures the *fine-tuning/initialisation* seed on a converged setup, not a pretraining
  procedure repeated end-to-end** (the ImageNet arm starts from a pretrained ResNet-50). SCMD's
  question is the pretraining seed, which is `sellam2022multiberts`' arm.
- **No hypothesis test.** The paper reports distributions and argues by them; it offers no procedure
  for deciding when a difference is real. Combine with `card2020power`, `miller2024errorbars` and
  `mollersen2025multiplicity`, all held.
