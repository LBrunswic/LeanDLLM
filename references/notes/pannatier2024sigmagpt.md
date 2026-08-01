# pannatier2024sigmagpt — σ-GPTs: A New Approach to Autoregressive Models

Arnaud Pannatier, Evann Courdier, François Fleuret · Idiap Research Institute / EPFL / University of Geneva
arXiv:2404.09562 · fetched 2026-08-01 · `pdf/2404.09562.pdf`

## Substantiates
- **whitepaper §9 — the any-order AR arm that §9 flags as optional and unbudgeted.** §9 says the
  specified baseline is fixed-order and that *"An any-order AR arm would make R4 a genuinely decisive
  gate; it is not budgeted for in §11 and is flagged as optional."* This paper is the cheapest known
  construction for that arm: shuffle the sequence during training and add a second positional
  encoding for the output position. No architecture change beyond an embedding table.
- **§10 R4** — with `du2026a3` and `xue2025anyorder`, the third leg of the argument that beating a
  left-to-right decoder is the weaker of the two available tests.

## Verified quotes
> "by simply adding a positional encoding for the output, this order can be" — abstract

modulated on-the-fly per sample.

> "of tokens, and it also allows sampling in one shot multiple tokens dynamically according to a
> rejection strategy, leading to a sub-linear number" — abstract

> "order of magnitude" — abstract

— the reduction in generation steps reported across language modelling, path-solving and aircraft
vertical-rate prediction.

> "Autoregressive models · Permutations · Transformers · Rejection Sampling" — keywords

> "training is done as usual with a standard cross-entropy loss. Besides the randomization of the
> order of the sequence and the addition of a double positional" — §3

encoding, nothing else changes. That last sentence is the reason this is the cheap option: the loss,
the architecture and the parameter count are the AR arm's.

## Caveats
- **Cheap to build, not free to justify.** SCMD's matched-baseline argument turns on
  `assert scmd.n_params() == ar.n_params()`. A double positional encoding adds one embedding table,
  so an any-order arm is *not* parameter-matched to the fixed-order arm unless the extra table is
  accounted for. Three arms with two different parameter counts is a reporting problem §9 does not
  currently have a column for.
- **It is a third arm, and §11 has no GPU budget for it.** S17 is already 2 days + 43 h GPU for two
  arms. A third 100-epoch pilot is another ~21.5 h at the pilot tier — and the pilot tier's own
  throughput figures are superseded pending the S9 re-measurement, so that estimate is not currently
  reliable either.
- **Rejection sampling is a decoding-speed result, not an accuracy result.** The "order of magnitude"
  figure is about steps, not quality. For R4 the relevant question is pass@1, and nothing here says
  an any-order AR arm scores better — only that it decodes flexibly, which is the property `du2026a3`
  argues makes it a fairer opponent for diffusion. Not in §10's risk table.
